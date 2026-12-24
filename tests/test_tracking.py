"""Offline pixel tests for the tracker. No model weights or network required."""
import unittest

import cv2
import numpy as np

import engine
from tracking import Follower, positions


class MotionTests(unittest.TestCase):
    def test_vertical_scroll_and_disappearance(self):
        follower, samples = Follower(), []
        ys = [230, 230, 208, 173, 100, 92, 116, 116, 230]
        for i, y in enumerate(ys):
            gray = np.full((320, 480), 243, np.uint8)
            cv2.putText(gray, "example", (90, y), cv2.FONT_HERSHEY_SIMPLEX,
                        .8, 22, 2, cv2.LINE_AA)
            moved, lost = follower.step(gray)
            self.assertFalse(lost)
            self.assertEqual(moved, bool(i and ys[i-1] != y))
            if i in (0, 4):
                follower.observe(gray, [("group", "custom", .95, (80,y-31,220,y+14))])
            samples.append((i, follower.hits()))
        self.assertEqual(follower.step(np.full_like(gray, 243)), (False, True))
        self.assertFalse(follower.hits())
        masks = engine._timeline(samples, len(ys))
        self.assertEqual(len(masks), 1)
        self.assertEqual([rect[1] + 31 for _, rect in positions(masks[0],480,320)], ys)

    def test_offsets_survive_trim_and_stay_on_screen(self):
        mask = dict(start=4, end=8, x=32, y=16, w=64, h=32,
                    motion=[[1,0,2], [3,0,8], [5,21,-100], [7,900,900]])
        self.assertEqual(list(positions(mask, 640, 480)), [
            (4, (32, 24, 96, 56)), (5, (53, 0, 117, 32)),
            (6, (53, 0, 117, 32)), (7, (576, 448, 640, 480))])
