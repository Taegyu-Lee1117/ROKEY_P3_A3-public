import importlib.util
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'tools/ci_changed_paths.py'
spec = importlib.util.spec_from_file_location('ci_changed_paths', SCRIPT)
paths = importlib.util.module_from_spec(spec)
spec.loader.exec_module(paths)

# ci.yml 에서 이 스크립트로 옮기기 전의 grep 식. 새 판정이 옛 판정과 다른 곳은 web/·tests/ 뿐이어야 한다.
OLD = (r'(^|/)[^/]*\.md$|^docs/|^inbox/|^sim/'
       r'|^\.github/ISSUE_TEMPLATE/|^\.github/pull_request_template\.md$|^\.github/CODEOWNERS$')


def old_needs_colcon(changed):
    import re
    return any(not re.search(OLD, path) for path in changed if path)


class CiChangedPathsTests(unittest.TestCase):
    def test_web_and_tests_only_skip_colcon(self):
        self.assertFalse(paths.needs_colcon(['web/frontend/js/main.js', 'web/frontend/css/app.css',
                                             'web/backend/app.py', 'web/backend/requirements.txt',
                                             'web/COLCON_IGNORE']))
        self.assertFalse(paths.needs_colcon(['tests/test_repository.py', 'tests/fixtures/runs/a/events.jsonl']))

    def test_docs_and_templates_still_skip(self):
        self.assertFalse(paths.needs_colcon(['docs/x.md', 'inbox/a.txt', 'sim/standalone/pharmacy_stage.py',
                                             'src/rokey_p3_bringup/README.md', '.github/CODEOWNERS',
                                             '.github/pull_request_template.md', '.github/ISSUE_TEMPLATE/bug.yml']))

    def test_paths_read_by_colcon_tests_still_run(self):
        # test_reset_barrier_loop 가 tools/aggregate_runs.py·experiments/protocols 를, 집계기가 schemas/ 를 읽는다.
        for changed in (['tools/aggregate_runs.py'], ['experiments/protocols/pharmacy-lap-pilot-v1.json'],
                        ['schemas/run.schema.json'], ['src/rokey_p3_bringup/setup.py'], ['.github/workflows/ci.yml'],
                        ['ruff.toml'], ['config/local/x.yaml'], ['evidence/runs/a.json']):
            self.assertTrue(paths.needs_colcon(changed), changed)

    def test_one_colcon_path_among_many_runs(self):
        self.assertTrue(paths.needs_colcon(['web/frontend/index.html', 'docs/a.md', 'src/rokey_p3_bringup/x.py']))

    def test_empty_change_list_skips_like_before(self):
        self.assertFalse(paths.needs_colcon([]))
        self.assertFalse(paths.needs_colcon(['', '  ']))
        self.assertEqual(old_needs_colcon([]), paths.needs_colcon([]))

    def test_same_as_the_old_grep_outside_web_and_tests(self):
        sample = ['README.md', 'docs/a/b.md', 'inbox/x.png', 'sim/tests/t.py', 'src/a/b.py', 'src/a/README.md',
                  'tools/check_repository.py', 'experiments/p.json', 'schemas/s.json', '.github/workflows/ci.yml',
                  '.github/CODEOWNERS', '.github/ISSUE_TEMPLATE/task.yml', '.github/pull_request_template.md',
                  'config/README.md', 'config/x.yaml', 'ruff.toml', 'AGENTS.md', 'evidence/runs/r.json',
                  'docsx/a.py', 'simulator/a.py', 'webapp/a.js', 'testsuite/a.py']
        for path in sample:
            self.assertEqual(old_needs_colcon([path]), paths.needs_colcon([path]), path)
        for path in ('web/a.js', 'tests/a.py'):
            self.assertTrue(old_needs_colcon([path]))
            self.assertFalse(paths.needs_colcon([path]))

    def test_command_line(self):
        run = subprocess.run([sys.executable, str(SCRIPT)], input='web/a.js\ntests/b.py\n', capture_output=True,
                             text=True, check=True)
        self.assertEqual('ros=false\n', run.stdout)
        run = subprocess.run([sys.executable, str(SCRIPT)], input='web/a.js\nsrc/b.py\n', capture_output=True,
                             text=True, check=True)
        self.assertEqual('ros=true\n', run.stdout)
