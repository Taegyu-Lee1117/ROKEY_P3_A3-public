"""hw_watch: nvidia-smi 를 흉내 낸 러너로 돈다. 실제 GPU 는 없이 돈다."""

import csv
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("hw_watch", SOURCE / "tools/hw_watch.py")
hw_watch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hw_watch)

FULL_ROW = "2026-09-27 13:51:29, 67.23, 80.00, 80.00, 48, 7512, 1672, 85, 0x0000000000000004"
FULL_ROW_OK = "2026-09-27 13:51:29, 67.23, 80.00, 80.00, 48, 7512, 1672, 77, 0x0000000000000000"


def fixed_runner(rows, probe_row=FULL_ROW_OK):
    """probe_fields 의 확인 호출을 `probe_row` 로 한 번 받아내고, 그 뒤 루프 호출마다 `rows` 를 하나씩 낸다.
    `rows` 가 다 떨어지면 마지막 값을 되풀이한다(loop 가 count 보다 더 부를 일은 없지만 방어적으로 둔다)."""
    calls = iter([probe_row, *rows])

    def runner(fields, timeout=10):
        row = next(calls, rows[-1] if rows else probe_row)
        return True, row + "\n", ""
    return runner


class ProbeFieldsTests(unittest.TestCase):
    def test_all_fields_accepted_on_the_first_try(self):
        calls = []

        def runner(fields, timeout=10):
            calls.append(list(fields))
            return True, FULL_ROW_OK + "\n", ""

        fields = hw_watch.probe_fields(runner)
        self.assertEqual(hw_watch.PREFERRED_FIELDS, fields)
        self.assertEqual(1, len(calls))

    def test_a_rejected_field_is_dropped(self):
        """마클1 9/27: enforced.power.limit 자체를 이 드라이버가 거부한다."""
        attempts = []

        def runner(fields, timeout=10):
            attempts.append(list(fields))
            if "enforced.power.limit" in fields:
                return False, "", 'Field "enforced.power.limit" is not a valid field to query.'
            return True, "ok\n", ""

        fields = hw_watch.probe_fields(runner)
        self.assertNotIn("enforced.power.limit", fields)
        self.assertIn("power.limit", fields)          # 겹치는 이름 때문에 같이 빠지면 안 된다
        self.assertEqual(2, len(attempts))

    def test_a_renamed_field_falls_back_to_its_alias(self):
        """일부 드라이버는 clocks_throttle_reasons.active 대신 clocks_event_reasons.active 만 받는다."""

        def runner(fields, timeout=10):
            if "clocks_throttle_reasons.active" in fields:
                return False, "", 'Field "clocks_throttle_reasons.active" is not a valid field to query.'
            return True, "ok\n", ""

        fields = hw_watch.probe_fields(runner)
        self.assertNotIn("clocks_throttle_reasons.active", fields)
        self.assertIn("clocks_event_reasons.active", fields)

    def test_no_nvidia_smi_at_all_falls_back_to_timestamp_only(self):
        def runner(fields, timeout=10):
            return False, "", "nvidia-smi 없음"

        self.assertEqual(["timestamp"], hw_watch.probe_fields(runner))


class ParseRowTests(unittest.TestCase):
    def test_numeric_fields_are_floats_and_na_is_none(self):
        row = hw_watch.parse_row("2026-09-27 13:51:29, 67.23, [N/A], 80.00, 48, 7512, 1672, 85, 0x4",
                                 hw_watch.PREFERRED_FIELDS)
        self.assertEqual(67.23, row["power.draw"])
        self.assertIsNone(row["power.limit"])
        self.assertEqual("0x4", row["clocks_throttle_reasons.active"])

    def test_wrong_column_count_is_none(self):
        self.assertIsNone(hw_watch.parse_row("67.23, 80.00", hw_watch.PREFERRED_FIELDS))


