#!/usr/bin/env python3
"""Measure #484 shelves + #485 asset and prepare a base for pharmacy_stage ROS.

Requires pxr (Isaac python or usd-core). Never executes an arm plan.
"""
import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path


def prepare(source, dispenser, output, pill_offset=(0., 0., 0.)):
    from pxr import Gf, Usd, UsdGeom, UsdPhysics
    from p3sim.workcell_preview import DISPENSER_ORIGIN, shelf_surface
    source_stage = Usd.Stage.Open(str(source.resolve()))
    if UsdGeom.GetStageUpAxis(source_stage) != 'Z' or UsdGeom.GetStageMetersPerUnit(source_stage) != 1.:
        raise ValueError('source hospital must use metres and Z-up')
    if len(pill_offset) != 3 or not all(math.isfinite(v) for v in pill_offset):
        raise ValueError('pill offset requires three finite values')
    output.mkdir(parents=True, exist_ok=False)
    stage = Usd.Stage.CreateNew(str(output/'base.usda'))
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(stage, 1.)
    stage.GetRootLayer().subLayerPaths = [str(source.resolve())]
    stage.SetDefaultPrim(stage.GetPrimAtPath('/World'))
    for path in ('/World/machine', '/World/ridgeback_ur5'):
        stage.GetPrimAtPath(path).SetActive(False)
    asset = UsdGeom.Xform.Define(stage, '/World/IntegratedDispenser')
    asset.GetPrim().GetReferences().AddReference(str(dispenser.resolve()))
    asset.AddTranslateOp().Set(Gf.Vec3d(*DISPENSER_ORIGIN))
    # Optional measured integration adjustment, authored in this derived layer only.
    # Keep the back plate on the machine and bridge the added depth with a bracket.
    if any(pill_offset):
        dx, dy, dz = pill_offset
        if dy > 0 or dz != 0 or abs(dx) > .5 or dy < -.15:
            raise ValueError('pill adjustment supports x +/-0.5 m and forward 0..0.15 m only')
        for prim in Usd.PrimRange(asset.GetPrim()):
            if '/Inlets/' in str(prim.GetPath()) and prim.GetName().startswith('Pill'):
                shift = (dx, 0. if prim.GetName() == 'PillMountPlate' else dy, dz)
                xf = UsdGeom.Xformable(prim)
                original = xf.GetOrderedXformOps()
                move = xf.AddTranslateOp(opSuffix='integration')
                move.Set(Gf.Vec3d(*shift))
                xf.SetXformOpOrder([move, *original])
        if dy < 0:
            bracket = UsdGeom.Cube.Define(stage, '/World/PillIntegrationBracket')
            bracket.CreateSizeAttr(1.)
            xf = UsdGeom.Xformable(bracket)
            xf.AddTranslateOp().Set(Gf.Vec3d(-8.05+dx, 11.21+dy/2, .83))
            xf.AddScaleOp().Set(Gf.Vec3f(.10, .12-dy, .04))
            bracket.CreateDisplayColorAttr([Gf.Vec3f(.48, .52, .56)])
            UsdPhysics.CollisionAPI.Apply(bracket.GetPrim())
    obstacles, cells, measurements = [], {}, []
    cache = UsdGeom.XformCache()
    bounds = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ['default', 'render'])

    def obstacle(name, lo, hi):
        size = [float(b-a) for a, b in zip(lo, hi, strict=True)]
        if min(size) > 1e-5:
            obstacles.append({'name': name, 'center': [float((a+b)/2) for a, b in zip(lo, hi, strict=True)],
                              'size': size})

    for number in range(67, 76):
        shelf = stage.GetPrimAtPath('/World/Environment/hospital/SM_MedShelf_01d_'+str(number))
        x, y, top = shelf_surface(stage, shelf)
        shelf.SetInstanceable(False)
        planes = defaultdict(list)
        for prim in Usd.PrimRange(shelf):
            if not prim.IsA(UsdGeom.Mesh):
                continue
            mesh = UsdGeom.Mesh(prim)
            UsdPhysics.CollisionAPI.Apply(prim)
            UsdPhysics.MeshCollisionAPI.Apply(prim).CreateApproximationAttr('none')
            matrix = cache.GetLocalToWorldTransform(prim)
            points = [matrix.Transform(Gf.Vec3d(p)) for p in mesh.GetPointsAttr().Get()]
            indices = mesh.GetFaceVertexIndicesAttr().Get()
            offset = 0
            for n in mesh.GetFaceVertexCountsAttr().Get():
                face = [points[i] for i in indices[offset:offset+n]]
                offset += n
                if n >= 3 and max(p[2] for p in face)-min(p[2] for p in face) < .001:
                    area = sum(abs(Gf.Cross(face[j]-face[0], face[j+1]-face[0])[2])/2 for j in range(1, n-1))
                    if area > 1e-6:
                        planes[round(sum(p[2] for p in face)/n, 3)].append((area, face))
        board_levels = sorted(z for z, faces in planes.items() if sum(a for a, _ in faces) > .08)
        if len(board_levels) % 2:
            raise ValueError(f'Shelf {number}: unpaired horizontal board faces')
        for i in range(0, len(board_levels), 2):
            lower, upper = board_levels[i:i+2]
            if upper-lower > .10:
                raise ValueError(f'Shelf {number}: board thickness exceeds 10 cm')
            verts = [v for z in (lower, upper) for _, face in planes[z] for v in face]
            lo = [min(p[j] for p in verts) for j in range(3)]
            hi = [max(p[j] for p in verts) for j in range(3)]
            lo[2], hi[2] = lower-.001, upper+.001
            obstacle(f'Shelf{number}Board{i//2}', lo, hi)
        bb = bounds.ComputeWorldBound(shelf).ComputeAlignedRange()
        lo, hi = list(bb.GetMin()), list(bb.GetMax())
        # Conservative side/back envelopes from the measured total shelf bounds (3 cm thick).
        for suffix, low, high in [('Left', lo, [lo[0]+.03, hi[1], hi[2]]),
                                  ('Right', [hi[0]-.03, lo[1], lo[2]], hi),
                                  ('Back', [lo[0], hi[1]-.03, lo[2]], hi)]:
            obstacle(f'Shelf{number}{suffix}', low, high)
        measurements.append({'shelf': number, 'surface': [x, y, top], 'planes_z': board_levels,
                             'bounds_min': lo, 'bounds_max': hi})
        for col, kind in enumerate(('cylinder', 'module')):
            size = {'diameter': .07, 'height': .12} if kind == 'cylinder' else {'x': .06, 'y': .10, 'z': .14}
            cells[f'shelf_{number}/r0c{col}'] = {'shelf': f'shelf_{number}', 'row': 0, 'col': col,
                'type': kind, 'access': 'front', 'surface': [x+(-.17 if col == 0 else .17), y, top],
                'size': size, 'height': .12 if col == 0 else .14}
    for prim in stage.Traverse():
        path = str(prim.GetPath())
        if 'ConveyorBeltGraph' in path or (path.startswith('/World/Conveyor/') and prim.GetName() == 'ActionGraph'):
            prim.SetActive(False)
        if prim.HasAPI(UsdPhysics.RigidBodyAPI):
            UsdPhysics.RigidBodyAPI(prim).GetRigidBodyEnabledAttr().Set(False)
        if prim.IsA(UsdPhysics.Joint):
            UsdPhysics.Joint(prim).GetJointEnabledAttr().Set(False)
        if (path.startswith('/World/IntegratedDispenser/') or path == '/World/PillIntegrationBracket') and prim.IsA(
                UsdGeom.Gprim):
            UsdPhysics.CollisionAPI.Apply(prim)
            if prim.IsA(UsdGeom.Mesh):
                UsdPhysics.MeshCollisionAPI.Apply(prim).CreateApproximationAttr('none')
            bb = bounds.ComputeWorldBound(prim).ComputeAlignedRange()
            name = prim.GetName()
            if '/Inlets/' in path:
                name = name.replace('Pill', 'RoundBin').replace('Module', 'DispenserFront')
            elif '/IntegratedDispenser/' in path:
                name = 'Dispenser_'+path.split('/IntegratedDispenser/', 1)[1].replace('/', '_')
            obstacle(name, bb.GetMin(), bb.GetMax())
    targets = {'round': {'center': [-8.05, 11.115, .98], 'axis': [0, 0, -1],
                         'inner_diameter': .12, 'floor_z': .86, 'depth': .12},
               'module': {'entry_center': [-7.70, 11.11546546, 1.02], 'axis': [0, 1, 0],
                          'opening': {'x': .08, 'z': .16}, 'depth': .15}}
    targets['round']['center'] = [a+b for a, b in zip(targets['round']['center'], pill_offset, strict=True)]
    from p3sim.workcell_layout import compact_body_obstacles
    obstacles, covered = compact_body_obstacles(obstacles)
    data = {'version': 1, 'frame': 'hospital_world_m_z_up',
            'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
            'dispenser_sha256': hashlib.sha256(dispenser.read_bytes()).hexdigest(),
            'pill_offset': list(pill_offset),
            'cells': cells, 'targets': targets, 'obstacles': obstacles,
            'contained_body_obstacles': covered,
            'rail': {'origin': [-3.3, 10.75, 0.], 'x_stroke': 11.4, 'y_limits': [-.1, .33],
                     'z_limits': [0., 1.1], 'carriage_height': .25},
            'belt': {'start': [-9.82, 10.9, .82], 'length': 1.6, 'yaw': -1.5707963267948966},
            'amr_start': [1.995591579, 1.999799265],
            'camera': {'eye': [-3.8, 8.1, 4.5], 'target': [-3.8, 11.2, .9], 'focal_mm': 7.},
            'limits': 'Shelf plane and side/back box envelopes; full hospital navigation not validated.'}
    stage.GetRootLayer().Save()
    (output/'workcell.json').write_text(json.dumps(data, indent=2)+'\n')
    (output/'measurements.json').write_text(json.dumps(measurements, indent=2)+'\n')
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-usd', type=Path, required=True)
    parser.add_argument('--dispenser-usd', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--pill-offset', type=float, nargs=3, default=(0., 0., 0.), metavar=('X', 'Y', 'Z'))
    args = parser.parse_args()
    prepare(args.base_usd, args.dispenser_usd, args.output, args.pill_offset)


if __name__ == '__main__':
    main()
