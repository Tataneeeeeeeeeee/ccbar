"""The "show from" option: an element appears only once its value reaches a threshold."""
import copy
import unittest

from .helpers import ccbar, plain, render


def one(item, data=None):
    cfg = {"lines": [ccbar.make_line([item])]}
    return plain(render(cfg, 100, data)).strip()


class ShowFrom(unittest.TestCase):
    # sample values: 5h 63%, 7d 27%, spend 12%, context 42%, cache 91%, cost $1.84, 25.3 min,
    # api 10.2 min, 162.2k tokens, 179 lines, $4.36/h
    CASES = [
        ("quota_5h", 63, 64), ("quota_7d", 27, 28), ("spend", 12, 13), ("context", 42, 43),
        ("cache", 91, 92), ("cost", 1.84, 1.85), ("burn", 4, 5), ("duration", 25, 26),
        ("api_duration", 10, 11), ("tokens", 162, 163), ("lines", 179, 180),
    ]

    def test_each_kind_of_value(self):
        for kind, shown, hidden in self.CASES:
            with self.subTest(element=kind):
                self.assertTrue(one({"type": kind}), "renders without a condition")
                self.assertTrue(one({"type": kind, "show_from": shown}), f"shown at {shown}")
                self.assertEqual(one({"type": kind, "show_from": hidden}), "", f"hidden at {hidden}")

    def test_zero_and_bad_values_mean_always(self):
        for value in (0, None, "", "abc", -3):
            self.assertTrue(one({"type": "cost", "show_from": value}), value)

    def test_missing_value_hides(self):
        data = ccbar.sample_data()
        del data["rate_limits"]
        self.assertEqual(one({"type": "quota_5h", "show_from": 1}, data), "")

    def test_cost_rate_needs_a_minute(self):
        data = copy.deepcopy(ccbar.sample_data())
        data["cost"]["total_duration_ms"] = 30_000
        self.assertEqual(one({"type": "burn", "show_from": 0.01}, data), "")

    def test_only_elements_with_a_value_have_the_option(self):
        self.assertEqual(set(k for k, m in ccbar.MODULES.items() if "show_from" in m["opts"]), set(ccbar.METRICS))
        self.assertNotIn("show_from", ccbar.MODULES["model"]["opts"])

    def test_hidden_element_takes_its_separator(self):
        cfg = {"lines": [ccbar.make_line([{"type": "model"}, {"type": "quota_7d", "show_from": 50},
                                          {"type": "cost"}])]}
        self.assertEqual(plain(render(cfg, 100)).strip(), "Opus 5.5 | $1.84")

    def test_editor_placeholder_names_the_condition(self):
        self.assertEqual(ccbar.placeholder_name({"type": "cost", "show_from": 1}), "Cost ≥ 1 $")
        self.assertEqual(ccbar.placeholder_name({"type": "quota_7d", "show_from": 50}), "Weekly quota ≥ 50 %")
        self.assertEqual(ccbar.placeholder_name({"type": "burn", "show_from": 2.5}), "Cost rate ≥ 2.5 $/h")
        self.assertEqual(ccbar.placeholder_name({"type": "cost"}), "Cost")

    def test_value_display(self):
        self.assertEqual(ccbar.fmt_value("show_from", "num", 0), "always")
        self.assertEqual(ccbar.fmt_value("show_from", "num", 1.5), "1.5")
        self.assertEqual(ccbar.fmt_value("show_from", "num", 50), "50")


if __name__ == "__main__":
    unittest.main()
