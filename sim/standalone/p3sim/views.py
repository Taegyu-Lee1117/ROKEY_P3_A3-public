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
# viewport 16:9. The renderer keeps square pixels and derives the vertical from the horizontal aperture and the image
# aspect (Isaac Sim 5.1 isaacsim.sensors.camera docs), so a taller image (재범 9/18: Isaac on the left half of the
# screen, about 960x1040) keeps the 60 deg across and sees more up and down. Tests check both aspects; the stage logs
# the real viewport resolution and apertures (`viewport camera …`) to confirm it on master02.
HORIZONTAL_FOV_DEG = 60.0
ASPECT = 16.0 / 9.0
HALF_SCREEN_ASPECT = 960.0 / 1040.0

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


def in_frame(eye, target, point, margin=0.95, aspect=ASPECT):
    """True when `point` falls inside the default camera's frame at image aspect width/height (margin < 1 keeps it
    off the edge)."""
    depth, h, v = frame_coords(eye, target, point)
    half_h = math.tan(math.radians(HORIZONTAL_FOV_DEG / 2.0)) * margin
    return depth > 0.0 and abs(h) <= half_h and abs(v) <= half_h / aspect


def window_half(side, screen=(1920, 1080)):
    """SimulationApp config for Isaac on one half of the screen (재범 9/18 발표 화면: Isaac left, 관제 웹 right).
    Isaac Sim 5.1 SimulationApp turns window_width/window_height into --/app/window/width|height and width/height into
    the render resolution --/app/renderer/resolution/*; extra_args are appended after them. Position is
    /app/window/x|y and the saved size /persistent/app/window/* (omni.appwindow settings; saveSizeOnExit is on by
    default, so the saved size is set too). The render resolution follows the window so the image is not letterboxed
    to 16:9."""
    width, height = int(screen[0]) // 2, int(screen[1])
    x = 0 if side == "left" else int(screen[0]) - width
    return {"window_width": width, "window_height": height, "width": width, "height": height,
            "extra_args": [f"--/app/window/x={x}", "--/app/window/y=0",
                           f"--/persistent/app/window/width={width}", f"--/persistent/app/window/height={height}",
                           "--/app/window/maximized=false", "--/persistent/app/window/maximized=false"]}
