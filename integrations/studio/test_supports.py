"""Support, clearance and movement checks for the band, lever and hold recipes."""
from math import dist
from pathlib import Path
import unittest

from eml import Program, load


def frames(key):
    folder = Path(__file__).parent
    path = (folder / "recipes" if key.startswith("studio-") else folder.parents[1] / "exercises")
    return Program(load(path / f"{key}.json")).compile(16, strict=True)["frames"]


class Supports(unittest.TestCase):
    def planted(self, frame, side):
        for point in ("Heel", "Ball"):
            self.assertLess(abs(frame["landmarks"][side + point][1]), .005)

    def test_pull_apart_clears_face(self):
        clip = frames("band-pull-apart")
        for f in clip:
            for side in ("left", "right"):
                grip = f["landmarks"][side + "Grip"]
                self.assertLess(grip[1], f["positions"]["head"][1] - .1)
                self.assertLess(dist(grip, f["equipment"][side + "-end"]["position"]), .001)
        spans = [dist(f["landmarks"]["leftGrip"], f["landmarks"]["rightGrip"]) for f in clip]
        self.assertGreater(max(spans) - spans[0], .7)

    def test_lever_rotates_about_pivot_with_fixed_support(self):
        clip = frames("studio-lever-hip-flexion")
        pivot = clip[0]["equipment"]["pivot"]["position"]
        arc = [f["equipment"]["roller"]["sockets"]["center"] for f in clip]
        self.assertGreater(max(p[1] for p in arc) - arc[0][1], .25)
        for f, point in zip(clip, arc):
            self.planted(f, "right")
            self.assertAlmostEqual(dist(point, pivot), dist(arc[0], pivot), delta=.002)
            for side, socket in (("left", "center"), ("right", "anchor")):
                target = f["equipment"]["rail"]["sockets"][socket]
                self.assertLess(dist(f["landmarks"][side + "Grip"], target), .001)

    def test_band_stays_behind_head_with_stationary_handles(self):
        clip = frames("studio-band-resisted-neck-retraction")
        depth = [f["positions"]["head"][2] for f in clip]
        self.assertGreater(depth[0] - min(depth), .025)
        for f in clip:
            pad = f["equipment"]["pad"]
            self.assertLess(pad["position"][2], f["positions"]["head"][2] - .09)
            for side, socket, sign in (("left", "center", 1), ("right", "anchor", -1)):
                self.planted(f, side)
                self.assertGreater(sign * pad["sockets"][socket][0], .09)
                key = side + "Grip"
                self.assertLess(dist(f["landmarks"][key], clip[0]["landmarks"][key]), .001)

    def test_supine_hold_keeps_feet_down_and_head_still(self):
        clip = frames("studio-lying-neck-retraction-isometric")
        for f in clip:
            self.planted(f, "left")
            self.planted(f, "right")
            self.assertEqual(f["positions"]["head"], clip[0]["positions"]["head"])
            self.assertLess(f["positions"]["head"][1], .11)
