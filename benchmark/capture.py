"""Optional fixture recorder. Run from this folder with Chrome and CodeMirror installed."""
from pathlib import Path
import json
import subprocess
import sys

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
CM = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT/"node_modules"/"codemirror")

BASE = """<!doctype html><meta charset="utf-8"><style>
*{box-sizing:border-box}body{margin:0;color:#253657;background:#f1f4fa;font:22px Arial,sans-serif}
header{display:flex;align-items:center;padding:0 60px;background:#183257;color:white;height:78px;font-weight:bold}
header span{margin-left:auto;font-size:17px;color:#bdd6ff}
main{width:1000px;margin:38px auto;background:white;border:1px solid #d4dfed;border-radius:16px;padding:40px}
h1{font-size:30px;margin:0 0 30px}label{display:block;color:#4b6388;font-size:18px;margin-bottom:12px}
section{display:grid;grid-template-columns:1fr 1fr;gap:28px 36px}
[contenteditable]{border:1px solid #b7c7dc;border-radius:8px;padding:16px;min-height:60px}
button{border:none;background:#2459c4;color:white;border-radius:8px;padding:15px 22px;font:bold 17px Arial;cursor:pointer}
footer{border-top:1px solid #dfe8f4;margin-top:36px;padding-top:25px}
aside{position:absolute;top:20px;right:25px;background:#c2fee2;color:#10332d;font-size:22px;padding:18px 25px;border-radius:12px}
</style>"""


