"""Stage 0.7: pharmacy room in an empty world. Medicine shelf, 2-axis rail, dispenser with refill inlets and outlet,
belt through the wall to the loading spot.

Run in an Isaac shell (see sim/README.md, "0.7단계"):
    ~/isaacsim/python.sh sim/standalone/pharmacy_stage.py --mode selfdemo --loop 0
    ~/isaacsim/python.sh sim/standalone/pharmacy_stage.py --mode ros --order-pool /abs/order_pool.yaml

Belt: Isaac Sim 5.1's own conveyor extension (isaacsim.asset.gen.conveyor), used the way its 5.1.0 test does:
a kinematic rigid collision box, omni.kit.commands "CreateConveyorBelt", speed through the graph variable
"graph:variable:Velocity" (the IsaacConveyor node writes PhysxSurfaceVelocityAPI). We do not implement belt physics.
End stop: when the pouch reaches the end zone the belt speed goes to 0; when it has settled, at_end and POUCH_AT_END.

--mode ros: the JSON topics of sim/README.md "Isaac ↔ ROS 어댑터 인터페이스" on std_msgs/String (dispense and
reset request/response, belt 5 Hz, events). An adapter on system ROS maps them to the contract types.
--mode selfdemo: no ROS besides /clock. Dispense -> belt -> at_end -> after --pick-delay-s remove the pouch (a pick
stand-in) -> next dispense, --loop times.
Stop with SIGINT only. Importing this module does not start Isaac.
"""

import argparse
import itertools
import os
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import minimal_clock as clock  # noqa: E402  (/clock graph, SIGINT flag, env summary)
import m0609_refill_stage as refill  # noqa: E402  (app config, light, livestream default, app_state log)
from p3sim import belt as beltlib  # noqa: E402
from p3sim import layout as roomlib  # noqa: E402
from p3sim import bridge, common, pouch  # noqa: E402
from p3sim import reset as resetlib  # noqa: E402
from p3sim import scene  # noqa: E402

log = common.Logger("[pharmacy_stage]")

CONVEYOR_EXTENSION = "isaacsim.asset.gen.conveyor"
# Rail topics are NOT in contract v1 (the rail is 재범's 9/17 decision). Proposed names, same shape as the arm topics:
# /m0609/rail/joint_states (JointState rail_x, rail_y, S) and /m0609/rail/joint_command (JointState position, R).
RAIL_JOINTS = ("rail_x", "rail_y")
STAGE_ROOT = "/World/P3Pharmacy"
BELT_PRIM = f"{STAGE_ROOT}/Belt"
POUCH_ROOT = f"{STAGE_ROOT}/Pouches"

# Room layout: p3sim/layout.py default_layout() (scenario.md 1 and the concept image). The belt starts at the
# dispenser outlet on its +x face and runs +x through the wall opening to the loading spot in the corridor.
ROOM = roomlib.default_layout()
DEFAULT_BELT_LENGTH = ROOM["belt_length"]
DEFAULT_BELT_WIDTH = ROOM["belt_width"]
DEFAULT_BELT_THICKNESS = 0.10
DEFAULT_BELT_YAW = 0.0  # belt runs along +x
DEFAULT_POUCH_SIZE = (0.10, 0.07, 0.01)


