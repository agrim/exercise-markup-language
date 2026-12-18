"""Secondary skeletal motion for solved EML demonstrations, in metres and degrees."""
from bisect import bisect_left
from math import asin, atan2, cos, degrees, dist, radians, sin, sqrt, tanh

from .kinematics import cross, dot, multiply, quaternion, sub, unit

SIDES = ("left", "right")
ZERO = (0., 0., 0.)


def bend(joints, joint, pitch=0., yaw=0., roll=0.):
    x, y, z = joints.get(joint, ZERO)
    joints[joint] = [x+pitch, y+yaw, z+roll]


def angles(q):
    """Return fixed XYZ degrees for a unit quaternion."""
    x,y,z,w = q
    return [degrees(atan2(2*(w*x+y*z), 1-2*(x*x+y*y))),
            degrees(asin(max(-1.,min(1.,2*(w*y-z*x))))),
            degrees(atan2(2*(w*z+x*y), 1-2*(y*y+z*z)))]


def relax(rig, joints, side, roll, curl):
    # Pronate about the actual elbow-to-wrist axis. This turns the palm
    # without displacing the wrist, even when the elbow is flexed.
    arm = side+"Forearm"
    axis = unit(rig.offsets[rig.index[side+"Hand"]])
    half = radians(roll)/2
    twist = (*(v*sin(half) for v in axis), cos(half))
    joints[arm] = angles(multiply(quaternion(joints.get(arm,ZERO)), twist))
    for key, q in rig.bindings.get(side, {}).items():
        if key in joints:
            continue
        # Interpolate from the open palm to the rig's own grip pose.
        v = curl*(.77 if "Index" in key else 1.1 if "Little" in key else 1.)
        joints[key] = angles(unit((v*q[0],v*q[1],v*q[2],1+v*(q[3]-1))))


def sequence(program, i, t, strength, joints, free):
    """Carry momentum through intermediate poses and let the hand follow the upper arm."""
    ends = program.end_times
    a = ends[i-1] if i else 0.
    width = ends[i]-a
    u = (t-a)/width
    if not 0 < u < 1:
        return
    phases = program.doc["phases"]
    phase = phases[i]
    if phase.get("ease", "smooth") != "smooth":
        return
    # Shared harmonic-mean velocity for monotone runs of smooth phases.
    # A reversal, hold or explicit easing curve ends the run.
    def neighbor(index):
        if program.repeat["mode"] == "loop":
            index %= len(ends)
        if (0 <= index < len(ends) and
                phases[index].get("ease", "smooth") == "smooth"):
            return index
        return None
    prev, following = neighbor(i-1), neighbor(i+1)
    def tangent(k, j, axis, slope):
        if k is None:
            return 0.
        delta = (program.targets[k+1][1].get(j, ZERO)[axis]
                 - program.targets[k][1].get(j, ZERO)[axis])
        v = delta/phases[k]["seconds"]
        return 2*v*slope/(v+slope) if v*slope > 0 else 0.

    before, after = program.targets[i][1], program.targets[i+1][1]
    for j in joints:
        # Do not change the leg guide, base of support, fingers or grip.
        if j not in ("spine", "chest", "neck", "head") and not j.endswith(
                ("UpperArm", "Clavicle", "Forearm")):
            continue
        side = "left" if j.startswith("left") else "right"
        lead = 0.
        if free[side]:
            # Peak offsets in seconds. The forearm catches up before the stop.
            if j.endswith("Clavicle"):
                lead = .043
            elif j.endswith("UpperArm"):
                lead = .028
            elif j.endswith("Forearm"):
                lead = -.032
        if j == "spine":
            lead = .038
        elif j == "head":
            lead = -.024
        angles = list(joints[j])
        for axis, (x, y) in enumerate(zip(before.get(j, ZERO), after.get(j, ZERO))):
            slope = (y-x)/width
            if not slope:
                continue
            m = tangent(prev, j, axis, slope)
            n = tangent(following, j, axis, slope)
            shift = width*u*(1-u)*((1-u)*m-u*n)
            if not m and not n:
                shift += min(.08, max(-.08, lead/width))*(y-x)*24*u*u*(1-u)**2
            angles[axis] += strength*shift
        joints[j] = angles


