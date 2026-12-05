"""The editor's frame: the header (tabs and state), the views, the zone ruler, the footer and the ? key list."""
import unittest

from .fake_curses import ENTER, ESC, K, click
from .helpers import ccbar
from .test_editor import EditorTest, find

TAB, BTAB = "\t", K.KEY_BTAB


class Frame(EditorTest):
    def setUp(self):
        super().setUp()
        self.write_config({"lines": [ccbar.make_line([{"type": "model"}, {"type": "cost"}], [], [{"type": "dir"}]),
                                     ccbar.make_line([{"type": "duration"}])]})

    def header(self, scr):
        return scr.text().splitlines()[0]

    def footer(self, scr):
        return scr.text().splitlines()[-1]

    def tab(self, scr):
        """The highlighted tab of the header."""
        return scr.highlighted(header=True)[0]


class Header(Frame):
    def test_tabs(self):
        _ed, scr = self.run_editor()
        self.assertIn("✻ ccbar    Layout   Themes   Presets   Usage   Settings", self.header(scr))
        self.assertEqual(self.tab(scr), "Layout")

    def test_state(self):
        _ed, scr = self.run_editor()
        self.assertTrue(self.header(scr).endswith("◉ sample  ✗ not installed"))
        self.assertNotIn("◆", self.header(scr))  # no preset
        _ed, scr = self.run_editor("y")
        self.assertTrue(self.header(scr).endswith("● unsaved  ◉ sample  ✗ not installed"))
        _ed, scr = self.run_editor("y", "i")
        self.assertTrue(self.header(scr).endswith("◉ sample  ✓ installed"))
        _ed, scr = self.run_editor("o", K.KEY_DOWN, K.KEY_DOWN, K.KEY_DOWN, ENTER)  # minimal
        self.assertIn("◆ minimal  ● unsaved  ◉ sample", self.header(scr))
        _ed, scr = self.run_editor("v", "w")
        self.assertIn("◉ sample · raw · 40 cols", self.header(scr))

    def test_real_data(self):
        ccbar.write_json(ccbar.LAST_INPUT, ccbar.sample_data())
        _ed, scr = self.run_editor()
        self.assertIn("◉ real", self.header(scr))
        _ed, scr = self.run_editor("p")
        self.assertIn("◉ sample", self.header(scr))

    def test_another_status_line_is_not_ours(self):
        ccbar.write_json(ccbar.SETTINGS, {"statusLine": {"type": "command", "command": "other-bar"}})
        _ed, scr = self.run_editor()
        self.assertIn("✗ not installed", self.header(scr))

    def test_narrow(self):
        # at 80 columns the state loses its least important parts first: installed, then the data
        _ed, scr = self.run_editor("y", cols=80)
        header = self.header(scr)
        self.assertIn("Settings", header)
        self.assertIn("● unsaved", header)
        self.assertNotIn("installed", header)
        _ed, scr = self.run_editor("y", cols=60, rows=16)
        self.assertNotIn("unsaved", self.header(scr))
        self.assertIn("Settings", self.header(scr))

    def test_click_a_tab(self):
        _ed, first = self.run_editor()
        x, y = find(first, "Presets")
        ed, scr = self.run_editor(click(x + 1, y))
        self.assertEqual(self.tab(scr), "Presets")


