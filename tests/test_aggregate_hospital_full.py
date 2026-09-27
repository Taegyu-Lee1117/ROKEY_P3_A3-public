"""hospital-full-acceptance-v1 rules against a reduced attempt folder; the fixture is not a measurement.

tests/fixtures/runs/hospital-full-a01 keeps the line formats of master01 campaign 1 attempt 1 (64e5ab7) with values
edited so that every rule fires. Expected values are worked out by hand in the comments.
"""

import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("aggregate_runs", SOURCE / "tools/aggregate_runs.py")
aggregate_runs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(aggregate_runs)

PROTOCOL = SOURCE / "experiments/protocols/hospital-full-acceptance-v1.json"
PROTOCOL_V2 = SOURCE / "experiments/protocols/hospital-full-acceptance-v2.json"
FIXTURE = SOURCE / "tests/fixtures/runs/hospital-full-a01"


def materialize(target):
    """Copy the fixture and drop the `.fixture` suffix (`*.log`, `STEPS.md`) as an attempt folder has them."""
    shutil.copytree(FIXTURE, target)
    for path in list(target.rglob("*.fixture")):
        path.rename(path.with_suffix(""))
    return target


def values(result):
    return {metric["name"]: metric["value"] for metric in result["metrics"]}


#: attempt 1 값(주석은 test_attempt_one_folder 참고) — 단일 root 와 phase E 분할 root 시험이 같이 쓴다.
ATTEMPT_1_VALUES = {
    "attempt_success": 1, "scene_workcell_ready": 1, "scene_refill_both": 1, "scene_container_qr": 1,
    "pouch_to_end_s": 34.58, "scene_pouch_at_end": 1, "scene_pick_in_slot": 1, "scene_delivered_docked": 1,
    "amr_touch_count": 0, "governor_margin_lines": 4, "governor_full_speed_lines": 1, "governor_unknown_lines": 1,
    "boot_check_pass": 1, "orders10_delivered": None, "orders_beds_all_delivered": None,
    "orders10_multipc_delivered": None, "record_fps_min": 29.5, "record_drop_ratio_max": 0.010003,
    "record_corrupt_sum": 0, "unplanned_intervention_count": 1, "avoidance_encounters": 2,
    "governor_limit_lines_during_encounters": 2, "vision_detect_rate": 0.0, "vision_latency_ms": 1000.0,
    "fresh_clone_step_wall_s": None, "fresh_clone_asset_sha_ok": None, "rtf": 0.627, "attempt_wall_s": 497.0,
    "reset_dock_pose_error_m": None, "reset_arm_park_error_rad": None, "pouch_spawn_records": 1,
}


class HospitalFullTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.attempt = materialize(self.root / "a01")

    def run_on(self, folder, attempt=1):
        return aggregate_runs.aggregate(folder, PROTOCOL, attempt=attempt)

    def test_attempt_one_folder(self):
        got = values(self.run_on(self.attempt))
        self.assertEqual(len(got), 31)   # every protocol metric has a row
        # ped_1 sim 167.95-175.00 → wall W0+268.7…280.0 holds the 50% line at W0+270; dummy_2 has no end, so it runs
        # to the last speed.csv row and holds the 53% line (governor_limit_lines_during_encounters). up.log 08:18:42
        # (+9 h from the 08:19:18 ↔ ROS 1790291957.7 pair) = 1790291922; DOCKED sim 290 → W0+464 (attempt_wall_s).
        self.assertEqual(ATTEMPT_1_VALUES, got)

    def test_missing_line_fails_the_scene_and_the_attempt(self):
        folder = self.attempt
        stage = next((folder / "logs").glob("*-stage.log"))
        lines = [line for line in stage.read_text().splitlines() if "target=round" not in line]
        stage.write_text("\n".join(lines) + "\n")
        (folder / "demo_v2-env.txt").write_text("P3_DECK_VISION       0\n")
        result = self.run_on(folder)
        got = values(result)
        self.assertEqual((0, 0), (got["scene_refill_both"], got["attempt_success"]))
        self.assertIsNone(got["vision_detect_rate"])
        self.assertTrue(any("P3_DECK_VISION=0" in note for note in result["notes"]))

    def test_a_short_stock_line_or_an_unmatched_arrival_fails(self):
        stage = next((self.attempt / "logs").glob("*-stage.log"))
        stage.write_text(stage.read_text().replace("present=14 empty=['shelf_68/r0c1', ", "present=14 empty=["))
        events = self.attempt / "event_run/events.jsonl"
        events.write_text(events.read_text().replace('"request_id": "web-m1-9501", "robot_id": "x", "stale": false, '
                                                     '"stamp": 215.0', '"request_id": "", "robot_id": "x", '
                                                     '"stale": false, "stamp": 215.0'))
        got = values(self.run_on(self.attempt))
        self.assertEqual((0, 0), (got["scene_workcell_ready"], got["scene_delivered_docked"]))

    def test_fresh_clone_from_steps(self):
        got = values(self.run_on(self.attempt, attempt=16))
        # STEPS.md clone 4 + build 18 + venv 4 + assets 2 + prep 10 = 38 s, then up 1790291922 → ORDER_DONE sim 224
        # (W0 + 1.6 × 224 = 1790292313.4) = 391.4 s
        self.assertEqual((429.4, 1), (got["fresh_clone_step_wall_s"], got["fresh_clone_asset_sha_ok"]))

    def test_fresh_clone_asset_check_failure_is_zero(self):
        steps = self.attempt / "STEPS.md"
        steps.write_text(steps.read_text().replace("끝 10:05:59 exit=0", "끝 10:05:59 exit=1"))
        self.assertEqual(0, values(self.run_on(self.attempt, attempt=16))["fresh_clone_asset_sha_ok"])
        (self.attempt / "STEPS.md").unlink()
        got = values(self.run_on(self.attempt, attempt=16))
        self.assertEqual((None, None), (got["fresh_clone_step_wall_s"], got["fresh_clone_asset_sha_ok"]))

    def test_phase_metrics_need_the_attempt_index(self):
        result = self.run_on(self.attempt, attempt=None)
        self.assertIsNone(values(result)["orders10_delivered"])
        self.assertTrue(any("--attempt" in note for note in result["notes"]))