def movement(program, frames, planted):
    """Measure reach and elevation relative to the moving rib cage, not the floor."""
    start = frames[0]["rotations"]
    def signals(f):
        p = f["positions"]
        up = unit(sub(p["neck"], p["pelvis"]))
        across = unit(sub(p["leftUpperArm"], p["rightUpperArm"]))
        front = unit(cross(across, up))
        out = [p["pelvis"][1], p["pelvis"][0], up[2],
               p["leftShin"][2]-p["rightShin"][2]]
        for s in SIDES:
            arm = sub(p[s+"Forearm"], p[s+"UpperArm"])
            hand = sub(p[s+"Hand"], p[s+"UpperArm"])
            out.extend((dot(arm, up), dot(arm, front), dot(hand, front), dot(hand, up)))
        # Leg machines and wrist work may change neither the pelvis nor the
        # arm endpoints. Relative rotation still creates a bracing demand.
        def excursion(part):
            return max(sqrt(max(0.,1-dot(start[s+part], f["rotations"][s+part])**2)) for s in SIDES)
        out.extend((max(excursion("Thigh"), excursion("Shin"), excursion("Foot")),
                    max(excursion("Forearm"),excursion("Hand"))))
        return out

    path = [signals(f) for f in frames]
    origin = path[0]
    p = frames[0]["positions"]
    upright = p["neck"][1]-p["pelvis"][1] > .27
    constrained = any(c["kind"] == "support" and c.get("landmark") in
                      ("chest", "head", "neck", "spine") for c in program.doc.get("constraints", []))
    supported = constrained or any(s["body"] in ("chest","head","spine")
                                   for f in frames for s in f["supports"])
    fixed = {c["effector"] for phase in program.doc["phases"]
             for c in program.effective_contacts(phase)}
    free = {s: not any(s+k in fixed for k in ("Palm", "Grip", "Hand")) for s in SIDES}
    gaze = any(j in d.get("joints", {}) for j in ("neck", "head")
               for d in [program.doc["start"], *(q.get("detail", {}) for q in program.doc["phases"])])
    raised = {s: any(dist(a[1].get(s+"Clavicle", ZERO), program.targets[0][1].get(s+"Clavicle", ZERO)) > 3
                     for a in program.targets) for s in SIDES}
    loose = []
    for s, sign in zip(SIDES, (1,-1)):
        # Hands at the sides in lower-body work. Leave tools, hand
        # contacts, explicit hand gestures and floor exercises untouched.
        if (not planted and free[s] and upright and not program.equipment and
                all(f["positions"][s+"Hand"][1] > .26 for f in frames) and
                all(max(map(abs,x[1].get(s+"Hand", ZERO))) < 1e-4 for x in program.targets)
                and max(abs(v) for v in program.targets[0][1].get(s+"Forearm",ZERO)) < 25
                and all(x[1].get(s+"UpperArm",ZERO)[1] == 0 for x in program.targets)
                and p[s+"Hand"][1] < p[s+"UpperArm"][1]-.33
                and all(abs(x[1].get(s+"Forearm",ZERO)[1]) < 8 for x in program.targets)):
            loose.append((s,sign))
    times = [f["time"] for f in frames]
    ends = program.end_times
    holds = [(ends[i-1] if i else 0., end) for i, end in enumerate(ends)
             if program.targets[i] == program.targets[i+1] and program.item_states[i] == program.item_states[i+1]]
    if holds:
        loose.clear()
    stops = [0., program.duration, *(t for interval in holds for t in interval)]

    def at(t):
        i = bisect_left(times, t)
        if i == 0 or i == len(times):
            return path[0 if i == 0 else -1]
        u = (t-times[i-1])/(times[i]-times[i-1])
        return [x+(y-x)*u for x, y in zip(path[i-1],path[i])]

    def motion(t, source_time, amount):
        if not loose and (t <= 0 or t >= program.duration or any(a <= t <= b for a,b in holds)):
            return None
        index = min(len(ends)-1, bisect_left(ends, source_time))
        fade = min(1., min(abs(t-s) for s in stops)/.20)
        strength = amount*fade*fade*(3-2*fade)
        past, now, future = at(t-.105), at(t), at(t+.105)
        h, lateral, lean, step, *arms = [(a+2*b+c)/4-d for a,b,c,d in zip(past, now, future, origin)]
        # The clavicles rotate and translate the shoulder bases as the arms
        # elevate, retract or reach. Use elbow travel to distinguish rows from curls.
        effort = tanh(1.6*arms[8]+.6*arms[9])
        shoulders = []
        for n, s in enumerate(SIDES):
            elevation, elbow, reach, lift = arms[4*n:4*n+4]
            drive = future[7+4*n]-past[7+4*n]
            raise_arm = tanh(elevation/.24)
            travel = tanh((.75*elbow+.25*reach)/.215)
            roll = .90*effort + (1.8 if raised[s] else 8.5)*raise_arm + 1.5*tanh(drive/.14)
            shoulders.append((travel, roll, lift, drive))

        forward = .5*(shoulders[0][0]+shoulders[1][0])
        twist = tanh(shoulders[0][0]-shoulders[1][0])
        side = tanh((shoulders[0][2]-shoulders[1][2])/.42)
        lift = tanh((shoulders[0][2]+shoulders[1][2])/.55)
        speed = tanh((shoulders[0][3]+shoulders[1][3])/.21)
        drive = tanh((future[0]-past[0])/.075)
        tilt = tanh(lean/.36)
        load = tanh(-h/.20)
        stride = tanh(step/.28)
        # Share rotation across the thoracic and lumbar spine. Supported
        # torsos move less, while free hinges can extend and return under load.
        pitch = 2.1*forward - 1.9*lift + 1.6*speed + 2.6*drive + 1.7*load + .95*effort
        yaw = -5.0*twist + 2.8*stride
        roll = 2.4*side - 2.6*tanh(lateral/.20)
        scale = (.025 if supported else 1. if upright else .32)*strength
        def adjust(root, joints):
            sequence(program, index, source_time, amount, joints, free)
            for name, portion in (("spine", .36), ("chest", .64)):
                a = scale*portion
                bend(joints, name, a*pitch, a*yaw, a*roll)
            if not gaze:
                # Stabilize the gaze against trunk inclination and follow the
                # effort slightly later than the sternum.
                counter = -scale*(pitch*.8 + 5.5*tilt) + strength*(1.6*drive-.9*speed+1.4*effort)
                bend(joints, "neck", .69*counter, -.55*scale*yaw, -.58*scale*roll)
                bend(joints, "head", .31*counter, -.28*scale*yaw, -.24*scale*roll)
            for s, sign, (reach, raise_arm, _, _) in zip(SIDES,(1,-1),shoulders):
                if (s,sign) in loose:
                    unfold = tanh(max(0., shoulders[0 if s == "left" else 1][2])/.34)
                    relax(program.solver.rig, joints, s, sign*amount*(56+32*unfold), amount*(.36-.19*unfold))
                turn = -sign*strength*(7.8*reach+.85*effort)
                shrug = sign*strength*raise_arm
                bend(joints, s+"Clavicle", 0, turn, shrug)
                # Divide elevation between humerus and shoulder girdle,
                # avoiding a second full rotation of the entire arm.
                if free[s]:
                    bend(joints, s+"UpperArm", 0, -.76*turn, -.87*shrug)
        return adjust
    return motion
