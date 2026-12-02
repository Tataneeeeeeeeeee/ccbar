"""ccbar doctor: each problem it knows is found, and a working setup passes."""
import io
import json
import os
import unittest
from contextlib import redirect_stdout
from unittest import mock

from .helpers import ccbar, isolated


def titles(checks, level):
    return [t for lvl, t, _h in checks if lvl == level]


class Doctor(unittest.TestCase):
    def setUp(self):
        cm = isolated()
        self.tmp = cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)
        self.folder = os.path.join(self.tmp, "work")
        os.makedirs(self.folder)

    def install(self, **settings):
        ccbar.install(ccbar.load_config())
        if settings:
            current = ccbar.read_settings()
            current.update(settings)
            ccbar.write_json(ccbar.SETTINGS, current)

    def checks(self):
        return ccbar.doctor_checks(self.folder)

    def test_not_installed(self):
        self.assertIn("ccbar is not installed in Claude Code", titles(self.checks(), "fail"))

    def test_a_working_setup(self):
        self.install()
        with open(ccbar.LAST_INPUT, "w") as f:
            json.dump({"version": "2.1.334"}, f)
        os.utime(ccbar.LAST_INPUT, (1_700_000_000, 1_700_000_000))
        # the command renders with this config folder, as Claude Code's would
        with mock.patch.dict(os.environ, {"CCBAR_HOME": ccbar.CONF_DIR}):
            checks = self.checks()
        self.assertEqual(titles(checks, "fail"), [])
        ok = " ".join(titles(checks, "ok"))
        self.assertIn("installed in", ok)
        self.assertIn("the command works", ok)
        self.assertIn("last call from Claude Code", ok)
        with open(ccbar.LAST_INPUT) as f:  # running the command did not replace Claude Code's last input
            self.assertEqual(json.load(f), {"version": "2.1.334"})
        self.assertEqual(os.path.getmtime(ccbar.LAST_INPUT), 1_700_000_000)
        self.assertFalse(os.path.exists(ccbar.LAST_COLUMNS))

    def test_never_called(self):
        self.install()
        self.assertIn("Claude Code has not run ccbar yet", titles(self.checks(), "warn"))

    def test_another_status_line(self):
        ccbar.write_json(ccbar.SETTINGS, {"statusLine": {"type": "command", "command": "starship statusline"}})
        self.assertIn("Claude Code runs another status line", titles(self.checks(), "fail"))

    def test_missing_script(self):
        ccbar.write_json(ccbar.SETTINGS, {"statusLine": {"type": "command",
                                                         "command": "python3 /nowhere/ccbar.py render"}})
        fails = titles(self.checks(), "fail")
        self.assertTrue(any("missing file: /nowhere/ccbar.py" in t for t in fails), fails)

    def test_broken_settings(self):
        os.makedirs(os.path.dirname(ccbar.SETTINGS), exist_ok=True)
        with open(ccbar.SETTINGS, "w") as f:
            f.write("{oops")
        self.assertTrue(any("is not valid JSON" in t for t in titles(self.checks(), "fail")))

    def test_hooks_disabled(self):
        self.install(disableAllHooks=True)
        self.assertTrue(any("disableAllHooks" in t for t in titles(self.checks(), "fail")))

    @unittest.skipIf(os.name == "nt", "a POSIX shell command")
    def test_a_failing_command(self):
        ccbar.write_json(ccbar.SETTINGS, {"statusLine": {"type": "command", "command": "ccbar-nope; exit 3"}})
        self.assertIn("the status line command fails (exit 3)", titles(self.checks(), "fail"))

    def test_project_settings_override(self):
        self.install()
        ccbar.write_json(os.path.join(self.folder, ".claude", "settings.local.json"), {"statusLine": {"command": "x"}})
        warns = titles(self.checks(), "warn")
        self.assertTrue(any("this project sets its own status line" in t for t in warns), warns)

    def test_broken_config(self):
        os.makedirs(ccbar.CONF_DIR, exist_ok=True)
        with open(ccbar.CONF_PATH, "w") as f:
            f.write("[nope")
        self.assertTrue(any("is not valid JSON: the default layout" in t for t in titles(self.checks(), "fail")))

    def test_unknown_elements_and_empty_layout(self):
        ccbar.write_json(ccbar.CONF_PATH, {"lines": [{"left": [{"type": "warp_drive"}]}]})
        self.assertTrue(any("warp_drive" in t for t in titles(self.checks(), "warn")))
        ccbar.write_json(ccbar.CONF_PATH, {"lines": [{"left": []}]})
        self.assertIn("the layout is empty", titles(self.checks(), "fail"))

    @unittest.skipIf(os.name == "nt", "a POSIX shell command")
    def test_slow_element(self):
        ccbar.write_json(ccbar.CONF_PATH, {"lines": [{"left": [{"type": "cmd", "command": "sleep 0.4; echo x"}]}]})
        self.assertTrue(any(t.startswith("slow element: Command") for t in titles(self.checks(), "warn")))

    def test_untrusted_project(self):
        ccbar.write_json(os.path.join(self.folder, ".ccbar.json"),
                         {"lines": [{"left": [{"type": "cmd", "command": "echo hi"}]}]})
        warns = titles(self.checks(), "warn")
        self.assertIn("its commands are not trusted, so they are not run", warns)

    def test_terminal(self):
        with mock.patch("locale.getpreferredencoding", return_value="ANSI_X3.4-1968"):
            self.assertTrue(any("not UTF-8" in t for t in titles(self.checks(), "warn")))
        ccbar.write_json(ccbar.CONF_PATH, {"theme": "nord", "lines": [{"left": [{"type": "model"}]}]})
        with mock.patch.dict(os.environ, {"COLORTERM": ""}):
            self.assertTrue(any("24-bit" in t for t in titles(self.checks(), "warn")))
        with mock.patch.dict(os.environ, {"COLORTERM": "truecolor"}):
            self.assertFalse(any("24-bit" in t for t in titles(self.checks(), "warn")))

    def test_exit_code(self):
        with redirect_stdout(io.StringIO()) as out, mock.patch("os.getcwd", return_value=self.folder):
            with self.assertRaises(SystemExit) as e:
                ccbar.cmd_doctor([])
        self.assertEqual(e.exception.code, 1)
        self.assertIn("✗", out.getvalue())


if __name__ == "__main__":
    unittest.main()
