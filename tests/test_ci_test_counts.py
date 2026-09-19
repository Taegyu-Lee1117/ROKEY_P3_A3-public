"""tools/ci_test_counts.py: a package with test files and no executed test fails the colcon job. Fake results only."""

import contextlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'tools/ci_test_counts.py'
spec = importlib.util.spec_from_file_location('ci_test_counts', SCRIPT)
counts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(counts)

SUITE = '<testsuite name="pytest" tests="{t}" skipped="{s}" failures="0" errors="0"></testsuite>'


def package(root, name, test_files=(), result=None, wrap=False):
    src = root / 'src' / name
    (src / 'test').mkdir(parents=True)
    (src / 'package.xml').write_text('<package/>')
    for f in test_files:
        (src / 'test' / f).parent.mkdir(parents=True, exist_ok=True)
        (src / 'test' / f).write_text('')
    if result is not None:
        (root / 'build' / name).mkdir(parents=True)
        xml = SUITE.format(t=result[0], s=result[1])
        (root / 'build' / name / 'pytest.xml').write_text(f'<testsuites>{xml}</testsuites>' if wrap else xml)


def run(root):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        code = counts.main(['--src', str(root / 'src'), '--build', str(root / 'build')])
    return code, out.getvalue()


class CiTestCountsTests(unittest.TestCase):
    def test_normal_packages_pass_and_print_one_line_each(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package(root, 'pkg_a', ['test_a.py'], (12, 0))
            package(root, 'pkg_b', ['sub/test_b.py'], (3, 0), wrap=True)
            package(root, 'pkg_msgs')
            code, out = run(root)
        self.assertEqual(0, code)
        self.assertIn('pkg_a: test_files=1 tests=12 skipped=0 failures=0 errors=0 executed=12 ok', out)
        self.assertIn('pkg_b: test_files=1 tests=3 skipped=0 failures=0 errors=0 executed=3 ok', out)
        self.assertIn('pkg_msgs: no python tests', out)

    def test_everything_skipped_fails(self):
        # 9/20 #258: "collected 0 items / 1 skipped" — module-level importorskip skipped the whole package
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package(root, 'nav', ['test_fleet.py'], (1, 1))
            package(root, 'ok', ['test_x.py'], (5, 0))
            code, out = run(root)
        self.assertEqual(1, code)
        self.assertIn('nav: test_files=1 tests=1 skipped=1 failures=0 errors=0 executed=0 FAIL no test executed', out)

    def test_zero_collected_or_missing_result_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package(root, 'empty', ['test_a.py'], (0, 0))
            package(root, 'lost', ['test_b.py'])
            code, out = run(root)
        self.assertEqual(1, code)
        self.assertIn('empty: test_files=1 tests=0 skipped=0 failures=0 errors=0 executed=0 FAIL', out)
        self.assertIn('lost: test_files=1 FAIL no ', out)

    def test_no_packages_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'src').mkdir()
            self.assertEqual(1, run(Path(tmp))[0])

    def test_skips_must_match_the_allowance(self):
        allowed = counts.ALLOWED_SKIPS['rokey_p3_orchestrator'][0]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package(root, 'rokey_p3_orchestrator', ['test_o.py'], (235, allowed))
            package(root, 'rokey_p3_navigation', ['test_n.py'], (162, 0))
            self.assertEqual(0, run(root)[0])
        cases = (('rokey_p3_navigation', 1, 'skipped 1 > allowed 0'),
                 ('rokey_p3_orchestrator', allowed + 1, f'skipped {allowed + 1} > allowed {allowed}'),
                 ('rokey_p3_orchestrator', allowed - 1, f'skipped {allowed - 1} < allowed {allowed}: lower'))
        for name, skipped, text in cases:
            with self.subTest(name=name, skipped=skipped), tempfile.TemporaryDirectory() as tmp:
                package(Path(tmp), name, ['test_x.py'], (50, skipped))
                code, out = run(Path(tmp))
                self.assertEqual(1, code)
                self.assertIn(text, out)

    def test_every_allowance_has_a_reason(self):
        for name, (allowed, reason) in counts.ALLOWED_SKIPS.items():
            self.assertTrue(name.startswith('rokey_p3_') and allowed > 0 and reason, name)

    def test_ci_runs_it_after_colcon_test(self):
        ci = (Path(__file__).resolve().parents[1] / '.github/workflows/ci.yml').read_text()
        job = ci[ci.index('name: colcon test'):ci.index('  gate:')]
        self.assertLess(job.index('colcon test-result --verbose'), job.index('python3 tools/ci_test_counts.py'))


if __name__ == '__main__':
    unittest.main()
