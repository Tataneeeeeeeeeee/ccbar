"""The Settings view (g): the settings of the whole status line in groups, changed in place like an element's
options while the canvas above shows them, a sentence on the focused one, and an About block."""
import contextlib
import json
import os
import unittest
from unittest import mock

from .fake_curses import ENTER, ESC, K, FakeScreen, OutOfKeys, click, wheel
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
        names = [(code, lang.name) for code, lang in ccbar.LANGUAGES.items()]
        self.assertEqual(names[:4], [("en", "English"), ("de", "Deutsch"), ("es", "Español"), ("fr", "Français")])
        for n, (value, shown) in enumerate(names + [("auto", "auto")]):
            ed, scr = self.run_editor("g", *[DOWN] * 5, *[RIGHT] * (n + 1))
            self.assertEqual(ed.cfg.get("language", "auto"), value)
            self.assertEqual(scr.highlighted(), [shown])
        ed, _scr = self.run_editor("g", *[DOWN] * 5, RIGHT, RIGHT, ESC, "s")
        with open(ccbar.CONF_PATH, encoding="utf-8") as f:
            self.assertIn('"language": "de"', f.read())
        self.assertEqual(ccbar.configured_language(), "de")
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
            _ed, scr = self.run_editor("g", rows=31, cols=80)  # About in one row under the help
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
                         "The Spent element and the Usage view compare today's cost with it; 0 means no budget.")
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
        ed, _scr = self.run_editor("g", BTAB, BTAB, ENTER)  # desktop alerts
        self.assertTrue(ed.cfg["alerts"])
        ed, scr = self.run_editor("g", BTAB, BTAB, ENTER, "r")
        self.assertFalse(ed.cfg.get("alerts", False))
        self.assertIn("Desktop alerts: back to its default", scr.text())

    def test_the_alerts_pace(self):
        _ed, scr = self.run_editor("g", UP, UP, UP)  # Alerts' last but one: Pace
        self.assertIn("❯ Pace", scr.text())
        self.assertIn("sooner of the two", scr.text())  # the default
        self.assertIn("The quotas' pace for warning ahead", scr.text())
        ed, scr = self.run_editor("g", UP, UP, UP, LEFT)
        self.assertEqual(ed.cfg["alert_pace"], "recent")
        ed, scr = self.run_editor("g", UP, UP, UP, LEFT, LEFT)
        self.assertEqual(ed.cfg["alert_pace"], "window")
        self.assertIn("whole window", scr.text())

    def test_the_reset_alert(self):
        _ed, scr = self.run_editor("g", UP, UP)  # Alerts' last: Back after
        self.assertIn("❯ Back after       90 %", scr.text())  # the default: the alert level's
        self.assertIn("An alert as a quota is available again", scr.text())
        ed, scr = self.run_editor("g", UP, UP, ENTER, "\x15", "0", ENTER)
        self.assertEqual(ed.cfg["alert_reset"], 0)
        self.assertIn("Back after       off", scr.text())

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
                            ([TAB] * 3, "Day"), ([TAB] * 4, "Desktop alerts"), ([TAB] * 5, "Layout"),
                            ([TAB] * 6, "Theme"), ([BTAB], "Layout"), ([BTAB] * 2, "Desktop alerts"), ([UP], "Layout"),
                            ([UP] * 2, "Back after"), ([UP] * 3, "Pace"), ([DOWN] * 5, "Language"),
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
        for cols, rows in ((110, 32), (80, 31), (60, 49)):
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
        self.assertIn("1-9/16", scr.text())
        self.assertIn("Theme: Gives the named colors", scr.text().splitlines()[-3])
        _ed, scr = self.run_editor("g", BTAB, BTAB, rows=24, cols=80)
        self.assertIn("❯ Desktop alerts", scr.text())

    def test_tiny(self):
        for keys in (["g"], ["g", BTAB], ["g", TAB, TAB, TAB, RIGHT]):
            self.run_editor(*keys, rows=16, cols=60)
            self.run_editor(*keys, rows=10, cols=40)
        _ed, scr = self.run_editor("g", BTAB, BTAB, rows=16, cols=60)
        self.assertIn("❯ Desktop alerts", scr.text())


