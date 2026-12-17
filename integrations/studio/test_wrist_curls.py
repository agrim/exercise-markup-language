import math
import unittest
from pathlib import Path

from eml import Program, load
from eml.kinematics import rotate
from eml.posture import SolvedFrame


class ReverseWristCurls(unittest.TestCase):
    def test_extension_lifts_the_bar_with_both_palms_down(self):
        for kind in ("barbell", "cable"):
            with self.subTest(kind=kind):
                path = Path(__file__).parent / "recipes" / f"studio-{kind}-reverse-wrist-curl.json"
                program = Program(load(path))
                frames = program.compile(16, strict=True)["frames"]
                up = [f for f in frames if f["phase"] == "extend"]
                heights = [f["equipment"]["load"]["position"][1] for f in up]
                self.assertGreater(heights[-1] - heights[0], 0.05)
                self.assertEqual(heights, sorted(heights))
                self.assertAlmostEqual(frames[-1]["equipment"]["load"]["position"][1], heights[0])
                for f in frames:
                    pose = SolvedFrame(f, program.solver.rig)
                    for side in ("left", "right"):
                        normal = rotate(pose.world(side + "Hand"), (0, 0, 1))
                        self.assertLess(normal[1], -0.75)
                        grip = side + "Grip"
                        socket = f["equipment"]["load"]["sockets"][grip]
                        self.assertLess(math.dist(pose.point(grip), socket), 0.001)
                        for part in ("Forearm", "Hand"):
                            pivot = side + part
                            start = frames[0]["positions"][pivot]
                            self.assertLess(math.dist(pose.point(pivot), start), 0.002)
                if kind == "cable":
                    self.assertEqual(program.doc["connections"][0]["kind"], "cable")
                    anchor = frames[0]["equipment"]["pulley"]["sockets"]["anchor"]
                    self.assertLess(anchor[1], 0.15)
                    lengths = [math.dist(f["equipment"]["load"]["position"], anchor) for f in up]
                    self.assertGreater(lengths[-1] - lengths[0], 0.04)
                    self.assertEqual(lengths, sorted(lengths))
