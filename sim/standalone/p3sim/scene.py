"""Isaac-side builders for the pharmacy room boxes from layout.py. Imports Isaac inside functions."""

from . import layout as L


def build_boxes(root, boxes):
    """FixedCuboid for 'fixed' boxes, VisualCuboid for 'visual'. Prim path = root/name."""
    import numpy as np
    from isaacsim.core.api.objects import FixedCuboid, VisualCuboid

    made = {}
    for box in boxes:
        cls = FixedCuboid if box.kind == "fixed" else VisualCuboid
        made[box.name] = cls(prim_path=f"{root}/{box.name}", name=f"{root.strip('/').replace('/', '_')}_{box.name}",
                             position=np.array(box.center), scale=np.array(box.size), size=1.0,
                             color=np.array(box.color))
    return made


def build_canisters(root, cell_centers, size, mass, pick_cell):
    """One dynamic canister standing on every shelf cell; the pick cell is red. Returns {cell: (prim_path, obj)}."""
    import numpy as np
    from isaacsim.core.api.objects import DynamicCuboid

    canisters = {}
    for (row, col), (x, y, z) in sorted(cell_centers.items()):
        path = f"{root}/Canister_r{row}_c{col}"
        color = L.COLORS["canister_pick"] if (row, col) == tuple(pick_cell) else L.COLORS["canister"]
        obj = DynamicCuboid(prim_path=path, name=f"canister_r{row}_c{col}", position=np.array((x, y, z + size[2] / 2)),
                            scale=np.array(size), size=1.0, mass=mass, color=np.array(color))
        canisters[(row, col)] = (path, obj)
    return canisters


def build_conveyor(stage, path, start_xyz, length, width, thickness, yaw):
    """Belt box as a kinematic rigid collider, then Isaac 5.1's CreateConveyorBelt (isaacsim.asset.gen.conveyor), as
    its 5.1.0 test does. Returns the graph 'Velocity' variable attribute (m/s)."""
    import math

    import omni.kit.commands
    from pxr import Gf, UsdGeom, UsdPhysics

    bx, by, bz = start_xyz
    center = (bx + math.cos(yaw) * length / 2.0, by + math.sin(yaw) * length / 2.0, bz - thickness / 2.0)
    cube = UsdGeom.Cube.Define(stage, path)
    cube.CreateSizeAttr(1.0)
    xform = UsdGeom.Xformable(cube)
    xform.AddTranslateOp().Set(Gf.Vec3d(*center))
    xform.AddOrientOp().Set(Gf.Quatf(math.cos(yaw / 2.0), 0.0, 0.0, math.sin(yaw / 2.0)))
    xform.AddScaleOp().Set(Gf.Vec3f(length, width, thickness))
    cube.CreateDisplayColorAttr([(0.12, 0.12, 0.12)])
    prim = stage.GetPrimAtPath(path)
    rigid = UsdPhysics.RigidBodyAPI.Apply(prim)
    rigid.CreateRigidBodyEnabledAttr(True)
    rigid.CreateKinematicEnabledAttr(True)
    UsdPhysics.CollisionAPI.Apply(prim)
    _ok, node = omni.kit.commands.execute("CreateConveyorBelt", conveyor_prim=prim)
    graph_path = str(prim.GetParent().GetPath()) + "/ConveyorBeltGraph"
    attr = stage.GetPrimAtPath(graph_path).GetAttribute("graph:variable:Velocity")
    if not attr:
        raise RuntimeError(f"conveyor graph variable not found under {graph_path}; node={node}")
    return attr
