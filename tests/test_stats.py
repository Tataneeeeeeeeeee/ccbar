"""ccbar stats: what the render path notes for it (quota peaks, 5-hour limits, active minutes, sessions), and the
report: its numbers, its layout in 80 columns, ASCII, no colors, --json, the languages, the time zones."""
import contextlib
import io
import json
import os
import subprocess
import sys
import time
import unittest
from contextlib import redirect_stdout
from unittest import mock

from .helpers import IMPORT_DIR, NOW, ccbar, isolated, plain
from .test_languages import COPIES

DAY = 86400
MIDNIGHT = NOW - 14 * 3600  # Wed 2026-12-02 00:00 UTC


def session(sid, cost, q5=None, q7=None, resets=None):
    data = {"session_id": sid, "cost": {"total_cost_usd": cost}, "rate_limits": {}}
    if q5 is not None:
        data["rate_limits"]["five_hour"] = {"used_percentage": q5, "resets_at": resets or NOW + 3600}
    if q7 is not None:
        data["rate_limits"]["seven_day"] = {"used_percentage": q7, "resets_at": NOW + 3 * DAY}
    return data


@contextlib.contextmanager
def time_zone(name):
    """The local time of `name` (not on Windows, which has no tzset: the tests that need it are skipped there)."""
    old = os.environ.get("TZ")
    os.environ["TZ"] = name
    time.tzset()
    try:
        yield
    finally:
        os.environ["TZ"] = old or "UTC"
        time.tzset()


needs_tzset = unittest.skipUnless(hasattr(time, "tzset"), "no time.tzset on Windows")


def stats_days():
    return ccbar.read_history().get("stats", {}).get("days", {})