def build_parser():
    parser = argparse.ArgumentParser(description="Isaac Sim 5.1 pharmacy section stage (stage 0.7).")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--livestream", action="store_true")
    parser.add_argument("--livestream-extension", default=refill.DEFAULT_LIVESTREAM_EXTENSION)
    parser.add_argument("--mode", choices=("ros", "selfdemo"), default="selfdemo")
    parser.add_argument("--belt-start", type=common.xyz, default=None,
                        help="belt top-surface point at the start; default: the dispenser outlet at --belt-top")
    parser.add_argument("--belt-top", type=common.positive_float, default=ROOM["belt_top"], help="belt top height, m")
    parser.add_argument("--shelf-origin", type=common.xyz, default=ROOM["shelf_origin"],
                        help="medicine shelf rack: x of the left side, y of the open front, floor z")
    parser.add_argument("--shelf-cols", type=int, default=ROOM["shelf_cols"])
    parser.add_argument("--shelf-rows", type=int, default=ROOM["shelf_rows"])
    parser.add_argument("--shelf-cell", type=common.positive_float, nargs=2, default=list(ROOM["shelf_cell"]),
                        metavar=("WIDTH", "HEIGHT"))
    parser.add_argument("--shelf-depth", type=common.positive_float, default=ROOM["shelf_depth"])
    parser.add_argument("--shelf-plinth", type=common.non_negative_float, default=ROOM["shelf_plinth"])
    parser.add_argument("--room-canister-size", type=common.positive_xyz, default=ROOM["canister_size"])
    parser.add_argument("--pick-cell", type=int, nargs=2, default=list(ROOM["pick_cell"]), metavar=("ROW", "COL"))
    parser.add_argument("--dispenser-origin", type=common.xyz, default=ROOM["dispenser_origin"],
                        help="dispenser cabinet: x, y centre and floor z")
    parser.add_argument("--dispenser-size", type=common.positive_xyz, default=ROOM["dispenser_size"])
    parser.add_argument("--inlet-size", type=common.positive_xyz, default=ROOM["inlet_size"])
    parser.add_argument("--inlet-height", type=common.positive_float, default=ROOM["inlet_height"])
    parser.add_argument("--rail-x-stroke", type=common.positive_float, default=ROOM["rail_x_stroke"])
    parser.add_argument("--rail-y-stroke", type=common.positive_float, default=ROOM["rail_y_stroke"])
    parser.add_argument("--wall-x", type=float, default=ROOM["wall_x"], help="pharmacy/corridor wall, m")
    parser.add_argument("--door-y", type=float, default=ROOM["door_y"])
    parser.add_argument("--belt-length", type=common.positive_float, default=DEFAULT_BELT_LENGTH)
    parser.add_argument("--belt-width", type=common.positive_float, default=DEFAULT_BELT_WIDTH)
    parser.add_argument("--belt-thickness", type=common.positive_float, default=DEFAULT_BELT_THICKNESS)
    parser.add_argument("--belt-yaw", type=float, default=DEFAULT_BELT_YAW, help="rad about world z")
    parser.add_argument("--belt-speed", type=common.positive_float, default=0.15, help="m/s surface speed")
    parser.add_argument("--end-zone", type=common.positive_float, default=0.15, help="end stop zone length, m")
    parser.add_argument("--settle-speed", type=common.positive_float, default=0.01, help="m/s")
    parser.add_argument("--settle-time-s", type=common.non_negative_float, default=0.3)
    parser.add_argument("--pouch-size", type=common.positive_xyz, default=DEFAULT_POUCH_SIZE)
    parser.add_argument("--pouch-mass", type=common.positive_float, default=0.02, help="kg")
    parser.add_argument("--spawn-along", type=common.pair, default=(0.05, 0.15), help="belt-frame x range, m")
    parser.add_argument("--spawn-lateral", type=common.pair, default=(-0.04, 0.04), help="belt-frame y range, m")
    parser.add_argument("--spawn-yaw", type=common.pair, default=(-0.3, 0.3), help="rad range relative to the belt")
    parser.add_argument("--spawn-drop", type=common.non_negative_float, default=0.02, help="height above belt, m")
    parser.add_argument("--seed", type=int, default=0, help="spawn randomness; draws use (seed, epoch, index)")
    parser.add_argument("--order-pool", help="order_pool.yaml; if omitted any ord-NNNN id is known")
    parser.add_argument("--loop", type=int, default=0, help="selfdemo dispenses; 0 = forever")
    parser.add_argument("--pick-delay-s", type=common.non_negative_float, default=3.0,
                        help="selfdemo: sim seconds at the end before the pouch is removed")
    parser.add_argument("--no-room", action="store_true", help="belt only: skip shelf, dispenser, rail tracks, wall")
    parser.add_argument("--robot-usd", help="M0609 + gripper USD; mounts it on the 2-axis rail (omit for no robot)")
    parser.add_argument("--robot-child", default="m0609", help="robot prim name under the USD defaultPrim")
    parser.add_argument("--arm-joints", nargs=6, default=list(refill.DEFAULT_ARM_JOINTS), metavar="NAME")
    parser.add_argument("--gripper-joint", default=refill.DEFAULT_GRIPPER_JOINT)
    parser.add_argument("--gripper-open", type=float, default=refill.DEFAULT_GRIPPER_OPEN)
    parser.add_argument("--gripper-close", type=float, default=refill.DEFAULT_GRIPPER_CLOSE)
    parser.add_argument("--arm-drive", type=float, nargs=3, default=list(refill.DEFAULT_DRIVE),
                        metavar=("STIFFNESS", "DAMPING", "MAX_FORCE"))
    parser.add_argument("--rail-drive", type=float, nargs=3, default=[1e5, 1e4, 5e3],
                        metavar=("STIFFNESS", "DAMPING", "MAX_FORCE"),
                        help="rail prismatic drives; our choice, not measured")
    parser.add_argument("--carriage-height", type=common.positive_float, default=ROOM["carriage_height"],
                        help="robot base height on the carriage pedestal, m")
    parser.add_argument("--rail-speed", type=common.positive_float, default=0.2, help="selfdemo rail speed, m/s")
    parser.add_argument("--reach-offset", type=common.positive_float, nargs=2, default=[0.0, 0.55],
                        metavar=("DX", "DY"), help="selfdemo: target minus robot base (x, y) when the rail parks")
    parser.add_argument("--ready-joints", type=float, nargs=6, default=[0.0, 0.0, 1.5882, 0.0, 1.5778, 0.0],
                        help="selfdemo arm pose while touring (9/17 master02 initial joints)")
    parser.add_argument("--tour-pause-s", type=common.non_negative_float, default=1.0)
    parser.add_argument("--reset-fail", action="store_true", help="answer every reset with ok=false")
    parser.add_argument("--reset-delay-s", type=common.non_negative_float, default=0.0,
                        help="wall seconds to wait before answering a reset")
    parser.add_argument("--rate", type=common.positive_float, default=60.0)
    parser.add_argument("--duration", type=common.non_negative_float, default=0.0)
    parser.add_argument("--physics-dt", type=common.positive_float, default=1.0 / 60.0)
    parser.add_argument("--render-dt", type=common.positive_float, default=1.0 / 60.0)
    return parser


