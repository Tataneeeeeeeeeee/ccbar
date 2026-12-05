"""NO_COLOR: no colors anywhere, a background as reverse video, the layout unchanged."""
import contextlib
import curses
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from .fake_curses import K, FakeCurses, FakeScreen, OutOfKeys
from .helpers import ROOT, SCRIPT, ccbar, frozen_time, isolated, plain, render

def colors(text):
    """The color parameters left in the SGR sequences of text."""
    found = []
    for params in re.findall(r"\033\[([0-9;]*)m", text):
        found += [p for p in params.split(";") if p.isdigit() and (30 <= int(p) <= 49 or 90 <= int(p) <= 107)]
    return found


class Uncolor(unittest.TestCase):
    def test_sequences(self):
        u = ccbar.uncolor
        self.assertEqual(u("\033[33mx\033[0m"), "x\033[0m")
        self.assertEqual(u("\033[1;31mx"), "\033[1mx")
        self.assertEqual(u("\033[38;5;208;2mx"), "\033[2mx")
        self.assertEqual(u("\033[38;2;217;119;87mx"), "x")
        self.assertEqual(u("\033[44mx"), "\033[7mx")
        self.assertEqual(u("\033[48;2;1;2;3;38;5;9mx"), "\033[7mx")
        self.assertEqual(u("\033[33;44;1mx"), "\033[7;1mx")
        self.assertEqual(u("\033[mx\033[0m"), "\033[mx\033[0m")  # resets stay
        self.assertEqual(u("\033]8;;https://x\a\033[34mPR\033[0m\033]8;;\a"), "\033]8;;https://x\aPR\033[0m\033]8;;\a")
        self.assertEqual(u("plain"), "plain")
        for text in ("\033[38;5;208;48;5;17;1mx", "\033[91;4mx"):
            self.assertEqual(u(u(text)), u(text))

    def test_the_variable(self):
        for value, on in (("1", True), ("anything", True), ("", False)):
            with mock.patch.dict(os.environ, {"NO_COLOR": value}):
                self.assertEqual(ccbar.no_color(), on)
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertFalse(ccbar.no_color())


class StatusLine(unittest.TestCase):
    def layouts(self):
        out = {name: ccbar.read_preset(name) for name, _kind in ccbar.list_presets() if _kind == "built-in"}
        for path in sorted(glob.glob(os.path.join(ROOT, "presets", "*.json"))):
            if not path.endswith("index.json"):
                out[os.path.basename(path)] = ccbar.read_preset(path)
        return out

    def test_every_preset(self):
        for name, layout in self.layouts().items():
            for theme in ("none", "dracula"):
                with self.subTest(name=name, theme=theme):
                    cfg = ccbar.apply_layout(dict(ccbar.DEFAULT_CONFIG), layout)
                    cfg["theme"] = theme
                    colored = render(cfg, 96)
                    with mock.patch.dict(os.environ, {"NO_COLOR": "1"}):
                        bare = render(cfg, 96)
                    self.assertTrue(colors(colored))
                    self.assertEqual(colors(bare), [])
                    self.assertEqual(plain(bare), plain(colored))  # nothing moves

    def test_a_background_is_reverse_video(self):
        layout = ccbar.read_preset(os.path.join(ROOT, "presets", "powerline.json"))
        cfg = ccbar.apply_layout(dict(ccbar.DEFAULT_CONFIG), layout)
        with mock.patch.dict(os.environ, {"NO_COLOR": "1"}):
            out = render(cfg, 96)
        self.assertIn("\033[7m", out)
        self.assertIn("\033[1m", out)  # bold stays


