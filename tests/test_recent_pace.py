"""The recent pace of the quota forecasts: the slope of the last points (30 minutes for the 5-hour quota, 3 hours for
the weekly one), as the element's pace option and the alert_pace setting choose it, beside the window's pace."""
import unittest
from unittest import mock

from .helpers import NOW, ccbar, isolated, load, plain, render

MIN, H = 60, 3600


def climb(start, per_minute, minutes, end=NOW, index=3, step=1):
    """A point every `step` minutes up to `end` (excluded), the quota at `index` from `start`% climbing `per_minute`."""
    out = []
    for k in range(0, minutes, step):
        p = [end - (minutes - k) * MIN, 40.0, 1.0, 50.0, 20.0]
        p[index] = start + per_minute * k
        out.append(p)
    return out


def data(q5=40, resets5=NOW + 2 * H, q7=20, resets7=NOW + 3 * 86400, sid="s"):
    return {"session_id": sid, "cost": {"total_cost_usd": 1.0}, "context_window": {"used_percentage": 40},
            "rate_limits": {"five_hour": {"used_percentage": q5, "resets_at": resets5},
                            "seven_day": {"used_percentage": q7, "resets_at": resets7}}}


# A quiet start, then a burst: 3 hours into the 5-hour window, 40% used, 25% of it in the last 30 minutes. The window's
# pace (13.3%/h) ends at 67% at the reset; the recent one (0.8% a minute) is full in 75 minutes.
QUIET_THEN_BURST = climb(16, 0.8, 30)


class RecentPace(unittest.TestCase):
    def test_slope_of_the_last_points(self):
        rate = ccbar.recent_pace(QUIET_THEN_BURST + [[NOW, 40, 1, 40, 20]], "quota_5h", NOW + 2 * H, NOW)
        self.assertAlmostEqual(rate * 60, 0.8)

    def test_only_the_span(self):
        # steep long ago, slow in the last 30 minutes: the slow pace counts
        points = climb(0, 2, 60, end=NOW - 30 * MIN) + climb(30, 0.1, 30)
        self.assertAlmostEqual(ccbar.recent_pace(points, "quota_5h", NOW + 2 * H, NOW) * 60, 0.1)

    def test_weekly_looks_three_hours_back(self):
        points = climb(0, 0.5, 120, end=NOW - 3 * H, index=4) + climb(10, 1 / 60, 180, index=4)
        rate = ccbar.recent_pace(points, "quota_7d", NOW + 3 * 86400, NOW)
        self.assertAlmostEqual(rate * H, 1)

    def test_from_the_window_start_and_after_a_reset(self):
        # the window started 20 minutes ago (reset in 4h40): what came before belongs to the last window
        points = climb(70, 2, 30, end=NOW - 20 * MIN) + climb(1, 0.5, 20)
        self.assertAlmostEqual(ccbar.recent_pace(points, "quota_5h", NOW + 4 * H + 40 * MIN, NOW) * 60, 0.5)
        # the same, the reset seen only as a drop (a reset time that moved)
        self.assertAlmostEqual(ccbar.recent_pace(points, "quota_5h", NOW + 2 * H, NOW) * 60, 0.5)

    def test_none(self):
        resets = NOW + 2 * H
        cases = {
            "no points": [],
            "two points": climb(30, 1, 20, step=10),
            "under 10 minutes": climb(30, 1, 8),
            "flat": climb(30, 0, 30),
            "going down": climb(30, -0.01, 30),
            "no quota in the points": [[p[0], 40, 1, None, None] for p in climb(30, 1, 30)],
            "odd points": [None, "x", [NOW - 600], [NOW - 300, 1, 1, "x", 2], {"t": 1}],
            "old window only": climb(30, 1, 30, end=NOW - 3 * H),
        }
        for name, points in cases.items():
            with self.subTest(name):
                self.assertIsNone(ccbar.recent_pace(points, "quota_5h", resets, NOW))


