"""waypoint_follower L1. 빈월드 고정 경로 추종 v0.

수치는 규칙을 확인하려는 값이다. 로봇·씬의 실측이 아니다.
"""

import math

import pytest

from rokey_p3_navigation.waypoint_follower import FollowerConfig, follow

CONFIG = FollowerConfig(max_linear=0.5, max_angular=1.0, slow_radius=1.0, waypoint_tolerance=0.1,
                        arrive_xy=0.02, arrive_yaw=0.02)
GOAL = (10.0, 0.0, 0.0)
TOL = {'tol_xy': 0.05, 'tol_yaw': 0.05}


def step(pose, waypoints=(), index=0, goal=GOAL, config=CONFIG, **tol):
    return follow(pose, waypoints, index, goal, **{**TOL, **tol}, config=config)


def test_goes_straight_at_the_speed_limit_when_far():
    command = step((0.0, 0.0, 0.0))
    assert (command.vx, command.vy, command.wz) == pytest.approx((0.5, 0.0, 0.0))
    assert not command.arrived and command.reason is None


def test_slows_down_inside_the_slow_radius():
    # 남은 거리 0.5 m, slow_radius 1.0 m → 절반 속도.
    assert step((9.5, 0.0, 0.0)).vx == pytest.approx(0.25)


def test_velocity_is_in_base_link_frame():
    # 로봇이 +y 를 보고 있으면(yaw 90°) world +x 로 가는 것은 base 기준 -y 다.
    command = step((0.0, 0.0, math.pi / 2))
    assert (command.vx, command.vy) == pytest.approx((0.0, -0.5), abs=1e-9)


def test_moves_sideways_without_turning_for_an_omni_base():
    command = step((0.0, -2.0, 0.0), waypoints=((0.0, 0.0),))
    assert command.vy > 0.0 and command.vx == pytest.approx(0.0)
    assert command.wz == 0.0


def test_middle_waypoints_do_not_change_yaw():
    command = step((0.0, 0.0, 0.3), waypoints=((5.0, 0.0),))
    assert command.wz == 0.0
    assert command.index == 0


def test_reached_waypoints_are_skipped():
    command = step((5.0, 0.0, 0.0), waypoints=((5.02, 0.0), (8.0, 0.0)))
    assert command.index == 1   # 첫 waypoint 는 waypoint_tolerance 안이라 지난 것으로 본다
    assert command.vx > 0.0


def test_v0_does_not_skip_a_waypoint_left_behind():
    # v0 의 한계다. 순서대로만 간다. 뒤에 남은 waypoint 가 있으면 되돌아간다.
    # 심월드에서 Nav2 로 갈아 끼우면 없어지는 문제라 여기서는 고치지 않는다.
    command = step((5.0, 0.0, 0.0), waypoints=((0.0, 0.0), (8.0, 0.0)))
    assert command.index == 0 and command.vx < 0.0


def test_last_segment_turns_to_the_goal_yaw():
    command = step((10.0, 0.0, -0.5))
    assert command.wz == pytest.approx(0.5)
    assert (command.vx, command.vy) == pytest.approx((0.0, 0.0))   # 자리는 잡았으니 yaw 만


def test_keeps_going_to_the_centre_inside_the_zone_tolerance():
    # K3 L3 관측: 공차 원에 들어서자마자 멈추면 도착 정밀도가 곧 공차가 된다(목표에서 0.14 m).
    # 공차(0.05) 안이지만 중심(arrive_xy 0.02)에는 못 든 자리에서는 계속 들어간다.
    command = step((10.04, 0.0, 0.0))
    assert not command.arrived
    assert command.vx < 0.0


def test_turn_is_capped_by_max_angular():
    assert step((10.0, 0.0, -3.0), goal=(10.0, 0.0, 0.0)).wz == pytest.approx(1.0)


def test_arrived_inside_the_arrive_radius():
    command = step((10.015625, 0.0, 0.015625))   # 이진수로 정확한 값만 쓴다
    assert command.arrived
    assert (command.vx, command.vy, command.wz) == (0.0, 0.0, 0.0)


def test_not_arrived_when_only_position_is_inside():
    assert not step((10.02, 0.0, 0.5)).arrived


def test_not_arrived_when_only_yaw_is_inside():
    assert not step((9.0, 0.0, 0.0)).arrived


def test_arrival_is_still_capped_by_the_zone_tolerance():
    # 공차가 도착 반경보다 작으면 공차가 이긴다.
    assert not step((10.015625, 0.0, 0.0), tol_xy=0.01).arrived


