"""Load paths and support checks for the three Studio shrug demonstrations."""
from math import degrees, dist, acos
from pathlib import Path
import unittest

from eml import Program, load


class Shrugs(unittest.TestCase):
    def frames(self, variation):
        path = Path(__file__).parent / "recipes" / f"studio-{variation}-shrug.json"
        frames = Program(load(path)).compile(16, strict=True)["frames"]
        for f in frames:
            for side in ("left", "right"):
                for marker in ("Heel", "Ball"):
                    foot = side + marker
                    point = f["landmarks"][foot]
                    self.assertLess(abs(point[1]), .005)
                    self.assertLess(dist(point, frames[0]["landmarks"][foot]), .001)
                elbow = f["rotations"][side + "Forearm"]
                self.assertLess(2 * degrees(acos(min(1, abs(elbow[3])))), 10)
        return frames

    def test_single_handle_moves_up_against_a_low_cable(self):
        frames = self.frames("cable-isolateral")
        rest = frames[0]["landmarks"]
        for f in frames:
            items = f["equipment"]
            handle = items["handle"]
            self.assertLess(dist(handle["position"], f["landmarks"]["leftGrip"]), .001)
            self.assertGreater(handle["sockets"]["anchor"][1],
                               items["tower"]["sockets"]["anchor"][1] + .5)
            self.assertLess(dist(rest["rightGrip"], f["landmarks"]["rightGrip"]), .001)
        self.assertGreater(max(f["landmarks"]["leftGrip"][1] for f in frames),
                           rest["leftGrip"][1] + .05)

    def test_seated_levers_pivot_and_stay_on_the_handles(self):
        frames = self.frames("lever-seated")
        for side in ("left", "right"):
            pivot = frames[0]["equipment"][side + "-bearing"]["position"]
            for f in frames:
                items = f["equipment"]
                arm = items[side + "-arm"]["sockets"]
                handle = items[side + "-handle"]["sockets"]
                self.assertLess(dist(arm["anchor"], pivot), .001)
                self.assertLess(dist(arm["handle"], handle["anchor"]), .001)
                self.assertLess(dist(handle["handle"], f["landmarks"][side + "Grip"]), .001)
            height = [f["landmarks"][side + "Grip"][1] for f in frames]
            self.assertGreater(max(height) - min(height), .05)

    def test_suspension_holds_fixed_grips_as_chest_rises(self):
        frames = self.frames("suspended-inverted")
        for side in ("left", "right"):
            handle = frames[0]["equipment"][side + "-handle"]["position"]
            for f in frames:
                self.assertLess(dist(f["landmarks"][side + "Grip"], handle), .001)
        chest = [f["positions"]["chest"][1] for f in frames]
        self.assertGreater(max(chest) - min(chest), .04)
