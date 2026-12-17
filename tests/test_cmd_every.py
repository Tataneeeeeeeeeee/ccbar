"""A cmd element's delay (every): its output is kept that many seconds instead of running it at each refresh."""
import os
import sys
import unittest
from unittest import mock

from .helpers import NOW, ccbar, isolated, plain, render


def row(item, cwd="/work/a"):
    data = {"session_id": "s", "cwd": cwd, "workspace": {"current_dir": cwd}}
    return plain(render({"lines": [ccbar.make_line([item])]}, 80, data)).strip().strip(ccbar.BLANK)


class Every(unittest.TestCase):
    def setUp(self):
        cm = isolated()
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)
        self.count = 0

    def run_it(self, cmd, raw):
        self.count += 1
        return f"run {self.count}"

    def test_each_refresh_by_default(self):
        with mock.patch.object(ccbar, "run_command", side_effect=self.run_it):
            self.assertEqual(row({"type": "cmd", "command": "x"}), "run 1")
            self.assertEqual(row({"type": "cmd", "command": "x"}), "run 2")
        self.assertFalse(os.path.exists(ccbar.CMD_CACHE))

    def test_kept_for_its_delay(self):
        item = {"type": "cmd", "command": "x", "every": 30}
        with mock.patch.object(ccbar, "run_command", side_effect=self.run_it):
            self.assertEqual(row(item), "run 1")
            self.assertEqual(row(item), "run 1")
            self.assertEqual(row(item, cwd="/work/b"), "run 2")  # another folder: its own output
            self.assertEqual(row(dict(item, command="y")), "run 3")  # another command too
            known = ccbar.read_command_cache()  # 31 s later: older than its delay, it runs again
            ccbar.write_command_cache({key: [NOW - 31, out] for key, (_at, out) in known.items()})
            self.assertEqual(row(item), "run 4")

    def test_nothing_printed_is_kept_too(self):
        item = {"type": "cmd", "command": "x", "every": 30}
        with mock.patch.object(ccbar, "run_command", return_value=None) as run:
            self.assertEqual(row(item), "")
            self.assertEqual(row(item), "")
        self.assertEqual(run.call_count, 1)

    def test_a_bad_delay_runs_it_each_time(self):
        with mock.patch.object(ccbar, "run_command", side_effect=self.run_it):
            row({"type": "cmd", "command": "x", "every": "soon"})
            row({"type": "cmd", "command": "x", "every": "soon"})
        self.assertEqual(self.count, 2)

    def test_the_real_command(self):
        python = f'"{sys.executable}" -c'  # the same command in sh and in Windows's cmd.exe
        self.assertEqual(ccbar.run_command(python + ' "print(1); print(2)"', "{}"), "1")
        self.assertIsNone(ccbar.run_command(python + ' "pass"', "{}"))

    def test_the_editor_says_each_refresh(self):
        self.assertEqual(ccbar.fmt_value("every", "num", 0), "each refresh")
        self.assertEqual(ccbar.fmt_value("every", "num", 30), "30 s")


if __name__ == "__main__":
    unittest.main()
