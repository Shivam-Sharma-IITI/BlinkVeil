"""Secondary diagnostic for black boxes vs codec changes. Preserve the frozen scores.
Run after score.py. The optional corrected export is graded separately.
"""
import sys,json,hashlib
import numpy as np
from score import HERE,read,source,grade,check
from pathlib import Path
def compare(clip,movie):
    src=HERE/'inputs'/(clip['id']+'.mp4')
    assert hashlib.sha256(src.read_bytes()).hexdigest()==clip['sha256']
    tape=source(movie)
    records=[]
    for n,orig in enumerate(source(src)):
        out=next(tape)
        for t in clip['targets'][n]:
            if t['kind']!='control':continue
            x,y,u,v=t['box']
            a,b=[f[y:v,x:u].max(2).astype(np.float64) for f in [orig,out]]
            # A solid rectangle over dark text should also darken the spaces
            # between letters. For light text on dark UI use the bright ink.
            light=a>160
            assert light.sum()>=14
            blackout=float(np.mean(b[light]<=48))
            A=a-a.mean();B=b-b.mean()
            similarity=float((A*B).sum()/max(1e-12,np.sqrt((A*A).sum()*(B*B).sum())))
            records.append((n,blackout,similarity))
    assert next(tape,None) is None
    return dict(confirmed=sorted({n for n,q,_ in records if q>.1}),
                minCorrelation=round(min(r for _,_,r in records),4),
                minBrightToBlack=round(min(q for _,q,_ in records),4),
                maxBrightToBlack=round(max(q for _,q,_ in records),4))
if __name__=='__main__':
    check()
    data=read(HERE/'inputs'/'annotations.json')
    if len(sys.argv)>1:
        clip=next(x for x in data if x['id']=='editor')
        file=Path(sys.argv[1])
        first=grade(clip,file)
        result=compare(clip,file)
        result.update(exposedFrames=len(first['exposed']),originalControlFlags=len(first['masked']))
        print('Manual correction, excluded from scores:',result)
        (HERE/'manual-check.json').write_text(json.dumps(result,indent=2))
        assert not first['exposed'] and not result['confirmed']
    else:
        report=read(HERE/'report.json')
        facts={}
        for key in ['first','cleanroom']:
            rows=[]
            for clip,r in zip(data,report['clips']):
                cid=clip['id']
                assert cid==r['id']
                movie=(HERE/'blinkveil'/(cid+'.mp4') if key=='first' else
                       HERE/'cleanroom'/read(HERE/'cleanroom'/(cid+'.json'))['video'])
                c=compare(clip,movie)
                c.update(id=cid,flags=len(r[key]['masked']))
                if c['flags'] or c['confirmed']:
                    print(key,cid,'raw',c['flags'],'checked',len(c['confirmed']),'min correlation',c['minCorrelation'],
                          'bright-to-black',c['minBrightToBlack'],c['maxBrightToBlack'])
                rows.append(c)
            facts[key]=dict(frames=sum(len(c['confirmed']) for c in rows),clips=rows)
        (HERE/'control-audit.json').write_text(json.dumps(facts,indent=2))
