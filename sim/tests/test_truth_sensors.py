"""참값 센서(봉투 검출·인식표 판독)의 판정과 메시지. Isaac 없음.

K4·K5 (비전·작전 9/21). **스텁이 아니라 센서**라는 것이 여기서 지켜야 할 성질이다 — 판정 영역 안에
실제로 있는 것만 내고, 없으면 빈 목록이다. 그래야 음성 사례(`not_detected`·`AUTH_FAIL`)가 선다.

    python3 -m unittest discover -s sim/tests -p 'test_truth_sensors.py'
"""

import math
import sys
import unittest
from pathlib import Path

STANDALONE = Path(__file__).resolve().parents[1] / "standalone"
sys.path.insert(0, str(STANDALONE))

from p3sim import bridge as B  # noqa: E402
from p3sim import layout as L  # noqa: E402
from p3sim import truth_sensors as T  # noqa: E402

IDENTITY = (0.0, 0.0, 0.0, 1.0)


class Detection(unittest.TestCase):
    def test_the_slot_index_is_always_minus_one(self):
        """계약 319줄. 칸 번호를 안 쓰면 0/1 기준(미결 결정 28)에 안 걸린다."""
        item = T.detection("ord-0001", (0.5, 0.1, 0.3), IDENTITY)
        self.assertEqual(item["slot_index"], -1)
        self.assertEqual(B.SLOT_INDEX_V1, -1)

    def test_an_element_carries_no_version_or_stamp(self):
        """v·stamp·frame_id 는 최상위에만 있다(비전 9/21)."""
        self.assertEqual(set(T.detection("ord-0001", (0.5, 0.1, 0.3), IDENTITY)),
                         {"order_id", "confidence", "pose", "slot_index"})

    def test_a_truth_detection_has_confidence_one(self):
        self.assertEqual(T.detection("x", (1.0, 0.0, 0.0), IDENTITY)["confidence"], 1.0)

    def test_a_missing_order_id_becomes_an_empty_string(self):
        self.assertEqual(T.detection(None, (1.0, 0.0, 0.0), IDENTITY)["order_id"], "")


class PoseIsNeverZero(unittest.TestCase):
    """팔은 `abs(x)+abs(y)+abs(z) < 1e-6` 이면 "거리를 못 정했다" 로 닫는다(비전 9/21).

    지금 스텁 검출기가 정확히 이 자리에서 걸린다. 참값 센서가 같은 값을 내면 아무것도 나아지지 않는다.
    """

    def message(self, base_xyz):
        item = T.detection("ord-0001", base_xyz, IDENTITY)
        return T.pouches_message(1.5, 1, "amr_1/base_link", [item])

    def test_a_real_pose_validates(self):
        self.assertEqual(B.validate(B.POUCHES, self.message((0.5, 0.1, 0.3))), [])

    def test_a_zero_pose_is_rejected_by_the_schema(self):
        problems = B.validate(B.POUCHES, self.message((0.0, 0.0, 0.0)))
        self.assertTrue(any("zero" in p for p in problems), problems)

    def test_the_belt_end_is_not_at_the_arm_base(self):
        """벨트 끝이 팔 밑동과 같은 자리면 참 자세가 0 이 되어 팔이 거부한다."""
        import pharmacy_stage

        args = pharmacy_stage.parse_args(["--preset", "emptyworld-loop"])
        layout = pharmacy_stage.room(args)
        belt_end = (1.35 + args.belt_length, layout["belt_start"][1], 0.75)
        offset = T.to_base(belt_end, args.ur5_base)
        self.assertGreater(sum(abs(v) for v in offset), 1e-6)


class BeltEndAndSlots(unittest.TestCase):
    def test_only_what_is_inside_the_belt_end_counts(self):
        end = (2.95, 1.00)
        self.assertTrue(T.in_belt_end((2.95, 1.00, 0.75), end))
        self.assertTrue(T.in_belt_end((2.95 + T.BELT_END_RADIUS, 1.00, 0.75), end))
        self.assertFalse(T.in_belt_end((2.95 + T.BELT_END_RADIUS + 0.01, 1.00, 0.75), end))

    def test_the_belt_end_test_ignores_height(self):
        """봉투 두께로 판정이 갈리면 안 된다."""
        end = (2.95, 1.00)
        self.assertTrue(T.in_belt_end((2.95, 1.00, 5.0), end))

    def test_a_slot_uses_the_same_aabb_as_the_in_slot_truth(self):
        slot, size = (3.25, 0.20, 0.47), (0.14, 0.11, 0.04)
        self.assertTrue(T.in_slot(slot, slot, size))
        self.assertFalse(T.in_slot((slot[0] + 0.08, slot[1], slot[2]), slot, size))


