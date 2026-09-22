#!/usr/bin/env python3
"""Open prepared #484 + #485 workcell; --intake-demo runs synthetic intake cases.

The intake fixture is kinematic; --pick-trials 3 runs physical shelf grasps.
Neither mode starts ROS or publishes REFILL_DONE / production inventory.
"""
import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-usd', type=Path, required=True, help='Resolved #484 hospital_navigationv1 layer')
    parser.add_argument('--robot-usd', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True, help='New external run directory')
    parser.add_argument('--amr-combined', type=Path, required=True, help='Practice30/31 Ridgeback+UR5 asset')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--intake-demo', action='store_true')
    mode.add_argument('--pick-trials', type=int, choices=[3])
    parser.add_argument('--seed', type=int, help='Logged random seed; omitted = OS-generated seed')
    parser.add_argument('--urdf', type=Path)
    parser.add_argument('--robot-description', type=Path)
    args = parser.parse_args()
    if args.pick_trials and not (args.urdf and args.robot_description):
        parser.error('--pick-trials requires --urdf and --robot-description')
    files = [args.base_usd, args.robot_usd, args.amr_combined]
    if args.pick_trials:
        files += [args.urdf, args.robot_description]
    for file in files:
        if not file.is_file():
            parser.error(f'missing asset: {file}')
    if args.output.exists():
        parser.error('--output must not exist; preserve earlier trials')
    from isaacsim import SimulationApp
    app = SimulationApp({'headless': False, 'width': 1440, 'height': 900})
    import omni.usd
    from omni.kit.viewport.utility import get_active_viewport
    from pxr import Gf, Sdf, UsdGeom
    from p3sim.workcell_preview import IntakeDemo, build_layout, build_practice_amr
    asset = Path(__file__).resolve().parents[2]/'src/rokey_p3_description/models/dispenser/dispenser.usdc'
    omni.usd.get_context().open_stage(str(args.base_usd.resolve()))
    for _ in range(60):
        app.update()
    stage = omni.usd.get_context().get_stage()
    if stage is None:
        raise RuntimeError('base stage did not open')
    build_layout(stage, asset, args.robot_usd.resolve())
    build_practice_amr(stage, args.amr_combined.resolve())
    camera = UsdGeom.Camera.Define(stage, '/WorkcellReviewCamera')
    camera.CreateFocalLengthAttr(20)
    camera.CreateHorizontalApertureAttr(24)
    matrix = Gf.Matrix4d().SetLookAt(Gf.Vec3d(-3.3, 0, 6.5), Gf.Vec3d(-3.3, 11.2, .9), Gf.Vec3d(0, 0, 1))
    UsdGeom.Xformable(camera).AddTransformOp().Set(matrix.GetInverse())
    get_active_viewport().camera_path = '/WorkcellReviewCamera'
    args.output.mkdir(parents=True)
    override = args.output/'layout-overrides.usda'
    stage.GetSessionLayer().Export(str(override.resolve()))
    review = Sdf.Layer.CreateNew(str((args.output/'review.usda').resolve()))
    review.subLayerPaths = [str(override.resolve()), str(args.base_usd.resolve())]
    review.Save()
    demo = IntakeDemo(stage, args.output) if args.intake_demo else None
    print('WORKCELL_READY practice_amr=True', flush=True)
    if args.pick_trials:
        from p3sim.shelf_pick_trial import ShelfPickTrial
        display = IntakeDemo(stage, args.output/'shelf-display', schedule_fixture=False)
        display.log.close()
        trial = ShelfPickTrial(stage, args.output/'pick-trial', args.urdf.resolve(),
                               args.robot_description.resolve(), args.seed)
        trial.run()
    try:
        while app.is_running():
            app.update()
            if demo:
                demo.tick()
    finally:
        app.close()


if __name__ == '__main__':
    main()
