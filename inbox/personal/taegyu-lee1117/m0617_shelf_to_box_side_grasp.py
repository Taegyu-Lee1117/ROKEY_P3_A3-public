"""M0617: pick the nearest pill bottle from a shelf into a box on a table.

Run: ~/isaacsim/python.sh m0617_shelf_to_box_side_grasp.py --hold
One side grasp and transfer is performed. --hold keeps the window open afterward.
"""

import argparse
import traceback
from enum import IntEnum
from pathlib import Path

import numpy as np


HERE = Path(__file__).resolve().parent
CONFIG_DIR = Path.home() / "m0617/lula_ik"
SHELF_TOP = 0.50361
ARM_JOINT_NAMES = [f"joint_{index}" for index in range(1, 7)]
# Tool +Z points toward the bottle (+X); finger closing axis (+/- local X)
# maps to world +/-Y, across the bottle body rather than top and bottom.
GRIP_QUAT = np.array([0.5, 0.5, 0.5, 0.5])
ROBOT_BASE_PATH = "/World/m0617/m0617/base_link"


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--usd", type=Path, default=Path.home() / "m0617/m0617_nocamm.usd")
    parser.add_argument("--urdf", type=Path, default=CONFIG_DIR / "m0617_kinematics.urdf")
    parser.add_argument("--description", type=Path, default=CONFIG_DIR / "m0617_ik_description.yaml")
    parser.add_argument("--shelf-usd", type=Path, default=Path.home() / "m0617/SM_MedShelf_01d.usd")
    parser.add_argument("--bottle-usd", type=Path, default=Path.home() / "m0617/Pill Bottle.usd")
    parser.add_argument("--bottle-scale", type=float, default=0.0007,
                        help="Scale of the imported millimetre-like bottle geometry")
    parser.add_argument("--bottle-mass", type=float, default=0.04)
    parser.add_argument("--pick-xy", nargs=2, type=float, default=[0.85, 0.25], metavar=("X", "Y"))
    parser.add_argument("--place-xy", nargs=2, type=float, default=[0.85, -0.25], metavar=("X", "Y"))
    parser.add_argument("--pedestal-width", type=float, default=0.20)
    parser.add_argument("--pedestal-length", type=float, default=0.30)
    parser.add_argument("--rrt-description", type=Path, default=CONFIG_DIR / "m0617_collision_description.yaml")
    parser.add_argument("--rrt-config", type=Path, default=CONFIG_DIR / "m0617_rrt_config.yaml")
    parser.add_argument("--rrt-max-iterations", type=int, default=20000)
    parser.add_argument("--rrt-joint-speed-deg", type=float, default=20.0)
    parser.add_argument("--bottle-slip-limit", type=float, default=0.10)
    parser.add_argument("--clearance-extra", type=float, default=0.01,
                        help="TCP clearance above the lifted bottle grasp height")
    parser.add_argument("--rrt-max-path-deg", type=float, default=180.0,
                        help="reject unusually long RRT joint paths before motion")
    parser.add_argument("--rrt-max-edge-deg", type=float, default=120.0,
                        help="largest accepted RRT edge norm before speed-limited interpolation")
    parser.add_argument("--grasp-fraction", type=float, default=0.60,
                        help="Fraction of bottle height at which the TCP grips")
    parser.add_argument("--side-approach-distance", type=float, default=0.14,
                        help="Distance to approach the bottle from the robot side")
    parser.add_argument("--side-grasp-depth", type=float, default=0.015,
                        help="How far the side-grasp TCP stops before the bottle centre")
    parser.add_argument("--lift-extra", type=float, default=0.07)
    parser.add_argument("--release-clearance", type=float, default=0.025,
                        help="Height above the side-grasp pose before releasing")
    parser.add_argument("--tcp-offset", nargs=3, type=float, default=[0.0, 0.0, 0.19671],
                        metavar=("X", "Y", "Z"), help="TCP in link_6 local coordinates")
    parser.add_argument("--gripper-close", type=float, default=0.8, help="finger_joint target in radians")
    parser.add_argument("--joint-speed-deg", type=float, default=30.0)
    parser.add_argument("--path-spacing", type=float, default=0.02, help="Cartesian IK sample spacing, metres")
    parser.add_argument("--gripper-wait", type=int, default=120, help="physics steps for opening/closing")
    parser.add_argument("--max-steps", type=int, default=900, help="physics steps allowed per path sample")
    parser.add_argument("--tcp-tolerance", type=float, default=0.012)
    parser.add_argument("--keep-usd-drives", action="store_true",
                        help="skip the M0617 joint_2/joint_5 drive tuning")
    parser.add_argument("--hold", action="store_true")
    parser.add_argument("--repeat-count", type=int, default=0,
                        help="number of pick/place cycles; 0 repeats while Isaac Sim is running")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--cpu-physics", action="store_true", help="run PhysX on CPU for diagnostics")
    args = parser.parse_args()
    for path in (args.usd, args.shelf_usd, args.bottle_usd, args.urdf, args.description,
                 args.rrt_description, args.rrt_config):
        if not path.is_file():
            parser.error(f"file not found: {path}")
    positive = {
        "bottle-scale": args.bottle_scale,
        "bottle-mass": args.bottle_mass,
        "pedestal-width": args.pedestal_width,
        "pedestal-length": args.pedestal_length,
        "clearance-extra": args.clearance_extra,
        "side-approach-distance": args.side_approach_distance,
        "side-grasp-depth": args.side_grasp_depth,
        "lift-extra": args.lift_extra,
        "release-clearance": args.release_clearance,
        "joint-speed-deg": args.joint_speed_deg,
        "rrt-joint-speed-deg": args.rrt_joint_speed_deg,
        "path-spacing": args.path_spacing,
        "gripper-wait": args.gripper_wait,
        "max-steps": args.max_steps,
        "rrt-max-iterations": args.rrt_max_iterations,
        "tcp-tolerance": args.tcp_tolerance,
        "bottle-slip-limit": args.bottle_slip_limit,
        "rrt-max-edge-deg": args.rrt_max_edge_deg,
    }
    for name, value in positive.items():
        if value <= 0:
            parser.error(f"--{name} must be positive")
    if args.gripper_close <= 0 or args.gripper_close > 1.18:
        parser.error("--gripper-close must be in (0, 1.18] radians")
    if not 0.2 < args.grasp_fraction < 0.8:
        parser.error("--grasp-fraction must be between 0.2 and 0.8")
    if args.rrt_max_path_deg <= 0:
        parser.error("rrt-max-path-deg must be positive")
    if args.repeat_count < 0:
        parser.error("--repeat-count must be zero or positive")
    return args


