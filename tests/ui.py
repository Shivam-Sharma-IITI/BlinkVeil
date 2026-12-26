"""Optional end-to-end tests. Usage: python tests/ui.py URL [--full].
Requires Playwright with Chrome. Point only at a disposable local instance
or the standalone preview. The fixture contains fictional sample data.
"""
from pathlib import Path
import os, sys
from playwright.sync_api import sync_playwright

arg = sys.argv[1]
url = arg if arg.startswith('http://127.0.0.1:') else Path(arg).resolve().as_uri()
pre = url.startswith('file:')
dest = Path(os.getenv("BV_UI_ARTIFACTS","ui-artifacts"))
dest.mkdir(exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome",headless=True)
    pg = b.new_page(viewport={"width":1366,"height":768},offline=pre)
    errors=[]
    pg.on("pageerror",lambda e:errors.append(str(e)[:150]))
    pg.on("console",lambda m:errors.append(m.text[:150]) if m.type=="error" else None)
    pg.on("request",lambda r:errors.append(r.url[:80]) if pre and r.url.startswith("http") else None)
    pg.set_default_timeout(12000)
    def click(sel):
        pg.locator(sel).click()
    def check(expr):
        for _ in range(100):
            if pg.evaluate("() => !!("+expr+")"):
                return
            pg.wait_for_timeout(100)
        raise AssertionError(expr)
    def shot(name):
        pg.screenshot(path=dest/(name+".png"),full_page=True)
    def ready():
        check("trial && lv.readyState>=2 && !lv.seeking && $('labLoading').hidden")
    try:
        pg.goto(url+'#stress')
        ready()
        # Exhaust every bipartite graph with three fields and three accounts.
        # Compare the editor's recommendation with a brute-force optimum.
        check("""(() => {
          for(let mask=0;mask<512;mask++){
            let edges=[];
            for(let j=0;j<9;j++)if(mask&(1<<j))edges.push({groups:[j%3,3+Math.floor(j/3)]});
            const cut=minimumCover(edges);
            if(!edges.every(e=>e.groups.some(v=>cut.has(v))))return false;
            for(let subset=0;subset<64;subset++){
              if(subset.toString(2).replaceAll('0','').length>=cut.size)continue;
              if(edges.every(e=>e.groups.some(v=>subset&(1<<v))))return false;
            }
          }
          const target={x:0,y:0,w:10,h:10}, left={...target,w:5};
          return covers(target,[left,{...left,x:5}]) && !covers(target,[left,{...left,x:6}]);
        })()""")
        check("moment===16 && $('exposed').textContent==='6'")
        shot("lab")
        click("#detailsLab")
        check("Array.from(document.querySelectorAll('[data-zoom]')).every(c=>c.getContext('2d').getImageData(0,0,1,1).data[3]===255)")
        shot("evidence")
        click("#backTest")
        click("#fixLab")
        ready()
        check("view==='fixed' && $('exposed').textContent==='0'")
        shot("fixed")
        click("#seeSource")
        ready()
        click("#seeFirst")
        ready()
        click("#motionOpts [data-val=still]")
        check("currentCase==='still-4-6'")
        ready()
        check("!trial.before.score.leaked.length")
        shot("still")
        click("#motionOpts [data-val=scroll]")
        check("currentCase==='scroll-4-6'")
        ready()
        click("#durationOpts [data-val='1']")
        check("currentCase==='scroll-4-1'")
        ready()
        check("trial.before.score.leaked.length===1")
        shot("single")
        click("#lNext");check("moment===17")
        click("#toLeak");check("moment===16")
        click("#resetLab")
        check("currentCase==='scroll-4-6'")
        ready()
        pg.set_viewport_size({"width":390,"height":844})
        shot("mobile")
        check("document.documentElement.scrollWidth<=390")
        pg.set_viewport_size({"width":1440,"height":900})
        click("#trailDemo")
        click("#applyTrail")
        check("clues.length===3 && reviewState().remainingPairs===3 && frame===144")
        click("#audit")
        check("document.querySelectorAll('.clueCrop').length===4 && Array.from(document.querySelectorAll('.clueCrop')).every(c=>c.getContext('2d').getImageData(0,0,1,1).data[3]===255)")
        shot("trail")
        click("#cut")
        check("active().length===1 && reviewState().remainingPairs===0 && reviewState().remaining===3")
        shot("cut")
        click("#undoTrail")
        check("active().length===0 && reviewState().remainingPairs===3")
        click("#public");click("#done")
        check("active().length===4")
        shot("editor")
        click("#backLab")
        click("#editTest");click("#replace")
        check("clipId==='test' && video.readyState>=2 && frame===16 && thumbnails.length===24")
        shot("editor-test")
        if "--full" in sys.argv:
            click("#backLab")
            click("#suite")
            check("document.querySelectorAll('[data-run]').length===24")
            shot("results")
            click("[data-run='scroll-10-12']")
            check("currentCase==='scroll-10-12'")
            ready()
            click("#advanced");click("[data-extra=muted]")
            check("currentCase==='muted'")
            ready()
            shot("hard")
            click("#toEditor")
            if not pre:
                click("#export");click("#render")
                pg.locator("#repair").wait_for(timeout=180000)
                shot("repair")
                check("document.querySelectorAll('[data-repair]').length===1")
                click("[data-see]")
                check("document.querySelector('#revealFinding canvas').getContext('2d').getImageData(0,0,1,1).data[3]===255")
                shot("repair-detail")
                click("#hideFinding")
                click("#repair")
                pg.locator("a[download]").wait_for(timeout=180000)
                check("$('modalTitle').textContent==='Repair checked'")
                shot("verified")
                for button,filename in [("#report","report.json"),("a[download]","fixed.mp4")]:
                    with pg.expect_download() as dl:
                        click(button)
                    dl.value.save_as(dest/filename)
                click("#close")
                if "--custom" in sys.argv:
                    click("#backLab");click("#advanced")
                    pg.locator("#adOffset").fill("6")
                    pg.locator("#adDuration").fill("3")
                    pg.locator("#adSize").fill("20")
                    pg.locator("#adContrast").select_option("dark")
                    pg.locator("#adPosition").select_option("bottom")
                    pg.locator("#adDouble").check()
                    click("#fresh")
                    pg.locator("#dialog").wait_for(state="hidden",timeout=180000)
                    ready()
                    check("!!liveKey && trial.config.double && trial.config.duration===3 && liveKey!==key")
                    shot("fresh")
                    click("#editTest");click("#replace")
                    check("key===liveKey && frames===40 && video.readyState>=2")
                    # Exercise the actual import endpoint with the project fixture.
                    file = Path(__file__).resolve().parents[1]/"static"/"trials"/"scroll-4-1"/"source.mp4"
                    pg.locator("#file").set_input_files(str(file))
                    pg.locator("#dialog").wait_for(state="hidden",timeout=180000)
                    check("!sample && !pending && frames===40 && video.readyState>=2 && masks.length>0")
                    click("#toggle")
                    click("#export")
                    pg.locator("#repair").wait_for(timeout=180000)
                    check("$('modal').innerText.includes('No masks selected') && !document.querySelector('a[download]')")
                    shot("unmasked")
            else:
                click("#export")
                check("document.querySelector('video.saved').readyState>=2")
        print("Passed", "preview" if pre else "server",flush=True)
    except Exception:
        shot("error")
        print("Page",pg.locator("body").inner_text()[:850],flush=True)
        raise
    finally:
        print("Errors",errors[:6],flush=True)
        b.close()
    assert not errors

