"""빈월드의 경로 경유점. Isaac 없음.

주행 routes.py 스키마(#407, 9/21). 값이 아니라 **관계**를 잡는다: 모든 쌍의 끝이 zones 에 있는가,
선분이 고정 상자에서 AMR 반폭 + 여유만큼 떨어져 있는가, 왕복이 서로의 역순인가.

여기서 계산하는 여유는 **정지 기하**다. 추종 오차도 위치 추정 오차도 들어 있지 않다(주행 9/21) —
실제 최소 이격은 L3 에서 잰다. 이 시험이 지키는 것은 "장면이 움직였는데 경로가 안 따라왔다" 뿐이다.

    python3 -m unittest discover -s sim/tests -p 'test_full_loop_routes.py'
"""

import sys
import unittest
from pathlib import Path

STANDALONE = Path(__file__).resolve().parents[1] / "standalone"
sys.path.insert(0, str(STANDALONE))

from p3sim import layout as L  # noqa: E402

#: 필요 여유는 layout 이 계산한다: 회전 외접 반경(실측 footprint) + 추종 여유(주행) + 안전 여유.
#: 여기서 더 더하지 않는다 — 두 곳에 여유를 적으면 어느 쪽이 근거인지 알 수 없게 된다.
def required():
    return L.amr_required_clearance()


def fixed_boxes():
    """빈월드 장면의 **모든** 고정 상자. 조제실 것까지 넣는다.

    복도·병실·도크만 보면 시험이 거짓으로 통과한다 — 실제로 제일 가까운 것은 조제실의 벨트 벽이었다
    (9/21: 복도만 볼 때 1.000 m 였던 자리가 전체를 보면 0.550 m 였다).
    """
    import pharmacy_stage

    args = pharmacy_stage.parse_args(["--preset", "emptyworld-loop"])
    return [box for box in pharmacy_stage.room(args)["boxes"] if box.kind == "fixed"]


def ur5_cell_boxes():
    """UR5 적재 셀의 상자(받침대·상판). `room()` 의 상자 목록에 **없다** — ur5_cell 이 따로 만든다.

    **이것들은 주행 여유 규칙(`amr_required_clearance`)에서 뺀다.** 예외이고, 이유는 이렇다:
    적재 자리는 UR5 가 봉투를 놓는 자리라 **팔 길이 안에 들어와야** 한다. 그런데 받침대가 곧 UR5 의 자리다.
    "받침대에서 0.936 m 떨어져라" 와 "UR5 기준 0.817 m 안에 있어라" 는 동시에 만족될 수 없다.
    그래서 이 상자들에는 다른 규칙을 적용한다 — 아래 `LoadingCell` 이 그것이다. 뺀 것을 안 보는 것이 아니다.
    """
    from p3sim import ur5_cell as U
    import pharmacy_stage

    args = pharmacy_stage.parse_args(["--preset", "emptyworld-loop"])
    bx, by, _bz = args.ur5_base
    px, py = U.pedestal_footprint(tuple(args.ur5_pedestal_size))
    ph = U.pedestal_height(args.ur5_pedestal_height, args.ur5_base[2])
    pedestal = L.Box("Pedestal", (bx, by, ph / 2.0), (px, py, ph), L.COLORS["carriage"], "fixed")
    deck, _slots = L.deck_boxes(tuple(args.deck_center), args.deck_count,
                               pharmacy_stage.ROOM["deck_slot_size"], pharmacy_stage.ROOM["deck_wall"])
    return [pedestal, *deck]


class Schema(unittest.TestCase):
    def setUp(self):
        self.pairs = L.routes()
        self.zones = L.zones_yaml()["zones"]

    def test_both_ends_are_zone_ids_that_exist(self):
        """없는 zone 이면 주행이 로드에서 거부한다(주행 9/21)."""
        for source, target in self.pairs:
            self.assertIn(source, self.zones, f"{source} -> {target}")
            self.assertIn(target, self.zones, f"{source} -> {target}")

    def test_a_pair_is_directed(self):
        """방향이 다르면 다른 쌍이다. 같은 쌍이 두 번 나오면 안 된다."""
        self.assertEqual(len(set(self.pairs)), len(self.pairs))

    def test_the_return_leg_is_the_reverse(self):
        """빈월드는 왕복 경로가 같다. 한쪽만 고치면 돌아오는 길이 벽을 지난다."""
        for bed in (name for name, _c, _r in L.WARD["beds"]):
            out = self.pairs[("load", bed)]
            back = self.pairs[(bed, "dock_1")]
            self.assertEqual(back, list(reversed(out)), bed)

    def test_every_order_destination_can_be_reached_from_load(self):
        """적재 뒤 첫 침상이 트립의 시작이다(주행 15쌍의 2번)."""
        for bed in (name for name, _c, _r in L.WARD["beds"]):
            self.assertIn(("load", bed), self.pairs)

    def test_waypoints_are_xy_only(self):
        """yaw 는 두지 않는다 — 목표 yaw 는 zones 에서 온다(주행 9/21)."""
        for waypoints in self.pairs.values():
            for point in waypoints:
                self.assertEqual(len(point), 2, point)


