"""The first launch: a layout, then colors, then install or not; only when there is no config yet."""
import contextlib
import json
import os
import sys
import unittest
from unittest import mock

from .fake_curses import ENTER, ESC, K, FakeCurses, FakeScreen, OutOfKeys, click, wheel
from .helpers import ccbar, frozen_time, isolated

DOWN = [K.KEY_DOWN]
BUILT_IN = ["default", "framed", "minimal", "sections"]
ZEN = {"lines": [ccbar.make_line([{"type": "model"}, {"type": "cost"}])]}


class Welcome(unittest.TestCase):
    rows, cols = 32, 110

    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(isolated())
        stack.enter_context(frozen_time())
        stack.enter_context(mock.patch.dict(sys.modules, {"curses": FakeCurses()}))
        stack.enter_context(mock.patch.object(ccbar, "fetch_gallery", return_value=[("zen", "One quiet line")]))
        stack.enter_context(mock.patch.object(ccbar, "fetch_layout", return_value=("zen", ZEN)))

    def run_welcome(self, *keys):
        self.screen = FakeScreen(self.rows, self.cols, list(keys))
        self.editor = ccbar.Editor(self.screen, welcome=True)
        with contextlib.suppress(OutOfKeys):
            self.editor.run()
        return self.screen.text()

    def config(self):
        with open(ccbar.CONF_PATH) as f:
            return json.load(f)

    def installed(self):
        if not os.path.exists(ccbar.SETTINGS):
            return False
        with open(ccbar.SETTINGS) as f:
            return "statusLine" in json.load(f)

    def footer(self):
        return self.screen.text().splitlines()[-1]

    def test_first_step(self):
        text = self.run_welcome()
        lines = text.splitlines()
        self.assertIn("✻ ccbar   Welcome — three steps, then the editor", lines[0])
        self.assertNotIn("Presets", lines[0])  # no tabs during the welcome
        self.assertIn("1 Layout", lines[2])
        self.assertIn("2 Colors", lines[2])
        self.assertIn("3 Claude Code", lines[2])
        self.assertIn("── Pick a layout · the line above shows the one you are on", text)
        for name in BUILT_IN:
            self.assertIn(name, text)
        self.assertIn("more in the gallery", text)
        self.assertEqual(self.screen.highlighted(header=True), ["1 Layout", "default"])
        self.assertTrue(self.footer().startswith(" ↑↓ look   ⏎ choose   esc skip this step"))
        self.assertTrue(self.footer().endswith("q skip all"))
        self.assertNotIn("take it", text)  # no hint line of its own: the footer has the keys
        self.assertFalse(os.path.exists(ccbar.CONF_PATH))  # nothing written while you look

    def test_the_canvas_shows_the_row(self):
        self.run_welcome(*DOWN)  # framed
        self.assertIn("╭─", self.screen.text())
        framed = ccbar.apply_layout(ccbar.load_config(), ccbar.read_preset("framed"))
        self.assertEqual(ccbar.layout_of(self.editor.cfg), ccbar.layout_of(framed))

    def test_layout_theme_no_install(self):
        text = self.run_welcome(*DOWN, ENTER, *DOWN * 2, ENTER, *DOWN, ENTER)
        cfg = self.config()
        self.assertEqual((cfg["preset"], cfg["theme"]), ("framed", "nord"))
        self.assertFalse(self.installed())
        self.assertIn("saved · i installs it in Claude Code", text)
        self.assertNotIn("Welcome", text)  # on to the editor
        self.assertFalse(self.editor.dirty())

    def test_install(self):
        text = self.run_welcome(ENTER, ENTER, ENTER)
        self.assertTrue(self.installed())
        self.assertIn("installed", text)
        self.assertEqual(self.config()["preset"], "default")
        self.assertIn("✓ installed", text.splitlines()[0])

    def test_step_bar(self):
        text = self.run_welcome(*DOWN, ENTER)
        self.assertIn("✓ Layout framed  ────────────   2 Colors   ────────────  3 Claude Code", text.splitlines()[2])
        self.assertEqual(self.screen.highlighted(header=True)[0], "2 Colors")
        text = self.run_welcome(*DOWN, ENTER, *DOWN * 2, ENTER)
        self.assertIn("✓ Layout framed", text.splitlines()[2])
        self.assertIn("✓ Colors nord", text.splitlines()[2])
        self.assertEqual(self.screen.highlighted(header=True)[0], "3 Claude Code")

    def test_theme_step(self):
        text = self.run_welcome(*DOWN, ENTER)
        self.assertIn("── Pick colors · the line above follows the one you are on", text)
        theme = ccbar.apply_layout(ccbar.load_config(), ccbar.read_preset("framed"))["theme"]
        self.assertEqual(self.editor.cfg["theme"], theme)  # starts on the layout's theme
        for name in ccbar.all_themes():
            self.assertIn(name, text)
        self.assertEqual(text.count("█" * 14), len(ccbar.all_themes()))  # a row of colors per theme
        self.assertIn("none         ██████████████  your terminal's own colors", text)
        self.assertIn("Only the status line changes color:", text)
        self.assertIn("your terminal and Claude Code keep theirs.", text)
        self.assertIn("Show it in Claude Code now, or later with i.", text)
        self.assertTrue(self.footer().startswith(" ↑↓ look   ⏎ choose   ← back to layouts   esc skip this step"))

    def test_claude_code_step(self):
        text = self.run_welcome(ENTER, ENTER)
        self.assertIn("── Show it in Claude Code", text)
        self.assertIn("Show it in Claude Code now  ccbar install", text)
        self.assertIn("Not now", text)
        self.assertIn("i installs it later", text)
        self.assertIn("~/.claude/settings.json", text)
        self.assertIn("ccbar uninstall", text)
        self.assertNotIn("(y/n)", text)  # a step, not a question
        self.assertIn("Show it in Claude Code now", self.screen.highlighted()[1])
        self.assertIn("← back to colors", self.footer())
        self.assertFalse(os.path.exists(ccbar.CONF_PATH))
        # the note on what comes next names the editor's 2.0 keys
        self.assertIn("The editor: ⏎ options, a add, ? all keys.", text)

    def test_the_editor_after_says_where_the_keys_are(self):
        text = self.run_welcome(ENTER, ENTER, *DOWN, ENTER)
        self.assertIn("now change anything: ⏎ options, a add, ? all keys", text)

    def test_back_keeps_the_choices(self):
        left = K.KEY_LEFT
        text = self.run_welcome(*DOWN, ENTER, *DOWN * 2, ENTER, left, left)
        self.assertEqual(self.screen.highlighted(header=True), ["1 Layout", "framed"])
        self.assertIn("Pick a layout", text)
        self.run_welcome(*DOWN, ENTER, *DOWN * 2, ENTER, left)
        self.assertEqual(self.screen.highlighted(header=True), ["2 Colors", "nord"])
        # back twice, then on again with ⏎: the colors picked are still there
        self.run_welcome(*DOWN, ENTER, *DOWN * 2, ENTER, left, left, ENTER)
        self.assertEqual(self.screen.highlighted(header=True), ["2 Colors", "nord"])
        self.run_welcome(*DOWN, ENTER, *DOWN * 2, ENTER, left, left, ENTER, ENTER, *DOWN, ENTER)
        cfg = self.config()
        self.assertEqual((cfg["preset"], cfg["theme"]), ("framed", "nord"))
        self.assertFalse(self.installed())

    def test_back_on_the_first_step_does_nothing(self):
        self.run_welcome(*DOWN, K.KEY_LEFT)
        self.assertEqual(self.screen.highlighted(header=True), ["1 Layout", "framed"])

    def test_click_a_step_done_to_go_back(self):
        self.run_welcome(*DOWN, ENTER, ENTER, click(6, 2))
        self.assertEqual(self.screen.highlighted(header=True), ["1 Layout", "framed"])

    def test_mouse_on_the_list(self):
        top = 14  # the list's first row on a 110x32 terminal, under the canvas and the section header
        self.run_welcome(click(6, top + 1))
        self.assertEqual(self.screen.highlighted(header=True), ["1 Layout", "framed"])
        self.run_welcome(click(6, top + 1, double=True), wheel(), wheel(), ENTER, ENTER)
        cfg = self.config()
        self.assertEqual(cfg["preset"], "framed")
        self.assertEqual(cfg["theme"], ccbar.all_themes()[2])
        self.assertTrue(self.installed())

    def test_escape_skips(self):
        self.run_welcome(ESC, ESC, ESC)
        cfg = self.config()  # written anyway: it does not show again
        self.assertEqual(ccbar.layout_of(ccbar.load_config()), ccbar.layout_of(ccbar.DEFAULT_CONFIG))
        self.assertNotIn("preset", cfg)
        self.assertFalse(self.installed())

    def test_escape_in_a_step_shows_what_is_kept(self):
        text = self.run_welcome(ESC)
        self.assertIn("✓ Layout default", text.splitlines()[2])

    def test_q_skips_all(self):
        text = self.run_welcome("q")
        self.assertNotIn("Welcome", text)  # the editor
        self.assertIn("saved · i installs it in Claude Code", text)
        self.assertNotIn("preset", self.config())  # written: it does not show again
        self.assertFalse(self.installed())
        # what was picked before q stays
        self.run_welcome(*DOWN, ENTER, "q")
        self.assertEqual(self.config()["preset"], "framed")
        self.assertFalse(self.installed())

    def test_every_step_has_its_keys(self):
        for keys, expected in (([], "esc skip this step"), ([ENTER], "← back to layouts"),
                               ([ENTER, ENTER], "← back to colors   esc not now")):
            with self.subTest(keys):
                self.run_welcome(*keys)
                self.assertIn(expected, self.footer())
                self.assertTrue(self.footer().endswith("q skip all"))

    def test_narrow(self):
        # 80x24: no note on the right, the rest is all there
        self.rows, self.cols = 24, 80
        for keys, expected in (([], ["1 Layout", "framed", "more in the gallery"]),
                               ([ENTER], ["✓ Layout default", "light", "your terminal's own colors"]),
                               ([ENTER, ENTER], ["✓ Colors none", "Not now", "ccbar uninstall puts it back"])):
            with self.subTest(keys):
                text = self.run_welcome(*keys)
                for part in expected:
                    self.assertIn(part, text)
                self.assertIn("3 Claude Code", text.splitlines()[2])
                self.assertNotIn("Everything can be changed", text)
                self.assertTrue(self.footer().endswith("q skip all"))
        self.run_welcome(*DOWN, ENTER, *DOWN * 2, ENTER, ENTER)  # still works to the end
        self.assertEqual(self.config()["theme"], "nord")
        self.assertTrue(self.installed())

    def test_small_terminals(self):
        self.rows, self.cols = 16, 60
        text = self.run_welcome(*DOWN, ENTER, *DOWN * 5)
        self.assertIn("light", text)
        self.assertIn("╭─", text)  # the canvas keeps a few rows
        self.rows, self.cols = 10, 40
        self.assertIn("Terminal too small", self.run_welcome(*DOWN, ENTER))

    def test_ascii(self):
        with mock.patch.dict(os.environ, {"CCBAR_ASCII": "1"}):
            for keys in ([], [ENTER], [ENTER, ENTER]):
                with self.subTest(keys):
                    text = self.run_welcome(*DOWN, *keys)
                    self.assertTrue(text.isascii(), [c for c in text if not c.isascii()][:10])
            self.assertIn("v Layout framed", text)
            self.assertIn(">  Show it in Claude Code now", text)

    def test_no_color(self):
        with mock.patch.dict(os.environ, {"NO_COLOR": "1"}):
            for keys in ([], [ENTER], [ENTER, ENTER]):
                with self.subTest(keys):
                    self.run_welcome(*DOWN, *keys)
                    self.assertEqual([a for row in self.screen.attrs for a in row if a & K.A_COLOR], [])
            self.assertEqual(self.screen.highlighted(header=True)[0], "3 Claude Code")  # in reverse video

    def test_gallery(self):
        text = self.run_welcome(*DOWN * 4, ENTER)  # downloads the list
        self.assertIn("zen", text)
        self.assertIn("One quiet line", text)
        self.run_welcome(*DOWN * 4, ENTER, *DOWN * 4, ENTER, ENTER, *DOWN, ENTER)
        self.assertEqual(self.config()["preset"], "zen")
        self.assertIn("zen", dict(ccbar.list_presets()))  # kept as one of yours

    def test_only_without_a_config(self):
        seen = []
        curses = sys.modules["curses"]
        with mock.patch.object(curses, "wrapper", side_effect=lambda fn: seen.append(fn), create=True), \
                mock.patch.object(sys.stdin, "isatty", return_value=True), \
                mock.patch.object(sys.stdout, "isatty", return_value=True), \
                mock.patch.object(ccbar, "Editor") as editor, mock.patch("locale.setlocale"):
            for _ in range(2):
                ccbar.cmd_editor()
                seen[-1](None)
                ccbar.write_json(ccbar.CONF_PATH, {})
            ccbar.cmd_editor("project.json")
            seen[-1](None)
        self.assertEqual([c.kwargs["welcome"] for c in editor.call_args_list], [True, False, False])


if __name__ == "__main__":
    unittest.main()
