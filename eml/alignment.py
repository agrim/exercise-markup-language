"""Display-only setup corrections for exact catalog poses.

The authoring solver and edited recipes keep their original targets.
Coordinates in metres, local Euler angles in degrees.
"""

from copy import deepcopy
from .retime import fingerprint

POSES = {
    "mk-dumbbell-bulgarian-split-squat": "6f30e54de4f10f88",
    "mk-suspension-assisted-single-leg-squat": "3cf9b11a48517102",
    "mk-suspension-lunge": "7e4755276001445f",
    "crunch": "d6c909b488c00dc4",
    "mk-suspension-biceps-curl": "5b04cff5d3a02c88",
    "mk-kettlebell-windmill": "2ce91d7d4c5f54e4",
    "mk-band-lateral-raise": "8d52a68cde1c4506",
    "mk-suspension-chest-press": "f23ee942aa4319aa",
    "hip-adduction": "d01ea9f4153d403c",
    "mk-90-90-hip-switches": "1c32162ab386a923",
    "mk-back-extension": "41f4976c047fde0d",
    "mk-barbell-banded-back-squat": "768b2f83ef8464a9",
    "mk-barbell-box-squats": "9bc4ad44b844b488",
    "mk-barbell-bulgarian-split-squat": "574e6e00e94a1a48",
    "mk-barbell-forward-lunges": "5ec57481a4457e5e",
    "mk-barbell-lunge": "ec186176a51b597b",
    "mk-barbell-reverse-lunge": "06fb0a5f9227498a",
    "mk-barbell-split-squat": "8661db666f7227aa",
    "mk-barbell-step-up-knee-drive": "99b0dc2a2ab88f61",
    "mk-barbell-walking-lunge": "8c4e23599c212b44",
    "mk-dumbbell-turkish-get-up": "566be708627de9ac",
    "mk-kettlebell-turkish-get-up": "e31c3d0338395ed8",
    "mk-prone-y-t-raises": "7cfbf7427d339a52",
    "mk-single-leg-back-extension": "5a4ed583ebe76668",
    "mk-single-leg-barbell-squat": "d2597489721aa803",
    "mk-smith-machine-bulgarian-split-squat": "a88d9199190fc369",
    "mk-smith-machine-calf-raise": "3ae2831623fcfe76",
    "mk-toes-to-bar": "7642eef6305405bc",
    "mk-turkish-get-up": "3a103db5afe256b4",
    "squat": "22b47b7f472c57dd",
}

