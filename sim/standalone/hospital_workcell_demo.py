#!/usr/bin/env python3
"""Open prepared #484 + #485 workcell; --intake-demo runs synthetic intake cases.

Never starts physics or ROS. The fixture places shelf items at ports; it does
not claim robot transport or publish REFILL_DONE / production inventory.
"""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-usd', type=Path, required=True, help='Resolved #484 hospital_navigationv1 layer')
    parser.add_argument('--robot-usd', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True, help='New external run directory')
    parser.add_argument('--intake-demo', action='store_true')
    parser.add_argument('--view', choices=('overview', 'dispenser'), default='overview')
    args = parser.parse_args()
    for file in (args.base_usd, args.robot_usd):
        if not file.is_file():
            parser.error(f'missing asset: {file}')
    if args.output.exists():
        parser.error('--output must not exist; preserve earlier trials')
    from isaacsim import SimulationApp
    app = SimulationApp({'headless': False, 'width': 1440, 'height': 900})
    import omni.usd
    from omni.kit.viewport.utility import get_active_viewport
    from pxr import Gf, Sdf, UsdGeom
    from p3sim.workcell_preview import IntakeDemo, build_layout
    from p3sim.dispenser_reference import check_hospital_dispenser
    asset = Path(__file__).resolve().parents[2]/'src/rokey_p3_description/models/dispenser/dispenser.usdc'
    omni.usd.get_context().open_stage(str(args.base_usd.resolve()))
    for _ in range(60):
        app.update()
    stage = omni.usd.get_context().get_stage()
    if stage is None:
        raise RuntimeError('base stage did not open')
    try:
        build_layout(stage, asset, args.robot_usd.resolve())
        placement = check_hospital_dispenser(stage, '/World/ReviewedDispenser')
    except Exception:
        app.close()
        raise
    camera = UsdGeom.Camera.Define(stage, '/WorkcellReviewCamera')
    camera.CreateFocalLengthAttr(20)
    camera.CreateHorizontalApertureAttr(24)
    matrix = Gf.Matrix4d().SetLookAt(Gf.Vec3d(-3.3, 0, 6.5), Gf.Vec3d(-3.3, 11.2, .9), Gf.Vec3d(0, 0, 1))
    if args.view == 'dispenser':
        centre = placement['anchors_world']['PillOpening']
        eye = Gf.Vec3d(centre[0]-.5, centre[1]-3.5, 2.0)
        target = Gf.Vec3d(centre[0]-.5, centre[1]+.4, 1.2)
        matrix = Gf.Matrix4d().SetLookAt(eye, target, Gf.Vec3d(0, 0, 1))
    UsdGeom.Xformable(camera).AddTransformOp().Set(matrix.GetInverse())
    get_active_viewport().camera_path = '/WorkcellReviewCamera'
    args.output.mkdir(parents=True)
    (args.output/'dispenser-placement.json').write_text(json.dumps(placement, indent=2)+'\n')
    print('DISPENSER_REFERENCE '+json.dumps(placement), flush=True)
    override = args.output/'layout-overrides.usda'
    stage.GetSessionLayer().Export(str(override.resolve()))
    review = Sdf.Layer.CreateNew(str((args.output/'review.usda').resolve()))
    review.defaultPrim = 'World'
    review.subLayerPaths = [str(override.resolve()), str(args.base_usd.resolve())]
    review.Save()
    demo = IntakeDemo(stage, args.output) if args.intake_demo else None
    print('WORKCELL_READY intake_mode=KINEMATIC_FIXTURE physics=OFF', flush=True)
    try:
        while app.is_running():
            app.update()
            if demo:
                demo.tick()
    finally:
        app.close()


if __name__ == '__main__':
    main()
