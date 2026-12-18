"""Contact schedules for the catalog's stride and jump templates.

Each path specifies the sole, not a root bob. The same two-link solver used
for authored contacts places knees, ankles and toes at every displayed sample.
"""
from math import cos, sin, pi, sqrt

from .kinematics import add, quaternion, rotate, sub
from .flow import bend, relax
from .retime import fingerprint

# Guard the exact source, including contacts, apparatus, duration and custom edits.
CATALOG = {
    "mk-2-to-1-landing": "68412b4412a9cb6b",
    "mk-bounds": "5747b5e21fc70722",
    "mk-box-jump": "e44f42ae3ad6f8c4",
    "mk-broad-jump": "78a64436658281b1",
    "mk-heel-and-toe-walks": "320a0804a0ed3a3f",
    "mk-high-knees-running": "cf6e0164fe236db1",
    "mk-hiking": "bfde2d1ff1f02d1e",
    "mk-incline-treadmill-walk": "f14f31e7db09ae3d",
    "mk-jump-rope": "5ca59009609fc1bd",
    "mk-jump-squats": "e62bfbdaee3ca191",
    "mk-jumping-jack": "b8041d57623bfd28",
    "mk-long-run": "398f8a2022286ac0",
    "mk-lunge-sprint": "170cd0225767d6ce",
    "mk-pogo-hops": "72478aae293dfed6",
    "mk-running-cooldown": "5af82511f5fe0ca0",
    "mk-running-intervals": "4227b1bc2fd12ce2",
    "mk-single-leg-bound": "0b3e07632c0d96fc",
    "mk-single-leg-hop": "9da2241265b9782d",
    "mk-skater-bound": "ecf0b809ece4ff97",
    "mk-sled-pull": "98a8f3e434d2bc72",
    "mk-sled-push": "b49a80703080f0ef",
    "mk-tempo-run": "8fd2746a2cfb07ad",
    "mk-timed-side-hop-test": "1fda9f1e4949f62e",
    "mk-trail-run": "ca018b17416e73f8",
    "mk-treadmill-run": "49007be78bf6e4e6",
    "mk-tuck-jump": "c1c65b663630c4bd",
    "mk-vertical-jump": "7774b778afb1a50f",
}


def smooth(value):
    u = max(0., min(1., value))
    return u*u*(3-2*u)


def curve(t, keys):
    """Shape-preserving cubic. Zero velocity only at actual direction changes."""
    def slope(i):
        if i == 0 or i == len(keys)-1:
            return 0.
        a, x = keys[i-1]
        b, y = keys[i]
        c, z = keys[i+1]
        l = (y-x)/(b-a)
        r = (z-y)/(c-b)
        return 2*l*r/(l+r) if l*r > 0 else 0.
    for i, (b, y) in enumerate(keys[1:]):
        if t <= b:
            a, x = keys[i]
            u = (t-a)/(b-a)
            return x+(y-x)*smooth(u)+(b-a)*u*(1-u)*((1-u)*slope(i)-u*slope(i+1))
    return keys[-1][1]


def stride(rig, name, t, root, joints):
    walk = name in ("hiking", "incline-treadmill-walk", "heel-and-toe-walks", "sled-push", "sled-pull")
    high = name == "high-knees-running"
    stance = .58 if walk else .35
    width = .185 if walk else .21
    phase = 2*pi*t
    rock = cos(phase-pi*stance)
    # Shift over the stance leg. Shoulder and pelvic yaw oppose one another.
    root[0] = (.031 if walk else .021)*rock
    root[1] = (-.036 if walk else -.048) - (.015 if walk else .041)*cos(2*phase-2*pi*stance)
    turn = -5.2*cos(phase)
    bend(joints, "pelvis", 0, turn, -2.2*rock)
    bend(joints, "spine", 0, -1.35*turn, 3.1*rock)
    bend(joints, "chest", 0, -.65*turn)
    bend(joints, "neck", -4, .9*turn, -.9*rock)
    if not name.startswith("sled-"):
        for s, sign in (("left",1),("right",-1)):
            swing = sign*cos(phase-.06)
            # Elbow extends on the backswing, flexes on recovery. Arm
            # opposition follows the footstrike clock even at the loop seam.
            joints[s+"UpperArm"] = [(-10+23*swing if walk else -1+39*swing), -sign*12, sign*1.5]
            joints[s+"Forearm"] = [(-20+9*swing if walk else -82+13*swing),0,0]
            joints[s+"Hand"] = [4,0,sign*4]
            relax(rig, joints, s, sign*(76 if walk else 87), .41 if walk else .64)
    feet = []
    for sign, u in ((1, t), (-1, (t+.5) % 1)):
        # Constant backward belt velocity during support. Match that velocity
        # at both ends of the swing, with a flexed recovery knee behind.
        v = -2*width/stance
        z = width+v*u
        h = 0.
        heel = -18 if name == "heel-and-toe-walks" else -10 if walk else -6
        toe = 32 if walk else 39
        pitch = curve(u/stance, [(0,heel),(.28,0),(.62,0),(1,toe)])
        if u > stance:
            f = (u-stance)/(1-stance)
            z = -width+2*width*smooth(f)+v*(1-stance)*f*(1-f)*(1-2*f)
            h = curve(f, [(0,0),(.31,.105 if walk else .245),
                          (.58,.34 if high else .07 if walk else .15),(.85,.039),(1,0)])
            pitch = curve(f, [(0,toe),(.23,44 if walk else 67),(.74,0),(1,heel)])
        toe = -min(toe, max(0., pitch))*(1-smooth((u-stance)/.16))
        feet.append((sign*(.104+.019*sin(pi*u)**2), h, z, pitch, toe))
    return feet