# Position the supporting heel under the body as it moves from the floor
# to standing. Reverse the same sequence to lower the bell.
ROOTS = [
    [0, -0.72, -0.015],
    [-0.026, -0.68, -0.036],
    [-0.053, -0.62, 0.008],
    [-0.04, -0.49, 0.045],
    [-0.038, -0.457, 0.04],
    [-0.01, -0.38, 0.059],
    [0, -0.385, 0.099],
    [0.02, -0.145, 0.225],
    [0, -0.011, 0.44],
]
# Nine setup poses fitted to a planted support hand during the bridge,
# a low trailing knee during the sweep and a vertically stacked weight.
GET_UP = [
    {
        "rightThigh": [2.15, 1.41, -5.46],
        "rightShin": [8.78, 1.17, -2.0],
        "rightFoot": [0.15, 0.43, -0.89],
        "leftUpperArm": [-100.1, -4.6, 5.82],
        "rightUpperArm": [16.18, 0.04, -41.44],
        "rightForearm": [-3.0, 3.09, 10.26],
        "rightHand": [6.76, 0.89, 4.11],
        "spine": [11.63, -1.73, -6.0],
        "chest": [6.3965000000000005, -0.9515, -3.3000000000000003],
    },
    {
        "rightThigh": [-15.65, -2.44, -5.32],
        "rightShin": [3.31, 0.83, -2.0],
        "rightFoot": [-4.16, 0.23, -1.86],
        "leftUpperArm": [-92.21, 10.87, 3.97],
        "rightUpperArm": [22.05, 0.04, -36.77],
        "rightForearm": [-23.19, 8.67, 2.26],
        "rightHand": [16.73, 2.77, -0.85],
        "spine": [-9.19, -12.71, -0.06],
        "chest": [-5.0545, -6.990500000000001, -0.033],
    },
    {
        "rightThigh": [-46.59, -5.32, -1.11],
        "rightShin": [13.82, 1.78, -2.0],
        "rightFoot": [2.8, 0.56, -0.55],
        "leftUpperArm": [-114.49, 22.01, -3.01],
        "rightUpperArm": [24.87, -0.38, -32.16],
        "rightForearm": [-11.05, 2.81, -4.15],
        "rightHand": [-18.94, 3.59, -6.35],
        "spine": [-14.23, -13.24, 13.13],
        "chest": [-7.826500000000001, -7.282000000000001, 7.221500000000001],
    },
    {
        "rightThigh": [-34.96, -6.44, -2.09],
        "rightShin": [10.77, 1.9, -2.0],
        "rightFoot": [-0.37, 0.51, -1.24],
        "leftUpperArm": [-109.5, 30.0, -12.37],
        "rightUpperArm": [25.69, 1.98, -42.11],
        "rightForearm": [-3.77, -1.26, -10.29],
        "rightHand": [-25.24, 1.31, -8.59],
        "spine": [-18.91, -15.36, 22.13],
        "chest": [-10.400500000000001, -8.448, 12.1715],
    },
    {
        "rightThigh": [-94.79, -35.0, -12.87],
        "rightShin": [135.0, 2.0, 2.0],
        "rightFoot": [0.39, 10.0, -10.0],
        "leftUpperArm": [-111.77, 30.0, -22.87],
        "rightUpperArm": [28.02, 2.52, -47.82],
        "rightForearm": [-3.33, -3.44, -11.3],
        "rightHand": [-27.15, -0.25, -9.09],
        "spine": [-26.85, -11.21, 28.58],
        "chest": [-14.767500000000002, -6.165500000000001, 15.719000000000001],
    },
    {
        "rightThigh": [-1.44, 4.79, -13.14],
        "rightShin": [118.89, 2.0, -2.0],
        "rightFoot": [-45.0, -10.0, 0.58],
        "leftUpperArm": [-125.35, 30.0, -39.11],
        "rightUpperArm": [31.72, 4.66, -60.05],
        "rightForearm": [-3.0, -11.53, -8.74],
        "rightHand": [-21.54, -4.23, -12.7],
        "spine": [-27.0, -3.68, 38.0],
        "chest": [-14.850000000000001, -2.0240000000000005, 20.900000000000002],
    },
    {
        "rightThigh": [-2.2, -0.26, -11.51],
        "rightShin": [94.39, 0.11, -0.37],
        "rightFoot": [-6.71, -1.6, 0.33],
        "leftUpperArm": [-165.51, 6.19, -8.27],
        "rightUpperArm": [3.67, -0.41, -22.8],
        "rightForearm": [-6.42, -2.91, -2.43],
        "rightHand": [-2.18, -1.02, -2.14],
        "spine": [-6.87, -2.68, 11.15],
        "chest": [-3.7785, -1.4740000000000002, 6.1325],
    },
    {
        "rightThigh": [6.45, 4.93, -3.0],
        "rightShin": [56.36, 2.0, -1.99],
        "rightFoot": [-5.15, -0.45, -1.13],
        "leftUpperArm": [-169.25, 1.0, 4.82],
        "rightUpperArm": [-1.42, -0.35, -10.23],
        "rightForearm": [-12.65, -0.06, 0.97],
        "rightHand": [-0.35, 0.01, -0.1],
        "spine": [-1.81, -5.66, 2.18],
        "chest": [-0.9955000000000002, -3.1130000000000004, 1.1990000000000003],
    },
    {
        "rightThigh": [-16.13, 8.54, -3.71],
        "rightShin": [39.33, -2.0, -2.0],
        "rightFoot": [-42.05, -10.0, -10.0],
        "leftUpperArm": [-170.57, -0.01, 7.39],
        "rightUpperArm": [3.66, 0.26, -7.03],
        "rightForearm": [-12.11, 0.75, 1.33],
        "rightHand": [-0.56, 0.25, 0.21],
        "spine": [-1.6, -1.48, 0.48],
        "chest": [-0.8800000000000001, -0.8140000000000001, 0.264],
    },
]


