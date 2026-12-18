"""Phase-local playback corrections fitted to RGB video in V4/compare_video.py.

David Strömbäck, Sangxia Huang & Valentin Radu, https://doi.org/10.5281/zenodo.7672767
(CC BY 4.0). Derived from Simple Trainer's development split only. Coefficients
are time offsets in fractions of one phase, never video or absolute joint poses.
"""
from bisect import bisect_left
import hashlib
import json
import math

# Resolved document fingerprint, common slope term and one skew term per phase.
# Exact fingerprints leave edited recipes and custom chains in control of timing.
PROFILES = {
    "dumbbell-shoulder-press": ("dd765b766ad38889", -.05009, .105, .105, -.01598, -.105),
    "bodyweight-squat": ("f20af7848fea05de", .00801, -.105, .105),
    "mk-dumbbell-seated-lateral-raises": ("c129ba4b8b6e3ff1", -.01771, .08026, .02053),
    "mk-dumbbell-row-bilateral": ("9148f54b36248857", -.02494, .105, -.05799),
    "overhead-dumbbell-triceps-extension": ("0c6234397ba4334f", .02568, .00077, .05012, -.105, -.10211),
    "mk-jumping-jack": ("b8041d57623bfd28", .055, .105, .105, .02982, .105),
}


def fingerprint(program):
    return hashlib.sha256(json.dumps(program.doc, sort_keys=True).encode()).hexdigest()[:16]


def clock(program):
    profile = PROFILES.get(program.doc["id"])
    if not profile:
        from .video_timing import TIMING
        key = fingerprint(program)
        from .reference_timing import CORRECTIONS
        from .loop_timing import LOOPS
        from .capture_timing import CAPTURE
        match = TIMING.get(key) or CORRECTIONS.get(key) or LOOPS.get(key) or CAPTURE.get(key)
        if match:
            profile = (key, *match[1])
    if not profile or fingerprint(program) != profile[0]:
        return None
    _, slope, *skew = profile

    def source(t):
        i = min(bisect_left(program.end_times, t), len(skew)-1)
        a, b = program.end_times[i-1] if i else 0, program.end_times[i]
        if t <= a or t >= b:
            return t
        u = math.pi * (t-a)/(b-a)
        # Derivative >= 1 - pi*(2*.055+.105) > 0. No pauses or reversals.
        # Limit acceleration through the press's two intermediate keyframes.
        gain = .70 if program.doc["id"] == "dumbbell-shoulder-press" else 1.
        return t + gain*(b-a)*(slope*math.sin(2*u) + skew[i]*math.sin(u)**2)
    return source
