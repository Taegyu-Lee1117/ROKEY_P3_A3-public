import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path

CHECKER = Path(__file__).resolve().parents[1] / 'tools/check_repository.py'
spec = importlib.util.spec_from_file_location('repository', CHECKER)
repository = importlib.util.module_from_spec(spec)
spec.loader.exec_module(repository)


class RepositoryTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        for area in repository.IGNORED_AREAS:
            (self.root / area).mkdir()
            (self.root / area / 'COLCON_IGNORE').touch()

    def test_valid_local_link_and_code_example(self):
        (self.root / 'docs/README.md').write_text('hello')
        text = '[docs](docs/README.md)\n```text\n[example](absent.md)\n```\n'
        self.assertEqual([], repository.local_link_errors(self.root, 'README.md', text))

    def test_missing_and_escaping_links_fail(self):
        errors = repository.local_link_errors(self.root, 'README.md', '[x](missing.md) [x](../outside)')
        self.assertEqual(2, len(errors))

    def test_reference_link_checked(self):
        self.assertEqual(1, len(repository.local_link_errors(self.root, 'README.md', '[x]: missing.md')))

    def test_prose_tilde_fails_and_code_or_escape_passes(self):
        # A range written with a tilde silently strikes through everything up to the next tilde.
        self.assertEqual(1, len(repository.tilde_errors('docs/a.md', '기간은 D1~D10 이다.\n')))
        safe = '`D1~D10` 과 [경로](docs/~a.md) 와 \\~ 와\n```text\nrm ~/.ros/x\n```\n'
        self.assertEqual([], repository.tilde_errors('docs/a.md', safe))

    def test_tilde_error_reports_every_offending_line(self):
        errors = repository.tilde_errors('docs/a.md', 'D1~D10\nok\n1~2일\n')
        located = [':'.join(error.split(':', 2)[:2]) for error in errors]
        self.assertEqual(['docs/a.md:1', 'docs/a.md:3'], located)

    def test_raw_log_and_copied_package_fail(self):
        (self.root / 'inbox/capture.mcap').write_bytes(b'fake')
        (self.root / 'inbox/package.xml').write_text('<package/>')
        errors = repository.check(self.root)
        self.assertTrue(any('outside Git' in error for error in errors))
        self.assertTrue(any('under src/' in error for error in errors))

    def test_missing_colcon_boundary_fails(self):
        (self.root / 'inbox/COLCON_IGNORE').unlink()
        self.assertTrue(any('inbox/COLCON_IGNORE' in error for error in repository.check(self.root)))

    def test_nonstandard_markdown_name_fails(self):
        (self.root / 'docs/final_2.md').write_text('draft')
        self.assertTrue(any('kebab-case' in error for error in repository.check(self.root)))

    def test_symlink_fails(self):
        (self.root / 'docs/alias.md').symlink_to(self.root / 'docs/COLCON_IGNORE')
        self.assertTrue(any('symlink' in error for error in repository.check(self.root)))


if __name__ == '__main__':
    unittest.main()