args = parse_args()

# All Kit, USD and Isaac Sim imports follow SimulationApp creation.
from isaacsim import SimulationApp

simulation_app = SimulationApp({"headless": args.headless})

import omni.usd
from pxr import Usd, UsdGeom, UsdPhysics
from isaacsim.core.api import World
from isaacsim.core.api.objects import FixedCuboid
from isaacsim.core.prims import SingleArticulation, SingleRigidPrim
from isaacsim.core.utils.stage import is_stage_loading, open_stage
from isaacsim.core.utils.types import ArticulationAction
from isaacsim.robot_motion.motion_generation import ArticulationKinematicsSolver, LulaKinematicsSolver
from isaacsim.robot_motion.motion_generation.lula.path_planners import RRT


class State(IntEnum):
    APPROACH = 0
    INSERT = 1
    GRASP = 2
    LIFT = 3
    MOVE = 4
    LOWER = 5
    RELEASE = 6
    DONE = 7


MOTION_STATES = (State.APPROACH, State.INSERT, State.LIFT, State.MOVE, State.LOWER)


def robot_prims(stage):
    roots = [p for p in stage.Traverse() if p.HasAPI(UsdPhysics.ArticulationRootAPI)]
    if len(roots) != 1:
        raise RuntimeError(f"Expected one articulation root; found {[str(p.GetPath()) for p in roots]}")
    root = roots[0]
    base = root.GetParent().GetChild("base_link")
    if not base.IsValid():
        raise RuntimeError(f"base_link not found beside {root.GetPath()}")
    return root, base


def prim_world_pose(prim):
    xform = UsdGeom.XformCache().GetLocalToWorldTransform(prim)
    q = xform.ExtractRotationQuat()
    return np.array(xform.ExtractTranslation(), dtype=float), np.array([q.GetReal(), *q.GetImaginary()])


def rotate_vector(quat, vector):
    w, x, y, z = quat
    qv = np.array([x, y, z], dtype=float)
    return vector + 2 * (w * np.cross(qv, vector) + np.cross(qv, np.cross(qv, vector)))


def bottle_dimensions():
    """Measure only the bottle and lid; the source's mesh0 is a giant floor disc."""
    source = Usd.Stage.Open(str(args.bottle_usd.resolve()))
    if source is None:
        raise RuntimeError(f"Cannot open bottle USD: {args.bottle_usd}")
    cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_])
    bounds = []
    for name in ("imagetostl_mesh1", "imagetostl_mesh2"):
        mesh = source.GetPrimAtPath(f"/root/{name}/{name}")
        if not mesh.IsValid():
            raise RuntimeError(f"Bottle mesh {name} is missing from {args.bottle_usd}")
        rng = cache.ComputeWorldBound(mesh).ComputeAlignedRange()
        bounds.extend((rng.GetMin(), rng.GetMax()))
    low = np.min(np.asarray(bounds, dtype=float), axis=0)
    high = np.max(np.asarray(bounds, dtype=float), axis=0)
    # This imported geometry is Y-up despite the USD stage metadata saying Z-up.
    diameter = args.bottle_scale * max(high[0]-low[0], high[2]-low[2])
    height = args.bottle_scale * (high[1]-low[1])
    if not (0.03 <= diameter <= 0.09 and 0.05 <= height <= 0.20):
        raise RuntimeError(f"Unexpected bottle dimensions: diameter={diameter:.3f}, height={height:.3f} m")
    return diameter, height, float((low[1]+high[1])*args.bottle_scale/2)


