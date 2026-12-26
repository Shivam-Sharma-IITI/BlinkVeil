"""Four synthetic UI screens, the last contains a login but no email."""
import json
from pathlib import Path
from PIL import ImageDraw
from lab import label, shell, write_video
from app import strip
from engine import scan

ROOT = Path(__file__).resolve().parent / "benchmark"

def make_trail():
    steps = [
        ("Profile", "Personal details", "Full name", "Mira Sen", "Profile preferences"),
        ("Directory", "Work details", "Employer", "Solara", "Member directory"),
        ("Access", "Building access", "Employee ID", "EMP-4821", "Office access"),
        ("Tools", "Project sign-in", "Workspace login", "solara/mira.4821", "Connected apps"),
    ]
    for i, (tab,title,field,example,section) in enumerate(steps):
        image = shell(tab)
        d = ImageDraw.Draw(image)
        d.rounded_rectangle((146,140,1134,616),22,fill="white")
        label(d,203,192,title,38,"#152A46",True)
        label(d,203,260,section,22,"#5F7189")
        d.line((202,317,1074,317),fill="#DFE5EC",width=2)
        label(d,204,368,field,23,"#405875")
        d.rounded_rectangle((201,417,1068,506),11,fill="#F2F6FB",outline="#CED8E6",width=2)
        label(d,226,440,example,33,"#112443")
        for n in range(4):
            d.rounded_rectangle((205+n*48,553,242+n*48,559),3,fill="#258667" if n==i else "#E0E6EF")
        label(d,908,540,"Edit settings",21,"#28664D",True)
        for _ in range(48):
            yield image


if __name__ == "__main__":
    video = ROOT/"trail.mp4"
    write_video(video,make_trail())
    strip(video,192,ROOT/"trail.jpg")
    data = scan(video,[],lambda *a:None)
    data["frames"] = 192
    (ROOT/"trail.json").write_text(json.dumps(data,indent=2),encoding="utf-8")
    print([a['kind'] for a in data['masks']],data['links'])

