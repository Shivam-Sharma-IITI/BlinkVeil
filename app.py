"""BlinkVeil local editor. Files stay in a private per-process temp directory."""
from __future__ import annotations
import asyncio
import json
import os
import secrets
import shutil
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import uvicorn
import cv2
import numpy as np
import engine
import lab
import residual
from build_lab import settings

BASE = Path(__file__).resolve().parent
PORT = int(os.getenv("BLINKVEIL_PORT", "8786"))
LIMIT = 300 * 1024**2
ROOT = Path(tempfile.gettempdir()) / ("blinkveil-" + secrets.token_hex(10))
pool = ThreadPoolExecutor(max_workers=1)
jobs = {}
sample = json.loads((BASE / "sample.json").read_text(encoding="utf-8"))


def remove_job(key):
    jobs.pop(key, None)
    shutil.rmtree(ROOT / key, ignore_errors=True)


async def expire():
    while True:
        await asyncio.sleep(60)
        for key, j in list(jobs.items()):
            if not j["busy"] and time.monotonic() - j["seen"] > 3600:
                remove_job(key)


@asynccontextmanager
async def lifespan(_):
    ROOT.mkdir(mode=0o700)
    clock = asyncio.create_task(expire())
    yield
    clock.cancel()
    pool.shutdown(wait=True)
    shutil.rmtree(ROOT, ignore_errors=True)


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def local_only(req: Request, call_next):
    host = req.headers.get("host")
    if host not in (f"127.0.0.1:{PORT}", f"localhost:{PORT}", "testserver"):
        return JSONResponse({}, 403)
    if req.headers.get("sec-fetch-site") == "cross-site" and req.url.path != "/":
        return JSONResponse({}, 403)
    if req.method not in ("GET", "HEAD") and req.headers.get("x-blinkveil") != "editor":
        return JSONResponse({}, 403)
    if int(req.headers.get("content-length", 0)) > LIMIT:
        return JSONResponse({"detail": "Choose a clip under 300 MB."}, 413)
    response = await call_next(req)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; "
        "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self' data:")
    return response


@app.exception_handler(422)
async def bad_input(req, exc):
    return JSONResponse({"detail": "Check the mask positions and time range."}, 422)


def get(key):
    if key not in jobs:
        raise HTTPException(404, "Session expired. Reopen your recording.")
    j = jobs[key]
    j["seen"] = time.monotonic()
    return j


def allocate():
    if len(jobs) >= 10:
        raise HTTPException(429, "Too many open clips. Close unused tabs or restart BlinkVeil.")
    key = secrets.token_hex(16)
    d = ROOT / key
    d.mkdir()
    jobs[key] = dict(key=key, folder=d, seen=time.monotonic(), busy=False, closed=False,
                     status={"state": "starting"}, frames=0)
    return jobs[key]


def public(j):
    return dict(key=j["key"], frames=j["frames"], audio=j.get("has_audio", False), **j["status"])


def strip(video, count, dest):
    """Decode sequentially once rather than seeking through a long GOP 24 times."""
    size = min(count, 24)
    indexes = {int((i+.5)*count/size) for i in range(size)}
    images = []
    with engine._video(video) as cap:
        for i in range(count):
            if not cap.grab():
                break
            if i in indexes:
                ok, image = cap.retrieve()
                if not ok:
                    return
                images.append(cv2.resize(image, (192,108), interpolation=cv2.INTER_AREA))
    if len(images) == size:
        cv2.imwrite(str(dest), np.hstack(images))


def start(j, action):
    if j["busy"]:
        raise HTTPException(409, "Wait for the current operation to finish.")
    j["busy"] = True
    j["status"] = dict(state="running", message="Preparing local workspace", percent=0)

    def run():
        def progress(percent, message):
            if j["closed"]:
                raise InterruptedError()
            j["status"] = dict(state="running", message=message, percent=percent)
        try:
            result = action(progress)
            j["status"] = {"state": "done", **result}
        except ValueError as exc:
            j["status"] = dict(state="error", message=str(exc)[:160])
        except Exception:
            j["status"] = dict(state="error", message="Processing stopped. Try a shorter MP4 or restart the local app.")
        finally:
            j["seen"] = time.monotonic()
            j["busy"] = False
            if j["closed"]:
                remove_job(j["key"])
    pool.submit(run)
    return public(j)


@app.post("/api/sample")
@app.post("/api/sample/{clip}")
async def demo(clip: str="sample"):
    if clip not in {"sample","profile","editor","scroll","clues","trail","version"}:
        raise HTTPException(404, "Sample unavailable.")
    base = BASE if clip == "sample" else BASE/"benchmark"
    info = dict(sample) if clip == "sample" else json.loads((base/(clip+".json")).read_text())
    j = allocate()
    j.update(video=base/(clip+".mp4"), strip=base/(clip+".jpg"), frames=info.pop("frames",288), status={"state":"done", **info})
    return public(j)


