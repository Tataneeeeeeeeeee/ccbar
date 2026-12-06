"""The color editor of the Themes view (e): one of your themes color by color, in groups under the canvas, which
shows it live. ↑↓ pick a color, tab the next group, ←→ darker / lighter, ⏎ types a hex, r resets it, s saves it,
esc leaves (asking first when there are unsaved colors); on a theme that is not yours, e makes a copy first."""
import colorsys
import json
import os
import unittest
from unittest import mock

from .fake_curses import ENTER, ESC, K, click, wheel
from .helpers import ccbar
from .test_editor import EditorTest, find
from .test_themes_view import gallery_get

DOWN, UP, LEFT, RIGHT, HOME, END = K.KEY_DOWN, K.KEY_UP, K.KEY_LEFT, K.KEY_RIGHT, K.KEY_HOME, K.KEY_END
TAB, BTAB, CLEAR = "\t", K.KEY_BTAB, "\x15"
ORDER = ["black", "white", "gray", "darkgray", "red", "green", "yellow", "blue", "magenta", "cyan",
         "claude", "orange", "gold", "lime", "teal", "sky", "navy", "purple", "pink"]


class ThemeEditor(EditorTest):
    def setUp(self):
        super().setUp()
        self.write_config({"lines": [ccbar.make_line([{"type": "model"}, {"type": "cost"}])]})
        get = mock.patch.object(ccbar, "http_get", side_effect=gallery_get)
        get.start()
        self.addCleanup(get.stop)
        ccbar.write_theme("dusk", "nord", {"claude": "#c98fd8", "red": "#BF616A"})  # red: nord's, in capitals

    def edit(self, *keys, **size):
        """t, down to dusk (the row after the built-in themes), e, then the keys."""
        return self.run_editor("t", *[DOWN] * len(ccbar.THEMES), "e", *keys, **size)

    def file(self, name="dusk"):
        with open(ccbar.theme_path(name), encoding="utf-8") as f:
            return json.load(f)

    def canvas_theme(self, *keys, edit=True):
        """The theme the canvas was last drawn with, after the keys (after t, down to dusk and e: edit)."""
        seen = []
        draw = ccbar.Editor.draw

        def recording(ed):
            seen.append(ed.cfg.get("theme"))
            return draw(ed)
        with mock.patch.object(ccbar.Editor, "draw", recording):
            (self.edit if edit else self.run_editor)(*keys)
        return seen[-1]

    def focused(self, ed):
        return ed.te["keys"][ed.te["sel"]]

    def footer(self, scr):
        return scr.text().splitlines()[-1]

    def tab_name(self, scr):
        return scr.highlighted(header=True)[0]

    def message(self, scr):
        return scr.text().splitlines()[-3]


class Opening(ThemeEditor):
    def test_e_on_one_of_yours(self):
        ed, scr = self.edit()
        text = scr.text()
        for expected in ("── Colors of dusk · from nord ──", "Base", "Colors", "Accents",
                         "Editing dusk on your layout — s saves it, ⏎ in Themes applies it"):
            self.assertIn(expected, text)
        self.assertEqual(ed.te["keys"], ORDER)
        self.assertIn("❯ ██ black    #3b4252  from nord", text)  # the first color, focused
        self.assertIn("██ claude   #c98fd8", text)
        self.assertNotIn("claude   #c98fd8  from", text)  # its own: no "from"
        self.assertIn("██ red      #bf616a  from nord", text)  # nord's red, written out: still from nord
        self.assertIn("↑↓ color   ←→ darker · lighter   ⏎ type a hex   r reset   s save", self.footer(scr))
        self.assertIn("esc back", self.footer(scr))
        self.assertEqual(self.tab_name(scr), "Themes")

    def test_the_canvas_shows_the_theme_as_it_is_edited(self):
        self.assertEqual(self.canvas_theme(), dict(ccbar.THEMES["nord"], claude="#c98fd8"))
        self.assertEqual(self.canvas_theme(TAB, TAB, ENTER, CLEAR, *"#123456", ENTER)["claude"], "#123456")
        self.assertEqual(self.canvas_theme(TAB, RIGHT)["red"], ccbar.shift_lightness(ccbar.THEMES["nord"]["red"], 0.04)[0])
        ed, _scr = self.edit(TAB, RIGHT)
        self.assertEqual(ed.cfg.get("theme", "none"), "none")  # your layout keeps its theme

    def test_the_pane_and_the_footer_of_the_list_say_e(self):
        _ed, scr = self.run_editor("t", *[DOWN] * len(ccbar.THEMES))
        self.assertIn("e edit its colors", scr.text())
        self.assertIn("e edit", self.footer(scr))
        _ed, scr = self.run_editor("t", DOWN, DOWN)
        self.assertIn("e edit its colors in a copy of yours", scr.text())

    def test_nothing_to_edit_on_the_gallery_row(self):
        ed, scr = self.run_editor("t", *[DOWN] * (len(ccbar.THEMES) + 1), "e")
        self.assertIn("e edits a theme: highlight one first", scr.text())
        self.assertIsNone(ed.te)

    def test_a_file_that_cannot_be_read(self):
        with open(ccbar.theme_path("dusk"), "w", encoding="utf-8") as f:
            f.write("{oops")
        ed, scr = self.edit()
        self.assertIn("✗ cannot read", scr.text())
        self.assertIsNone(ed.te)
        self.assertIn("─ Themes ", scr.text())  # still the list


