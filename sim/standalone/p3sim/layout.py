"""Pharmacy room layout as plain boxes. No Isaac imports; scene.py turns these into prims.

Follows docs/planning/scenario.md 1 (pharmacy room: storage shelf, dispenser, conveyor; loading spot outside the door
at the belt end) and the concept image docs/images/scenario-concept-v0.webp (tall multi-tier shelf with boxes along
the back wall, M0609 in front of it, a tall dispenser cabinet with a refill inlet at arm height, conveyor from the
dispenser to the wall and out to the corridor).
The 2-axis rail under the M0609 is 재범's decision on 9/17 (not in scenario.md, which still says "M0609 조제실 고정"):
the arm rides an X-Y carriage to cover the whole shelf and the dispenser.

Frame: metres, z up, rail centre on the floor at the origin, the back wall toward +y, the corridor toward +x.
Every box is (name, center, size, color, kind) with kind "fixed" (static collider) or "visual" (no collision).
"""

from collections import namedtuple

Box = namedtuple("Box", ("name", "center", "size", "color", "kind"))

COLORS = {
    "shelf": (0.85, 0.85, 0.88), "canister": (0.95, 0.55, 0.15), "canister_pick": (0.90, 0.15, 0.15),
    "dispenser": (0.92, 0.92, 0.95), "inlet_a": (0.20, 0.35, 0.85), "inlet_b": (0.20, 0.70, 0.35),
    "outlet": (0.15, 0.15, 0.18), "rail": (0.35, 0.35, 0.40), "carriage": (0.55, 0.55, 0.60),
    "wall": (0.80, 0.84, 0.88), "loading": (0.30, 0.60, 0.90), "belt_frame": (0.40, 0.40, 0.42),
}


def shelf_boxes(origin, cols, rows, cell, depth, plinth=0.25, board=0.02):
    """Open-front rack against the wall. origin = (x_left, y_front, z_floor). Returns (boxes, cell_centers).

    cell = (width, height) of one cell; the lowest board sits at plinth. cell_centers[(row, col)] is the point on the
    board surface at the cell centre (row 0 is the lowest board)."""
    x0, y0, z0 = origin
    width, height = cols * cell[0], plinth + rows * cell[1]
    boxes = [
        Box("ShelfBack", (x0 + width / 2, y0 + depth + board / 2, z0 + height / 2), (width, board, height),
            COLORS["shelf"], "fixed"),
        Box("ShelfSideLeft", (x0 - board / 2, y0 + depth / 2, z0 + height / 2), (board, depth, height),
            COLORS["shelf"], "fixed"),
        Box("ShelfSideRight", (x0 + width + board / 2, y0 + depth / 2, z0 + height / 2), (board, depth, height),
            COLORS["shelf"], "fixed"),
    ]
    centers = {}
    for row in range(rows + 1):
        z = z0 + plinth + row * cell[1]
        boxes.append(Box(f"ShelfBoard{row}", (x0 + width / 2, y0 + depth / 2, z - board / 2), (width, depth, board),
                         COLORS["shelf"], "fixed"))
        if row < rows:
            for col in range(cols):
                centers[(row, col)] = (x0 + (col + 0.5) * cell[0], y0 + depth / 2, z)
    return boxes, centers


def dispenser_boxes(origin, size, inlet_size, inlet_height, inlet_wall, outlet_height, outlet_size):
    """Tall cabinet. origin = (x_center, y_center, z_floor), size = (x, y, z).

    Refill inlets A and B are open-top boxes on a ledge on the cabinet's -y face (toward the rail) at inlet_height,
    side by side along x (A at -x). The outlet is a dark chute on the +x face at outlet_height where the belt starts.
    Returns (boxes, inlet_centers {'a','b'} as outer-box centres, outlet_point on the +x face)."""
    cx, cy, z0 = origin
    sx, sy, sz = size
    boxes = [Box("DispenserBody", (cx, cy, z0 + sz / 2), size, COLORS["dispenser"], "fixed")]
    ledge_y = cy - sy / 2 - inlet_size[1] / 2
    ledge = Box("DispenserLedge", (cx, ledge_y, inlet_height - 0.01), (2 * inlet_size[0] + 0.06, inlet_size[1], 0.02),
                COLORS["dispenser"], "fixed")
    boxes.append(ledge)
    inlets = {}
    for letter, dx in (("a", -(inlet_size[0] / 2 + 0.01)), ("b", inlet_size[0] / 2 + 0.01)):
        center = (cx + dx, ledge_y, inlet_height + inlet_size[2] / 2)
        inlets[letter] = center
        boxes.extend(open_box_boxes(f"Inlet{letter.upper()}", center, inlet_size, inlet_wall,
                                    COLORS[f"inlet_{letter}"]))
    outlet_point = (cx + sx / 2, cy, outlet_height)
    boxes.append(Box("DispenserOutlet", (cx + sx / 2 + outlet_size[0] / 2, cy, outlet_height + outlet_size[2] / 2),
                     outlet_size, COLORS["outlet"], "visual"))
    return boxes, inlets, outlet_point


