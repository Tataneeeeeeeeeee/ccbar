"""Per-element color thresholds: Yellow from / Red from, in the element's own unit."""
import re
import unittest

from .fake_curses import ENTER, K
from .helpers import ccbar, render
from .test_editor import EditorTest

GREEN, YELLOW, RED = "\033[32m", "\033[33m", "\033[31m"


def color_of(item, text):
    """The last color set before `text` in the rendered element."""
    out = render({"lines": [ccbar.make_line([item])]}, 100)
    codes = re.findall(r"\033\[3[0-9]m", out[:out.index(text)])
    return codes[-1] if codes else None


class Levels(unittest.TestCase):
    # sample: cost $1.84, cost rate $4.36/h, 5h 63%, 7d 27%, context 42%, spent today $12.40

    def test_dollars(self):
        cost = {"type": "cost"}
        self.assertEqual(color_of(dict(cost, warn_at=1, crit_at=5), "$1.84"), YELLOW)
        self.assertEqual(color_of(dict(cost, warn_at=1, crit_at=1.5), "$1.84"), RED)
        self.assertEqual(color_of(dict(cost, warn_at=2), "$1.84"), GREEN)
        self.assertEqual(color_of(dict(cost, crit_at=1), "$1.84"), RED)  # red alone
        self.assertEqual(color_of({"type": "burn", "warn_at": 4}, "$4.36/h"), YELLOW)
        self.assertEqual(color_of({"type": "spent", "crit_at": 10}, "$12.40"), RED)

    def test_percentages_replace_the_global_thresholds(self):
        self.assertEqual(color_of({"type": "quota_7d"}, "27%"), GREEN)  # global: 50 / 80
        self.assertEqual(color_of({"type": "quota_7d", "warn_at": 25}, "27%"), YELLOW)
        self.assertEqual(color_of({"type": "quota_5h", "crit_at": 60}, "63%"), RED)
        self.assertEqual(color_of({"type": "quota_5h", "warn_at": 70}, "63%"), GREEN)  # red stays global (80)
        out = render({"lines": [ccbar.make_line([{"type": "quota_7d", "warn_at": 25}])]}, 100)
        self.assertEqual(out.count(YELLOW), 2)  # the bar and the percentage

    def test_a_fixed_color_gives_way(self):
        self.assertEqual(color_of({"type": "context", "color": "blue", "crit_at": 40}, "42%"), RED)

    def test_off(self):
        for value in (0, None, "", "abc", -5):
            self.assertEqual(color_of({"type": "cost", "warn_at": value}, "$1.84"), YELLOW)  # its own color
            self.assertEqual(color_of({"type": "quota_7d", "crit_at": value}, "27%"), GREEN)

    def test_other_elements_keep_the_global_thresholds(self):
        cfg = {"lines": [ccbar.make_line([{"type": "quota_7d", "crit_at": 1}, {"type": "quota_5h"}])]}
        out = render(cfg, 120)
        self.assertEqual(re.findall(r"\033\[3[0-9]m", out[:out.index("27%")])[-1], RED)
        self.assertEqual(re.findall(r"\033\[3[0-9]m", out[:out.index("63%")])[-1], YELLOW)  # 50 / 80

    def test_which_elements(self):
        have = {k for k, m in ccbar.MODULES.items() if "warn_at" in m["opts"]}
        self.assertEqual(have, set(ccbar.METRICS) - {"cache", "lines"})


class EditorOptions(EditorTest):
    def test_labels_with_the_unit(self):
        self.write_config({"lines": [ccbar.make_line([{"type": "cost"}, {"type": "quota_7d"}])]})
        keys = [k for _t, group in ccbar.option_groups({"type": "cost"}) for k in group]
        down = [K.KEY_DOWN] * keys.index("warn_at")
        _ed, scr = self.run_editor(ENTER, *down)
        self.assertIn("Yellow from", scr.text())
        self.assertIn("Red from", scr.text())
        self.assertIn("0 turns that step off.", scr.text())
        _ed, scr = self.run_editor(ENTER, *down, ENTER)  # the prompt says the unit
        self.assertIn("Yellow from ($, 0 = never)", scr.text())
        keys = [k for _t, group in ccbar.option_groups({"type": "quota_7d"}) for k in group]
        _ed, scr = self.run_editor(K.KEY_RIGHT, ENTER, *[K.KEY_DOWN] * keys.index("warn_at"), ENTER)
        self.assertIn("Yellow from (%, 0 = global)", scr.text())
        ed, _scr = self.run_editor(ENTER, *down, K.KEY_DOWN, ENTER, "\x15", "1", "0", ENTER, "\x1b")
        self.assertEqual(ed.lines()[0]["left"][0]["crit_at"], 10)


if __name__ == "__main__":
    unittest.main()