class CopyFirst(ThemeEditor):
    def test_a_built_in_theme_is_copied_first(self):
        _ed, scr = self.run_editor("t", DOWN, DOWN, "e")  # nord
        self.assertIn("nord is not yours: edit a copy of it, named:› my-nord", scr.text())
        ed, scr = self.run_editor("t", DOWN, DOWN, "e", ENTER)
        self.assertIn("my-nord", ccbar.custom_themes())
        self.assertEqual(self.file("my-nord")["base"], "nord")
        self.assertIn("── Colors of my-nord · from nord ──", scr.text())
        self.assertIn("my-nord: a copy of nord, yours to edit", scr.text())
        self.assertEqual(ed.te["name"], "my-nord")

    def test_esc_at_the_name_makes_nothing(self):
        ed, scr = self.run_editor("t", DOWN, DOWN, "e", ESC)
        self.assertNotIn("my-nord", ccbar.custom_themes())
        self.assertIsNone(ed.te)
        self.assertIn("─ Themes ", scr.text())

    def test_a_gallery_theme_is_copied_first(self):
        gallery = len(ccbar.THEMES) + 1
        ed, scr = self.run_editor("t", *[DOWN] * gallery, ENTER, DOWN, "e", ENTER)  # download, then ember
        self.assertIn("my-ember", ccbar.custom_themes())
        self.assertEqual(ed.te["name"], "my-ember")
        with open(os.path.join(os.path.dirname(__file__), "..", "presets", "themes", "ember.json"), encoding="utf-8") as f:
            ember = json.load(f)
        for color, value in ember["colors"].items():
            self.assertEqual(ed.te["colors"][color], value.lower())

    def test_after_the_copy_and_back_the_new_one_is_highlighted(self):
        _ed, scr = self.run_editor("t", DOWN, DOWN, "e", ENTER, ESC)
        self.assertIn("my-nord", scr.highlighted())


