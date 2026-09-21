"""이동 베이스(AMR)의 dummy 3축과 주행 규격 계산. Isaac 임포트는 늦게 한다.

K2 (작전 9/21, 재범 결정 (나)): `base_driver` 는 그대로 두고 Isaac 이 `/amr_1/base/joint_command` 를 받는다.
자산 `ridgeback_ur5.usd` 는 저장소에 없어 그래프를 고칠 수 없다 — 그래서 스테이지가 dummy 3축을 직접 만들고
속도 드라이브를 건다. 레일(scene.py 의 rail_x·rail_y)과 같은 방식이라 확실하다.

축 규약은 주행이 준 `base_driver` 규격 그대로다(9/21, main 914d23d 의 base_driver_node·base_kinematics 기준):

- 이름 셋이 **반드시** 이것: dummy_base_prismatic_x_joint, dummy_base_prismatic_y_joint, dummy_base_revolute_z_joint.
- position 은 **world 축 기준**이다. x·y 는 m, yaw 는 rad 이고 base_driver 가 odom 자세로 **그대로** 쓴다.
  그래서 x·y 는 world 축과 평행하고 revolute z 는 반시계가 양수다. yaw 는 [-pi, pi) 로 접는다.
- velocity 는 같은 순서·같은 축의 m/s·rad/s 다. **0 으로 채워 보내면 안 된다** — base/stopped 가 항상 참이 되어
  팔 인터록이 무너진다. 값이 없으면 비운다(주행이 position·stamp 로 만든다).

**odom 과 TF 는 내지 않는다.** `odom -> amr_1/base_link` 의 작성자는 base_driver 하나다(계약 3절).
"""

import math

#: 주행이 이름으로 골라 쓴다. 순서도 이대로다(position·velocity 가 같은 순서여야 한다).
JOINT_NAMES = ("dummy_base_prismatic_x_joint",
               "dummy_base_prismatic_y_joint",
               "dummy_base_revolute_z_joint")
#: 속도 드라이브(stiffness 0, damping 큼): 목표 속도를 따라가고 위치는 붙잡지 않는다. 우리 선택이고 실측 아님.
DEFAULT_DRIVE = (0.0, 1.0e6, 1.0e7)  # stiffness, damping, max force
#: 빈월드 v0 의 이동 범위(m). 복도 길이 + 병실 깊이에서 왔고 임시값이다. 가장 먼 접근 자리를 덮어야 한다
#: (layout.WARD 의 마지막 자리). 좁으면 그 침상까지 못 간다 — sim/tests 가 관계로 잡는다.
DEFAULT_LIMITS = ((-2.0, 16.0), (-4.0, 4.0))
#: 명령 주기 권장값(Hz, 계약 2.1). joint_states 도 같은 주기로 낸다.
COMMAND_HZ = 20.0
#: 합본 자산의 UR5 6관절 이름. **계약 97줄 "USD 조인트 이름 그대로"** 라 번역하지 않는다 —
#: 번역하면 실물로 갈 때 또 번역해야 한다. 받침대 UR5(`ur5_cell.UR5_JOINTS`)는 접두가 없다.
#: 탐침(맥마클2 9/21)에서 읽은 런타임 DOF 이름이고 #408 의 USD 읽기와 같다.
ARM_JOINT_NAMES = ("ur_arm_shoulder_pan_joint", "ur_arm_shoulder_lift_joint", "ur_arm_elbow_joint",
                   "ur_arm_wrist_1_joint", "ur_arm_wrist_2_joint", "ur_arm_wrist_3_joint")
#: 합본에는 `tool0`·flange 프림이 **없다**(탐침 4번). 흡착 TCP 는 이 링크 기준 오프셋으로 잡는다.
TCP_PARENT_LINK = "ur_arm_wrist_3_link"
#: 상판을 얹을 링크. 베이스 몸체다(`world`·`dummy_base_*` 는 이동 사슬이라 여기가 아니다).
DECK_PARENT_LINK = "base_link"
#: 합본의 전체 DOF(dummy 3 + UR5 6). 그리퍼는 없다(탐침 2번).
ASSET_DOF_NAMES = JOINT_NAMES + ARM_JOINT_NAMES