class Commands(unittest.TestCase):
    def run_ccbar(self, *args, no_color=True):
        with tempfile.TemporaryDirectory() as tmp:
            home = os.path.join(tmp, "ccbar")
            os.makedirs(home)
            with open(os.path.join(home, "history.json"), "w") as f:
                json.dump({"days": {"2026-12-02": 5.89}, "sessions": {}, "projects": {}, "models": {}}, f)
            env = dict(os.environ, CCBAR_HOME=home, CLAUDE_CONFIG_DIR=os.path.join(tmp, "claude"), COLUMNS="100",
                       PYTHONUTF8="1", CCBAR_LANG="en", NO_COLOR="1" if no_color else "")
            r = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True, encoding="utf-8",
                               env=env, timeout=30)
        return r.stdout

    def test_no_colors_in_any_output(self):
        for args in (["preview", "-s"], ["preview", os.path.join(ROOT, "presets", "powerline.json"), "-s"],
                     ["usage"], ["doctor"], ["themes"]):
            with self.subTest(args=args):
                self.assertTrue(colors(self.run_ccbar(*args, no_color=False)), "nothing to remove")
                out = self.run_ccbar(*args)
                self.assertEqual(colors(out), [])
                self.assertTrue(plain(out).strip())

    def test_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, CCBAR_HOME=os.path.join(tmp, "c"), CLAUDE_CONFIG_DIR=os.path.join(tmp, "cl"),
                       COLUMNS="100", PYTHONUTF8="1", NO_COLOR="1")
            r = subprocess.run([sys.executable, SCRIPT, "render"], input=json.dumps(ccbar.sample_data()),
                               capture_output=True, text=True, encoding="utf-8", env=env, timeout=30)
        self.assertIn("Opus 5.5", r.stdout)
        self.assertEqual(colors(r.stdout), [])

    def test_doctor_says_so(self):
        self.assertIn("NO_COLOR is set", self.run_ccbar("doctor"))
        self.assertNotIn("NO_COLOR", self.run_ccbar("doctor", no_color=False))


class Editor(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(isolated())
        stack.enter_context(frozen_time())
        stack.enter_context(mock.patch.dict(sys.modules, {"curses": FakeCurses()}))
        stack.enter_context(mock.patch.dict(os.environ, {"NO_COLOR": "1"}))

    def screen(self, layout, keys=()):
        ccbar.write_json(ccbar.CONF_PATH, ccbar.apply_layout(dict(ccbar.DEFAULT_CONFIG), layout))
        scr = FakeScreen(32, 110, list(keys))
        with contextlib.suppress(OutOfKeys):
            ccbar.Editor(scr).run()
        return scr

    def test_no_color_pairs(self):
        scr = self.screen(ccbar.read_preset("framed"))
        self.assertEqual([a for row in scr.attrs for a in row if a & curses.A_COLOR], [])
        self.assertTrue([a for row in scr.attrs for a in row if a & curses.A_BOLD])  # styles stay

    def test_views_and_the_key_list(self):
        for keys in (["t", K.KEY_DOWN], ["?"], ["y"], ["o"], ["o", K.KEY_DOWN, K.KEY_DOWN], ["o", "/", "m"],
                     ["t", "/", "n"], ["\n"], ["\n", K.KEY_DOWN, K.KEY_RIGHT], ["t", K.KEY_DOWN, K.KEY_DOWN, K.KEY_DOWN],
                     ["$"], ["$", K.KEY_RIGHT], ["g"], ["g", "\t", "\t", "\t", K.KEY_RIGHT]):
            with self.subTest(keys):
                scr = self.screen(ccbar.read_preset("framed"), keys)
                self.assertEqual([a for row in scr.attrs for a in row if a & curses.A_COLOR], [])
        scr = self.screen(ccbar.read_preset("framed"), ["?"])
        x = "".join(scr.chars[0]).index(" Layout ")
        self.assertTrue(scr.attrs[0][x + 1] & curses.A_REVERSE)  # the active tab, in reverse video

    def test_options_in_place(self):
        scr = self.screen(ccbar.read_preset("framed"), ["\n"])
        row = next(y for y, r in enumerate(scr.chars) if "❯ Color" in "".join(r))
        x = "".join(scr.chars[row]).index("claude")  # the focused value, in reverse video
        self.assertTrue(scr.attrs[row][x] & curses.A_REVERSE)

    def test_backgrounds_and_the_selection(self):
        line = ccbar.make_line([{"type": "model", "bg": "blue"}, {"type": "cost", "bg": "red"}])
        scr = self.screen({"lines": [line]})
        rev, under = curses.A_REVERSE, curses.A_UNDERLINE
        row = next(y for y, r in enumerate(scr.chars) if "Opus 5.5" in "".join(r))
        x_model = "".join(scr.chars[row]).index("Opus 5.5")
        x_cost = "".join(scr.chars[row]).index("$1.84")
        self.assertTrue(scr.attrs[row][x_model] & rev and scr.attrs[row][x_model] & under)  # selected
        self.assertTrue(scr.attrs[row][x_cost] & rev)  # its background
        self.assertFalse(scr.attrs[row][x_cost] & under)


if __name__ == "__main__":
    unittest.main()