class Keys(ThemeEditor):
    def test_up_down_tab_home_end(self):
        for keys, color in (([], "black"), ([DOWN], "white"), ([UP], "pink"), ([DOWN, UP], "black"),
                            (["j", "j"], "gray"), (["k"], "pink"), ([TAB], "red"), ([TAB, TAB], "claude"),
                            ([TAB, TAB, TAB], "black"), ([BTAB], "claude"), ([DOWN, DOWN, TAB], "red"),
                            ([END], "pink"), ([END, HOME], "black")):
            with self.subTest(keys=keys):
                ed, _scr = self.edit(*keys)
                self.assertEqual(self.focused(ed), color)

    def test_right_lighter_left_darker_same_hue(self):
        def hls(hexa):
            return colorsys.rgb_to_hls(*(v / 255 for v in ccbar.hex_rgb(hexa)))
        red = ccbar.THEMES["nord"]["red"]
        ed, scr = self.edit(TAB, RIGHT)
        lighter = ed.te["colors"]["red"]
        self.assertGreater(hls(lighter)[1], hls(red)[1])
        self.assertAlmostEqual(hls(lighter)[0], hls(red)[0], places=2)
        self.assertLess(hls(lighter)[1] - hls(red)[1], 0.06)  # a small step
        self.assertIn(f"red      {lighter}", scr.text())
        self.assertNotIn(f"red      {lighter}  from", scr.text())
        ed, _scr = self.edit(TAB, LEFT)
        self.assertLess(hls(ed.te["colors"]["red"])[1], hls(red)[1])
        ed, _scr = self.edit(TAB, RIGHT, LEFT)
        self.assertEqual(ed.te["colors"]["red"], red)
        self.assertFalse(ed.theme_dirty())

    def test_to_black_and_back_keeps_the_hue(self):
        ed, scr = self.edit(TAB, *[LEFT] * 30)
        self.assertEqual(ed.te["colors"]["red"], "#000000")
        self.assertIn("as dark as it goes", scr.text())
        ed, _scr = self.edit(TAB, *[LEFT] * 30, *[RIGHT] * 14)
        back, red = (colorsys.rgb_to_hls(*(v / 255 for v in ccbar.hex_rgb(h)))
                     for h in (ed.te["colors"]["red"], ccbar.THEMES["nord"]["red"]))
        self.assertAlmostEqual(back[0], red[0], places=2)  # a red again, not a gray
        self.assertAlmostEqual(back[2], red[2], places=1)
        _ed, scr = self.edit(TAB, *[RIGHT] * 30)
        self.assertIn("as light as it goes", scr.text())

    def test_enter_types_a_hex(self):
        _ed, scr = self.edit(TAB, ENTER)
        self.assertIn("red: a hex color, #rgb or #rrggbb› #bf616a", scr.text())
        for typed, expected in (("#00FF00", "#00ff00"), ("#0f0", "#00ff00"), ("d97757", "#d97757")):
            with self.subTest(typed=typed):
                ed, _scr = self.edit(TAB, ENTER, CLEAR, *typed, ENTER)
                self.assertEqual(ed.te["colors"]["red"], expected)

    def test_an_invalid_hex_is_refused(self):
        for typed in ("zz9", "#12345", "red", "#ggg"):
            with self.subTest(typed=typed):
                ed, scr = self.edit(TAB, ENTER, CLEAR, *typed, ENTER)
                self.assertEqual(ed.te["colors"]["red"], ccbar.THEMES["nord"]["red"])
                self.assertIn(f"✗ not a hex color: {typed} (#rgb or #rrggbb, e.g. #d97757)", scr.text())
        ed, _scr = self.edit(TAB, ENTER, ESC)  # esc, or nothing typed: nothing changes, nothing to say
        self.assertFalse(ed.theme_dirty())

    def test_r_goes_back_to_the_base(self):
        ed, scr = self.edit(TAB, TAB, "r")  # claude, its own
        self.assertEqual(ed.te["colors"]["claude"], ccbar.THEMES["nord"]["claude"])
        self.assertIn("claude: back to nord's #d08770", scr.text())
        self.assertIn("claude   #d08770  from nord", scr.text())

    def test_help_on_the_focused_color(self):
        _ed, scr = self.edit()
        self.assertIn("As in nord. ←→ makes it darker or lighter keeping its hue, ⏎ types a hex.", scr.text())
        _ed, scr = self.edit(TAB, TAB)
        self.assertIn("Yours: nord has #d08770, r goes back to it.", scr.text())

    def test_the_key_list(self):
        ed, scr = self.edit("?")
        self.assertIn("e  Themes: edit colors", scr.text())
        ed, scr = self.edit("?", ESC)
        self.assertIn("── Colors of dusk", scr.text())


