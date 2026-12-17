"""ccbar watch: a dashboard that fills the terminal and follows the sessions."""
import io
import json
import os
import unittest
from unittest import mock

from .helpers import NOW, ccbar, frozen_time, isolated, plain


class Screen(unittest.TestCase):
    def setUp(self):
        cm = isolated()
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)
        os.makedirs(ccbar.CONF_DIR)

    def screen(self, columns=100, rows=60, sample=True):
        with frozen_time():
            return [plain(line) for line in ccbar.watch_screen(columns, rows, sample, now=NOW)]

    def test_sections(self):
        text = "\n".join(self.screen())
        for part in ("✻ ccbar watch", "Limits", "5h      ", "Spent", "today $12.40", "Claude at work",
                     "✓ 3/7 Running the tests", "This machine", "cpu 23%", "2 sessions active"):
            self.assertIn(part, text)

    def test_fits_the_terminal(self):
        for columns, rows in ((100, 60), (60, 20), (40, 12)):
            with self.subTest(columns=columns, rows=rows):
                lines = self.screen(columns, rows)
                self.assertLessEqual(len(lines), rows - 1)
                self.assertLessEqual(max(ccbar.text_width(line) for line in lines), columns)

    def test_before_claude_code_ran(self):
        text = "\n".join(self.screen(sample=False))
        self.assertIn("Claude Code has not shown ccbar yet", text)
        self.assertIn("0 sessions active", text)

    def test_the_last_input_and_the_days(self):
        with open(ccbar.LAST_INPUT, "w", encoding="utf-8") as f:
            json.dump({"session_id": "a", "model": {"display_name": "Sonnet 5.5"},
                       "rate_limits": {"five_hour": {"used_percentage": 40, "resets_at": NOW + 3600}}}, f)
        ccbar.record_usage({"session_id": "a", "cost": {"total_cost_usd": 4.5}}, now=NOW - 60)
        text = "\n".join(self.screen(sample=False))
        self.assertIn("Sonnet 5.5", text)
        self.assertIn("40%", text)
        self.assertIn("1 session active", text)
        self.assertIn("$4.50", text)  # today, in the days of ccbar stats

    def test_ascii(self):
        ccbar.write_json(ccbar.CONF_PATH, {"ascii": True})
        self.assertTrue(all(line.isascii() for line in self.screen()))


class Options(unittest.TestCase):
    def test_options(self):
        self.assertEqual(ccbar.watch_options([]), {"interval": 5.0, "sample": False, "once": False})
        self.assertEqual(ccbar.watch_options(["--interval", "2", "-s", "--once"]),
                         {"interval": 2.0, "sample": True, "once": True})
        self.assertEqual(ccbar.watch_options(["--interval=0.5"])["interval"], 0.5)
        for bad in (["--interval", "0"], ["--interval", "x"], ["--interval", "nan"], ["--bogus"]):
            with self.subTest(args=bad), self.assertRaises(ValueError):
                ccbar.watch_options(bad)


class Loop(unittest.TestCase):
    def setUp(self):
        cm = isolated()
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)
        os.makedirs(ccbar.CONF_DIR)

    def test_once_in_a_pipe(self):
        out = io.StringIO()
        ccbar.run_watch({"interval": 5.0, "sample": True, "once": False}, out=out, tty=False)
        self.assertIn("Limits", plain(out.getvalue()))
        self.assertNotIn("\033[?1049h", out.getvalue())

    def test_draws_again_and_gives_the_screen_back(self):
        out, ticks = io.StringIO(), iter(range(100))
        sleeps = []

        def sleep(seconds):
            sleeps.append(seconds)
            if len(sleeps) == 3:  # new input from Claude Code: drawn at once
                with open(ccbar.LAST_INPUT, "w", encoding="utf-8") as f:
                    f.write("{}")
            if len(sleeps) == 6:
                raise KeyboardInterrupt
        with mock.patch.object(ccbar, "watch_screen", return_value=["x"]) as screen:
            ccbar.run_watch({"interval": 60.0, "sample": False, "once": False}, out=out, sleep=sleep,
                            clock=lambda: next(ticks), tty=True)
        self.assertEqual(screen.call_count, 2)  # first, then on the new input (not the 60 s)
        self.assertTrue(out.getvalue().startswith("\033[?1049h\033[?25l"))
        self.assertTrue(out.getvalue().endswith("\033[?25h\033[?1049l"))


if __name__ == "__main__":
    unittest.main()
