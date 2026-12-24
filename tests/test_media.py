"""Set BLINKVEIL_LONG_TESTS=1 to exercise actual three-minute boundaries."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import engine


def ff(*args):
    return subprocess.run(engine._ffmpeg(*args), capture_output=True, check=True).stdout


def clip(path, frames, audio=False):
    # The half-second reference is a copied Opus test track, without voice or user data.
    track = ["-i", Path(__file__).with_name("reference.opus"),
             "-map", "0:v", "-map", "1:a", "-c:a", "copy"] if audio else []
    ff("-f", "lavfi", "-i", "color=c=white:s=320x180:r=24",
       *track, "-frames:v", frames, "-c:v", "libx264", "-preset", "ultrafast",
       "-threads", 2, path)


class MediaTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.src = Path(temp.name)/"fixture.mp4"
        self.norm = Path(temp.name)/"normalized.mp4"

    @unittest.skipUnless(os.getenv("BLINKVEIL_LONG_TESTS") == "1", "long video tests")
    def test_duration_boundary(self):
        clip(self.src, 4320)
        self.assertEqual(engine.normalize(self.src, self.norm), 4320)
        clip(self.src, 4321)
        with self.assertRaisesRegex(ValueError, "180 seconds"):
            engine.normalize(self.src, self.norm)
        self.assertFalse(self.norm.exists())

    def test_over_thirty_seconds(self):
        clip(self.src, 24*31)
        self.assertEqual(engine.normalize(self.src, self.norm), 744)

    def test_silent_and_opt_in_exports(self):
        clip(self.src, 24, audio=True)
        audio = self.src.with_suffix(".m4a")
        out = self.src.with_name("out.mp4")
        count = engine.normalize(self.src, self.norm)
        self.assertEqual(count, 24)
        self.assertTrue(engine.extract_audio(self.src, audio, count))
        mask = dict(start=0, end=count, x=12, y=8, w=220, h=40)
        result = engine.export(self.norm, out, [mask], lambda *_: None)
        self.assertEqual(result["verifiedFrames"], count)
        for path in (self.norm, out):
            self.assertFalse(engine.extract_audio(path, path.with_suffix(".m4a"), count))

        def video_stream():
            return ff("-i", out, "-map", "0:v:0", "-c", "copy", "-f", "h264", "-")

        verified = video_stream()
        self.assertTrue(verified)
        engine.attach_audio(out, audio, count)
        self.assertEqual(video_stream(), verified)
        pcm = ff("-i", out, "-map", "0:a:0", "-ac", 1, "-ar", 48000, "-f", "s16le", "-")
        self.assertGreater(len(pcm), 42000)
        self.assertTrue(any(pcm))
