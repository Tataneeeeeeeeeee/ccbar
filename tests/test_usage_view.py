"""The editor's usage view ($): today, this week and this month against the budgets, then the last days (or the
projects, or the models) with a bar each, and the details of the picked one."""
import datetime
import os
import unittest
from unittest import mock

from .fake_curses import ESC, K, click, wheel
from .helpers import NOW, ccbar, plain, render
from .test_editor import EditorTest, find

# Wed 2026-12-02 is today; Mon 30/11 starts the week
HISTORY = {
    "days": {"2026-12-02": 3.5, "2026-12-01": 7.0, "2026-11-30": 1.25, "2026-11-20": 2.0},
    "projects": {"/w/app": {"2026-12-02": 3.0, "2026-12-01": 7.0}, "/w/site": {"2026-12-02": 0.5, "2026-11-20": 2.0}},
    "models": {"Opus 5.5": {"2026-12-02": 3.5, "2026-12-01": 7.0}, "Haiku 5.5": {"2026-12-01": 1.25}},
    "sessions": {},
}
TABS = ("Days", "Projects", "Models")


def date(day):
    return datetime.date(2026, 12 if day < 10 else 11, day)


class Data(unittest.TestCase):
    def test_days(self):
        days = ccbar.usage_days(HISTORY, NOW, 4)
        self.assertEqual(days, [(date(2), 3.5), (date(1), 7.0), (date(30), 1.25), (date(29), 0.0)])  # today first
        self.assertEqual(len(ccbar.usage_days(HISTORY, NOW)), 28)
        self.assertEqual(ccbar.day_label(date(2)), "Wed 02/12")

    def test_projects_and_models(self):
        # over the last 28 days, the most expensive first
        self.assertEqual(ccbar.usage_totals(HISTORY, "projects", NOW), [("/w/app", 10.0), ("/w/site", 2.5)])
        self.assertEqual(ccbar.usage_totals(HISTORY, "models", NOW), [("Opus 5.5", 10.5), ("Haiku 5.5", 1.25)])
        self.assertEqual(ccbar.usage_totals(HISTORY, "projects", NOW, days=7), [("/w/app", 10.0), ("/w/site", 0.5)])

    def test_a_days_split(self):
        self.assertEqual(ccbar.usage_split(HISTORY, "projects", "2026-12-02"), [("/w/app", 3.0), ("/w/site", 0.5)])
        self.assertEqual(ccbar.usage_split(HISTORY, "models", "2026-12-01"), [("Opus 5.5", 7.0), ("Haiku 5.5", 1.25)])
        self.assertEqual(ccbar.usage_split(HISTORY, "models", "2026-11-29"), [])

    def test_the_days_of_a_project(self):
        self.assertEqual(ccbar.usage_item_days(HISTORY, "projects", "/w/site", NOW), [(date(2), 0.5), (date(20), 2.0)])
        self.assertEqual(ccbar.usage_item_days(HISTORY, "projects", "/w/gone", NOW), [])

    def test_hand_edited_values(self):
        h = {"days": {"2026-12-02": "oops", "2026-12-01": -3}, "projects": {"/w/x": "nope", "/w/y": {"2026-12-02": None}},
             "models": {}, "sessions": {}}
        self.assertEqual(ccbar.usage_days(h, NOW, 2), [(date(2), 0.0), (date(1), 0.0)])
        self.assertEqual(ccbar.usage_totals(h, "projects", NOW), [])

    def test_short_home(self):
        self.assertEqual(ccbar.short_home(ccbar.HOME + "/code/app"), "~/code/app")
        self.assertEqual(ccbar.short_home(ccbar.HOME + os.sep + "notes"), "~" + os.sep + "notes")
        self.assertEqual(ccbar.short_home(ccbar.HOME), "~")
        self.assertEqual(ccbar.short_home(ccbar.HOME + "x/app"), ccbar.HOME + "x/app")  # another folder

    def test_long_names_keep_their_end(self):
        self.assertEqual(ccbar.fit_start("~/code/my-app", 20), "~/code/my-app")
        self.assertEqual(ccbar.fit_start("~/code/" + "x" * 30 + "/my-app", 12), "…xxxx/my-app")
        self.assertEqual(ccbar.fit_start("abc", 1), "…")


