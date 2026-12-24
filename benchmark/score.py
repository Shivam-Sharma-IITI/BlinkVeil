"""Compare inferred masks with browser text rectangles. No export needed."""
from collections import defaultdict
import json
from pathlib import Path
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
import engine


def coverage(rect, boxes, kind):
    x, y, r, b = rect
    area = (r-x)*(b-y)
    return max((max(0, min(r,R)-max(x,X))*max(0, min(b,B)-max(y,Y))/area
                for X,Y,R,B,k in boxes if not kind or k == kind), default=0)


def assess(clip, masks):
    regions = defaultdict(list)
    for m in masks:
        dx = dy = 0
        points = iter(m.get("motion") or [])
        point = next(points, None)
        for f in range(m["start"], m["end"]):
            while point and point[0] <= f:
                _, dx, dy = point
                point = next(points, None)
            x = max(0, min(1280-m["w"], m["x"]+dx))
            y = max(0, min(720-m["h"], m["y"]+dy))
            regions[f].append((x, y, x+m["w"], y+m["h"], m["kind"]))
    results = {}
    for event, kind, start, end, *box in clip["labels"]:
        row = results.setdefault(event, dict(kind=kind or "control", frames=0, passed=0))
        for f in range(start, end):
            overlap = coverage(box, regions[f], kind)
            row["passed"] += int(overlap >= .95 if kind else overlap == 0)
            row["frames"] += 1
    return results


def main():
    suite = json.loads((ROOT/"labels.json").read_text(encoding="utf-8"))
    report = {"clips": {}}
    all_events = []
    for name, clip in suite.items():
        with tempfile.TemporaryDirectory() as tmp:
            normalized = Path(tmp)/"normalized.mp4"
            assert engine.normalize(ROOT/(name+".mp4"), normalized) == clip["frames"]
            start = time.perf_counter()
            result = engine.scan(normalized, [], lambda *_: None)
            elapsed = round(time.perf_counter()-start, 2)
            scores = assess(clip, result["masks"])
            all_events.extend(scores.values())
            report["clips"][name] = dict(events=scores, scanSeconds=elapsed, stats=result["stats"])
            print(name, elapsed, "seconds", {n: (e["passed"], e["frames"]) for n,e in scores.items()})
    for label, control in (("targets", False), ("controls", True)):
        subset = [r for r in all_events if (r["kind"]=="control") == control]
        report[label] = dict(events=len(subset),
            passedAllFrames=sum(r["passed"] == r["frames"] for r in subset),
            regionFrames=sum(r["frames"] for r in subset),
            passedRegionFrames=sum(r["passed"] for r in subset))
        print(label, report[label])
    (ROOT/"results.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