def make_scene(world, robot_path, stage, pedestal_top, diameter, height, source_center_y):
    pick = np.asarray(args.pick_xy, dtype=float)
    place = np.asarray(args.place_xy, dtype=float)
    if min(args.pedestal_width, args.pedestal_length) < diameter + 0.04:
        raise RuntimeError("Pedestal top is too small for the bottle")
    if (abs(pick[0]-place[0]) < args.pedestal_width + 0.03
            and abs(pick[1]-place[1]) < args.pedestal_length + 0.03):
        raise RuntimeError("Pick and place pedestals would overlap")
    # Only the destination pedestal is a box. The former PickPedestal was
    # placed underneath the shelf and visually overlapped it.
    for label, xy in (("Place", place),):
        world.scene.add(FixedCuboid(
            prim_path=f"/World/{label}Pedestal", name=f"{label.lower()}_pedestal",
            position=np.array([*xy, pedestal_top/2]), size=1.0,
            scale=np.array([args.pedestal_width, args.pedestal_length, pedestal_top]),
            color=np.array([0.40, 0.47, 0.53]),
        ))
    bottle_path = "/World/PillBottle"
    bottle_root = UsdGeom.Xform.Define(stage, bottle_path).GetPrim()
    bottle_visual = UsdGeom.Xform.Define(stage, bottle_path + "/Visual")
    bottle_visual.GetPrim().GetReferences().AddReference(str(args.bottle_usd.resolve()), "/root")
    visual_xform = UsdGeom.XformCommonAPI(bottle_visual)
    visual_xform.SetRotate((90, 0, 0))  # Imported Y axis becomes world Z.
    visual_xform.SetScale((args.bottle_scale,)*3)
    visual_xform.SetTranslate((0, 0, -source_center_y))
    floor_mesh = stage.GetPrimAtPath(bottle_path + "/Visual/imagetostl_mesh0")
    if floor_mesh.IsValid():
        UsdGeom.Imageable(floor_mesh).MakeInvisible()
    else:
        raise RuntimeError("Imported bottle floor mesh was not found")
    # One simple cylindrical collision shape keeps the imported visual meshes
    # from generating unstable concave dynamic colliders.
    collider = UsdGeom.Cylinder.Define(stage, bottle_path + "/CollisionCylinder")
    collider.CreateRadiusAttr(diameter * 0.55)
    collider.CreateHeightAttr(height * 0.90)
    collider.CreateAxisAttr(UsdGeom.Tokens.z)
    collider.CreateVisibilityAttr(UsdGeom.Tokens.invisible)
    UsdPhysics.CollisionAPI.Apply(collider.GetPrim())
    UsdPhysics.RigidBodyAPI.Apply(bottle_root)
    UsdPhysics.MassAPI.Apply(bottle_root).CreateMassAttr(args.bottle_mass)
    bottle = world.scene.add(SingleRigidPrim(
        prim_path=bottle_path, name="pill_bottle",
        position=np.array([*pick, pedestal_top + height/2 + 0.002]),
        mass=args.bottle_mass,
    ))
    robot = world.scene.add(SingleArticulation(prim_path=robot_path, name="m0617"))
    # Small shelf contact surface keeps the dynamic bottle on the shelf after
    # removing the large box that used to overlap the shelf.
    world.scene.add(FixedCuboid(
        prim_path="/World/ShelfBottleSupport", name="shelf_bottle_support",
        position=np.array([*pick, pedestal_top - 0.005]), size=1.0,
        scale=np.array([args.pedestal_width, args.pedestal_length, 0.01]),
        visible=False, color=np.array([0.45, 0.45, 0.45]),
    ))
    print(f"Pedestals: pick XY={pick}, place XY={place}, "
          f"top={pedestal_top:.3f} m (half joint_3/link_3 height); "
          f"bottle diameter={diameter:.3f} m, height={height:.3f} m", flush=True)
    return robot, bottle


def add_box_part(world, name, position, scale, color):
    world.scene.add(FixedCuboid(
        prim_path=f"/World/{name}", name=name.lower(),
        position=np.asarray(position, dtype=float), size=1.0,
        scale=np.asarray(scale, dtype=float), color=np.asarray(color, dtype=float),
    ))


