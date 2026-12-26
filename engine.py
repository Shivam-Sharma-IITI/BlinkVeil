"""Local, CPU-only OCR and video processing for BlinkVeil.

All positions use pixels of the normalized movie. Times are integer frame
indices with inclusive starts and exclusive ends, including for manual edits.
"""
from __future__ import annotations

import re
import subprocess
import unicodedata
from collections.abc import Callable
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

import cv2
import imageio_ffmpeg as ffmpeg
import numpy as np
from context_model import contextual, inline_code
from exposure import links

W, H, FPS = 1280, 720, 24
MAX_FRAMES = FPS * 180
Progress = Callable[[int, str], None]
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _ffmpeg(*args):
    return [ffmpeg.get_ffmpeg_exe(), "-v", "error", "-nostdin", "-y", *map(str, args)]


def _encode_options(dst):
    return ["-an", "-sn", "-dn", "-map_metadata", "-1", "-map_chapters", "-1",
            "-c:v", "libx264", "-threads", "4", "-crf", "17", "-preset", "veryfast",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-f", "mp4", dst]


@contextmanager
def _video(file):
    cap = cv2.VideoCapture(str(file))
    try:
        if not cap.isOpened():
            raise ValueError("Could not open the video.")
        yield cap
    finally:
        cap.release()


def normalize(src: Path, dst: Path) -> int:
    """Read a local video with an explicit demuxer. Never accept playlist inputs."""
    with Path(src).open("rb") as f:
        magic = f.read(12)
    if magic[4:8] in (b"ftyp", b"moov", b"mdat", b"wide", b"free"):
        fmt = "mov"
    elif magic[:4] == b"\x1aE\xdf\xa3":
        fmt = "matroska"
    elif magic[:4] == b"RIFF" and magic[8:] == b"AVI ":
        fmt = "avi"
    else:
        raise ValueError("Choose an MP4, MOV, WebM or AVI screen recording.")
    vf = (f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=decrease:"
          f"force_divisible_by=2:reset_sar=1,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1")
    cmd = _ffmpeg("-xerror", "-protocol_whitelist", "file", "-threads", 4, "-f", fmt,
                  "-i", Path(src).resolve(), "-map", "0:V:0", "-vf", vf, "-frames:v",
                  MAX_FRAMES + 1, *_encode_options(dst))
    try:
        result = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                timeout=300, creationflags=NO_WINDOW)
        if result.returncode:
            raise ValueError("Could not decode this video. Try a standard H.264 MP4.")
        with _video(dst) as cap:
            count = 0
            while cap.grab():
                count += 1
        if count > MAX_FRAMES:
            raise ValueError("Clip exceeds 3 minutes. Trim it to 180 seconds or less.")
        if not count:
            raise ValueError("The video has no readable frames.")
        return count
    except Exception:
        Path(dst).unlink(missing_ok=True)
        raise


@lru_cache(maxsize=1)
def _ocr():
    # Load bundled ONNX weights only when a scan actually runs.
    from rapidocr_onnxruntime import RapidOCR
    return RapidOCR(intra_op_num_threads=4, inter_op_num_threads=1)


def extract_audio(src, audio, frames):
    """Keep a private, duration-limited first audio stream for explicit opt-in."""
    with Path(src).open("rb") as f:
        header = f.read(12)
    fmt = "avi" if header[:4] == b"RIFF" else "matroska" if header[:4] == b"\x1aE\xdf\xa3" else "mov"
    cmd = _ffmpeg("-protocol_whitelist", "file", "-f", fmt, "-i", Path(src).resolve(),
                  "-vn", "-map", "0:a:0", "-map_metadata", "-1", "-map_chapters", "-1",
                  "-af", "aresample=async=1:first_pts=0", "-ac", 2, "-ar", 48000, "-c:a", "aac",
                  "-b:a", "160k", "-t", str(frames / FPS), audio)
    result = subprocess.run(cmd, capture_output=True, creationflags=NO_WINDOW, timeout=90)
    if result.returncode or not audio.exists() or audio.stat().st_size < 400:
        audio.unlink(missing_ok=True)
        return False
    return True


def attach_audio(dst, audio, frames):
    """Stream copy preserves the exact verified H.264 video payload."""
    temp = dst.with_name("with-audio.mp4")
    result = subprocess.run(_ffmpeg("-i", dst, "-i", audio, "-map", "0:v:0", "-map", "1:a:0",
        "-map_metadata", "-1", "-map_chapters", "-1", "-c", "copy", "-movflags", "+faststart",
        "-t", str(frames/FPS), temp), capture_output=True, timeout=90, creationflags=NO_WINDOW)
    if result.returncode:
        raise ValueError("Could not attach the audio. Export again with audio removed.")
    temp.replace(dst)


