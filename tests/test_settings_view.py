"""The Settings view (g): the settings of the whole status line in groups, changed in place like an element's
options while the canvas above shows them, a sentence on the focused one, and an About block."""
import unittest
from unittest import mock

from .fake_curses import ENTER, ESC, K, click, wheel
from .helpers import ccbar
from .test_editor import EditorTest, find

DOWN, UP, RIGHT, LEFT, TAB, BTAB = K.KEY_DOWN, K.KEY_UP, K.KEY_RIGHT, K.KEY_LEFT, "\t", K.KEY_BTAB


class View(EditorTest):
    def setUp(self):
        super().setUp()
        self.write_config({"lines": [ccbar.make_line([{"type": "model"}, {"type": "cost"}])]})

    def footer(self, scr):
        return scr.text().splitlines()[-1]

    def tab(self, scr):
        return scr.highlighted(header=True)[0]

    def focused(self, scr):
        """The focused setting's label."""
        line = next(line for line in scr.text().splitlines() if "❯ " in line)
        return line.split("❯ ")[1].split("  ")[0]


class Screen(View):
    def test_groups_values_and_about(self):
        _ed, scr = self.run_editor("g")
        text = scr.text()
        for expected in ("── Settings · for the whole status line ──", "Look", "Thresholds", "Size", "Budgets", "Alerts",
                         "About", "Your layout — settings apply to every line and show here as you change them",
                         f"ccbar {ccbar.__version__}", "✗ not installed in Claude Code", "not showing? ccbar doctor",
                         "config.json"):
            self.assertIn(expected, text)
        for label, value in (("Theme", "none"), ("Separator", "' | '"), ("Separator color", "default"),
                             ("Separator style", "dim"), ("ASCII only", "off"), ("Language", "auto"),
                             ("Yellow from", "50 %"),
                             ("Red from", "80 %"), ("Total width", "auto"), ("Padding", "0"), ("Auto refresh", "60 s"),
                             ("Day", "none"), ("Week", "none"), ("Month", "none"), ("Desktop alerts", "off"),
                             ("Alert at", "90 %")):
            with self.subTest(label):
                line = next(line for line in text.splitlines() if f" {label}  " in line)
                self.assertEqual(line.split(f" {label}")[1].split()[0], value.split()[0])
        self.assertEqual(self.focused(scr), "Theme")
        self.assertEqual(scr.highlighted(), ["none"])  # the focused value
        self.assertEqual(self.tab(scr), "Settings")
        self.assertTrue(self.footer(scr).startswith(" ↑↓ setting   ←→ change   ⏎ type a value   r reset   "
                                                    "tab next group   w what's new   esc back"))
        self.assertTrue(self.footer(scr).endswith("? all keys"))
        self.assertNotIn("tab views", self.footer(scr))  # tab is the next group here

    def test_language(self):
        """auto, then each language under its own name; it is saved, and applies at the next start (the help
        says so)."""
        ed, scr = self.run_editor("g", *[DOWN] * 5)
        self.assertEqual(self.focused(scr), "Language")
        self.assertIn("applies the next time ccbar starts", " ".join(scr.text().split()))
        languages = [(code, language.name) for code, language in ccbar.LANGUAGES.items()]  # English, Français…
        self.assertEqual(languages[:2], [("en", "English"), ("fr", "Français")])
        for n, (value, shown) in enumerate(languages + [("auto", "auto")]):
            ed, scr = self.run_editor("g", *[DOWN] * 5, *[RIGHT] * (n + 1))
            self.assertEqual(ed.cfg.get("language", "auto"), value)
            self.assertEqual(scr.highlighted(), [shown])
        ed, _scr = self.run_editor("g", *[DOWN] * 5, RIGHT, RIGHT, ESC, "s")
        with open(ccbar.CONF_PATH, encoding="utf-8") as f:
            self.assertIn('"language": "fr"', f.read())
        self.assertEqual(ccbar.configured_language(), "fr")
        self.assertEqual(ccbar.LANG, "en")  # this run's language does not change

    def test_colors(self):
        self.write_config({"warn": 40, "crit": 70, "lines": [ccbar.make_line([{"type": "model"}])]})
        ed, scr = self.run_editor("g")
        for text, color in (("40 %", "yellow"), ("70 %", "red")):
            x, y = find(scr, text)
            self.assertEqual(scr.attrs[y][x], ed.attr(color))

    def test_a_long_config_path_keeps_its_name(self):
        # outside the home folder (a Windows temp folder): cut at its start, never at config.json
        path = "C:\\Users\\RUNNER~1\\AppData\\Local\\Temp\\ccbar-test-abcdefgh\\ccbar\\config.json"
        with mock.patch.object(ccbar.Editor, "about_path", return_value=path):
            _ed, scr = self.run_editor("g")
            self.assertIn("…", next(line for line in scr.text().splitlines() if line.rstrip().endswith("config.json")))
            _ed, scr = self.run_editor("g", rows=30, cols=80)  # About in one row under the help
            self.assertIn("config.json", scr.text())

    def test_installed(self):
        _ed, scr = self.run_editor("i", "g")
        self.assertIn("✓ installed in Claude Code", scr.text())

    def test_the_help_follows_the_focus(self):
        _ed, scr = self.run_editor("g")
        self.assertIn("Gives the named colors its own shades", scr.text())
        _ed, scr = self.run_editor("g", TAB, TAB, TAB)  # the budgets
        lines = scr.text().splitlines()
        at = lines.index(next(line for line in lines if line.strip() == "Day"))
        self.assertEqual(lines[at + 1].strip(),
                         "The spent element and the Usage view compare today's cost with it; 0 means no budget.")
        self.assertEqual(lines[at + 2].strip(), "Alerts, when on, also warn you once a budget is passed.")


