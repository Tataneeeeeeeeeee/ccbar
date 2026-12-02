"""Spending per project: the history per folder, Spent for this project, ccbar usage --projects."""
import io
import unittest
from contextlib import redirect_stdout
from unittest import mock

from .helpers import NOW, ccbar, isolated, plain, render
from .test_usage import session


def in_project(sid, cost, project, cwd=None):
    d = session(sid, cost)
    d["workspace"] = {"project_dir": project, "current_dir": cwd or project}
    return d


class Recording(unittest.TestCase):
    def setUp(self):
        cm = isolated()
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)

    def test_per_project(self):
        ccbar.record_usage(in_project("a", 1.0, "/w/app"), NOW)
        ccbar.record_usage(in_project("a", 1.5, "/w/app", "/w/app/src"), NOW + 60)  # cd inside: same project
        ccbar.record_usage(in_project("b", 2.0, "/w/site/"), NOW + 120)
        ccbar.record_usage({"session_id": "c", "cost": {"total_cost_usd": 0.5}, "cwd": "/w/old"}, NOW + 180)
        h = ccbar.read_history()
        self.assertEqual(h["projects"], {"/w/app": {"2026-12-02": 1.5}, "/w/site": {"2026-12-02": 2.0},
                                         "/w/old": {"2026-12-02": 0.5}})
        self.assertEqual(h["days"], {"2026-12-02": 4.0})  # the total is unchanged

    def test_without_a_folder(self):
        ccbar.record_usage(session("a", 1.0), NOW)
        self.assertEqual(ccbar.read_history()["projects"], {})

    def test_old_days_are_dropped(self):
        ccbar.record_usage(in_project("a", 1.0, "/w/gone"), NOW - 500 * 86400)
        ccbar.record_usage(in_project("b", 1.0, "/w/app"), NOW)
        self.assertEqual(list(ccbar.read_history()["projects"]), ["/w/app"])


class Element(unittest.TestCase):
    HISTORY = {"days": {"2026-12-01": 9, "2026-12-02": 5}, "sessions": {},
               "projects": {"/w/app": {"2026-12-01": 2, "2026-12-02": 1.25}, "/w/site": {"2026-12-02": 3.75}}}

    def render_spent(self, data, **opts):
        cfg = {"budget_day": 2, "lines": [ccbar.make_line([dict({"type": "spent", "scope": "project"}, **opts)])]}
        with isolated():
            ccbar.write_json(ccbar.HISTORY, self.HISTORY)
            return plain(render(cfg, 100, data)).strip()

    def test_this_project(self):
        self.assertEqual(self.render_spent(in_project("x", 1, "/w/app")), "project today $1.25")  # no budget bar
        self.assertEqual(self.render_spent(in_project("x", 1, "/w/app"), period="week"), "project this week $3.25")
        self.assertEqual(self.render_spent(in_project("x", 1, "/w/new")), "project today $0.00")
        self.assertEqual(self.render_spent(session("x", 1)), "")  # no folder: nothing to show

    def test_sample(self):
        cfg = {"lines": [ccbar.make_line([{"type": "spent", "scope": "project"}])]}
        self.assertEqual(plain(render(cfg, 100)).strip(), "project today $3.20")


class UsageCommand(unittest.TestCase):
    def test_table(self):
        h = {"days": {"2026-12-02": 1}, "sessions": {}, "projects": {
            ccbar.HOME + "/code/app": {"2026-11-20": 10, "2026-12-02": 1.5},
            "/srv/site": {"2026-12-01": 4},
            "/srv/older": {"2026-11-03": 7}}}  # nothing this month: left out
        with redirect_stdout(io.StringIO()) as out:
            ccbar.usage_by_project(h, NOW)
        lines = plain(out.getvalue()).splitlines()
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[1].split(), ["/srv/site", "·", "$4.00", "$4.00"])  # most expensive first
        self.assertEqual(lines[2].split(), ["~/code/app", "$1.50", "$1.50", "$1.50"])

    def test_flag(self):
        with isolated():
            ccbar.write_json(ccbar.HISTORY, Element.HISTORY)
            with mock.patch("time.time", return_value=float(NOW)), redirect_stdout(io.StringIO()) as out:
                ccbar.cmd_usage(["--projects"])
        self.assertIn("/w/site", out.getvalue())
        self.assertNotIn("█", out.getvalue())


if __name__ == "__main__":
    unittest.main()
