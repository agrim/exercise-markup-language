"""Reduced-order dynamics for demonstration playback. Positions in metres, time in seconds."""
from bisect import bisect_right
from math import atan2, ceil, cos, hypot, pi, sin, tanh

from .kinematics import dot, sub, unit

SIDES = ("left", "right")
# Lumped body mass fractions at rig pivots (sum 1). Equipment is a visual
# estimate relative to body weight. EML doesn't specify the physical load.
MASS = {"pelvis": .16, "spine": .12, "chest": .22, "head": .08}
for side in SIDES:
    MASS.update({side+"UpperArm": .014, side+"Forearm": .024, side+"Hand": .012,
                 side+"Thigh": .052, side+"Shin": .078, side+"Foot": .030})
LOAD = {"dumbbell": .055, "kettlebell": .08, "barbell": .2, "ez-bar": .13,
        "medicine-ball": .035, "weight-plate": .07}


def center(frame, equipment):
    p = frame["positions"]
    masses = [(p[k], m) for k, m in MASS.items()]
    for item in equipment:
        if item["kind"] in LOAD:
            masses.append((frame["equipment"][item["id"]]["position"], LOAD[item["kind"]]))
    total = sum(m for _, m in masses)
    return tuple(sum(v[j]*m for v, m in masses)/total for j in range(3))


def balance(frames, times, equipment):
    """Linear inverted pendulum pressure estimate for established two-foot contact."""
    centers = [center(f, equipment) for f in frames]
    soles = [frames[0]["landmarks"][s+k] for s in SIDES for k in ("Heel", "Ball")]
    floor = min(p[1] for p in soles)

    def position(t, axis):
        i = bisect_right(times, t)
        if i == 0 or i == len(times):
            return centers[0 if not i else -1][axis]
        u = (t-times[i-1])/(times[i]-times[i-1])
        return (1-u)*centers[i-1][axis] + u*centers[i][axis]

    def offset(t, axis):
        # Smooth before differentiating so irregular authored boundaries don't
        # act like impacts. Small residual sway is allowed inside the support.
        h = .18
        def smooth(t):
            return (position(t-h, axis)+2*position(t, axis)+position(t+h, axis))/4
        x = smooth(t)
        a = (smooth(t-h)-2*x+smooth(t+h))/(h*h)
        pressure = x - max(0, position(t, 1)-floor)*a/9.81
        low, high = min(v[axis] for v in soles), max(v[axis] for v in soles)
        edge = pressure - max(low, min(high, pressure))
        return -.010*tanh((pressure-centers[0][axis]+2*edge)/.043)
    return [(offset(t, 0), offset(t, 2)) for t in times]


def tissue(frame, equipment):
    p = frame["positions"]
    torso = unit(sub(p["neck"], p["pelvis"]))
    response = []
    for side in SIDES:
        def axis(a, b):
            return unit(sub(p[side+b], p[side+a]))
        arm, leg = axis("UpperArm", "Forearm"), axis("Thigh", "Shin")
        elbow = .5-.5*dot(arm, axis("Forearm", "Hand"))
        knee = .5-.5*dot(leg, axis("Shin", "Foot"))
        shoulder, hip = .5+.5*dot(arm, torso), .5+.5*dot(leg, torso)
        # Horizontal lever arms approximate gravitational moments about the
        # elbow and shoulder. Count only implements near this hand.
        hand = p[side+"Hand"]
        load = .018
        for item in equipment:
            if item["kind"] in LOAD:
                obj = frame["equipment"][item["id"]]
                if min(hypot(*sub(hand, v)) for v in [obj["position"], *obj["sockets"].values()]) < .22:
                    load += LOAD[item["kind"]] / (2 if item["kind"] == "barbell" else 1)

        def moment(joint):
            dx, _, dz = sub(hand, p[side+joint])
            return tanh(load*hypot(dx, dz)/.024)
        response.extend((elbow+.17*moment("Forearm")*(1-elbow), knee,
                         shoulder+.16*moment("UpperArm")*(1-shoulder), hip))
    return center(frame, equipment)[1], response


