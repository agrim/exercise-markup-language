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
    def test_grid_roundoff_never_adds_a_second_endpoint(self):
        program = Program(load(ROOT / "integrations/movekit/recipes/mk-barbell-power-snatch.json"))
        for rate in (12, 16, 30):
            times = [f["time"] for f in program.demonstration(rate)["frames"]]
            self.assertTrue(all(b-a > 1e-10 for a, b in zip(times, times[1:])))
            self.assertEqual(times[-1], program.duration)

    def test_standing_press_balances_without_slipping(self):
        program = exercise("overhead-press")
        source = program.compile(12)
        frames = program.demonstration(12)["frames"]
        self.assertEqual(program.compile(12), source)
        self.assertEqual(frames[0], source["frames"][0])
        self.assertEqual(frames[-1], source["frames"][-1])
        middle = min(frames, key=lambda f: abs(f["time"]-program.duration/4))
        for side in ("left", "right"):
            elbow = middle["positions"][side+"Forearm"]
            self.assertGreater(elbow[2], .06)
            self.assertLess(abs(elbow[0]), .42)
        for joint, minimum, maximum in [
            ("pelvis", .012, .035), ("leftShin", .009, .03), ("head", .025, .065)
        ]:
            motion = max(dist(f["positions"][joint], frames[0]["positions"][joint]) for f in frames)
            self.assertTrue(minimum < motion < maximum, (joint, motion))
        from eml.retime import clock
        timing = clock(program)
        self.assertIsNotNone(timing)
        for f in frames:
            initial = program.sample(timing(f["time"]))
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
        from eml.retime import clock
        timing = clock(program)
        self.assertIsNotNone(timing)
        for a, b in zip(before, after):
            expected = program.sample(timing(b["time"]))
            for side in ("left", "right"):
                name = side + "Shin"
                self.assertEqual(expected["positions"][name], b["positions"][name])
            for point in ("leftPalm", "rightPalm", "leftBall", "rightBall"):
                self.assertLess(dist(a["landmarks"][point], b["landmarks"][point]), .001)
        hold = exercise("plank")
        held = hold.demonstration(12)
        track = held.pop("dynamics")
        self.assertEqual(hold.compile(12), held)
        self.assertGreater(max(v[0] for v in track)-min(v[0] for v in track), .75)

    def test_camera_clocks_preserve_boundaries_and_resolved_inputs(self):
        from eml.retime import clock, fingerprint
        from eml.video_timing import TIMING as previous
        from eml.reference_timing import CORRECTIONS
        from eml.loop_timing import LOOPS
        from eml.capture_timing import CAPTURE
        TIMING = previous | CORRECTIONS | LOOPS | CAPTURE
        self.assertFalse(CAPTURE.keys() & (previous.keys() | CORRECTIONS.keys() | LOOPS.keys()))
        found = set()
        for directory in ("exercises", "integrations/movekit/recipes", "integrations/studio/recipes"):
            for path in (ROOT / directory).glob("*.json"):
                program = Program(load(path))
                tag = fingerprint(program)
                if tag not in TIMING:
                    continue
                found.add(tag)
                source = clock(program)
                self.assertEqual(len(TIMING[tag][1]), len(program.end_times)+1)
                self.assertTrue(all(source(t) == t for t in [0, *program.end_times]))
                samples = [source(i*program.duration/300) for i in range(301)]
                self.assertTrue(all(a < b for a,b in zip(samples,samples[1:])))
                program.doc["phases"][0]["seconds"] = 3.14159
                self.assertIsNone(clock(program))
        self.assertEqual(found, set(TIMING))
        self.assertIn(fingerprint(exercise("dumbbell-front-raise")), found)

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

    def test_stride_and_jump_contacts_and_profile_guards(self):
        from eml.ground import CATALOG, preview_fps
        for name in CATALOG:
            doc = load(ROOT/"integrations/movekit/recipes"/(name+".json"))
            program = Program(doc)
            self.assertEqual(preview_fps(program, 12), 30, name)
            frames = program.demonstration(30)["frames"]
            floor = [min(f["landmarks"][s+j][1] for s in ("left","right")
                         for j in ("Heel","Ball")) for f in frames]
            self.assertTrue(all(not f["diagnostics"] for f in frames), name)
            self.assertAlmostEqual(min(floor), .003, places=5, msg=name)
            if program.repeat["mode"] == "loop":
                for j in frames[0]["positions"]:
                    self.assertLess(dist(frames[0]["positions"][j],frames[-1]["positions"][j]), 1e-6, (name,j))
            if name in ("mk-single-leg-bound", "mk-single-leg-hop"):
                self.assertTrue(all(f["landmarks"]["rightBall"][1] > .10 for f in frames))
            if name == "mk-skater-bound":
                self.assertGreater(frames[0]["landmarks"]["leftBall"][1], .10)
                self.assertGreater(frames[-1]["landmarks"]["rightBall"][1], .10)
            if name == "mk-jumping-jack":
                flights = sum(a < .01 <= b for a,b in zip(floor,floor[1:]))
                self.assertEqual(flights, 2)
                wide = min(frames, key=lambda f: abs(f["time"]-program.duration/2))
                self.assertGreater(wide["positions"]["leftFoot"][0], .32)
                self.assertLess(wide["landmarks"]["leftBall"][1], .005)
            if name == "mk-running-intervals":
                for side in ("left","right"):
                    self.assertTrue(any(f["landmarks"][side+"Ball"][1] < .005 for f in frames))
                    self.assertTrue(any(abs(f["rotations"][side+"Toe"][0]) > .18 for f in frames))
                    self.assertGreater(abs(frames[0]["rotations"][side+"Index1"][0]),.15)
                self.assertGreater(max(floor), .02)
            doc["phases"][0]["seconds"] += .1
            self.assertEqual(preview_fps(Program(doc), 12), 12)

    def test_unpinned_row_and_seated_raise_move_the_shoulder_girdle(self):
        for name in ("mk-dumbbell-row-bilateral", "mk-dumbbell-seated-lateral-raises"):
            program = Program(load(ROOT/"integrations/movekit/recipes"/(name+".json")))
            frames = program.demonstration(16)["frames"]
            def travel(j):
                return max(dist(f["positions"][j],frames[0]["positions"][j]) for f in frames)
            self.assertGreater(travel("leftUpperArm"),.012)
            self.assertLess(travel("pelvis"),1e-6)
            self.assertLess(travel("leftFoot"),1e-6)
            self.assertTrue(all(not f["diagnostics"] for f in frames))

    def test_cycle_keeps_turning_with_hands_on_the_bars(self):
        from eml.ground import CYCLING, preview_fps
        for name in CYCLING:
            doc = load(ROOT/"integrations/movekit/recipes"/(name+".json"))
            program = Program(doc)
            self.assertEqual(preview_fps(program, 12), 30)
            frames = program.demonstration(30, strict=True)["frames"]
            self.assertGreater(max(abs(f["rotations"]["spine"][2]) for f in frames), .006)
            for side in ("left", "right"):
                grip, ball = side+"Grip", side+"Ball"
                socket = "pivot2" if side == "left" else "pivot3"
                start = frames[0]["landmarks"]
                for a, b in zip(frames, frames[1:]):
                    bar = b["equipment"]["item-0"]["sockets"][socket]
                    self.assertLess(dist(bar, b["landmarks"][grip]), .001, name)
                    speed = dist(a["landmarks"][ball], b["landmarks"][ball])/(b["time"]-a["time"])
                    self.assertTrue(.81 < speed*program.duration < .90, (name, speed))
                self.assertLess(dist(start[ball], frames[-1]["landmarks"][ball]), .001)
            doc["phases"][1]["seconds"] *= 1.2
            self.assertEqual(preview_fps(Program(doc), 12), 12)

    def test_baked_controls_are_bounded_and_only_apply_to_exact_recipes(self):
        from eml.physiology import Profile, TRAINER
        from eml.baked import MUSCLES, OPTICAL
        self.assertFalse(TRAINER.keys() & MUSCLES.keys())
        self.assertEqual(len(TRAINER), 42)
        self.assertTrue(all(len(bytes.fromhex(row)) == 250 for row in TRAINER.values()))
        self.assertNotIn("107ce1585dec4d9b", TRAINER)  # Unresolved figure-four pose fit.
        self.assertTrue(set(OPTICAL).issubset(MUSCLES))
        self.assertTrue(all(len(bytes.fromhex(row)) == 250 for row in MUSCLES.values()))
        p = exercise("bodyweight-squat")
        profile = Profile(p)
        self.assertEqual(profile.capture[0], profile.capture[-1])
        self.assertEqual(profile.load[0], profile.load[-1])
        doc = load(ROOT/"exercises/bodyweight-squat.json")
        doc["phases"][0]["seconds"] *= .83
        custom = Profile(Program(doc))
        self.assertIsNone(custom.load)
        self.assertIsNone(custom.capture)
        from eml.dynamics import simulate
        raw = p.compile(16)
        self.assertNotEqual(simulate(raw,profile),simulate(raw))
        self.assertEqual(simulate(raw,custom),simulate(raw))

    def test_back_rack_grips_do_not_change_the_reference_program(self):
        from eml.alignment import aligned
        p = exercise("squat")
        original = p.compile(12)
        frames = p.demonstration(12)["frames"]
        self.assertEqual(original, p.compile(12))
        self.assertAlmostEqual(original["frames"][0]["landmarks"]["leftGrip"][0], .25)
        for f in frames:
            bar = f["equipment"]["bar"]["sockets"]
            self.assertAlmostEqual(dist(bar["leftGrip"],bar["rightGrip"]), .90)
            for hand in ("leftGrip","rightGrip"):
                self.assertLess(dist(f["landmarks"][hand],bar[hand]), .001)
        edited = Program(load(ROOT/"exercises/squat.json"), {"depth":.86})
        self.assertIs(edited,aligned(edited))

    def test_support_foot_and_loaded_arm_during_get_up(self):
        for name in ("mk-turkish-get-up","mk-kettlebell-turkish-get-up","mk-dumbbell-turkish-get-up"):
            p = Program(load(ROOT / "integrations/movekit/recipes" / (name+".json")))
            frames = p.demonstration(16)["frames"]
            for f in frames:
                self.assertLess(dist(f["landmarks"]["leftHeel"], [.132,.003,.422]),.001)
                self.assertLess(f["landmarks"]["leftBall"][1],.005)
                pos = f["positions"]
                self.assertGreater(pos["leftHand"][1]-pos["leftUpperArm"][1],.48)
            self.assertLess(min(f["positions"]["rightShin"][1] for f in frames),.09)
            self.assertGreater(max(f["positions"]["pelvis"][1] for f in frames),.82)

    def test_prone_reaches_spread_outward(self):
        p = Program(load(ROOT/"integrations/movekit/recipes/mk-prone-y-t-raises.json"))
        frames = p.demonstration(16)["frames"]
        for frame in frames:
            self.assertGreater(frame["positions"]["leftHand"][0],.25)
            self.assertLess(frame["positions"]["rightHand"][0],-.25)

    def test_loaded_phase_clock_preserves_authored_boundaries(self):
        from eml.physiology import Profile
        p = exercise("chin-up")
        source = Profile(p).resistance_clock(p)
        self.assertIsNotNone(source)
        self.assertTrue(all(source(t)==t for t in [0,*p.end_times]))
        times = [source(p.duration*i/200) for i in range(201)]
        self.assertTrue(all(b>a for a,b in zip(times,times[1:])))
        self.assertGreater(max(abs(t-p.duration*i/200) for i,t in enumerate(times)),.0001)
        for name in ("push-up","plank","overhead-press"):
            p = exercise(name)
            self.assertIsNone(Profile(p).resistance_clock(p))

    def test_optical_cues_move_the_arms_without_moving_the_soles(self):
        from unittest.mock import patch
        p = exercise("bodyweight-squat")
        with patch("eml.physiology.OPTICAL",{}):
            baseline = p.demonstration(16)["frames"]
        after = p.demonstration(16,strict=True)["frames"]
        for a,b in zip(baseline,after):
            for side in ("left","right"):
                self.assertLess(dist(a["landmarks"][side+"Ball"],b["landmarks"][side+"Ball"]),.001)
        self.assertGreater(max(dist(a["positions"]["leftHand"],b["positions"]["leftHand"])
                               for a,b in zip(baseline,after)),.03)
