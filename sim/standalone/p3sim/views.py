"""Named viewport camera poses for demo captures (pure; no Isaac imports).

실습7-a4 (9/18): the default Kit perspective camera sits outside the room (+x, +y side), so the corridor wall and the
shelf backs hid the rail, robot and shelves in the captures. Every shelf, the dispenser, the round bin and the module
hole open toward -y, so these cameras stand inside the room on the -y side, beyond the arm's reach.

Frame as in p3sim/layout.py: metres, z up, rail centre on the floor at the origin, back wall toward +y, corridor
wall at x 2.7. Values are ours (placeholders like the v2 layout); tests check each eye is inside the room, outside
every layout box and the arm's reach, and that the view's subject points fall inside the frame.
"""

import math

# Kit's default perspective camera: focal length 18.147 mm over a 20.955 mm horizontal aperture (60 deg horizontal),
# viewport 16:9.
HORIZONTAL_FOV_DEG = 60.0
ASPECT = 16.0 / 9.0

# name -> (eye, target) per scene. overview (the v2 preset default): where the robot works, as close as the 60 deg
# frame allows (재범 7-a4) - shelf picks up to the gripper above the top row, the robot around every rail pose the
# arm uses (실습7-a5: at the module insert, rail x 1.30, the arm left the frame), round bin and module hole; the
# floor-level track ends and plinths fall outside.
# shelves: the shelves the arm picks from. bins: the round bin and the module hole (v1: inlets A/B).
VIEWS = {
    "v1": {
        "overview": ((0.05, -3.0, 2.1), (0.05, 0.75, 0.60)),
        "shelves": ((-0.55, -1.6, 1.30), (-0.55, 0.90, 0.55)),
        "bins": ((0.55, -0.90, 1.55), (1.00, 0.60, 0.90)),
    },
    "v2": {
        "overview": ((0.0, -2.53, 2.17), (0.0, 0.75, 1.10)),
        "shelves": ((-0.65, -2.3, 1.55), (-0.65, 0.90, 0.90)),
        "bins": ((0.55, -0.90, 1.60), (1.00, 0.65, 0.95)),
    },
}
VIEW_NAMES = ("overview", "shelves", "bins")


def view(scene, name):
    """(eye, target) for a named view of scene 'v1' or 'v2'."""
    return VIEWS[scene][name]


def frame_coords(eye, target, point):
    """(forward distance, horizontal tan, vertical tan) of `point` seen from `eye` looking at `target`, z up."""
    fwd = [t - e for t, e in zip(target, eye, strict=True)]
    norm = math.sqrt(sum(v * v for v in fwd))
    fwd = [v / norm for v in fwd]
    right = (fwd[1], -fwd[0], 0.0)
    rnorm = math.hypot(right[0], right[1])
    right = (right[0] / rnorm, right[1] / rnorm, 0.0)
    up = (right[1] * fwd[2] - right[2] * fwd[1], right[2] * fwd[0] - right[0] * fwd[2],
          right[0] * fwd[1] - right[1] * fwd[0])
    rel = [p - e for p, e in zip(point, eye, strict=True)]
    depth = sum(a * b for a, b in zip(rel, fwd, strict=True))
    if depth <= 0.0:
        return depth, math.inf, math.inf
    return (depth, sum(a * b for a, b in zip(rel, right, strict=True)) / depth,
            sum(a * b for a, b in zip(rel, up, strict=True)) / depth)


def in_frame(eye, target, point, margin=0.95):
    """True when `point` falls inside the default camera's frame (margin < 1 keeps it off the edge)."""
    depth, h, v = frame_coords(eye, target, point)
    half_h = math.tan(math.radians(HORIZONTAL_FOV_DEG / 2.0)) * margin
    return depth > 0.0 and abs(h) <= half_h and abs(v) <= half_h / ASPECT
