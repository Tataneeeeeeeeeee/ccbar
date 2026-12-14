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
        slow = [(t, h) for lvl, t, h in self.checks() if lvl == "warn" and t.startswith("slow element: Command")]
        self.assertEqual(len(slow), 1, slow)
        self.assertTrue(slow[0][1].startswith("sleep 0.4; echo x: it runs at each refresh"), slow)

    def test_slow_git(self):
        """A slow element is named past 100 ms, with what to do about it: git in a large repository."""
        ccbar.write_json(ccbar.CONF_PATH, {"lines": [{"left": [{"type": "git_status"}, {"type": "model"}]}]})
        ccbar.write_json(ccbar.LAST_INPUT, dict(ccbar.sample_data(), cwd=self.folder))
        real = ccbar.render_item

        def slow(ctx, item, fill_width=None):
            self.clock[0] += 0.15 if item["type"] == "git_status" else 0.001
            return real(ctx, item, fill_width)

        self.clock = [0.0]
        with mock.patch.object(ccbar, "render_item", side_effect=slow), \
                mock.patch.object(ccbar.time, "perf_counter", side_effect=lambda: self.clock[0]):
            checks = self.checks()
        slow = [(t, h) for lvl, t, h in checks if lvl == "warn" and t.startswith("slow element")]
        self.assertEqual([t for t, _h in slow], ["slow element: Git status (150 ms)"])
        self.assertIn("core.untrackedCache", slow[0][1])

    def test_time_report(self):
        """ccbar doctor --time: the command Claude Code runs and what its time is made of, then each element."""
        self.assertEqual(ccbar.time_report(self.folder, runs=1), [])  # not installed: nothing to time
        ccbar.write_json(ccbar.CONF_PATH, {"lines": [{"left": [{"type": "model"}, {"type": "cost"}]}]})
        self.install()
        with mock.patch.dict(os.environ, {"CCBAR_HOME": ccbar.CONF_DIR}):
            report = ccbar.time_report(self.folder, runs=3)
        labels = [label for label, _t, _n in report]
        self.assertEqual(labels[:5], ["the status line command", "  Python starts", "  ccbar loads", "  the render",
                                      "the render, in this process"])
        named = [label.strip() for label in labels[5:] if "other element" not in label]  # 0.1 ms or more each
        others = sum(int(label.split()[0]) for label in labels[5:] if "other element" in label)  # the rest, together
        self.assertTrue(set(named) <= {"Cost", "Model"}, labels)
        self.assertEqual(len(named) + others, 2, labels)
        self.assertEqual(report[0][2], "median of 3 runs")
        self.assertTrue(all(took >= 0 for _l, took, _n in report), report)
        self.assertFalse(os.path.exists(ccbar.LAST_INPUT))  # Claude Code's last input is left alone

    def test_time_option(self):
        self.install()
        out = io.StringIO()
        with redirect_stdout(out), mock.patch.dict(os.environ, {"CCBAR_HOME": ccbar.CONF_DIR}), \
                mock.patch.object(ccbar, "time_report", return_value=[("the status line command", 0.0421, "x"),
                                                                       ("  Model", 0.00004, "")]):
            try:
                ccbar.cmd_doctor(["--time"])
            except SystemExit:
                pass
        self.assertIn("the status line command    42.1 ms", out.getvalue())
        self.assertIn("  Model                     0.0 ms", out.getvalue())

    def test_render_time(self):
        ccbar.write_json(ccbar.CONF_PATH, {"lines": [{"left": [{"type": "model"}, {"type": "cost"}]}]})
        line = [(lvl, t, h) for lvl, t, h in self.checks() if t.startswith("render:")]
        self.assertEqual(len(line), 1, line)
        self.assertEqual(line[0][0], "ok")
        self.assertIn("with sample data", line[0][1])  # Claude Code has not called ccbar yet
        ccbar.write_json(ccbar.LAST_INPUT, ccbar.sample_data())
        self.assertTrue(any(t.startswith("render:") and t.endswith("with Claude Code's last input")
                            for t in titles(self.checks(), "ok")))

    def test_slow_render_names_the_heaviest(self):
        ccbar.write_json(ccbar.CONF_PATH, {"lines": [{"left": [{"type": "model"}, {"type": "branch"},
                                                               {"type": "cost"}]}]})
        real = ccbar.render_item

        def slow_git(ctx, item, fill_width=None):
            if item["type"] == "branch":
                self.clock[0] += 0.6
            elif item["type"] == "cost":
                self.clock[0] += 0.02
            return real(ctx, item, fill_width)

        self.clock = [0.0]
        with mock.patch.object(ccbar, "render_item", side_effect=slow_git), \
                mock.patch.object(ccbar.time, "perf_counter", side_effect=lambda: self.clock[0]):
            checks = self.checks()
        warn = [(t, h) for lvl, t, h in checks if lvl == "warn" and t.startswith("the render takes")]
        self.assertEqual(len(warn), 1, checks)
        self.assertTrue(warn[0][0].startswith("the render takes 620 ms"), warn)
        self.assertTrue(warn[0][1].endswith("the heaviest: Git branch 600 ms · Cost 20 ms"), warn)
        self.assertIn("slow element: Git branch (600 ms)", titles(checks, "warn"))

    def test_render_costs_start_cold(self):
        ccbar._git_cache["/x"] = (ccbar.time.time(), "main")
        cfg = ccbar.normalize_config({"lines": [{"left": [{"type": "model"}]}]})
        whole, costs = ccbar.render_costs(ccbar.sample_data(), cfg, "", True)
        self.assertEqual([it["type"] for _t, it in costs], ["model"])
        self.assertGreaterEqual(whole, 0)
        self.assertEqual(ccbar._git_cache, {})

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
