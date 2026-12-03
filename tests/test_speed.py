"""Render speed: the launcher that lets Python cache ccbar's compiled code, and a time budget."""
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

from .helpers import ROOT, ccbar, isolated, render

ALL = {"lines": [ccbar.make_line([{"type": t} for t in ccbar.MODULES if t not in ("cmd", "newline")])]}


class Launcher(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.copy = os.path.realpath(os.path.join(self.dir, "ccbar.py"))  # as SELF is (/var is /private/var on macOS)
        shutil.copy(os.path.join(ROOT, "ccbar.py"), self.copy)

    def test_written_once_next_to_the_copy(self):
        with mock.patch.object(ccbar, "SELF", self.copy):
            path = ccbar.launcher()
            self.assertEqual(path, os.path.join(os.path.dirname(self.copy), "ccbar_run.py"))
            mtime = os.stat(path).st_mtime_ns
            self.assertEqual(ccbar.launcher(), path)
            self.assertEqual(os.stat(path).st_mtime_ns, mtime)  # not rewritten
            with mock.patch.object(ccbar, "WINDOWS", False), mock.patch.object(ccbar, "managed_by", return_value=None):
                self.assertEqual(ccbar.statusline_command(), f"python3 {shlex.quote(path)} render")

    @unittest.skipIf(os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0), "permissions")
    def test_a_folder_it_cannot_write(self):
        os.chmod(self.dir, 0o555)
        self.addCleanup(os.chmod, self.dir, 0o755)
        with mock.patch.object(ccbar, "SELF", self.copy):
            self.assertIsNone(ccbar.launcher())
            with mock.patch.object(ccbar, "WINDOWS", False), mock.patch.object(ccbar, "managed_by", return_value=None):
                self.assertEqual(ccbar.statusline_command(), f"python3 {shlex.quote(self.copy)} render")  # the slow way still works

    def test_it_renders_from_cached_code(self):
        with mock.patch.object(ccbar, "SELF", self.copy):
            path = ccbar.launcher()
        env = dict(os.environ, CCBAR_DOCTOR="1", CCBAR_HOME=os.path.join(self.dir, "home"),  # nothing kept
                   CLAUDE_CONFIG_DIR=os.path.join(self.dir, "claude"))
        data = json.dumps({"model": {"display_name": "Opus 5.5"}})
        for _ in range(2):
            r = subprocess.run([sys.executable, path, "render"], input=data, text=True, capture_output=True, env=env)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("Opus 5.5", r.stdout)
        cached = os.listdir(os.path.join(self.dir, "__pycache__"))
        self.assertTrue(any(f.startswith("ccbar.") for f in cached), cached)


class Doctor(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.copy = os.path.realpath(os.path.join(self.dir, "ccbar.py"))
        shutil.copy(os.path.join(ROOT, "ccbar.py"), self.copy)
        patcher = mock.patch.object(ccbar, "SELF", self.copy)
        patcher.start()
        self.addCleanup(patcher.stop)

    def checks(self, command):
        with isolated():
            ccbar.write_json(ccbar.SETTINGS, {"statusLine": {"type": "command", "command": command}})
            with mock.patch.object(ccbar, "managed_by", return_value=None):
                return ccbar.doctor_checks(os.getcwd())

    def test_slow_way_is_reported(self):
        warns = [t for level, t, _h in self.checks(f'python3 "{self.copy}" render') if level == "warn"]
        self.assertIn("Claude Code runs ccbar.py directly: Python compiles it at every render", warns)

    def test_the_launcher_is_this_copy(self):
        path = ccbar.launcher()
        checks = self.checks(f'python3 "{path}" render')
        self.assertFalse([t for _l, t, _h in checks if "another copy" in t or "directly" in t], checks)


class Budget(unittest.TestCase):
    def test_every_element_renders_quickly(self):
        """All elements with sample data, the time of one render, best of 5: well under what Claude Code
        allows, so a slow change shows here before it shows in the status line."""
        render(ALL, 120)
        best = min(self._time() for _ in range(5))
        self.assertLess(best, 0.05, f"{best * 1000:.0f} ms")

    def test_rarely_needed_modules_wait(self):
        code = "import sys; sys.path.insert(0, sys.argv[1]); import ccbar; print(sorted(set(sys.argv[2:]) & set(sys.modules)))"
        r = subprocess.run([sys.executable, "-c", code, ROOT, "base64", "hashlib"], capture_output=True, text=True)
        self.assertEqual(r.stdout.strip(), "[]", r.stderr)

    def _time(self):
        t = time.perf_counter()
        render(ALL, 120)
        return time.perf_counter() - t


if __name__ == "__main__":
    unittest.main()