class Changes(View):
    def test_the_canvas_shows_each_change(self):
        _ed, scr = self.run_editor("g")
        self.assertIn("Opus 5.5 | $1.84", scr.text())
        ed, scr = self.run_editor("g", DOWN, RIGHT)  # the next separator
        self.assertIn("Opus 5.5 │ $1.84", scr.text())
        self.assertEqual(ed.cfg["separator"], " │ ")
        self.assertIn("' │ '", scr.text())

    def test_type_a_value(self):
        ed, scr = self.run_editor("g", TAB, TAB, TAB, ENTER, "\x15", "1", "5", ENTER)
        self.assertEqual(ed.cfg["budget_day"], 15)
        self.assertIn("$15", scr.text())
        ed, scr = self.run_editor("g", TAB, TAB, TAB, DOWN, ENTER, "\x15", "6", "0", ".", "5", ENTER)
        self.assertEqual(ed.cfg["budget_week"], 60.5)
        ed, scr = self.run_editor("g", TAB, DOWN, ENTER, "\x15", "9", "0", ENTER)
        self.assertEqual(ed.cfg["crit"], 90)

    def test_toggles_and_reset(self):
        ed, _scr = self.run_editor("g", BTAB, ENTER)  # desktop alerts
        self.assertTrue(ed.cfg["alerts"])
        ed, scr = self.run_editor("g", BTAB, ENTER, "r")
        self.assertFalse(ed.cfg.get("alerts", False))
        self.assertIn("Desktop alerts: back to its default", scr.text())

    def test_ascii_only_shows_at_once(self):
        _ed, scr = self.run_editor("g", DOWN, DOWN, DOWN, DOWN, RIGHT)  # Look's last: ASCII only
        self.assertTrue(scr.text().isascii())
        self.assertIn("> ASCII only       on", scr.text())

    def test_one_step_to_undo(self):
        ed, _scr = self.run_editor("g", DOWN, RIGHT, DOWN, RIGHT, ESC, "u")
        self.assertEqual(ed.cfg.get("separator", " | "), " | ")
        self.assertEqual(ed.cfg.get("separator_color", "default"), "default")
        self.assertEqual(len(ed.history), 0)


class Keys(View):
    def test_tab_goes_from_group_to_group(self):
        for keys, label in (([], "Theme"), ([TAB], "Yellow from"), ([TAB, TAB], "Total width"),
                            ([TAB] * 3, "Day"), ([TAB] * 4, "Desktop alerts"), ([TAB] * 5, "Theme"),
                            ([BTAB], "Desktop alerts"), ([UP], "Alert at"), ([DOWN] * 5, "Language"),
                            ([DOWN] * 6, "Yellow from")):
            with self.subTest(keys):
                _ed, scr = self.run_editor("g", *keys)
                self.assertEqual(self.focused(scr), label)
                self.assertEqual(self.tab(scr), "Settings")

    def test_the_other_views_and_back(self):
        for key, view in (("t", "Themes"), ("o", "Presets"), ("$", "Usage")):
            _ed, scr = self.run_editor("g", key)
            self.assertEqual(self.tab(scr), view)
        for key in (ESC, "q", "g"):
            ed, scr = self.run_editor("g", key)
            self.assertEqual(self.tab(scr), "Layout")
            self.assertFalse(self.finished)
            self.assertIsNone(ed.editing)
        _ed, scr = self.run_editor("g", "?")
        self.assertIn("All keys", scr.text())