def get_up(doc):
    doc["contacts"] = [
        {
            "effector": "leftHeel",
            "target": {"point": [0.132, 0.003, 0.422]},
            "rotation": [0, 0, 0],
            "pole": [0.09, 1, 0.8],
        }
    ]
    phases = doc["phases"]
    for i, pose in enumerate([doc["start"]] + [p["detail"] for p in phases[:-1]]):
        k = min(i, len(phases) - i)
        pose["root"] = ROOTS[k].copy()
        pose["joints"].update(deepcopy(GET_UP[k]))


def aligned(program):
    """Retarget before contact solving, without mutating the recipe."""
    from .program import Program

    k = program.doc["id"]
    if k not in POSES or fingerprint(program) != POSES[k]:
        return program
    d = deepcopy(program.doc)
    start = d["start"]
    j = start.setdefault("joints", {})
    if k.endswith("turkish-get-up"):
        get_up(d)
    elif any(a["kind"] == "barbell" for a in d["equipment"]):
        # A narrow front grip folded the elbows past the back-rack reach.
        bar = next(a for a in d["equipment"] if a["kind"] == "barbell")
        bar["sockets"] = {"leftGrip": [0.45, 0, 0], "rightGrip": [-0.45, 0, 0]}
        for state in [d, *d["phases"]]:
            for c in state.get("contacts", []):
                if c["effector"].endswith("Grip"):
                    c["pole"] = [
                        0.5 if c["effector"] == "leftGrip" else -0.5,
                        -1,
                        -1.35,
                    ]
    elif k.endswith("back-extension"):
        j.update(bothUpperArm=[-68, 0, 10], bothForearm=[-101, 0, 0])
    elif k == "mk-prone-y-t-raises":
        # Spread the arms away from midline in the prone frame.
        j["bothUpperArm"] = [-158, 0, -20]
        d["phases"][0]["detail"]["joints"]["bothUpperArm"] = [-175, 0, -78]
    elif k == "mk-toes-to-bar":
        # Share hip closure with posterior pelvic tilt.
        d["phases"][0]["detail"]["joints"].update(
            pelvis=[-27, 0, 0], bothThigh=[-120, 0, 3], spine=[36, 0, 0]
        )
    elif k == "mk-90-90-hip-switches":
        j.update(pelvis=[-12, 0, 0], spine=[12, 0, 0])
        for ph in [start] + [p.get("detail", {}) for p in d["phases"]]:
            for n, a in ph.get("joints", {}).items():
                if n.endswith("Thigh"):
                    a[2] *= 0.55
    # Bounded range adjustments from matching filmed exercises. Preserve
    # phase durations and the authored stance, then solve contacts again.
    first = d["phases"][0]
    if k in (
        "mk-barbell-bulgarian-split-squat",
        "mk-barbell-split-squat",
        "mk-dumbbell-bulgarian-split-squat",
        "mk-suspension-lunge",
    ):
        start["root"][1] = -0.075
        first.setdefault("detail", {})["root"] = [0.025, -0.383, -0.025]
    elif k == "mk-suspension-assisted-single-leg-squat":
        d["contacts"][0]["rotation"] = [0, 12, 0]
        first["actions"][0]["amount"] = 1.16
    elif k == "crunch":
        first["actions"][0]["amount"] = 1.47
    elif k == "mk-suspension-biceps-curl":
        first["detail"]["joints"]["bothForearm"][0] = -103
    elif k == "mk-kettlebell-windmill":
        for ph in d["phases"][:2]:
            ph["detail"]["joints"]["spine"] = [25, 23, 41]
    elif k == "mk-band-lateral-raise":
        first["detail"]["joints"]["bothUpperArm"][2] = 96
    elif k == "mk-suspension-chest-press":
        j["bothForearm"][0] += 18
    elif k == "hip-adduction":
        first["actions"][0]["amount"] = 0.75
    return Program(d)