def decorate_shelf_and_table(world, stage, pedestal_top, bottle_height, source_center_y):
    """Add the shelf and display row around the proven single-bottle task."""
    pick = np.asarray(args.pick_xy, dtype=float)
    place = np.asarray(args.place_xy, dtype=float)
    shelf_xy = pick + np.array([0.20, 0.32])
    shelf = UsdGeom.Xform.Define(stage, "/World/MedShelf")
    shelf.GetPrim().GetReferences().AddReference(str(args.shelf_usd.resolve()), "/Root")
    shelf_xform = UsdGeom.XformCommonAPI(shelf)
    shelf_xform.SetRotate((0, 0, 90))
    shelf_xform.SetTranslate((shelf_xy[0], shelf_xy[1], pedestal_top - SHELF_TOP))
    # The single imported mesh has a concave collision approximation that
    # blocks the gripper. The original pick pedestal supports the bottle.
    shelf_mesh = stage.GetPrimAtPath("/World/MedShelf/SM_MedShelf_01d")
    if not shelf_mesh.IsValid():
        raise RuntimeError("The shelf mesh is missing from the referenced USD")
    UsdPhysics.CollisionAPI(shelf_mesh).GetCollisionEnabledAttr().Set(False)

    row = [pick + np.array([0.0, 0.16 * i]) for i in range(5)]
    base_xy = prim_world_pose(stage.GetPrimAtPath(ROBOT_BASE_PATH))[0][:2]
    nearest = min(range(len(row)), key=lambda i: float(np.linalg.norm(row[i] - base_xy)))
    if nearest != 0:
        raise RuntimeError("The dynamic bottle is not the closest shelf bottle")
    for index, xy in enumerate(row[1:], start=1):
        root_path = f"/World/DisplayBottle_{index}"
        root = UsdGeom.Xform.Define(stage, root_path)
        UsdGeom.XformCommonAPI(root).SetTranslate((xy[0], xy[1], pedestal_top + bottle_height/2 + 0.002))
        visual = UsdGeom.Xform.Define(stage, root_path + "/Visual")
        visual.GetPrim().GetReferences().AddReference(str(args.bottle_usd.resolve()), "/root")
        visual_xform = UsdGeom.XformCommonAPI(visual)
        visual_xform.SetRotate((90, 0, 0))
        visual_xform.SetScale((args.bottle_scale,) * 3)
        visual_xform.SetTranslate((0, 0, -source_center_y))
        floor_mesh = stage.GetPrimAtPath(root_path + "/Visual/imagetostl_mesh0")
        if floor_mesh.IsValid():
            UsdGeom.Imageable(floor_mesh).MakeInvisible()
    print(f"Shelf at {shelf_xy}; bottle row={[list(xy) for xy in row]}; "
          f"picking nearest bottle index {nearest}", flush=True)

    # Table top extends beyond the existing place support. The box has an
    # open top, a visible floor, and four physical walls around its interior.
    add_box_part(world, "TableTop", [*place, pedestal_top - 0.06],
                 [0.50, 0.50, 0.10], [0.48, 0.37, 0.28])
    for x_label, x_sign in (("N", -1), ("P", 1)):
        for y_label, y_sign in (("N", -1), ("P", 1)):
            add_box_part(world, f"TableLeg_{x_label}_{y_label}",
                         [place[0] + 0.22*x_sign, place[1] + 0.22*y_sign, 0.22],
                         [0.04, 0.04, 0.44], [0.39, 0.30, 0.22])
    wall_height = 0.055
    wall_z = pedestal_top + wall_height/2
    for label, sign in (("N", -1), ("P", 1)):
        add_box_part(world, f"BoxWallX_{label}",
                     [place[0] + 0.15*sign, place[1], wall_z],
                     [0.02, 0.32, wall_height], [0.24, 0.42, 0.58])
        add_box_part(world, f"BoxWallY_{label}",
                     [place[0], place[1] + 0.15*sign, wall_z],
                     [0.28, 0.02, wall_height], [0.24, 0.42, 0.58])
    print(f"Open box on table at {place}; floor z={pedestal_top:.3f} m, "
          f"rim z={pedestal_top + wall_height:.3f} m", flush=True)


def tune_arm_drives(stage):
    """Give the two gravity-sensitive axes enough PD stiffness and damping."""
    if args.keep_usd_drives:
        return
    values = {
        "joint_2": (3000.0, 100.0, 1000.0),
        "joint_5": (1000.0, 40.0, 500.0),
    }
    for name, (stiffness, damping, max_force) in values.items():
        prim = stage.GetPrimAtPath(f"/World/m0617/m0617/joints/{name}")
        drive = UsdPhysics.DriveAPI.Get(prim, "angular")
        if not drive:
            raise RuntimeError(f"Angular drive is missing on {prim.GetPath()}")
        drive.GetStiffnessAttr().Set(stiffness)
        drive.GetDampingAttr().Set(damping)
        drive.GetMaxForceAttr().Set(max_force)
        print(f"Drive {name}: stiffness={stiffness}, damping={damping}, "
              f"max force={drive.GetMaxForceAttr().Get()}", flush=True)


