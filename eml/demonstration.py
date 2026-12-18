"""Motion for demonstration playback. Authored samples remain the reference for analysis."""
import math
from bisect import bisect_left

from .posture import speed_findings
from .retime import clock, fingerprint
from .kinematics import rotate, sub, unit
from .flow import movement
from .ground import schedule
from .dynamics import balance, simulate
from .physiology import Profile

SIDES = ("left", "right")


def clamp(x):
    return min(1.0, max(-1.0, x))


def demonstrate(program, clip, *, recipe=None):
    # Calibrations identify the original authored recipe even when the
    # demonstration has a corrected setup with a different grip or stance.
    recipe = program if recipe is None else recipe
    profile = Profile(recipe)
    source = clock(recipe) or profile.resistance_clock(program)
    if source and not any(f["diagnostics"] for f in clip["frames"]):
        result = []
        for original in clip["frames"]:
            t = original["time"]
            frame = program.sample(source(t))
            frame["time"] = t
            if frame["diagnostics"] or speed_findings(result[-1] if result else None, frame):
                source = None
                break
            result.append(frame)
        else:
            clip = {**clip, "frames": result}
    result = coordinate(program, clip, source, profile)
    if any(f["diagnostics"] for f in result["frames"]):
        return result
    return {**result, "dynamics": simulate(result, profile)}


def coordinate(program, clip, source, profile):
    frames = clip["frames"]
    if (not program.posture or program.repeat["mode"] == "hold"
            or any(program.repeat.get("travel", [])) or any(f["diagnostics"] for f in frames)):
        return clip
    base = response_builder(program, clip)
    plant = schedule(program)
    follow = movement(program, frames, plant is not None)
    press = program.doc["id"] in ("overhead-press","mk-smith-machine-overhead-press") and fingerprint(program) in (
        "246af91c04306cfc", "e21ae650e21f1ea6")
    # Back off the whole take if the secondary path violates a grip, floor
    # contact, pad, clearance or velocity constraint. Never patch one frame.
    attempts = [(1, 1), (.65, .55), (.3, .22)]
    if base:
        attempts.extend([(1, 0), (.5, 0), (.25, 0)])
    elif plant:
        attempts.append((0, 0))
    for primary, secondary in attempts:
        result = []
        for authored in frames:
            t = authored["time"]
            at = source(t) if source else t
            transfer = base(t, primary) if base else None
            chain = follow(t, at, secondary) if secondary else None

            def adjust(root, joints):
                contacts, poles = [], {}
                if chain:
                    chain(root, joints)
                if transfer:
                    transfer(root, joints)
                if plant:
                    plant(t, root, joints, contacts)
                if secondary and (chain or profile.capture):
                    profile.pose(t, secondary, joints, bool(transfer) and not authored["supports"])
                if press:
                    # Roll the elbow plane forward through the face pass.
                    # The bar path, both grips and the limb lengths stay fixed.
                    p = authored["positions"]
                    for s, sign in (("left",1),("right",-1)):
                        shoulder = p[s+"UpperArm"]
                        ray = unit(sub(p[s+"Hand"], shoulder))
                        angle = -sign*secondary*.39*math.sin(2*math.pi*t/program.duration)**2
                        turn = (*(x*math.sin(angle) for x in ray),math.cos(angle))
                        poles[s+"Grip"] = rotate(turn,sub(p[s+"Forearm"],shoulder))
                return contacts, poles

            if transfer or chain or plant or profile.capture:
                frame = program.sample(at, adjust=adjust)
                frame["time"] = t
            else:
                frame = authored
            if frame["diagnostics"] or speed_findings(result[-1] if result else None, frame):
                break
            result.append(frame)
        else:
            return {**clip, "frames": result}
    return clip