def test_arrive_radius_boundary_is_inside():
    # 도착 반경과 같은 오차는 안이다(<=). 0.015625 는 이진수로 정확하다.
    exact = FollowerConfig(max_linear=0.5, max_angular=1.0, slow_radius=1.0,
                           waypoint_tolerance=0.1, arrive_xy=0.015625, arrive_yaw=0.015625)
    assert step((10.015625, 0.0, 0.015625), config=exact).arrived


def test_arrival_needs_every_waypoint_to_be_passed():
    # 목표 위에 있어도 남은 waypoint 가 멀면 그쪽으로 간다.
    command = step((10.0, 0.0, 0.0), waypoints=((3.0, 0.0),))
    assert not command.arrived and command.vx < 0.0


# -- 값이 없거나 이상하면 움직이지 않는다 -------------------------------------------

@pytest.mark.parametrize('bad', [
    FollowerConfig(0.0, 1.0, 1.0, 0.1, 0.02, 0.02), FollowerConfig(0.5, -1.0, 1.0, 0.1, 0.02, 0.02),
    FollowerConfig(0.5, 1.0, float('nan'), 0.1, 0.02, 0.02),
    FollowerConfig(0.5, 1.0, 1.0, float('inf'), 0.02, 0.02),
    FollowerConfig(0.5, 1.0, 1.0, 0.1, 0.0, 0.02), FollowerConfig(0.5, 1.0, 1.0, 0.1, 0.02, -0.02),
    None,
])
def test_bad_config_stops(bad):
    command = step((0.0, 0.0, 0.0), config=bad)
    assert (command.vx, command.vy, command.wz) == (0.0, 0.0, 0.0)
    assert not command.arrived and 'config' in command.reason


@pytest.mark.parametrize('tol', [{'tol_xy': 0.0}, {'tol_yaw': 0.0}, {'tol_xy': float('nan')},
                                 {'tol_xy': -0.1}, {'tol_yaw': None}])
def test_zero_or_missing_tolerance_stops(tol):
    command = step((0.0, 0.0, 0.0), **tol)
    assert (command.vx, command.vy, command.wz) == (0.0, 0.0, 0.0)
    assert '공차' in command.reason


@pytest.mark.parametrize('pose', [None, (0.0, 0.0), (0.0, float('nan'), 0.0)])
def test_bad_pose_stops(pose):
    assert 'pose' in step(pose).reason


@pytest.mark.parametrize('goal', [None, (1.0, 2.0), (float('inf'), 0.0, 0.0)])
def test_bad_goal_stops(goal):
    assert 'goal' in step((0.0, 0.0, 0.0), goal=goal).reason


@pytest.mark.parametrize('waypoints', [((0.0,),), ((0.0, float('nan')),), ((0.0, 0.0, 0.0),)])
def test_bad_waypoint_stops(waypoints):
    assert 'waypoint' in step((0.0, 0.0, 0.0), waypoints=waypoints).reason


@pytest.mark.parametrize('index', [-1, 1.5, True, None])
def test_bad_index_stops(index):
    assert 'index' in step((0.0, 0.0, 0.0), index=index).reason


def wrap(angle):
    from rokey_p3_navigation.base_kinematics import wrap_angle

    return wrap_angle(angle)


def drive(pose, waypoints=(), goal=GOAL, steps=2000, dt=0.05, **tol):
    """`follow` 를 반복해 자세를 적분한다. 물리는 없다(완전 추종). 도착하면 걸린 걸음 수를 돌려준다."""
    from rokey_p3_navigation.base_kinematics import body_to_world_velocity

    pose = list(pose)
    index = 0
    for step in range(steps):
        command = follow(tuple(pose), waypoints, index, goal, **{**TOL, **tol}, config=CONFIG)
        index = command.index
        if command.arrived:
            return step, tuple(pose)
        dx, dy, dyaw = body_to_world_velocity(command.vx, command.vy, command.wz, pose[2])
        pose[0] += dx * dt
        pose[1] += dy * dt
        pose[2] += dyaw * dt
    return None, tuple(pose)


def test_a_yaw_only_goal_converges():
    # xy 는 이미 공차 안이고 yaw 만 반대인 목표(예: 같은 자리에서 yaw 만 다른 침상 접근 자세).
    steps, pose = drive((10.0, 0.0, math.pi / 2), goal=(10.0, 0.0, -math.pi / 2))
    assert steps is not None
    assert abs(wrap(pose[2] - (-math.pi / 2))) <= TOL['tol_yaw']
    assert abs(pose[0] - 10.0) <= TOL['tol_xy']


def test_a_route_with_waypoints_converges():
    steps, pose = drive((0.0, 0.0, 0.0), waypoints=((3.0, 2.0), (7.0, 2.0)))
    assert steps is not None
    assert abs(pose[0] - 10.0) <= TOL['tol_xy'] and abs(pose[1]) <= TOL['tol_xy']

