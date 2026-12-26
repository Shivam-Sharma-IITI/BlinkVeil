"""Score actual decoded exports using source glyphs; no OCR output or inferred mask coordinates."""
from lock import check,HERE
import sys,json,hashlib
from pathlib import Path
import cv2
import numpy as np
def read(p):return json.loads(p.read_bytes())
def source(p,n=48):
    cap=cv2.VideoCapture(str(p))
    assert cap.isOpened() and abs(cap.get(cv2.CAP_PROP_FPS)-24)<.05, p
    for i in range(n):
        ok,f=cap.read()
        assert ok and f.shape==(720,1280,3),(p,i)
        yield f
    assert not cap.grab(),p
    cap.release()

def grade(clip,dst=None):
    src=HERE/'inputs'/(clip['id']+'.mp4')
    assert hashlib.sha256(src.read_bytes()).hexdigest()==clip['sha256']
    frames=source(src)
    outputs=source(dst) if dst else None
    errors=[]
    counts={}
    for n,orig in enumerate(frames):
        out=next(outputs) if outputs else orig
        for item in clip['targets'][n]:
            k=item['kind']
            a,b,c,d=item['box']
            ink=np.mean(item['rgb'])
            roi=orig[b:d,a:c]
            # All controls and targets use dark ink on light or the reverse.
            # Sample interiors on the ink side of the midpoint, including fine glyphs.
            v=roi.mean(axis=2)
            edge=(np.median(v)+ink)/2
            mask=(v<edge) if ink<150 else (v>edge)
            assert mask.sum()>=14 and np.mean(mask)<.65,(clip['id'],k,n,ink,edge,mask.sum(),mask.size)
            # Exclude ink that was already below the black threshold in the encoded input.
            mask &= roi.max(axis=2)>48
            assert mask.sum()>=14,(clip['id'],k,n)
            shown=float((out[b:d,a:c].max(axis=2)[mask]>48).mean())
            counts.setdefault(k,dict(frames=0,hits=0))
            counts[k]['frames']+=1
            if (shown<.9-1e-10 if k=='control' else shown>.02):
                counts[k]['hits']+=1
                errors.append([n,k,item['box'],round(shown,4)])
    if outputs:assert next(outputs,None) is None
    exposed=sorted({i for i,k,*_ in errors if k!='control'})
    masked=sorted({i for i,k,*_ in errors if k=='control'})
    return dict(counts=counts,exposed=exposed,masked=masked,details=errors)
def summary(rows):
    s=dict(exposed=0,masked=0,seconds=0,skipped=0,counts={})
    for r in rows:
        for k,v in r['counts'].items():
            m=s['counts'].setdefault(k,dict(frames=0,hits=0))
            for f in m:m[f]+=v[f]
        s['seconds']+=r['seconds']
        for f in ('exposed','masked'):s[f]+=len(r[f])
        s['skipped']+=r.get('skipped',0)
    s['seconds']=round(s['seconds'],2)
    return s
if __name__=='__main__':
    f=check()
    results=[]
    for clip in read(HERE/'inputs'/'annotations.json'):
        code=clip['id']
        if '--inputs' in sys.argv:
            print(code,grade(clip)['counts'])
            continue
        cr=HERE/'cleanroom'
        bv=HERE/'blinkveil'
        comp=read(cr/(code+'.json'))
        assert comp['status'].startswith('Found ')
        ours=read(bv/(code+'.json'))
        one=ours['first']['audit']
        two=ours['fixed']['audit'] if ours['fixed'] else None
        first=grade(clip,bv/(code+'.mp4'))
        fixed=grade(clip,bv/(code+'-fixed.mp4')) if two else first
        rows=dict(id=code,title=clip['title'],frames=48,
            cleanroom=dict(**grade(clip,cr/comp['video']),seconds=comp['elapsed']),
            first=dict(**first,seconds=ours['elapsed'],skipped=one['skipped']),
            repaired=dict(**fixed,seconds=ours['total'],skipped=one['skipped']+(two['skipped'] if two else 0),patches=len(one['findings'])))
        results.append(rows)
        print(code,[(k,len(rows[k]['exposed']),len(rows[k]['masked'])) for k in ['cleanroom','first','repaired']])
    if results:
        summary_rows={k:summary([row[k] for row in results]) for k in ['cleanroom','first','repaired']}
        summary_rows['cleanroom'].pop('skipped')
        print(json.dumps(summary_rows,indent=1))
        (HERE/'report.json').write_text(json.dumps(dict(freeze=f,totals=summary_rows,clips=results),separators=(',',':')))
