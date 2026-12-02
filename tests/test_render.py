"""Snapshot tests: every built-in preset, rendered with the sample data at several widths."""
import os
import unittest

from .helpers import ROOT, ccbar, plain, preset, render

GOLDEN = os.path.join(ROOT, "tests", "golden")
WIDTHS = (60, 90, 140)
UPDATE = os.environ.get("UPDATE_GOLDEN") == "1"


class Snapshots(unittest.TestCase):
    def check(self, name, text):
        path = os.path.join(GOLDEN, name)
        if UPDATE or not os.path.exists(path):
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            if not UPDATE:
                self.fail(f"new snapshot written: {name} (check it, then commit it)")
            return
        with open(path, encoding="utf-8") as f:
            expected = f.read()
        self.assertEqual(expected, text, f"{name} changed (UPDATE_GOLDEN=1 to accept)")

    def test_presets(self):
        for name in ccbar.BUILTIN_PRESETS:
            for width in WIDTHS:
                with self.subTest(preset=name, width=width):
                    self.check(f"{name}-{width}.txt", plain(render(preset(name), width)))

    def test_colors(self):
        # ANSI escapes kept: catches color, style, background and link regressions
        self.check("default-90.ansi", render(preset("default"), 90))

    def test_every_element(self):
        cfg = {"lines": [ccbar.make_line([{"type": k}]) for k in ccbar.MODULES
                         if k not in ("newline", "cmd", "clock")]}
        self.check("elements-90.txt", plain(render(cfg, 90)))


class Invariants(unittest.TestCase):
    def test_framed_rows_fill_the_width(self):
        for width in WIDTHS:
            for row in plain(render(preset("framed"), width)).splitlines():
                with self.subTest(width=width, row=row):
                    self.assertEqual(ccbar.text_width(row), width)

    def test_right_zone_is_flush_right(self):
        cfg = {"lines": [ccbar.make_line([{"type": "model"}], [], [{"type": "cost"}])]}
        row = plain(render(cfg, 50)).rstrip("\n")
        self.assertTrue(row.startswith("Opus 5.5"))
        self.assertTrue(row.endswith("$1.84"))
        self.assertEqual(ccbar.text_width(row), 50)

    def test_center_zone_is_centered(self):
        cfg = {"lines": [ccbar.make_line([], [{"type": "text", "text": "abcd"}], [])]}
        row = plain(render(cfg, 20)).rstrip("\n")
        self.assertEqual(row, ccbar.BLANK + " " * 7 + "abcd")

    def test_rules_share_the_free_space(self):
        cfg = {"lines": [ccbar.make_line([{"type": "rule"}, {"type": "model"}, {"type": "rule"}])]}
        row = plain(render(cfg, 40)).rstrip("\n")
        self.assertEqual(ccbar.text_width(row), 40)
        left, right = row.split(" Opus 5.5 ")
        self.assertLessEqual(abs(len(left) - len(right)), 1)

    def test_line_break_and_blank_line(self):
        cfg = {"lines": [ccbar.make_line([{"type": "model"}, {"type": "newline"}, {"type": "newline"},
                                          {"type": "cost"}])]}
        self.assertEqual(plain(render(cfg, 40)).splitlines(), ["Opus 5.5", ccbar.BLANK, "$1.84"])

    def test_missing_data_hides_elements(self):
        cfg = {"lines": [ccbar.make_line([{"type": "model"}, {"type": "quota_5h"}, {"type": "cost"}])]}
        self.assertEqual(plain(render(cfg, 60, data={"model": {"display_name": "Haiku"}})), "Haiku\n")

    def test_empty_input_renders_nothing_for_data_lines(self):
        self.assertEqual(render(preset("default"), 80, data={"x": 1}).strip(), "")


if __name__ == "__main__":
    unittest.main()