class QuotaForecast(unittest.TestCase):
    def f(self, pace, points=QUIET_THEN_BURST, pct=40, resets=NOW + 2 * H):
        return ccbar.quota_forecast("quota_5h", pct, resets, NOW, points, pace)

    def test_window(self):
        kind, pct, pace = self.f("window")
        self.assertEqual((kind, pace), ("end", "window"))
        self.assertAlmostEqual(pct, 40 + 40 / 3 * 2)
        self.assertEqual(self.f("window")[:2], ccbar.forecast(40, NOW + 2 * H, NOW, 5 * H))  # as before
        self.assertEqual(self.f("anything else"), self.f("window"))  # a hand-edited value: the window's

    def test_recent(self):
        kind, when, pace = self.f("recent")
        self.assertEqual((kind, pace), ("full", "recent"))
        self.assertAlmostEqual((when - NOW) / 60, 75, places=3)

    def test_sooner(self):
        self.assertEqual(self.f("sooner"), self.f("recent"))  # the burst is full first
        # a pace that slows down: the window's full comes first
        slow = climb(55, 0.05, 30)
        self.assertEqual(self.f("sooner", slow, pct=57)[2], "window")
        # neither is full: the higher at the reset
        calm = climb(20, 0.1, 30)
        kind, pct, pace = self.f("sooner", calm, pct=23, resets=NOW + H)
        self.assertEqual((kind, pace), ("end", "recent"))
        self.assertAlmostEqual(pct, 23 + 0.1 * 60)

    def test_one_pace_missing(self):
        # too little history: sooner is the window's, recent says nothing
        self.assertEqual(self.f("sooner", []), self.f("window"))
        self.assertIsNone(self.f("recent", []))
        # the first tenth of the window: no window pace, the recent one still speaks
        early = climb(0, 1, 20)
        resets = NOW + 5 * H - 25 * MIN
        self.assertIsNone(self.f("window", early, pct=20, resets=resets))
        self.assertEqual(self.f("sooner", early, pct=20, resets=resets)[2], "recent")

    def test_nothing(self):
        for pct, resets in ((100, NOW + H), (40, NOW - 1), ("x", NOW + H), (40, None)):
            with self.subTest(pct=pct, resets=resets):
                self.assertIsNone(self.f("sooner", pct=pct, resets=resets))


class Element(unittest.TestCase):
    def row(self, pace=None, points=QUIET_THEN_BURST, **kw):
        item = {"type": "quota_5h", "forecast": True, "width": 0, "reset": False, "remaining": False}
        if pace:
            item["pace"] = pace
        with isolated():
            ccbar.write_json(ccbar.HISTORY, {"days": {}, "sessions": {"s": {"cost": 1, "seen": NOW, "points": points}}})
            return plain(render({"lines": [ccbar.make_line([item])]}, 80, data(**kw))).strip()

    def test_paces(self):
        self.assertEqual(self.row(), "5h 40% → 67%")  # today's display by default
        self.assertEqual(self.row("window"), "5h 40% → 67%")
        self.assertEqual(self.row("recent"), "5h 40% ⚠ full 15:15")  # 14:00 + 75 min
        self.assertEqual(self.row("sooner"), "5h 40% ⚠ full 15:15")

    def test_without_history(self):
        self.assertEqual(self.row("recent", []), "5h 40%")
        self.assertEqual(self.row("sooner", []), "5h 40% → 67%")

    def test_weekly(self):
        item = {"type": "quota_7d", "forecast": True, "pace": "recent", "width": 0, "reset": False,
                "remaining": False, "format": "%a %H:%M"}
        points = climb(14, 2 / 60, 180, index=4)  # 2% an hour: 20% now, full in 40 hours
        with isolated():
            ccbar.write_json(ccbar.HISTORY, {"days": {}, "sessions": {"s": {"cost": 1, "seen": NOW, "points": points}}})
            out = plain(render({"lines": [ccbar.make_line([item])]}, 80, data())).strip()
        self.assertEqual(out, "7d 20% ⚠ full Fri 06:00")

    def test_the_session_only(self):
        # another session's points do not count: they could be another account's
        with isolated():
            ccbar.write_json(ccbar.HISTORY, {"days": {}, "sessions": {
                "other": {"cost": 1, "seen": NOW, "points": QUIET_THEN_BURST}}})
            item = {"type": "quota_5h", "forecast": True, "pace": "recent", "width": 0, "reset": False,
                    "remaining": False}
            self.assertEqual(plain(render({"lines": [ccbar.make_line([item])]}, 80, data())).strip(), "5h 40%")

    def test_sample_data(self):
        # the preview shows a recent pace too: a burst on the 5-hour quota (63% now, 0.6% a minute: 62 min)
        def row(type_, pace):
            item = {"type": type_, "forecast": True, "pace": pace, "width": 0, "reset": False, "remaining": False}
            return plain(render({"lines": [ccbar.make_line([item])]}, 80)).strip()
        self.assertEqual(row("quota_5h", "window"), "5h 63% ⚠ full 15:46")
        self.assertEqual(row("quota_5h", "recent"), "5h 63% ⚠ full 15:01")
        self.assertEqual(row("quota_5h", "sooner"), "5h 63% ⚠ full 15:01")
        self.assertEqual(row("quota_7d", "window"), "7d 27% → 54%")
        self.assertEqual(row("quota_7d", "sooner"), "7d 27% → 60%")

    def test_an_option(self):
        for key in ("quota_5h", "quota_7d"):
            mod = ccbar.MODULES[key]
            self.assertIn("pace", mod["opts"])
            self.assertEqual(mod["defaults"]["pace"], "window")
        self.assertNotIn("pace", ccbar.MODULES["spend"]["opts"])
        self.assertEqual(ccbar.OPTS["pace"][2], ["window", "recent", "sooner"])