#: 몸체 바닥과 지면 사이 틈(m). **0 이면 안 된다** — 상자 바닥이 지면에 정확히 닿으면 PhysX 가 지지 접촉을
#: 만들고 그 마찰이 prismatic 드라이브를 끈다(실습24-pre: 명령 대비 97–99 %, 띄운 뒤 100.7 %).
#: **PhysX 접촉 보고 문턱(기본 contactOffset 0.02)보다 커야 한다** — 같으면 매 스텝 `near sep=0.0200` 이
#: 찍혀 긴 회차의 접촉 로그가 그 줄로 찬다(실습24: 300 s 에 138줄). 0.02 → 0.03.
#: 위로는 상판 머리 위 여유(layout.HEADROOM)에 먹힌다 — 0.05 면 여유가 0.053 까지 줄어 문턱에 붙는다.
#: 실물은 바퀴가 몸체를 띄운다. 임시값이고 실측 아님.
GROUND_CLEARANCE = 0.03


def wrap_angle(yaw):
    """[-pi, pi) 로 접는다. base_driver 가 odom yaw 로 그대로 쓴다."""
    wrapped = (float(yaw) + math.pi) % (2.0 * math.pi) - math.pi
    return -math.pi if wrapped == math.pi else wrapped


def order_command(names, velocities):
    """받은 JointState 를 우리 축 순서로. 없는 이름은 0 이다.

    주행은 셋을 다 보내지만 순서가 다를 수 있다. 이름으로 고른다(base_driver 가 우리에게 하는 것과 같다).
    """
    if velocities is None:
        return (0.0, 0.0, 0.0)
    lookup = {}
    for name, value in zip(names or (), velocities, strict=False):
        if value is not None:
            lookup[name] = float(value)
    return tuple(lookup.get(name, 0.0) for name in JOINT_NAMES)


def state_message(positions, velocities):
    """`/amr_1/joint_states` 로 낼 (이름, 위치, 속도). yaw 는 접고, 속도는 **비우지 않는다**.

    velocities 가 None 이면 이름과 위치만 돌려준다(주행이 stamp 차이로 만든다). 0 으로 채우지 않는다 —
    그러면 base/stopped 가 항상 참이 된다(주행 9/21).
    """
    x, y, yaw = (float(v) for v in positions)
    ordered = (x, y, wrap_angle(yaw))
    if velocities is None:
        return (list(JOINT_NAMES), list(ordered), None)
    return (list(JOINT_NAMES), list(ordered), [float(v) for v in velocities])


def stale(last_seen_s, now_s, timeout_s=0.5):
    """명령이 끊겼나. 끊기면 0 을 적용한다(계약 5절). 시계는 wall 이다."""
    return last_seen_s is None or (now_s - last_seen_s) > timeout_s


def body_size(height=0.32717):
    """베이스 몸체 상자 치수. **실측 bbox 다**(ridgeback_ur5.usd 의 base_link, 박세준 #408 6.5절).

    여유 계산은 이보다 큰 **계획 footprint**(`layout.AMR_FOOTPRINT`)로 한다. 장면의 몸체는 실제 크기여야
    접촉 관측이 뜻을 갖고, 여유는 큰 쪽이어야 Nav2 로 갈아 끼울 때 통로가 모자라지 않는다(주행 9/21).

    공식 에셋 자체가 아니라 그 치수의 상자다 — 에셋에는 상판 칸·카메라·라이다·ROS 그래프가 없어
    v0 에서 쓸 것이 몸체뿐이고, 상자여야 K2b(그 에셋으로 갈아 끼우기) 전까지 치수를 한 곳에서 바꾼다.
    """
    from . import layout as layoutlib

    length, width = layoutlib.AMR_BBOX  # 여유 계산의 계획 footprint 가 아니라 실측 bbox 다
    return (length, width, height)


