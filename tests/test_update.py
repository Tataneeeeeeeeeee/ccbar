import io
import json
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

from .helpers import ROOT, ccbar, isolated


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
        with isolated(), mock.patch.multiple(ccbar, SELF=self.path, fetch_source=fetch, __version__=current), \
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

    @unittest.skipIf(os.name == "nt", "the command quotes Windows paths")
    def test_the_new_copy_writes_the_command(self):
        """An update from a copy that Claude Code runs directly moves it onto the launcher."""
        with open(os.path.join(ROOT, "ccbar.py"), encoding="utf-8") as f:
            new = f.read().replace(f'__version__ = "{ccbar.__version__}"', '__version__ = "99.0.0"', 1)
        with isolated():
            settings = ccbar.SETTINGS
            ccbar.write_json(settings, {"statusLine": {"type": "command", "command": f"python3 {self.path} render"}})
            env = {"CLAUDE_CONFIG_DIR": os.path.dirname(settings), "CCBAR_HOME": ccbar.CONF_DIR}
            with mock.patch.dict(os.environ, env), mock.patch.multiple(ccbar, SELF=self.path, WINDOWS=False), \
                    mock.patch.object(ccbar, "fetch_source", return_value=new), redirect_stdout(io.StringIO()):
                ccbar.cmd_update([])
            with open(settings, encoding="utf-8") as f:
                command = json.load(f)["statusLine"]["command"]
        self.assertTrue(ccbar.same_file(command.split()[1], os.path.join(self.dir, "ccbar_run.py")), command)
        self.assertTrue(os.path.exists(os.path.join(self.dir, "ccbar_run.py")))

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
