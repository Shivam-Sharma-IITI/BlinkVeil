"""Independently decode and score the shipped test movies without OCR.

Switch --labels records the reference geometry at generation time, so that a
reviewer with a different system font can independently grade the same pixels.
Switch --schedule also compares the current independent candidate selection.
"""
import json
from pathlib import Path
import sys
import numpy as np
from build_lab import ROOT,settings
from lab import generate, COUNT
from tracking import positions
import engine
import residual

BASE = Path(__file__).resolve().parent
LABELS = BASE/"benchmark"/"trial-boxes.json"


def verify_movie(movie, labels, masks, report):
    expected = report["score"]
    lost = {name:[] for name in labels if name!="heading"}
    heading,failed,masked=[],[],0
    plan=[[] for _ in range(COUNT)]
    for m in masks:
        for i,rect in positions(m,engine.W,engine.H):
            plan[i].append(rect)
    with engine._video(movie) as stream:
        for i in range(COUNT):
            ok,frame=stream.read()
            if not ok:
                raise ValueError("Missing frame")
            for name,boxes in labels.items():
                rect=boxes.get(str(i))
                if not rect:
                    continue
                x,y,u,v=rect
                black=frame[y:v,x:u].max(axis=2)<=35
                if name=="heading":
                    if black.mean()>.05:
                        heading.append(i)
                elif not np.all(black):
                    lost[name].append(i)
            if plan[i]:
                masked+=1
                if any(frame[y+3:v-3,x+3:u-3].max()>35 for x,y,u,v in plan[i]):
                    failed.append(i)
        assert not stream.grab(),movie
    leaks=sorted(set(i for values in lost.values() for i in values))
    assert (lost,heading,leaks)==(expected["exposed"],expected["headingObscured"],expected["leaked"]),movie
    assert (masked,failed)==(report["maskedFrames"],report["failedFrames"]),movie
    assert masked-len(failed)==report["verifiedFrames"],movie
    return len(leaks),len(heading),masked


def verify():
    if "--labels" in sys.argv:
        boxes={name:generate(None,cfg) for name,cfg in settings()}
        LABELS.write_text(json.dumps(boxes,separators=(',',':')),encoding='utf-8')
    boxes=json.loads(LABELS.read_bytes())
    summary=[]
    for name,config in settings():
        folder=ROOT/name
        result=json.loads((folder/"result.json").read_bytes())
        assert config.model_dump()==result['config'],name
        before,after=result['before'],result['after']
        masks=result['scan']['masks']
        source=boxes[name]
        a,h,n=verify_movie(folder/"first.mp4",source,masks,before)
        b,t=a,h
        if after:
            b,t,_=verify_movie(folder/"fixed.mp4",source,masks+before["audit"]["findings"],after)
        if "--schedule" in sys.argv:
            for report,file in ((before,"first"),(after,"fixed")):
                if not report:
                    continue
                _,events,repeats=residual._candidates(folder/(file+'.mp4'),lambda *args:None)
                if len(events)!=report["audit"]["candidates"] or repeats!=report["audit"]["translated"]:
                    print("Schedule changed",name,file,len(events),report["audit"]["candidates"],flush=True)
        summary.append(dict(case=name,before=a,after=b,headingBefore=h,headingAfter=t,checked=n))
    for group in [summary[:24],summary[24:]]:
        print(len(group),"recordings",sum(r['checked'] for r in group),"masked frames in first exports")
        for k in ("before","after","headingBefore","headingAfter"):
            print(k,sum(bool(r[k]) for r in group),"clips",sum(r[k] for r in group),"frames")
    return summary


if __name__=="__main__":
    verify()