_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}", re.I)
_IP = re.compile(r"(?<![\d.])\d{1,3}(?:\.\d{1,3}){3}(?![\d.])")
# Accept common OCR substitutions for i/l in an otherwise complete label.
# Unlabeled four-part numbers still need the user's review.
_VERSION = re.compile(r"(?:re[l1]ease|vers[i1]on|bu[i1][l1]d|ver\.?)[:#-]?v?\d+(?:\.\d+){3}", re.I)
_PHONE = re.compile(r"(?<!\d)\+?\(?\d(?:[()\s.-]*\d){9,14}(?!\d)")
_PATH = re.compile(r"(?:[a-z]:[\\/](?!/)|/(?:users|home|root|private|var|mnt)/|~[/\\])\S+", re.I)
_SECRET = re.compile(
    r"(?<![a-z])(?:sk[-_]|rk_|pk_(?:live|test)_|gh[pousr]_|github_pat_|xox[baprs]-|AKIA|AIza)"
    r"[\w.-]{6,}|(?:api[-_]?key|client[-_]?secret|password|token|secret)[:=]['\"]?[\w./+=-]{4,}"
    r"|bearer[\w./+=-]{8,}", re.I)
_LABEL = re.compile(r"(?:api[-_]?key|client[-_]?secret|password|token|secret)[:=]?", re.I)


def _compact(text):
    return "".join(unicodedata.normalize("NFKC", text).split())


def _match(text, phrases):
    # Values are used only as in-memory group keys and never leave this function's caller.
    s = _compact(text)
    if code := inline_code(text):
        return "otp",code
    if m := _SECRET.search(text) or _SECRET.search(s):
        return "secret", m.group()
    if m := _EMAIL.search(text) or _EMAIL.search(s):
        return "email", m.group().casefold()
    if m := _PATH.search(s):
        return "path", m.group().casefold()
    if (m := _IP.search(s)) and not _VERSION.fullmatch(s) and all(int(p) < 256 for p in m.group().split(".")):
        return "ip", m.group()
    if m := _PHONE.search(text):
        return "phone", re.sub(r"\D", "", m.group())
    for phrase in phrases:
        if phrase in s.casefold():
            return "custom", phrase
    return None


def _read(frame, phrases, groups):
    """Classify OCR regions and return only opaque identities and geometry."""
    lines, _ = _ocr()(frame, use_cls=False)
    items = []
    for box, text, score in lines or []:
        x, y = np.min(box, axis=0).astype(int).tolist()
        u, v = np.max(box, axis=0).astype(int).tolist()
        items.append((x, y, u, v, text, float(score)))
    results = []
    hints = contextual(items)
    for index, (x, y, u, v, text, score) in enumerate(items):
        key = _match(text, phrases)
        if not key and index in hints:
            kind = hints[index]
            # Keep token boundaries in names, ignore field names on inline
            # values. These keys exist only during this recognition pass.
            value = re.split(r'[:=]', text, maxsplit=1)[-1]
            key = kind, (" ".join(value.split()) if kind=="person" else _compact(value)).casefold()
        if not key:
            # OCR sometimes separates a credential label from its value or
            # breaks a phone number into multiple runs on the same line.
            is_label = bool(_LABEL.fullmatch(_compact(text)))
            limit = 110 if is_label else 36
            neighbors = sorted(b for b in items if b[0] >= u - 3 and b[0] > x
                               and abs((b[1] + b[3]) - (y + v)) < max(v - y, 12))
            for a, b, c, d, run, conf in neighbors[:3]:
                if a - u > limit:
                    break
                text += " " + run
                u, y, v = c, min(y, b), max(v, d)
                score = min(score, conf)
                key = _match(text, phrases)
                if not key and is_label and re.fullmatch(r"[\w./+=-]{6,}", _compact(run)):
                    key = "secret", _compact(run)
                if key:
                    # A complete independent next run is handled on its own.
                    if _match(run, phrases) == key:
                        key = None
                    break
        if key:
            group = groups.setdefault(key, f"g{len(groups) + 1}")
            height,width = frame.shape[:2] if hasattr(frame,'shape') else (H,W)
            rect = (max(0, x - 10), max(0, y - 7), min(width, u + 10), min(height, v + 7))
            results.append((group, key[0], round(score, 3), rect))
    return results


def _timeline(samples, count):
    masks = []
    prior = {}
    for index, (at, hits) in enumerate(samples):
        before = samples[index - 1][0] if index else 0
        until = samples[index + 1][0] if index + 1 < len(samples) else count
        start, end = max(0, at - min(9, at - before)), min(count, until + 2)
        current = {}
        for group, kind, confidence, rect, *tracked in hits:
            x, y, u, v = rect
            last = prior.get((group, tracked[0])) if tracked else None
            if last is not None:
                if rect != tracked[0]:
                    last.setdefault("motion", []).append([at, x-last["x"], y-last["y"]])
                last.update(end=end, until=until)
                current[group, rect] = last
                continue
            for m in reversed(masks):
                if m["group"] != group or m["end"] < start or m.get("motion"):
                    continue
                r, t = m["x"], m["y"]
                if abs(r - x) > 32 or abs(t - y) > 16:
                    continue
                right, bottom = max(u, r + m["w"]), max(v, t + m["h"])
                m.update(end=end, until=until, x=min(x, r), y=min(y, t), w=right - min(x, r),
                         h=bottom - min(y, t))
                if confidence > m["confidence"]:
                    m.update(confidence=confidence, at=at)
                current[group, rect] = m
                break
            else:
                masks.append(dict(id=f"m{len(masks)+1}", group=group, kind=kind,
                                  start=start, end=end, x=x, y=y, w=u-x, h=v-y,
                                  first=at, until=until, confidence=confidence, at=at))
                current[group, rect] = masks[-1]
        prior = current
    return masks


