"""Playback should add coordination, preserve contacts and keep the reference solver pure."""
from math import dist
from pathlib import Path
from unittest import TestCase

from eml import Program, load
from eml.kinematics import add, rotate

ROOT = Path(__file__).resolve().parents[1]


def exercise(name):
    return Program(load(ROOT / "exercises" / (name + ".json")))


class DemonstrationTests(TestCase):
    def test_standing_press_balances_without_slipping(self):
        program = exercise("overhead-press")
        source = program.compile(12)
        frames = program.demonstration(12)["frames"]
        self.assertEqual(program.compile(12), source)
        self.assertEqual(frames[0], source["frames"][0])
        self.assertEqual(frames[-1], source["frames"][-1])
        for joint, minimum, maximum in [
            ("pelvis", .012, .035), ("leftShin", .009, .03), ("head", .025, .065)
        ]:
            motion = max(dist(f["positions"][joint], frames[0]["positions"][joint]) for f in frames)
            self.assertTrue(minimum < motion < maximum, (joint, motion))
        for f, initial in zip(frames, source["frames"]):
            self.assertFalse(f["diagnostics"])
            self.assertLess(dist(f["equipment"]["weight"]["position"],
                                 initial["equipment"]["weight"]["position"]), 1e-10)
            for side in ("left", "right"):
                for tip in ("Heel", "Ball"):
                    name = side + tip
                    self.assertLess(dist(f["landmarks"][name], frames[0]["landmarks"][name]), .001)
                grip = side + "Grip"
                self.assertLess(dist(f["landmarks"][grip], f["equipment"]["weight"]["sockets"][grip]), .002)

    def test_seated_press_no_midrange_reversal(self):
        frames = exercise("dumbbell-shoulder-press").demonstration(24)["frames"]
        top = max(f["time"] for f in frames) / 2
        for f in frames:
            self.assertEqual(f["positions"]["pelvis"], frames[0]["positions"]["pelvis"])
            self.assertFalse(f["diagnostics"])
            for side in ("left", "right"):
                load = f["equipment"][side+"-load"]
                self.assertLess(abs(rotate(load["rotation"], [1, 0, 0])[1]), .10)
        for a, b in zip(frames, frames[1:]):
            dy = b["positions"]["leftHand"][1] - a["positions"]["leftHand"][1]
            self.assertGreaterEqual(dy if b["time"] <= top else -dy, -.001)

    def test_single_arm_load_stays_in_hand_and_finishes_over_shoulder(self):
        for program in (exercise("kettlebell-overhead-press"),
                        Program(load(ROOT / "integrations/movekit/recipes/mk-single-arm-dumbbell-overhead-press.json"))):
            frames = program.demonstration(12)["frames"]
            for f in frames:
                bell = f["equipment"]["bell"]
                handle = bell["sockets"].get("handle", bell["position"])
                self.assertLess(dist(handle, f["landmarks"]["leftGrip"]), .001)
                if program.equipment[0]["kind"] == "kettlebell":
                    center = add(bell["position"], rotate(bell["rotation"], [0, -.06175, 0]))
                    self.assertLess(center[1], handle[1]-.065)
            p = max(frames, key=lambda f: f["positions"]["leftHand"][1])["positions"]
            hand, shoulder = p["leftHand"], p["leftUpperArm"]
            self.assertGreater(hand[1]-shoulder[1], .47)
            self.assertLess(dist(hand[::2], shoulder[::2]), .11)

    def test_midrange_wrist_velocity_is_continuous(self):
        for name in ("barbell-curl", "dumbbell-shoulder-press"):
            frames = exercise(name).demonstration(16)["frames"]
            velocities = []
            for a, b in zip(frames, frames[1:]):
                dt = b["time"] - a["time"]
                if dt > 1e-6:
                    velocities.append([(y-x)/dt for x, y in
                                       zip(a["positions"]["leftHand"], b["positions"]["leftHand"])])
            self.assertLess(max(map(dist, velocities, velocities[1:])), .15, name)

    def test_floor_supports_and_hold(self):
        program = exercise("push-up")
        before = program.compile(12)["frames"]
        after = program.demonstration(12)["frames"]
        self.assertTrue(any(a["rotations"]["leftClavicle"] != b["rotations"]["leftClavicle"]
                            for a, b in zip(before, after)))
        for a, b in zip(before, after):
            self.assertEqual(a["positions"]["leftShin"], b["positions"]["leftShin"])
            for point in ("leftPalm", "rightPalm", "leftBall", "rightBall"):
                self.assertLess(dist(a["landmarks"][point], b["landmarks"][point]), .001)
        hold = exercise("plank")
        held = hold.demonstration(12)
        track = held.pop("dynamics")
        self.assertEqual(hold.compile(12), held)
        self.assertGreater(max(v[0] for v in track)-min(v[0] for v in track), .75)

    def test_video_clock_preserves_phases_and_edited_recipes(self):
        from eml.retime import PROFILES, clock
        for name in PROFILES:
            directory = ROOT / ("integrations/movekit/recipes" if name.startswith("mk-") else "exercises")
            doc = load(directory / (name + ".json"))
            program = Program(doc)
            source = clock(program)
            self.assertIsNotNone(source, name)
            self.assertTrue(all(source(t) == t for t in [0, *program.end_times]))
            samples = [source(i*program.duration/300) for i in range(301)]
            self.assertTrue(all(a < b for a,b in zip(samples,samples[1:])))
            clip = program.demonstration(16)
            self.assertTrue(all(not f["diagnostics"] for f in clip["frames"]))
            track = clip["dynamics"]
            self.assertEqual(track[0],track[-1])
            self.assertTrue(all(len(row)==10 and all(0<=v<=1 for v in row) for row in track))
            doc["phases"][0]["seconds"] *= 1.2
            self.assertIsNone(clock(Program(doc)))

    def test_effort_reverses_breath_and_dynamic_response_survives_resampling(self):
        for name, sign in [("bodyweight-squat", -1),("dumbbell-shoulder-press", 1)]:
            p = exercise(name)
            samples = [p.demonstration(fps)["dynamics"] for fps in (12, 24)]
            for track in samples:
                self.assertGreater(sign*(track[0][0]-track[len(track)//2][0]), .4)
                self.assertTrue(any(abs(x[0]-x[1])>.03 for x in track))
            self.assertLess(max(dist(a,b) for a,b in zip(*samples)), .08)

    def test_rest_and_effort_do_not_cancel_during_shallow_movements(self):
        for key in ("single-leg-balance-reach", "hammer-strength-single-arm-high-row",
                    "wide-grip-seated-cable-row"):
            path = ROOT / "integrations/movekit/recipes" / ("mk-" + key + ".json")
            ribs = [row[0] for row in Program(load(path)).demonstration(16)["dynamics"]]
            self.assertGreater(max(ribs)-min(ribs), .50, key)

    def test_hand_load_and_inertia_change_tissue_response(self):
        from eml.dynamics import simulate
        clip = exercise("dumbbell-shoulder-press").compile(16)
        loaded = simulate(clip)
        free = simulate({**clip, "equipment": []})
        self.assertGreater(max(a[4]-b[4] for a,b in zip(loaded,free)), .02)
        # At matching joint angles a shortening muscle differs from a lengthening one.
        self.assertGreater(max(abs(a[2]-b[2]) for a,b in zip(loaded,reversed(loaded))), .02)
