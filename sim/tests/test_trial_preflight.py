"""Reject stale/incomplete readiness and stopped clocks before motion requests."""
import copy
import sys
import subprocess
import tempfile
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'standalone'))
from p3sim.trial_preflight import cache_ready, clock_problem, geometry_key  # noqa: E402


def inventory():
    return {'v': 1, 'scene': 'v2', 'source': 'test', 'items': {}, 'rail': {}, 'targets': {}, 'obstacles': [],
            'cells': [{'cell': str(i), 'type': 'cylinder', 'item': 'drug-amox', 'present': True,
                       'shelf': str(i), 'pose': [i, 0, 0]} for i in range(3)]}


def marker(solved=3, total=3, bad='{}', stamp=100.):
    return f'[INFO] [{stamp:.6f}] [m0609_arm]: v2 계획 캐시: {solved}/{total}칸 풀림, 전체 1 s, 못 푼 칸 {bad}'


class TrialPreflightTests(unittest.TestCase):
    def test_motion_cli_rejects_missing_launch_identity_before_ros(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)/'must-not-be-created'
            script = Path(__file__).resolve().parents[1]/'standalone/run_workcell_refill_trials.py'
            result = subprocess.run([sys.executable, str(script), '--output', str(output)],
                                    capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 2)
            self.assertIn('motion trials require', result.stderr)
            self.assertFalse(output.exists())

    def test_current_complete_summary_is_required(self):
        self.assertTrue(cache_ready(marker(), 99., inventory()))
        for log in ['', 'v2 계획 캐시:', marker(stamp=98.), marker(total=2),
                    marker()+ '\n계획 캐시를 비우고 다시 푼다.',
                    marker()+ '\nscene v2 레일 고르기: v2_rail_select=preferred_first']:
            with self.subTest(log=log):
                self.assertFalse(cache_ready(log, 99., inventory()))

    def test_three_feasible_present_shelves_are_required(self):
        self.assertFalse(cache_ready(marker(2, 3, "{'0': 'no plan'}"), 99., inventory()))
        data = inventory()
        data['cells'][0]['present'] = False
        self.assertFalse(cache_ready(marker(), 99., data))
        data = inventory()
        data['cells'][0]['shelf'] = '1'
        self.assertFalse(cache_ready(marker(), 99., data))

    def test_geometry_changes_invalidate_but_presence_does_not(self):
        original = inventory()
        changed = copy.deepcopy(original)
        changed['cells'][0]['present'] = False
        self.assertEqual(geometry_key(original), geometry_key(changed))
        changed['cells'][0]['pose'][0] = 10
        self.assertNotEqual(geometry_key(original), geometry_key(changed))

    def test_clock_must_advance_recently_and_never_reverse(self):
        self.assertIsNone(clock_problem([1., 2.], 1, 5., 4.9))
        for samples, count, updated in [([1., 1.], 1, 5.), ([2., 1.], 1, 5.),
                                       ([1., 2.], 2, 5.), ([1., 2.], 1, 3.)]:
            self.assertIsNotNone(clock_problem(samples, count, 5., updated))


if __name__ == '__main__':
    unittest.main()
