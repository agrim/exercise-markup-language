import unittest
from pathlib import Path

from eml import Program, load


class Variants(unittest.TestCase):
    def test_holds_are_still_and_hinges_keep_their_support(self):
        for path in sorted((Path(__file__).parent / "recipes").glob("*.json")):
            if path.stem.startswith("mk-"):
                continue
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


class Catalog(unittest.TestCase):
    root = Path(__file__).resolve().parents[2]
    links = {row["id"]: row["recipe"] for row in load(
        root / "integrations/movekit/crosswalk.json")["entries"]}

    def frames(self, key):
        return Program(load(self.root / self.links[str(key)])).compile(16, strict=True)["frames"]

    def test_every_id_has_a_dedicated_document(self):
        self.assertEqual(set(self.links), {str(i) for i in range(1, 698)})
        self.assertEqual(len(set(self.links.values())), 697)
        all_paths = [*self.root.glob("exercises/*.json"),
                     *self.root.glob("integrations/movekit/recipes/*.json"),
                     *self.root.glob("integrations/studio/recipes/*.json")]
        self.assertEqual(len(all_paths), 716)
        self.assertEqual(len({p.stem for p in all_paths}), 716)
        self.assertTrue({self.root / link for link in self.links.values()} <= set(all_paths))
        for path in all_paths:
            doc = load(path)
            self.assertEqual(doc["id"], path.stem)
            self.assertTrue(doc["instructions"].strip(), path)
            self.assertEqual(doc["eml"], "1.1")

    def test_floor_and_suspended_movements_keep_palms_planted(self):
        for key in (507, 580, 656, 672):
            with self.subTest(key=key):
                frames = self.frames(key)
                for hand in ("leftPalm", "rightPalm"):
                    points = [f["landmarks"][hand] for f in frames]
                    self.assertLess(max(p[1] for p in points), .035)
                    for axis in zip(*points):
                        self.assertLess(max(axis) - min(axis), .005)

    def test_lifts_keep_bar_at_hand_height_through_turnover(self):
        for key in (18, 21, 29, 31, 35, 41, 287, 378, 431, 627):
            with self.subTest(key=key):
                for f in self.frames(key):
                    bar = f["equipment"]["load"]["position"]
                    for hand in (["leftGrip"] if key == 627 else ["leftGrip", "rightGrip"]):
                        point = f["landmarks"][hand]
                        self.assertLess(abs(bar[1] - point[1]), .03)
                        self.assertLess(abs(bar[0 if key == 627 else 2] -
                                            point[0 if key == 627 else 2]), .03)
