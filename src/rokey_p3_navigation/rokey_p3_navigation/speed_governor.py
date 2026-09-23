"""가까운 것이 있으면 느리게, 트인 복도에서는 빠르게. ROS 를 import 하지 않는다.

재범 9/23: "AMR 이동이 너무 느리다. 넓은 복도에서 0.8–1.0 m/s, 장애물·문 근처에서만 0.5 로."
9/23 낮에 최고 속도를 그냥 두 배로 올렸다가(#526) 고정물 touch 로 되돌렸다(#547). 그래서 **근접 감속이 먼저**다.

방식은 Nav2 의 속도 제한 창구다(`controller_server` 의 `speed_limit_topic`). 지역 코스트맵을 읽어
로봇 둘레의 여유를 재고, 그 여유로 **최고 속도의 몇 %** 를 쓸지 정해 보낸다. 컨트롤러 종류나 critic
가중치를 바꾸지 않는다 — 되돌리기 쉬운 자리 하나만 건드린다.

여유는 **지역 코스트맵 한가운데에서** 잰다. 지역 코스트맵은 로봇을 따라다니는 rolling window 라
한가운데가 곧 로봇이다. TF 를 보지 않아도 되고, 시험에서 격자 하나로 다 확인할 수 있다.

값(`NEAR_M`·`FAR_M`·`SLOW_PERCENT`)은 **우리가 고른 값이다. 잰 값이 아니다.**
`SLOW_PERCENT` 를 50 으로 둔 것은 최고 속도를 1.0 으로 올렸을 때 **가까운 곳에서는 지금 쓰던 0.5 가
그대로 나오게** 하려는 것이다. 즉 이 변경으로 빨라지는 구간은 여유가 `FAR_M` 이상인 곳뿐이다.
"""

import math

#: 이보다 가까우면 `SLOW_PERCENT`. 로봇 외접 반지름 0.64 m(#553)에 여유를 더한 값이다.
NEAR_M = 1.0
#: 이보다 멀면 100 %. 그 사이는 직선으로 잇는다.
FAR_M = 1.8
#: 가까운 곳에서 쓸 비율(%). 최고 속도 1.0 m/s 의 50 % = 지금 쓰던 0.5 m/s 다.
SLOW_PERCENT = 50.0
#: 코스트맵 값이 이 이상이면 막힌 칸으로 본다(`nav2_costmap_2d` 의 INSCRIBED_INFLATED_OBSTACLE).
LETHAL = 253
#: 값이 없는 칸(-1)은 막힌 것으로 보지 않는다 — 지역 코스트맵 가장자리가 대부분 그렇다.
UNKNOWN = -1


def clearance(cells, width, height, resolution, lethal=LETHAL, radius_m=None):
    """격자 한가운데(=로봇)에서 가장 가까운 막힌 칸까지의 거리(m). 없으면 None.

    `cells` 는 `OccupancyGrid.data` 처럼 행 우선이다. `radius_m` 을 주면 그 거리까지만 본다(빠르다).
    """
    if width <= 0 or height <= 0 or resolution <= 0 or len(cells) < width * height:
        return None
    centre_x, centre_y = (width - 1) / 2.0, (height - 1) / 2.0
    limit = math.inf if radius_m is None else radius_m / resolution
    best = None
    for row in range(height):
        dy = row - centre_y
        if abs(dy) > limit:
            continue
        base = row * width
        for column in range(width):
            value = cells[base + column]
            if value == UNKNOWN or value < lethal:
                continue
            dx = column - centre_x
            distance = math.hypot(dx, dy)
            if distance <= limit and (best is None or distance < best):
                best = distance
    return None if best is None else best * resolution


def limit_percent(free_m, near=NEAR_M, far=FAR_M, slow=SLOW_PERCENT):
    """여유(m) → 최고 속도의 몇 %. 못 재면(None) 느린 쪽으로 붙인다.

    `near` 이하면 `slow`, `far` 이상이면 100, 그 사이는 직선이다. **모르면 느리게** 간다 —
    코스트맵이 아직 안 왔거나 읽지 못한 회차가 9/23 의 #526 처럼 빨라지면 안 된다.
    """
    if far <= near:
        raise ValueError('far 는 near 보다 커야 한다')
    if free_m is None:
        return float(slow)
    if free_m <= near:
        return float(slow)
    if free_m >= far:
        return 100.0
    return float(slow) + (100.0 - float(slow)) * (free_m - near) / (far - near)


def changed(previous, percent, step=5.0):
    """직전에 보낸 값과 `step`(%) 넘게 다른가. 매 틱 같은 값을 다시 보내지 않는다."""
    return previous is None or abs(percent - previous) >= step