@app.post("/api/trial")
async def trial(config: lab.Challenge):
    j = allocate()
    def run_challenge(progress):
        data = lab.run(j["folder"],config,progress)
        j.update(video=j["folder"]/"source.mp4",first=j["folder"]/"first.mp4",frames=lab.COUNT,
                 strip=j["folder"]/"strip.jpg")
        if data["after"]:
            j["fixed"] = j["folder"]/"fixed.mp4"
        strip(j["video"], j["frames"], j["strip"])
        return {"trial":data}
    return start(j,run_challenge)


@app.post("/api/replay/{case}")
async def replay(case: str):
    if case not in dict(settings()):
        raise HTTPException(404,"Unknown recording.")
    folder = BASE/"static"/"trials"/case
    if not (folder/"result.json").is_file():
        raise HTTPException(404,"Rebuild the stress test with build_lab.py.")
    info = json.loads((folder/"result.json").read_text(encoding="utf-8"))
    j = allocate()
    j.update(video=folder/"source.mp4",frames=info["frames"],strip=j["folder"]/"strip.jpg")
    def prepare(progress):
        strip(j["video"],j["frames"],j["strip"])
        return info["scan"]
    return start(j,prepare)


@app.post("/api/open")
async def load(request: Request):
    j = allocate()
    source = j["folder"]/"input.bin"
    size = 0
    try:
        with source.open("wb") as f:
            async for chunk in request.stream():
                size += len(chunk)
                if size > LIMIT:
                    raise HTTPException(413, "Choose a clip under 300 MB.")
                f.write(chunk)
    except BaseException:
        remove_job(j["key"])
        raise

    def prepare(progress):
        progress(1, "Preparing a silent 720p copy")
        j["video"] = j["folder"]/"preview.mp4"
        try:
            j["frames"] = engine.normalize(source, j["video"])
            progress(3, "Checking for an audio track")
            j["has_audio"] = engine.extract_audio(source, j["folder"]/"audio.m4a", j["frames"])
        finally:
            source.unlink(missing_ok=True)
        j["strip"] = j["folder"]/"strip.jpg"
        strip(j["video"], j["frames"], j["strip"])
        return engine.scan(j["video"], [], lambda p, m: progress(5 + int(p * .94), m))
    return start(j, prepare)


class Scan(BaseModel):
    phrases: list[str] = Field(default_factory=list, max_length=15)


@app.post("/api/{key}/scan")
async def scan(key: str, params: Scan):
    j = get(key)
    if any(len(x) > 100 for x in params.phrases):
        raise HTTPException(400, "Use up to 100 characters per keyword.")
    return start(j, lambda cb: engine.scan(j["video"], params.phrases, cb))


class Mask(BaseModel):
    x: int
    y: int
    w: int
    h: int
    start: int
    end: int
    motion: list[tuple[int,int,int]] = Field(default_factory=list, max_length=4320)


class Export(Scan):
    masks: list[Mask] = Field(max_length=2000)
    keep_audio: bool = False


@app.post("/api/{key}/export")
async def render(key: str, selection: Export):
    j = get(key)
    if any(len(s) > 100 for s in selection.phrases):
        raise HTTPException(400,"Use up to 100 characters per keyword.")

    def task(progress):
        dst = j["folder"]/"redacted.mp4"
        j.pop("export", None)
        if not selection.masks:
            # Permit a second opinion even if the first scan found nothing.
            # Never expose this unredacted copy through the download endpoint.
            audit = residual.inspect(j["video"],selection.phrases,progress)
            return {"report":dict(audit=audit,sourceOnly=True,frames=j["frames"],
                                  failedFrames=[],maskedFrames=0,verifiedFrames=0,audio="preview")}
        report = engine.export(j["video"], dst, [m.model_dump() for m in selection.masks],
                               lambda p,m:progress(int(.38*p),m))
        report["audio"] = "removed"
        if not report["failedFrames"]:
            if selection.keep_audio and j.get("has_audio"):
                progress(39, "Attaching original audio")
                engine.attach_audio(dst, j["folder"]/"audio.m4a", j["frames"])
                report["audio"] = "retained"
            report["audit"] = residual.inspect(dst,selection.phrases,
                                                lambda p,m:progress(40+int(.6*p),m))
            if report["audit"]["frames"] != report["frames"]:
                raise ValueError("The final MP4 length changed. Try exporting without audio.")
            j["export"] = dst
        return {"report": report}
    return start(j, task)


@app.get("/api/{key}")
async def status(key: str):
    return public(get(key))


@app.get("/api/{key}/{asset}")
async def media(key: str, asset: str):
    j = get(key)
    if asset == "strip" and j.get("strip") and j["strip"].is_file():
        return FileResponse(j["strip"], media_type="image/jpeg")
    if asset not in ("video", "export", "first", "fixed") or not j.get(asset):
        raise HTTPException(404, "Video unavailable.")
    return FileResponse(j[asset], media_type="video/mp4",
                        filename="BlinkVeil-redacted.mp4" if asset == "export" else None)


@app.post("/api/{key}/close")
async def close(key: str):
    j = get(key)
    j["closed"] = True
    if not j["busy"]:
        remove_job(key)
    return {"ok":True}


@app.get("/")
async def index():
    return FileResponse(BASE/"static"/"index.html")


app.mount("/static", StaticFiles(directory=BASE/"static"), name="static")
if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=PORT, access_log=False)