class MultiRootPhaseETests(unittest.TestCase):
    """phase E(다중 PC, attempt 12·13): 같은 attempt 1 자료를 master01(stage)·master02(arm·nav·stack·web
    +event_run) 두 root 로 쪼개 aggregate_runs 가 하나로 합치는지 본다. 값은 단일 root 시험(ATTEMPT_1_VALUES)과
    같아야 한다 — 자료는 그대로고 폴더만 나눴다.
    """

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.full = materialize(self.root / "full")     # 대조용 단일 root(안 나눔)
        self.stage_root, self.stack_root = self.split()

    def split(self):
        """master01=stage, master02=arm·nav·stack+event_run+web. speed.csv 는 master02 쪽에(nav 와 같은 host)."""
        stage_root, stack_root = self.root / "m01-stage", self.root / "m02-stack"
        (stage_root / "logs").mkdir(parents=True)
        (stack_root / "logs").mkdir(parents=True)
        shutil.copy(next((self.full / "logs").glob("*-stage.log")), stage_root / "logs" / "20260925-081844-stage.log")
        for kind in ("arm", "nav", "stack"):
            shutil.copy(next((self.full / "logs").glob(f"*-{kind}.log")),
                       stack_root / "logs" / f"20260925-081844-{kind}.log")
        shutil.copytree(self.full / "event_run", stack_root / "event_run")
        # stage-only host 의 up.log 는 arm 이 없어 ROS 짝 줄이 없다(up_start_wall 이 이 root 를 건너뛰어야 한다).
        (stage_root / "up.log").write_text("[demo_v2 08:18:42] 월드 파일: zones=… routes=…(주행·웹 같은 경로)\n")
        shutil.copy(self.full / "up.log", stack_root / "up.log")            # arm 준비 ROS 짝 줄은 여기 있다
        shutil.copy(self.full / "boot_check.txt", stage_root / "boot_check.txt")
        shutil.copy(self.full / "boot_check.txt", stack_root / "boot_check.txt")
        shutil.copy(self.full / "speed.csv", stack_root / "speed.csv")
        shutil.copy(self.full / "demo_v2-env.txt", stack_root / "demo_v2-env.txt")
        shutil.copy(self.full / "phase.log", stack_root / "phase.log")
        shutil.copy(self.full / "record_qa.txt", stage_root / "record_qa.txt")
        shutil.copy(self.full / "record_qa_web.txt", stack_root / "record_qa_web.txt")
        return stage_root, stack_root

    def run_on(self, roots, attempt=1):
        return aggregate_runs.aggregate(list(roots), PROTOCOL, attempt=attempt)

    def test_split_roots_give_the_same_values_as_one_root(self):
        got = values(self.run_on([self.stage_root, self.stack_root]))
        self.assertEqual(ATTEMPT_1_VALUES, got)

    def test_root_order_does_not_matter(self):
        forward = values(self.run_on([self.stage_root, self.stack_root]))
        backward = values(self.run_on([self.stack_root, self.stage_root]))
        self.assertEqual(forward, backward)

    def test_a_boot_check_fail_on_either_host_fails_the_gate(self):
        (self.stage_root / "boot_check.txt").write_text(
            (self.stage_root / "boot_check.txt").read_text() + "[boot_check] FAIL disk — 회차 중단\n")
        got = values(self.run_on([self.stage_root, self.stack_root]))
        self.assertEqual((0, 0), (got["boot_check_pass"], got["attempt_success"]))

    def test_a_speed_csv_on_both_roots_is_noted_and_still_computes(self):
        shutil.copy(self.full / "speed.csv", self.stage_root / "speed.csv")
        result = self.run_on([self.stage_root, self.stack_root])
        self.assertEqual(ATTEMPT_1_VALUES["attempt_wall_s"], values(result)["attempt_wall_s"])
        self.assertTrue(any("speed.csv" in note and "root 여러 개" in note for note in result["notes"]))

    def test_a_missing_second_root_leaves_its_metrics_null(self):
        """master02 root 를 아예 안 주면(예: 마클2 폴더를 못 받음) 그 쪽 metric 만 null 이다 — 죽지 않는다."""
        got = values(self.run_on([self.stage_root]))
        self.assertEqual(1, got["pouch_spawn_records"])         # stage 줄만으로 되는 것
        self.assertIsNone(got["scene_refill_both"])             # event_run(REFILL_DONE 수)이 master02 에 있다
        self.assertIsNone(got["scene_container_qr"])            # arm.log 없음
        self.assertIsNone(got["vision_detect_rate"])            # stack.log 없음(P3_DECK_VISION 도 모른다)

    def test_viewport_skip_on_the_non_stage_host_does_not_fail_the_gate(self):
        """실제 회차(마클2 #240 5848373269, campaign2 attempt 12·13): master02(비-stage) 는 viewport 를,
        master01(stage) 는 window 를 SKIP 했는데 예전 규칙은 viewport SKIP 만으로 게이트를 걸었다."""
        non_stage = (self.full / "boot_check.txt").read_text().replace(
            "[boot_check] viewport PASS viewport 1920x1080", "[boot_check] viewport SKIP")
        (self.stack_root / "boot_check.txt").write_text(non_stage)
        got = values(self.run_on([self.stage_root, self.stack_root]))
        self.assertEqual((1, 1), (got["boot_check_pass"], got["attempt_success"]))

    def test_viewport_skipped_on_every_root_still_fails_the_gate(self):
        """양쪽 다 viewport 를 SKIP 하면(아무도 안 봤다) 다중 PC 라도 게이트는 실패다."""
        no_viewport = (self.full / "boot_check.txt").read_text().replace(
            "[boot_check] viewport PASS viewport 1920x1080", "[boot_check] viewport SKIP")
        (self.stage_root / "boot_check.txt").write_text(no_viewport)
        (self.stack_root / "boot_check.txt").write_text(no_viewport)
        got = values(self.run_on([self.stage_root, self.stack_root]))
        self.assertEqual(0, got["boot_check_pass"])

    def test_viewport_skip_on_the_stage_host_itself_still_fails(self):
        """비-stage host 의 viewport 가 어쩌다 PASS 로 찍혀도, stage host 자신이 SKIP 하면 안 봐준다."""
        (self.stage_root / "boot_check.txt").write_text(
            (self.full / "boot_check.txt").read_text().replace(
                "[boot_check] viewport PASS viewport 1920x1080", "[boot_check] viewport SKIP"))
        got = values(self.run_on([self.stage_root, self.stack_root]))
        self.assertEqual(0, got["boot_check_pass"])

    def test_protocol_v2_gives_the_same_metrics_as_v1_with_a_different_sha(self):
        """v2(9/27, #576 5851279552)는 purpose 4(c) 문구만 phase E 로 넓혔다 — metrics·attempt 구조는 v1 과
        글자 그대로 같아야 한다. v1(60e7d86, frozen)은 고치지 않았으니 sha256 은 다르다."""
        non_stage = (self.full / "boot_check.txt").read_text().replace(
            "[boot_check] viewport PASS viewport 1920x1080", "[boot_check] viewport SKIP")
        (self.stack_root / "boot_check.txt").write_text(non_stage)
        roots = [self.stage_root, self.stack_root]
        v1 = aggregate_runs.aggregate(roots, PROTOCOL, attempt=1)
        v2 = aggregate_runs.aggregate(roots, PROTOCOL_V2, attempt=1)
        self.assertEqual(values(v1), values(v2))
        self.assertNotEqual(v1["protocol_sha256"], v2["protocol_sha256"])
        self.assertEqual("hospital-full-acceptance-v2", v2["protocol_id"])


if __name__ == "__main__":
    unittest.main()