class ThisFolder(View):
    """This folder: which layout Claude Code shows in the folder the editor runs in (self.folder, work/my-app),
    f gives the folder the layout being edited as its own (.ccbar.json), or takes it away after asking; the
    header says when the editor edits a folder's own layout, and saving goes to its file."""
    FOLDER = [TAB] * 5  # Settings: the Layout of This folder

    def setUp(self):
        super().setUp()
        self.file = os.path.join(self.folder, ".ccbar.json")

    def own(self, layout=None, where=None):
        ccbar.write_json(os.path.join(where or self.folder, ".ccbar.json"),
                         layout or {"lines": [ccbar.make_line([{"type": "clock"}])]})

    def run_here(self, *keys, rows=None, cols=None):
        """The editor as `ccbar` opens it in this folder: on its own layout when it has one (start_path)."""
        self.screen = FakeScreen(rows or self.rows, cols or self.cols, keys)
        self.editor = ccbar.Editor(self.screen, ccbar.start_path())
        with contextlib.suppress(OutOfKeys):
            self.editor.run()
        return self.editor, self.screen

    def assertSameFile(self, a, b):  # the folder as the editor sees it (os.getcwd()) may be a resolved path
        self.assertTrue(a and b and ccbar.same_file(a, b), (a, b))

    def read(self, path):
        with open(path) as f:
            return json.load(f)

    def types(self, cfg):
        return [i["type"] for line in cfg["lines"] for zone in ("left", "center", "right") for i in line.get(zone, [])]

    def header(self, scr):
        return scr.text().splitlines()[0]

    def test_global(self):
        _ed, scr = self.run_editor("g", *self.FOLDER)
        text = scr.text()
        self.assertEqual(self.focused(scr), "Layout")
        self.assertIn("This folder", text)
        self.assertIn("❯ Layout           global", text)
        self.assertIn(os.path.join("work", "my-app") + "\n", text + "\n")  # the folder: no file yet
        self.assertIn("f use this layout here", text)
        self.assertIn("Claude Code shows your global layout in", text)  # the help
        self.assertNotIn("◆", self.header(scr))
        self.assertFalse(os.path.exists(self.file))

    def test_use_this_layout_here(self):
        """f, ⏎ or → on Layout, a click on the action or on the value: the layout being edited, unsaved changes
        too, becomes the folder's; your config stays as it was saved; the editor goes on with the folder's file."""
        for keys in (["d", "g", "f"], ["d", "g", *self.FOLDER, ENTER], ["d", "g", *self.FOLDER, RIGHT]):
            with self.subTest(keys):
                ed, scr = self.run_editor(*keys)
                self.assertEqual(self.types(self.read(self.file)), ["cost"])  # the model deleted, not saved
                self.assertEqual(self.types(self.saved()), ["model", "cost"])
                self.assertSameFile(ed.path, self.file)
                self.assertFalse(ed.dirty())
                self.assertIn("✓ this folder has its own layout now: " + os.path.join("my-app", ".ccbar.json"),
                              scr.text())
                self.assertIn("◆ folder my-app", self.header(scr))
                self.assertIn("Layout           its own", scr.text())
                self.assertIn("f back to the global layout", scr.text())
                self.assertIn(".ccbar.json", scr.text())
                os.remove(self.file)
        _ed, first = self.run_editor("g")
        for at in (find(first, "f use this layout here"), find(first, "use this layout here")):
            with self.subTest(click=at):
                ed, _scr = self.run_editor("g", click(*at))
                self.assertSameFile(ed.path, self.file)
                os.remove(self.file)
        x, y = find(first, "Layout           global")
        ed, _scr = self.run_editor("g", click(x + 20, y))  # on its value
        self.assertSameFile(ed.path, self.file)
        self.assertTrue(ccbar.is_trusted(self.file) or not ccbar.layout_commands(self.read(self.file)))

    def test_saving_goes_to_the_folder(self):
        ed, _scr = self.run_editor("g", "f", ESC, "d", "s")
        self.assertEqual(self.types(self.read(self.file)), ["cost"])
        self.assertEqual(self.types(self.saved()), ["model", "cost"])
        # then, as ccbar opens here: on the folder's layout, and saving goes there again
        ed, scr = self.run_here("a", *"clock", ENTER, "s")
        self.assertEqual(self.types(self.read(self.file)), ["cost", "clock"])
        self.assertEqual(self.types(self.saved()), ["model", "cost"])
        self.assertIn("✓ saved to ", scr.text())

    def test_your_own_settings_go_to_your_config(self):
        # the budgets, alerts, ASCII only and language are yours whatever the layout: not in the folder's file
        self.own()
        ed, _scr = self.run_here("g", TAB, TAB, TAB, RIGHT, ESC, "s")
        self.assertEqual(self.saved().get("budget_day"), 1)
        self.assertNotIn("budget_day", self.read(self.file))

    def test_back_to_the_global_layout(self):
        self.own()
        ed, scr = self.run_here("g", "f")
        self.assertIn("Back to the global layout? It removes " + os.path.join("my-app", ".ccbar.json") + " (y/n)",
                      scr.text())
        ed, scr = self.run_here("g", "f", "n")  # no: nothing changes
        self.assertTrue(os.path.exists(self.file))
        self.assertSameFile(ed.path, self.file)
        for keys in (["g", "f", "y"], ["g", *self.FOLDER, ENTER, "y"]):
            with self.subTest(keys):
                self.own()
                ed, scr = self.run_here(*keys)
                self.assertFalse(os.path.exists(self.file))
                self.assertIsNone(ed.path)
                self.assertEqual(self.types(ed.cfg), ["model", "cost"])  # your layout, as saved
                self.assertFalse(ed.dirty())
                self.assertIn("✓ removed " + os.path.join("my-app", ".ccbar.json") + ": back to the global layout",
                              scr.text())
                self.assertIn("Layout           global", scr.text())
                self.assertNotIn("◆", self.header(scr))
        self.own()
        ed, scr = self.run_here("g", "f", "y", ESC, "d", "s")  # saving goes to your config again
        self.assertEqual(self.types(self.saved()), ["cost"])
        self.assertFalse(os.path.exists(self.file))

    def test_the_header(self):
        # your layout: its preset; the folder's own: the folder's name; yours while the folder has one: global
        self.write_config(dict(ccbar.read_preset("minimal"), preset="minimal"))
        _ed, scr = self.run_here()
        self.assertIn("◆ minimal", self.header(scr))
        self.own()
        ed, scr = self.run_here()
        self.assertIn("◆ folder my-app", self.header(scr))
        self.assertIn("this folder has its own layout: you edit " + os.path.join("my-app", ".ccbar.json"), scr.text())
        _ed, scr = self.run_here(rows=24, cols=80)
        self.assertIn("◆ my-app", self.header(scr))  # short
        self.own({"lines": [ccbar.make_line([{"type": "cmd", "command": "echo hi"}])]})  # not trusted: yours
        ed, scr = self.run_here()
        self.assertIsNone(ed.path)
        self.assertIn("◆ global · minimal", self.header(scr))
        self.assertIn(os.path.join("my-app", ".ccbar.json") + " applies here, but has commands not trusted", scr.text())
        _ed, scr = self.run_here("g", *self.FOLDER)
        self.assertIn("❯ Layout           its own", scr.text())
        self.assertIn("which the editor does not edit", " ".join(scr.text().split()))  # the help, wrapped
        ed, scr = self.run_here("g", "f", "y")  # it can go all the same
        self.assertFalse(os.path.exists(self.file))
        self.assertIn("◆ minimal", self.header(scr))

    def test_a_parent_folder(self):
        # as the status line and ccbar project find it: the closest .ccbar.json, here or above
        sub = os.path.join(self.folder, "src")
        os.makedirs(sub)
        self.own()
        os.chdir(sub)
        ed, scr = self.run_here("g", *self.FOLDER)
        self.assertSameFile(ed.path, self.file)
        self.assertIn("◆ folder my-app", self.header(scr))
        self.assertIn(os.path.join("my-app", ".ccbar.json"), scr.text())
        ed, _scr = self.run_here("g", "f", "y")
        self.assertFalse(os.path.exists(self.file))
        ed, _scr = self.run_here("g", "f")  # the folder it runs in, as ccbar project init
        self.assertSameFile(ed.path, os.path.join(sub, ".ccbar.json"))

    def test_another_file(self):
        # ccbar edit FILE: that file; This folder still tells about the folder
        other = os.path.join(self.tmp, "other.json")
        self.screen = FakeScreen(self.rows, self.cols, ["g", *self.FOLDER])
        ed = ccbar.Editor(self.screen, other)
        with contextlib.suppress(OutOfKeys):
            ed.run()
        self.assertIn("◆ other.json", self.header(self.screen))
        self.assertIn("❯ Layout           global", self.screen.text())

    def test_narrow_mouse_no_color_and_ascii(self):
        for cols, rows in ((80, 24), (60, 16)):
            with self.subTest(size=(cols, rows)):
                _ed, scr = self.run_editor("g", *self.FOLDER, rows=rows, cols=cols)
                self.assertIn("❯ Layout           global", scr.text())
                self.assertIn("f use this layout here", scr.text())  # with its rows, scrolled into view
                x, y = find(scr, "f use this layout here")
                ed, scr = self.run_editor("g", *self.FOLDER, click(x, y), rows=rows, cols=cols)
                self.assertSameFile(ed.path, self.file)
                self.assertIn("f back to the global layout", scr.text())
                ed, scr = self.run_editor("g", *self.FOLDER, "f", "y", rows=rows, cols=cols)
                self.assertIsNone(ed.path)
        with mock.patch.dict(os.environ, {"NO_COLOR": "1"}):
            for keys in (["g", *self.FOLDER], ["g", "f"]):
                _ed, scr = self.run_editor(*keys)
                self.assertEqual([a for row in scr.attrs for a in row if a & K.A_COLOR], [])
            os.remove(self.file)
        with mock.patch.dict(os.environ, {"CCBAR_ASCII": "1"}):
            for keys in (["g", *self.FOLDER], ["g", "f"], ["g", "f", "f"]):
                _ed, scr = self.run_editor(*keys)
                self.assertTrue(scr.text().isascii(), scr.text())
            self.assertIn("Layout           its own", scr.text())
            self.assertIn("* global", scr.text())  # ◆ in ASCII: the folder has its own, this is yours

    def test_a_folder_that_is_gone(self):
        # removed under the shell: nothing to tell nor do, and no crash
        with mock.patch.object(ccbar, "current_folder", return_value=None):
            self.assertIsNone(ccbar.start_path())
            ed, scr = self.run_editor("g", *self.FOLDER, "f", ENTER)
            self.assertIsNone(ed.path)
            self.assertIn("Layout           global", scr.text())
            self.assertFalse(os.path.exists(self.file))

    def test_the_key_list(self):
        _ed, scr = self.run_editor("?")
        self.assertIn("f Settings: this folder", " ".join(scr.text().split()))


if __name__ == "__main__":
    unittest.main()
