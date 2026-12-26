"""Generate synthetic stimuli in local Chrome. Use pinned CodeMirror / Tabulator for two scenes.
Run only to regenerate in a clean directory. Standard scoring uses the shipped input MP4s.
"""
from lock import HERE,check
from pathlib import Path
import argparse, random, subprocess, tempfile, hashlib, json
from playwright.sync_api import sync_playwright
import imageio_ffmpeg
N=48
rng=random.Random(check()['seed'])
def mark(kind,text):
    return f'<span data-field="{kind}">{text}</span>'
def panel(x,y,w,body,style=''):
    return f'<div style="position:absolute;left:{x}px;top:{y}px;width:{w}px;{style}">{body}</div>'
def values():
    nums=rng.sample(range(100000,999999),8)
    return [str(x) for x in nums]
nums=values()
def cases():
    for j,(topic,kind) in enumerate([('Your verification code','otp'),('Ticket number','control')]):
        yield ('access' if j==0 else 'ticket', 'Sign-in panel' if j==0 else 'Ticket panel',
         '#edf0f5',panel(330,76,540,'<b>NORTHLINE</b><hr><h2>View your request</h2>'+mark('email','lou.park@example.org')+
         '<section class="flash">'+topic+'<h1>'+mark(kind,nums[0])+'</h1></section>'+
         panel(40,406,411,mark('control','Return to account'),'font-size:17px;color:#373596'),
         'background:white;border-radius:16px;padding:40px;height:409px;box-shadow:0 18px 44px #cfd4df'), '',18)
    yield 'editor','CodeMirror editor','#fff',panel(0,0,1240,'Workspace &nbsp; / &nbsp; Contact checklist &nbsp; / &nbsp; draft.txt','background:#202d42;color:white;padding:20px')+panel(20,100,1170,'<div id="code"></div>')+panel(789,533,382,'<aside class="flash">Reviewer added<br>'+mark('email','quinn@example.com')+'</aside>'), 'cm',3
    yield 'table','Tabulator grid','#f5f9ff',panel(100,65,1110,'<h2>Supplier directory</h2><div id="grid"></div><br>'+mark('control','Page 1 of 9'))+panel(707,421,430,'<aside class="flash" style="font-size:18px">New contact<br>'+mark('phone','+1 415 555 0129')+'</aside>'), 'table',11
    yield 'calendar','Calendar invite','#fff',panel(0,0,214,'<b>ALMANAC</b><br><br>Today<br>Day<br>Week<br>Month','height:720px;padding:32px;background:#182a43;color:white;line-height:2')+panel(330,45,810,'<h2>Thursday, July 16</h2><hr>'+mark('control','Design critique')+'<p>11:30 am &ndash; 12:00 pm</p><section style="background:#eef4ff">Guests<br>'+mark('email','terry.d@example.net')+'</section><p>Notes and files</p>')+panel(848,80,379,'<aside class="flash" style="font-size:16px">Invitation forwarded<br>'+mark('email','sana+dev@example.com')+'</aside>'),'move',1
    yield 'receipt','Compressed receipt','#ece6d8',panel(296,36,584,'<h2>Payment received</h2>Receipt &nbsp; '+mark('control',nums[3])+'<hr>Canvas backpack &nbsp; &nbsp; &nbsp; $49.00<hr>Customer contact<br>'+mark('phone','(212) 555-0198')+'<p>Send invoice to</p><b style="font-size:15px">'+mark('email','ria.smith@example.org')+'</b><p class="flash">Order reference &nbsp; '+mark('control',nums[4])+'</p>','background:#fffcf6;padding:46px;font:20px/1.5 Georgia;height:519px'),'compressed',15
    yield 'chat','Dark messenger','#1a2234',panel(46,42,865,'<b style="color:#83c6f5"># &nbsp; Studio</b><hr><h3>Operations</h3>'+mark('control','Release 2.7.0.1')+'<p>Invites go to</p>'+mark('email','jamie+ops@example.org')+'<p>Thanks, on it!</p>','color:#f3f7ff;font-size:18px')+panel(734,82,411,'<aside class="flash">Your sign-in code<br><strong style="font-size:25px">'+mark('otp',nums[6][:3]+' '+nums[6][3:])+'</strong></aside>'),'move',7
    yield 'phone','Portrait settings','#384253',panel(446,0,314,'<small>9:41 &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; ONLINE</small><h2>Account details</h2><hr>Email address<p style="font-size:14px;color:#687890">'+mark('email','hello.rin@example.net')+'</p><hr>Employee ID<p>'+mark('identifier','ZX-'+nums[7])+'</p><hr>Device name<p>'+mark('control','Blue laptop')+'</p><section class="flash" style="padding:12px">Saved changes</section>','font-size:17px;background:white;padding:36px;height:720px'),'compressed',4

