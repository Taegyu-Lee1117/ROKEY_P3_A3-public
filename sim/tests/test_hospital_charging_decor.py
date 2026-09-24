"""도크 충전 스테이션 표시(재범 채택 9/24, `hospital_decor.charging_plan`)의 순수 부분과 usd-core 빌드.

오프라인 확인만 한다. Isaac 렌더(보이는가, 깜빡이는가)는 L3 미실행 — 정지 캡처가 본다.
"""

import json
import math
import struct
import sys
import unittest
from pathlib import Path

STANDALONE = Path(__file__).resolve().parents[1] / "standalone"
REPO = STANDALONE.parents[1]
sys.path.insert(0, str(STANDALONE))
from p3sim import hospital_decor as D  # noqa: E402
from p3sim import hospital_nav as hn  # noqa: E402
from p3sim import hospital_zones  # noqa: E402

ATLAS = REPO / "sim" / "assets" / "decor" / "charging.json"
ZONES = REPO / "src" / "rokey_p3_description" / "config" / "zones.hospital.yaml"
ANCHORS = REPO / "sim" / "scenes" / "hospital_navigationv1.anchors.json"


def plan():
    zones = hospital_zones.zones_from_yaml(ZONES)
    uv = json.loads(ATLAS.read_text(encoding="utf-8"))["uv"]
    return zones, D.charging_plan(zones, uv)


def normal(quad):
    a, b, c = quad[0], quad[1], quad[2]
    e1 = [b[i] - a[i] for i in range(3)]
    e2 = [c[i] - a[i] for i in range(3)]
    n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    length = math.sqrt(sum(v * v for v in n))
    return tuple(v / length for v in n)


