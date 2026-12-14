"""The editor's frame: the header (tabs and state), the views, the zone ruler, the footer and the ? key list."""
import re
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
        self.assertTrue(self.header(scr).startswith(" ✻ ccbar    Layout"))  # the logo fits with the tabs

    def test_state_while_a_view_previews(self):
        # the preset and unsaved changes are your layout's, not the previewed preset's or theme's
        load_minimal = ("o", K.KEY_DOWN, K.KEY_DOWN, K.KEY_DOWN, ENTER)
        _ed, scr = self.run_editor(*load_minimal, "o", K.KEY_DOWN)
        self.assertEqual(self.tab(scr), "Presets")
        self.assertIn("Previewing sections", scr.text())
        self.assertIn("◆ minimal  ● unsaved  ◉ sample", self.header(scr))
        _ed, scr = self.run_editor(*load_minimal, "t", K.KEY_DOWN, K.KEY_DOWN)
        self.assertEqual(self.tab(scr), "Themes")
        self.assertIn("◆ minimal  ● unsaved  ◉ sample", self.header(scr))
        _ed, scr = self.run_editor("o", K.KEY_DOWN, K.KEY_DOWN)  # nothing loaded, nothing changed
        self.assertNotIn("◆", self.header(scr))
        self.assertNotIn("unsaved", self.header(scr))
        ed, scr = self.run_editor("y", "o", K.KEY_DOWN, ESC)  # back on the layout: the same
        self.assertIsNone(ed.own)
        self.assertIn("● unsaved", self.header(scr))

    def test_click_a_tab(self):
        _ed, first = self.run_editor()
        x, y = find(first, "Presets")
        ed, scr = self.run_editor(click(x + 1, y))
        self.assertEqual(self.tab(scr), "Presets")