class Alert(unittest.TestCase):
    """alert_pace: the pace that warns ahead; the same forecast as the element's, with the same pace."""
    def setUp(self):
        cm = isolated()
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)
        p = mock.patch.object(ccbar, "notify")
        self.notify = p.start()
        self.addCleanup(p.stop)

    def check(self, d, points=QUIET_THEN_BURST, ahead=90, **cfg):
        h = ccbar.read_history()  # the alerts sent so far stay
        h["sessions"]["s"] = {"cost": 1, "seen": NOW, "points": points}
        ccbar.write_json(ccbar.HISTORY, h)
        return ccbar.check_alerts(d, dict({"alerts": True, "alert_at": 90, "alert_ahead": ahead}, **cfg), NOW)

    def test_a_burst_warns_by_default(self):
        self.assertEqual(ccbar.DEFAULT_CONFIG["alert_pace"], "sooner")
        msg = "5h quota full in ~1h15 at the pace of the last 30 min (40% now)"
        self.assertEqual(self.check(data()), [msg])  # no alert_pace in the config: the default
        self.assertEqual(self.check(data(), alert_pace="sooner"), [])  # once per window

    def test_paces(self):
        msg = "5h quota full in ~1h15 at the pace of the last 30 min (40% now)"
        self.assertEqual(self.check(data(), alert_pace="window"), [])  # the window's pace ends at 67%
        self.assertEqual(self.check(data(), alert_pace="recent"), [msg])

    def test_the_window_pace_says_this_pace(self):
        # 4h into the window, 89%: full in 30 min at the window's pace, sooner than the slow recent one
        self.assertEqual(self.check(data(q5=89, resets5=NOW + H), climb(87, 0.05, 30), ahead=30),
                         ["5h quota full in ~30 min at this pace (89% now)"])

    def test_not_enough_history(self):
        self.assertEqual(self.check(data(), [], alert_pace="recent"), [])
        self.assertEqual(self.check(data(), climb(30, 1, 5), alert_pace="sooner"), [])

    def test_weekly(self):
        # 6% an hour for 3 hours: full in 3h20, a day sooner than the window's pace says
        points = climb(62, 0.1, 180, index=4)
        msg = "Weekly quota full in ~3h20 at the pace of the last 3 h (80% now)"
        d = data(q7=80, resets7=NOW + 3 * 86400)
        self.assertEqual(self.check(d, points, ahead=240, alert_at=0, alert_pace="window"), [])
        self.assertEqual(self.check(d, points, ahead=240, alert_at=0), [msg])

    def test_alert_and_element_agree(self):
        """Under the same pace, the alert warns exactly when the element shows the quota full within `ahead`."""
        for pace in ccbar.PACES:
            for points in (QUIET_THEN_BURST, climb(30, 0.2, 30), climb(39, 0, 30), []):
                with self.subTest(pace=pace, points=len(points) and points[0][3]):
                    f = ccbar.quota_forecast("quota_5h", 40, NOW + 2 * H, NOW,
                                             points + [ccbar._point(data(), NOW)], pace)
                    soon = bool(f and f[0] == "full" and f[1] - NOW <= 90 * MIN)
                    sent = self.check(data(), points, alert_pace=pace)
                    self.assertEqual(bool(sent), soon)
                    h = ccbar.read_history()
                    h.pop("alerts", None)
                    ccbar.write_json(ccbar.HISTORY, h)

    def test_old_history_file(self):
        """A history written before this version (no alert_pace in the config, the same points) works as is."""
        old = {"days": {"2026-12-02": 1.0}, "sessions": {"s": {"cost": 1, "seen": NOW, "points": QUIET_THEN_BURST}},
               "alerts": {"quota_5h": 1}}
        ccbar.write_json(ccbar.HISTORY, old)
        self.assertEqual(ccbar.check_alerts(data(), {"alerts": True, "alert_at": 90, "alert_ahead": 90}, NOW),
                         ["5h quota full in ~1h15 at the pace of the last 30 min (40% now)"])
        ccbar.record_usage(data(), NOW + 60)
        points = ccbar.read_history()["sessions"]["s"]["points"]
        self.assertEqual(points[:-1], QUIET_THEN_BURST)
        self.assertEqual(len(points[-1]), 5)  # the same points as before: nothing new stored

    def test_in_french(self):
        fr = load("ccbar_recent_pace_fr", {"CCBAR_LANG": "fr"})
        with isolated(fr), mock.patch.object(fr, "notify"):
            fr.write_json(fr.HISTORY, {"days": {}, "sessions": {"s": {"cost": 1, "seen": NOW,
                                                                      "points": QUIET_THEN_BURST}}})
            self.assertEqual(fr.check_alerts(data(), {"alerts": True, "alert_at": 90, "alert_ahead": 90}, NOW),
                             ["Quota 5h plein dans ~1h15 au rythme des dernières 30 min (40 % maintenant)"])

    def test_a_setting(self):
        self.assertIn("alert_pace", [k for k, _f in ccbar.GLOBAL_FIELDS])
        self.assertIn("alert_pace", ccbar.PERSONAL)  # yours, whatever the layout
        self.assertEqual(ccbar.setting_value("alert_pace", "sooner"), "sooner of the two")
        self.assertEqual(ccbar.config_kind("alert_pace"), "alerts")


if __name__ == "__main__":
    unittest.main()
