"""Run check() before replay. Never replace the original manifest on re-run."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,secrets
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FILES=['engine.py','context_model.py','tracking.py','exposure.py','residual.py','requirements.txt']
def hashes():
    return {f:hashlib.sha256((ROOT/f).read_bytes().replace(b'\r\n',b'\n')).hexdigest() for f in FILES}
def check():
    f=json.loads((HERE/'freeze.json').read_bytes())
    if f['sha256_LF'] != hashes():
        raise ValueError("This scanner differs from the frozen evaluation build")
    return f
if __name__=='__main__':
    if not (HERE/'freeze.json').exists():
        info=dict(utc=datetime.now(timezone.utc).isoformat(),seed=secrets.randbits(32),sha256_LF=hashes(),
                  protocol="Eight short, fictional 720p 24 fps clips. New UI layouts after freeze. No keywords, no manual masks. Default scan + black boxes, separate second-pass row for accepting all BlinkVeil suggestions once. In each frame, count an exposed target when over 2% of its original high-contrast glyph pixels remain non-black (max channel > 48). A specified benign control is obscured if > 10% of its original glyph pixels turn black. Report per unique frame, per field-frame, and separately for email. Blind spots and timing included. No general accuracy inference.")
        (HERE/'freeze.json').write_text(json.dumps(info,indent=2))
    print(check()['utc'])