class FrenchDates(unittest.TestCase):
    """In French, day and month names are French whatever the system's locale (the tests run in C)."""

    def test_names(self):
        d = datetime.date(2026, 12, 2)
        self.assertEqual(ccbar.fmt_date(d, "%a %d/%m"), "Wed 02/12")  # English: what the locale says
        with mock.patch.object(ccbar, "LANG", "fr"):
            self.assertEqual(ccbar.fmt_date(d, "%a %d/%m"), "mer. 02/12")
            self.assertEqual(ccbar.fmt_date(d, "%A %d %B, 100%% %%a"), "mercredi 02 décembre, 100% %a")
            self.assertEqual(ccbar.fmt_date(datetime.datetime(2026, 2, 1, 9), "%a %b %Hh"), "dim. févr. 09h")

    def test_the_usage_view(self):
        with mock.patch.object(ccbar, "LANG", "fr"):
            labels = [ccbar.day_label(d) for d, _v in ccbar.usage_days(HISTORY, NOW)[:3]]
        self.assertEqual(labels, ["mer. 02/12", "mar. 01/12", "lun. 30/11"])

    def test_the_status_line(self):
        cfg = {"lines": [ccbar.make_line([{"type": "quota_7d", "reset": True}, {"type": "clock", "format": "%a"}])]}
        with mock.patch.object(ccbar, "LANG", "fr"):
            out = plain(render(cfg, 100))
        self.assertIn("↻ dim. 01h", out)
        self.assertRegex(out.strip(), r"\| (lun|mar|mer|jeu|ven|sam|dim)\.$")  # the clock: today, not frozen


