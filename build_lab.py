"""Rebuild recorded challenges with real CPU recognition, masks and verification."""
import json
import sys
import time
from pathlib import Path
from lab import run, Challenge

ROOT = Path(__file__).resolve().parent/"static"/"trials"


def settings():
    for duration in (6,1,12):
        for offset in (4,1,7,10):
            for moving in (True,False):
                yield f"{'scroll' if moving else 'still'}-{offset}-{duration}", Challenge(
                    moving=moving, offset=offset, duration=duration)
    yield "dark", Challenge(position="bottom", contrast="dark", size=18, duration=1)
    yield "double", Challenge(position="middle", double=True, size=21, duration=6)
    yield "muted", Challenge(position="bottom", contrast="muted", size=13, duration=4)
    yield "late", Challenge(position="middle", duration=19, offset=9)


def build(replace=False):
    for name, spec in settings():
        root = ROOT/name
        manifest = root/"result.json"
        if manifest.exists() and not replace:
            continue
        start = time.monotonic()
        result = run(root, spec)
        before = result['before']
        after = result['after'] or before
        manifest.write_text(json.dumps(result,separators=(',',':')),encoding='utf-8')
        print(name, before['audit']['reads'], before['score']['leaked'], '->',
              after['score']['leaked'], "in",round(time.monotonic()-start,1),flush=True)


if __name__ == "__main__":
    build("--replace" in sys.argv)