def record(page,modules,case,folder):
    cid,title,bg,body,mode,duration=case
    html='''<!doctype html><meta charset="utf-8"><style>
    body{margin:0;font:22px/1.45 "Segoe UI",sans-serif;color:#172c48;overflow:hidden}
    hr{margin:22px 0;border:0;border-top:1px solid #acbac8}
    h1{margin:7px 0;letter-spacing:4px}section{background:#f4f4fa;padding:21px;margin-top:22px;border-radius:12px}
    aside{background:#394564;color:white;padding:24px;border-radius:14px;box-shadow:0 8px 18px #02081c23}
    .flash{visibility:hidden}.CodeMirror{font:19px/1.8 Consolas,monospace!important}
    </style><body style="background:BG"><main>'''.replace('BG',bg)+body+'</main></body>'
    page.set_content(html)
    if mode=='cm':
        page.add_style_tag(path=modules/'codemirror/lib/codemirror.css')
        page.add_script_tag(path=modules/'codemirror/lib/codemirror.js')
        page.evaluate(r"""() => {
          const editor=CodeMirror(document.getElementById('code'),{lineNumbers:true,readOnly:'nocursor',
          value:'Prepare handoff\n\nSupport hours\n09.00 to 18.00\n\nContact\nsky.meyer@example.net\n\nArchitecture notes\nVersion 1.4.2.0'});
          editor.setSize(1180,490);
          editor.markText({line:6,ch:0},{line:6,ch:21},{className:'targetMail'});
          editor.markText({line:9,ch:0},{line:9,ch:15},{className:'targetVer'});
          editor.refresh()
        }""")
        page.locator('.targetMail').evaluate("e=>e.dataset.field='email'")
        page.locator('.targetVer').evaluate("e=>e.dataset.field='control'")
    if mode=='table':
        page.add_style_tag(path=modules/'tabulator-tables/dist/css/tabulator.min.css')
        page.add_script_tag(path=modules/'tabulator-tables/dist/js/tabulator.min.js')
        page.evaluate("""() => {new Tabulator('#grid',{layout:'fitColumns',rowHeight:44,
            columns:['Company','Email','City','Status'].map(field=>({field,title:field})),
            data:[{Company:'Arc Lamp',Email:'vendor@example.net',City:'Toronto',Status:'In progress'},
            {Company:'Eastside',Email:'lynn@example.org',City:'Paris',Status:'Open'},
            {Company:'Star Paper',Email:'ops@example.com',City:'Denver',Status:'Confirmed'}]})}""")
        page.wait_for_selector('.tabulator-cell[tabulator-field="Email"]')
        page.locator('.tabulator-cell[tabulator-field="Email"]').evaluate_all("els=>els.forEach(e=>e.dataset.field='email')")
    start=12 if cid in ('access','ticket') else rng.randint(7,24)
    def state(n):
        return (start<=n<start+duration, min(6,n//4)*13 if mode=='move' else 0)
    seq=[state(i) for i in range(N)]
    frames={}
    with tempfile.TemporaryDirectory() as work:
        d=Path(work)
        for i,(flash,motion) in enumerate(dict.fromkeys(seq)):
            page.evaluate("""([flash,dy])=>{ document.querySelector('main').style.transform='translateY(-'+dy+'px)';
            document.querySelectorAll('.flash').forEach(e=>e.style.visibility=flash?'visible':'hidden')}""",[flash,motion])
            targets=page.evaluate("""() => Array.from(document.querySelectorAll('[data-field]')).filter(e=>getComputedStyle(e).visibility==='visible').map(e=>{
              let r=document.createRange();r.selectNodeContents(e);let {x,y,right,bottom}=r.getBoundingClientRect();
              return {kind:e.dataset.field,box:[Math.floor(x),Math.floor(y),Math.ceil(right),Math.ceil(bottom)],
                rgb:getComputedStyle(e).color.match(/[0-9]+/g).slice(0,3).map(Number)}
            })""")
            assert targets and all(0<=v<=(1280 if j%2==0 else 720) for t in targets for j,v in enumerate(t['box']))
            frames[(flash,motion)]=(page.screenshot(),targets)
        movie=folder/(cid+'.mp4')
        ff=[imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-y','-f','image2pipe','-c:v','png','-framerate','24','-i','-',
            '-c:v','libx264','-threads','4','-preset','veryfast','-crf','32' if mode=='compressed' else '18','-pix_fmt','yuv420p','-movflags','faststart',str(movie)]
        subprocess.run(ff,input=b''.join(frames[s][0] for s in seq),check=True)
        return dict(id=cid,title=title,mode=mode,duration=duration,start=start,sha256=hashlib.sha256(movie.read_bytes()).hexdigest(),
                    targets=[frames[s][1] for s in seq])
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument("modules",type=Path)
    a.add_argument("--out",type=Path,default=HERE/'inputs')
    args=a.parse_args()
    args.out.mkdir(exist_ok=False)
    with sync_playwright() as p:
        b=p.chromium.launch(channel='chrome',headless=True)
        page=b.new_page(viewport=dict(width=1280,height=720),offline=True)
        page.set_default_timeout(6000)
        clips=[]
        for case in cases():
            clips.append(record(page,args.modules,case,args.out))
            print(case[0],flush=True)
        (args.out/'annotations.json').write_text(json.dumps(clips,separators=(',',':')))
        b.close()