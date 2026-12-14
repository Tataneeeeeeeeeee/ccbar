"""Snapshot tests: every built-in preset, rendered with the sample data at several widths."""
import os
import unittest
from unittest import mock

from .helpers import ROOT, ccbar, frozen_time, load, plain, preset, render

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

    def test_every_element_with_its_options_on(self):
        # each option that turns something on (the cache's misses, the spend in dollars, the added folders' names…)
        cfg = {"lines": [ccbar.make_line([every_option(k)]) for k in ccbar.MODULES
                         if k not in ("newline", "cmd", "clock", "update")]}
        self.check("elements-options-90.txt", plain(render(cfg, 90)))


def every_option(key):
    """An element with each of its yes/no options on."""
    return dict({o: True for o in ccbar.MODULES[key]["opts"] if ccbar.OPTS[o][1] == "bool"}, type=key)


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
        # it takes its compact forms instead, from the right, then is cut with "…"
        self.assertEqual(self.row(self.ITEMS, 17), "Opus 5.5 | 25m20s")
        self.assertEqual(self.row(self.ITEMS, 16), "Opus 5.5 | 25m")
        self.assertEqual(self.row(self.ITEMS, 13), "Op5.5 | 25m")
        self.assertEqual(self.row(self.ITEMS, 10), "O5.5 | 25m")
        self.assertEqual(self.row(self.ITEMS, 9), "O5 | 25m")
        self.assertEqual(self.row(self.ITEMS, 7), "O5 | 2…")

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
        # hiding lays the row out again, but must not run the elements again (a cmd element is a process): only
        # an element that takes a shorter or compact form is rendered again, once per form
        items = self.ITEMS + [{"type": "text", "text": "fixed"}]
        with mock.patch.object(ccbar, "render_item", side_effect=ccbar.render_item) as spy:
            self.row(items, 10)
        types = [call.args[1]["type"] for call in spy.call_args_list]
        self.assertEqual({t: types.count(t) for t in ("effort", "cost", "lines", "text")},
                         {"effort": 1, "cost": 1, "lines": 1, "text": 1})
        self.assertGreater(types.count("model"), 1)  # Op5.5, O5.5, O5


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
        row = self.row([self.QUOTA], 13)
        self.assertEqual((self.bar_width(row), ccbar.text_width(row)), (ccbar.BAR_MIN, 13))
        self.assertEqual(self.row([self.QUOTA], 12), "5h 63%")  # then the bar goes: the percentage alone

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


class ShorterForms(unittest.TestCase):
    """Once nothing is left to hide, elements take their shorter forms, then are cut with "…": never too wide."""

    def row(self, items, width, right=()):
        cfg = {"separator": " | ", "lines": [ccbar.make_line(items, [], list(right))]}
        return plain(render(cfg, width)).rstrip("\n")

    def test_a_quota_loses_its_parts_in_order(self):
        # the time left (the reset time says it too), the forecast, the reset time, the bar; the percentage stays
        item = {"type": "quota_7d", "forecast": True}
        parts = {"time left": "(in 3d11h)", "forecast": "→ 54%", "reset time": "↻ Sun 01h", "bar": "█"}
        gone = {}
        for width in range(80, 5, -1):
            row = self.row([item], width)
            with self.subTest(width=width):
                self.assertLessEqual(ccbar.text_width(row), width)
                self.assertIn("27%", row)
            for name, text in parts.items():
                if text not in row:
                    gone.setdefault(name, width)
        self.assertEqual(sorted(gone, key=gone.get, reverse=True), list(parts))
        self.assertEqual(self.row([item], 6), "7d 27%")
        self.assertEqual(self.row([item], 5), "7d 2…")

    def test_bars_take_back_what_a_shorter_form_frees(self):
        bar = len("█████░░░░░░░░░░░░░░░")
        self.assertEqual(self.row([{"type": "quota_7d"}], 200), "7d █████░░░░░░░░░░░░░░░  27% ↻ Sun 01h (in 3d11h)")
        # 5 columns short at the narrowest bar: no time left, and the bar gets back the room that frees
        row = self.row([{"type": "quota_7d"}], 49 - (bar - ccbar.BAR_MIN) - 5)
        self.assertEqual(row, "7d ███░░░░░░░░  27% ↻ Sun 01h")  # 29 columns: a bar of 11

    def test_one_element_at_a_time_from_the_right(self):
        items = [{"type": "quota_5h"}, {"type": "quota_7d"}]
        row = self.row(items, 60)
        self.assertIn("(in 1h59)", row)  # the 7d quota, at the right, loses its time left first
        self.assertNotIn("(in 3d11h)", row)
        self.assertLessEqual(ccbar.text_width(row), 60)

    def test_the_drawing_of_a_layout_is_not_cut(self):
        items = [{"type": "text", "text": "[["}, {"type": "model"}, {"type": "sep", "symbol": "┃"},
                 {"type": "text", "text": "a fixed text"}]
        self.assertEqual(self.row(items, 25), "[[ | Op5.5 ┃ a fixed text")  # the fixed texts last
        self.assertEqual(self.row(items, 18), "[[ | O5 ┃ a fixed…")  # the separators never

    def test_cut_segs(self):
        segs = [ccbar.seg("5h ", None, "dim"), ccbar.seg("█████", "red")]
        self.assertEqual(ccbar.cut_segs(segs, 8), segs)
        self.assertEqual(ccbar.cut_segs(segs, 6), [ccbar.seg("5h ", None, "dim"), ccbar.seg("██…", "red")])
        self.assertEqual(ccbar.cut_segs(segs, 4), [ccbar.seg("5h…", None, "dim")])  # no blank before "…"
        self.assertEqual(ccbar.text_width(ccbar.cut_segs([ccbar.seg("日本語")], 4)[0][0]), 3)  # 日…: never wider

    def test_the_editor_view_cuts_nothing(self):
        cfg = ccbar.normalize_config({"lines": [ccbar.make_line([{"type": "quota_7d"}])]})
        with frozen_time():
            ctx = ccbar.Ctx(ccbar.sample_data(), cfg, "", True)
        placed, _cut = ccbar.layout_rows(ctx, cfg, cfg["lines"][0], 10, placeholders=True)[0]
        self.assertIn("(in 3d11h)", "".join(t for p in placed for t, *_rest in p["segs"]))


