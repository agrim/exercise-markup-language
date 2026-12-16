import unittest
from pathlib import Path

from eml import Program, load


class Variants(unittest.TestCase):
    def test_holds_are_still_and_hinges_keep_their_support(self):
        for path in sorted((Path(__file__).parent / "recipes").glob("*.json")):
            with self.subTest(recipe=path.stem):
                clip = Program(load(path)).compile(16, strict=True)
                frames = clip["frames"]
                hold = [f for f in frames if f["phase"] == "hold"]
                if "rdl" in path.stem:
                    self.assertEqual(len(clip["equipment"]), 2 if "paired" in path.stem else 0)
                    self.assertGreater(max(f["positions"]["rightFoot"][1] for f in frames),
                                       frames[0]["positions"]["rightFoot"][1] + 0.1)
                    foot = [f["landmarks"]["leftBall"][1] for f in frames]
                    self.assertLess(max(foot) - min(foot), 0.005)
                else:
                    self.assertGreater(len(hold), 20)
                    for f in hold:
                        self.assertEqual(f["positions"], hold[-1]["positions"])
                    if "squat" in path.stem:
                        self.assertLess(hold[0]["positions"]["pelvis"][1],
                                        frames[0]["positions"]["pelvis"][1] - 0.05)
