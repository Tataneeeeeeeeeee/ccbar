"""The Trend element: a sparkline of a value over the session, from the usage history."""
import unittest

from .helpers import NOW, ccbar, isolated, plain, render
from .test_usage import session


def trend(**opts):
    return {"lines": [ccbar.make_line([dict({"type": "trend"}, **opts)])]}


class Pieces(unittest.TestCase):
    def test_values(self):
        points = [[0, 10, 1.0, 50, 20], [60, 20, 1.5, None, 21], [120, 30, 1.5, 70, 22]]
        self.assertEqual(ccbar.trend_values(points, "context"), [10, 20, 30])
        self.assertEqual(ccbar.trend_values(points, "quota_5h"), [50, 70])  # missing values skipped
        self.assertEqual(ccbar.trend_values(points, "burn"), [30.0, 0.0])  # $0.50 in a minute = $30/h

    def test_downsample_and_sparkline(self):
        self.assertEqual(ccbar.downsample([1, 2, 3, 4, 5, 6], 3), [1.5, 3.5, 5.5])
        self.assertEqual(ccbar.downsample([1, 2], 5), [1, 2])
        self.assertEqual(ccbar.sparkline([0, 50, 100], 100), "▁▅█")
        self.assertEqual(ccbar.sparkline([1, 2, 4]), "▃▅█")  # scaled to the highest: 8 levels
        self.assertEqual(ccbar.sparkline([0, 0]), "▁▁")


class Element(unittest.TestCase):
    def render_with(self, points, cfg, current):
        with isolated():
            ccbar.write_json(ccbar.HISTORY, {"days": {}, "sessions": {"s": {"cost": 1, "seen": NOW, "points": points}}})
            return render(cfg, 80, session("s", current["cost"], ctx=current["ctx"], q5=current["q5"]))

    def test_context_over_the_session_with_the_live_value(self):
        points = [[NOW - 600 + 60 * k, 10 * k, 1.0, 50, 20] for k in range(9)]  # 0% → 80%
        out = self.render_with(points, trend(show_value=True), {"cost": 2, "ctx": 90, "q5": 60})
        self.assertEqual(plain(out).strip(), "ctx ▁▁▂▃▄▅▅▆▇█ 90%")
        self.assertIn("\033[31m", out)  # 90%: red

    def test_points_option(self):
        points = [[NOW - 6000 + 60 * k, k, 1.0, 50, 20] for k in range(100)]
        out = plain(self.render_with(points, trend(points=6, show_name=False), {"cost": 1, "ctx": 99, "q5": 1}))
        self.assertEqual(len(out.strip()), 6)

    def test_cost_rate(self):
        points = [[NOW - 180, 10, 1.0, 50, 20], [NOW - 120, 10, 1.1, 50, 20], [NOW - 60, 10, 1.3, 50, 20]]
        out = self.render_with(points, trend(metric="burn", show_value=True), {"cost": 1.4, "ctx": 10, "q5": 50})
        self.assertEqual(plain(out).strip(), "$/h ▅█▄ $6.00/h")
        self.assertIn("\033[33m", out)  # yellow

    def test_too_little_history(self):
        self.assertEqual(plain(self.render_with([], trend(), {"cost": 1, "ctx": 10, "q5": 1})), "")

    def test_sample(self):
        self.assertEqual(plain(render(trend(metric="quota_5h", show_value=True), 80)).strip(), "5h ▂▂▃▃▄▄▄▅▅▅▅▆ 63%")


if __name__ == "__main__":
    unittest.main()