class Views(Frame):
    def test_tab_cycles(self):
        expected = [("Themes", "─ Themes "), ("Presets", "─ Presets "), ("Usage", " Days "), ("Settings", "─ Settings ")]
        for n, (name, shown) in enumerate(expected, 1):
            with self.subTest(name):
                ed, scr = self.run_editor(*[TAB] * n)
                self.assertEqual(self.tab(scr), name)
                self.assertIn(shown, scr.text())  # the view
        # in Settings, tab goes to the next group of settings, as in an element's options; esc goes back
        ed, scr = self.run_editor(*[TAB] * 5)
        self.assertEqual(self.tab(scr), "Settings")
        self.assertIn("❯ Yellow from", scr.text())
        ed, scr = self.run_editor(*[TAB] * 5, ESC)
        self.assertEqual((ed.view, self.tab(scr)), ("layout", "Layout"))
        self.assertNotIn("─ Settings ", scr.text())

    def test_shift_tab_goes_back(self):
        ed, scr = self.run_editor(BTAB)
        self.assertEqual(self.tab(scr), "Settings")
        ed, scr = self.run_editor("$", BTAB)
        self.assertEqual(self.tab(scr), "Presets")
        ed, scr = self.run_editor("t", BTAB)
        self.assertEqual(ed.view, "layout")
        ed, scr = self.run_editor(BTAB, BTAB, BTAB)  # in Settings: the previous group (This folder, then Alerts)
        self.assertEqual(self.tab(scr), "Settings")
        self.assertIn("❯ Desktop alerts", scr.text())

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
        self.assertIn("none         ██████████████  current", scr.text())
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
                               (["g"], "r reset   tab next group"), (["t"], "⏎ apply"), (["?"], "esc close"),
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

    def test_esc_stays_when_keys_are_left_out(self):
        # esc is the way back: the keys before it go first
        for keys, cols, rows, expected in (([ENTER], 80, 24, "esc back to the line"), (["g"], 60, 16, "esc back"),
                                           (["a"], 60, 16, "esc cancel"), (["o"], 80, 24, "esc back")):
            with self.subTest(keys):
                _ed, scr = self.run_editor(*keys, cols=cols, rows=rows)
                self.assertIn(expected, self.footer(scr))
                self.assertLessEqual(ccbar.text_width(self.footer(scr)), cols - 1)
        _ed, scr = self.run_editor(ENTER, cols=80)
        self.assertIn("↑↓ option", self.footer(scr))  # from the end, not from the start

    def test_the_main_hints_stay_at_60_columns(self):
        # each context keeps what it is for, before tab and ? (whose hints go first: the header shows the views)
        for keys, expected in (([], ["⏎ options", "a add", "←→↑↓ select", "q quit"]),
                               (["$"], ["←→ days · projects · models", "↑↓ pick a day", "esc back"]),
                               (["g"], ["←→ change", "⏎ type a value", "esc back"]),
                               ([ENTER], ["←→ change", "⏎ type a value", "esc back to the line"]),
                               (["o", K.KEY_DOWN], ["↑↓ preview", "⏎ load", "s keep", "esc back"]),
                               (["t"], ["↑↓ preview", "⏎ apply", "n new from this", "esc back"])):
            with self.subTest(keys):
                _ed, scr = self.run_editor(*keys, cols=60, rows=16)
                footer = self.footer(scr)
                for hint in expected:
                    self.assertIn(hint, footer)
                self.assertNotIn("tab views", footer)
                self.assertLessEqual(ccbar.text_width(footer), 59)
                _ed, scr = self.run_editor(*keys, "?", cols=60, rows=16)  # ? works without its hint
                self.assertIn("All keys", scr.text())

    def test_every_order_names_keys_of_its_context(self):
        for context, order in ccbar.Editor.FOOTER_ORDER.items():
            with self.subTest(context):
                keys, right = ccbar.Editor.FOOTER[context]
                self.assertLessEqual(set(order), {k for k, _label in keys + right})
                self.assertEqual(len(set(order)), len(order))

    def test_long_lines_end_with_an_ellipsis(self):
        # cut text says so, instead of stopping mid-word
        _ed, scr = self.run_editor("a", cols=60, rows=16)
        lines = scr.text().splitlines()
        self.assertTrue(lines[-3].rstrip().endswith("…"), lines[-3])  # the add dialog's message
        title = next(line for line in lines if "Add an element" in line)
        self.assertIn("…", title)
        self.assertEqual(ccbar.fit("abcdef", 4), "abc…")
        self.assertEqual(ccbar.fit("abc", 4), "abc")
        self.assertEqual(ccbar.fit("abc", 0), "")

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
                         "double-click  its options", "tab  next view", "t  themes", "New in 2.8:"):
            self.assertIn(expected, text)
        self.assertEqual(self.footer(scr).strip(), "w what's new   esc close")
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
        self.assertIn("1-16/", scr.text())  # the "New in 2.8" line takes one row at 80 columns
        _ed, scr = self.run_editor("?", K.KEY_DOWN, rows=24, cols=80)
        self.assertIn("2-17/", scr.text())

    def test_the_keys_of_the_views(self):
        _ed, scr = self.run_editor("?")
        text = scr.text()
        for expected in ("In the views", "n  Themes: new from it", "g  Usage: budgets",
                         "d  Themes: delete yours", "e  Themes: edit colors", "Home End  first, last row"):
            self.assertIn(expected, text)
        for context, key in (("themes", "n"), ("usage", "g"), ("usage-projects", "g"), ("themes-yours", "d")):
            self.assertIn(key, [k for k, _label in ccbar.Editor.FOOTER[context][0]])

    def test_new_in_2_8(self):
        keys = [k for col in ccbar.Editor.KEY_LIST for _group, pairs in col for k, _label in pairs]
        self.assertIn("t", keys)  # the themes, where i imports a terminal's colors
        self.assertIn("i", [k for k, _label in ccbar.Editor.FOOTER["themes"][0]])
        self.assertIn(("i", "Themes: import colors"), [pair for col in ccbar.Editor.KEY_LIST for _group, pairs in col
                                                       for pair in pairs])
        self.assertIn("t, then i", ccbar.Editor.NEW_IN[1])
        self.assertTrue(ccbar.Editor.NEW_IN[0].startswith("New in " + ".".join(ccbar.__version__.split(".")[:2])))
        for cols, rows in ((110, 32), (80, 24), (60, 16)):  # whole, on one line or two
            with self.subTest(cols=cols):
                _ed, scr = self.run_editor("?", cols=cols, rows=rows)
                bottom = " ".join(line.strip() for line in scr.text().splitlines()[-5:-2])
                self.assertIn("New in 2.8: t, then i: a theme of your terminal's colors.", bottom)

    def test_home_and_end_scroll(self):
        _ed, scr = self.run_editor("?", K.KEY_END, rows=24, cols=80)
        total = re.search(r"\d+-(\d+)/(\d+)", scr.text())
        self.assertEqual(total.group(1), total.group(2))  # the last row shows
        _ed, scr = self.run_editor("?", K.KEY_END, K.KEY_HOME, rows=24, cols=80)
        self.assertIn("1-16/", scr.text())

    def test_three_columns_in_ascii_mode(self):
        # ⏎ reads Enter in ASCII mode, a wider key: the list still takes three columns at 110
        for ascii_only in (False, True):
            with self.subTest(ascii=ascii_only):
                ed, _scr = self.run_editor()
                ed.cfg["ascii"] = ascii_only
                cols, widths = ed.key_columns(110)
                self.assertEqual(len(cols), 3)
                self.assertLessEqual(sum(widths) + 4 * 2 + 4, 110)