def scan(path: Path, phrases: list[str], progress: Progress) -> dict:
    from tracking import Follower
    follower = Follower()
    phrases = [p for s in phrases if (p := _compact(s).casefold())]
    samples, cache, groups = [], [], {}
    sampled = changed = 0
    progress(1, "Starting local text recognition")
    with _video(path) as cap:
        count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        last_thumb, last_sample = None, -FPS
        deferred = False
        for i in range(count):
            ok, frame = cap.read()
            if not ok:
                raise ValueError("A frame could not be read during scanning.")
            if not follower.active and i - last_sample < 4 and i != count - 1:
                continue
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            thumb = cv2.resize(gray, (320, 180), interpolation=cv2.INTER_AREA)
            regular = i % 12 == 0 or i == count - 1
            if last_thumb is not None and not (deferred and (i-last_sample >= 12 or i == count-1)):
                diff = cv2.absdiff(thumb, last_thumb)
                if cv2.countNonZero(cv2.threshold(diff, 18 if regular else 32, 255,
                                                  cv2.THRESH_BINARY)[1]) < (8 if regular else 24):
                    if i % 24 == 0:
                        progress(1 + int(97*i/count), "Checking for screen changes")
                    continue
            scrolling, lost = follower.step(gray)
            last_thumb = thumb
            if not lost and i - last_sample < (12 if scrolling else 4) and i != count-1:
                deferred = True
                samples.append((i, follower.hits()))
                continue
            deferred = False
            last_sample = i
            # A return to a previous screen can reuse only anonymized detections.
            cached = next((hits for small, hits in cache if cv2.norm(
                small, thumb, cv2.NORM_INF) < 18), None)
            if cached is None:
                progress(1 + int(97*i/count), f"Reading screen at {i/FPS:.1f}s")
                cached = _read(frame, phrases, groups)
                sampled += 1
                changed += int(not regular)
                cache.insert(0, (thumb, cached))
                del cache[12:]
            follower.observe(gray, cached)
            samples.append((i, follower.hits()))
    result = _timeline(samples, count)
    progress(100, "Scan complete")
    return {"masks": result, "links": links(groups, result), "stats": {"sampled": sampled, "changed": changed,
            "tracked": sum("motion" in m for m in result)}}


def _verify(path, schedule, progress):
    """Allow codec rounding near edges. Check only requested mask interiors."""
    failed, masked = [], 0
    total = len(schedule)
    with _video(path) as cap:
        for i, boxes in enumerate(schedule):
            ok, frame = cap.read()
            if not ok:
                raise ValueError("Export verification found a missing frame.")
            if boxes:
                masked += 1
            for x, y, u, v in boxes:
                a, b = min(3, (u-x-1)//2), min(3, (v-y-1)//2)
                if frame[y+b:v-b, x+a:u-a].max() > 35:
                    failed.append(i)
                    break
            if i % 12 == 0:
                progress(75 + int(i*24/total), "Verifying exported pixels")
        if cap.grab():
            raise ValueError("Unexpected extra frames in the rendered movie.")
    return {"frames": total, "verifiedFrames": masked-len(failed), "maskedFrames": masked,
            "failedFrames": failed}


def export(src: Path, dst: Path, masks: list[dict], progress: Progress) -> dict:
    from tracking import positions
    """Burn solid black masks into a fresh silent MP4, then decode and inspect it."""
    with _video(src) as cap:
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        schedule = [[] for _ in range(total)]
        for m in masks:
            x, y, w, h, start, end = (m[k] for k in ("x", "y", "w", "h", "start", "end"))
            if not (0 <= x < x+w <= W and 0 <= y < y+h <= H and 0 <= start < end <= total):
                raise ValueError("A mask lies outside the video.")
            for i, rect in positions(m, W, H):
                schedule[i].append(rect)
        cmd = _ffmpeg("-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                      "-r", FPS, "-i", "pipe:0", *_encode_options(dst))
        with subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              creationflags=NO_WINDOW) as proc:
            try:
                for i, boxes in enumerate(schedule):
                    ok, frame = cap.read()
                    if not ok:
                        raise ValueError("A source frame was missing during export.")
                    for x, y, u, v in boxes:
                        frame[y:v, x:u] = 0
                    proc.stdin.write(memoryview(frame))
                    if i % 8 == 0:
                        progress(1 + int(i*73/total), "Rendering solid masks")
                proc.stdin.close()
                if proc.wait(timeout=30):
                    raise ValueError("Video encoder failed.")
            except BaseException:
                proc.kill()
                raise
    report = _verify(dst, schedule, progress)
    progress(100, "Verification complete")
    return report
