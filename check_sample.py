"""End-to-end fixture check. Run with python check_sample.py from the source directory."""
from pathlib import Path
from tempfile import TemporaryDirectory
import engine

# Hand-picked interior rectangles for known fictional text. These checks use
# the authored scene timings, independently of the scanner's predicted boxes.
def expected(frame):
    if frame < 96 or frame >= 216:
        return [(546,256,658,277), (547,380,777,398), (546,501,748,515)]
    if frame < 168:
        return [(545,380,799,398)]
    result = [(546,380,666,398)]
    if 197 <= frame < 203:
        result.append((1017,82,1224,98))
    return result


def main():
    with TemporaryDirectory() as folder:
        src = Path(folder) / "source.mp4"
        out = Path(folder) / "out.mp4"
        assert engine.normalize(Path(__file__).with_name("sample.mp4"), src) == 288
        scan = engine.scan(src, [], lambda *a: None)
        masks = scan["masks"]
        assert len(masks) == 9, masks
        assert len([m for m in masks if m["kind"] == "person"]) == 2
        assert len(scan["links"]) == 1
        assert any(m["kind"] == "email" and m["first"] == 197 for m in masks)
        report = engine.export(src, out, masks, lambda *a: None)
        assert report["verifiedFrames"] == 288 and not report["failedFrames"], report
        checks = [expected(i) for i in range(288)]
        with engine._video(src) as original, engine._video(out) as edited:
            for index, boxes in enumerate(checks):
                ok, before = original.read()
                ok2, after = edited.read()
                assert ok and ok2
                for x, y, u, v in boxes:
                    assert before[y:v,x:u].max() > 100, index
                    assert after[y:v,x:u].max() <= 35, (index, x, y)
        print("PASS", len(masks), "appearances,", sum(map(len, checks)),
              "known region-frame checks,", report)


if __name__ == "__main__":
    main()