class ChargingPlan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.zones, (cls.items, cls.skipped) = plan()
        cls.by_name = {name: (quad, uv) for name, quad, uv in cls.items}
        cls.tables = json.loads(ANCHORS.read_text(encoding="utf-8"))["outlets"]

    def test_four_docks_three_quads_each_nothing_skipped(self):
        self.assertEqual(self.skipped, [])
        self.assertEqual(len(self.items), 12)
        for zone, _text in D.CHARGING_DOCKS:
            for kind in ("sign", "post", "floor"):
                self.assertIn(f"{kind}_{zone}", self.by_name)

    def test_atlas_matches_the_cells_and_the_budget(self):
        data = json.loads(ATLAS.read_text(encoding="utf-8"))
        self.assertEqual(list(data["uv"]), list(D.CHARGING_CELLS))
        raw = (ATLAS.parent / data["image"]).read_bytes()[:33]
        width, height, _bits, color = struct.unpack(">IIBB", raw[16:26])
        self.assertLessEqual(max(width, height), 1024)          # 최적화 예산: 긴 변 1024 이하
        self.assertEqual(color, 2)                               # RGB, 알파 없음
        self.assertEqual([width, height], data["size"])

    def test_sign_stands_on_the_side_table_behind_the_dock_facing_the_robot(self):
        """도크 뒤에는 벽이 없다(앵커 outlets: 보조 테이블 + 컨베이어). 판·기둥은 그 테이블 위에 선다."""
        for (zone, text) in D.CHARGING_DOCKS:
            x, y, _z, yaw = self.zones[zone]
            forward = (math.cos(yaw), math.sin(yaw))
            sign, _uv = self.by_name[f"sign_{zone}"]
            post, _uv = self.by_name[f"post_{zone}"]
            table = self.tables[text]["shelf"]
            for point in post[:2]:                               # 기둥 밑 두 점
                self.assertTrue(table["min"][0] <= point[0] <= table["max"][0], zone)
                self.assertTrue(table["min"][1] <= point[1] <= table["max"][1], zone)
                self.assertGreaterEqual(point[2], table["max"][2])  # 테이블 윗면 위
            n = normal(sign)
            self.assertAlmostEqual(n[0], forward[0], places=6)   # 차체가 보는 쪽을 향한다
            self.assertAlmostEqual(n[1], forward[1], places=6)
            self.assertAlmostEqual(n[2], 0.0, places=6)
            centre = [sum(p[i] for p in sign) / 4 for i in range(3)]
            behind = (centre[0] - x) * forward[0] + (centre[1] - y) * forward[1]
            self.assertLess(behind, -(hn.BODY_LENGTH / 2.0))     # 차체 뒤 끝보다 뒤
            self.assertAlmostEqual(centre[2], D.SIGN_CENTRE_Z)

    def test_sign_and_post_stay_above_the_lidar_band_except_over_the_table(self):
        """판은 0.6 m 위, 기둥은 테이블 윗면(0.366) 위에서만 — 새 장애물 자리를 만들지 않는다."""
        for zone, _text in D.CHARGING_DOCKS:
            sign, _uv = self.by_name[f"sign_{zone}"]
            post, _uv = self.by_name[f"post_{zone}"]
            self.assertGreater(min(p[2] for p in sign), 0.6)
            self.assertGreaterEqual(min(p[2] for p in post), 0.366)
            self.assertAlmostEqual(max(p[2] for p in post), min(p[2] for p in sign))

    def test_floor_mark_lies_inside_the_bay_between_bay_and_label_heights(self):
        for zone, _text in D.CHARGING_DOCKS:
            x, y, _z, yaw = self.zones[zone]
            mark, _uv = self.by_name[f"floor_{zone}"]
            ring, _counts, _indices = D.bay_ring((x, y, yaw), hn.BODY_LENGTH, hn.BODY_WIDTH)
            inner = ring[4:]
            self.assertTrue(D.overlaps(mark, inner), zone)
            for point in mark:
                self.assertTrue(D.LIFT_BAY < point[2] < D.LIFT_LABEL)
                along = (point[0] - x) * math.cos(yaw) + (point[1] - y) * math.sin(yaw)
                across = -(point[0] - x) * math.sin(yaw) + (point[1] - y) * math.cos(yaw)
                self.assertLess(abs(along), hn.BODY_LENGTH / 2.0)
                self.assertLess(abs(across), hn.BODY_WIDTH / 2.0)
            self.assertAlmostEqual(normal(mark)[2], 1.0)         # 위를 본다

    def test_nothing_in_the_pharmacy_workcell(self):
        for _name, quad, _uv in self.items:
            self.assertFalse(any(D.in_keep_out(p[0], p[1]) for p in quad))

    def test_sign_text_reads_left_to_right_from_the_front(self):
        """앞에서 보면 st u 가 오른쪽으로 는다(거울상 아님): 점 0 → 1 이 판의 오른쪽 방향."""
        for zone, _text in D.CHARGING_DOCKS:
            _x, _y, _z, yaw = self.zones[zone]
            n = (math.cos(yaw), math.sin(yaw))
            right = (-n[1], n[0])
            sign, _uv = self.by_name[f"sign_{zone}"]
            du = (sign[1][0] - sign[0][0], sign[1][1] - sign[0][1])
            self.assertGreater(du[0] * right[0] + du[1] * right[1], 0.0)


class ChargingUsd(unittest.TestCase):
    def test_one_mesh_one_material_no_physics(self):
        try:
            from pxr import Usd, UsdGeom, UsdShade
        except ImportError:
            raise unittest.SkipTest("usd-core 없음") from None
        _zones, (items, skipped) = plan()
        stage = Usd.Stage.CreateInMemory()
        count = D.build_charging(stage, "/World/Charging", items, skipped, ATLAS.with_name("charging.png"),
                                 log=lambda _line: None)
        self.assertEqual(count, 12)
        prims = list(Usd.PrimRange(stage.GetPrimAtPath("/World/Charging")))
        self.assertEqual(sum(p.IsA(UsdGeom.Mesh) for p in prims), 1)
        self.assertEqual(sum(p.IsA(UsdShade.Material) for p in prims), 1)
        for prim in prims:
            applied = " ".join(prim.GetAppliedSchemas())
            self.assertNotIn("Physics", applied, prim.GetPath())
        mesh = UsdGeom.Mesh(stage.GetPrimAtPath("/World/Charging/ChargingMarks"))
        self.assertEqual(len(mesh.GetPointsAttr().Get()), 48)
        self.assertEqual(len(mesh.GetFaceVertexCountsAttr().Get()), 12)


if __name__ == "__main__":
    unittest.main()
