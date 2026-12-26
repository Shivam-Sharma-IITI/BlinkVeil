"""Run against a disposable local BlinkVeil server, or the single-file demo with networking disabled."""
import json,sys,os
from pathlib import Path
from playwright.sync_api import sync_playwright
url=sys.argv[1]
offline=not url.startswith('http://127.0.0.1:')
if offline:url=Path(url).resolve().as_uri()
dest=Path(os.getenv("BV_UI_ARTIFACTS","ui-artifacts"))
dest.mkdir(exist_ok=True)
hits={}
with sync_playwright() as pw:
    b=pw.chromium.launch(channel="chrome",headless=True)
    p=b.new_page(viewport=dict(width=1366,height=768),offline=offline)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)[:110]))
    p.on('console',lambda m:errors.append(m.text[:100]) if m.type=='error' else None)
    p.on('request',lambda r:errors.append(r.url[:65]) if offline and r.url.startswith('http') else None)
    p.set_default_timeout(14000)
    click=lambda q:p.locator(q).click()
    def wait(test):
        p.wait_for_function('() => !!('+test+')')
    def shot(stem,point=None):
        p.mouse.move(1,1)
        p.wait_for_timeout(190)
        if point:hits[stem]=p.locator(point).bounding_box()
        p.screenshot(path=dest/(stem+'.png'))
    def crops():
        wait("document.querySelectorAll('[data-image] img').length===3 && Array.from(document.querySelectorAll('[data-image] img')).every(c=>c.complete&&c.naturalWidth>0)")
    try:
        p.goto(url)
        wait('document.querySelectorAll(".openEdge").length===3')
        # All bipartite graphs on 2+2 vertices. Verify the smallest achievable
        # residual edge count, then fewest new masks, with a brute-force oracle.
        result=p.evaluate("""()=>{
          let tests=0;
          for(let m=0;m<16;m++){
            const graph=[0,1,2,3].filter(i=>m&(1<<i)).map(i=>({groups:[i%2,2+(i>>1)]}));
            for(let state=0;state<1296;state++){
              const hidden=new Set(),known=new Set(),keep=new Set();
              for(let i=0;i<4;i++){
                const v=Math.floor(state/(6**i))%6;
                if(v===1||v===3)hidden.add(i);
                if([2,3,5].includes(v))known.add(i);
                if(v>=4)keep.add(i);
              }
              const cut=audienceCut(graph,hidden,known,keep);
              const evalPlan=p=>graph.filter(e=>e.groups.every(g=>known.has(g)||(!hidden.has(g)&&!p.has(g)))).length;
              const answer=evalPlan(cut.plan);
              if(answer!==cut.fixed.length||[...cut.plan].some(g=>known.has(g)||keep.has(g)||hidden.has(g)))return false;
              for(let bits=0;bits<16;bits++){
                 const test=new Set([0,1,2,3].filter(i=>bits&(1<<i)));
                 if([...test].some(g=>keep.has(g)))continue;
                 const score=evalPlan(test);
                 if(score<answer||score===answer&&test.size<cut.plan.size)return false;
              }
              tests++;
            }
          }
          return tests;
        }""")
        assert result==20736,result
        print(result,'constrained graph cases passed',flush=True)
        shot('board','#takePlan')
        click('[data-act="inspect"][data-g=g1]')
        wait("document.querySelector('.sourceStill').naturalWidth===1280")
        click('#backTrail')
        for width,height in [(320,760),(390,844),(671,880),(768,1024),(990,900),(1040,768),(1536,864)]:
            p.set_viewport_size(dict(width=width,height=height))
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"),width
            if width==390:p.screenshot(path=dest/'mobile.png',full_page=True)
        p.set_viewport_size(dict(width=1366,height=768))
        click('#takePlan')
        wait('trailState.hidden.size===1&&trailState.hidden.has("g4")')
        shot('cut','[data-scenario="1"]')
        click('[data-scenario="1"]')
        wait('document.querySelectorAll(".openEdge").length===3&&trailState.hidden.size===1')
        shot('remember','#takePlan')
        click('#takePlan')
        wait('trailState.hidden.size===4')
        shot('covered','[data-scenario="2"]')
        click('[data-scenario="2"]')
        wait('trailState.hidden.size===3 && !trailState.hidden.has("g4")')
        shot('solve','#applyTrail')
        click('[data-act=known][data-g=g1]')
        wait('document.querySelectorAll(".openEdge").length===1 && document.querySelector(".recommend").innerText.includes("conflict")')
        click('#undoPlan')
        click('#applyTrail')
        wait("frame===144&&clipId==='trail'&&active().length===3&&video.readyState>=2&&!video.seeking")
        assert p.evaluate("active().every(m=>m.start===m.first&&m.end===m.until)&&!masks.some(m=>on(m,144))")
        p.wait_for_timeout(3600)
        shot('tutorial','#audit')
        click('#audit')
        click('#audiencePlan')
        wait("trailState.live&&trailState.base.size===3&&document.querySelectorAll('.pixel').length===0")
        click('#applyTrail')
        click('#toggle')
        wait('active().length===4')
        click('#toggle')
        wait('!active().length')
        # Exercise real editing, using an intentionally shortened mask.
        p.evaluate("""()=>{masks[3].enabled=true;masks[3].end=153;render()}""")
        click('#audit');click('#audiencePlan');click('#takePlan');click('#applyTrail')
        wait("reviewState().remainingPairs===0&&masks.some(m=>m.kind==='manual'&&m.end===153&&m.enabled)")
        click('#undoTrail')
        wait("masks.length===4&&masks[3].end===153")
        click('#done');click('#backLab')
        wait("lv.readyState>=2&&$('labLoading').hidden")
        click('#proofTab');crops()
        assert p.locator('.negatives b').all_inner_texts()==['48 / 384','48 / 384']
        shot('results','[data-clip=editor]')
        click('#showRegression')
        wait("document.querySelectorAll('[data-hd]').length===4&&Array.from(document.querySelectorAll('[data-hd]')).every(c=>c.getContext('2d').getImageData(1,1,1,1).data[3]===255)")
        shot('helpdesk','#helpBack')
        click('#helpBack')
        for name in ['access','ticket','table','chat','phone','receipt','calendar','editor']:
            click('[data-clip='+name+']');crops()
        shot('version','#correctMask')
        click('[data-image=cleanroom]')
        wait("$('proofMovie').readyState>=2");click('#proofClose')
        click('#fullScores')
        with p.expect_download() as dl:click('#saveBench')
        report=json.loads(dl.value.path().read_bytes())
        assert report['totals']['first']['masked']==48 and 'data:video/' not in str(report)
        click('#benchBack')
        click('#correctMask');click('#replace')
        wait("clipId==='version'&&frame===24&&video.readyState>=2&&!video.seeking")
        p.wait_for_timeout(3650)
        shot('mistake','[data-switch=g2]')
        click('[data-switch=g2]')
        wait("active().length===2&&active().every(m=>m.kind==='email')")
        shot('review')
        click('#backLab');click('#trailDemo');click('#seeStress')
        wait("currentCase==='scroll-4-1'&&lv.readyState>=2&&!lv.seeking&&$('labLoading').hidden")
        shot('single','#detailsLab')
        click('#detailsLab')
        wait("document.querySelectorAll('[data-zoom]').length>0&&Array.from(document.querySelectorAll('[data-zoom]')).every(c=>c.getContext('2d').getImageData(1,1,1,1).data[3]===255)")
        shot('crop','#backTest')
        click('#backTest');shot('unfixed','#fixLab')
        click('#fixLab')
        wait("view==='fixed'&&lv.readyState>=2&&!lv.seeking&&$('labLoading').hidden")
        shot('fixed')
        (dest/'positions.json').write_text(json.dumps(hits,indent=2))
        assert not errors,errors[:3]
        print('Passed','offline' if offline else 'server',flush=True)
    except Exception:
        p.screenshot(path=dest/'failure.png')
        print(p.locator('body').inner_text()[:440],errors[:5],flush=True)
        raise
    finally:b.close()
