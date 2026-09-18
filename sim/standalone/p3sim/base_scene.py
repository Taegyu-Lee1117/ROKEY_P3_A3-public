"""Put the pharmacy stage on top of a base scene (세준's hospital USD) - pure math, pxr imported lazily.

The stage keeps its own frame as the world frame (rail centre on the floor at the origin): every world-coordinate
call in pharmacy_stage.py (teleports, IK targets, overlap queries, cameras, the inventory JSON) stays as it is. The base
scene is referenced under a wrapper prim whose transform is the inverse of the pharmacy's pose in the base scene, so
the base scene point where the pharmacy origin should sit lands on our origin.

pharmacy_origin = (x, y, z, yaw_deg): our origin and +x direction expressed in the base scene's world frame (the frame
its own /World xform, e.g. hospital_layout.usda's translate (0, 2.771, 0), is already part of).
"""

import fnmatch
import math
import re
from pathlib import Path

BASE_ROOT = "/World/P3Base"
PLACEHOLDER = re.compile(r"__P3_[A-Z_]+__")


def wrapper_transform(pharmacy_origin):
    """(translate xyz, rotate_z_deg) for the wrapper: world = Rz(-yaw) * (base - origin)."""
    x, y, z, yaw = (float(v) for v in pharmacy_origin)
    c, s = math.cos(math.radians(-yaw)), math.sin(math.radians(-yaw))
    return (-(c * x - s * y), -(s * x + c * y), -z), -yaw


def base_to_stage(point, pharmacy_origin):
    """A base scene world point in our stage frame."""
    x, y, z, yaw = (float(v) for v in pharmacy_origin)
    dx, dy, dz = point[0] - x, point[1] - y, point[2] - z
    c, s = math.cos(math.radians(-yaw)), math.sin(math.radians(-yaw))
    return (c * dx - s * dy, s * dx + c * dy, dz)


def stage_to_base(point, pharmacy_origin):
    """A stage point in the base scene's world frame."""
    x, y, z, yaw = (float(v) for v in pharmacy_origin)
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return (x + c * point[0] - s * point[1], y + s * point[0] + c * point[1], z + point[2])


def placeholders(path):
    """`__P3_…__` tokens left in a text USD (the committed hospital_layout.usda before prepare_hospital_scene.py)."""
    path = Path(path)
    if path.suffix != ".usda":
        return []
    return sorted(set(PLACEHOLDER.findall(path.read_text(errors="replace"))))


def expand_paths(stage, base, patterns):
    """Absolute prim paths for patterns relative to `base`; the last component may hold fnmatch wildcards
    (e.g. Environment/hospital/SM_PillBottleSet_*). Returns (paths, patterns that matched nothing)."""
    from pxr import Sdf

    found, missing = [], []
    for pattern in patterns:
        rel = pattern.strip("/")
        parent_rel, _, leaf = rel.rpartition("/")
        parent = stage.GetPrimAtPath(Sdf.Path(base).AppendPath(parent_rel) if parent_rel else Sdf.Path(base))
        if not any(ch in leaf for ch in "*?["):
            prim = stage.GetPrimAtPath(Sdf.Path(base).AppendPath(rel))
            matches = [prim] if prim and prim.IsValid() else []
        else:
            matches = [c for c in parent.GetChildren() if fnmatch.fnmatchcase(c.GetName(), leaf)] if parent else []
        if matches:
            found.extend(str(m.GetPath()) for m in matches)
        else:
            missing.append(pattern)
    return found, missing


def add_base_scene(stage, usd_path, pharmacy_origin, deactivate=(), root=BASE_ROOT):
    """Reference usd_path (its default prim) at root + "/Scene" under a wrapper Xform; deactivate paths given
    relative to the base scene's default prim. Returns a dict for the log (missing deactivation paths included).
    Works on an Isaac stage and on a usd-core stage (tests)."""
    from pxr import Gf, Sdf, UsdGeom

    translate, rotate_z = wrapper_transform(pharmacy_origin)
    wrapper = UsdGeom.Xform.Define(stage, root)
    wrapper.ClearXformOpOrder()
    wrapper.AddTranslateOp().Set(Gf.Vec3d(*translate))
    wrapper.AddRotateZOp().Set(float(rotate_z))
    scene = stage.DefinePrim(f"{root}/Scene")
    scene.GetReferences().ClearReferences()
    scene.GetReferences().AddReference(str(usd_path))
    paths, missing = expand_paths(stage, f"{root}/Scene", deactivate)
    for path in paths:
        stage.GetPrimAtPath(path).SetActive(False)
    done = [p[len(root) + len("/Scene/"):] for p in paths]
    layer = Sdf.Layer.FindOrOpen(str(usd_path))
    meters = layer.pseudoRoot.GetInfo("metersPerUnit") if layer and layer.pseudoRoot.HasInfo("metersPerUnit") else None
    up = layer.pseudoRoot.GetInfo("upAxis") if layer and layer.pseudoRoot.HasInfo("upAxis") else None
    return {"root": root, "scene": f"{root}/Scene", "translate": [round(v, 4) for v in translate],
            "rotate_z_deg": round(rotate_z, 4), "deactivated": done, "missing": missing,
            "meters_per_unit": meters, "up_axis": up, "loaded": bool(scene.GetChildren())}