class Views(Frame):
    def test_tab_cycles(self):
        expected = ["Themes", "Presets", "Usage", "Settings"]
        for n, name in enumerate(expected, 1):
            with self.subTest(name):
                ed, scr = self.run_editor(*[TAB] * n)
                self.assertEqual(self.tab(scr), name)
                self.assertIn(f"─ {name} ", scr.text())  # its dialog
        ed, scr = self.run_editor(*[TAB] * 5)  # past Settings: Layout again
        self.assertEqual((ed.view, self.tab(scr)), ("layout", "Layout"))
        self.assertNotIn("─ Settings ", scr.text())

    def test_shift_tab_goes_back(self):
        ed, scr = self.run_editor(BTAB)
        self.assertEqual(self.tab(scr), "Settings")
        ed, scr = self.run_editor(BTAB, BTAB)
        self.assertEqual(self.tab(scr), "Usage")
        ed, scr = self.run_editor(TAB, BTAB)
        self.assertEqual(ed.view, "layout")

    def test_view_keys(self):
        for key, name in (("t", "Themes"), ("o", "Presets"), ("$", "Usage"), ("g", "Settings")):
            with self.subTest(key):
                ed, scr = self.run_editor(key)
                self.assertEqual(self.tab(scr), name)
                ed, scr = self.run_editor(key, ESC)  # closed: back to Layout
                self.assertEqual((ed.view, self.tab(scr)), ("layout", "Layout"))
                ed, scr = self.run_editor(key, key)  # its own key closes it too
                self.assertEqual(ed.view, "layout")
        ed, scr = self.run_editor("t", "$")  # another view's key goes there
        self.assertEqual(self.tab(scr), "Usage")

    def test_usage_keeps_its_arrows(self):
        _ed, scr = self.run_editor("$", K.KEY_RIGHT)
        self.assertEqual(self.tab(scr), "Usage")
        self.assertIn("Projects", scr.highlighted())

    def test_a_view_leaves_the_layout_as_it_was(self):
        ed, _scr = self.run_editor(TAB, TAB, K.KEY_DOWN, K.KEY_DOWN, TAB, TAB, TAB)  # framed previewed, then on
        self.assertEqual(items(ed), ["model", "cost"])
        self.assertFalse(ed.dirty())


def items(ed):
    return [item["type"] for item in ed.lines()[0]["left"]]


class Themes(Frame):
    def canvas_attrs(self, scr):
        y = find(scr, "Opus 5.5")[1]
        return scr.attrs[y]

    def test_list_and_preview(self):
        _ed, scr = self.run_editor("t")
        for name in ccbar.all_themes():
            self.assertIn(name, scr.text())
        self.assertIn("your terminal's colors · current", scr.text())
        _ed, other = self.run_editor("t", K.KEY_DOWN, K.KEY_DOWN)  # nord: the canvas shows its colors
        self.assertIn("nord", other.highlighted())
        self.assertNotEqual(self.canvas_attrs(scr), self.canvas_attrs(other))

    def test_apply_and_undo(self):
        ed, scr = self.run_editor("t", K.KEY_DOWN, K.KEY_DOWN, ENTER)
        self.assertEqual(ed.cfg["theme"], "nord")
        self.assertIn("theme nord", scr.text())
        self.assertIn("● unsaved", self.header(scr))
        ed, _scr = self.run_editor("t", K.KEY_DOWN, K.KEY_DOWN, ENTER, "u")
        self.assertEqual(ed.cfg.get("theme", "none"), "none")

    def test_cancel(self):
        ed, _scr = self.run_editor("t", K.KEY_DOWN, K.KEY_DOWN, ESC)
        self.assertEqual(ed.cfg.get("theme", "none"), "none")
        self.assertEqual(ed.history, [])
        self.assertFalse(ed.dirty())


class Ruler(Frame):
    def label_attr(self, scr, label):
        x, y = find(scr, label)
        return scr.attrs[y][x]

    def test_the_selections_zone(self):
        bold = K.A_BOLD
        _ed, scr = self.run_editor()
        self.assertTrue(self.label_attr(scr, "◂ left") & bold)
        self.assertFalse(self.label_attr(scr, "right ▸") & bold)
        _ed, scr = self.run_editor(K.KEY_RIGHT, K.KEY_RIGHT)  # my-app, the right zone
        self.assertFalse(self.label_attr(scr, "◂ left") & bold)
        self.assertTrue(self.label_attr(scr, "right ▸") & bold)

    def test_width_label(self):
        _ed, scr = self.run_editor()
        x, y = find(scr, f"{self.cols - 7} cols")
        self.assertEqual(x + len(f"{self.cols - 7} cols"), 5 + self.cols - 7)  # against the canvas' right edge
        self.assertEqual(y, find(scr, "25m20s")[1] + 1)  # right under the canvas
        _ed, scr = self.run_editor("w")
        self.assertIn("40 cols", scr.text())