def open_box_boxes(prefix, center, size, wall, color):
    x, y, z = center
    sx, sy, sz = size
    return [
        Box(f"{prefix}Floor", (x, y, z - sz / 2 + wall / 2), (sx, sy, wall), color, "fixed"),
        Box(f"{prefix}WallXMinus", (x - sx / 2 + wall / 2, y, z), (wall, sy, sz), color, "fixed"),
        Box(f"{prefix}WallXPlus", (x + sx / 2 - wall / 2, y, z), (wall, sy, sz), color, "fixed"),
        Box(f"{prefix}WallYMinus", (x, y - sy / 2 + wall / 2, z), (sx, wall, sz), color, "fixed"),
        Box(f"{prefix}WallYPlus", (x, y + sy / 2 - wall / 2, z), (sx, wall, sz), color, "fixed"),
    ]


def wall_boxes(wall_x, y_range, height, thickness, opening_y, opening_z, door_y, door_width):
    """Room wall at x = wall_x between the pharmacy (x < wall_x) and the corridor.

    opening_y/opening_z = (low, high) is the hole the belt passes through; the door is a gap of door_width centred at
    door_y (staff only; AMRs stay outside). Pieces are fixed boxes around both holes."""
    y_low, y_high = y_range
    boxes = []

    def piece(name, y0, y1, z0, z1):
        if y1 - y0 > 1e-6 and z1 - z0 > 1e-6:
            boxes.append(Box(name, (wall_x, (y0 + y1) / 2, (z0 + z1) / 2), (thickness, y1 - y0, z1 - z0),
                             COLORS["wall"], "fixed"))

    door_low, door_high = door_y - door_width / 2, door_y + door_width / 2
    holes = sorted([(opening_y[0], opening_y[1], "belt"), (door_low, door_high, "door")])
    cursor = y_low
    for low, high, kind in holes:
        piece(f"Wall_{kind}_before", cursor, low, 0.0, height)
        if kind == "belt":
            piece("Wall_belt_below", low, high, 0.0, opening_z[0])
            piece("Wall_belt_above", low, high, opening_z[1], height)
        else:
            piece("Wall_door_above", low, high, 2.1, height)
        cursor = high
    piece("Wall_after", cursor, y_high, 0.0, height)
    return boxes


def rail_boxes(origin, x_stroke, y_stroke, base_height, carriage_height):
    """Visual/static parts of the 2-axis rail: two X rails on the floor and a Y beam drawn at the centre.

    The moving carriages are articulation links built in scene.py; these are the fixed tracks."""
    ox, oy, oz = origin
    boxes = []
    for side, dy in (("Left", -(y_stroke / 2 + 0.15)), ("Right", y_stroke / 2 + 0.15)):
        boxes.append(Box(f"RailX{side}", (ox, oy + dy, oz + base_height / 2), (x_stroke + 0.4, 0.06, base_height),
                         COLORS["rail"], "fixed"))
    return boxes


def rail_target(point_xy, reach_offset_xy, x_limits, y_limits):
    """Carriage position (x, y) that puts point_xy at reach_offset_xy from the robot base, clamped to the strokes."""
    x = min(max(point_xy[0] - reach_offset_xy[0], x_limits[0]), x_limits[1])
    y = min(max(point_xy[1] - reach_offset_xy[1], y_limits[0]), y_limits[1])
    return x, y


def default_layout():
    """Numbers for the default pharmacy room. All are overridable through pharmacy_stage.py arguments."""
    return {
        "rail_origin": (0.0, 0.0, 0.0), "rail_x_stroke": 2.4, "rail_y_stroke": 0.6, "rail_base_height": 0.05,
        "carriage_height": 0.35,
        "shelf_origin": (-1.3, 0.75, 0.0), "shelf_cols": 5, "shelf_rows": 4, "shelf_cell": (0.30, 0.32),
        "shelf_depth": 0.32, "shelf_plinth": 0.25, "canister_size": (0.06, 0.06, 0.12), "pick_cell": (1, 4),
        "dispenser_origin": (1.0, 1.0, 0.0), "dispenser_size": (0.7, 0.6, 1.6), "inlet_size": (0.10, 0.10, 0.12),
        "inlet_height": 0.85, "inlet_wall": 0.01, "outlet_height": 0.75, "outlet_size": (0.08, 0.20, 0.12),
        "belt_length": 1.6, "belt_width": 0.25, "belt_top": 0.75,
        "wall_x": 2.7, "wall_y_range": (-1.5, 1.6), "wall_height": 2.4, "wall_thickness": 0.10,
        "door_y": -0.6, "door_width": 0.9,
    }
