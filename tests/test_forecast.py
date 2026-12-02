import unittest

from .helpers import NOW, ccbar, plain, render

H = 3600
WINDOW = 5 * H


class Forecast(unittest.TestCase):
    def test_hits_the_limit_before_the_reset(self):
        # 63% in 3h01 of a 5h window, reset in 1h59: 100% after 1h46 more
        kind, when = ccbar.forecast(63, NOW + 7140, NOW, WINDOW)
        self.assertEqual(kind, "full")
        self.assertAlmostEqual(when - NOW, 37 / (63 / 10860), places=3)

    def test_projected_usage_at_the_reset(self):
        # 27% in 3.5 days of a week, reset in 3.5 days: 54% at the reset
        kind, pct = ccbar.forecast(27, NOW + 300_000, NOW, 7 * 86400)
        self.assertEqual(kind, "end")
        self.assertAlmostEqual(pct, 27 + 27 / 304_800 * 300_000, places=6)

    def test_nothing_when_it_means_little(self):
        self.assertIsNone(ccbar.forecast(5, NOW + WINDOW - 60, NOW, WINDOW))  # window just started
        self.assertIsNone(ccbar.forecast(0, NOW + H, NOW, WINDOW))  # nothing used
        self.assertIsNone(ccbar.forecast(100, NOW + H, NOW, WINDOW))  # already full
        self.assertIsNone(ccbar.forecast(50, NOW - 10, NOW, WINDOW))  # reset already passed

    def quota_row(self, used, resets_in, **opts):
        data = {"rate_limits": {"five_hour": {"used_percentage": used, "resets_at": NOW + resets_in}}}
        item = dict({"type": "quota_5h", "forecast": True, "width": 0, "reset": False, "remaining": False}, **opts)
        return plain(render({"lines": [ccbar.make_line([item])]}, 80, data=data)).strip()

    def test_rendering(self):
        self.assertEqual(self.quota_row(63, 7140), "5h 63% ⚠ full 15:46")  # NOW is 14:00 UTC, full in 1h46
        self.assertEqual(self.quota_row(20, 2 * H), "5h 20% → 33%")
        self.assertEqual(self.quota_row(20, 2 * H, forecast=False), "5h 20%")

    def test_projected_color_follows_the_thresholds(self):
        data = {"rate_limits": {"five_hour": {"used_percentage": 40, "resets_at": NOW + 2 * H}}}
        item = {"type": "quota_5h", "forecast": True, "width": 0, "reset": False, "remaining": False, "pct": False}
        out = render({"lines": [ccbar.make_line([item])]}, 80, data=data)
        self.assertIn(ccbar.ansi_code("yellow", 30) + "→ 67%", out)  # 40% now (green), 67% at reset (yellow)


class CostRate(unittest.TestCase):
    def row(self, cost, ms):
        data = {"cost": {"total_cost_usd": cost, "total_duration_ms": ms}}
        return plain(render({"lines": [ccbar.make_line([{"type": "burn"}])]}, 40, data=data)).strip()

    def test_cost_per_hour(self):
        self.assertEqual(self.row(1.84, 1_520_000), "$4.36/h")
        self.assertEqual(self.row(3, 2 * 3_600_000), "$1.50/h")

    def test_hidden_during_the_first_minute(self):
        self.assertEqual(self.row(0.05, 30_000), "")


if __name__ == "__main__":
    unittest.main()