class Editor(EditorTest):
    rows, cols = 44, 100

    def setUp(self):
        super().setUp()
        ccbar.write_json(ccbar.HISTORY, HISTORY)

    def budgets(self, day=5, week=12, month=100):
        self.write_config({"budget_day": day, "budget_week": week, "budget_month": month})

    def tab(self, scr):
        return [h for h in scr.highlighted() if h in TABS]

    def lines(self, scr):
        return scr.text().splitlines()

    def days(self, scr):
        """The rows of the list of days, without the pane on their right."""
        return [line[:56] for line in self.lines(scr) if "/12 " in line[:12] or "/11 " in line[:12]]

    def test_open_switch_and_close(self):
        ed, scr = self.run_editor("$")
        text = scr.text()
        for expected in ("Today", "$3.50", "This week", "$11.75", "This month", "$10.50", "Days", "Projects", "Models",
                         "Wed 02/12", "last 28 days · $13.75 · $3.44 a working day", "esc back", "g budgets"):
            self.assertIn(expected, text)
        self.assertNotIn(" of $", text)  # no budgets: the amounts alone
        self.assertEqual(self.tab(scr), ["Days"])
        self.assertEqual(scr.highlighted(header=True)[0], "Usage")
        ed, scr = self.run_editor("$", K.KEY_RIGHT)
        self.assertIn("/w/app", scr.text())
        self.assertEqual(self.tab(scr), ["Projects"])
        self.assertIn("↑↓ pick a project", self.lines(scr)[-1])
        ed, scr = self.run_editor("$", K.KEY_LEFT)
        self.assertEqual(self.tab(scr), ["Models"])
        self.assertIn("Opus 5.5", scr.text())
        self.assertIn("Haiku 5.5", scr.text())
        for close in (ESC, "q", "$"):
            ed, scr = self.run_editor("$", close)
            self.assertNotIn("g budgets", scr.text())
            self.assertFalse(ed.dirty())

    def test_cards_against_the_budgets(self):
        self.budgets()
        ed, scr = self.run_editor("$")
        text = scr.text()
        for expected in ("$3.50 of $5", "$11.75 of $12", "$10.50 of $100"):
            self.assertIn(expected, text)
        # a gauge each, in the color of its share: 70% yellow, 98% red, 10% green (30/11 is last month)
        for pct, color in (("70%", "yellow"), ("98%", "red"), ("10%", "green")):
            x, y = find(scr, pct)
            self.assertEqual(scr.attrs[y][x], ed.attr(color), pct)
            self.assertIn("▰", self.lines(scr)[y])

    def test_the_days(self):
        _ed, scr = self.run_editor("$")
        rows = self.days(scr)
        self.assertEqual(len(rows), 28)
        self.assertTrue(rows[0].startswith("❯ Wed 02/12"))  # today first, picked
        self.assertTrue(rows[1].startswith("  Tue 01/12"))
        bars = [row.count("█") for row in rows[:4]]
        self.assertEqual(bars[3], 0)  # Sun 29/11: nothing spent
        self.assertTrue(rows[3].split()[-1] == "·")
        self.assertGreater(bars[1], bars[0])  # the most expensive day has the longest bar
        self.assertNotIn("┆", scr.text())  # no daily budget, no line

    def test_the_budget_line(self):
        self.budgets(day=5)
        _ed, scr = self.run_editor("$")
        rows = self.days(scr)
        x = rows[0].index("┆")
        self.assertTrue(all(row[x] in "┆█" for row in rows[:20]))  # dotted where no bar reaches it
        self.assertEqual(rows[1][x], "█")  # Tue 01/12: $7, past the $5 line
        self.assertEqual(find(scr, "└ budget $5")[0], x)

    def test_pick_a_day(self):
        self.budgets(day=5)
        _ed, scr = self.run_editor("$")
        self.assertIn("── Wed 02/12 ──", scr.text())
        self.assertIn("$3.50 · 70% of the day's budget", scr.text())
        _ed, scr = self.run_editor("$", K.KEY_DOWN)
        text = scr.text()
        self.assertIn("── Tue 01/12 ──", text)
        self.assertIn("$7.00 · 140% of the day's budget", text)
        pane = [line[56:] for line in self.lines(scr)]
        projects, models = pane.index(next(p for p in pane if p.strip() == "Projects")), \
            pane.index(next(p for p in pane if p.strip() == "Models"))
        self.assertEqual(pane[projects + 1].split()[0], "/w/app")
        self.assertTrue(pane[projects + 1].rstrip().endswith("$7.00"))
        self.assertEqual(pane[models + 1].split()[:2], ["Opus", "5.5"])
        self.assertEqual(pane[models + 2].split()[:2], ["Haiku", "5.5"])
        for expected in ("g set the budgets", "ccbar usage --csv exports it all"):
            self.assertIn(expected, text)
        _ed, scr = self.run_editor("$", K.KEY_DOWN, K.KEY_DOWN, K.KEY_DOWN)  # Sun 29/11
        self.assertIn("Nothing spent that day.", scr.text())

    def test_a_project_and_a_model(self):
        _ed, scr = self.run_editor("$", K.KEY_RIGHT, K.KEY_DOWN)
        text = scr.text()
        self.assertIn("── /w/site ──", text)
        self.assertIn("$2.50 over 28 days · 20% of all", text)
        for expected in ("Today", "$0.50", "This month", "Days", "Wed 02/12", "Fri 20/11"):
            self.assertIn(expected, text.split("── /w/site ──")[1])
        _ed, scr = self.run_editor("$", K.KEY_LEFT)
        self.assertIn("── Opus 5.5 ──", scr.text())
        self.assertIn("$10.50 over 28 days · 89% of all", scr.text())

    def test_scroll(self):  # a screen too short for the 28 days
        _ed, scr = self.run_editor("$", rows=32)
        self.assertIn("1-19 of 28 ↓", scr.text())
        _ed, scr = self.run_editor("$", *[K.KEY_DOWN] * 20, rows=32)
        rows = self.days(scr)
        self.assertTrue(rows[-1].startswith("❯ Thu 12/11"))  # the picked day stays in sight
        self.assertIn("3-21 of 28 ↓", scr.text())
        _ed, scr = self.run_editor("$", K.KEY_NPAGE, K.KEY_NPAGE, K.KEY_PPAGE, rows=32)  # the last day, then back
        self.assertIn("── Tue 24/11 ──", scr.text())  # 28 - 1 - 19
        self.assertIn("9-27 of 28 ↓", scr.text())
        _ed, scr = self.run_editor("$", *[K.KEY_DOWN] * 100, rows=32)  # stops at the last day
        self.assertIn("❯ Thu 05/11", scr.text())
        self.assertIn("10-28 of 28 ↑", scr.text())

    def test_g_sets_the_budgets(self):
        _ed, scr = self.run_editor("$", "g")
        self.assertEqual(scr.highlighted(header=True)[0], "Settings")
        self.assertIn("❯ Day", scr.text())
        ed, _scr = self.run_editor("$", "g", K.KEY_RIGHT, ESC)
        self.assertEqual(ed.cfg["budget_day"], 1)

    def test_mouse(self):
        ed, scr = self.run_editor("$")
        x, y = find(scr, " Models ")
        x, y = find(scr, "Tue 01/12")  # in the list
        ed, scr = self.run_editor("$", click(find(scr, " Models ")[0] + 2, find(scr, " Models ")[1]))
        self.assertEqual(self.tab(scr), ["Models"])
        ed, scr = self.run_editor("$", click(x, y))
        self.assertIn("── Tue 01/12 ──", scr.text())
        ed, scr = self.run_editor("$", click(x, y, double=True))
        self.assertIn("── Tue 01/12 ──", scr.text())
        ed, scr = self.run_editor("$", wheel(), wheel())
        self.assertIn("── Mon 30/11 ──", scr.text())
        ed, scr = self.run_editor("$", wheel(), wheel(down=False))
        self.assertIn("── Wed 02/12 ──", scr.text())
        x, y = find(scr, "g set the budgets")
        ed, scr = self.run_editor("$", click(x, y))
        self.assertEqual(scr.highlighted(header=True)[0], "Settings")
        x, y = find(scr, "Themes")
        ed, scr = self.run_editor("$", click(x + 1, y))  # another tab
        self.assertEqual(scr.highlighted(header=True)[0], "Themes")

    def test_narrow(self):
        # no room for the pane: the picked row's details are on the message line
        _ed, scr = self.run_editor("$", cols=80, rows=24)
        self.assertNotIn("── Wed 02/12", scr.text())
        self.assertIn("Wed 02/12 · $3.50 · /w/app $3.00, /w/site $0.50 · Opus 5.5 $3.50", self.lines(scr)[-3])
        # the view's own keys stay before tab and ? (the header shows the views, ? works without its hint)
        self.assertEqual(self.lines(scr)[-1].strip(), "←→ days · projects · models   ↑↓ pick a day   g budgets   esc back")
        _ed, scr = self.run_editor("$", cols=60, rows=16)
        self.assertIn(" Days ", scr.text())
        self.assertIn("❯ Wed 02/12", scr.text())

    def test_empty(self):
        ccbar.write_json(ccbar.HISTORY, {"days": {}, "projects": {}, "models": {}, "sessions": {}})
        _ed, scr = self.run_editor("$")
        self.assertIn("No usage yet", scr.text())
        _ed, scr = self.run_editor("$", K.KEY_DOWN, K.KEY_RIGHT, K.KEY_DOWN)  # nothing to pick: no crash
        self.assertIn("No usage yet", scr.text())
        ccbar.write_json(ccbar.HISTORY, {"days": {"2026-10-01": 1.0}, "projects": {"/w/old": {"2026-10-01": 1.0}},
                                         "models": {}, "sessions": {}})
        _ed, scr = self.run_editor("$")
        self.assertIn("No spending in the last 28 days.", scr.text())
        _ed, scr = self.run_editor("$", K.KEY_RIGHT)
        self.assertIn("No spending in the last 28 days.", scr.text())


if __name__ == "__main__":
    unittest.main()