class Clearance(unittest.TestCase):
    """손으로 계산한 여유 표를 시험이 대신 계산한다(작전 9/21). 장면이 또 움직이면 여기서 걸린다."""

    def setUp(self):
        self.pairs = L.routes()
        self.zones = L.full_loop_zones()
        self.boxes = fixed_boxes()

    def clearance(self, source, target):
        waypoints = self.pairs[(source, target)]
        return L.route_clearance(waypoints, self.zones[source][:2], self.zones[target][:2], self.boxes)

    def test_every_route_clears_the_amr_half_width(self):
        need = required()
        for source, target in self.pairs:
            gap = self.clearance(source, target)
            self.assertGreater(gap, need, f"{source} -> {target}: 여유 {gap:.3f} m < {need:.3f} m")

    def test_the_straight_line_to_a_bed_does_not_clear_the_corridor_wall(self):
        """경유점이 왜 필요한지. 직선은 복도 남쪽 벽 모서리를 필요 여유보다 가깝게 지난다.

        이 여유가 필요값을 넘게 되면 경유점을 지워도 된다는 뜻이다 — 그때 이 시험이 알려준다.
        """
        need = required()
        bed = L.WARD["beds"][0][0]
        straight = L.route_clearance([], self.zones["load"][:2], self.zones[bed][:2], self.boxes)
        self.assertLess(straight, need, f"직선 여유가 {straight:.3f} m 다 — 경유점을 다시 보라")

    def test_an_empty_pair_really_is_straight(self):
        """`waypoints: []` 는 따져 본 결과여야 한다. 안 따져 본 것과 구별되게."""
        need = required()
        for (source, target), waypoints in self.pairs.items():
            if waypoints:
                continue
            gap = self.clearance(source, target)
            self.assertGreater(gap, need, f"{source} -> {target}: 직선인데 여유가 {gap:.3f} m 다")


class Footprint(unittest.TestCase):
    """치수의 근거가 바뀌면 여기서 걸린다. 여유를 반폭으로 되돌리는 것이 제일 위험한 되돌림이다."""

    def test_the_bbox_is_the_measured_asset_not_a_placeholder(self):
        """ridgeback_ur5.usd 의 base_link 외형 bbox(박세준 #408 6.5절)."""
        length, width = L.AMR_BBOX
        self.assertAlmostEqual(length, 0.93251, places=5)
        self.assertAlmostEqual(width, 0.79320, places=5)

    def test_the_planning_footprint_is_never_smaller_than_the_body(self):
        """여유는 큰 쪽으로 잡는다(주행 9/21). 계획 footprint 가 실측보다 작아지면 Nav2 에서 통로가 모자란다.

        둘이 왜 다른지는 **확인하지 못했다** — 값을 맞추지 말고 이 관계만 지킨다.
        """
        for plan, measured in zip(L.AMR_FOOTPRINT, L.AMR_BBOX, strict=True):
            self.assertGreaterEqual(plan, measured)

    def test_the_requirement_uses_the_turn_radius_not_the_half_width(self):
        """접근 자리는 같은 자리에서 yaw 만 ±pi/2 로 돈다. 반폭으로 보면 회전에서 벽을 친다."""
        length, width = L.AMR_FOOTPRINT
        self.assertGreater(L.amr_turn_radius(), width / 2.0)
        self.assertGreater(L.amr_turn_radius(), length / 2.0)
        self.assertGreater(L.amr_required_clearance(), L.amr_turn_radius())

    def test_the_follower_allowance_is_the_drive_sessions_number(self):
        """주행 9/21: 모서리 자르기 0.05 + 한 주기 이동량 0.015. v0 추종기 기준이다."""
        self.assertAlmostEqual(L.FOLLOWER_ALLOWANCE, 0.065, places=6)

    def test_the_corridor_is_wide_enough_for_the_base_to_turn(self):
        need = 2.0 * L.amr_required_clearance()
        self.assertGreater(L.CORRIDOR["width"], need, f"복도 폭이 {need:.3f} m 보다 넓어야 한다")

    def test_the_stage_body_is_the_measured_bbox(self):
        """장면의 몸체는 **실제 크기**여야 접촉 관측이 뜻을 갖는다. 여유 쪽 값(계획 footprint)을 쓰면 안 된다."""
        from p3sim import amr_base as A

        self.assertEqual(A.body_size()[:2], tuple(L.AMR_BBOX))

    def test_the_turn_radius_comes_from_the_planning_footprint(self):
        """작은 쪽으로 여유를 잡으면 Nav2 로 갈아 끼울 때 통로가 모자란다(주행 9/21)."""
        self.assertAlmostEqual(L.amr_turn_radius(), L.amr_turn_radius(L.AMR_FOOTPRINT), places=9)
        self.assertGreater(L.amr_turn_radius(), L.amr_turn_radius(L.AMR_BBOX))


