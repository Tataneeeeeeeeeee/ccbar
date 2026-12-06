"""The editor's usage view ($): the last days, then per project and per model."""
import datetime
import os
import unittest
from unittest import mock

from .fake_curses import ESC, K, click, wheel
from .helpers import NOW, ccbar, plain, render
from .test_editor import EditorTest

# Wed 2026-12-02 is today; Mon 30/11 starts the week
HISTORY = {
    "days": {"2026-12-02": 3.5, "2026-12-01": 7.0, "2026-11-30": 1.25, "2026-11-20": 2.0},
    "projects": {"/w/app": {"2026-12-02": 3.0, "2026-12-01": 7.0}, "/w/site": {"2026-12-02": 0.5, "2026-11-20": 2.0}},
    "models": {"Opus 5.5": {"2026-12-02": 3.5, "2026-12-01": 7.0}, "Haiku 5.5": {"2026-12-01": 1.25}},
    "sessions": {},
}


def text(segs):
    return "".join(s[0] for s in segs)


class View(unittest.TestCase):
    def view(self, tab, cfg=None, **kw):
        return ccbar.usage_view(HISTORY, NOW, tab, ccbar.normalize_config(dict(cfg or {})), **kw)

    def test_summary(self):
        summary, _rows = self.view("days")
        self.assertEqual(text(summary), "today $3.50   week $11.75   month $10.50")  # 30/11 is last month
        self.assertEqual({s[1] for s in summary if s[0].startswith("$")}, {"gold"})

    def test_summary_against_budgets(self):
        summary, _rows = self.view("days", {"budget_day": 5, "budget_week": 12, "budget_month": 100})
        self.assertEqual(text(summary), "today $3.50/$5   week $11.75/$12   month $10.50/$100")
        colors = [s[1] for s in summary if s[0].startswith("$") and "/" not in s[0]]
        self.assertEqual(colors, ["yellow", "red", "green"])  # 70%, 98%, 12%

    def test_days(self):
        _summary, rows = self.view("days", width=60, days=4)
        lines = [text(r) for r in rows]
        self.assertEqual(len(lines), 4)
        self.assertTrue(lines[0].startswith("Wed 02/12"))  # today first
        self.assertTrue(lines[0].endswith("$3.50"))
        self.assertTrue(lines[3].startswith("Sun 29/11") and lines[3].endswith("·"))
        bars = [line.count("█") for line in lines]
        self.assertEqual(bars[1], 60 - 22)  # the most expensive day fills the bar
        self.assertEqual(bars[0], round(3.5 / 7 * 38))
        self.assertEqual({len(line) for line in lines}, {60})  # every row as wide
        self.assertEqual(rows[0][0][2], "bold")

    def test_projects_and_models(self):
        _summary, rows = self.view("projects", width=60)
        lines = [text(r).split() for r in rows]
        self.assertEqual(lines[0], ["project", "today", "week", "month"])
        self.assertEqual(lines[1], ["/w/app", "$3.00", "$10.00", "$10.00"])  # the most this month first
        self.assertEqual(lines[2], ["/w/site", "$0.50", "$0.50", "$0.50"])  # 20/11 is last month
        _summary, rows = self.view("models", width=60)
        self.assertEqual([text(r).split()[:2] for r in rows[1:]], [["Opus", "5.5"], ["Haiku", "5.5"]])
        self.assertEqual(text(rows[2]).split()[2:], ["·", "$1.25", "$1.25"])

    def test_home_and_long_names(self):
        h = dict(HISTORY, projects={ccbar.HOME + "/code/" + "x" * 80: {"2026-12-02": 1.0}})
        _summary, rows = ccbar.usage_view(h, NOW, "projects", ccbar.normalize_config({}), width=60)
        name = text(rows[1])[:60 - 33]
        self.assertTrue(name.startswith("…") and name.rstrip().endswith("xxx"), name)
        self.assertEqual(len(text(rows[1])), 60)

    def test_short_home(self):
        self.assertEqual(ccbar.short_home(ccbar.HOME + "/code/app"), "~/code/app")
        self.assertEqual(ccbar.short_home(ccbar.HOME + os.sep + "notes"), "~" + os.sep + "notes")
        self.assertEqual(ccbar.short_home(ccbar.HOME), "~")
        self.assertEqual(ccbar.short_home(ccbar.HOME + "x/app"), ccbar.HOME + "x/app")  # another folder

    def test_empty(self):
        empty = {"days": {}, "projects": {}, "models": {}, "sessions": {}}
        _summary, rows = ccbar.usage_view(empty, NOW, "days", ccbar.normalize_config({}))
        self.assertIn("No usage yet", text(rows[0]))
        h = dict(HISTORY, projects={"/w/old": {"2026-10-01": 1.0}})
        _summary, rows = ccbar.usage_view(h, NOW, "projects", ccbar.normalize_config({}))
        self.assertEqual(text(rows[0]), "No spending this month.")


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
            _summary, rows = ccbar.usage_view(HISTORY, NOW, "days", ccbar.normalize_config({}))
        self.assertEqual([text(r)[:10] for r in rows[:3]], ["mer. 02/12", "mar. 01/12", "lun. 30/11"])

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

    def test_open_switch_and_close(self):
        ed, scr = self.run_editor("$")
        screen = plain(scr.text())
        for expected in ("Usage", "Days", "Projects", "Models", "today $3.50", "Wed 02/12", "esc close"):
            self.assertIn(expected, screen)
        self.assertEqual([h for h in scr.highlighted() if h in ("Days", "Projects", "Models")], ["Days"])
        ed, scr = self.run_editor("$", K.KEY_RIGHT)
        self.assertIn("/w/app", scr.text())
        self.assertEqual([h for h in scr.highlighted() if h in ("Days", "Projects", "Models")], ["Projects"])
        ed, scr = self.run_editor("$", K.KEY_LEFT)
        self.assertIn("Opus 5.5", scr.text())
        self.assertIn("Haiku 5.5", scr.text())
        for close in (ESC, "q", "$"):
            ed, scr = self.run_editor("$", close)
            self.assertNotIn("esc close", scr.text())
            self.assertFalse(ed.dirty())

    def test_scroll(self):  # a screen too short for the 28 days
        ed, scr = self.run_editor("$", rows=32)
        first = [line for line in scr.text().splitlines() if "/12" in line or "/11" in line]
        self.assertIn("Wed 02/12", first[0])
        self.assertIn("1-", scr.text())  # the position in the list
        ed, scr = self.run_editor("$", K.KEY_DOWN, K.KEY_DOWN, rows=32)
        rows = [line for line in scr.text().splitlines() if "/12" in line or "/11" in line]
        self.assertIn("Mon 30/11", rows[0])
        self.assertIn("3-17/28", scr.text())
        ed, scr = self.run_editor("$", K.KEY_NPAGE, K.KEY_NPAGE, K.KEY_PPAGE, rows=32)  # the last page, then back
        self.assertIn("1-15/28", scr.text())
        ed, scr = self.run_editor("$", *[K.KEY_DOWN] * 100, rows=32)  # stops at the last day
        rows = [line for line in scr.text().splitlines() if "/11" in line]
        self.assertIn("Thu 05/11", rows[-1])

    def test_mouse(self):
        ed, scr = self.run_editor("$")
        y = next(i for i, line in enumerate(scr.text().splitlines()) if " Models " in line)
        x = scr.text().splitlines()[y].index(" Models ") + 2
        ed, scr = self.run_editor("$", click(x, y))
        self.assertEqual([h for h in scr.highlighted() if h in ("Days", "Projects", "Models")], ["Models"])
        ed, scr = self.run_editor("$", wheel(), rows=32)
        self.assertNotIn("Wed 02/12", scr.text())
        ed, scr = self.run_editor("$", click(0, y))  # outside: closes
        self.assertNotIn("esc close", scr.text())


if __name__ == "__main__":
    unittest.main()