class ThrottledTests(unittest.TestCase):
    def test_zero_mask_is_not_throttled(self):
        row = hw_watch.parse_row(FULL_ROW_OK, hw_watch.PREFERRED_FIELDS)
        self.assertFalse(hw_watch.throttled(row))

    def test_nonzero_mask_is_throttled(self):
        row = hw_watch.parse_row(FULL_ROW, hw_watch.PREFERRED_FIELDS)
        self.assertTrue(hw_watch.throttled(row))

    def test_missing_field_is_unknown(self):
        self.assertIsNone(hw_watch.throttled({}))


class JudgeTests(unittest.TestCase):
    def row(self, temp, mask="0x0000000000000000", draw=67.23):
        text = FULL_ROW.replace("85", str(temp), 1).replace("0x0000000000000004", mask)
        text = text.replace("67.23", str(draw), 1)
        return hw_watch.parse_row(text, hw_watch.PREFERRED_FIELDS)

    def test_throttled_mask_warns_regardless_of_temperature(self):
        warnings = hw_watch.judge(self.row(70, mask="0x0000000000000004"), [], None, 0.3, 40.0)
        self.assertTrue(any("스로틀" in w for w in warnings))

    def test_high_temperature_without_throttle_bit_still_warns(self):
        warnings = hw_watch.judge(self.row(88), [], None, 0.3, 40.0)
        self.assertTrue(any("87" in w for w in warnings))

    def test_normal_temperature_and_mask_is_quiet(self):
        self.assertEqual([], hw_watch.judge(self.row(77), [], None, 0.3, 40.0))

    def test_a_sudden_power_drop_after_a_steady_high_median_warns(self):
        """9/27 master01 미스터리(80 W 대 → 15 W)를 본뜬 시험."""
        history = [self.row(77, draw=70.0) for _ in range(5)]
        warnings = hw_watch.judge(self.row(77, draw=15.0), history, None, 0.3, 40.0)
        self.assertTrue(any("급락" in w for w in warnings))

    def test_a_low_draw_while_idle_does_not_warn(self):
        """평소 유휴 6 W 대인 장비는 급락 기준(중앙값 40 W 이상)에 안 걸린다."""
        history = [self.row(45, draw=6.0) for _ in range(5)]
        warnings = hw_watch.judge(self.row(45, draw=5.5), history, None, 0.3, 40.0)
        self.assertEqual([], warnings)

    def test_power_limit_far_from_expected_warns(self):
        warnings = hw_watch.judge(self.row(70), [], None, 0.3, 40.0, power_limit_expected_w=60.0,
                                  power_limit_tolerance_w=3.0)  # row 의 power.limit 은 80.00, 기대 60 과 다르다
        self.assertTrue(any("기대값" in w for w in warnings))

    def test_power_limit_matching_expected_is_quiet(self):
        self.assertEqual([], hw_watch.judge(self.row(70), [], None, 0.3, 40.0, power_limit_expected_w=80.0,
                                            power_limit_tolerance_w=3.0))

    def test_power_limit_uses_the_text_fallback_when_the_csv_field_is_missing(self):
        """마클1 9/27 master01: power.limit·enforced.power.limit 필드가 아예 없다(probe 가 뺐다) —
        -q -d POWER 로 미리 잰 값을 대신 판정에 쓴다."""
        row = dict(self.row(70))
        row["power.limit"] = None
        row["enforced.power.limit"] = None
        warnings = hw_watch.judge(row, [], None, 0.3, 40.0, power_limit_expected_w=80.0,
                                  power_limit_tolerance_w=3.0, power_limit_text_fallback_w=15.0)
        self.assertTrue(any("15" in w and "POWER 파싱" in w for w in warnings))

    def test_rtf_below_minimum_warns(self):
        warnings = hw_watch.judge(self.row(70), [], None, 0.3, 40.0, rtf=0.09, rtf_min=0.5)
        self.assertTrue(any("rtf" in w for w in warnings))

    def test_rtf_at_or_above_minimum_is_quiet(self):
        self.assertEqual([], hw_watch.judge(self.row(70), [], None, 0.3, 40.0, rtf=0.9, rtf_min=0.5))

    def test_load_over_twice_the_baseline_warns(self):
        original = hw_watch.boot_check.read_load
        hw_watch.boot_check.read_load = lambda: 20.0
        try:
            warnings = hw_watch.judge(self.row(70), [], 8.4, 0.3, 40.0)
        finally:
            hw_watch.boot_check.read_load = original
        self.assertTrue(any("load" in w for w in warnings))


