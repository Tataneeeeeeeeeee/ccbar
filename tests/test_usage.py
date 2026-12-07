"""Usage history: what sessions spend per day, the Spent element and ccbar usage."""
import io
import json
import os
import re
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from unittest import mock

from .helpers import IMPORT_DIR, NOW, RUN, ccbar, isolated, plain, render

DAY = 86400


def session(sid, cost, ctx=40, q5=60):
    return {"session_id": sid, "cost": {"total_cost_usd": cost},
            "context_window": {"used_percentage": ctx}, "rate_limits": {"five_hour": {"used_percentage": q5}}}


class Recording(unittest.TestCase):
    def setUp(self):
        cm = isolated()
        self.tmp = cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)

    def days(self):
        return ccbar.read_history()["days"]

    def test_spending_since_the_previous_render(self):
        ccbar.record_usage(session("a", 1.0), NOW)
        ccbar.record_usage(session("a", 1.5), NOW + 10)
        ccbar.record_usage(session("b", 0.25), NOW + 20)  # another session, side by side
        self.assertEqual(self.days(), {"2026-12-02": 1.75})

    def test_nothing_new_writes_nothing(self):
        ccbar.record_usage(session("a", 1.0), NOW)
        before = os.stat(ccbar.HISTORY).st_mtime_ns
        ccbar.record_usage(session("a", 1.0), NOW + 5)
        self.assertEqual(os.stat(ccbar.HISTORY).st_mtime_ns, before)

    def test_a_session_across_midnight(self):
        evening = NOW + 9 * 3600 + 30 * 60  # 23:30 UTC
        ccbar.record_usage(session("a", 2.0), evening)
        ccbar.record_usage(session("a", 2.6), evening + 3600)
        self.assertEqual(self.days(), {"2026-12-02": 2.0, "2026-12-03": 0.6})

    def test_a_cost_that_goes_down_starts_again(self):
        ccbar.record_usage(session("a", 3.0), NOW)
        ccbar.record_usage(session("a", 0.5), NOW + 60)  # resumed from zero
        self.assertEqual(self.days(), {"2026-12-02": 3.5})

    def test_ignored(self):
        for data in (session("sample", 9), {"cost": {"total_cost_usd": 1}}, {"session_id": "x"},
                     session("x", "abc"), [], None):
            ccbar.record_usage(data, NOW)
        self.assertFalse(os.path.exists(ccbar.HISTORY))

    def test_a_broken_file_starts_over(self):
        os.makedirs(ccbar.CONF_DIR, exist_ok=True)
        with open(ccbar.HISTORY, "w") as f:
            f.write("{oops")
        ccbar.record_usage(session("a", 1.0), NOW)
        self.assertEqual(self.days(), {"2026-12-02": 1.0})

    def test_trend_points(self):
        for k in range(10):
            ccbar.record_usage(session("a", 1.0 + k, ctx=10 + k), NOW + k * 30)  # every 30 s
        points = ccbar.read_history()["sessions"]["a"]["points"]
        self.assertEqual([p[0] - NOW for p in points], [0, 60, 120, 180, 240])  # one a minute
        self.assertEqual(points[1][1:3], [12.0, 3.0])
        for k in range(ccbar.HISTORY_POINTS + 20):
            ccbar.record_usage(session("a", 20 + k), NOW + 3600 + k * 60)
        self.assertEqual(len(ccbar.read_history()["sessions"]["a"]["points"]), ccbar.HISTORY_POINTS)

    def test_old_things_are_forgotten(self):
        ccbar.record_usage(session("old", 1.0), NOW - 20 * DAY)
        ccbar.record_usage(session("recent", 1.0), NOW - 3 * DAY)
        ccbar.record_usage(session("now", 1.0), NOW)
        h = ccbar.read_history()
        self.assertEqual(sorted(h["sessions"]), ["now", "recent"])
        self.assertEqual(h["sessions"]["recent"]["points"], [])  # no trend after 2 days
        self.assertEqual(len(h["days"]), 3)  # the spending stays
        ccbar.record_usage(session("later", 1.0), NOW + 500 * DAY)
        self.assertEqual(list(ccbar.read_history()["days"]), ["2028-04-15"])

    def test_sessions_rendering_at_the_same_time(self):
        code = ("import sys; sys.path.insert(0, sys.argv[1]); import ccbar; usage = sys.modules.get('ccbar.usage', ccbar)\n"
                "for k in range(1, 31): usage.record_usage({'session_id': sys.argv[2], "
                "'cost': {'total_cost_usd': k / 100}}, 1796220000 + k)")
        env = dict(os.environ, CCBAR_HOME=ccbar.CONF_DIR)
        procs = [subprocess.Popen([sys.executable, "-c", code, IMPORT_DIR, f"s{n}"], env=env)
                 for n in range(4)]
        for p in procs:
            self.assertEqual(p.wait(), 0)
        self.assertAlmostEqual(self.days()["2026-12-02"], 4 * 0.30)