def parse_args(argv=None):
    args, _unknown = build_parser().parse_known_args(argv)
    return args


def room(args):
    """All static boxes, shelf cell centres, inlet centres, and the belt start, from the arguments."""
    shelf, cells = roomlib.shelf_boxes(args.shelf_origin, args.shelf_cols, args.shelf_rows, tuple(args.shelf_cell),
                                       args.shelf_depth, args.shelf_plinth)
    dispenser, inlets, outlet = roomlib.dispenser_boxes(
        args.dispenser_origin, args.dispenser_size, args.inlet_size, args.inlet_height, ROOM["inlet_wall"],
        args.belt_top, ROOM["outlet_size"])
    belt_start = args.belt_start or (outlet[0], outlet[1], args.belt_top)
    half = args.belt_width / 2.0 + 0.03
    wall = roomlib.wall_boxes(args.wall_x, ROOM["wall_y_range"], ROOM["wall_height"], ROOM["wall_thickness"],
                              (belt_start[1] - half, belt_start[1] + half),
                              (args.belt_top - args.belt_thickness - 0.05, args.belt_top + 0.20),
                              args.door_y, ROOM["door_width"])
    rails = roomlib.rail_boxes(ROOM["rail_origin"], args.rail_x_stroke, args.rail_y_stroke, ROOM["rail_base_height"],
                               ROOM["carriage_height"])
    end_x = belt_start[0] + args.belt_length
    loading = [roomlib.Box("LoadingSpot", (end_x + 0.35, belt_start[1], 0.005), (0.6, 0.8, 0.01),
                           roomlib.COLORS["loading"], "visual")]
    legs = [roomlib.Box(f"BeltLeg{i}", (belt_start[0] + f * args.belt_length, belt_start[1],
                                        (args.belt_top - args.belt_thickness) / 2),
                        (0.05, args.belt_width * 0.8, args.belt_top - args.belt_thickness),
                        roomlib.COLORS["belt_frame"], "fixed") for i, f in enumerate((0.1, 0.5, 0.9))]
    return {"boxes": shelf + dispenser + wall + rails + loading + legs, "cells": cells, "inlets": inlets,
            "belt_start": belt_start}


