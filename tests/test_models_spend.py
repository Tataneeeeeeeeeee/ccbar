"""Spending per model: the history per model, Spent for this model, ccbar usage --models."""
import io
import unittest
from contextlib import redirect_stdout
from unittest import mock

from .helpers import NOW, ccbar, isolated, plain, render
from .test_usage import session


def on(model, sid, cost, model_id=None):
    d = session(sid, cost)
    d["model"] = {"display_name": model, "id": model_id or model.lower().replace(" ", "-")}
    return d


class Recording(unittest.TestCase):
    def setUp(self):
        cm = isolated()
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)

    def test_per_model(self):
        ccbar.record_usage(on("Opus 5.5", "a", 1.0), NOW)
        ccbar.record_usage(on("Opus 5.5", "a", 1.5), NOW + 60)
        ccbar.record_usage(on("Sonnet 5.5", "a", 1.75), NOW + 120)  # switched model: what follows goes there
        ccbar.record_usage({"session_id": "b", "cost": {"total_cost_usd": 0.5}, "model": {"id": "claude-x"}}, NOW)
        h = ccbar.read_history()
        self.assertEqual(h["models"], {"Opus 5.5": {"2026-12-02": 1.5}, "Sonnet 5.5": {"2026-12-02": 0.25},
                                       "claude-x": {"2026-12-02": 0.5}})
        self.assertEqual(h["days"], {"2026-12-02": 2.25})

    def test_without_a_model_and_old_days(self):
        ccbar.record_usage(session("a", 1.0), NOW)
        self.assertEqual(ccbar.read_history()["models"], {})
        ccbar.record_usage(on("Old 1", "b", 1.0), NOW - 500 * 86400)
        ccbar.record_usage(on("Opus 5.5", "c", 1.0), NOW)
        self.assertEqual(list(ccbar.read_history()["models"]), ["Opus 5.5"])


class Element(unittest.TestCase):
    HISTORY = {"days": {"2026-12-02": 9}, "sessions": {}, "projects": {},
               "models": {"Opus 5.5": {"2026-12-01": 4, "2026-12-02": 6.5}, "Sonnet 5.5": {"2026-12-02": 2.5}}}

    def render_spent(self, data, **opts):
        cfg = {"budget_day": 2, "lines": [ccbar.make_line([dict({"type": "spent", "scope": "model"}, **opts)])]}
        with isolated():
            ccbar.write_json(ccbar.HISTORY, self.HISTORY)
            return plain(render(cfg, 100, data)).strip()

    def test_this_model(self):
        self.assertEqual(self.render_spent(on("Opus 5.5", "x", 1)), "Opus 5.5 today $6.50")  # no budget bar
        self.assertEqual(self.render_spent(on("Opus 5.5", "x", 1), period="week"), "Opus 5.5 this week $10.50")
        self.assertEqual(self.render_spent(on("Haiku 5.5", "x", 1)), "Haiku 5.5 today $0.00")
        self.assertEqual(self.render_spent(session("x", 1)), "")  # no model: nothing

    def test_sample(self):
        cfg = {"lines": [ccbar.make_line([{"type": "spent", "scope": "model"}])]}
        self.assertEqual(plain(render(cfg, 100)).strip(), "Opus 5.5 today $8.20")


class UsageCommand(unittest.TestCase):
    def test_models(self):
        with isolated():
            ccbar.write_json(ccbar.HISTORY, Element.HISTORY)
            with mock.patch("time.time", return_value=float(NOW)), redirect_stdout(io.StringIO()) as out:
                ccbar.cmd_usage(["--models"])
        lines = plain(out.getvalue()).splitlines()
        self.assertEqual(lines[0].split()[0], "model")
        self.assertEqual(lines[1].split(), ["Opus", "5.5", "$6.50", "$10.50", "$10.50"])
        self.assertEqual(lines[2].split(), ["Sonnet", "5.5", "$2.50", "$2.50", "$2.50"])


if __name__ == "__main__":
    unittest.main()
