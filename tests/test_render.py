"""Snapshot tests: every built-in preset, rendered with the sample data at several widths."""
import os
import unittest
from unittest import mock

from .helpers import ROOT, ccbar, frozen_time, plain, preset, render

GOLDEN = os.path.join(ROOT, "tests", "golden")
WIDTHS = (40, 60, 90, 140)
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
                         if k not in ("newline", "cmd", "clock", "update")]}  # update: its sample follows the version
        self.check("elements-90.txt", plain(render(cfg, 90)))


class Narrow(unittest.TestCase):
    """Elements are hidden by their 'hide' level when a row does not fit."""

    def row(self, items, width, right=()):
        cfg = {"separator": " | ", "lines": [ccbar.make_line(items, [], list(right))]}
        return plain(render(cfg, width)).rstrip("\n")

    ITEMS = [{"type": "model"}, {"type": "effort", "hide": 2}, {"type": "cost", "hide": 1},
             {"type": "lines", "hide": 1}, {"type": "duration"}]

    def test_hides_level_1_then_2(self):
        full = "Opus 5.5 high | $1.84 | +156/-23 | 25m20s"
        self.assertEqual(self.row(self.ITEMS, len(full)), full)
        self.assertEqual(self.row(self.ITEMS, len(full) - 1), "Opus 5.5 high | 25m20s")
        self.assertEqual(self.row(self.ITEMS, 21), "Opus 5.5 | 25m20s")

    def test_level_0_is_never_hidden(self):
        self.assertEqual(self.row(self.ITEMS, 5), "Opus 5.5 | 25m20s")

    def test_right_zone_and_gap_count(self):
        right = [{"type": "pr", "hide": 1}]
        # "Opus 5.5" (8) + 2 columns between zones + "PR #42 ✓" (8) = 18
        self.assertEqual(self.row([{"type": "model"}], 18, right), "Opus 5.5  PR #42 ✓")
        self.assertEqual(self.row([{"type": "model"}], 17, right), "Opus 5.5")

    def test_rules_take_the_freed_space(self):
        items = [{"type": "model"}, {"type": "rule"}, {"type": "cost", "hide": 1}]
        row = self.row(items, 14)
        self.assertEqual(ccbar.text_width(row), 14)
        self.assertTrue(row.startswith("Opus 5.5 ─"))
        self.assertNotIn("$", row)

    def test_editor_view_keeps_everything(self):
        cfg = ccbar.normalize_config({"lines": [ccbar.make_line(self.ITEMS)]})
        with frozen_time():
            ctx = ccbar.Ctx(ccbar.sample_data(), cfg, "", True)
        placed, _cut = ccbar.layout_rows(ctx, cfg, cfg["lines"][0], 10, placeholders=True)[0]
        self.assertEqual(len([p for p in placed if p["ref"]]), len(self.ITEMS))
        placed, _cut = ccbar.layout_rows(ctx, cfg, cfg["lines"][0], 10, placeholders=False)[0]
        self.assertEqual(len([p for p in placed if p["ref"]]), 2)

    def test_each_element_is_rendered_once(self):
        # hiding lays the row out again, but must not run the elements again (a cmd element is a process)
        with mock.patch.object(ccbar, "render_item", side_effect=ccbar.render_item) as spy:
            self.row(self.ITEMS, 10)
        self.assertEqual(spy.call_count, len(self.ITEMS))