def validate(args):
    problems = []
    if args.shelf_cols < 1 or args.shelf_rows < 1:
        problems.append("--shelf-cols and --shelf-rows must be at least 1")
    elif tuple(args.pick_cell) not in room(args)["cells"]:
        problems.append(f"--pick-cell {args.pick_cell} is not a shelf cell")
    if args.room_canister_size[0] >= args.shelf_cell[0] or args.room_canister_size[2] >= args.shelf_cell[1]:
        problems.append("--room-canister-size does not fit a shelf cell")
    belt_start = room(args)["belt_start"]
    if not belt_start[0] < args.wall_x < belt_start[0] + args.belt_length:
        problems.append("the belt must pass through the wall: belt start < --wall-x < belt end")
    low, high = args.spawn_along
    if low < 0.0 or high > args.belt_length - args.end_zone:
        problems.append("--spawn-along must stay between the belt start and the end zone")
    half = args.belt_width / 2.0
    if args.spawn_lateral[0] < -half or args.spawn_lateral[1] > half:
        problems.append("--spawn-lateral must stay within the belt width")
    if args.end_zone > args.belt_length:
        problems.append("--end-zone is longer than the belt")
    return problems


def known_order_ids(args):
    if not args.order_pool:
        return None
    return pouch.order_ids_from_pool_text(Path(args.order_pool).expanduser().read_text())


def is_known(order_id, pool_ids):
    return pouch.is_order_id(order_id) and (pool_ids is None or order_id in pool_ids)