def build(stage, root, origin_xy, limits=None, drive=None, size=None, color=(0.25, 0.45, 0.75)):
    """dummy 3축(prismatic x -> prismatic y -> revolute z)과 그 위의 베이스 몸체를 만든다.

    반환 (articulation 경로, base_link 경로, 관절 이름들). 레일과 같은 모양이라 PhysX 가 한 articulation 으로 푼다.
    x·y 는 world 축과 평행해야 하므로 **중간 링크에 회전을 주지 않는다** — 회전은 마지막 revolute 하나뿐이다.
    """
    from pxr import Sdf, UsdGeom, UsdPhysics

    from . import scene as scenelib

    limits = limits or DEFAULT_LIMITS
    drive = drive or DEFAULT_DRIVE
    size = size or body_size()
    ox, oy = origin_xy
    UsdGeom.Xform.Define(stage, root)
    # 바닥이 지면에 닿지 않도록 띄운다(GROUND_CLEARANCE 주석 참고).
    ground = (ox, oy, GROUND_CLEARANCE + size[2] / 2.0)

    def link(name, parts=()):
        return scenelib._link(stage, f"{root}/{name}", ground, 20.0, parts)

    anchor = link("Anchor")
    slide_x = link("SlideX")
    slide_y = link("SlideY")
    body = link("Base", [("BaseBody", (0.0, 0.0, 0.0), size, color, True)])

    # 월드에 고정된 뿌리. 레일의 root_joint 와 같은 방식이다.
    root_joint = UsdPhysics.FixedJoint.Define(stage, f"{root}/root_joint")
    root_joint.CreateBody1Rel().SetTargets([Sdf.Path(str(anchor.GetPath()))])
    UsdPhysics.ArticulationRootAPI.Apply(root_joint.GetPrim())

    scenelib._prismatic(stage, f"{root}/{JOINT_NAMES[0]}", str(anchor.GetPath()), str(slide_x.GetPath()),
                        "X", limits[0][0], limits[0][1], drive)
    scenelib._prismatic(stage, f"{root}/{JOINT_NAMES[1]}", str(slide_x.GetPath()), str(slide_y.GetPath()),
                        "Y", limits[1][0], limits[1][1], drive)
    revolute = UsdPhysics.RevoluteJoint.Define(stage, f"{root}/{JOINT_NAMES[2]}")
    revolute.CreateBody0Rel().SetTargets([Sdf.Path(str(slide_y.GetPath()))])
    revolute.CreateBody1Rel().SetTargets([Sdf.Path(str(body.GetPath()))])
    revolute.CreateAxisAttr("Z")
    # 한계를 두지 않는다(제자리 회전이 여러 바퀴여도 된다). base_driver 가 yaw 를 접어 쓴다.
    api = UsdPhysics.DriveAPI.Apply(revolute.GetPrim(), "angular")
    api.CreateTypeAttr("force")
    api.CreateStiffnessAttr(float(drive[0]))
    api.CreateDampingAttr(float(drive[1]))
    api.CreateMaxForceAttr(float(drive[2]))
    api.CreateTargetVelocityAttr(0.0)
    return (f"{root}/root_joint", str(body.GetPath()), list(JOINT_NAMES))


def reference(stage, root, usd_path, origin_xy, limits=None, drive=None, log=print):
    """공식 합본(`ridgeback_ur5.usd`)을 참조해 베이스로 쓴다. 상자 대신이다(재범 지시 9/21).

    상자를 만드는 `build()` 와 **같은 계약**을 지킨다: 같은 관절 이름 셋을 같은 속도 드라이브로 몬다.
    다른 점은 링크·충돌체·팔을 우리가 만들지 않고 자산이 준다는 것뿐이다.

    반환 `build()` 와 같은 (articulation 경로, base_link 경로, 관절 이름들).

    **드라이브를 다시 건다.** 자산이 들고 온 게인이 우리 상자 때와 다르면 같은 속도 명령에 다른 응답을 낸다 —
    주행의 추종 파라미터(0.3 m/s·0.5 rad/s·감속 반경 0.5)는 **상자에서 맞춘 값**이고 추종기는 질량·관성을
    모른다(주행 9/21). 그래서 관절을 이름으로 찾아 우리 값으로 덮는다. 찾은 것과 덮기 전 값을 로그에 남긴다.
    """
    from isaacsim.core.utils.stage import add_reference_to_stage
    from pxr import Gf, UsdGeom, UsdPhysics

    limits = limits or DEFAULT_LIMITS
    drive = drive or DEFAULT_DRIVE
    add_reference_to_stage(usd_path, root)
    prim = stage.GetPrimAtPath(root)
    if not prim.IsValid():
        raise RuntimeError(f"--amr-usd did not load: {usd_path} -> {root}")
    xform = UsdGeom.Xformable(prim)
    xform.ClearXformOpOrder()
    xform.AddTranslateOp().Set(Gf.Vec3d(float(origin_xy[0]), float(origin_xy[1]), 0.0))
    # **프림을 옮기는 것만으로는 로봇이 안 따라온다.** 탐침(맥마클2, 9/21): 이 자산에는 `body0` 가 빈
    # FixedJoint 가 있어 `world` 링크를 월드에 박는다(`/World/Amr/world/FixedJoint`). body0 가 비면
    # `localPos0` 가 **월드 좌표**라, 그 값을 안 옮기면 PhysX 는 프림 이동과 무관하게 원점에서 푼다.
    # 받침대 UR5 에서 겪은 것과 같은 모양이다(`ur5_cell._pin_world_joints`).
    pinned = pin_world_joints(stage, root, (float(origin_xy[0]), float(origin_xy[1]), 0.0), log)
    if not pinned:
        log("amr note: no world-anchored joint found; the prim translation alone places it")

    found, missing = {}, []
    for name in JOINT_NAMES:
        joint = _find_joint(stage, root, name)
        if joint is None:
            missing.append(name)
            continue
        found[name] = joint
    if missing:
        raise RuntimeError(f"--amr-usd {usd_path}: dummy joints {missing} not found under {root}; "
                           f"found {sorted(found)} (주행 규격은 이 셋을 요구한다)")

    for name, joint in found.items():
        api_name = "angular" if name.endswith("revolute_z_joint") else "linear"
        api = UsdPhysics.DriveAPI.Apply(joint.GetPrim(), api_name)
        before = (api.GetStiffnessAttr().Get(), api.GetDampingAttr().Get(), api.GetMaxForceAttr().Get())
        api.CreateTypeAttr("force")
        api.CreateStiffnessAttr(float(drive[0]))
        api.CreateDampingAttr(float(drive[1]))
        api.CreateMaxForceAttr(float(drive[2]))
        api.CreateTargetVelocityAttr(0.0)
        log(f"amr drive joint={name} kind={api_name} asset_was={before} ours={tuple(drive)}")

    roots = articulation_roots(stage, root)
    log(f"amr referenced usd={usd_path} root={root} origin_xy={tuple(origin_xy)} "
        f"articulation_roots={roots} joints={list(JOINT_NAMES)}")
    if len(roots) != 1:
        log(f"WARN amr articulation roots={len(roots)} (하나여야 베이스와 팔이 한 몸이다): {roots}")
    return (roots[0] if roots else root, root, list(JOINT_NAMES))


