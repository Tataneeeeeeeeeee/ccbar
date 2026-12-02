"""Budgets: Spent as a share of a daily / weekly / monthly budget, with a forecast."""
import re
import unittest

from .helpers import NOW, ccbar, isolated, plain, render
from .test_usage import session

HOUR = 3600
GREEN, YELLOW, RED = "\033[32m", "\033[33m", "\033[31m"


def spent_cfg(budgets=None, **opts):
    return dict(budgets or {}, lines=[ccbar.make_line([dict({"type": "spent"}, **opts)])])


class Pieces(unittest.TestCase):
    def test_budget_for(self):
        cfg = {"budget_day": 20, "budget_week": 80, "budget_month": "x"}
        self.assertEqual([ccbar.budget_for(cfg, p) for p in ("today", "week", "7d", "month")], [20, 80, 80, 0])
        self.assertEqual(ccbar.budget_for({"budget_day": -3}, "today"), 0)

    def test_period_bounds(self):
        # NOW: Wednesday 2026-12-02 14:00 UTC
        day = ccbar.period_bounds("today", NOW)
        self.assertEqual((NOW - day[0], day[1] - NOW), (14 * HOUR, 10 * HOUR))
        week = ccbar.period_bounds("week", NOW)
        self.assertEqual((NOW - week[0], week[1] - week[0]), ((2 * 24 + 14) * HOUR, 7 * 24 * HOUR))
        month = ccbar.period_bounds("month", NOW)
        self.assertEqual((month[1] - month[0]) // (24 * HOUR), 31)  # December, into next year
        self.assertIsNone(ccbar.period_bounds("7d", NOW))

    def test_forecast(self):
        # $1.25 by 14:00: $2.14 by midnight
        self.assertEqual(ccbar.spend_forecast(1.25, "today", NOW, 0)[0], "end")
        self.assertAlmostEqual(ccbar.spend_forecast(1.25, "today", NOW, 5)[1], 1.25 * 24 / 14)
        kind, when = ccbar.spend_forecast(1.25, "today", NOW, 2)
        self.assertEqual(kind, "full")
        self.assertAlmostEqual((when - NOW) / HOUR, 0.75 * 14 / 1.25)  # 22:24
        self.assertIsNone(ccbar.spend_forecast(2.5, "today", NOW, 2))  # already passed
        self.assertIsNone(ccbar.spend_forecast(0, "today", NOW, 2))
        self.assertIsNone(ccbar.spend_forecast(1, "today", NOW - 13 * HOUR, 2))  # 01:00: too early
        self.assertIsNone(ccbar.spend_forecast(1, "7d", NOW, 2))


class Element(unittest.TestCase):
    def render_spent(self, cfg):
        with isolated():
            ccbar.write_json(ccbar.HISTORY, {"days": {"2026-12-01": 3.5, "2026-12-02": 1.25}, "sessions": {}})
            return render(cfg, 100, session("a", 1))

    def test_bar_and_share(self):
        out = self.render_spent(spent_cfg({"budget_day": 2}))
        self.assertEqual(plain(out).strip(), "today $1.25/$2 ██████░░░░ 62%")
        self.assertEqual(re.findall(r"\033\[3[0-9]m", out)[0], YELLOW)

    def test_over_budget(self):
        out = self.render_spent(spent_cfg({"budget_day": 1}))
        self.assertEqual(plain(out).strip(), "today $1.25/$1 ██████████ 125%")
        self.assertIn(RED, out)

    def test_weekly_budget_and_options(self):
        cfg = spent_cfg({"budget_week": 50.5}, period="week", width=0, pct=False)
        self.assertEqual(plain(self.render_spent(cfg)).strip(), "this week $4.75/$50.50")
        self.assertIn(GREEN, self.render_spent(cfg))

    def test_forecast(self):
        out = self.render_spent(spent_cfg({"budget_day": 2}, forecast=True, width=0, pct=False))
        self.assertEqual(plain(out).strip(), "today $1.25/$2 ⚠ budget 22:24")
        out = self.render_spent(spent_cfg({"budget_day": 5}, forecast=True, width=0, pct=False))
        self.assertEqual(plain(out).strip(), "today $1.25/$5 → $2")

    def test_without_a_budget(self):
        out = self.render_spent(spent_cfg(forecast=True))
        self.assertEqual(plain(out).strip(), "today $1.25 → $2")  # no bar, no share
        self.assertEqual(re.findall(r"\033\[3[0-9]m", out)[0], YELLOW)

    def test_own_thresholds_in_dollars(self):
        out = self.render_spent(spent_cfg({"budget_day": 100}, crit_at=1))
        self.assertEqual(re.findall(r"\033\[3[0-9]m", out)[0], RED)  # 1% of the budget, but over $1

    def test_sample(self):
        self.assertEqual(plain(render(spent_cfg({"budget_day": 20}), 100)).strip(), "today $12.40/$20 ██████░░░░ 62%")


class Settings(unittest.TestCase):
    def test_labels(self):
        keys = [k for k, _f in ccbar.GLOBAL_FIELDS]
        i = keys.index("budget_day")
        self.assertEqual(keys[i:i + 3], ["budget_day", "budget_week", "budget_month"])
        self.assertEqual(ccbar.fmt_value("budget_day", "num", 0), "none")
        self.assertEqual(ccbar.fmt_value("budget_day", "num", 20), "$20")


if __name__ == "__main__":
    unittest.main()