def state_targets(pedestal_top, bottle_height):
    px, py = args.pick_xy
    gx, gy = args.place_xy
    grasp = pedestal_top + bottle_height * args.grasp_fraction
    lift = pedestal_top + bottle_height + args.lift_extra
    return {
        State.APPROACH: np.array([px - args.side_grasp_depth - args.side_approach_distance, py, grasp]),
        State.INSERT: np.array([px - args.side_grasp_depth, py, grasp]),
        State.LIFT: np.array([px - args.side_grasp_depth, py, lift]),
        State.MOVE: np.array([gx - args.side_grasp_depth, gy, lift]),
        State.LOWER: np.array([gx - args.side_grasp_depth, gy, grasp + args.release_clearance]),
    }


def plan_motion(lula, arm, targets):
    """Solve every Cartesian sample before any robot command is sent."""
    tcp_offset = np.asarray(args.tcp_offset, dtype=float)
    flange_offset = rotate_vector(GRIP_QUAT, tcp_offset)
    seed = np.asarray(arm.get_joint_positions(), dtype=float)
    plans = {}
    previous = None
    for state in MOTION_STATES:
        goal = targets[state]
        # MOVE is executed by RRT; only its final IK target is needed.
        count = (1 if previous is None or state == State.MOVE else
                 max(1, int(np.ceil(np.linalg.norm(goal - previous) / args.path_spacing))))
        samples = []
        for i in range(1, count + 1):
            tcp = goal if previous is None else previous + (goal - previous) * (i / count)
            flange = tcp - flange_offset
            joints, ok = lula.compute_inverse_kinematics(
                "link_6", flange, target_orientation=GRIP_QUAT, warm_start=seed
            )
            if not ok:
                raise RuntimeError(f"IK failed before movement: {state.name} sample {i}/{count}, TCP={tcp}")
            seed = np.asarray(joints, dtype=float).copy()
            samples.append((tcp.copy(), seed.copy()))
        plans[state] = samples
        print(f"PLAN {state.name}: {count} IK samples, TCP goal={goal}", flush=True)
        previous = goal
    return plans


