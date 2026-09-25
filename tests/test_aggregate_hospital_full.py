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
FIXTURE = SOURCE / "tests/fixtures/runs/hospital-full-a01"


def materialize(target):
    """Copy the fixture and drop the `.fixture` suffix (`*.log`, `STEPS.md`) as an attempt folder has them."""
    shutil.copytree(FIXTURE, target)
    for path in list(target.rglob("*.fixture")):
        path.rename(path.with_suffix(""))
    return target


def values(result):
    return {metric["name"]: metric["value"] for metric in result["metrics"]}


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
        self.assertEqual({
            "attempt_success": 1, "scene_workcell_ready": 1, "scene_refill_both": 1, "scene_container_qr": 1,
            "pouch_to_end_s": 34.58, "scene_pouch_at_end": 1, "scene_pick_in_slot": 1, "scene_delivered_docked": 1,
            "amr_touch_count": 0,             # the only /Amr/ touch is with a pouch
            "governor_margin_lines": 4,       # from the first `받은 코스트맵 ≥1` line: ≥1.80, 0.64, 0.76, 0.53
            "governor_full_speed_lines": 1, "governor_unknown_lines": 1, "boot_check_pass": 1,
            "orders10_delivered": None, "orders_beds_all_delivered": None, "orders10_multipc_delivered": None,
            "record_fps_min": 29.5, "record_drop_ratio_max": 0.010003,   # 117 / (389.9 s × 30 fps)
            "record_corrupt_sum": 0, "unplanned_intervention_count": 1, "avoidance_encounters": 2,
            # ped_1 sim 167.95-175.00 → wall W0+268.7…280.0 holds the 50% line at W0+270; dummy_2 has no end, so it
            # runs to the last speed.csv row and holds the 53% line. The 76% line falls between.
            "governor_limit_lines_during_encounters": 2,
            "vision_detect_rate": 0.0, "vision_latency_ms": 1000.0,
            "fresh_clone_step_wall_s": None, "fresh_clone_asset_sha_ok": None, "rtf": 0.627,
            # up.log 08:18:42 (+9 h from the 08:19:18 ↔ ROS 1790291957.7 pair) = 1790291922; DOCKED sim 290 → W0+464
            "attempt_wall_s": 497.0,
            "reset_dock_pose_error_m": None, "reset_arm_park_error_rad": None, "pouch_spawn_records": 1,
        }, got)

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


if __name__ == "__main__":
    unittest.main()
