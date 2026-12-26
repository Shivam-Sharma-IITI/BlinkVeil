"""Recheck the original dark helpdesk case. Uses prior files and newly exported pixels."""
from pathlib import Path
import json,sys,tempfile
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parents[1]))
import engine,lab
fields={'main email':(0,60,47,310,211,332),'phone':(0,60,48,443,207,465),
        'sign-in code':(10,34,802,158,890,184),'flash email':(43,46,701,596,857,611),
        'control: Reply to':(0,60,47,268,107,285)}
def grade(p):
    visible={k:0 for k in fields}
    with engine._video(p) as cap:
        for i in range(60):
            ok,f=cap.read()
            assert ok
            for k,(s,e,x,y,u,v) in fields.items():
                if s<=i<e and f[y:v,x:u].max()>140:visible[k]+=1
    return visible
def render():
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"working.mp4"
        quiet=lambda *a:None
        assert engine.normalize(H/'source.mp4',p)==60
        scan=engine.scan(p,[],quiet)
        report=lab.render_and_check(p,H/'current.mp4',scan['masks'],quiet)
        (H/'current.json').write_text(json.dumps(dict(scan=scan,report=report),indent=2))
if __name__=='__main__':
    if '--render' in sys.argv:render()
    v={k:grade(H/(k+'.mp4')) for k in ('source','previous','current')}
    print(v)
    assert v['source']=={k:b-a for k,(a,b,*_) in fields.items()}
    assert list(v['current'].values())==[0,0,0,0,60]
    (H/'visible.json').write_text(json.dumps(v,indent=2))