class PickPlaceFSM:
    def __init__(self, world, robot, bottle, ik, lula, plans, pedestal_top, bottle_height):
        self.world = world
        self.robot = robot
        self.bottle = bottle
        self.pedestal_top = pedestal_top
        self.bottle_height = bottle_height
        self.ik = ik
        self.lula = lula
        self.arm = ik.get_joints_subset()
        self.plans = plans
        self.state = State.APPROACH
        self.finger_index = robot.get_dof_index("finger_joint")
        self.finger_goal = 0.0
        self.max_joint_step = np.deg2rad(args.joint_speed_deg) * world.get_physics_dt()
        if self.max_joint_step <= 0:
            raise RuntimeError("Physics time step must be positive")

    def step(self, arm_target):
        if not simulation_app.is_running():
            raise SystemExit(0)
        self.arm.apply_action(joint_positions=arm_target)
        self.robot.apply_action(ArticulationAction(
            joint_positions=np.array([self.finger_goal]),
            joint_indices=np.array([self.finger_index]),
        ))
        self.world.step(render=not args.headless)

    def current_tcp(self):
        flange, rotation = self.ik.compute_end_effector_pose()
        return flange + rotation @ np.asarray(args.tcp_offset, dtype=float)

    def move_sample(self, target_tcp, desired_joints, label):
        commanded = np.asarray(self.arm.get_joint_positions(), dtype=float).copy()
        for step in range(1, args.max_steps + 1):
            commanded += np.clip(desired_joints - commanded, -self.max_joint_step, self.max_joint_step)
            self.step(commanded)
            actual = np.asarray(self.arm.get_joint_positions(), dtype=float)
            tcp_error = float(np.linalg.norm(self.current_tcp() - target_tcp))
            joint_error = float(np.max(np.abs(desired_joints - actual)))
            if step % 120 == 0:
                errors_deg = np.degrees(desired_joints - actual)
                print(f"  {label} step={step}, TCP error={tcp_error:.3f} m, "
                      f"joint error={np.degrees(joint_error):.1f} deg, "
                      f"per-joint errors={np.round(errors_deg, 2)} deg, "
                      f"TCP={np.round(self.current_tcp(), 3)}",
                      flush=True)
            if (np.max(np.abs(desired_joints - commanded)) < 1e-5
                    and joint_error < np.deg2rad(1.5)
                    and tcp_error < args.tcp_tolerance):
                return step
        raise RuntimeError(f"{label} timed out: TCP error={tcp_error:.4f} m, "
                           f"joint error={np.degrees(joint_error):.2f} deg")

    def move_state(self):
        total_steps = 0
        samples = self.plans[self.state]
        for i, (tcp, joints) in enumerate(samples, start=1):
            total_steps += self.move_sample(tcp, joints, f"{self.state.name} {i}/{len(samples)}")
        print(f"[{self.state.name}] reached TCP={self.current_tcp()}, "
              f"steps={total_steps}", flush=True)
        if self.state in (State.INSERT, State.LOWER):
            bottle_position, _ = self.bottle.get_world_pose()
            print(f"[{self.state.name}] bottle position={bottle_position}", flush=True)

    def gripper_state(self, close):
        initial_finger_goal = self.finger_goal
        final_finger_goal = args.gripper_close if close else 0.0
        hold_joints = np.asarray(self.arm.get_joint_positions(), dtype=float).copy()
        for step in range(1, args.gripper_wait + 1):
            self.finger_goal = initial_finger_goal + (final_finger_goal - initial_finger_goal) * step / args.gripper_wait
            self.step(hold_joints)
        actual = float(self.robot.get_joint_positions()[self.finger_index])
        print(f"[{self.state.name}] finger_joint={actual:.3f} rad "
              f"(command={self.finger_goal:.3f})", flush=True)
        if close and actual < 0.15:
            raise RuntimeError("Gripper did not close; check finger_joint drive")

    def verify_lift(self):
        bottle_position, _ = self.bottle.get_world_pose()
        print(f"[LIFT] bottle position={bottle_position}", flush=True)
        if bottle_position[2] < self.pedestal_top + self.bottle_height/2 + 0.06:
            raise RuntimeError("Bottle was not lifted. Check TCP offset, finger contact and gripper force.")

    def plan_transport(self):
        """Plan RRT joint paths via elevated TCP poses over both pedestals."""
        base_prim = omni.usd.get_context().get_stage().GetPrimAtPath(ROBOT_BASE_PATH)
        base_position, base_quat = prim_world_pose(base_prim)
        planner = RRT(
            str(args.rrt_description.resolve()), str(args.urdf.resolve()),
            str(args.rrt_config.resolve()), "link_6")
        planner.set_robot_base_pose(base_position, base_quat)
        planner.set_max_iterations(args.rrt_max_iterations)
        # The grasp poses sit over the pedestals. Registering these boxes in
        # Lula's approximate sphere model marks the grasp configuration as a
        # collision. Prescribed clearance poses keep the bottle above them.
        start = np.asarray(self.arm.get_joint_positions(), dtype=np.float64)
        goal = np.asarray(self.plans[State.MOVE][-1][1], dtype=np.float64)
        names = list(planner.get_active_joints())
        if names != ARM_JOINT_NAMES:
            raise RuntimeError(f"Unexpected RRT joint order: {names}")
        # Keep the gripper horizontal while rising above and crossing the pedestals.
        flange_offset = rotate_vector(GRIP_QUAT, np.asarray(args.tcp_offset, dtype=float))
        seed = start.copy()
        targets = []
        clearance_z = self.plans[State.LIFT][-1][0][2] + args.clearance_extra
        for xy in (args.pick_xy, args.place_xy):
            tcp = np.array([*xy, clearance_z], dtype=float)
            joints, ok = self.lula.compute_inverse_kinematics(
                "link_6", tcp - flange_offset, GRIP_QUAT, warm_start=seed)
            if not ok:
                raise RuntimeError(f"IK failed for clearance TCP {tcp}")
            seed = np.asarray(joints, dtype=np.float64).copy()
            targets.append(seed)
        targets.append(goal)
        print(f"RRT transport via TCP z={clearance_z:.3f} m between pedestals", flush=True)
        sections = []
        current = start
        total_length = 0.0
        for segment_index, target in enumerate(targets, start=1):
            planner.set_cspace_target(target)
            segment = planner.compute_path(current, np.array([], dtype=np.float64))
            if segment is None or len(segment) < 2:
                raise RuntimeError(f"RRT found no path for transport segment {segment_index}")
            segment = np.asarray(segment, dtype=np.float64)
            if np.max(np.abs(segment[0] - current)) > np.deg2rad(1.0):
                raise RuntimeError(f"RRT segment {segment_index} has a wrong start")
            if np.max(np.abs(segment[-1] - target)) > np.deg2rad(1.0):
                raise RuntimeError(f"RRT segment {segment_index} has a wrong goal")
            edge_sizes = np.linalg.norm(np.diff(segment, axis=0), axis=1)
            segment_length = float(np.sum(edge_sizes))
            total_length += segment_length
            print(f"  RRT segment {segment_index}/{len(targets)}: {len(segment)} waypoints, "
                  f"joint path={np.degrees(segment_length):.1f} deg", flush=True)
            if np.max(edge_sizes) > np.deg2rad(args.rrt_max_edge_deg):
                raise RuntimeError(f"RRT segment {segment_index} makes an excessive joint excursion")
            sections.append(segment)
            current = target
        if total_length > np.deg2rad(args.rrt_max_path_deg):
            raise RuntimeError(f"RRT path too long: {np.degrees(total_length):.1f} deg")
        path = np.vstack([sections[0]] + [segment[1:] for segment in sections[1:]])
        print(f"RRT PATH ACCEPTED: {len(path)} waypoints, total joint path "
              f"{np.degrees(total_length):.1f} deg", flush=True)
        return path

    def execute_rrt_path(self, path):
        """Trace each planned c-space edge with synchronized joint interpolation."""
        joint_step = np.deg2rad(args.rrt_joint_speed_deg) * self.world.get_physics_dt()
        if joint_step <= 0:
            raise RuntimeError("RRT joint speed must be positive")
        initial_bottle, _ = self.bottle.get_world_pose()
        initial_tcp = self.current_tcp()
        expected_offset = initial_bottle - initial_tcp
        total_steps = 0
        for edge_index in range(1, len(path)):
            begin, end = path[edge_index - 1], path[edge_index]
            count = max(1, int(np.ceil(np.max(np.abs(end - begin)) / joint_step)))
            print(f"RRT MOVE edge {edge_index}/{len(path)-1}: {count} synchronized steps", flush=True)
            tick = 0
            for i in range(1, count + 1):
                command = begin + (end - begin) * (i / count)
                # Hold at this point if the physical articulation falls behind the plan.
                while True:
                    self.step(command)
                    tick += 1
                    total_steps += 1
                    actual = np.asarray(self.arm.get_joint_positions(), dtype=float)
                    tracking_error = float(np.max(np.abs(actual - command)))
                    bottle_position, _ = self.bottle.get_world_pose()
                    slip = float(np.linalg.norm(bottle_position - self.current_tcp() - expected_offset))
                    if total_steps % 120 == 0:
                        print(f"  RRT MOVE step={total_steps}, edge={edge_index}, "
                              f"joint tracking={np.degrees(tracking_error):.2f} deg, "
                              f"bottle slip={slip:.3f} m", flush=True)
                    if slip > args.bottle_slip_limit:
                        raise RuntimeError(f"Bottle slipped during RRT MOVE: {slip:.3f} m")
                    if tracking_error < np.deg2rad(2.0):
                        break
                    if tick > count + 240:
                        raise RuntimeError(f"RRT MOVE edge {edge_index} tracking stalled")
            for settle in range(120):
                self.step(end)
                total_steps += 1
                actual = np.asarray(self.arm.get_joint_positions(), dtype=float)
                if np.max(np.abs(actual - end)) < np.deg2rad(1.5):
                    break
            else:
                raise RuntimeError(f"RRT MOVE edge {edge_index} did not settle")
        target_tcp = self.plans[State.MOVE][-1][0]
        tcp_error = float(np.linalg.norm(self.current_tcp() - target_tcp))
        bottle_position, _ = self.bottle.get_world_pose()
        print(f"[MOVE RRT] reached TCP={self.current_tcp()}, TCP error={tcp_error:.3f} m, "
              f"bottle={bottle_position}, steps={total_steps}", flush=True)
        if tcp_error > 0.03:
            raise RuntimeError(f"RRT MOVE TCP error too large: {tcp_error:.3f} m")

    def run(self):
        while self.state != State.DONE:
            print(f"STATE {self.state.name}", flush=True)
            if self.state == State.MOVE:
                path = self.plan_transport()
                self.execute_rrt_path(path)
                self.state = State.LOWER
                continue
            if self.state in MOTION_STATES:
                self.move_state()
                if self.state == State.LIFT:
                    self.verify_lift()
            elif self.state == State.GRASP:
                self.gripper_state(close=True)
            elif self.state == State.RELEASE:
                self.gripper_state(close=False)
            self.state = State(self.state + 1)
        # Keep one fixed joint target while the released bottle settles.
        # Re-targeting the measured pose every frame lets the arm drift.
        hold_joints = np.asarray(self.arm.get_joint_positions(), dtype=float).copy()
        for _ in range(90):
            self.step(hold_joints)
        bottle_position, _ = self.bottle.get_world_pose()
        place_error = float(np.linalg.norm(bottle_position[:2] - np.asarray(args.place_xy)))
        height_error = abs(bottle_position[2] - (self.pedestal_top + self.bottle_height/2))
        print(f"DONE: bottle final position={bottle_position}, target XY={args.place_xy}, "
              f"XY error={place_error:.3f} m, height error={height_error:.3f} m", flush=True)
        if place_error > 0.08 or height_error > 0.08:
            raise RuntimeError("Bottle did not settle on the box floor")
        box_xy = np.asarray(args.place_xy, dtype=float)
        if np.max(np.abs(bottle_position[:2] - box_xy)) > 0.12:
            raise RuntimeError("Bottle did not settle inside the open box")
        print("BOX PLACEMENT VERIFIED", flush=True)


