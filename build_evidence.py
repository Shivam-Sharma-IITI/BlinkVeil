"""Bundle only fictional assets. No paths, imported material or network dependencies."""
import base64,json
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parent
B=ROOT/'benchmark'
OUT=ROOT/'static'/'evidence.js'

def uri(p):
    kind='webm' if p.suffix=='.webm' else 'mp4'
    return 'data:video/'+kind+';base64,'+base64.b64encode(p.read_bytes()).decode()
def read(p):return json.loads(p.read_bytes())
def crop(path,roi,index):
    # Sequential decode mirrors the scorer and avoids browser keyframe rounding.
    cap=cv2.VideoCapture(str(path))
    for _ in range(index+1):
        ok,f=cap.read()
        assert ok
    cap.release()
    x,y,u,v=roi
    w=max(275,u-x+38,round((v-y+18)*636/124))
    h=round(w*124/636)
    a=max(0,min(1280-w,(x+u-w)//2))
    b=max(0,min(720-h,(y+v-h)//2))
    ok,png=cv2.imencode('.png',f[b:b+h,a:a+w])
    assert ok
    return 'data:image/png;base64,'+base64.b64encode(png).decode()
def jpg(frame):
    ok,data=cv2.imencode('.jpg',frame,[cv2.IMWRITE_JPEG_QUALITY,94])
    assert ok
    return 'data:image/jpeg;base64,'+base64.b64encode(data).decode()
def main():
    data=read(B/'trail.json')
    cap=cv2.VideoCapture(str(B/'trail.mp4'))
    for m in data['masks']:
        cap.set(cv2.CAP_PROP_POS_FRAMES,m['at'])
        ok,frame=cap.read()
        assert ok
        m['still']=jpg(frame)
        m['crop']=jpg(frame[428:489,210:501])
    cap.release()
    help=B/'helpdesk'
    result=dict(trail=data,help={n:uri(help/(n+'.mp4')) for n in ['source','previous','current']},
                helpVisible=read(help/'visible.json'))
    folder=B/'holdout'
    if (folder/'report.json').exists():
        report=read(folder/'report.json')
        report['controlAudit']=read(folder/'control-audit.json')
        for row,labels in zip(report['clips'],read(folder/'inputs'/'annotations.json')):
            assert row['id']==labels['id']
            targets=labels['targets']
            # Inspect a named case, including our false positive, on its original frame.
            e=row['first']['details'] or row['cleanroom']['details']
            missed=next((x for x in e if x[1]!='control'),None)
            if missed or e:
                at,kind,box,_=missed or e[0]
            else:
                at=labels['start']
                i=next((v for v in targets[at] if v['kind']=='control' and row['id']=='ticket'
                    or v['kind']=='phone' and row['id'] in ('table','receipt')),targets[at][0])
                kind,box=i['kind'],i['box']
            row.update(at=at,kind=kind,box=box)
        from app import strip
        import shutil
        # The user can review the version-number mistake with the actual editor.
        wrong=read(folder/'blinkveil'/'editor.json')['scan']
        (B/'version.json').write_text(json.dumps(dict(**wrong,frames=48),indent=2))
        shutil.copyfile(folder/'inputs'/'editor.mp4',B/'version.mp4')
        strip(B/'version.mp4',48,B/'version.jpg')
        for row in report['clips']:
            k=row['id']
            c=folder/'cleanroom'
            a=folder/'blinkveil'
            r=a/(k+'-fixed.mp4')
            originals=dict(source=folder/'inputs'/(k+'.mp4'),cleanroom=c/read(c/(k+'.json'))['video'],
                           first=a/(k+'.mp4'))
            row['media']={v:uri(path) for v,path in originals.items()}
            row['crops']={v:crop(path,row['box'],row['at']) for v,path in originals.items()}
            if r.exists():row['media']['repaired']=uri(r)
        result['report']=report
    OUT.write_text('const proofData='+json.dumps(result,separators=(',',':'))+';\n',encoding='utf-8')
    print(OUT.name,OUT.stat().st_size)
if __name__=='__main__':main()
