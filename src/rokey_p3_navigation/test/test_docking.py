import math

from rokey_p3_navigation.docking import (
    base_stopped,
    departure_allowed,
    docked,
    goal_timeout_s,
    pose_error,
    speed_is_quiet,
)

TOL_XY = 0.05
TOL_YAW = 0.05
AT_DOCK = (1.0, 2.0, 0.5)


def test_pose_error_is_planar_distance_and_folded_angle():
    distance, angle = pose_error((1.0, 1.0, math.pi - 0.1), (0.0, 1.0, -math.pi + 0.1))
    assert abs(distance - 1.0) < 1e-9
    assert abs(angle - 0.2) < 1e-9


def test_docked_inside_both_tolerances():
    assert docked((1.04, 2.0, 0.5), AT_DOCK, TOL_XY, TOL_YAW)


def test_not_docked_when_only_one_tolerance_is_met():
    assert not docked((1.06, 2.0, 0.5), AT_DOCK, TOL_XY, TOL_YAW)
    assert not docked((1.0, 2.0, 0.56), AT_DOCK, TOL_XY, TOL_YAW)


def test_diagonal_offset_uses_the_distance_not_each_axis():
    # x, y 각각은 0.04 로 안쪽이지만 거리는 0.0566 이라 밖이다.
    assert not docked((1.04, 2.04, 0.5), AT_DOCK, TOL_XY, TOL_YAW)


def test_tolerance_zero_is_never_docked():
    # zones.yaml 뼈대의 0 은 "아직 안 정함" 이다. 9/19 측정 전에는 도착이 성립하지 않는다.
    assert not docked(AT_DOCK, AT_DOCK, 0.0, TOL_YAW)
    assert not docked(AT_DOCK, AT_DOCK, TOL_XY, 0.0)


def test_speed_threshold_is_exclusive():
    assert speed_is_quiet(0.019, 0.019, 0.02, 0.02)
    assert not speed_is_quiet(0.02, 0.0, 0.02, 0.02)
    assert not speed_is_quiet(0.0, 0.02, 0.02, 0.02)
    assert speed_is_quiet(-0.01, -0.01, 0.02, 0.02)


def test_stopped_needs_no_goal_and_the_full_hold():
    assert base_stopped(False, 0.5, 0.5)
    assert base_stopped(False, 1.2, 0.5)
    assert not base_stopped(False, 0.49, 0.5)
    assert not base_stopped(True, 10.0, 0.5)


def test_departure_needs_a_fresh_true():
    assert departure_allowed(True, 0.3, 1.0)
    assert departure_allowed(True, 1.0, 1.0)
    assert not departure_allowed(True, 1.2, 1.0)
    assert not departure_allowed(False, 0.0, 1.0)


def test_departure_rejects_unknown():
    assert not departure_allowed(None, None, 1.0)
    assert not departure_allowed(None, 0.1, 1.0)
    assert not departure_allowed(True, None, 1.0)


def test_goal_timeout_by_zone_kind():
    assert goal_timeout_s('load', 120.0, 180.0) == 120.0
    assert goal_timeout_s('dock', 120.0, 180.0) == 120.0
    assert goal_timeout_s('bed', 120.0, 180.0) == 180.0
    assert goal_timeout_s('station', 120.0, 180.0) == 180.0
