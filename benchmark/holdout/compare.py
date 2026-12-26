"""Run Cleanroom AI Video Redactor's normal web UI in isolated Chrome, black box defaults.
Supply a local checkout with vendor assets already built. Runs only on loopback.
"""
from pathlib import Path
import sys,subprocess,os,time,json,hashlib
from playwright.sync_api import sync_playwright
from lock import HERE,check
base=Path(sys.argv[1]).resolve()
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=base,text=True).strip()
assert commit=='6cfaadd80ac356e1de830da3cd61464c3c087a79', commit
check()
files=HERE/'inputs'
out=HERE/'cleanroom'
out.mkdir(exist_ok=True)
server=subprocess.Popen(['node','node_modules/@cleanroom-ai/core/scripts/serve.mjs','.'],cwd=base,
    env={**os.environ,'PORT':'18863'},stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
url='http://127.0.0.1:18863/'
def now():return time.monotonic()
try:
    assert url[:-1] in server.stdout.readline().decode()
    with sync_playwright() as p:
        b=p.chromium.launch(channel='chrome',headless=True)
        page=b.new_page(viewport=dict(width=1440,height=960),accept_downloads=True)
        page.route("**/*",lambda r:r.continue_() if r.request.url.startswith((url,'data:','blob:')) else r.abort())
        page.on('pageerror',lambda e:print(str(e)[:120],flush=True))
        page.on('console',lambda m:print(m.text[:150],flush=True) if m.type=='error' else None)
        page.set_default_timeout(90000)
        page.goto(url)
        page.locator('#engine[data-kind=ok], #engine[data-kind=error]').wait_for()
        print('Ready',page.locator('#engine').inner_text(),flush=True)
        assert page.locator('#engine').get_attribute('data-kind')=='ok'
        for row in json.loads((files/'annotations.json').read_bytes()):
            name=row['id']
            log=out/(name+'.json')
            if log.exists():continue
            src=files/(name+'.mp4')
            assert hashlib.sha256(src.read_bytes()).hexdigest()==row['sha256']
            t=now()
            page.locator('#file').set_input_files(src)
            page.locator('#status[data-kind=ok], #status[data-kind=warn], #status[data-kind=error]').wait_for()
            status=page.locator('#status').inner_text()
            print(name,status,flush=True)
            assert page.locator('#status').get_attribute('data-kind') in ('ok','warn')
            tracks=page.locator('#tracks li .name').all_inner_texts()
            scan=now()-t
            assert page.get_by_label("Black box",exact=False).first.is_checked()
            page.locator('#export').click(force=True)
            page.locator('#verify').filter(has_text=__import__('re').compile('Verified|Verification found')).wait_for()
            elapsed=now()-t
            verify=page.locator('#verify').inner_text()
            with page.expect_download() as get:
                page.locator('#download').click()
            dl=get.value
            dst=out/(name+Path(dl.suggested_filename).suffix)
            dl.save_as(dst)
            print(dst.name,verify,round(elapsed,1),flush=True)
            log.write_text(json.dumps(dict(commit=commit,chrome=b.version,scan=round(scan,2),elapsed=round(elapsed,2),tracks=tracks,status=status,verify=verify,video=dst.name),indent=2))
            page.locator('#reset').click()
        b.close()
finally:
    server.terminate()
    server.wait()