class ParkedZoneUsesYaw(unittest.TestCase):
    """`bed_a1` 과 `bed_b1` 은 **같은 (x, y) 에 yaw 만 반대**다(시뮬 배치: 두 줄이 통로 하나를 쓴다).

    위치만 보면 못 가른다. 그러면 "다른 침상에서 AUTH_FAIL" 이라는 음성 판정이 통과해 버린다.
    """

    def setUp(self):
        self.zones = L.full_loop_zones()
        self.tol_xy, self.tol_yaw = L.ZONE_TOL["tol_xy"], L.ZONE_TOL["tol_yaw"]

    def at(self, zone_id, dyaw=0.0):
        x, y, _z, yaw = self.zones[zone_id]
        return T.parked_zone((x, y, yaw + dyaw), self.zones, self.tol_xy, self.tol_yaw)

    def test_two_beds_share_a_pose_and_differ_only_in_yaw(self):
        a, b = self.zones["bed_a1"], self.zones["bed_b1"]
        self.assertAlmostEqual(a[0], b[0])
        self.assertAlmostEqual(a[1], b[1])
        self.assertNotAlmostEqual(a[3], b[3])

    def test_each_bed_is_recognised_from_its_own_pose(self):
        for zone_id, _column, _row in L.WARD["beds"]:
            self.assertEqual(self.at(zone_id), zone_id)

    def test_facing_the_wrong_way_is_not_that_bed(self):
        """yaw 를 빼면 여기서 `bed_a1` 이 나온다 — 그게 거짓 통과다."""
        self.assertEqual(self.at("bed_a1", dyaw=math.pi), "bed_b1")

    def test_a_yaw_outside_the_tolerance_matches_nothing(self):
        self.assertIsNone(self.at("bed_a1", dyaw=self.tol_yaw + 0.05))

    def test_a_pose_far_from_every_zone_is_none(self):
        self.assertIsNone(T.parked_zone((0.0, 0.0, 0.0), self.zones, self.tol_xy, self.tol_yaw))

    def test_sub_frames_are_never_returned(self):
        """`bed_a1/cabinet` 은 AMR 이 서는 자리가 아니다."""
        for zone_id in self.zones:
            if "/" in zone_id:
                x, y, _z, yaw = self.zones[zone_id]
                self.assertNotEqual(T.parked_zone((x, y, yaw), self.zones, 10.0, 10.0), zone_id)


class TagsComeFromTheOrderPool(unittest.TestCase):
    POOL = Path(__file__).resolve().parents[2] / "src/rokey_p3_orchestrator/config/order_pool.yaml"

    def table(self):
        if not self.POOL.is_file():
            self.skipTest("주문 풀이 없다")
        return T.bed_patients(self.POOL.read_text())

    def test_every_order_bed_has_a_patient(self):
        table = self.table()
        self.assertEqual(set(table), {zone for zone, _c, _r in L.WARD["beds"]})

    def test_no_bed_is_ambiguous(self):
        """한 침상에 환자가 둘이면 어느 인식표를 낼지 모른다 — 기동을 거부한다."""
        self.assertEqual(T.ambiguous_beds(self.table()), [])

    def test_two_patients_in_one_bed_are_reported(self):
        self.assertEqual(T.ambiguous_beds({"bed_a1": {"1001", "1002"}, "bed_a2": {"1003"}}), ["bed_a1"])

    def test_the_tag_id_follows_the_contract(self):
        self.assertEqual(T.patient_tag("1001"), "pt-1001")
        self.assertEqual(T.station_tag("station_a"), "st-station_a")

    def test_it_reads_without_pyyaml(self):
        """Isaac 의 python 에는 PyYAML 이 없다."""
        source = (STANDALONE / "p3sim/truth_sensors.py").read_text()
        self.assertNotIn("import yaml", source)


class TagMessage(unittest.TestCase):
    def test_a_normal_read_validates(self):
        message = T.tag_message(1.5, 1, "amr_1/base_link", "bed_a1", T.patient_tag("1001"))
        self.assertEqual(B.validate(B.TAG_READS, message), [])

    def test_an_empty_tag_id_is_rejected(self):
        """비우면 orchestrator 가 스텁 태그로 비교해 인증이 거짓 통과한다(#417 4절)."""
        message = T.tag_message(1.5, 1, "amr_1/base_link", "bed_a1", "")
        self.assertTrue(any("tag_id" in p for p in B.validate(B.TAG_READS, message)))

    def test_kind_and_status_are_strings(self):
        """정수는 .msg 상수가 바뀌면 조용히 다른 뜻이 된다(비전 9/21)."""
        message = T.tag_message(1.5, 1, "amr_1/base_link", "bed_a1", "pt-1001")
        self.assertIsInstance(message["kind"], str)
        self.assertIsInstance(message["status"], str)
        self.assertIn(message["kind"], B.TAG_KINDS)
        self.assertIn(message["status"], B.TAG_STATUSES)


class EmptyIsStillAMessage(unittest.TestCase):
    def test_no_detections_is_an_empty_list_not_a_missing_message(self):
        """"검출 0건" 으로 팔이 빨리 닫는다. 안 내면 시한까지 기다린다(비전 9/21)."""
        message = T.pouches_message(1.5, 1, "amr_1/base_link", [])
        self.assertEqual(B.validate(B.POUCHES, message), [])
        self.assertEqual(message["detections"], [])

    def test_the_epoch_travels_so_the_adapter_can_drop_stale_reads(self):
        """리셋 뒤 옛 검출로 집으면 안 된다. PouchDetection 에 epoch 자리가 없어 어댑터가 건다."""
        self.assertEqual(T.pouches_message(1.5, 7, "f", [])["epoch"], 7)
        self.assertEqual(T.tag_message(1.5, 7, "f", "bed_a1", "pt-1")["epoch"], 7)


class Rates(unittest.TestCase):
    def test_the_pouch_rate_fits_the_arms_detection_age(self):
        """팔의 detection_max_age_s 는 1 s 다."""
        self.assertGreaterEqual(T.POUCHES_HZ, 2.0)

    def test_the_tag_rate_is_continuous_not_on_change(self):
        """변할 때만 내면 한 번 놓쳤을 때 못 살아난다."""
        self.assertGreater(T.TAG_READS_HZ, 0.0)


if __name__ == "__main__":
    unittest.main()
