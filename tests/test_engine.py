"""Run from the BlinkVeil directory with python -m unittest discover -s tests."""
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import engine


def quiet(*_):
    pass


class DetectionTests(unittest.TestCase):
    def test_categories(self):
        for text, kind in [
            ("Contact: demo @ example . org", "email"),
            ("+91 99999 01234", "phone"),
            ("192.0.2.11", "ip"),
            (r"C:\Users\Example\Desktop", "path"),
            ("/home/demo/", "path"),
            ("sk-demo-FICTIONAL", "secret"),
            ("API_KEY = Demo_1234", "secret"),
            ("Project Orchard", "custom"),
        ]:
            with self.subTest(text=text):
                self.assertEqual(engine._match(text, ["projectorchard"])[0], kind)
        self.assertIsNone(engine._match("https://example.org/task-release", []))
        self.assertIsNone(engine._match("public information", []))

    def test_same_text_groups_across_screens_without_disclosing_it(self):
        def mock_read(x):
            return [([[x, 10], [x+100, 10], [x+100, 32], [x, 32]],
                     "demo@example.org", 0.95)], None
        with patch.object(engine, "_ocr") as ocr:
            ocr.return_value.side_effect = [mock_read(x) for x in (0, 2, 1150)]
            groups = {}
            samples = [(i, engine._read(None, [], groups)) for i in (0, 8, 21)]
        masks = engine._timeline(samples, 24)
        self.assertEqual(len(masks), 2)
        self.assertEqual(masks[0]["group"], masks[1]["group"])
        self.assertEqual(masks[0]["start"], 0)
        self.assertEqual(masks[0]["x"], 0)
        self.assertEqual(masks[-1]["end"], 24)
        self.assertNotIn("demo", repr(masks))


class ExportTests(unittest.TestCase):
    def test_manual_masks_at_first_and_last_frames(self):
        with tempfile.TemporaryDirectory() as temp:
            original, source, output = (Path(temp) / f"{name}.mp4"
                                        for name in ("fixture", "source", "output"))
            subprocess.run(engine._ffmpeg(
                "-f", "lavfi", "-i", "color=c=white:s=320x180:r=24:d=0.25",
                "-c:v", "libx264", original), check=True)
            self.assertEqual(engine.normalize(original, source), 6)
            first = dict(x=0, y=0, w=64, h=64, start=0, end=1, kind="manual")
            last = dict(first, x=1216, y=656, start=5, end=6)
            result = engine.export(source, output, [first, last], quiet)
            self.assertEqual(result, dict(frames=6, maskedFrames=2, verifiedFrames=2,
                                          failedFrames=[]))
            with engine._video(output) as cap:
                for i in range(6):
                    ok, frame = cap.read()
                    self.assertTrue(ok)
                    self.assertEqual(bool(frame[32, 32].max() < 35), i == 0)
                    self.assertEqual(bool(frame[-32, -32].max() < 35), i == 5)
            # A missing edit must be flagged when checking an unmasked source.
            report = engine._verify(source, [[(0, 0, 64, 64)]] + [[]]*5, quiet)
            self.assertEqual(report["failedFrames"], [0])
            for invalid in (dict(first, x=-1), dict(first, end=7), dict(first, start=1)):
                with self.assertRaises(ValueError):
                    engine.export(source, output, [invalid], quiet)
