import unittest
from math import dist
from pathlib import Path

from eml import Error, Program, load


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

    def test_seated_machine_dips_move_handles_while_assisted_dips_move_knees(self):
        seated = self.frames(182)
        assisted = Program(load(self.root / "exercises/assisted-dip.json")).compile(
            16, strict=True)["frames"]

        def travel(frames, group, name):
            heights = [f[group][name][1] for f in frames]
            return max(heights) - min(heights)

        self.assertLess(travel(seated, "positions", "pelvis"), .01)
        for side in ("left", "right"):
            self.assertLess(travel(seated, "positions", side + "Shin"), .01)
            self.assertGreater(travel(seated, "landmarks", side + "Grip"), .15)
            self.assertGreater(travel(assisted, "positions", side + "Shin"), .15)
            self.assertLess(travel(assisted, "landmarks", side + "Grip"), .01)

    def test_kettlebell_sumo_deadlift_has_a_wider_planted_stance(self):
        sumo = self.frames(173)
        regular = Program(load(self.root / "exercises/kettlebell-deadlift.json")).compile(
            16, strict=True)["frames"]

        def widths(frames, point):
            for f in frames:
                feet = f["landmarks"]
                yield feet["left" + point][0] - feet["right" + point][0]

        for point in ("Heel", "Ball"):
            self.assertGreater(min(widths(sumo, point)), max(widths(regular, point)) + .15)
            for side in ("left", "right"):
                foot = [f["landmarks"][side + point] for f in sumo]
                self.assertLess(max(abs(p[1]) for p in foot), .005)
                for axis in zip(*foot):
                    self.assertLess(max(axis) - min(axis), .005)

    def test_every_id_has_a_dedicated_document(self):
        self.assertEqual(set(self.links), {str(i) for i in range(1, 709)})
        self.assertEqual(len(set(self.links.values())), 708)
        all_paths = [*self.root.glob("exercises/*.json"),
                     *self.root.glob("integrations/movekit/recipes/*.json"),
                     *self.root.glob("integrations/studio/recipes/*.json")]
        self.assertEqual(len(all_paths), 727)
        self.assertEqual(len({p.stem for p in all_paths}), 727)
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

    def test_single_leg_squats_keep_the_free_foot_off_the_floor(self):
        for key in (418, 573, 636):
            with self.subTest(exercise=key):
                for frame in self.frames(key):
                    points = frame["landmarks"]
                    self.assertAlmostEqual(points["leftBall"][1], 0, delta=.005)
                    self.assertGreater(points["rightBall"][1], .12)

    def test_supports_throughout_dips_curls_and_stretches(self):
        for key, landmark, height in [
            (44, "Palm", .462), (44, "Heel", .005), (380, "Heel", .578),
            (393, "Heel", .032), (538, "Heel", .032), (413, "Heel", .009),
            (565, "Ball", .003),
        ]:
            with self.subTest(exercise=key, support=landmark):
                for frame in self.frames(key):
                    for side in ("left", "right"):
                        self.assertAlmostEqual(frame["landmarks"][side + landmark][1],
                                               height, delta=.005)
        for frame in self.frames(565):
            self.assertAlmostEqual(frame["landmarks"]["rightPalm"][1], .029, delta=.005)

    def test_platforms_and_rail_reach_the_floor(self):
        equipment = load(self.root / "library/equipment.json")
        for key in (26, 39, 272, 363, 418, 548, 586, 596, 691, 693):
            recipe = load(self.root / self.links[str(key)])
            support = recipe["equipment"][0]
            parts = equipment[support["kind"]]["visual"]
            bottom = min(p["position"][1] - p["dimensions"][1] / 2 for p in parts)
            with self.subTest(exercise=key):
                self.assertAlmostEqual(support["position"][1] + bottom, 0, delta=.001)

    def test_bands_lengthen_without_sliding_the_supports(self):
        for key, fixed, travel in [(698, "leftHeel", .09), (699, "rightBall", .8)]:
            frames = self.frames(key)
            edge = load(self.root / self.links[str(key)])["connections"][0]
            self.assertEqual(edge["kind"], "band")
            lengths = []
            for frame in frames:
                self.assertLess(dist(frame["landmarks"][fixed], frames[0]["landmarks"][fixed]), .01)
                lengths.append(dist(*(frame["equipment"][end["item"]]["sockets"][end["socket"]]
                                      for end in (edge["from"], edge["to"]))))
            self.assertGreater(max(lengths) - lengths[0], travel)
            self.assertAlmostEqual(lengths[0], lengths[-1])
            if key == 699:
                self.assertLess(frames[0]["landmarks"]["leftGrip"][0], 0)
                self.assertGreater(max(f["landmarks"]["leftGrip"][1] for f in frames), 1.8)

    def test_cable_curl_and_pulldown_hold_both_grips(self):
        for key, spacing in [(700, .33), (705, .38)]:
            frames = self.frames(key)
            for f in frames:
                points = f["landmarks"]
                self.assertAlmostEqual(dist(points["leftGrip"], points["rightGrip"]), spacing, delta=.002)
                for side in ("left", "right"):
                    grip = side + "Grip"
                    self.assertLess(dist(points[grip], f["equipment"]["bar"]["sockets"][grip]), .002)
                    if key == 700:
                        elbow = side + "Forearm"
                        self.assertLess(dist(f["positions"][elbow], frames[0]["positions"][elbow]), .002)
            heights = [f["equipment"]["bar"]["position"][1] for f in frames]
            self.assertGreater(max(heights) - heights[0] if key == 700 else heights[0] - min(heights), .5)

    def test_machine_pivots_and_pad_positions(self):
        for key, part, socket in [(702, "roller", "roller"), (704, "lever", "pad"), (706, "arm", "handle")]:
            frames = self.frames(key)
            for f in frames:
                kit = f["equipment"]
                for side in ("left", "right"):
                    arm = kit[side + "-" + part]["sockets"]
                    self.assertLess(dist(arm["pivot"], kit["station"]["sockets"][side + "Pivot"]), .002)
                    if key != 702:
                        self.assertLess(dist(arm["handle"], f["landmarks"][side + "Grip"]), .002)
                    if key != 706:
                        elbow = f["positions"][side + "Forearm"]
                        gap = dist(arm[socket], elbow)
                        if key == 702:
                            self.assertTrue(.11 < gap < .16)
                        else:
                            self.assertLess(gap, .065)
                if key == 706:
                    self.assertLess(dist(f["landmarks"]["rightGrip"], frames[0]["landmarks"]["rightGrip"]), .002)
            self.assertGreater(max(dist(f["landmarks"]["leftGrip"], frames[0]["landmarks"]["leftGrip"])
                                   for f in frames), .8 if key == 706 else .30)

        wrong = load(self.root / self.links["704"])
        wrong["equipment"][1]["kind"] = "upper-arm-roller"
        with self.assertRaises(Error) as failure:
            Program(wrong).compile(16, strict=True)
        self.assertEqual(failure.exception.code, "unknown-socket")

    def test_calf_press_drives_forefoot_plate_without_a_leg_press(self):
        frames = self.frames(701)
        for f in frames:
            plate = f["equipment"]["sled"]["position"]
            for side in ("left", "right"):
                for bone in ("Shin", "Foot"):
                    joint = side + bone
                    self.assertLess(dist(f["positions"][joint], frames[0]["positions"][joint]), .002)
                self.assertAlmostEqual(f["landmarks"][side + "Ball"][2], plate[2], delta=.004)
                self.assertLess(f["landmarks"][side + "Heel"][1], plate[1])
        self.assertGreater(max(f["equipment"]["sled"]["position"][2] for f in frames), .91)

    def test_ball_releases_lands_and_is_picked_up(self):
        frames = self.frames(703)
        heights = [f["equipment"]["ball"]["position"][1] for f in frames]
        self.assertGreater(max(heights), 1.85)
        self.assertAlmostEqual(min(heights), .13)
        self.assertAlmostEqual(heights[0], heights[-1])
        for f in frames:
            ball = f["equipment"]["ball"]
            if f["phase"] == "gather":
                self.assertAlmostEqual(ball["position"][1], .13)
            for side in ("left", "right"):
                gap = dist(f["landmarks"][side + "Palm"], ball["sockets"][side + "Grip"])
                if f["phase"] not in ("flight", "gather"):
                    self.assertLess(gap, .002)
                elif f["phase"] == "flight" and ball["position"][1] < .15:
                    self.assertGreater(gap, .30)
                heel = side + "Heel"
                self.assertLess(dist(f["landmarks"][heel], frames[0]["landmarks"][heel]), .002)

    def test_teaser_balance_and_threaded_reach(self):
        teaser = self.frames(707)
        peak = next(f for f in teaser if f["phase"] == "hold")
        # The V balances on the pelvis, with the head and ankles on opposite sides.
        hip = peak["positions"]["pelvis"]
        self.assertLess(hip[1], .1)
        self.assertLess(peak["positions"]["head"][2], hip[2] - .35)
        for joint in ("head", "leftFoot", "rightFoot"):
            self.assertLess(teaser[0]["positions"][joint][1], .12)
            self.assertGreater(peak["positions"][joint][1] - hip[1], .5)
        for side in ("left", "right"):
            self.assertGreater(peak["positions"][side + "Foot"][2], hip[2] + .5)
        thread = self.frames(708)
        for f in thread:
            for group, point in [("landmarks", "rightPalm"), ("positions", "leftShin"), ("positions", "rightShin")]:
                self.assertLess(dist(f[group][point], thread[0][group][point]), .002)
        reach = next(f for f in thread if f["phase"] == "hold")
        self.assertLess(reach["landmarks"]["leftPalm"][0], reach["landmarks"]["rightPalm"][0] - .25)
        self.assertLess(reach["positions"]["leftUpperArm"][1], .11)
