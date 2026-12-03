"""Context forecast: when the context window fills up at the current pace."""
import unittest

from .helpers import NOW, ccbar, isolated, plain, render

MIN = 60


def climb(start, per_minute, minutes, end=NOW):
    """A point a minute up to `end`, from `start`% climbing `per_minute`."""
    return [[end - (minutes - k) * MIN, start + per_minute * k, 1.0, 50, 20] for k in range(minutes)]


class Forecast(unittest.TestCase):
    def test_pace(self):
        points = climb(40, 2, 10) + [[NOW, 60, 1, 50, 20]]  # 2% a minute, 40% left
        self.assertAlmostEqual(ccbar.context_forecast(points, NOW), 20)

    def test_since_the_last_compaction(self):
        before = climb(10, 8, 10, end=NOW - 5 * MIN)  # fast, then compacted
        after = climb(20, 1, 5) + [[NOW, 25, 1, 50, 20]]
        self.assertAlmostEqual(ccbar.context_forecast(before + after, NOW), 75)

    def test_last_30_minutes_only(self):
        old = climb(0, 0.1, 60, end=NOW - 30 * MIN)
        recent = climb(50, 1, 20) + [[NOW, 70, 1, 50, 20]]
        self.assertAlmostEqual(ccbar.context_forecast(old + recent, NOW), 30)

    def test_none(self):
        self.assertIsNone(ccbar.context_forecast(climb(40, 2, 2), NOW))  # too few points
        self.assertIsNone(ccbar.context_forecast([[NOW - 100, 40], [NOW - 50, 41], [NOW, 42]], NOW))  # < 3 min
        self.assertIsNone(ccbar.context_forecast(climb(40, 0, 10), NOW))  # flat
        self.assertIsNone(ccbar.context_forecast(climb(40, -1, 10), NOW))  # going down
        self.assertIsNone(ccbar.context_forecast(climb(10, 0.05, 20), NOW))  # beyond 4 hours
        self.assertIsNone(ccbar.context_forecast(climb(96, 1, 10), NOW))  # full already
        self.assertIsNone(ccbar.context_forecast([[NOW, None], [NOW, None]], NOW))

    def test_format(self):
        self.assertEqual([ccbar.fmt_minutes(m) for m in (0.2, 14.6, 60, 75)], ["1 min", "15 min", "1h00", "1h15"])


class Element(unittest.TestCase):
    def render_ctx(self, points, pct):
        data = {"session_id": "s", "context_window": {"used_percentage": pct, "context_window_size": 200000},
                "cost": {"total_cost_usd": 1}}
        cfg = {"lines": [ccbar.make_line([{"type": "context", "forecast": True, "width": 0, "show_tokens": False}])]}
        with isolated():
            ccbar.write_json(ccbar.HISTORY, {"days": {}, "sessions": {"s": {"cost": 1, "seen": NOW, "points": points}}})
            return render(cfg, 80, data)

    def test_with_the_live_value(self):
        out = self.render_ctx(climb(40, 2, 10), 60)  # the live 60% ends the series
        self.assertEqual(plain(out).strip(), "60% → full ~20 min")
        self.assertIn("\033[33m→ full", out)  # yellow under 30 minutes

    def test_red_soon(self):
        out = self.render_ctx(climb(70, 2, 10), 90)
        self.assertEqual(plain(out).strip(), "90% → full ~5 min")
        self.assertIn("\033[31m→ full", out)

    def test_quiet_when_far(self):
        out = self.render_ctx(climb(10, 1, 10), 20)
        self.assertEqual(plain(out).strip(), "20% → full ~1h20")
        self.assertNotIn("\033[33m→", out)

    def test_nothing_without_history(self):
        self.assertEqual(plain(self.render_ctx([], 60)).strip(), "60%")

    def test_off_by_default_and_sample(self):
        self.assertNotIn("→", plain(render({"lines": [ccbar.make_line([{"type": "context"}])]}, 80)))
        cfg = {"lines": [ccbar.make_line([{"type": "context", "forecast": True}])]}
        self.assertIn("→ full ~38 min", plain(render(cfg, 80)))


if __name__ == "__main__":
    unittest.main()