class CompactForms(unittest.TestCase):
    """After the shorter forms, the compact ones (Opus 5.5 → Op5.5, high → hi, 25m20s → 25m), before any "…"."""

    def forms(self, item, data=None):
        """What the element shows in full, then in each of its compact forms."""
        cfg = ccbar.normalize_config({"lines": [ccbar.make_line([item])]})
        with frozen_time():
            ctx = ccbar.Ctx(data or ccbar.sample_data(), cfg, "", data is None)
            forms, first = ccbar.shorter_forms(item)
            items = [item] + forms[first:]
            return ["".join(t for t, *_rest in ccbar.render_item(ctx, it) or []) for it in items]

    def test_model_names(self):
        self.assertEqual(ccbar.model_forms("Opus 5.5"), ["Op5.5", "O5.5", "O5"])
        self.assertEqual(ccbar.model_forms("Sonnet 4"), ["So4", "S4"])
        self.assertEqual(ccbar.model_forms("Haiku 4.5"), ["Ha4.5", "H4.5", "H4"])
        self.assertEqual(ccbar.model_forms("Fable 1.2"), ["Fa1.2", "F1.2", "F1"])
        self.assertEqual(ccbar.model_forms("Claude Opus 4.1"), ["Opus 4.1", "Op4.1", "O4.1", "O4"])
        self.assertEqual(ccbar.model_forms("Opus 4.6 (1M context)"),
                         ["Opus 4.6 1M", "Op4.6 1M", "O4.6 1M", "O4.6", "O4"])
        for name in ("GPT-4o", "Claude 3.5 Sonnet", "claude-opus-4-1", "Opus", "my local model"):
            self.assertEqual(ccbar.model_forms(name), [], name)  # cut with "…", as before

    def test_each_element(self):
        with frozen_time():
            data = ccbar.sample_data()
        data.update(version="2.1.300", cost=dict(data["cost"], total_cost_usd=12.4, total_duration_ms=4_000_000,
                                                  total_lines_added=1234))
        expected = {
            "model": ["Opus 5.5", "Op5.5", "O5.5", "O5", "O5", "O5"],
            "effort": ["high", "hi"],
            "thinking": ["thinking", "think"],
            "tokens": ["in 152.3k out 9.9k", "in 152k out 10k", "↑152k ↓10k"],
            "cache": ["cache warm 91% (40m)", "cache warm 91%", "warm 91%"],
            "cost": ["$12.40", "$12"],
            "burn": ["$11.16/h", "$11/h"],
            "duration": ["1h06m", "1h06", "1h"],
            "api_duration": ["api 10m10s", "api 10m"],
            "lines": ["+1234/-23", "+1k/-23"],
            "git_status": ["●3 ↑1 ⚑1", "●3 ↑1", "●3↑1"],
            "repo": ["acme/my-app", "my-app"],
            "pr": ["PR #42 ✓", "#42 ✓"],
            "version": ["v2.1.300", "2.1.300"],
            "vim": ["INSERT", "INS", "I"],
        }
        for kind, forms in expected.items():
            with self.subTest(kind):
                self.assertEqual(self.forms({"type": kind}, data if kind != "git_status" else None), forms)
        self.assertEqual(self.forms({"type": "dir", "full": True})[1], "my-app")
        self.assertEqual(self.forms({"type": "context", "pct": False, "width": 0}),
                         ["84.0k/200.0k", "84k/200k", "84k"])  # its tokens, when they are all it shows
        self.assertEqual(self.forms({"type": "quota_7d", "pct": False, "width": 0})[-1], "7d ↻ Sun")  # its reset day
        self.assertRegex(self.forms({"type": "clock", "format": "%A %H:%M:%S"})[1], r"^\w{3} \d\d:\d\d$")  # Sat 10:09
        self.assertEqual(self.forms({"type": "spent", "period": "week", "forecast": True}),
                         ["this week $58.10 → $157", "this week $58.10", "week $58.10", "week $58.10", "$58.10"])
        self.assertEqual(self.forms({"type": "spent", "scope": "model"})[2], "O5.5 today $8.20")
        self.assertEqual(self.forms({"type": "trend", "show_value": True}),
                         ["ctx ▁▁▂▂▂▂▃▃▃▃▄▄ 42%", "ctx ▁▂▂▃▃▄ 42%", "▁▂▂▃▃▄ 42%"])
        self.assertEqual(self.forms({"type": "update", "how": True})[1], f"⇡ {self.forms({'type': 'update'})[0][8:]}")

    def test_a_branch_loses_its_prefix_then_is_cut_in_its_middle(self):
        self.assertEqual(ccbar.short_branch("feat/narrow-forms"), "narrow-forms")
        self.assertEqual(ccbar.short_branch("dependabot/npm/lodash-4.17"), "lodash-4.17")
        self.assertEqual(ccbar.short_branch("fix/ui"), "fix/ui")  # ui alone says too little
        self.assertEqual(ccbar.cut_middle([ccbar.seg("narrow-forms")], 9), [ccbar.seg("narr…orms")])
        self.assertEqual(ccbar.cut_middle([ccbar.seg("on ", None, "dim"), ccbar.seg("narrow-forms")], 12),
                         [ccbar.seg("on ", None, "dim"), ccbar.seg("narr…orms")])
        self.assertEqual(ccbar.cut_middle([ccbar.seg("my-app")], 5), [ccbar.seg("my-a…")])  # too short to cut there

    def test_effort_levels_in_every_language(self):
        """The short effort levels are translated, no two the same, none longer than the level in full."""
        for code, module in LANGS.items():
            with self.subTest(code):
                short, full = module.EFFORT_SHORT, module.EFFORT_LABELS
                self.assertEqual(set(short), set(full))
                self.assertEqual(len(set(short.values())), len(short))
                for level in full:
                    self.assertLessEqual(module.text_width(short[level]), module.text_width(full[level]))

    def row(self, items, width):
        cfg = {"separator": " | ", "lines": [ccbar.make_line(items)]}
        return plain(render(cfg, width)).rstrip("\n")

    def test_a_long_prefix_is_cut_before_its_value(self):
        row = self.row([{"type": "cost", "label": "session"}, {"type": "model"}], 16)
        self.assertEqual(row, "sess… $1.84 | O5")  # not session… | O5

    def test_values_are_cut_after_names(self):
        row = self.row([{"type": "dir"}, {"type": "quota_5h", "width": 0, "reset": False}], 11)
        self.assertEqual(row, "m… | 5h 63%")  # not my-a… | 5h 6…