class Recording(unittest.TestCase):
    def setUp(self):
        cm = isolated()
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)

    def test_peaks_of_the_day(self):
        ccbar.record_usage(session("a", 1.0, q5=20, q7=30), NOW)
        ccbar.record_usage(session("a", 1.5, q5=64.25, q7=31), NOW + 60)
        ccbar.record_usage(session("a", 2.0, q5=3, q7=31), NOW + 120)  # the 5-hour window started again
        rec = stats_days()["2026-12-02"]
        self.assertEqual((rec["q5"], rec["q7"]), (64.2, 31))
        self.assertNotIn("hits", rec)

    def test_the_5h_limit_once_per_window(self):
        window = NOW + 3600
        for k in range(5):  # one window, seen by several renders, its reset a few seconds off
            ccbar.record_usage(session("a", 1.0 + k, q5=100, resets=window + k), NOW + k * 60)
        ccbar.record_usage(session("b", 1.0, q5=100, resets=window), NOW + 300)  # another session, same window
        self.assertEqual(stats_days()["2026-12-02"]["hits"], [window])
        ccbar.record_usage(session("a", 9.0, q5=100, resets=window + 5 * 3600), NOW + 5 * 3600)  # the next window
        self.assertEqual(len(stats_days()["2026-12-02"]["hits"]), 2)
        for k in range(20):  # never more than 8 a day
            ccbar.record_usage(session("a", 10.0 + k, q5=100, resets=window + (k + 2) * 5 * 3600), NOW + 5 * 3600 + k)
        self.assertEqual(len(stats_days()["2026-12-02"]["hits"]), 8)

    def test_active_minutes_once_whatever_the_sessions(self):
        for k in range(10):  # two sessions spending side by side, every 20 s, for 200 s: minutes 0, 1, 2, 3
            ccbar.record_usage(session("a", 1.0 + k), NOW + k * 20)
            ccbar.record_usage(session("b", 1.0 + k), NOW + k * 20 + 5)
        rec = stats_days()["2026-12-02"]
        self.assertEqual(rec["hours"], {"14": 4})
        self.assertEqual(rec["sessions"], 2)

    def test_an_idle_session_is_not_active(self):
        ccbar.record_usage(session("a", 1.0, q5=10), NOW)
        for k in range(1, 30):  # Claude Code's refresh renders it every minute, nothing spent
            ccbar.record_usage(session("a", 1.0, q5=10 + k), NOW + k * 60)
        rec = stats_days()["2026-12-02"]
        self.assertEqual((rec["hours"], rec["sessions"]), ({"14": 1}, 1))
        self.assertEqual(rec["q5"], 39)  # its quota still counts

    def test_a_session_counts_once_a_day(self):
        evening = MIDNIGHT + 23 * 3600 + 50 * 60
        ccbar.record_usage(session("a", 1.0), evening)
        ccbar.record_usage(session("a", 2.0), evening + 300)  # 23:55
        ccbar.record_usage(session("a", 3.0), evening + 900)  # 00:05, the next day
        ccbar.record_usage(session("a", 4.0), evening + 1200)
        days = stats_days()
        self.assertEqual((days["2026-12-02"]["sessions"], days["2026-12-03"]["sessions"]), (1, 1))
        self.assertEqual(days["2026-12-03"]["hours"], {"0": 2})

    def test_old_days_go(self):
        ccbar.record_usage(session("a", 1.0, q5=5), NOW - 100 * DAY)
        ccbar.record_usage(session("b", 1.0, q5=5), NOW - 89 * DAY)
        ccbar.record_usage(session("c", 1.0, q5=5), NOW)
        self.assertEqual(sorted(stats_days()), ["2026-09-04", "2026-12-02"])
        self.assertIn("2026-08-24", ccbar.read_history()["days"])  # the costs stay 400 days

    def test_bounded(self):
        """A heavy user: 4 sessions all day long for 120 days. The stats part stays small."""
        h = {"days": {}, "sessions": {}, "projects": {}, "models": {}}
        start = NOW - 120 * DAY
        for minute in range(0, 120 * 24 * 60, 13):
            t = start + minute * 60
            for n in range(4):
                sid = f"session-{minute // 600}-{n}"
                ccbar.note_stats(h, session(sid, 1, q5=minute % 101, q7=50), sid, True, t)
        self.assertLessEqual(len(h["stats"]["days"]), ccbar.STATS_KEEP + 1)
        self.assertLessEqual(len(h["stats"]["today"][1]), 200)
        size = len(json.dumps(h["stats"], indent=2))
        self.assertLess(size, 60_000, size)

    def test_a_broken_stats_part(self):
        for broken in ("x", {"days": []}, {"days": {"2026-12-02": 5}, "minute": "now", "today": "x"},
                       {"days": {"2026-12-02": {"q5": "high", "hours": [1], "hits": {"a": 1}, "sessions": "two"}},
                        "today": ["2026-12-02", "nope"]},
                       {"days": {"2026-12-02": {"hours": {"14": "lots", "x": 3}, "sessions": True, "hits": ["y"]}},
                        "minute": 10 ** 12}):
            with self.subTest(broken=broken):
                ccbar.write_json(ccbar.HISTORY, {"days": {}, "sessions": {}, "stats": broken})
                ccbar.record_usage(session("a", 1.0, q5=100), NOW)
                rec = stats_days()["2026-12-02"]
                self.assertEqual((rec["q5"], rec["sessions"], rec["hits"]), (100, 1, [int(NOW + 3600)]))
                self.assertEqual(rec["hours"].get("14"), 1)
                ccbar.stats_data(ccbar.read_history(), NOW)  # the report reads it too
                os.remove(ccbar.HISTORY)

    def test_the_report_reads_anything(self):
        for broken in ({"days": {"2026-12-02": {"q5": -4, "q7": "x", "hours": {"25": 9, "3": -1}}}, "x": 1},
                       {"days": {"not a day": {}, "2026-12-02": []}}):
            s = ccbar.stats_data({"days": {"2026-12-02": "abc"}, "stats": broken}, NOW)
            self.assertEqual(s["total"]["cost"], 0)
            self.assertIsNone(s["total"]["quota_5h_peak"])
            self.assertEqual(s["hours"], [0] * 24)
            ccbar.stats_lines(s)

    def test_sessions_rendering_at_the_same_time(self):
        code = ("import sys; sys.path.insert(0, sys.argv[1]); import ccbar; usage = sys.modules.get('ccbar.usage', ccbar)\n"
                "for k in range(1, 41): usage.record_usage({'session_id': sys.argv[2], 'cost': {'total_cost_usd': k / 100},"
                " 'rate_limits': {'five_hour': {'used_percentage': k + int(sys.argv[3])}}}, 1796220000 + k * 15)")
        env = dict(os.environ, CCBAR_HOME=ccbar.CONF_DIR)
        procs = [subprocess.Popen([sys.executable, "-c", code, IMPORT_DIR, f"s{n}", str(n)], env=env) for n in range(4)]
        for p in procs:
            self.assertEqual(p.wait(), 0)
        rec = stats_days()["2026-12-02"]
        self.assertEqual((rec["sessions"], rec["q5"]), (4, 43))
        self.assertEqual(rec["hours"], {"14": 11})  # 40 renders each over 10 minutes: 11 minutes, not 160


