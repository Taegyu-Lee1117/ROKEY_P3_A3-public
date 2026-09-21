"""`arm_base_frame_convention` — 기준 프레임 축과 DH 기준축의 관계(실습27b).

실습27b S2 에서 팔이 봉투에서 **1.25 m** 떨어진 곳을 집으려 했다. 원인은 IK 도 DH 도 아니고,
`amr_1/ur_arm_base_link`(UR URDF 의 `base_link`)와 표준 UR5 DH 표의 기준(`base`)이
z 축으로 180° 돌아 있는데 **아무도 그 관계를 적어 두지 않은 것**이었다.

아래 수치는 master02 실습27b 의 관측값이다. 값을 고쳐서 시험을 통과시키지 않는다.
"""

import math

import numpy as np
import pytest
import test_reset_fence as rf

nodes = rf.nodes

# 실습27b 관측(master02, `f6308b9`). 전부 `amr_1/ur_arm_base_link` 기준이다.
HOME = (-1.6901, 1.1323, -2.1219, -0.5817, -1.5706, 3.0222)
HOME_FLANGE = (0.050, -0.500, -0.050)     # tf 로 잰 홈 자세의 flange
POUCH = (-0.4445, 0.4426, -0.1450)        # S1 검출
MISS_M = 1.2537                           # 스테이지 `ur5 suction miss … nearest`


def test_base_convention_keeps_the_default_behaviour(nodes):
    """기본값 `base` 는 항등이다 — 기존 경로(시연·스텁)가 한 톨도 바뀌지 않는다."""
    arm, _ = nodes
    assert np.array_equal(arm.base_to_kinematic('base'), np.eye(4))


def test_unknown_convention_is_refused(nodes):
    """오타가 조용히 `base` 로 떨어지면 안 된다 — 증상이 1.25 m 빗나감이라 못 알아본다."""
    arm, _ = nodes
    with pytest.raises(KeyError):
        arm.base_to_kinematic('base_frame')


def test_plain_forward_kinematics_disagrees_with_the_measured_flange(nodes):
    """보정 없이 풀면 x·y 부호가 뒤집힌다. **이것이 27b 에서 실제로 일어난 일이다.**"""
    arm, _ = nodes
    raw = arm.kin.forward_kinematics(np.array(HOME))[:3, 3]
    assert np.allclose(raw, (-HOME_FLANGE[0], -HOME_FLANGE[1], HOME_FLANGE[2]), atol=1e-3)
    assert not np.allclose(raw, HOME_FLANGE, atol=1e-2)


def test_base_link_convention_matches_the_measured_flange(nodes):
    """`base_link` 보정을 넣으면 FK 가 실측 flange 와 맞는다(1 mm 안)."""
    arm, _ = nodes
    correction = arm.base_to_kinematic('base_link')
    tcp = correction[:3, :3] @ arm.kin.forward_kinematics(np.array(HOME))[:3, 3]
    assert np.allclose(tcp, HOME_FLANGE, atol=1e-3)


def test_uncorrected_target_lands_where_the_stage_measured_the_miss(nodes):
    """보정 없이 푼 해가 실제로 가는 자리가 스테이지가 잰 빗나감과 같다.

    이 시험이 원인 규명 자체다 — 다른 원인(DH 불일치·TF 지연·검출 오류)으로는
    **하필 x·y 가 뒤집힌 1.25 m** 가 나오지 않는다.
    """
    arm, _ = nodes
    kin = arm.kin
    yaw = 2.0 * math.atan2(-0.04579, 0.99895)
    target = kin.top_down_pose(np.array(POUCH), yaw)
    result = kin.solve_ik(target, np.array(HOME), home=np.array(HOME),
                          limits=kin.intersect_limits(kin.UR5_JOINT_LIMITS))
    assert result.ok
    actual = arm.base_to_kinematic('base_link')[:3, :3] @ kin.forward_kinematics(result.joints)[:3, 3]
    assert abs(float(np.linalg.norm(actual - np.array(POUCH))) - MISS_M) < 0.02


def test_corrected_target_reaches_the_pouch(nodes):
    """보정을 넣고 풀면 흡착 한계(0.04 m) 안으로 들어간다."""
    arm, _ = nodes
    kin = arm.kin
    correction = arm.base_to_kinematic('base_link')
    yaw = 2.0 * math.atan2(-0.04579, 0.99895)
    target = kin.top_down_pose(np.array(POUCH), yaw)
    result = kin.solve_ik(correction @ target, np.array(HOME), home=np.array(HOME),
                          limits=kin.intersect_limits(kin.UR5_JOINT_LIMITS))
    assert result.ok
    assert kin.within_limits(result.joints, kin.intersect_limits(kin.UR5_JOINT_LIMITS))
    actual = correction[:3, :3] @ kin.forward_kinematics(result.joints)[:3, 3]
    assert float(np.linalg.norm(actual - np.array(POUCH))) < 0.04