def pin_world_joints(stage, root, offset_xyz, log=print):
    """`body0` 가 빈 관절(월드에 박는 뿌리)의 `localPos0` 를 `offset_xyz` 만큼 옮긴다.

    반환 옮긴 것들의 [(경로, 옮긴 뒤 값)]. 하나도 없으면 빈 목록이다 — 그 자산은 프림 이동만으로 놓인다.
    인스턴스 프록시는 못 고치므로 로그에 남기고 건너뛴다(고칠 수 있는 것과 아닌 것을 갈라 보여야 한다).
    """
    from pxr import Gf, Usd, UsdPhysics

    moved = []
    for prim in Usd.PrimRange(stage.GetPrimAtPath(root), Usd.TraverseInstanceProxies()):
        if not prim.IsA(UsdPhysics.Joint):
            continue
        joint = UsdPhysics.Joint(prim)
        if joint.GetBody0Rel().GetTargets():
            continue
        before = joint.GetLocalPos0Attr().Get() or Gf.Vec3f(0.0, 0.0, 0.0)
        if prim.IsInstanceProxy():
            log(f"amr pin skipped {prim.GetPath()} (instance proxy, local_pos0={tuple(before)})")
            continue
        after = Gf.Vec3f(*(float(b) + float(o) for b, o in zip(before, offset_xyz, strict=True)))
        written = joint.GetLocalPos0Attr().Set(after)
        moved.append((str(prim.GetPath()), tuple(float(v) for v in after)))
        log(f"amr pin {prim.GetPath()} local_pos0={tuple(before)}->{tuple(after)} set_ok={bool(written)} "
            f"body1={[str(t) for t in joint.GetBody1Rel().GetTargets()]}")
    return moved


def _find_joint(stage, root, name):
    """이름이 `name` 인 관절 프림. 자산의 계층은 모르므로 **이름으로** 찾는다."""
    from pxr import Usd, UsdPhysics

    for prim in Usd.PrimRange(stage.GetPrimAtPath(root), Usd.TraverseInstanceProxies()):
        if prim.IsA(UsdPhysics.Joint) and prim.GetName() == name:
            return UsdPhysics.Joint(prim)
    return None


def articulation_roots(stage, root):
    """`root` 아래의 ArticulationRootAPI 프림 경로들. **하나여야** 베이스와 팔이 한 articulation 이다."""
    from pxr import Usd, UsdPhysics

    return [str(p.GetPath()) for p in Usd.PrimRange(stage.GetPrimAtPath(root), Usd.TraverseInstanceProxies())
            if p.HasAPI(UsdPhysics.ArticulationRootAPI)]