# Every built-in preset in each language: a translated text is often longer than the English (dans 3j11h)
LANGS = {"en": ccbar}
LANGS.update((code, load(f"ccbar_widths_{code}", {"CCBAR_LANG": code})) for code in ccbar.LANGUAGES if code != "en")
FRAMES = {"╭": "╮", "│": "│", "├": "┤", "╰": "╯"}


_ROWS = {}


def rows_at(module, layout, width):
    """The rows of a layout rendered by `module` (a copy of ccbar in a language) at `width`, without colors."""
    key = (id(module), repr(layout), width)
    if key not in _ROWS:
        cfg = module.normalize_config(dict(layout, width=width))
        with frozen_time():
            _ROWS[key] = plain(module.render_text(module.sample_data(), cfg, "", sample=True)).splitlines()
    return _ROWS[key]


# How many elements of the built-in presets ccbar 2.6.1 cut with "…", in every language: (preset, width): count.
# Only the first row of sections, at its narrowest (O… m…, then Opus… main): the others never cut anything.
CUT_IN_2_6_1 = {("sections", w): 2 if w <= 27 else 1 for w in range(25, 33)}


class Invariants(unittest.TestCase):
    def test_built_in_presets_fit_every_width_in_every_language(self):
        """No row is ever wider than the width it is given, from MIN_WIDTH up, and a frame stays closed: its
        right border is the last column. (Below MIN_WIDTH a built-in preset cannot fit: see the next test.)"""
        for code, module in LANGS.items():
            for name in module.BUILTIN_PRESETS:
                layout = module.read_preset(name)
                for width in range(ccbar.MIN_WIDTH, 141):
                    for row in rows_at(module, layout, width):
                        with self.subTest(lang=code, preset=name, width=width, row=row):
                            self.assertLessEqual(module.text_width(row), width)
                            if row[:1] in FRAMES:
                                self.assertEqual(row[-1:], FRAMES[row[0]])
                                self.assertEqual(module.text_width(row), width)

    def test_compact_forms_cut_less(self):
        """At no width does a built-in preset have more elements cut with "…" than in 2.6.1, in any language, and
        the model of sections keeps a form of its own (O5, O5.5, Op5.5) instead of O… or Opus…"""
        for code, module in LANGS.items():
            for name in module.BUILTIN_PRESETS:
                layout = module.read_preset(name)
                for width in range(ccbar.MIN_WIDTH, 141):
                    rows = rows_at(module, layout, width)
                    with self.subTest(lang=code, preset=name, width=width):
                        cuts = sum(row.count("…") for row in rows)
                        self.assertLessEqual(cuts, CUT_IN_2_6_1.get((name, width), 0), rows)
                        if name == "sections" and width <= 32:  # where 2.6.1 cut it: O…, Op…, Opus…
                            model = rows[0].split(" session ")[1].strip("─ ").split(" ─")[0]
                            self.assertIn(model, ["O5", "O5.5", "Op5.5", "Opus 5.5"])
        self.assertEqual(rows_at(ccbar, ccbar.read_preset("sections"), 25)[0], "── session ── O5 ────  m…")

    def test_min_width_is_the_narrowest_every_built_in_preset_fits(self):
        too_wide = [name for name in ccbar.BUILTIN_PRESETS
                    if any(ccbar.text_width(row) > ccbar.MIN_WIDTH - 1
                           for row in rows_at(ccbar, ccbar.read_preset(name), ccbar.MIN_WIDTH - 1))]
        self.assertEqual(too_wide, ["sections"])  # its first row: a titled rule, the model at O5, the branch cut

    def test_every_element_fits_every_width(self):
        """Each element alone, as it comes and with its options on: no row is wider than the width."""
        for key in ccbar.MODULES:
            if key in ("cmd", "newline"):
                continue
            for item in ({"type": key}, every_option(key)):
                cfg = ccbar.normalize_config({"lines": [ccbar.make_line([item])]})
                with frozen_time():
                    ctx = ccbar.Ctx(ccbar.sample_data(), cfg, "", True)
                    for width in range(ccbar.MIN_WIDTH, 61):
                        for rows in ccbar.layout_all(ctx, cfg, width)[0]:
                            for placed, _cut in rows:
                                with self.subTest(item=item, width=width):
                                    self.assertLessEqual(ccbar.text_width(plain(ccbar.placed_to_ansi(placed))),
                                                         width)

    def test_rows_fit_the_width(self):
        """Every preset, built-in or in the gallery, with and without budgets: no row is wider than the width."""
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
                    for width in (ccbar.MIN_WIDTH, 30, 40, 60, 80, 104, 140):
                        for n, rows in enumerate(ccbar.layout_all(ctx, cfg, width)[0]):
                            for k, (placed, _cut) in enumerate(rows):
                                with self.subTest(preset=name, budgets="budget_day" in cfg, width=width, row=(n, k)):
                                    text = plain(ccbar.placed_to_ansi(placed))
                                    self.assertLessEqual(ccbar.text_width(text), width)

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

    def test_center_zone_moves_over_for_the_right_zone(self):
        cfg = {"lines": [ccbar.make_line([], [{"type": "text", "text": "abcd"}], [{"type": "text", "text": "x" * 12}])]}
        row = plain(render(cfg, 20)).rstrip("\n")  # centered, abcd would end at column 12, under the right zone
        self.assertEqual(row, ccbar.BLANK + " " * 1 + "abcd  " + "x" * 12)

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