class Saving(ThemeEditor):
    def test_s_keeps_the_base_and_the_colors_of_its_own(self):
        ed, scr = self.edit(TAB, ENTER, CLEAR, *"#0f0", ENTER, "s")
        self.assertEqual(self.file(), {"base": "nord", "colors": {"red": "#00ff00", "claude": "#c98fd8"}})
        self.assertIn("✓ dusk saved · 2 of 19 colors its own · ⏎ in Themes applies it", scr.text())
        self.assertFalse(ed.theme_dirty())
        self.assertNotIn("unsaved", scr.text())

    def test_a_color_back_at_the_base_leaves_the_file(self):
        self.edit(TAB, TAB, "r", "s")
        self.assertEqual(self.file(), {"base": "nord", "colors": {}})
        self.assertEqual(ccbar.read_theme("dusk"), (ccbar.THEMES["nord"], []))

    def test_a_copy_saved_keeps_only_what_changed(self):
        # n writes every color out; saved from the editor, the theme keeps only those that differ from nord
        self.run_editor("t", DOWN, DOWN, "e", ENTER, TAB, RIGHT, "s")
        colors = self.file("my-nord")["colors"]
        self.assertEqual(list(colors), ["red"])
        self.assertEqual(self.file("my-nord")["base"], "nord")

    def test_based_on_none(self):
        ccbar.write_theme("plain", "none", {"red": "#ff0000"})
        ed, scr = self.run_editor("t", *[DOWN] * (len(ccbar.THEMES) + 1), "e")
        self.assertEqual(ed.te["name"], "plain")
        self.assertIn(f"black    {ccbar.xterm_hex(0)}  from none", scr.text())  # the terminal's usual shade
        self.assertIn("From none: the terminal's own black", scr.text())
        theme = self.canvas_theme("t", *[DOWN] * (len(ccbar.THEMES) + 1), "e", edit=False)
        self.assertEqual(theme["red"], "#ff0000")
        self.assertNotIn("black", theme)  # the canvas leaves it to the terminal
        self.run_editor("t", *[DOWN] * (len(ccbar.THEMES) + 1), "e", "s")
        self.assertEqual(self.file("plain"), {"base": "none", "colors": {"red": "#ff0000"}})

    def test_the_current_theme_follows(self):
        self.write_config({"theme": "dusk", "lines": [ccbar.make_line([{"type": "model"}])]})
        _ed, scr = self.run_editor("t", "e")  # dusk is highlighted: it is yours
        self.assertIn("Editing dusk, your current theme — s saves it, and your status line follows", scr.text())
        ed, scr = self.run_editor("t", "e", TAB, ENTER, CLEAR, *"#0f0", ENTER, "s")
        self.assertIn("✓ dusk saved · 2 of 19 colors its own · your status line follows", scr.text())
        self.assertEqual(ccbar.theme_palette("dusk")["red"], "#00ff00")  # what the status line uses
        ed, scr = self.run_editor("t", "e", TAB, ENTER, CLEAR, *"#0f0", ENTER, "s", ESC, ESC)
        self.assertEqual(ed.view, "layout")
        self.assertEqual(ed.cfg["theme"], "dusk")
        self.assertEqual(ed.history, [])  # nothing to undo in the layout


class Unsaved(ThemeEditor):
    def test_esc_without_changes_leaves(self):
        ed, scr = self.edit(ESC)
        self.assertIsNone(ed.te)
        self.assertIn("─ Themes ", scr.text())
        self.assertIn("dusk", scr.highlighted())

    def test_esc_with_changes_asks(self):
        _ed, scr = self.edit(TAB, RIGHT, ESC)
        self.assertIn("Unsaved colors: save them?", scr.text())
        self.assertEqual(self.footer(scr).strip(), "s save   d discard   esc keep editing")

    def test_save(self):
        ed, scr = self.edit(TAB, RIGHT, ESC, "s")
        self.assertIsNone(ed.te)
        self.assertIn("red", self.file()["colors"])
        self.assertIn("✓ dusk saved", scr.text())

    def test_discard(self):
        before = self.file()
        ed, scr = self.edit(TAB, RIGHT, "q", "d")
        self.assertIsNone(ed.te)
        self.assertEqual(self.file(), before)
        self.assertIn("colors of dusk left as they were", scr.text())

    def test_keep_editing(self):
        for key in (ESC, "x"):
            with self.subTest(key=key):
                ed, scr = self.edit(TAB, RIGHT, ESC, key)
                self.assertTrue(ed.theme_dirty())
                self.assertIn("● unsaved", scr.text())
                self.assertEqual(self.focused(ed), "red")

    def test_a_click_on_another_tab_asks_too(self):
        _ed, scr = self.edit()
        x, y = find(scr, "Usage")
        ed, scr = self.edit(TAB, RIGHT, click(x, y))
        self.assertIn("Unsaved colors: save them?", scr.text())
        ed, scr = self.edit(TAB, RIGHT, click(x, y), "d")
        self.assertEqual(self.tab_name(scr), "Usage")
        ed, scr = self.edit(TAB, RIGHT, click(x, y), ESC)
        self.assertEqual(self.tab_name(scr), "Themes")
        self.assertTrue(ed.theme_dirty())
        ed, scr = self.edit(click(x, y))  # nothing to save: it goes
        self.assertEqual(self.tab_name(scr), "Usage")