class Small(Frame):
    SCENES = {"first": [], "moving": ["m"], "options": [ENTER], "add": ["a"], "presets": ["o"], "presets search": ["o", "/", "m"],
              "themes search": ["t", "/", "n"], "usage": ["$"],
              "settings": ["g"], "themes": ["t"], "keys": ["?"], "width": ["w"], "prompt": ["S"],
              "theme details": ["t", K.KEY_DOWN, K.KEY_DOWN], "new theme": ["t", "n"], "usage projects": ["$", K.KEY_RIGHT],
              "usage models": ["$", K.KEY_LEFT, K.KEY_DOWN], "settings budgets": ["g", TAB, TAB, TAB],
              "settings prompt": ["g", TAB, TAB, TAB, ENTER]}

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


class French(unittest.TestCase):
    """The editor in French, whose words are longer: run in a child, since the language is read at import."""
    CHILD = r"""
import json, os, sys
sys.path.insert(0, sys.argv[1])
import tests  # the tests' environment, then French
os.environ["CCBAR_LANG"] = "fr"
from tests.fake_curses import FakeCurses, FakeScreen, OutOfKeys
from tests.helpers import ccbar
sys.modules["curses"] = FakeCurses()
out = {}
for name, cols, rows, keys in json.loads(sys.argv[2]):
    scr = FakeScreen(rows, cols, keys)
    try:
        ccbar.Editor(scr).run()
    except OutOfKeys:
        pass
    out[name] = scr.text()
print(json.dumps(out))
"""

    @classmethod
    def setUpClass(cls):
        import json
        import os
        import subprocess
        import sys
        scenes = [("options", 80, 24, ["\n"]), ("usage", 80, 24, ["$"]), ("settings", 110, 32, ["g"]),
                  ("themes", 80, 24, ["t"]), ("keys", 110, 32, ["?"]), ("presets", 80, 24, ["o"]),
                  ("small", 60, 16, [])]
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        r = subprocess.run([sys.executable, "-c", cls.CHILD, root, json.dumps(scenes)], capture_output=True,
                           text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr)
        cls.screens = json.loads(r.stdout)

    def footer(self, name):
        return self.screens[name].splitlines()[-1]

    def test_esc_stays_in_the_footer(self):
        self.assertIn("échap retour à la ligne", self.footer("options"))
        self.assertIn("échap retour", self.footer("usage"))
        self.assertIn("échap retour", self.footer("settings"))
        self.assertIn("échap retour", self.footer("presets"))

    def test_nothing_is_cut(self):
        self.assertIn("aucun        ██████████████  actuel", self.screens["themes"])  # the theme none
        bottom = " ".join(line.strip() for line in self.screens["keys"].splitlines()[-5:-2])
        self.assertIn("t, puis i : un thème aux couleurs de ton terminal.", bottom)
        self.assertIn("+ sauver la disposition actuell…", self.screens["presets"])  # cut, and says so
        self.assertIn("⏎ sauver sous…   P partager   / chercher   échap retour", self.footer("presets"))

    def test_every_tab_on_a_small_terminal(self):
        # the French tabs take more room: at 60 columns the logo gets shorter so that none is cut
        header = self.screens["small"].splitlines()[0]
        self.assertIn("Disposition   Thèmes   Presets   Usage   Réglages", header)
        self.assertTrue(header.startswith(" ✻   Disposition"), header)
        self.assertTrue(self.screens["options"].startswith(" ✻ ccbar    Disposition"))  # 80 columns: room for it

    def test_the_yellow_threshold_is_yellow(self):
        self.assertIn("Jaune dès", self.screens["settings"])
        self.assertNotIn("orange", self.screens["settings"])
