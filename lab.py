"""Generate a fictional recording. Keep the scoring labels out of both scans."""
from functools import lru_cache
from pathlib import Path
import json
import subprocess
from typing import Literal
from PIL import Image, ImageDraw, ImageFont
from pydantic import BaseModel, Field
import numpy as np
import engine
import residual

COUNT = 40


class Challenge(BaseModel):
    moving: bool = True
    offset: int = Field(default=4, ge=0, le=27)
    duration: int = Field(default=6, ge=1, le=24)
    position: Literal["top", "middle", "bottom"] = "top"
    size: int = Field(default=24, ge=13, le=30)
    contrast: Literal["normal", "muted", "dark"] = "normal"
    double: bool = False


@lru_cache(maxsize=80)
def font(size, bold=False):
    for name in (("arialbd.ttf", "LiberationSans-Bold.ttf", "DejaVuSans-Bold.ttf",
                  "/System/Library/Fonts/Supplemental/Arial Bold.ttf") if bold else
                 ("arial.ttf", "LiberationSans-Regular.ttf", "DejaVuSans.ttf",
                  "/System/Library/Fonts/Supplemental/Arial.ttf")):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def label(draw, x, y, word, size, color, bold=False):
    face = font(size, bold)
    draw.text((x,y), word, font=face, fill=color)
    a,b,c,d = draw.textbbox((x,y), word, font=face)
    return [a+1,b+1,c-1,d-1]


def shell(tab):
    page = Image.new("RGB", (1280,720), "#E7ECF3")
    draw = ImageDraw.Draw(page)
    draw.rectangle((0,0,1280,82), fill="#17253C")
    draw.rounded_rectangle((38,24,72,58),9,fill="#9AE9CB")
    for k in range(3):
        draw.rounded_rectangle((46+k*7,41-k*4,49+k*7,50),1, fill="#16313B")
    label(draw,86,23,"Relay",28,"white",True)
    label(draw,205,29,tab,21,"#C6D0DC")
    draw.ellipse((1200,21,1240,61),fill="#B2B8FF")
    label(draw,1209,31,"JK",16,"#1F2A51",True)
    return page


def contact(card, pos):
    draw = ImageDraw.Draw(card)
    y = 477-pos*6
    draw.rounded_rectangle((66,y-18,740,y+54),12,fill="#E9EFF6")
    draw.ellipse((86,y-2,125,y+37),fill="#C4CFFE")
    label(draw,96,y+7,"L",16,"#344675",True)
    label(draw,610,y+8,"Member",17,"#50647C")
    return label(draw,145,y+2,"lee@example.org",24,"#162C46")


def notify(canvas, y, config, second=False):
    draw = ImageDraw.Draw(canvas)
    dark, mild = config.contrast == 'dark', config.contrast == 'muted'
    draw.rounded_rectangle((806,y+4,1244,y+132),17,fill="#DAE0E9")
    draw.rounded_rectangle((806,y,1244,y+127),17, fill="#202D46" if dark else "white",
                           outline="#C6D0DE",width=2)
    draw.ellipse((833,y+25,847,y+39),fill="#009B7D")
    label(draw,860,y+21,"Calendar update" if second else "New invitation",20,
          "#B6CDDF" if dark else "#415770", True)
    return label(draw,832,y+62,"dina@example.net" if second else "ravi@example.org",
                 config.size, "white" if dark else "#B0B7C3" if mild else "#112747")


def write_video(dst, images):
    cmd = engine._ffmpeg("-f","rawvideo","-pix_fmt","rgb24","-s","1280x720",
                         "-r",24,"-i","pipe:0",*engine._encode_options(dst))
    with subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=subprocess.DEVNULL,
                          creationflags=engine.NO_WINDOW) as proc:
        try:
            for frame in images:
                proc.stdin.write(frame.tobytes())
            proc.stdin.close()
            if proc.wait(timeout=30):
                raise ValueError("Could not encode this test recording.")
        except BaseException:
            proc.kill()
            raise


