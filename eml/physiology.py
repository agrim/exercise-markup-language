"""Offline optical and MyoSim tracks for exact catalog recipes only."""

from bisect import bisect_left
from math import sin, pi
from .baked import MUSCLES, OPTICAL
from .flow import bend
from .retime import fingerprint
from .trainer_profiles import PROFILES as TRAINER


def interpolate(rows, u):
    x = min(1.0, max(0.0, u)) * (len(rows) - 1)
    i = min(len(rows) - 2, int(x))
    return [a + (x - i) * (b - a) for a, b in zip(rows[i], rows[i + 1])]


class Profile:
    def __init__(self, program):
        key = fingerprint(program)
        self.duration = program.duration
        self.load = None
        self.capture = None
        # Trainer has a few distinct resolved documents under the same IDs.
        # A profile always belongs to one exact recipe, regardless of the host.
        encoded = MUSCLES.get(key) or TRAINER.get(key)
        if encoded:
            raw = bytes.fromhex(encoded)
            self.load = [
                [x / 255 for x in raw[i : i + 10]] for i in range(0, len(raw), 10)
            ]
        if key in OPTICAL:
            rows = OPTICAL[key]
            self.capture = [*rows, rows[0]]

    def resistance_clock(self, program):
        """Spend slightly more time in the loaded half of a smooth phase."""
        if (
            self.capture
            or not self.load
            or program.repeat["mode"] == "hold"
            or any(program.repeat.get("travel", []))
            or not program.posture
        ):
            return None
        from .ground import schedule

        if schedule(program):
            return None
        ends = program.end_times
        skews = []

        def effort(t):
            tension = interpolate(self.load, t / self.duration)[1:]
            return sum(v * v for v in tension) ** 0.5

        for i, phase in enumerate(program.doc["phases"]):
            a, b = ends[i - 1] if i else 0.0, ends[i]
            # Keep explicit easing, contact reaches, props on authored paths
            # and short transitions on their original clock.
            if (
                phase.get("ease", "smooth") != "smooth"
                or b - a < 0.45
                or program.item_states[i] != program.item_states[i + 1]
                or phase.get("rootAnchor")
                or program.doc.get("rootAnchor")
                or any(
                    c.get("engage") == "reach" or c["effector"].endswith("Palm")
                    for c in program.effective_contacts(phase)
                )
            ):
                skews.append(0.0)
                continue
            delta = effort(a + 0.75 * (b - a)) - effort(a + 0.25 * (b - a))
            skews.append(min(0.056, max(-0.056, 0.16 * delta)))
        if not any(skews):
            return None

        def source(t):
            i = min(bisect_left(ends, t), len(ends) - 1)
            a, b = ends[i - 1] if i else 0.0, ends[i]
            if t <= a or t >= b:
                return t
            # The maximum derivative change is .056*pi, preserving order.
            return t + (b - a) * skews[i] * sin(pi * (t - a) / (b - a)) ** 2

        return source

    def pose(self, t, strength, joints, free):
        u = t / self.duration
        if self.capture:
            pitch, roll, yaw, la, le, ra, re = [
                strength * v for v in interpolate(self.capture, u)
            ]
            bend(joints, "spine", 0.42 * pitch, 0.4 * yaw, 0.42 * roll)
            bend(joints, "chest", 0.58 * pitch, 0.6 * yaw, 0.58 * roll)
            bend(joints, "neck", -0.67 * pitch, -0.75 * yaw, -0.65 * roll)
            for side, arm, elbow in (("left", la, le), ("right", ra, re)):
                bend(joints, side + "UpperArm", arm)
                bend(joints, side + "Forearm", elbow)
        elif self.load and free and 0 < t < self.duration:
            # Small elastic yield relative to initial load. Preserve the
            # exact first/last key and let the contact solver restore grips.
            tension = interpolate(self.load, u)
            scale = strength * min(1.0, sin(pi * u) * 3) ** 2
            change = [(a - b) * scale for a, b in zip(tension, self.load[0])]
            pitch = 2.6 * change[1] + 1.1 * (change[5] + change[9])
            roll = 1.8 * (change[4] - change[8])
            bend(joints, "chest", pitch, 0, roll)
            bend(joints, "neck", -0.76 * pitch, 0, -0.75 * roll)
            for side, index, sign in (("left", 4, 1), ("right", 8, -1)):
                give = sign * 3.8 * change[index]
                bend(joints, side + "Clavicle", 0, 0, give)
                bend(joints, side + "UpperArm", 0, 0, -0.75 * give)

    def tissue(self, t, joint_angles):
        # A contraction modulates the existing flexion shapes. Keep most
        # of the anatomical angle signal even at peak activation.
        abdominal, lumbar, *loads = interpolate(self.load, t / self.duration)
        brace = min(1.0, 0.65 * abdominal + 0.48 * lumbar + 0.24 * max(loads))
        shapes = [x + 0.32 * v * (1 - x) for x, v in zip(joint_angles, loads)]
        return brace, shapes