class Clip:
    def __init__(self, page, name):
        self.page, self.name, self.frames, self.labels = page, name, 0, []
        self.encoder = subprocess.Popen([
            imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-y", "-framerate", "24",
            "-f", "image2pipe", "-i", "pipe:0", "-an", "-c:v", "libx264", "-threads", "3",
            "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(ROOT/f"{name}.mp4")], stdin=subprocess.PIPE)

    def record(self, duration, events):
        for event, kind, text in events:
            box = self.page.evaluate("""text=>{
              const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
              for(let node;node=walker.nextNode();){
                const pos=node.data.indexOf(text); if(pos<0)continue;
                const range=document.createRange();range.setStart(node,pos);range.setEnd(node,pos+text.length);
                const {left,top,right,bottom}=range.getBoundingClientRect();
                if(right>left&&top>=0&&bottom<=720) return [left,top,right,bottom].map(Math.round);
              }
            }""", text)
            assert box and 0 <= box[0] < box[2] <= 1280, event
            self.labels.append([event, kind, self.frames, self.frames + duration, *box])
        img = self.page.screenshot(animations="disabled", caret="hide")
        for _ in range(duration):
            self.encoder.stdin.write(img)
        self.frames += duration

    def finish(self):
        self.encoder.stdin.close()
        assert self.encoder.wait() == 0
        print(self.name, self.frames)
        return {"frames": self.frames, "labels": self.labels}


def profile(p):
    c = Clip(p, "profile")
    rows = [
        ("Full name", "person", "Avery Morgan"),
        ("Email address", "email", "avery@example.org"),
        ("Phone number", "phone", "+1 (202) 555-0164"),
        ("Product", None, "Studio Edition"),
        ("Department", None, "Creative Services"),
        ("Time zone", None, "Eastern Time"),
    ]
    p.set_content(BASE + '<header>Workspace<span>Preferences</span></header><main><h1>Edit profile</h1><section>'
                  + ''.join(f'<div><label>{label}</label><div contenteditable></div></div>' for label,_,_ in rows)
                  + '</section><footer><button onclick="document.querySelector(\'aside\').hidden=false">Save changes</button></footer></main>'
                  + '<aside hidden>avery@example.org</aside>')
    for i, (_, _, value) in enumerate(rows):
        p.locator('[contenteditable]').nth(i).fill(value)
    p.locator('button').focus()
    events = [(label, kind, value) for label,kind,value in rows]
    c.record(29, events)
    p.locator("button").click()
    # Address in the notification is a separate exposure from the profile field.
    p.locator("aside").evaluate("el=>el.textContent='alerts@example.org'")
    c.record(6, events + [("Notification", "email", "alerts@example.org")])
    p.locator('aside').evaluate("el=>el.hidden=true")
    c.record(25, events)
    return c.finish()


def editor(p):
    c = Clip(p, "editor")
    p.set_content(BASE + """<header>Editor<span>development.env</span></header><textarea></textarea>""")
    p.add_style_tag(path=str(CM/"lib"/"codemirror.css"))
    p.add_style_tag(path=str(CM/"theme"/"material.css"))
    p.add_script_tag(path=str(CM/"lib"/"codemirror.js"))
    p.add_style_tag(content=""".CodeMirror{height:642px;font:24px/2 Consolas,monospace}
    .CodeMirror-lines{padding:31px 0}.CodeMirror pre.CodeMirror-line{padding:0 44px}
    .CodeMirror-linenumber{min-width:60px;padding-right:18px}""")
    p.evaluate("""()=>window.cm=CodeMirror.fromTextArea(document.querySelector('textarea'),
        {theme:'material',lineNumbers:true,cursorBlinkRate:0})""")
    settings = [
        ("Workspace", None, "APP_NAME=StudioLab", "StudioLab"),
        ("Host", "ip", "SERVER_IP=192.0.2.54", "192.0.2.54"),
        ("Path", "path", "CACHE_DIR=/home/alex/exports", "/home/alex/exports"),
        ("Refresh", None, "INTERVAL=300", "300"),
        ("Logging", None, "LOG_LEVEL=info", "info"),
        ("Key", "secret", "API_KEY=sk-demo-FICTIONAL221", "sk-demo-FICTIONAL221")]
    p.locator(".CodeMirror").click()
    p.keyboard.insert_text("\n".join(s[2] for s in settings[:-1]))
    events = [(label, kind, value) for label,kind,_,value in settings]
    c.record(24, events[:-1])
    p.keyboard.press("Enter")
    p.keyboard.insert_text(settings[-1][2])
    c.record(36, events)
    return c.finish()


def directory(p):
    c = Clip(p, "scroll")
    p.set_content(BASE+"""<style>body{background:#fbfcfe}
    main{padding:50px 55px;margin:26px auto}h2{font-size:20px;margin:0 0 12px;color:#455a70}
    article{padding:28px 0 40px;border-bottom:1px solid #d5dce7}
    article span{display:inline-block;width:54%;color:#2656ae}
    </style><header>Directory<span>People</span></header><main>
    <h1>Project groups</h1><article><h2>Services</h2>Design and research</article>
    <article><h2>Studio North</h2><span>riley@example.net</span>+1 (202) 555-0136</article>
    <article><h2>Studio South</h2>Internal projects</article>
    <article><h2>Hours</h2>Weekdays</article><article>Support</article>
    <article>Resources</article><article>Downloads</article></main>""")
    events = [("Studio email","email","riley@example.net"),
              ("Studio phone","phone","+1 (202) 555-0136"),
              ("Group title",None,"Studio North"), ("Other group",None,"Internal projects")]
    c.record(24, events)
    # Use a fixed scroll increment per captured frame to avoid OS wheel acceleration.
    for _ in range(24):
        p.evaluate('window.scrollBy(0, 12)')
        c.record(1, events)
    c.record(24, events)
    return c.finish()


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True)
        suite = {}
        for test in (profile, editor, directory):
            page = browser.new_page(viewport={"width":1280, "height":720}, device_scale_factor=1)
            page.route("**/*", lambda route: route.abort())
            result = test(page)
            suite["scroll" if test is directory else test.__name__] = result
            page.close()
        browser.close()
        (ROOT/"labels.json").write_text(json.dumps(suite, indent=1), encoding="utf-8")