def dof_indices(dof_names):
    """articulation 의 DOF 이름 목록에서 우리 3축의 자리. 없으면 예외다.

    위치 튜플로 집지 않는다 — 자산이나 빌드 순서가 바뀌면 자리는 바뀌어도 이름은 안 바뀐다(UR5 에서 겪었다).
    """
    missing = [name for name in JOINT_NAMES if name not in dof_names]
    if missing:
        raise KeyError(f"dummy 3축이 articulation 에 없다: {missing} (있는 것: {list(dof_names)})")
    return [list(dof_names).index(name) for name in JOINT_NAMES]


def clamp_to_limits(positions, limits=None):
    """x·y 를 이동 범위 안으로. yaw 는 한계가 없으니 접기만 한다. 리셋 목표를 만들 때 쓴다."""
    limits = limits or DEFAULT_LIMITS
    x, y, yaw = (float(v) for v in positions)
    (xmin, xmax), (ymin, ymax) = limits
    return (min(max(x, xmin), xmax), min(max(y, ymin), ymax), wrap_angle(yaw))


class Runtime:
    """스테이지가 쓰는 얇은 껍데기: articulation 을 잡고, 속도를 적용하고, 상태를 읽는다.

    판단은 전부 위의 순수 함수에 있다(L1 이 잡는다). 여기서는 Isaac 호출만 한다 — 이 클래스는 L1 미검증이다.
    """

    def __init__(self, world, root, start_xy, limits=None, drive=None, log=print, articulation_path=None):
        self.world = world
        self.root = root
        #: articulation 뿌리의 경로. 상자는 `{root}/root_joint`, 합본은 자산이 정한 자리다 — **하드코딩하지 않는다.**
        self.articulation_path = articulation_path or f"{root}/root_joint"
        self.start = (float(start_xy[0]), float(start_xy[1]), 0.0)
        self.limits = limits or DEFAULT_LIMITS
        self.drive = drive or DEFAULT_DRIVE
        self.log = log
        self.articulation = None
        self.indices = None
        self._action = None
        self._last_command_s = None

    def attach(self):
        """리셋 뒤에 부른다. DOF 이름이 생기고 나서야 자리를 알 수 있다."""
        from isaacsim.core.prims import SingleArticulation
        from isaacsim.core.utils.types import ArticulationAction

        if self.articulation is None:
            self.articulation = self.world.scene.add(SingleArticulation(prim_path=self.articulation_path,
                                                                        name="amr_base"))
        self.articulation.initialize()
        self._action = ArticulationAction
        self.indices = dof_indices(self.articulation.dof_names)
        self.log(f"amr attached articulation={self.articulation_path} "
                 f"dof_names={list(self.articulation.dof_names)} "
                 f"indices={self.indices} limits={self.limits} drive={self.drive}")
        return self

    def apply(self, velocities, now_s):
        """속도 셋(x, y, yaw)을 적용한다. 명령이 끊기면 0 이다(계약 5절) — 그 판단은 부르는 쪽이 한다."""
        import numpy as np

        self._last_command_s = now_s
        self.articulation.apply_action(self._action(joint_velocities=np.array([float(v) for v in velocities]),
                                                    joint_indices=np.array(self.indices)))

    def read(self):
        """(positions, velocities) 를 우리 축 순서로. 못 읽으면 (None, None)."""
        positions = self.articulation.get_joint_positions()
        velocities = self.articulation.get_joint_velocities()
        if positions is None or velocities is None:
            return (None, None)
        return ([float(positions[i]) for i in self.indices], [float(velocities[i]) for i in self.indices])

    def reset(self):
        """3축을 출발 자세로. 속도 드라이브라 위치를 붙잡지 않으니 위치를 직접 쓴다."""
        import numpy as np

        indices = np.array(self.indices)
        zero = np.array([0.0, 0.0, 0.0])
        self.articulation.set_joint_positions(np.array([0.0, 0.0, 0.0]), joint_indices=indices)
        self.articulation.set_joint_velocities(zero, joint_indices=indices)
        self.articulation.apply_action(self._action(joint_velocities=zero, joint_indices=indices))
        self._last_command_s = None
        self.log(f"amr reset joints=zero start_xy={self.start[:2]}")