class Mouse(ThemeEditor):
    def test_click_a_row_and_the_wheel(self):
        _ed, scr = self.edit()
        x, y = find(scr, "magenta")
        ed, _scr = self.edit(click(x, y))
        self.assertEqual(self.focused(ed), "magenta")
        ed, _scr = self.edit(wheel(), wheel())
        self.assertEqual(self.focused(ed), "gray")
        ed, _scr = self.edit(wheel(down=False))
        self.assertEqual(self.focused(ed), "pink")

    def test_double_click_types_a_hex(self):
        _ed, scr = self.edit()
        x, y = find(scr, "teal")
        _ed, scr = self.edit(click(x, y, double=True))
        self.assertIn("teal: a hex color, #rgb or #rrggbb› #8fbcbb", scr.text())


class Sizes(ThemeEditor):
    def assertFits(self, scr, cols):
        for line in scr.text().splitlines():
            self.assertLessEqual(ccbar.text_width(line), cols)

    def test_80_by_24(self):
        ed, scr = self.edit(rows=24, cols=80)
        self.assertFits(scr, 80)
        self.assertIn("── Colors of dusk · from nord", scr.text())
        self.assertIn("Accents", scr.text())  # two columns
        self.assertIn("esc back", self.footer(scr))
        ed, scr = self.edit(END, rows=24, cols=80)
        self.assertIn("❯ ██ pink", scr.text())

    def test_60_by_16(self):
        ed, scr = self.edit(rows=16, cols=60)
        self.assertFits(scr, 60)
        self.assertIn("❯ ██ black    #3b4252  from nord", scr.text())
        self.assertIn("black #3b4252 · As in nord.", self.message(scr))  # no room for the help under the colors
        self.assertIn("esc back", self.footer(scr))
        self.assertIn("⏎ type a hex", self.footer(scr))
        ed, scr = self.edit(END, rows=16, cols=60)  # it scrolls
        self.assertIn("❯ ██ pink", scr.text())
        self.assertNotIn("black", scr.text().split("Colors of dusk")[1].split("\n", 1)[1][:300])
        self.assertFits(scr, 60)

    def test_too_small(self):
        _ed, scr = self.edit(rows=15, cols=60)
        self.assertIn("Terminal too small", scr.text())


class Modes(ThemeEditor):
    def test_no_color(self):
        with mock.patch.dict(os.environ, {"NO_COLOR": "1"}):
            _ed, scr = self.edit(TAB, TAB)
        text = scr.text()
        self.assertIn("[] black    #3b4252  from nord", text)  # brackets for swatches, the hex still there
        self.assertIn("❯ [] claude   #c98fd8", text)
        self.assertNotIn("██", text.split("Colors of dusk")[1])

    def test_ascii(self):
        self.write_config({"ascii": True, "lines": [ccbar.make_line([{"type": "model"}])]})
        _ed, scr = self.edit(TAB)
        text = scr.text()
        self.assertTrue(text.isascii())
        self.assertIn("## red      #bf616a  from nord", text)
        self.assertIn("Enter type a hex", self.footer(scr))


if __name__ == "__main__":
    unittest.main()