@needs_tzset
class TimeZones(unittest.TestCase):
    def setUp(self):
        cm = isolated()
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)

    def spend(self, start, minutes):
        for k in range(minutes):
            ccbar.record_usage(session("a", 1.0 + k), start + k * 60)

    def test_the_hour_that_comes_twice(self):
        with time_zone("Europe/Paris"):
            self.spend(1792886400, 120)  # Sun 2026-10-25, 00:00 to 02:00 UTC: 02:00-03:00 CEST, then CET again
            self.assertEqual(stats_days()["2026-10-25"]["hours"], {"2": 120})
            s = ccbar.stats_data(ccbar.read_history(), 1792886400 + 2 * DAY, days=4)
            self.assertEqual([r["date"] for r in s["days"]], ["2026-10-24", "2026-10-25", "2026-10-26", "2026-10-27"])
            self.assertEqual(s["total"]["busiest_hour"], 2)

    def test_the_hour_that_never_comes(self):
        with time_zone("Europe/Paris"):
            self.spend(1774744200, 60)  # Sun 2026-03-29, 00:30 to 01:30 UTC: 01:30 CET, then 03:00 CEST
            self.assertEqual(stats_days()["2026-03-29"]["hours"], {"1": 30, "3": 30})
            s = ccbar.stats_data(ccbar.read_history(), 1774744200 + DAY, days=3)
            self.assertEqual([r["date"] for r in s["days"]], ["2026-03-28", "2026-03-29", "2026-03-30"])

    def test_a_day_is_the_local_day_for_both_cost_and_stats(self):
        with time_zone("Asia/Tokyo"):  # 14:00 UTC is 23:00 there; 15:30 UTC the next day
            ccbar.record_usage(session("a", 1.0, q5=10), NOW)
            ccbar.record_usage(session("a", 2.0, q5=20), NOW + 5400)
            h = ccbar.read_history()
            self.assertEqual(sorted(h["days"]), sorted(h["stats"]["days"]))
            self.assertEqual(sorted(h["days"]), ["2026-12-02", "2026-12-03"])
            self.assertEqual(h["stats"]["days"]["2026-12-03"]["hours"], {"0": 1})


SAMPLE = {
    "days": {"2026-11-26": 4.0, "2026-11-27": 12.5, "2026-11-30": 2.25, "2026-12-01": 24.1, "2026-12-02": 9.0,
             "2026-11-01": 50.0},  # before the 7 days
    "stats": {"days": {
        "2026-11-27": {"q5": 71, "q7": 40, "sessions": 3, "hours": {"9": 50, "10": 60, "14": 30}},
        "2026-12-01": {"q5": 100, "q7": 61.5, "sessions": 4, "hits": [1796158800, 1796176800],
                       "hours": {"10": 55, "11": 60, "15": 45}},
        "2026-12-02": {"q5": 48, "q7": 63, "sessions": 2, "hours": {"10": 40, "13": 20}},
    }},
}


