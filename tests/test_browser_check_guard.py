"""CI must fail, not skip silently, when the browser checks cannot run."""
from pathlib import Path
import sys
import unittest
from unittest import mock

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import check_browser  # noqa: E402


class BrowserCheckGuardTests(unittest.TestCase):
    def check(self, env):
        with mock.patch.dict('os.environ', env, clear=True), mock.patch.object(check_browser.shutil, 'which', return_value=None):
            return check_browser.check_browser(ROOT)

    def test_missing_browser_is_an_error_only_when_required(self):
        self.assertEqual(self.check({}), [])
        self.assertTrue(self.check({'REQUIRE_BROWSER_CHECKS': '1'}))

    def test_ci_requires_and_installs_the_checks(self):
        workflow = (ROOT / '.github/workflows/build.yml').read_text(encoding='utf8')
        self.assertIn('websocket-client==', workflow)
        self.assertIn("REQUIRE_BROWSER_CHECKS: '1'", workflow)


if __name__ == '__main__':
    unittest.main()