def jack(rig, t, root, joints):
    # Two flights. Feet spread during the first, plant wide and rebound;
    # the second returns to narrow stance. Elbows trail the shoulder sweep.
    u = (2*t) % 1
    f = min(1., max(0., (u-.29)/.42))
    flight = 4*f*(1-f)
    spread = smooth(f) if t < .5 else 1-smooth(f)
    reach = .5-.5*cos(2*pi*t)
    absorb = sin(pi*min(1., abs(u-.5)/.5))**2
    root[1] = -.025-.063*spread+.054*flight-.046*absorb
    root[2] = -.032*absorb
    joints["spine"] = [6*absorb,0,0]
    joints["neck"] = [-4*absorb,0,0]
    for s, sign in (("left",1),("right",-1)):
        joints[s+"Clavicle"] = [0,0,sign*14*reach]
        joints[s+"UpperArm"] = [-6,sign*5,sign*(4+142*reach)]
        joints[s+"Forearm"] = [-10-15*sin(2*pi*t-.14)**2,0,0]
        relax(rig,joints,s,sign*(65-38*reach),.29-.19*reach)
    return [(sign*(.086+.285*spread), .099*flight, 0., 16*flight, 0.) for sign in (1,-1)]


def jump(program, name, t, root, joints):
    # Stance remains on the take-off surface through the countermovement.
    # The landing surface may be higher, or displaced laterally/forward.
    end = program.targets[-1][0]
    apex = program.targets[2][0]
    low = name in ("jump-rope","pogo-hops")
    tuck = name in ("tuck-jump","box-jump")
    single = name in ("single-leg-bound", "single-leg-hop")
    skater = name == "skater-bound"
    a, b = (.391,.566) if low else (.352,.61)
    f = min(1.,max(0.,(t-a)/(b-a)))
    flight = 4*f*(1-f)
    advance = smooth(f)
    landing = end[1]*advance
    # Redirect forward travel through the hips before the toe leaves the ground.
    carry = smooth((t-a+.083)/(b-a+.166))
    depth = -program.targets[1][0][1]
    fold = curve(t, [(0,0),(.247,1),(a,0),(b,0),(.71,1),(1,0)])
    # A hop keeps the swing foot off the ground throughout. A skater
    # launches off the outside leg and catches on the opposite side.
    support = (1. if single else 2*advance-1 if skater else
               advance if name == "2-to-1-landing" else 0.)
    root[0] = end[0]*carry + .085*support
    if single or skater:
        bend(joints, "spine", 0, -5*support*fold, 3*support*fold)
    root[2] = end[2]*carry - max(0, depth)*.62*fold
    root[1] = landing-.023-max(.037,depth)*fold + (apex[1]-.5*end[1])*flight
    soles = []
    for sign in (1,-1):
        h = landing + (apex[1]-.5*end[1])*flight + (.265*flight**2 if tuck else .018*flight)
        free = max(0., -sign*support)
        h += free*(.15+.04*fold)
        z = end[2]*advance + (.13 if tuck else -.055)*flight
        z -= free*(.21+.10*fold)
        soles.append((end[0]*advance+sign*.112, h, z, (12 if tuck else 23)*flight+24*free, 0.))
    return soles