class ShrinkBars(unittest.TestCase):
    """Bars get narrower before anything is hidden, and get back what hiding frees."""

    QUOTA = {"type": "quota_5h", "reset": False, "remaining": False}

    def row(self, items, width):
        cfg = {"separator": " | ", "lines": [ccbar.make_line(items)]}
        return plain(render(cfg, width)).rstrip("\n")

    def bar_width(self, row):
        return sum(1 for ch in row if ch in "█░")

    def test_bars_shrink_before_hiding(self):
        items = [self.QUOTA, {"type": "cost", "hide": 1}]
        self.assertEqual(self.bar_width(self.row(items, 36)), 20)  # fits as is
        row = self.row(items, 30)
        self.assertEqual((self.bar_width(row), ccbar.text_width(row)), (14, 30))
        self.assertTrue(row.endswith("63% | $1.84"))

    def test_bars_take_back_what_hiding_frees(self):
        row = self.row([self.QUOTA, {"type": "cost", "hide": 1}], 20)
        self.assertNotIn("$", row)
        self.assertEqual((self.bar_width(row), ccbar.text_width(row)), (12, 20))

    def test_never_below_the_minimum(self):
        row = self.row([self.QUOTA], 5)
        self.assertEqual(self.bar_width(row), ccbar.BAR_MIN)

    def test_widest_first(self):
        self.assertEqual(ccbar._shrink_widths({"a": 20, "b": 8}, 10), {"a": 10, "b": 8})
        self.assertEqual(ccbar._shrink_widths({"a": 10, "b": 9}, 4), {"a": 7, "b": 8})
        self.assertEqual(ccbar._shrink_widths({"a": 6, "b": 6}, 5), {"a": 5, "b": 5})

    def lines(self, lines, width):
        cfg = {"separator": " | ", "lines": [ccbar.make_line(items) for items in lines]}
        return plain(render(cfg, width)).rstrip("\n").split("\n")

    def test_stacked_bars_keep_the_same_width(self):
        q7 = dict(self.QUOTA, type="quota_7d")
        # the 5h row is longer (cost after it), so on its own it would shrink more
        top, bottom = self.lines([[self.QUOTA, {"type": "cost"}], [q7]], 30)
        self.assertEqual(self.bar_width(top), self.bar_width(bottom))
        self.assertEqual(self.bar_width(top), 14)  # what the 5h row needs alone
        self.assertLessEqual(ccbar.text_width(top), 30)
        # wide enough: both at full width, nothing changes
        top, bottom = self.lines([[self.QUOTA, {"type": "cost"}], [q7]], 60)
        self.assertEqual((self.bar_width(top), self.bar_width(bottom)), (20, 20))

    def test_only_bars_of_the_same_full_width(self):
        q7 = dict(self.QUOTA, type="quota_7d", width=12)
        top, bottom = self.lines([[self.QUOTA, {"type": "cost"}], [q7]], 30)
        self.assertEqual((self.bar_width(top), self.bar_width(bottom)), (14, 12))  # 20 and 12: independent
        top, bottom = self.lines([[self.QUOTA, {"type": "cost"}, {"type": "cost"}], [q7]], 30)
        self.assertLess(self.bar_width(top), 12)  # the 5h bar gets narrower than 12: the 12-wide one stays
        self.assertEqual(self.bar_width(bottom), 12)

    def test_a_hidden_bar_does_not_count(self):
        hidden = dict(self.QUOTA, type="quota_7d", hide=1)
        top, bottom = self.lines([[self.QUOTA], [{"type": "model"}, hidden, {"type": "cost"}]], 30)
        self.assertNotIn("█", bottom)
        self.assertEqual(self.bar_width(top), 20)

    def test_each_element_is_rendered_once_when_nothing_shrinks(self):
        cfg = ccbar.normalize_config({"lines": [ccbar.make_line([self.QUOTA]), ccbar.make_line([self.QUOTA])]})
        calls = []
        real = ccbar.render_item
        with mock.patch.object(ccbar, "render_item", side_effect=lambda *a, **k: calls.append(1) or real(*a, **k)):
            render(cfg, 100)
        self.assertEqual(len(calls), 2)

    # Spent, today / this week / this month: their bar (10 columns by default) needs a budget to fill
    SPENT = [{"type": "spent"}, {"type": "spent", "period": "week", "hide": 1},
             {"type": "spent", "period": "month", "hide": 2}]

    def test_a_bar_that_is_not_drawn_frees_nothing(self):
        # no budget: no bar, so the row hides by level instead of shrinking bars it does not show
        items = [{"type": "model"}, {"type": "cost"}, {"type": "burn"}] + self.SPENT
        full = self.row(items, 200)
        self.assertNotIn("█", full)
        self.assertEqual(ccbar.text_width(full), 81)
        for width in range(41, 81):
            with self.subTest(width=width):
                row = self.row(items, width)
                self.assertLessEqual(ccbar.text_width(row), width)
                self.assertNotIn("this week", row)
        self.assertEqual(self.row(items, 80), "Opus 5.5 | $1.84 | $4.36/h | today $12.40 | this month $214.80")
        self.assertEqual(self.row(items, 60), "Opus 5.5 | $1.84 | $4.36/h | today $12.40")

    def test_a_bar_that_is_not_drawn_sets_no_width(self):
        # stacked bars of the same full width take the narrowest: one never drawn must not make them narrower
        context = {"type": "context", "width": 10, "show_tokens": False}
        top, bottom = self.lines([[context], [{"type": "model"}] + self.SPENT], 60)
        self.assertEqual(self.bar_width(top.replace("▰", "█").replace("▱", "░")), 10)
        self.assertLessEqual(ccbar.text_width(bottom), 60)

    def test_only_the_bars_drawn_shrink(self):
        items = [{"type": "model"}, {"type": "spent", "scope": "project"}, {"type": "spent"}]
        cfg = {"separator": " | ", "budget_day": 20, "lines": [ccbar.make_line(items)]}
        full = plain(render(cfg, 200)).rstrip("\n")
        self.assertEqual(self.bar_width(full), 10)  # the project's has no bar: the budgets are for all sessions
        for less in range(1, 6):  # the one bar drawn frees all the room, down to BAR_MIN
            with self.subTest(less=less):
                row = plain(render(cfg, ccbar.text_width(full) - less)).rstrip("\n")
                self.assertEqual((self.bar_width(row), ccbar.text_width(row)), (10 - less, ccbar.text_width(full) - less))

    def test_editor_view_keeps_full_bars(self):
        cfg = ccbar.normalize_config({"lines": [ccbar.make_line([self.QUOTA])]})
        with frozen_time():
            ctx = ccbar.Ctx(ccbar.sample_data(), cfg, "", True)
        placed, _cut = ccbar.layout_rows(ctx, cfg, cfg["lines"][0], 10, placeholders=True)[0]
        self.assertEqual(self.bar_width("".join(t for p in placed for t, *_rest in p["segs"])), 20)