class Report(unittest.TestCase):
    def data(self, days=7, history=SAMPLE):
        return ccbar.stats_data(json.loads(json.dumps(history)), NOW, days)

    def test_numbers(self):
        s = self.data()
        self.assertEqual((s["from"], s["to"], s["recording_since"]), ("2026-11-26", "2026-12-02", "2026-11-27"))
        self.assertEqual([r["cost"] for r in s["days"]], [4.0, 12.5, 0, 0, 2.25, 24.1, 9.0])
        t = s["total"]
        self.assertEqual((t["cost"], t["average"], t["active_days"], t["average_active_day"]), (51.85, 7.41, 5, 10.37))
        self.assertEqual((t["quota_5h_peak"], t["quota_5h_peak_day"], t["limit_5h_reached"]), (100, "2026-12-01", 2))
        self.assertEqual((t["quota_7d_peak"], t["quota_7d_peak_day"]), (63, "2026-12-02"))
        self.assertEqual((t["sessions"], t["active_minutes"], t["busiest_hour"]), (9, 360, 10))
        self.assertEqual(s["hours"][10], 155)
        self.assertEqual(self.data(1)["total"]["cost"], 9.0)

    def test_a_window_across_midnight_counts_once(self):
        h = {"days": {}, "stats": {"days": {"2026-12-01": {"hits": [1796180000]}, "2026-12-02": {"hits": [1796180030]}}}}
        s = self.data(history=h)
        self.assertEqual(s["total"]["limit_5h_reached"], 1)
        self.assertEqual([r["limit_5h_reached"] for r in s["days"][-2:]], [1, 1])

    def test_layout(self):
        text = "\n".join(ccbar.stats_lines(self.data(), color=False))
        self.assertIn("ccbar stats · last 7 days · Thu 26/11 – Wed 02/12", text)
        self.assertIn("Tue 01/12  " + "█" * 36 + " $24.10  100%   62%    2h40", text)
        self.assertIn("Sat 28/11", text)
        self.assertRegex(text, r"Sun 29/11 +· +· +· +·\n")
        self.assertIn("total         $51.85 · $7.41 a day · 5 active days · $10.37 an active day", text)
        self.assertIn("5h quota      peak 100% on Tue 01/12 · limit reached 2 times", text)
        self.assertIn("weekly quota  peak 63% on Wed 02/12", text)
        self.assertIn("activity      9 sessions · 6h00 active", text)
        self.assertIn("busiest: 10:00–11:00", text)
        self.assertIn("Quotas, sessions and hours are only recorded since Fri 27/11.", text)  # not the 26th
        self.assertNotIn("recorded", "\n".join(ccbar.stats_lines(self.data(6), color=False)))  # from the first day on
        self.assertNotIn("\033", text)

    def test_colors(self):
        lines = ccbar.stats_lines(self.data())
        row = next(r for r in lines if "Tue 01/12" in r)
        self.assertIn("\033[31;1m100%\033[0m", row)  # the limit reached: red
        self.assertIn("\033[33m 62%", next(r for r in lines if "Mon 30/11" not in r and "62%" in r))
        self.assertTrue(any(r.startswith("  \033[1mWed 02/12") for r in lines))  # today

    def test_fits(self):
        for days in (1, 7, 30, 90):
            for columns in (80, 60):
                lines = [plain(r) for r in ccbar.stats_lines(self.data(days), columns=columns)]
                with self.subTest(days=days, columns=columns):
                    self.assertLessEqual(max(map(ccbar.text_width, lines)), columns)
                    self.assertEqual(sum(bool(r.strip()) and r.strip()[0].isupper() for r in lines[3:3 + days]), days)

    def test_ascii(self):
        lines = ccbar.stats_lines(self.data(), ascii=True, color=False)
        self.assertTrue(all(r.isascii() for r in lines), lines)
        text = "\n".join(lines)
        self.assertIn("Tue 01/12  " + "#" * 36 + " $24.10", text)
        self.assertIn("busiest: 10:00-11:00", text)
        unicode = ccbar.stats_lines(self.data(), color=False)
        self.assertEqual([len(r) for r in lines], [len(r) for r in unicode])  # the same layout

    def test_the_note_about_older_days(self):
        text = "\n".join(ccbar.stats_lines(self.data(30), color=False))
        self.assertIn("Quotas, sessions and hours are only recorded since Fri 27/11.", text)
        h = {"days": SAMPLE["days"]}  # from a ccbar before 2.8
        text = "\n".join(ccbar.stats_lines(self.data(history=h), color=False))
        self.assertIn("none recorded", text)
        self.assertIn("recorded from now on", text)

    def test_bars(self):
        self.assertEqual(ccbar.cost_bar(1, 8, 4, False), "▌")  # half a cell
        self.assertEqual(ccbar.cost_bar(0.001, 100, 30, False), "▏")  # a sliver, not nothing
        self.assertEqual(ccbar.cost_bar(0.001, 100, 30, True), "#")
        self.assertEqual(ccbar.cost_bar(0, 100, 30, False), "")
        self.assertEqual(ccbar.heat_row([0, 1, 2, 3, 4] + [0] * 19, False, 1), "·░▒▓█" + "·" * 19)


