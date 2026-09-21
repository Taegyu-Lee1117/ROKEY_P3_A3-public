"""계약 3절의 구역 고정 프레임을 Isaac 이 tf_static 으로 낸다. Isaac 임포트는 늦게 한다.

K1 (작전 9/21): 빈월드의 `load`·`dock_N`·`bed_xN`(과 그 `cabinet`·`tag`)을 스테이지가 낸다. 값의 단일 출처는
layout.full_loop_zones 이고 같은 값이 zones.emptyworld.yaml 로도 나간다 — 둘이 어긋나면 L1 이 잡는다.

**`map`·`odom` 은 내지 않는다.** 계약 3절과 재범 결정 (나)대로 `odom→amr_1/base_link` 의 작성자는 base_driver
하나이고, 빈월드 v0 의 `map→odom` 은 주행의 launch 가 항등 static TF 로 띄운다(주행 9/21). 여기서 내는 것은
월드에 붙박인 구역 프레임뿐이라 부모가 `map` 이어도 작성자가 겹치지 않는다.

프레임 이름은 `sensors.frame` 과 같은 규칙을 쓰지 않는다 — 구역은 로봇 네임스페이스 밖이다(계약 3절).
"""

import math

#: tf_static 으로 낼 때의 부모. 빈월드에서 map 원점 = Isaac world 원점이다(계약 3절).
PARENT_FRAME = "map"
#: 프레임 이름에서 zone 의 하위 자세를 구분하는 글자. `bed_a1/cabinet` -> `bed_a1_cabinet`.
SEPARATOR = "_"


def frame_name(zone_name):
    """`bed_a1/cabinet` -> `bed_a1_cabinet`. TF 프레임 이름에 `/` 를 쓰지 않는다."""
    return zone_name.replace("/", SEPARATOR)


def yaw_quat(yaw):
    """z 축 yaw(rad) -> (w, x, y, z). 반시계가 양수다(계약 3절)."""
    half = yaw / 2.0
    return (math.cos(half), 0.0, 0.0, math.sin(half))


def zone_prims(zones):
    """[(프레임 이름, (x, y, z), (w, x, y, z))] — 프림으로 만들 자리와 자세."""
    out = []
    for name in sorted(zones):
        x, y, z, yaw = zones[name]
        out.append((frame_name(name), (float(x), float(y), float(z)), yaw_quat(float(yaw))))
    return out


def build(stage, root, zones, log=print):
    """구역마다 빈 Xform 을 두고 그 경로를 돌려준다. 프림 이름이 곧 TF 프레임 이름이다.

    Isaac 5.1 의 ROS2PublishTransformTree 는 prim 이름으로 프레임을 짓는다(sensors.py 의 주석과 같다).
    """
    from pxr import Gf, UsdGeom

    paths = []
    for name, xyz, quat in zone_prims(zones):
        path = f"{root}/{name}"
        xform = UsdGeom.Xform.Define(stage, path)
        api = UsdGeom.XformCommonAPI(xform)
        api.SetTranslate(Gf.Vec3d(*xyz))
        api.SetRotate(Gf.Vec3f(0.0, 0.0, math.degrees(2.0 * math.atan2(quat[3], quat[0]))))
        paths.append(path)
    log(f"zones built count={len(paths)} parent={PARENT_FRAME} names={[p.rsplit('/', 1)[-1] for p in paths]}")
    return paths


def publish(stage, graph_path, parent_path, zone_paths, log=print):
    """zone 프림을 tf_static 으로 낸다. 부모는 월드 원점 프림(= map)이다."""
    import usdrt
    from isaacsim.core.utils import extensions  # noqa: F401  (그래프 확장을 끌어온다)
    from omni.isaac.core.utils.prims import is_prim_path_valid  # noqa: F401
    import omni.graph.core as og

    keys = og.Controller.Keys
    og.Controller.edit(
        {"graph_path": graph_path, "evaluator_name": "execution"},
        {
            keys.CREATE_NODES: [
                ("OnTick", "omni.graph.action.OnPlaybackTick"),
                ("SimTime", "isaacsim.core.nodes.IsaacReadSimulationTime"),
                ("TfZones", "isaacsim.ros2.bridge.ROS2PublishTransformTree"),
            ],
            keys.CONNECT: [
                ("OnTick.outputs:tick", "TfZones.inputs:execIn"),
                ("SimTime.outputs:simulationTime", "TfZones.inputs:timeStamp"),
            ],
            keys.SET_VALUES: [
                ("SimTime.inputs:resetOnStop", False),
                ("TfZones.inputs:parentPrim", [usdrt.Sdf.Path(parent_path)]),
                ("TfZones.inputs:targetPrims", [usdrt.Sdf.Path(path) for path in zone_paths]),
                ("TfZones.inputs:topicName", "tf_static"),
                ("TfZones.inputs:staticPublisher", True),
            ],
        },
    )
    log(f"zones tf_static parent={parent_path} count={len(zone_paths)} topic=tf_static")