class Mouse(View):
    def test_click_wheel_and_tabs(self):
        _ed, first = self.run_editor("g")
        x, y = find(first, "Padding")
        _ed, scr = self.run_editor("g", click(x, y))
        self.assertEqual(self.focused(scr), "Padding")
        ed, scr = self.run_editor("g", click(x + 20, y))  # on its value: changes it
        self.assertEqual(ed.cfg["padding"], 1)
        _ed, scr = self.run_editor("g", click(x, y, double=True))  # ⏎: type it
        self.assertIn("Claude Code padding›", scr.text())
        _ed, scr = self.run_editor("g", wheel(), wheel())
        self.assertEqual(self.focused(scr), "Separator color")
        x, y = find(first, "Opus 5.5")
        ed, scr = self.run_editor("g", click(x, y))  # the canvas is there to look at
        self.assertEqual(self.tab(scr), "Settings")
        x, y = find(first, "Themes")
        _ed, scr = self.run_editor("g", click(x + 1, y))
        self.assertEqual(self.tab(scr), "Themes")

    def test_about_what_s_new(self):
        """A click on "w what's new" in About is w; the rest of About is text (ccbar doctor is a command to run
        in a terminal). In three columns, or in one row under the help when the terminal is narrower."""
        version = f"ccbar {ccbar.__version__}"
        for cols, rows in ((110, 32), (80, 30), (60, 41)):
            with self.subTest(size=f"{cols}×{rows}"):
                _ed, first = self.run_editor("g", rows=rows, cols=cols)
                x, y = find(first, version + "  w what's new")
                w = x + len(version) + 2
                for at in (w, w + 2, w + len("w what's new") - 1):  # the key, its label
                    _ed, scr = self.run_editor("g", click(at, y), rows=rows, cols=cols)
                    self.assertIn(f"What's new in ccbar {ccbar.__version__} · the last versions", scr.text())
                    _ed, scr = self.run_editor("g", click(at, y), ESC, rows=rows, cols=cols)
                    self.assertIn("── Settings", scr.text())  # back where it was
                doctor = [find(first, "ccbar doctor")] if "ccbar doctor" in first.text() else []  # cut when narrow
                for at in [(x, y), (w - 1, y), (w + len("w what's new"), y)] + doctor:
                    _ed, scr = self.run_editor("g", click(*at), rows=rows, cols=cols)
                    self.assertNotIn("What's new in", scr.text())
                    self.assertIn("── Settings", scr.text())


class Narrow(View):
    def test_80_by_24(self):
        _ed, scr = self.run_editor("g", rows=24, cols=80)
        text = scr.text()
        for expected in ("Look", "Size", "Alerts", "Theme", "Gives the named colors its own shades"):
            self.assertIn(expected, text)  # two columns, then the help with the rows left
        self.assertNotIn("About", text)
        self.assertIn("esc back", self.footer(scr))
        # a taller layout: the groups scroll, and the help goes on the message line
        self.write_config(ccbar.read_preset("framed"))
        _ed, scr = self.run_editor("g", rows=24, cols=80)
        self.assertIn("1-9/13", scr.text())
        self.assertIn("Theme: Gives the named colors", scr.text().splitlines()[-3])
        _ed, scr = self.run_editor("g", BTAB, rows=24, cols=80)
        self.assertIn("❯ Desktop alerts", scr.text())

    def test_tiny(self):
        for keys in (["g"], ["g", BTAB], ["g", TAB, TAB, TAB, RIGHT]):
            self.run_editor(*keys, rows=16, cols=60)
            self.run_editor(*keys, rows=10, cols=40)
        _ed, scr = self.run_editor("g", BTAB, rows=16, cols=60)
        self.assertIn("❯ Desktop alerts", scr.text())


if __name__ == "__main__":
    unittest.main()
