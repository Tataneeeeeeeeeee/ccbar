"""Render speed: the launcher that lets Python cache ccbar's compiled code, and a time budget."""
import importlib.util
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

from .helpers import IMPORT_DIR, ROOT, bundle_only, ccbar, isolated, plain, render

spec = importlib.util.spec_from_file_location("ccbar_render_time", os.path.join(ROOT, "tools", "render_time.py"))
render_time = importlib.util.module_from_spec(spec)
spec.loader.exec_module(render_time)

ALL = {"lines": [ccbar.make_line([{"type": t} for t in ccbar.MODULES if t not in ("cmd", "newline")])]}


@bundle_only  # a copy of ccbar.py and its launcher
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


@bundle_only  # a copy of ccbar.py, run as a script
class Migration(unittest.TestCase):
    """An install from before the launcher moves onto it at its first render, run as a script."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.copy = os.path.realpath(os.path.join(self.dir, "ccbar.py"))
        shutil.copy(os.path.join(ROOT, "ccbar.py"), self.copy)
        self.settings = os.path.join(self.dir, "claude", "settings.json")
        self.env = dict(os.environ, CCBAR_HOME=os.path.join(self.dir, "home"),
                        CLAUDE_CONFIG_DIR=os.path.dirname(self.settings))

    def render(self, command):
        ccbar.write_json(self.settings, {"model": "opus", "statusLine": {"type": "command", "command": command}})
        r = subprocess.run([sys.executable, self.copy, "render"], input='{"model": {"display_name": "Opus 5.5"}}',
                           text=True, capture_output=True, env=self.env)
        self.assertIn("Opus 5.5", r.stdout, r.stderr)
        with open(self.settings, encoding="utf-8") as f:
            return json.load(f)

    @unittest.skipIf(os.name == "nt", "POSIX command")
    def test_moves_once(self):
        settings = self.render(f"python3 {self.copy} render")
        self.assertTrue(ccbar.same_file(settings["statusLine"]["command"].split()[1],
                                        os.path.join(self.dir, "ccbar_run.py")), settings)
        self.assertEqual(settings["model"], "opus")  # the rest is kept
        self.assertTrue(os.path.exists(os.path.join(self.dir, "ccbar_run.py")))

    def test_other_commands_are_left_alone(self):
        for command in ("sh ~/bin/my-ccbar-wrapper.sh", f"python3 {os.path.join(self.dir, 'other', 'ccbar.py')} render",
                        "echo not ours"):
            with self.subTest(command):
                self.assertEqual(self.render(command)["statusLine"]["command"], command)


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

    def test_every_preset_renders_quickly(self):
        """The built-in presets and the gallery's, with sample data, best of 3: each in a fraction of a millisecond
        on a laptop; the budget leaves slow CI machines room and still catches a network call or a command."""
        layouts = {name: ccbar.read_preset(name) for name, kind in ccbar.list_presets() if kind == "built-in"}
        folder = os.path.join(ROOT, "presets")
        for file in sorted(os.listdir(folder)):
            if file.endswith(".json") and file != "index.json":
                with open(os.path.join(folder, file), encoding="utf-8") as f:
                    layouts["gallery/" + file[:-5]] = json.load(f)
        self.assertGreaterEqual(len(layouts), 8)
        for name, layout in layouts.items():
            cfg = ccbar.apply_layout(ccbar.load_config(), ccbar.without_commands(layout))
            render(cfg, 120)  # warm, like the next refreshes
            best = min(self._time(cfg) for _ in range(3))
            with self.subTest(name):
                self.assertLess(best, 0.05, f"{name}: {best * 1000:.1f} ms")

    def test_rarely_needed_modules_wait(self):
        code = "import sys; sys.path.insert(0, sys.argv[1]); import ccbar; print(sorted(set(sys.argv[2:]) & set(sys.modules)))"
        r = subprocess.run([sys.executable, "-c", code, IMPORT_DIR, "base64", "hashlib"], capture_output=True, text=True)
        self.assertEqual(r.stdout.strip(), "[]", r.stderr)

    def _time(self, cfg=ALL):
        t = time.perf_counter()
        render(cfg, 120)
        return time.perf_counter() - t


class ColdRender(unittest.TestCase):
    """Claude Code starts a new process at each refresh: the built-in presets rendered as its command does, timed
    against Python's own start in the same conditions (tools/render_time.py, which CI also runs)."""

    @classmethod
    def setUpClass(cls):
        cls.result = render_time.measure(IMPORT_DIR, runs=5)

    def test_within_the_budget(self):
        """At most 4 Python starts and 100 ms: generous, so that a busy machine does not fail it, but a render
        that runs a command or compiles ccbar again (5 to 10 times slower) does."""
        limit = render_time.budget(self.result["python"])
        for name, took in self.result["presets"].items():
            with self.subTest(name):
                self.assertLess(took, limit, render_time.problems(self.result))

    def test_loads_only_what_it_needs(self):
        """No git repository and no cmd element: no subprocess, and none of what only commands and the editor
        use (LAZY in tools/bundle.py, NEVER in tools/render_time.py)."""
        for name, mods in self.result["loaded"].items():
            with self.subTest(name):
                self.assertFalse(render_time.NEVER & {m.split(".")[0] for m in mods}, mods)
                line = plain(self.result["lines"][name]).strip()
                self.assertTrue(line and not line.startswith("ccbar:"), line)  # it did render

    def test_the_checks_fail(self):
        """problems() says when a render is slow or loads what it should not."""
        result = {"python": 0.02, "presets": {"default": 0.5, "framed": 0.03},
                  "loaded": {"default": ["json"], "framed": ["json", "subprocess", "urllib.request"]}}
        found = render_time.problems(result)
        self.assertEqual(len(found), 2, found)
        self.assertIn("default: 500 ms, past the budget of 180 ms", found[0])
        self.assertIn("framed: the render loads subprocess, urllib", found[1])


if __name__ == "__main__":
    unittest.main()
