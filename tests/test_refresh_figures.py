"""The weekly figure refresh treats each figure on its own: one failure never blocks the others."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import refresh_figures as rf  # noqa: E402

OLD, NEW = 'a' * 40, 'b' * 40


class RefreshTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.sources = self.root / 'figure_sources.yml'
        blocks = []
        for key, repo in (('damage_sphere', 'o/good'), ('sharcp_figure', 'o/gone'), ('seancp_sphere', 'o/broken'), ('multifat_comparison', 'o/good')):
            (self.root / f'{key}.json').write_text('old')
            blocks.append(f'{key}:\n  repository: {repo}\n  commit: {OLD}\n  data: /{key}.json\n')
        self.sources.write_text(''.join(blocks))
        self.summary = self.root / 'summary.md'

    def fake_run(self, cmd, **kw):
        cmd = list(map(str, cmd))
        if 'ls-remote' in cmd:
            if cmd[2].endswith('o/gone'):
                raise subprocess.CalledProcessError(128, cmd)
            return mock.Mock(stdout=f'{NEW}\tHEAD\n')
        for key, recipe in rf.RECIPES.items():
            if recipe['generator'][0] in cmd:
                # A generator that crashes may already have overwritten its data file.
                (self.root / f'{key}.json').write_text('new')
                if key == 'seancp_sphere':
                    raise subprocess.CalledProcessError(1, cmd)
        return mock.Mock(stdout='')

    def refresh(self, *args):
        with mock.patch.multiple(rf, ROOT=self.root, SOURCES=self.sources, run=self.fake_run), \
                mock.patch.object(sys, 'argv', ['refresh_figures.py', '--summary', str(self.summary), *args]):
            return rf.main()

    def test_failures_are_isolated_and_reported(self):
        self.assertEqual(self.refresh(), rf.PARTIAL_FAILURE)
        with mock.patch.object(rf, 'SOURCES', self.sources):
            pins = {key: entry['commit'] for key, entry in rf.read_sources().items()}
        data = {key: (self.root / f'{key}.json').read_text() for key in pins}
        for key in ('damage_sphere', 'multifat_comparison'):
            self.assertEqual((pins[key], data[key]), (NEW, 'new'), key)
        for key in ('sharcp_figure', 'seancp_sphere'):
            self.assertEqual((pins[key], data[key]), (OLD, 'old'), key)
        report = self.summary.read_text()
        self.assertIn('source unreachable', report)
        self.assertIn('generation failed', report)

    def test_success_returns_zero(self):
        self.assertEqual(self.refresh('--only', 'damage_sphere'), 0)

    def test_workflow_opens_the_pr_before_reporting_a_partial_failure(self):
        workflow = (ROOT / '.github/workflows/refresh-figures.yml').read_text(encoding='utf8')
        self.assertIn(f'-ne {rf.PARTIAL_FAILURE} ]', workflow)
        self.assertLess(workflow.index('Open or update the refresh PR'), workflow.index('Report figures that could not be refreshed'))


if __name__ == '__main__':
    unittest.main()