class Footer(Frame):
    def test_normal(self):
        _ed, scr = self.run_editor()
        footer = self.footer(scr)
        self.assertTrue(footer.startswith(" ←→↑↓ select   ⇧←→ move   ⏎ options   a add"))
        self.assertTrue(footer.endswith("? all keys   q quit"))
        self.assertIn("Tip: ", scr.text().splitlines()[-3])

    def test_a_message_takes_the_tips_place(self):
        _ed, scr = self.run_editor("y")
        self.assertIn("duplicated", scr.text().splitlines()[-3])
        self.assertNotIn("Tip: ", scr.text())

    def test_per_context(self):
        for keys, expected in (([], "tab views"), (["m"], "↑↓ to another line"), ([ENTER], "esc back to the line"),
                               (["a"], "type to search"), (["o", K.KEY_DOWN], "⏎ load"), (["$"], "days · projects · models"),
                               (["g"], "r default"), (["t"], "⏎ apply"), (["?"], "esc close"),
                               (["S"], "ctrl-u clear"), (["o", "/"], "esc clear · close"),
                               (["t", "/"], "⏎ apply"), (["D"], "y yes   n no"), (["y", "q"], "q quit without saving")):
            with self.subTest(keys):
                _ed, scr = self.run_editor(*keys)
                self.assertIn(expected, self.footer(scr))

    def test_every_context_fits(self):
        for context, (keys, right) in ccbar.Editor.FOOTER.items():
            with self.subTest(context):
                def width(pairs):
                    return sum(ccbar.text_width(k) + 1 + ccbar.text_width(label) + 3 for k, label in pairs) - 3
                # a 110-column terminal shows them all: a space, the keys, a gap, the right ones, the last column
                self.assertLessEqual(1 + width(keys) + (3 + width(right) if right else 0) + 1, 110)

    def test_narrow(self):
        # 80 columns: keys that do not fit are left out from the end, the right ones stay
        _ed, scr = self.run_editor(cols=80)
        footer = self.footer(scr)
        self.assertTrue(footer.endswith("? all keys   q quit"))
        self.assertIn("a add", footer)
        self.assertNotIn("tab views", footer)
        self.assertLessEqual(ccbar.text_width(footer), 79)


class KeyList(Frame):
    def test_open_and_close(self):
        _ed, scr = self.run_editor("?")
        text = scr.text()
        for expected in ("All keys", "Select & move", "Lines", "Edit", "Preview", "Views", "Layout",
                         "double-click  its options", "tab  next view", "t  themes", "New in 2.0:"):
            self.assertIn(expected, text)
        self.assertEqual(self.footer(scr).strip(), "esc close")
        for close in (ESC, "?", "q"):
            ed, scr = self.run_editor("?", close)
            self.assertNotIn("All keys", scr.text())
            self.assertFalse(self.finished)

    def test_from_a_view(self):
        _ed, scr = self.run_editor("o", "?")
        self.assertIn("All keys", scr.text())
        self.assertEqual(self.tab(scr), "Presets")
        ed, scr = self.run_editor("o", "?", ESC)  # back in the presets
        self.assertIn("─ Presets ", scr.text())
        self.assertEqual(self.tab(scr), "Presets")

    def test_scrolls_when_it_does_not_fit(self):
        _ed, scr = self.run_editor("?", rows=24, cols=80)
        self.assertIn("↑↓ scroll", self.footer(scr))
        self.assertIn("1-16/", scr.text())
        _ed, scr = self.run_editor("?", K.KEY_DOWN, rows=24, cols=80)
        self.assertIn("2-17/", scr.text())


class Small(Frame):
    SCENES = {"first": [], "moving": ["m"], "options": [ENTER], "add": ["a"], "presets": ["o"], "presets search": ["o", "/", "m"],
              "themes search": ["t", "/", "n"], "usage": ["$"],
              "settings": ["g"], "themes": ["t"], "keys": ["?"], "width": ["w"], "prompt": ["S"]}

    def test_80_by_24(self):
        for name, keys in self.SCENES.items():
            with self.subTest(name):
                _ed, scr = self.run_editor(*keys, rows=24, cols=80)
                text = scr.text().splitlines()
                self.assertIn("✻ ccbar", text[0])
                self.assertTrue(text[-2].startswith("────"))
                self.assertTrue(text[-1].strip())

    def test_tiny(self):
        for name, keys in self.SCENES.items():
            for rows, cols in ((16, 60), (10, 40)):
                with self.subTest(name, size=(rows, cols)):
                    self.run_editor(*keys, rows=rows, cols=cols)  # no crash

    def test_inspector_area(self):
        ed, scr = self.run_editor(rows=24, cols=80)
        top, bottom = ed.inspector
        self.assertEqual(bottom, 24 - 3)
        self.assertIn("── Model · line 1", scr.text().splitlines()[top])
        self.assertEqual(top, find(scr, "cols")[1] + 1)


if __name__ == "__main__":
    unittest.main()
