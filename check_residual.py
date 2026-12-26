"""Separate change-detector calibration with synthetic candidate exports.

No first-pass masks here. A detection counts when a finding of the right
category covers the target center during its visible interval. Full coverage
requires the actual output after applying the patches to cover every labeled
text interior. Includes easy controls, lookalikes, and deliberately hard cases.
"""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import engine
import lab
import residual

CASES=[
    ('dark developer log',18,True,5,5,'dina@example.net','email'),
    ('light status bar',15,False,7,4,'inbox@example.org','email'),
    ('one frame on dark',23,True,10,1,'lucas@example.com','email'),
    ('phone',23,False,5,8,'+1 (202) 555-0137','phone'),
    ('path in console',21,True,7,6,'/home/alex/work/notes.txt','path'),
    ('long banner',23,False,5,19,'jay@example.org','email'),
    ('at start',22,False,0,6,'fern@example.net','email'),
    ('at end',22,False,25,7,'lee@example.org','email'),
    ('save result',17,False,7,6,'Changes saved','control'),
    ('release version',21,True,8,7,'Release 2.11.4','control'),
    ('build number',19,True,4,8,'Build 1207 passed','control'),
    ('empty label',23,False,5,9,'Email address','control'),
    ('four-part version',20,False,8,10,'Release 2.11.4.9','control'),
    ('tiny low contrast',10,False,12,2,'lena@example.org','email'),
    ('moving text',21,False,7,8,'nora@example.org','email'),
    ('one frame at end',19,True,31,1,'alex@example.com','email'),
    ('network address',19,False,9,5,'Server 192.0.2.21','ip'),
    ('build label',20,True,6,4,'Build 1.20.3.49','control'),
    ('different pale banner',12,False,3,1,'owen@example.net','email'),
    ('different dim banner',13,True,11,4,'zoe@example.org','email'),
]


def fixture(number, row, dst):
    name,size,dark,start,duration,text,expected=row
    bg,fg,box=('#0D1424','#F6F8FF','#2F405A') if dark else ('#F5F4F1','#1C2748','white')
    if name=='tiny low contrast':
        fg='#E6E7E8'
    if name=='different pale banner':
        fg='#DCDCDC'
    if name=='different dim banner':
        fg='#506483'
    page=Image.new('RGB',(1280,720),bg)
    d=ImageDraw.Draw(page)
    try:
        heading=ImageFont.truetype("segoeui.ttf",31)
        face=ImageFont.truetype('consola.ttf' if dark else 'segoeui.ttf',size)
    except OSError:
        heading,face=lab.font(31),lab.font(size)
    d.text((46,40),'Release notes',fill='#93A0C3',font=heading)
    labels={}
    def movie():
        for i in range(32):
            if not start<=i<start+duration:
                yield page
                continue
            y=555-(number%4)*75
            if name=='moving text':
                y-=(i-start)*9
            banner=page.copy()
            d=ImageDraw.Draw(banner)
            d.rounded_rectangle((62,y,562,y+62),9,fill=box,outline='#8190A3')
            d.text((84,y+13),text,font=face,fill=fg)
            a,b,c,e=d.textbbox((84,y+13),text,font=face)
            labels[i]=(a+1,b+1,c-1,e-1)
            yield banner
    lab.write_video(dst,movie())
    return labels


def evaluate(number, row, root):
    src,out=root/'recording.mp4',root/'repaired.mp4'
    truth=fixture(number,row,src)
    audit=residual.inspect(src)
    found=audit["findings"]
    def covers(m,i):
        x,y,u,v=truth[i]
        return m["kind"]==row[-1] and m["start"]<=i<m["end"] and (
            m["x"]<=(x+u)/2<m["x"]+m["w"] and m["y"]<=(y+v)/2<m["y"]+m["h"])
    detected=any(covers(m,i) for m in found for i in truth)
    result=dict(case=row[0],expected=row[-1],flagged=[f['kind'] for f in found],reads=audit["reads"],
                visibleFrames=len(truth),skipped=audit['skipped'])
    if row[-1]=="control":
        result['falseAlarm']=bool(found)
    else:
        missed=len(truth)
        if found:
            report=engine.export(src,out,found,lambda *a:None)
            if report['failedFrames']:
                raise ValueError("Invalid mask")
            with engine._video(out) as cap:
                for i in range(32):
                    ok,frame=cap.read()
                    assert ok
                    if i in truth:
                        x,y,u,v=truth[i]
                        missed-=int(np.max(frame[y:v,x:u])<=35)
        result.update(detected=detected,exposedAfter=missed)
    return result


if __name__=='__main__':
    rows=[]
    with TemporaryDirectory() as folder:
        for i,row in enumerate(CASES):
            data=evaluate(i,row,Path(folder))
            print(data['case'], data['flagged'], data.get("exposedAfter","control"), flush=True)
            rows.append(data)
    dest=Path(__file__).parent/"benchmark"/"residual.json"
    dest.write_text(json.dumps(rows,indent=2),encoding='utf-8')