class PowerLimitTextTests(unittest.TestCase):
    def test_parses_the_watt_value(self):
        text = "    Power Readings\n        Current Power Limit         : 80.00 W\n"
        self.assertEqual(80.0, hw_watch.power_limit_from_text(text))

    def test_missing_line_is_none(self):
        self.assertIsNone(hw_watch.power_limit_from_text("아무것도 없음"))

    def test_effective_prefers_the_csv_field_over_the_fallback(self):
        row = {"enforced.power.limit": 80.0, "power.limit": 80.0}
        self.assertEqual((80.0, "enforced.power.limit"), hw_watch.effective_power_limit(row, 15.0))

    def test_effective_uses_the_fallback_when_both_csv_fields_are_missing(self):
        row = {"enforced.power.limit": None, "power.limit": None}
        self.assertEqual((15.0, "-q -d POWER 파싱"), hw_watch.effective_power_limit(row, 15.0))

    def test_effective_is_none_with_nothing_available(self):
        self.assertEqual((None, None), hw_watch.effective_power_limit({}, None))


class LatestRtfTests(unittest.TestCase):
    def test_reads_the_last_rtf_in_the_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "stage.log"
            path.write_text("[pharmacy_stage] spawn index=0\n"
                            "[pharmacy_stage] stop reason=sigint updates=1 wall_s=1 loop_hz=1 sim_s=1 rtf=0.627\n")
            self.assertEqual(0.627, hw_watch.latest_rtf(str(path)))

    def test_a_round_still_running_has_no_rtf_yet(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "stage.log"
            path.write_text("[pharmacy_stage] spawn index=0\n")
            self.assertIsNone(hw_watch.latest_rtf(str(path)))

    def test_a_missing_file_is_none(self):
        self.assertIsNone(hw_watch.latest_rtf("/no/such/file.log"))


class WatchLoopTests(unittest.TestCase):
    def run_watch(self, rows, **overrides):
        args = hw_watch.argparse.Namespace(
            load_baseline=None, gpu_csv=None, interval=0.0, once=False, count=len(rows), duration=None,
            history=12, power_drop_ratio=0.3, power_drop_min_w=40.0, stale_every=0, web=None,
            max_recorders=1, tmux_prefix="p3v2-", temp_limit=87.0, power_limit_expected=None,
            power_limit_tolerance=3.0, rtf_min=None, stage_log=None)
        for key, value in overrides.items():
            setattr(args, key, value)
        out = io.StringIO()
        runner = fixed_runner(rows)
        sleeps = []
        hw_watch.watch(args, runner=runner, sleep=sleeps.append, clock=lambda: 0.0, out=out)
        return out.getvalue(), sleeps

    def test_quiet_when_every_sample_is_normal(self):
        text, _ = self.run_watch([FULL_ROW_OK, FULL_ROW_OK])
        self.assertNotIn("WARN", text)

    def test_one_warn_line_per_bad_sample(self):
        text, _ = self.run_watch([FULL_ROW_OK, FULL_ROW])
        self.assertEqual(1, text.count("WARN"))
        self.assertIn("스로틀", text)

    def test_writes_a_csv_with_a_header_once(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "gpu.csv"
            self.run_watch([FULL_ROW_OK, FULL_ROW_OK], gpu_csv=str(path))
            with path.open() as handle:
                rows = list(csv.reader(handle))
        self.assertEqual(hw_watch.PREFERRED_FIELDS, rows[0])
        self.assertEqual(3, len(rows))  # header + 2 samples

    def test_appends_to_an_existing_csv_without_a_second_header(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "gpu.csv"
            self.run_watch([FULL_ROW_OK], gpu_csv=str(path))
            self.run_watch([FULL_ROW_OK], gpu_csv=str(path))
            with path.open() as handle:
                rows = list(csv.reader(handle))
        self.assertEqual(1, sum(1 for row in rows if row == hw_watch.PREFERRED_FIELDS))
        self.assertEqual(3, len(rows))

    def test_once_stops_after_a_single_sample(self):
        text, sleeps = self.run_watch([FULL_ROW_OK, FULL_ROW_OK], once=True, count=None)
        self.assertEqual(0, len(sleeps))

    def test_dropped_field_is_announced_once(self):
        def runner(fields, timeout=10):
            if "enforced.power.limit" in fields:
                return False, "", 'Field "enforced.power.limit" is not a valid field to query.'
            row = ", ".join("0" if f != "timestamp" else "t" for f in fields)
            return True, row + "\n", ""

        args = hw_watch.argparse.Namespace(
            load_baseline=None, gpu_csv=None, interval=0.0, once=True, count=None, duration=None,
            history=12, power_drop_ratio=0.3, power_drop_min_w=40.0, stale_every=0, web=None,
            max_recorders=1, tmux_prefix="p3v2-", temp_limit=87.0, power_limit_expected=None,
            power_limit_tolerance=3.0, rtf_min=None, stage_log=None)
        out = io.StringIO()
        hw_watch.watch(args, runner=runner, sleep=lambda s: None, clock=lambda: 0.0, out=out)
        self.assertIn("enforced.power.limit", out.getvalue())

    def test_stale_every_calls_boot_check_stale(self):
        original = hw_watch.boot_check.check_stale
        hw_watch.boot_check.check_stale = lambda args: (False, "관제 창 3개")
        try:
            text, _ = self.run_watch([FULL_ROW_OK, FULL_ROW_OK], stale_every=1)
        finally:
            hw_watch.boot_check.check_stale = original
        self.assertIn("잔류: 관제 창 3개", text)

    def test_rtf_from_stage_log_warns_once_then_stays_quiet(self):
        """stop 줄이 그대로 남아 있는 동안 매 표본 다시 경보하지 않는다 — 값이 바뀔 때만."""
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "stage.log"
            path.write_text("[pharmacy_stage] stop reason=sigint rtf=0.090\n")
            text, _ = self.run_watch([FULL_ROW_OK, FULL_ROW_OK, FULL_ROW_OK],
                                     stage_log=str(path), rtf_min=0.5)
        self.assertEqual(1, text.count("rtf"))

    def test_power_limit_fallback_is_probed_once_at_startup_when_the_csv_field_is_missing(self):
        calls = []

        def runner(fields, timeout=10):
            if "power.limit" in fields:
                return False, "", 'Field "power.limit" is not a valid field to query.'
            if "enforced.power.limit" in fields:
                return False, "", 'Field "enforced.power.limit" is not a valid field to query.'
            row = ", ".join("0" if f != "timestamp" else "t" for f in fields)
            return True, row + "\n", ""

        def power_query():
            calls.append(1)
            return True, "Current Power Limit         : 80.00 W\n", ""

        args = hw_watch.argparse.Namespace(
            load_baseline=None, gpu_csv=None, interval=0.0, once=True, count=None, duration=None,
            history=12, power_drop_ratio=0.3, power_drop_min_w=40.0, stale_every=0, web=None,
            max_recorders=1, tmux_prefix="p3v2-", temp_limit=87.0, power_limit_expected=80.0,
            power_limit_tolerance=3.0, rtf_min=None, stage_log=None)
        hw_watch.watch(args, runner=runner, sleep=lambda s: None, clock=lambda: 0.0, out=io.StringIO(),
                       power_query=power_query)
        self.assertEqual(1, len(calls))


if __name__ == "__main__":
    unittest.main()
