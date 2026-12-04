"""The first launch: a layout, then colors, then install or not; only when there is no config yet."""
import contextlib
import json
import os
import sys
import unittest
from unittest import mock

from .fake_curses import ENTER, ESC, K, FakeCurses, FakeScreen, OutOfKeys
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

    def test_first_step(self):
        text = self.run_welcome()
        self.assertIn("Welcome to ccbar · 1/2 · pick a layout", text)
        for name in BUILT_IN:
            self.assertIn(name, text)
        self.assertIn("more in the gallery", text)
        self.assertFalse(os.path.exists(ccbar.CONF_PATH))  # nothing written while you look

    def test_the_canvas_shows_the_row(self):
        self.run_welcome(*DOWN)  # framed
        self.assertIn("╭─", self.screen.text())
        framed = ccbar.apply_layout(ccbar.load_config(), ccbar.read_preset("framed"))
        self.assertEqual(ccbar.layout_of(self.editor.cfg), ccbar.layout_of(framed))

    def test_layout_theme_no_install(self):
        text = self.run_welcome(*DOWN, ENTER, *DOWN * 2, ENTER, "n")
        cfg = self.config()
        self.assertEqual((cfg["preset"], cfg["theme"]), ("framed", "nord"))
        self.assertFalse(self.installed())
        self.assertIn("saved · i installs it in Claude Code", text)
        self.assertNotIn("Welcome", text)  # on to the editor
        self.assertFalse(self.editor.dirty())

    def test_install(self):
        text = self.run_welcome(ENTER, ENTER, "y")
        self.assertTrue(self.installed())
        self.assertIn("installed", text)
        self.assertEqual(self.config()["preset"], "default")

    def test_theme_step_starts_on_the_layouts_theme(self):
        text = self.run_welcome(*DOWN, ENTER)
        self.assertIn("2/2 · pick colors", text)
        self.assertEqual(self.editor.cfg["theme"], ccbar.apply_layout(ccbar.load_config(), ccbar.read_preset("framed"))["theme"])

    def test_escape_skips(self):
        self.run_welcome(ESC, ESC, "n")
        cfg = self.config()  # written anyway: it does not show again
        self.assertEqual(ccbar.layout_of(ccbar.load_config()), ccbar.layout_of(ccbar.DEFAULT_CONFIG))
        self.assertNotIn("preset", cfg)

    def test_gallery(self):
        text = self.run_welcome(*DOWN * 4, ENTER)  # downloads the list
        self.assertIn("zen", text)
        self.assertIn("One quiet line", text)
        self.run_welcome(*DOWN * 4, ENTER, *DOWN * 4, ENTER, ENTER, "n")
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