def main():
    print(f"Loading M0617 USD: {args.usd}", flush=True)
    if not open_stage(str(args.usd.resolve())):
        raise RuntimeError(f"Could not open USD: {args.usd}")
    while is_stage_loading():
        simulation_app.update()
    stage = omni.usd.get_context().get_stage()
    if abs(UsdGeom.GetStageMetersPerUnit(stage) - 1.0) > 1e-6:
        raise RuntimeError("This example expects a stage with metres as its unit")
    root, base = robot_prims(stage)
    print(f"Articulation={root.GetPath()}, base={base.GetPath()}", flush=True)
    joint3_link = stage.GetPrimAtPath("/World/m0617/m0617/link_3")
    if not joint3_link.IsValid():
        raise RuntimeError("M0617 link_3 not found; cannot determine pedestal height")
    pedestal_top = float(prim_world_pose(joint3_link)[0][2]) / 2.0
    base_bounds = UsdGeom.BBoxCache(
        Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.render,
                                 UsdGeom.Tokens.proxy, UsdGeom.Tokens.guide]
    ).ComputeWorldBound(base).ComputeAlignedRange()
    pedestal_front_x = min(args.pick_xy[0], args.place_xy[0]) - args.pedestal_width/2
    base_gap = pedestal_front_x - float(base_bounds.GetMax()[0])
    print(f"Pedestal front X={pedestal_front_x:.3f} m; base-link bounding-box "
          f"front X={float(base_bounds.GetMax()[0]):.3f} m; gap={base_gap:.3f} m", flush=True)
    diameter, height, source_center_y = bottle_dimensions()
    tune_arm_drives(stage)

    world = (World(stage_units_in_meters=1.0, device="cpu",
                   sim_params={"use_gpu": False, "use_gpu_pipeline": False})
             if args.cpu_physics else World(stage_units_in_meters=1.0))
    robot, bottle = make_scene(
        world, str(root.GetPath()), stage, pedestal_top,
        diameter, height, source_center_y)
    decorate_shelf_and_table(world, stage, pedestal_top, height, source_center_y)
    world.reset()
    if "finger_joint" not in robot.dof_names:
        raise RuntimeError(f"finger_joint not in USD DOFs: {robot.dof_names}")
    print(f"Robot DOFs={robot.dof_names}", flush=True)

    lula = LulaKinematicsSolver(str(args.description.resolve()), str(args.urdf.resolve()))
    position, orientation = prim_world_pose(base)
    lula.set_robot_base_pose(position, orientation)
    if set(lula.get_joint_names()) - set(robot.dof_names):
        raise RuntimeError("M0617 USD joint names differ from the Lula URDF")
    ik = ArticulationKinematicsSolver(robot, lula, "link_6")
    initial_joints = np.asarray(robot.get_joint_positions(), dtype=float).copy()
    cycle = 0
    was_playing = False
    if args.headless:
        world.play()
    while simulation_app.is_running():
        if not world.is_playing():
            was_playing = False
            if args.headless and (args.repeat_count == 0 or cycle < args.repeat_count):
                world.play()
            simulation_app.update()
            continue
        if was_playing:
            simulation_app.update()
            continue
        if args.repeat_count and cycle >= args.repeat_count:
            world.pause()
            simulation_app.update()
            continue
        # A Play transition starts a fresh cycle. Stop/Play therefore reruns
        # the same shelf-to-box operation without reopening the USD.
        world.reset()
        world.play()
        robot.set_joint_positions(initial_joints)
        robot.set_joint_velocities(np.zeros_like(initial_joints))
        bottle.set_world_pose(np.array([*args.pick_xy, pedestal_top + height/2 + 0.002]), np.array([1., 0., 0., 0.]))
        bottle.set_linear_velocity(np.zeros(3))
        bottle.set_angular_velocity(np.zeros(3))
        # Let the shelf support and the dynamic bottle settle before approach.
        for _ in range(30):
            robot.apply_action(ArticulationAction(
                joint_positions=np.zeros(1),
                joint_indices=np.array([robot.get_dof_index("finger_joint")]),
            ))
            world.step(render=not args.headless)
        plans = plan_motion(lula, ik.get_joints_subset(), state_targets(pedestal_top, height))
        fsm = PickPlaceFSM(world, robot, bottle, ik, lula, plans,
                           pedestal_top, height)
        was_playing = True
        cycle += 1
        print(f"CYCLE {cycle} START", flush=True)
        fsm.run()
        print(f"CYCLE {cycle} COMPLETE; press Stop then Start to run again", flush=True)
        world.pause()


try:
    main()
except Exception:
    traceback.print_exc()
    if args.hold and not args.headless:
        print("Stopped after error; close the Isaac Sim window when inspection is finished", flush=True)
        while simulation_app.is_running():
            simulation_app.update()
    raise
finally:
    simulation_app.close()
