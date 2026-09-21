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

#: 반폭 위에 더 두는 여유(m). 임시값이다 — L3 가 실제 이격을 주면 그 값으로 바꾼다.
MARGIN = 0.05


def fixed_boxes():
    corridor, _line = L.corridor_boxes()
    ward, _frames = L.ward_boxes()
    dock, _dframes = L.dock_boxes()
    return corridor + ward + dock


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
        need = L.AMR_HALF_WIDTH + MARGIN
        for source, target in self.pairs:
            gap = self.clearance(source, target)
            self.assertGreater(gap, need, f"{source} -> {target}: 여유 {gap:.3f} m < {need:.3f} m")

    def test_the_straight_line_to_a_bed_does_not_clear_the_corridor_wall(self):
        """경유점이 왜 필요한지. 직선은 복도 남쪽 벽 모서리를 0.08 m 까지 스친다(반폭 0.30 에 못 미친다).

        이 여유가 반폭 + 여유를 넘게 되면 경유점을 지워도 된다는 뜻이다 — 그때 이 시험이 알려준다.
        """
        need = L.AMR_HALF_WIDTH + MARGIN
        bed = L.WARD["beds"][0][0]
        straight = L.route_clearance([], self.zones["load"][:2], self.zones[bed][:2], self.boxes)
        self.assertLess(straight, need, f"직선 여유가 {straight:.3f} m 다 — 경유점을 다시 보라")

    def test_an_empty_pair_really_is_straight(self):
        """`waypoints: []` 는 따져 본 결과여야 한다. 안 따져 본 것과 구별되게."""
        need = L.AMR_HALF_WIDTH + MARGIN
        for (source, target), waypoints in self.pairs.items():
            if waypoints:
                continue
            gap = self.clearance(source, target)
            self.assertGreater(gap, need, f"{source} -> {target}: 직선인데 여유가 {gap:.3f} m 다")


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