def simulate(clip, profile=None):
    """Bake uniform, seekable 0..1 controls. No integrator runs on the render thread."""
    frames, duration = clip["frames"], clip["duration"]
    times = [f["time"] for f in frames]
    signals = [tissue(f, clip["equipment"]) for f in frames]
    loaded = profile is not None and profile.load is not None
    if loaded:
        pressures = []
        for i,(height,angles) in enumerate(signals):
            load,shapes = profile.tissue(times[i],angles)
            pressures.append(load)
            signals[i] = (height,shapes)
    count = min(3600, max(12, ceil(duration*16)))
    steps = min(8, max(1, ceil(duration/count*96)))
    dt = duration/(count*steps)
    cycles = max(1, round(duration/4))
    heights = [v[0] for v in signals]
    bottom, span = min(heights), max(heights)-min(heights)
    effort = min(1, span/.025) if cycles == 1 else 0
    # Align the underlying breath with the first harmonic of the load cycle.
    # A squat starts high and a press starts low. A fixed respiratory phase
    # can otherwise cancel the motion in a shallow hinge. Weight by seconds
    # so an extra authored key near an existing sample gets no extra vote.
    offset = 0.
    if effort > .1 and clip["repeat"]["mode"] != "once":
        mean = sum((a+b)*(t-s)/2 for a, b, s, t in
                   zip(heights, heights[1:], times, times[1:]))/duration
        x = y = 0.
        for i in range(1, len(times)):
            weight = (times[i]-times[i-1])*(mean-(heights[i]+heights[i-1])/2)
            angle = pi*(times[i]+times[i-1])/duration
            x += weight*cos(angle)
            y += weight*sin(angle)
        if hypot(x, y) > .04*span*duration:
            offset = atan2(y, x)
    depth = min(1, duration/cycles/2.8)
    periodic = clip["repeat"]["mode"] != "once"
    shape = [.5, .5, *signals[0][1]]
    velocity = [0.]*10
    output = []
    # Settle cyclic loads before recording. For a single take start at rest.
    warm = min(count, ceil(1.6*count/duration)) if periodic else 0
    for n in range(-warm*steps, count*steps+1):
        f = n/(count*steps)
        t = (f % 1 if f < 0 else f)*duration
        i = min(len(times)-1, max(1, bisect_right(times, t)))
        u = (t-times[i-1])/max(1e-9, times[i]-times[i-1])
        (h0, a), (h1, b) = signals[i-1:i+1]
        joints = [x+(y-x)*u for x, y in zip(a, b)]
        # Higher potential energy releases the chest during a lift. In a
        # squat the load descends first, reversing the breathing relationship.
        lift = (h0+(h1-h0)*u-bottom)/max(.001, span)
        phase = 2*pi*cycles*f - offset
        rest = .5+.46*cos(phase+.15*sin(phase))
        pressure = depth*(rest*(1-.78*effort)+.78*effort*(1-lift))
        brace = .15*max(joints[3], joints[7])
        if loaded:
            tension = pressures[i-1]+u*(pressures[i]-pressures[i-1])
            brace += .36*tension
            pressure *= 1-.14*tension
        targets = [pressure+.16*(shape[1]-shape[0]), pressure*(1-brace)+brace, *joints]
        if not periodic and n == 0:
            shape = targets.copy()
        # Implicit damped springs, with faster shortening than relaxation.
        # Abdomen responds before ribs. Joint deformation carries momentum
        # across reversals while anatomical angles remain authoritative.
        for j, target in enumerate(targets):
            omega = (10 if j == 0 else 17) if j < 2 else (43 if target > shape[j] else 32)
            k = dt*omega
            velocity[j] = (velocity[j]+k*omega*(target-shape[j]))/(1+1.65*k+k*k)
            shape[j] += dt*velocity[j]
        if n >= 0 and n % steps == 0:
            output.append([round(min(1., max(0., x)), 4) for x in shape])
    if periodic:
        output[-1] = output[0].copy()
    return output
