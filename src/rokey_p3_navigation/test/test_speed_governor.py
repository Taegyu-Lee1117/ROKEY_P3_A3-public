"""L1. 지역 코스트맵의 여유 → Nav2 속도 제한(%). ROS 를 띄우지 않는다.

재범 9/23: 넓은 복도에서 0.8–1.0 m/s, 장애물·문 근처에서만 0.5.
값은 우리가 고른 것이다. 이 시험은 **규칙**이 뜻대로인지만 본다 — 실제 주행은 회차가 본다.
"""

from rokey_p3_navigation import speed_governor as G


def grid(width, height, blocked=(), value=G.LETHAL):
    """행 우선 코스트맵. `blocked` 는 (column, row) 들이다."""
    cells = [0] * (width * height)
    for column, row in blocked:
        cells[row * width + column] = value
    return cells


# ---- 여유 재기 --------------------------------------------------------------------------------

def test_an_empty_costmap_has_no_obstacle():
    assert G.clearance(grid(11, 11), 11, 11, 0.05) is None


def test_the_distance_is_measured_from_the_middle_because_that_is_the_robot():
    # 11x11 격자의 한가운데는 (5, 5). (8, 5) 는 세 칸 = 0.15 m 다.
    assert abs(G.clearance(grid(11, 11, [(8, 5)]), 11, 11, 0.05) - 0.15) < 1e-9


def test_the_nearest_obstacle_wins():
    cells = grid(11, 11, [(10, 5), (7, 5)])
    assert abs(G.clearance(cells, 11, 11, 0.05) - 0.10) < 1e-9


def test_cells_below_the_threshold_and_unknown_cells_are_not_obstacles():
    assert G.clearance(grid(11, 11, [(8, 5)], value=G.LETHAL - 1), 11, 11, 0.05) is None
    assert G.clearance(grid(11, 11, [(8, 5)], value=G.UNKNOWN), 11, 11, 0.05) is None


def test_only_cells_inside_the_radius_are_looked_at():
    cells = grid(21, 21, [(20, 10)])                       # 10 칸 = 0.5 m
    assert G.clearance(cells, 21, 21, 0.05, radius_m=0.3) is None
    assert abs(G.clearance(cells, 21, 21, 0.05, radius_m=0.6) - 0.5) < 1e-9


def test_a_malformed_grid_reads_as_no_answer():
    assert G.clearance([], 0, 0, 0.05) is None
    assert G.clearance(grid(4, 4), 4, 4, 0.0) is None
    assert G.clearance([0, 0], 11, 11, 0.05) is None       # data 가 짧다


# ---- 제한 정하기 ------------------------------------------------------------------------------

def test_close_is_the_slow_percent_and_open_is_full_speed():
    assert G.limit_percent(0.5) == G.SLOW_PERCENT
    assert G.limit_percent(G.NEAR_M) == G.SLOW_PERCENT
    assert G.limit_percent(G.FAR_M) == 100.0
    assert G.limit_percent(5.0) == 100.0


def test_between_the_two_it_is_a_straight_line():
    middle = (G.NEAR_M + G.FAR_M) / 2.0
    assert G.limit_percent(middle) == (G.SLOW_PERCENT + 100.0) / 2.0


def test_not_knowing_means_slow():
    """코스트맵이 아직 안 왔거나 못 읽은 회차가 #526 처럼 빨라지면 안 된다."""
    assert G.limit_percent(None) == G.SLOW_PERCENT


def test_the_slow_percent_keeps_todays_speed_where_it_is_tight():
    """최고 속도 1.0 m/s 의 50 % 는 지금 쓰던 0.5 m/s 다 — 가까운 곳은 안 빨라진다."""
    assert G.SLOW_PERCENT / 100.0 * 1.0 == 0.5


def test_far_must_be_beyond_near():
    try:
        G.limit_percent(1.0, near=1.0, far=1.0)
    except ValueError:
        return
    raise AssertionError('far <= near 는 거절해야 한다')


# ---- 다시 보낼지 ------------------------------------------------------------------------------

def test_the_first_value_is_always_sent_and_small_moves_are_not():
    assert G.changed(None, 100.0)
    assert not G.changed(100.0, 98.0)
    assert G.changed(100.0, 94.0)
    assert G.changed(50.0, 100.0)