def generate(dst, config):
    begin = 12 + config.offset
    if begin+config.duration > COUNT:
        raise ValueError("The invitation must finish within the 40-frame test.")
    layout = shell("Project workspace")
    panel = layout.copy()
    draw = ImageDraw.Draw(panel)
    draw.rounded_rectangle((35,116,773,678),18,fill="white")
    heading = label(draw,70,151,"Shared contacts",30,"#192D43",True)
    label(draw,70,205,"Launch team   /   Workspace members",20,"#62768C")
    draw.line((70,255,735,255),fill="#DEE4EB",width=2)
    for row in range(2):
        t = 568 + row*50
        draw.rounded_rectangle((74,t,113,t+32),12,fill="#E6EBF3")
        draw.rounded_rectangle((138,t+5,336+row*119,t+17),5,fill="#EEF2F7")
    top = {"top":117, "middle":296, "bottom":522}[config.position]
    truth = {"invitation":{}, "contact":{}, "heading":{}}
    if config.double:
        truth["second"] = {}

    def stream():
        for i in range(COUNT):
            canvas = (layout if i<12 else panel).copy()
            if i >= 12:
                truth["contact"][i] = contact(canvas, i-12 if config.moving else 0)
                truth["heading"][i] = heading
            if begin <= i < begin+config.duration:
                truth["invitation"][i] = notify(canvas, top, config)
            if config.double and min(begin+1,begin+config.duration-1) <= i < begin+config.duration+2:
                truth["second"][i] = notify(canvas, 306 if top != 296 else 465, config, True)
            yield canvas
    if dst is not None:
        write_video(dst, stream())
    else:
        for _ in stream():
            pass
    return truth


def grade(path, truth):
    """A fully black text interior is the target. Visibility is not legibility."""
    names = [n for n in truth if n != 'heading']
    exposed = {n: [] for n in names}
    covered_heading = []
    with engine._video(path) as cap:
        for i in range(COUNT):
            ok, frame = cap.read()
            if not ok:
                raise ValueError("The test export is incomplete.")
            for name, boxes in truth.items():
                if i not in boxes:
                    continue
                x,y,u,v = boxes[i]
                region = frame[y:v,x:u]
                if name == "heading":
                    if np.mean(region.max(axis=2) <= 35) > .05:
                        covered_heading.append(i)
                elif region.max() > 35:
                    exposed[name].append(i)
    return dict(exposed=exposed, headingObscured=covered_heading,
                leaked=sorted({i for times in exposed.values() for i in times}))


def render_and_check(src, dst, masks, progress, phrases=()):
    report = engine.export(src,dst,masks,lambda p,m:progress(int(.35*p),m))
    if not report['failedFrames']:
        report["audit"] = residual.inspect(dst,phrases,lambda p,m:progress(35+int(.65*p),m))
    return report


def run(folder, config, progress=lambda *args: None):
    folder.mkdir(exist_ok=True,parents=True)
    src, first, fixed = [folder/(v+".mp4") for v in ("source","first","fixed")]
    progress(1, "Creating a fictional recording")
    truth = generate(src,config)
    scan = engine.scan(src, [], lambda p,m:progress(3+int(p*.31),m))
    before = render_and_check(src,first,scan['masks'],lambda p,m:progress(34+int(.32*p),m))
    if before['failedFrames']:
        raise ValueError("Initial export failed a mask check.")
    before["score"] = grade(first, truth)
    patches = before["audit"]["findings"]
    after = None
    if patches:
        after = render_and_check(src,fixed,scan['masks']+patches,
                                 lambda p,m:progress(66+int(.33*p),m))
        if after['failedFrames']:
            raise ValueError("Repaired export failed a mask check.")
        after["score"] = grade(fixed, truth)
    focus = {n: list(b.values())[0] for n,b in truth.items() if n in ('invitation','second')}
    return dict(config=config.model_dump(),before=before,after=after,focus=focus,
                scan=scan,frames=COUNT)