class Spent(unittest.TestCase):
    def history(self, days):
        ccbar.write_json(ccbar.HISTORY, {"days": days, "sessions": {}})

    def test_periods(self):
        # NOW is Wednesday 2026-12-02
        days = {"2026-11-25": 1, "2026-11-26": 2, "2026-11-30": 4, "2026-12-01": 8, "2026-12-02": 16}
        h = {"days": days, "sessions": {}}
        self.assertEqual(ccbar.spent(h, "today", NOW), 16)
        self.assertEqual(ccbar.spent(h, "week", NOW), 28)  # from Monday the 30th
        self.assertEqual(ccbar.spent(h, "7d", NOW), 30)  # from the 26th
        self.assertEqual(ccbar.spent(h, "month", NOW), 24)

    def test_element(self):
        cfg = {"lines": [ccbar.make_line([{"type": "spent"}, {"type": "spent", "period": "week"},
                                          {"type": "spent", "period": "month", "period_name": False}])]}
        data = session("a", 1)
        with isolated():
            self.history({"2026-12-01": 3.5, "2026-12-02": 1.25})
            self.assertEqual(plain(render(cfg, 100, data)).strip(), "today $1.25 | this week $4.75 | $4.75")
            self.assertEqual(plain(render({"lines": [ccbar.make_line([{"type": "spent", "show_from": 2}])]}, 100, data)), "")
        self.assertEqual(plain(render(cfg, 100)).strip(), "today $12.40 | this week $58.10 | $214.80")  # sample

    def test_render_records_but_not_the_doctor(self):
        with isolated():
            env = dict(os.environ, CCBAR_HOME=ccbar.CONF_DIR)
            payload = json.dumps(session("live", 0.75))
            subprocess.run([*RUN, "render"], input=payload, text=True, env=env, capture_output=True)
            subprocess.run([*RUN, "render"], input=json.dumps(session("doc", 5)), text=True,
                           env=dict(env, CCBAR_DOCTOR="1"), capture_output=True)
            self.assertEqual(sorted(ccbar.read_history()["sessions"]), ["live"])

    def test_usage_command(self):
        with isolated():
            with redirect_stdout(io.StringIO()) as out:
                ccbar.cmd_usage([])
            self.assertIn("No usage yet", out.getvalue())
            self.history({"2026-12-01": 3.5, "2026-12-02": 1.25})
            with mock.patch("time.time", return_value=float(NOW)), redirect_stdout(io.StringIO()) as out:
                ccbar.cmd_usage(["1"])
        text = plain(out.getvalue())
        self.assertIn("Tue 01/12  " + "█" * 30 + " $3.50", text)
        self.assertIn("this week", text)
        self.assertEqual(len(re.findall(r"^  \w{3} \d\d/\d\d ", text, re.M)), 7)  # one week


if __name__ == "__main__":
    unittest.main()