class Invariants(unittest.TestCase):
    def test_rows_fit_the_width(self):
        """Every preset, built-in or in the gallery, with and without budgets: a row goes past the width only
        when nothing in it can be hidden or narrowed any more (it is then as it is at the narrowest)."""
        gallery = os.path.join(ROOT, "presets")
        layouts = {name: ccbar.read_preset(name) for name in ccbar.BUILTIN_PRESETS}
        layouts.update((f, ccbar.read_preset(os.path.join(gallery, f))) for f in sorted(os.listdir(gallery))
                       if f.endswith(".json") and f != "index.json")
        budgets = {"budget_day": 20, "budget_week": 100, "budget_month": 400}
        for name, layout in layouts.items():
            for cfg in (layout, dict(layout, **budgets)):
                cfg = ccbar.normalize_config(cfg)
                with frozen_time():
                    ctx = ccbar.Ctx(ccbar.sample_data(), cfg, "", True)
                    narrowest = ccbar.layout_all(ctx, cfg, 1)[0]
                    for width in (40, 60, 80, 104, 140):
                        for n, rows in enumerate(ccbar.layout_all(ctx, cfg, width)[0]):
                            for k, (placed, _cut) in enumerate(rows):
                                with self.subTest(preset=name, budgets="budget_day" in cfg, width=width, row=(n, k)):
                                    text = plain(ccbar.placed_to_ansi(placed))
                                    if ccbar.text_width(text) > width:
                                        self.assertEqual(text, plain(ccbar.placed_to_ansi(narrowest[n][k][0])))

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