# Static handlebars only. The assault bike has its own moving hand paths.
CYCLING = {
    "mk-cycling-warmup": "4ed2626a4c0c8e11",
    "mk-hill-climb-repeats": "bfdd83881123c0e0",
    "mk-steady-state-ride": "a7d5c4e2b500697f",
    "mk-cycling-cooldown": "6985976497e3b746",
    "mk-cycling-intervals": "8fdd504b42cb079c",
    "mk-indoor-cycling-spin": "524b543edb6fa44a",
    "mk-cycling-sprint": "8acb4ae3edf82300",
}


def cycling(program):
    """Join the eight pedal targets into one unbroken crank revolution."""
    first = program.sample(0)
    standing = program.doc["id"] in ("mk-hill-climb-repeats", "mk-cycling-sprint")
    effort = 1. if standing else .56

    def pedal(t, root, joints, contacts):
        angle = 2*pi*t/program.duration
        shift = effort*sin(angle)
        root[0] += (.016 if standing else .004)*shift
        root[1] += (.008 if standing else .002)*sin(angle)**2
        bend(joints, "spine", .85*effort*sin(2*angle), 1.2*shift, 1.9*shift)
        bend(joints, "chest", 0, -2.6*shift, -.72*shift)
        bend(joints, "neck", -.65*effort*sin(2*angle), shift, -.9*shift)
        for s, sign in (("left", 1), ("right", -1)):
            # The source orbit has slightly different horizontal and
            # vertical radii to accommodate the pedal's attachment offset.
            point = [sign*.145, .397+sign*.135*cos(angle), .12+sign*.139*sin(angle)]
            contacts.append(dict(effector=s+"Ball", target={"point":point},
                                 pole=[sign*.065,.66,1], rotation=[6+sign*5*sin(angle),0,0]))
            p = first["positions"]
            # Turn the forearm before wrapping the hand over the bar.
            relax(program.solver.rig, joints, s, sign*135, 1.)
            socket = "pivot2" if sign == 1 else "pivot3"
            contacts.append(dict(effector=s+"Grip", target={"item":"item-0", "socket":socket},
                                 rotation=[-100,0,180],
                                 pole=sub(p[s+"Forearm"], p[s+"UpperArm"])))
    return pedal


def preview_fps(program, fps):
    """Resolve toe roll and brief flights at 30 Hz in live players."""
    key = program.doc["id"]
    signature = CATALOG.get(key) or CYCLING.get(key)
    if signature and fingerprint(program) == signature:
        return max(fps, 30)
    return fps


def schedule(program):
    key = program.doc["id"]
    if key in CYCLING and fingerprint(program) == CYCLING[key]:
        return cycling(program)
    if key not in CATALOG or fingerprint(program) != CATALOG[key]:
        return None
    name = key[3:]
    rig = program.solver.rig
    gait = program.doc["phases"][0]["id"] == "stride-1"

    def plant(t, root, joints, contacts):
        u = t/program.duration
        if program.repeat["mode"] == "loop" and u >= 1-1e-9:
            u = 0.
        if gait:
            feet = stride(rig, name, u, root, joints)
        elif name == "jumping-jack":
            feet = jack(rig, u, root, joints)
        else:
            feet = jump(program, name, u, root, joints)
        pelvis = quaternion(joints.get("pelvis",(0,0,0)))
        for s, sign, (x, h, z, pitch, toe) in zip(("left","right"),(1,-1),feet):
            foot = rig.rest[rig.index[s+"Foot"]]
            orientation = [pitch, sign*4, 0.]
            heel = rotate(quaternion(orientation), sub(rig.landmarks[s+"Heel"],foot))
            # Keep the toes on the surface as the heel rises. The ball is
            # behind the tip of the mesh, so rotating a rigid foot around the
            # ball would drive the ends of the toes through the floor.
            joints[s+"Toe"] = [toe,0,0]
            pivot = rig.rest[rig.index[s+"Toe"]]
            offset = sub(rig.landmarks[s+"Ball"],pivot)
            ball = rotate(quaternion(orientation), add(sub(pivot,foot),rotate(quaternion((toe,0,0)),offset)))
            y = .003+h-min(heel[1],ball[1])
            # Bound extension before IK, allowing a small bend even at toe-off.
            hip = add(add(root,rig.rest[0]),rotate(pelvis,rig.offsets[rig.index[s+"Thigh"]]))
            reach = sqrt(max(0.,.804**2-(x-hip[0])**2-(z-hip[2])**2))
            root[1] -= max(0.,hip[1]-y-reach)
            joints[s+"Thigh"] = [-25,0,0]
            joints[s+"Shin"] = [50,0,0]
            joints[s+"Foot"] = [-25,0,0]
            contacts.append(dict(effector=s+"Heel", target={"point":add((x,y,z),heel)},
                                 pole=[sign*.08,0,1], rotation=orientation))
    return plant