class Command(unittest.TestCase):
    def run_stats(self, *args, history=SAMPLE, env=None):
        with isolated():
            if history is not None:
                ccbar.write_json(ccbar.HISTORY, history)
            with mock.patch("time.time", return_value=float(NOW)), redirect_stdout(io.StringIO()) as out, \
                    mock.patch.dict(os.environ, env or {}):
                ccbar.cmd_stats(list(args))
        return out.getvalue()

    def test_nothing_yet(self):
        self.assertIn("No usage recorded yet", self.run_stats(history=None))
        empty = json.loads(self.run_stats("--json", history=None))
        self.assertEqual((empty["total"]["cost"], empty["recording_since"], len(empty["days"])), (0, None, 7))

    def test_report(self):
        out = self.run_stats("--days", "3")
        self.assertIn("\033[", out)
        self.assertIn("last 3 days · Mon 30/11 – Wed 02/12", plain(out))
        self.assertNotIn("\033", self.run_stats("--days=3", "--no-color"))
        self.assertTrue(self.run_stats(env={"CCBAR_ASCII": "1"}).isascii())

    def test_json(self):
        s = json.loads(self.run_stats("--json", "--days", "2"))
        self.assertEqual([r["date"] for r in s["days"]], ["2026-12-01", "2026-12-02"])
        self.assertEqual(s["days"][0]["hours"][11], 60)
        self.assertEqual(s["total"]["limit_5h_reached"], 2)

    def test_bad_arguments(self):
        for args in (["--days"], ["--days", "0"], ["--days", "91"], ["--days=x"], ["--frob"], ["7"]):
            with self.subTest(args=args), self.assertRaises(ValueError):
                ccbar.stats_args(args)
        self.assertEqual(ccbar.stats_args(["--days", "90", "--json", "--no-color"]), (90, True, False))

    def test_backups_leave_it_out_and_restores_keep_it(self):
        with isolated():
            ccbar.write_json(ccbar.HISTORY, dict(SAMPLE, sessions={}))
            self.assertEqual(sorted(ccbar.make_backup(history=True)["history"]), ["days", "models", "projects"])
            restored = ccbar.restored_history(ccbar.read_history(), {"history": {"days": {"2026-12-03": 1.0}}},
                                              [("history", "", "merge", [])])
            self.assertEqual(restored["stats"], SAMPLE["stats"])
            self.assertEqual(restored["days"]["2026-12-03"], 1.0)

    def test_languages(self):
        for code, module in COPIES.items():
            with self.subTest(code=code), isolated(module):
                module.write_json(module.HISTORY, SAMPLE)
                lines = module.stats_lines(module.stats_data(module.read_history(), NOW, 7), color=False)
                self.assertLessEqual(max(map(module.text_width, lines)), 80)
                self.assertNotIn("active day", "\n".join(lines))
                ascii_lines = module.stats_lines(module.stats_data(module.read_history(), NOW, 7), ascii=True)
                self.assertTrue(all(r.isascii() for r in ascii_lines))


if __name__ == "__main__":
    unittest.main()
