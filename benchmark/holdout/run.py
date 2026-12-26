"""Run the regular local pipeline. Input names and hashes are the only annotations used."""
import sys,json,hashlib,tempfile,time
from pathlib import Path
from lock import HERE,ROOT,check
sys.path.insert(0,str(ROOT))
import engine,lab
check()
base=HERE/'inputs'
dst=HERE/'blinkveil'
dst.mkdir(exist_ok=True)
def quiet(*a):pass
clock=time.monotonic
for name,digest in [(r['id'],r['sha256']) for r in json.loads((base/'annotations.json').read_bytes())]:
    movie=base/(name+'.mp4')
    assert hashlib.sha256(movie.read_bytes()).hexdigest()==digest
    info=dst/(name+'.json')
    if info.exists():continue
    with tempfile.TemporaryDirectory() as d:
        norm=Path(d)/'n.mp4'
        t=clock()
        count=engine.normalize(movie,norm)
        assert count==48
        scan=engine.scan(norm,[],quiet)
        scan_time=clock()-t
        first=lab.render_and_check(norm,dst/(name+'.mp4'),scan['masks'],quiet)
        first_time=clock()-t
        assert not first['failedFrames']
        patches=first["audit"]["findings"]
        fixed=None
        if patches:
            fixed=lab.render_and_check(norm,dst/(name+'-fixed.mp4'),scan['masks']+patches,quiet)
            assert not fixed['failedFrames']
        result=dict(scan=scan,first=first,fixed=fixed,scanTime=round(scan_time,2),elapsed=round(first_time,2),total=round(clock()-t,2))
        info.write_text(json.dumps(result,indent=2))
        print(name,scan['stats']['sampled'],len(patches),result['total'],flush=True)