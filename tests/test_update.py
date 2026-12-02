import io
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

from .helpers import ccbar


def fake_source(version, body="print('hi')\n"):
    return f'__version__ = "{version}"\n{body}'


class Update(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="ccbar-update-")
        self.path = os.path.join(self.dir, "ccbar.py")
        with open(self.path, "w") as f:
            f.write("old")
        os.chmod(self.path, 0o755)
        self.addCleanup(shutil.rmtree, self.dir)

    def run_update(self, remote, *args, current="1.1.0"):
        fetch = mock.Mock(return_value=remote)
        with mock.patch.multiple(ccbar, SELF=self.path, fetch_source=fetch, __version__=current), \
                redirect_stdout(io.StringIO()) as out:
            ccbar.cmd_update(list(args))
        with open(self.path) as f:
            return out.getvalue(), f.read(), fetch

    @unittest.skipIf(os.name == "nt", "no execute bits on Windows")
    def test_updates_in_place_and_keeps_the_mode(self):
        out, content, fetch = self.run_update(fake_source("1.2.0"))
        fetch.assert_called_once_with("main")
        self.assertIn("1.1.0 → 1.2.0", out)
        self.assertEqual(content, fake_source("1.2.0"))
        self.assertEqual(os.stat(self.path).st_mode & 0o777, 0o755)

    def test_up_to_date(self):
        out, content, _ = self.run_update(fake_source("1.1.0"))
        self.assertIn("up to date", out)
        self.assertEqual(content, "old")

    def test_never_downgrades_from_main(self):
        out, content, _ = self.run_update(fake_source("1.0.0"))
        self.assertIn("up to date", out)
        self.assertEqual(content, "old")

    def test_check_only_reports(self):
        out, content, _ = self.run_update(fake_source("2.0.0"), "--check")
        self.assertIn("1.1.0 → 2.0.0", out)
        self.assertEqual(content, "old")

    def test_ref_installs_that_version_even_older(self):
        for args in (["--ref", "v1.0.0"], ["--ref=v1.0.0"]):
            with self.subTest(args=args):
                out, content, fetch = self.run_update(fake_source("1.0.0"), *args)
                fetch.assert_called_once_with("v1.0.0")
                self.assertEqual(content, fake_source("1.0.0"))

    def test_rejects_bad_downloads(self):
        for remote in ("<html>404</html>", fake_source("9.0.0", body="def broken(:\n")):
            with self.subTest(remote=remote[:20]), self.assertRaises(ValueError):
                self.run_update(remote)
        with open(self.path) as f:
            self.assertEqual(f.read(), "old")

    def test_refuses_a_git_checkout(self):
        os.mkdir(os.path.join(self.dir, ".git"))
        with self.assertRaises(ValueError):
            self.run_update(fake_source("9.0.0"))
        out, content, _ = self.run_update(fake_source("9.0.0"), "--force")
        self.assertEqual(content, fake_source("9.0.0"))

    def test_versions(self):
        self.assertLess(ccbar.parse_version("1.9.0"), ccbar.parse_version("1.10.0"))
        self.assertEqual(ccbar.parse_version("v2.0.1-rc1"), (2, 0, 1))


if __name__ == "__main__":
    unittest.main()