class LoadingCell(unittest.TestCase):
    """적재 자리에 선 AMR 상자와 UR5 셀(받침대·상판) 사이. 주행 여유가 아니라 **접안 규칙**으로 본다.

    규칙 둘:
    - 몸체보다 **위에만** 있는 것(상판 판)은 밑으로 지나가므로 머리 위 여유(`HEADROOM`)로 본다.
    - 몸체 높이와 겹치는 것(받침대는 바닥까지 내려온다)은 수평 틈이 `SERVICE_CLEARANCE` 이상이어야 한다.

    9/21 에 이 시험이 없어서 `load` 가 받침대에서 **0.074 m** 인 채로 지나갔다. 받침대·상판이 여유 시험의
    상자 목록에 아예 없었다(조제실 누락·모형 없는 병상과 같은 종류의 세 번째 사각이다).
    """

    def setUp(self):
        self.aabb = L.amr_aabb(L.full_loop_zones()["load"])

    def test_nothing_in_the_cell_touches_the_parked_base(self):
        for box in ur5_cell_boxes():
            dx, dy, dz = L.box_gap(self.aabb, box)
            self.assertGreater(max(dx, dy, dz), 0.0, f"{box.name} 가 주차한 AMR 과 겹친다")

    def test_what_overlaps_the_body_height_keeps_the_service_clearance(self):
        for box in ur5_cell_boxes():
            dx, dy, dz = L.box_gap(self.aabb, box)
            if dz > 0.0:
                continue  # 몸체보다 위다 — 아래 시험이 본다
            self.assertGreaterEqual(max(dx, dy), L.SERVICE_CLEARANCE,
                                    f"{box.name}: 수평 틈 {max(dx, dy):.4f} < {L.SERVICE_CLEARANCE}")

    def test_what_sits_above_the_body_keeps_the_headroom(self):
        """상판은 AMR 몸체(0.327 m)보다 위에 있어 밑으로 지나간다. K2b 에서 상판이 그 위로 오면 이 관계가 바뀐다."""
        above = [box for box in ur5_cell_boxes() if L.box_gap(self.aabb, box)[2] > 0.0]
        self.assertTrue(above, "몸체 위에 있는 것이 하나는 있어야 한다(상판)")
        for box in above:
            self.assertGreaterEqual(L.box_gap(self.aabb, box)[2], L.HEADROOM, box.name)


class LoadZone(unittest.TestCase):
    """적재 자리는 두 제약 사이에 있다: 조제실 벽에서 멀어야 하고, UR5 도달 거리 안이어야 한다."""

    def test_it_stays_within_the_ur5_reach(self):
        """K2b 에서 상판이 AMR 위로 오면 UR5 가 거기에 놓는다. 너무 밀면 그때 못 닿는다.

        2R 로 편 길이 0.817 m 는 어깨 기준이고 여기서는 xy 거리만 본다 — 느슨한 상한이다.
        """
        import pharmacy_stage

        args = pharmacy_stage.parse_args(["--preset", "emptyworld-loop"])
        ux, uy, _uz = args.ur5_base
        x, y, _z, _yaw = L.full_loop_zones()["load"]
        self.assertLess(((x - ux) ** 2 + (y - uy) ** 2) ** 0.5, 0.817)

    def test_it_is_east_of_the_belt_end(self):
        """벨트 끝에서 +x 로 떨어진 자리다. 벨트 위로 올라가면 안 된다."""
        self.assertGreater(L.LOAD_GAP, 0.0)


class RoutesFileMatchesTheCode(unittest.TestCase):
    """저장된 routes.emptyworld.yaml 과 코드가 어긋나면 잡는다. PyYAML 없이 본문으로 대조한다."""

    PATH = Path(__file__).resolve().parents[2] / "src/rokey_p3_description/config/routes.emptyworld.yaml"

    def test_it_is_what_the_code_produces(self):
        self.assertTrue(self.PATH.is_file(), self.PATH)
        self.assertEqual(self.PATH.read_text(), L.routes_yaml_text())

    def test_every_pair_has_a_line_even_when_it_is_straight(self):
        """빈 쌍도 적는다 — 빼면 '안 따져 봤다' 와 구별되지 않는다(작전 9/21)."""
        text = self.PATH.read_text()
        for source, target in L.routes():
            self.assertIn(f"{{from: {source}, to: {target},", text)


if __name__ == "__main__":
    unittest.main()
