"""Build one offline file from local MP4s, their scans and the real editor."""
import base64
import json
from pathlib import Path
import re
import tempfile
import engine
from app import strip
from build_lab import settings, ROOT

BASE = Path(__file__).resolve().parent
STATIC = BASE/"static"

def uri(path,kind):
    return "data:"+kind+";base64,"+base64.b64encode(path.read_bytes()).decode("ascii")


def read(name):
    return (STATIC/name).read_text(encoding="utf-8")


def build(folder):
    samples, records = {}, {}
    for name in ("sample","trail","clues","editor","profile","scroll","version"):
        prefix=BASE/name if name=="sample" else BASE/"benchmark"/name
        data=json.loads(prefix.with_suffix(".json").read_bytes())
        data.setdefault("frames",288)
        movie,output=prefix.with_suffix(".mp4"),folder/(name+".mp4")
        result=engine.export(movie,output,data["masks"],lambda *args:None)
        if result["failedFrames"]:
            raise ValueError("Invalid reference export for "+name)
        samples[name]=dict(data,video=uri(movie,"video/mp4"),strip=uri(prefix.with_suffix(".jpg"),"image/jpeg"),
                           output=uri(output,"video/mp4"))
    for name,_ in settings():
        trial=ROOT/name
        data=json.loads((trial/"result.json").read_bytes())
        src=trial/"source.mp4"
        strip(src,data['frames'],folder/"s.jpg")
        media={k:uri(trial/(k+".mp4"),"video/mp4") for k in ("source","first","fixed")
               if k!="fixed" or data["after"]}
        records[name]=dict(data,media=media,strip=uri(folder/"s.jpg","image/jpeg"))
    html=read('index.html').replace('Local video redaction','Interactive preview')
    html=re.sub('<script src=.*?</script>','',html)
    html=html.replace('<meta charset="utf-8">','''<meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; font-src data:; img-src data: blob:; media-src blob: data:; base-uri 'none'; form-action 'none'">''')
    for name in ('editor','review','lab','trail'):
        css=read(name+'.css').replace('/static/inter.woff2',uri(STATIC/'inter.woff2','font/woff2'))
        html=html.replace('<link rel="stylesheet" href="/static/'+name+'.css">','<style>'+css+'</style>')
    html=html.replace('/static/blink.svg',uri(STATIC/'blink.svg','image/svg+xml'))
    scripts=['window.BLINKVEIL_REEL='+json.dumps(samples,separators=(',',':'))+
             ';window.BLINKVEIL_LAB='+json.dumps(records,separators=(',',':'))+
             ';for(const [k,d] of Object.entries(window.BLINKVEIL_LAB))window.BLINKVEIL_REEL[k]={...d.scan,frames:d.frames,strip:d.strip,video:d.media.source,output:d.media.first};',
             *[read(name+'.js') for name in ('icons','editor','review','lab','evidence','proof','trail')]]
    body='\n'.join('<script>'+s.replace('</script','<\\/script')+'</script>' for s in scripts)
    licenses='\n<!--\n'+read('inter-license.txt')+'\n'+read('lucide-license.txt')+'\n-->\n'
    target=BASE/"Try-BlinkVeil-2.1.html"
    target.write_text(html.replace('</body>',body+licenses+'</body>'),encoding="utf-8")
    print("Offline preview",target.stat().st_size,"bytes",flush=True)


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as folder:
        build(Path(folder))