def response_builder(program, clip):
    frames = clip["frames"]
    if (not program.posture or program.repeat["mode"] == "hold"
            or any(program.repeat.get("travel", [])) or any(f["diagnostics"] for f in frames)
            or program.doc.get("rootAnchor")):
        return None
    # Do not change support during steps, reaches, or transfers to another apparatus.
    common = None
    for phase in program.doc["phases"]:
        pins = program.effective_contacts(phase)
        if phase.get("rootAnchor") or any(c.get("engage") == "reach" for c in pins):
            return None
        points = {c["effector"] for c in pins}
        common = points if common is None else common & points
    start = frames[0]["positions"]
    upright = start["head"][1] - start["pelvis"][1] > .55
    height = start["pelvis"][1] - start["leftFoot"][1]
    prone = (start["head"][2] - start["pelvis"][2] > .42 and
             all(side + tip in common for side in SIDES for tip in ("Palm", "Ball")))
    planted = all(side + "Heel" in common for side in SIDES)
    if not prone and not (upright and planted and height >= .37):
        return None
    seated = not prone and height < .59
    excursion = max(math.dist(f["positions"]["pelvis"], start["pelvis"]) for f in frames)
    if seated and excursion > .02:
        return None

    times = [f["time"] for f in frames]
    # Use the solved path, including hand IK. Distances are in metres. Opposing
    # arm paths carry different moments even when the hands end at the same height.
    def signals(p):
        def delta(j, axis):
            return p[j][axis] - start[j][axis]
        left, right = (delta(side + "Hand", 1) for side in SIDES)
        reach = sum(delta(side + "Hand", 2) for side in SIDES)
        twist = delta("leftHand", 2) - delta("rightHand", 2)
        return (clamp((left + right) / 1.22), clamp((left - right) / .46),
                clamp(reach / .72), clamp(twist / .38), clamp(-delta("pelvis", 1) / .30))

    path = [signals(f["positions"]) for f in frames]
    if max(abs(x) for sample in path for x in sample) < .04:
        return None

    if planted and not seated and not prone and excursion <= .02:
        shifts = balance(frames, times, program.equipment)
        path = [(*sample, *offset) for sample, offset in zip(path, shifts)]
    else:
        path = [(*sample, 0., 0.) for sample in path]

    def at(t):
        i = bisect_left(times, t)
        if not i or i == len(times):
            return path[0 if not i else -1]
        u = (t - times[i-1]) / (times[i] - times[i-1])
        return tuple(a + u * (b-a) for a, b in zip(path[i-1], path[i]))

    # Explicit edits take priority over inferred movement, including gaze.
    edited = set(program.doc["start"].get("joints", {}))
    for phase in program.doc["phases"]:
        edited.update(phase.get("detail", {}).get("joints", {}))

    stops = [0.0]
    for i, end in enumerate(program.end_times):
        if program.targets[i] == program.targets[i+1] and program.item_states[i] == program.item_states[i+1]:
            stops.extend((program.end_times[i-1] if i else 0.0, end))
    stops.append(program.duration)

    def response(t, amount):
        # A short symmetric filter removes midrange corners. Pelvis leads the
        # load, upper back follows it, and the eyes settle last.
        past, now, future = at(t-.12), at(t), at(t+.12)
        rise, side, reach, turn, depth, lateral, forward = (
            (a + 2*b + c) / 4 for a, b, c in zip(past, now, future)
        )
        drive = clamp((future[0] - past[0]) * 4)
        drift = clamp((future[4] - past[4]) * 4)
        lift = max(0, rise)
        passage = 4 * lift * (1 - lift)
        stop = bisect_left(stops, t)
        if stop % 2 == 0 or stop == len(stops) or t == stops[stop]:
            return None
        fade = min(1, (t-stops[stop-1]) / .18, (stops[stop]-t) / .18)
        strength = amount * fade * fade * (3 - 2 * fade)

        def adjust(root, joints):
            def bend(joint, pitch=0, yaw=0, roll=0):
                if joint in edited or (joint.endswith("Clavicle") and "bothClavicle" in edited):
                    return
                joints[joint] = [
                    v + strength*d for v, d in
                    zip(joints.get(joint, (0, 0, 0)), (pitch, yaw, roll))
                ]

            if prone:
                # The scapulae retract as the chest descends. The palms and
                # balls of the feet are re-solved after this small weight shift.
                # The legs are nearly straight. Translate the shoulders by
                # rotating the trunk rather than unlocking the knees.
                bend("chest", .85*drift - .65*depth)
                bend("neck", -2.5*depth - 1.4*drift)
                bend("head", 1.4*depth)
                for sign, name in zip((1, -1), SIDES):
                    bend(name + "Clavicle", 0, sign * (5*depth + 1.2*drift))
                return

            if excursion > .02:
                # Preserve the authored squat/hinge path. Follow through with
                # the thorax and keep the gaze steadier as the trunk inclines.
                bend("chest", 1.4*drift)
                bend("neck", -3.2*drift)
                bend("head", 1.1*drift)
                return

            if seated:
                # Keep the pelvis on the seat and the back against its support.
                bend("chest", -.18*rise + .06*drive, -1.4*turn, .85*side)
            else:
                # Shift pressure over the planted feet. IK redistributes this
                # displacement across both ankles, knees and hips.
                root[0] += strength * (.011*side - .005*turn + lateral)
                root[1] += strength * (.008*lift - .006*passage - .003*drive)
                root[2] += strength * (.010*lift - .012*reach + .006*drive + forward)
                bend("spine", -1.6*reach - 1.25*passage + .7*rise, 1.6*turn, .9*side)
                bend("chest", -1.45*passage + .8*rise - .6*drive, -4*turn, 1.4*side)

            # Retract as the load passes the face, then come back under it.
            tuck = 4*passage - 2.8*rise + .65*drive
            if seated:
                tuck += 1.7*passage - 5.0*rise
            bend("neck", -tuck, 1.2*turn, -1.2*side)
            bend("head", .82*tuck - 1.2*rise + .55*drive, .9*turn, -.8*side)
            for sign, name in zip((1, -1), SIDES):
                bend(name + "Clavicle", 0, -sign * 2.5 * reach,
                     sign * (1.3*rise - .85*drive + sign*.9*side))
        return adjust

    return response