def run(args):
    problems = validate(args)
    if args.order_pool and not Path(args.order_pool).expanduser().is_file():
        problems.append(f"--order-pool does not exist: {args.order_pool}")
    if problems:
        for problem in problems:
            print(f"[pharmacy_stage] error layout: {problem}", file=sys.stderr, flush=True)
        return 2

    from isaacsim import SimulationApp

    simulation_app = SimulationApp(refill.simulation_app_config(args))
    stop_event = threading.Event()
    clock.install_sigint_handler(stop_event)
    exit_code = 0
    ros = None
    try:
        import math

        import numpy as np
        import omni.kit.app
        import omni.usd
        from isaacsim.core.utils.extensions import enable_extension

        if args.livestream:
            enable_extension(args.livestream_extension)
        enable_extension(clock.ROS2_BRIDGE_EXTENSION)
        enable_extension(CONVEYOR_EXTENSION)
        simulation_app.update()
        manager = omni.kit.app.get_app().get_extension_manager()
        for extension in (clock.ROS2_BRIDGE_EXTENSION, CONVEYOR_EXTENSION):
            if not manager.is_extension_enabled(extension):
                raise RuntimeError(f"{extension} did not stay enabled; see the startup log")
        clock.build_clock_graph()

        arm_ros = None
        if args.mode == "ros":
            if args.robot_usd:
                arm_ros = refill.RosBridge(args.arm_joints)  # calls rclpy.init(); JsonBridge reuses the context
                arm_ros.add_rail_topics(RAIL_JOINTS)
            ros = JsonBridge()

        from isaacsim.core.api import World
        from isaacsim.core.api.objects import DynamicCuboid, GroundPlane

        world = World(stage_units_in_meters=1.0, physics_dt=args.physics_dt, rendering_dt=args.render_dt)
        stage = omni.usd.get_context().get_stage()
        GroundPlane(prim_path=f"{STAGE_ROOT}/GroundPlane")
        refill.ensure_light(stage)
        layout = room(args)
        args.belt_start = layout["belt_start"]
        if not args.no_room:
            scene.build_boxes(f"{STAGE_ROOT}/Room", layout["boxes"])
            scene.build_canisters(f"{STAGE_ROOT}/Shelf", layout["cells"], args.room_canister_size, 0.1,
                                  args.pick_cell)
            log(f"room shelf_cells={len(layout['cells'])} pick_cell={args.pick_cell} "
                f"pick_xyz={common.format_values(layout['cells'][tuple(args.pick_cell)])} "
                f"inlet_a={common.format_values(layout['inlets']['a'])} "
                f"inlet_b={common.format_values(layout['inlets']['b'])} "
                f"belt_start={common.format_values(args.belt_start)} "
                f"wall_x={args.wall_x}")
        arm = None
        if args.robot_usd:
            arm_root, robot_prim, rail_names = scene.build_xy_rail_with_robot(
                stage, f"{STAGE_ROOT}/Arm", str(Path(args.robot_usd).expanduser()), ROOM["rail_origin"],
                args.rail_x_stroke, args.rail_y_stroke, ROOM["rail_base_height"], args.carriage_height,
                args.rail_drive, args.robot_child, log)
            for _ in range(15):
                simulation_app.update()
            refill.override_drives(stage, robot_prim, args.arm_joints, args.arm_drive, False, "arm")
            from isaacsim.core.prims import SingleArticulation

            arm = {"root": arm_root, "robot_prim": robot_prim, "rail": rail_names,
                   "articulation": world.scene.add(SingleArticulation(prim_path=arm_root, name="m0609_on_rail"))}
        velocity_attr = scene.build_conveyor(stage, BELT_PRIM, args.belt_start, args.belt_length, args.belt_width,
                                             args.belt_thickness, args.belt_yaw)

        def set_belt(speed):
            velocity_attr.Set(float(speed))

        set_belt(0.0)
        world.reset()
        for _ in range(10):
            world.step(render=True)
        if arm is not None:
            from isaacsim.core.utils.types import ArticulationAction

            robot = arm["articulation"]
            for _ in range(50):
                if robot.handles_initialized and robot.get_joint_positions() is not None:
                    break
                robot.initialize()
                world.step(render=True)
            refill.log_dofs(robot)
            names = list(robot.dof_names)
            missing = [n for n in [*arm["rail"], *args.arm_joints, args.gripper_joint] if n not in names]
            if missing:
                raise RuntimeError(f"joints {missing} are not articulation dofs; see the dof lines above")
            arm["rail_idx"] = np.array([robot.get_dof_index(n) for n in arm["rail"]])
            arm["arm_idx"] = np.array([robot.get_dof_index(n) for n in args.arm_joints])
            arm["grip_idx"] = np.array([robot.get_dof_index(args.gripper_joint)])
            arm["rail_limits"] = ((-args.rail_x_stroke / 2, args.rail_x_stroke / 2),
                                  (-args.rail_y_stroke / 2, args.rail_y_stroke / 2))

            def command(indices, values):
                robot.apply_action(ArticulationAction(joint_positions=np.array(values, dtype=float),
                                                      joint_indices=indices))

            arm["command"] = command
            tour = [("pick_cell", layout["cells"][tuple(args.pick_cell)]), ("inlet_a", layout["inlets"]["a"]),
                    ("inlet_b", layout["inlets"]["b"]), ("home", (ROOM["rail_origin"][0] + args.reach_offset[0],
                                                                 ROOM["rail_origin"][1] + args.reach_offset[1], 0.0))]
            arm["tour"] = [(name, roomlib.rail_target(point[:2], args.reach_offset, *arm["rail_limits"]))
                           for name, point in tour]
            arm["tour_index"], arm["from"], arm["step"], arm["steps"], arm["pause"] = -1, (0.0, 0.0), 0, 0, 0
            log(f"arm ready rail_dofs={list(arm['rail'])} tour={arm['tour']} reach_offset={args.reach_offset}")

        model = beltlib.BeltModel(args.belt_length, args.belt_width, args.end_zone, args.settle_speed,
                                  args.settle_time_s)
        pool_ids = known_order_ids(args)
        injection = resetlib.ResetInjection(args.reset_fail, args.reset_delay_s)
        state = {"epoch": 0, "spawned": 0, "pouch": None, "pouch_path": None, "at_end_since": None,
                 "reset_due": None, "reset_epoch": None, "demo_orders": None, "demo_count": 0}

        log(f"start mode={args.mode} isaac={clock.isaac_version_string()} belt_start={args.belt_start} "
            f"length={args.belt_length} width={args.belt_width} yaw={args.belt_yaw} speed={args.belt_speed} "
            f"end_zone={args.end_zone} seed={args.seed} spawn_along={args.spawn_along} "
            f"spawn_lateral={args.spawn_lateral} spawn_yaw={args.spawn_yaw} pouch_size={args.pouch_size} "
            f"order_pool={args.order_pool or 'any ord-NNNN'} room={not args.no_room} "
            f"reset_fail={args.reset_fail} reset_delay_s={args.reset_delay_s}")
        print(clock.format_start_line(clock.isaac_version_string(), clock.environment_summary(os.environ),
                                      world.get_physics_dt(), world.get_rendering_dt(), args.rate), flush=True)

        def sim_now():
            return clock.read_graph_sim_time()

        def emit(name, detail=""):
            text = bridge.encode(bridge.EVENTS, stamp=bridge.stamp(sim_now()), name=name,
                                 request_id=model.request_id, order_id=model.order_id,
                                 robot_id=beltlib.ROBOT_ID, epoch=state["epoch"], detail=detail)
            log(f"event {text}")
            if ros is not None:
                ros.publish(bridge.EVENTS, text)

        def remove_pouch(reason):
            if state["pouch_path"]:
                stage.RemovePrim(state["pouch_path"])
                log(f"pouch_removed path={state['pouch_path']} reason={reason}")
            state["pouch"], state["pouch_path"], state["at_end_since"] = None, None, None

        def spawn_pouch(order_id):
            index = state["spawned"]
            rng = pouch.spawn_rng(args.seed, state["epoch"], index)
            along, lateral, yaw = pouch.sample_spawn(rng, args.spawn_along, args.spawn_lateral, args.spawn_yaw)
            up = args.pouch_size[2] / 2.0 + args.spawn_drop
            position = pouch.belt_to_world(args.belt_start, args.belt_yaw, along, lateral, up)
            world_yaw = args.belt_yaw + yaw
            path = f"{POUCH_ROOT}/{pouch.pouch_prim_name(order_id, index)}"
            obj = DynamicCuboid(prim_path=path, name=f"pouch_{index}", position=np.array(position),
                                orientation=np.array([math.cos(world_yaw / 2), 0.0, 0.0, math.sin(world_yaw / 2)]),
                                scale=np.array(args.pouch_size), size=1.0, mass=args.pouch_mass,
                                color=np.array([0.95, 0.95, 0.85]))
            prim = stage.GetPrimAtPath(path)
            prim.SetCustomDataByKey("p3:order_id", order_id)
            prim.SetCustomDataByKey("p3:epoch", state["epoch"])
            state["spawned"] += 1
            state["pouch"], state["pouch_path"] = obj, path
            log(f"spawn index={index} order_id={order_id} path={path} xyz={common.format_values(position)} "
                f"yaw={world_yaw:.4f} along={along:.4f} lateral={lateral:.4f} rel_yaw={yaw:.4f} "
                f"seed={args.seed} epoch={state['epoch']}")

        def dispense(request_id, order_id):
            ready = state["reset_due"] is None
            message = model.decide_dispense(order_id, ready, is_known(order_id, pool_ids))
            accepted = message == ""
            log(f"dispense request_id={request_id} order_id={order_id} accepted={accepted} message={message}")
            if accepted:
                model.accept(request_id, order_id, sim_now())
                spawn_pouch(order_id)
                set_belt(args.belt_speed)
                emit(beltlib.DISPENSED)
            return accepted, message

        def observe_belt():
            if not model.occupied:
                return
            obj = state["pouch"]
            frame, speed = None, 0.0
            if obj is not None and stage.GetPrimAtPath(state["pouch_path"]).IsValid():
                position = tuple(map(float, obj.get_world_pose()[0]))
                velocity = obj.get_linear_velocity()
                speed = float(np.linalg.norm(velocity)) if velocity is not None else 0.0
                top = (args.belt_start[0], args.belt_start[1], args.belt_start[2])
                frame = beltlib.belt_frame(position, top, args.belt_yaw)
                frame = (frame[0], frame[1], frame[2] - args.pouch_size[2] / 2.0)
            was_running = model.running
            events, notes = model.observe(frame, speed, sim_now())
            if was_running and not model.running:
                set_belt(0.0)
            for note in notes:
                log(f"belt note={note} order_id={model.order_id or '-'} frame={frame} speed={speed:.4f}")
                if note == "pouch_left_belt":
                    set_belt(0.0)
                    remove_pouch("left_belt")
            for name in events:
                emit(name)

        def do_reset(epoch):
            note = resetlib.epoch_note(state["epoch"], epoch)
            if note:
                log(f"reset note={note}")
            log(f"reset begin epoch={epoch} steps={list(resetlib.STEPS)}")
            set_belt(0.0)
            remove_pouch("reset")
            for child in list(stage.GetPrimAtPath(POUCH_ROOT).GetChildren()) if stage.GetPrimAtPath(POUCH_ROOT) else []:
                stage.RemovePrim(child.GetPath())
            model.reset()
            # open_grippers, m0609_home: no robot in this stage yet. restore_canisters: the props are static.
            state["epoch"] = epoch
            state["spawned"] = 0
            ok, message = injection.outcome()
            log(f"reset done epoch={epoch} ok={ok} message={message}")
            return ok, message

        def handle_ros():
            for text in ros.take(bridge.DISPENSE_REQUEST):
                message, errors = bridge.decode(bridge.DISPENSE_REQUEST, text)
                if errors:
                    log(f"dispense_request dropped errors={errors} data={text!r}")
                    continue
                accepted, reason = dispense(message["request_id"], message["order_id"])
                ros.publish(bridge.DISPENSE_RESPONSE, bridge.encode(
                    bridge.DISPENSE_RESPONSE, request_id=message["request_id"], order_id=message["order_id"],
                    accepted=accepted, message=reason))
            for text in ros.take(bridge.RESET_REQUEST):
                message, errors = bridge.decode(bridge.RESET_REQUEST, text)
                if errors:
                    log(f"reset_request dropped errors={errors} data={text!r}")
                    continue
                ok, reason = do_reset(message["epoch"])
                state["reset_due"] = time.monotonic() + injection.delay_s
                state["reset_epoch"], state["reset_result"] = message["epoch"], (ok, reason)
            if state["reset_due"] is not None and time.monotonic() >= state["reset_due"]:
                ok, reason = state["reset_result"]
                ros.publish(bridge.RESET_RESPONSE, bridge.encode(bridge.RESET_RESPONSE, epoch=state["reset_epoch"],
                                                                 ok=ok, message=reason))
                state["reset_due"] = None

        def arm_tour_update():
            if arm is None:
                return
            arm["command"](arm["arm_idx"], args.ready_joints)
            if arm["pause"] > 0:
                arm["pause"] -= 1
                return
            if arm["step"] >= arm["steps"]:
                if arm["tour_index"] >= 0:
                    current = arm["articulation"].get_joint_positions()[arm["rail_idx"]]
                    name, goal = arm["tour"][arm["tour_index"]]
                    log(f"rail reached stop={name} target={common.format_values(goal)} "
                        f"actual={common.format_values(current)}")
                    arm["from"] = goal
                    arm["pause"] = int(round(args.tour_pause_s / world.get_rendering_dt()))
                arm["tour_index"] = (arm["tour_index"] + 1) % len(arm["tour"])
                goal = arm["tour"][arm["tour_index"]][1]
                distance = max(abs(goal[0] - arm["from"][0]), abs(goal[1] - arm["from"][1]))
                arm["steps"] = max(1, int(distance / (args.rail_speed * world.get_rendering_dt())))
                arm["step"] = 0
                return
            goal = arm["tour"][arm["tour_index"]][1]
            alpha = (arm["step"] + 1) / arm["steps"]
            arm["command"](arm["rail_idx"], [arm["from"][0] + alpha * (goal[0] - arm["from"][0]),
                                             arm["from"][1] + alpha * (goal[1] - arm["from"][1])])
            arm["step"] += 1

        def selfdemo_update():
            arm_tour_update()
            if state["demo_orders"] is None:
                ids = sorted(pool_ids) if pool_ids else [f"ord-{n:04d}" for n in range(1, 5)]
                state["demo_orders"] = itertools.cycle(ids)
            if not model.occupied:
                if args.loop and state["demo_count"] >= args.loop:
                    return
                state["demo_count"] += 1
                dispense(f"r000-{state['demo_count']:04d}", next(state["demo_orders"]))
                return
            if model.at_end:
                if state["at_end_since"] is None:
                    state["at_end_since"] = sim_now()
                elif sim_now() - state["at_end_since"] >= args.pick_delay_s:
                    log(f"cycle={state['demo_count']} order_id={model.order_id} picked_stand_in=True "
                        f"sim_time={sim_now():.3f}")
                    remove_pouch("selfdemo_pick")
                    model.reset()

        period = 1.0 / args.rate
        started = time.monotonic()
        sim_started = sim_now()
        next_tick = started
        next_belt = started
        next_arm_states = started
        updates = 0
        reason = "app_stopped"
        headless = args.headless or args.livestream
        while not stop_event.is_set() and common.keep_running(simulation_app.is_running(),
                                                              simulation_app.is_exiting(), headless):
            now = time.monotonic()
            if args.duration and now - started >= args.duration:
                reason = "duration"
                break
            if ros is not None:
                ros.spin_once()
                handle_ros()
                if arm_ros is not None and arm is not None:
                    arm_ros.spin_once()
                    targets, closed = arm_ros.take()
                    if targets:
                        indices = np.array([arm["articulation"].get_dof_index(name) for name in targets])
                        arm["command"](indices, list(targets.values()))
                    rail_targets = arm_ros.take_rail()
                    if rail_targets:
                        indices = np.array([arm["articulation"].get_dof_index(name) for name in rail_targets])
                        arm["command"](indices, list(rail_targets.values()))
                    if closed is not None:
                        arm["command"](arm["grip_idx"], [args.gripper_close if closed else args.gripper_open])
            else:
                selfdemo_update()
            world.step(render=True)
            updates += 1
            observe_belt()
            now = time.monotonic()
            if arm_ros is not None and arm is not None and now >= next_arm_states:
                positions = arm["articulation"].get_joint_positions()
                velocities = arm["articulation"].get_joint_velocities()
                if positions is not None and velocities is not None:
                    arm_ros.publish_joint_states(sim_now(), positions[arm["arm_idx"]], velocities[arm["arm_idx"]])
                    arm_ros.publish_rail_states(sim_now(), positions[arm["rail_idx"]], velocities[arm["rail_idx"]])
                    arm_ros.publish_holding(False)  # no canister tracking in this stage yet
                next_arm_states = common.next_publish_time(next_arm_states, now, refill.JOINT_STATES_HZ)
            if ros is not None and now >= next_belt:
                st = model.state()
                ros.publish(bridge.BELT, bridge.encode(bridge.BELT, stamp=bridge.stamp(sim_now()), epoch=state["epoch"],
                                                       **st))
                next_belt = common.next_publish_time(next_belt, now, 5.0)
            next_tick += period
            delay = next_tick - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            else:
                next_tick = time.monotonic()

        elapsed = time.monotonic() - started
        sim_elapsed = sim_now() - sim_started
        if stop_event.is_set():
            reason = "sigint"
        if reason == "app_stopped":
            refill.log_app_state(simulation_app)
        log(f"stop reason={reason} updates={updates} wall_s={elapsed:.3f} "
            f"loop_hz={updates / elapsed if elapsed > 0 else 0.0:.2f} sim_s={sim_elapsed:.3f} "
            f"rtf={sim_elapsed / elapsed if elapsed > 0 else 0.0:.3f} dispensed={state['spawned']}")
    except Exception as exc:
        import traceback

        print(f"[pharmacy_stage] error {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
        traceback.print_exc()
        exit_code = common.exit_code_for(True)
    finally:
        if ros is not None:
            try:
                if arm_ros is not None:
                    ros.node.destroy_node()
                    arm_ros.close()  # also shuts down the shared rclpy context
                else:
                    ros.close()
            except Exception as exc:  # shutdown must continue
                print(f"[pharmacy_stage] ros close error {exc}", file=sys.stderr, flush=True)
        if exit_code:
            print(f"[pharmacy_stage] exit code={exit_code} (skipping simulation_app.close(), which exits 0)",
                  file=sys.stderr, flush=True)
            os._exit(exit_code)
        simulation_app.close()
    return exit_code


class JsonBridge:
    """std_msgs/String publishers and subscribers for the JSON topics, on Isaac's internal rclpy."""

    def __init__(self):
        import rclpy
        from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy
        from std_msgs.msg import String

        self._rclpy = rclpy
        self._string = String
        if not rclpy.ok():
            rclpy.init()
        self.node = rclpy.create_node("isaac_pharmacy_stage")

        def profile(topic):
            reliability, durability, depth = bridge.QOS[topic]
            return QoSProfile(
                reliability=ReliabilityPolicy.RELIABLE if reliability == "reliable" else ReliabilityPolicy.BEST_EFFORT,
                durability=(DurabilityPolicy.TRANSIENT_LOCAL if durability == "transient_local"
                            else DurabilityPolicy.VOLATILE),
                history=HistoryPolicy.KEEP_LAST, depth=depth)

        self._publishers = {topic: self.node.create_publisher(String, topic, profile(topic))
                            for topic in (bridge.DISPENSE_RESPONSE, bridge.RESET_RESPONSE, bridge.BELT, bridge.EVENTS)}
        self._inbox = {bridge.DISPENSE_REQUEST: [], bridge.RESET_REQUEST: []}
        for topic in self._inbox:
            self.node.create_subscription(String, topic, lambda msg, t=topic: self._inbox[t].append(msg.data),
                                          profile(topic))
        log(f"ros json topics pub={sorted(self._publishers)} sub={sorted(self._inbox)}")

    def spin_once(self):
        self._rclpy.spin_once(self.node, timeout_sec=0.0)

    def take(self, topic):
        items, self._inbox[topic] = self._inbox[topic], []
        return items

    def publish(self, topic, text):
        msg = self._string()
        msg.data = text
        self._publishers[topic].publish(msg)

    def close(self):
        self.node.destroy_node()
        if self._rclpy.ok():
            self._rclpy.shutdown()


def main(argv=None):
    return run(parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
