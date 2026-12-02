"""Hex colors and color themes."""
import io
import unittest
from contextlib import redirect_stdout

from .helpers import ccbar, isolated, render
from .test_editor import EditorTest
from .fake_curses import ENTER, ESC


def line(*items):
    return {"lines": [ccbar.make_line(list(items))]}


class HexColors(unittest.TestCase):
    def test_parsing(self):
        self.assertEqual(ccbar.hex_rgb("#d97757"), (217, 119, 87))
        self.assertEqual(ccbar.hex_rgb("#FFF"), (255, 255, 255))
        for bad in ("d97757", "#d9775", "#ggg", "", None, 3):
            self.assertIsNone(ccbar.hex_rgb(bad), bad)

    def test_truecolor_output(self):
        self.assertEqual(ccbar.ansi_code("#d97757", 30), "\033[38;2;217;119;87m")
        self.assertEqual(ccbar.ansi_code("#d97757", 40), "\033[48;2;217;119;87m")
        out = render(line({"type": "cost", "color": "#112233", "bg": "#abc"}), 60)
        self.assertIn("\033[38;2;17;34;51m\033[48;2;170;187;204m$1.84", out)

    def test_unknown_colors_are_ignored(self):
        out = render(line({"type": "cost", "color": "#12345z"}), 60)
        self.assertIn("$1.84", out)
        self.assertNotIn("38;", out)

    def test_closest_terminal_colors(self):
        self.assertEqual(ccbar.rgb_to_256((255, 0, 0)), 196)
        self.assertEqual(ccbar.rgb_to_256((0, 0, 0)), 16)
        self.assertEqual(ccbar.rgb_to_256((128, 128, 128)), 244)
        self.assertEqual(ccbar.rgb_to_256((217, 119, 87)), 173)  # Claude's orange
        self.assertEqual(ccbar.rgb_to_8((250, 10, 10)), 1)
        self.assertEqual(ccbar.rgb_to_8((20, 20, 20)), 0)


class Themes(unittest.TestCase):
    def test_every_theme_covers_every_color(self):
        names = set(ccbar.COLORS) - {"default", "auto"}
        for name, palette in ccbar.THEMES.items():
            if name != "none":
                with self.subTest(theme=name):
                    self.assertEqual(set(palette), names)
                    self.assertTrue(all(ccbar.hex_rgb(v) for v in palette.values()))

    def test_a_theme_changes_the_named_colors(self):
        cfg = line({"type": "cost", "color": "green"})
        self.assertIn("\033[32m$1.84", render(cfg, 60))
        nord = render(dict(cfg, theme="nord"), 60)
        self.assertIn("\033[38;2;163;190;140m$1.84", nord)
        self.assertEqual(render(dict(cfg, theme="nope"), 60), render(cfg, 60))

    def test_hex_and_default_ignore_the_theme(self):
        cfg = line({"type": "cost", "color": "#010203"}, {"type": "model", "color": "default"})
        out = render(dict(cfg, theme="dracula"), 60)
        self.assertIn("\033[38;2;1;2;3m$1.84", out)
        self.assertIn("Opus 5.5", out)
        self.assertNotIn("Opus 5.5\033", out.split("|")[0].replace("\033[0m", ""))

    def test_auto_colors_are_themed(self):
        out = render(dict(line({"type": "quota_5h"}), theme="gruvbox"), 80)  # 63%: warn color
        self.assertIn("38;2;250;189;47", out)

    def test_theme_is_not_part_of_a_layout(self):
        cfg = ccbar.normalize_config(dict(line({"type": "cost"}), theme="nord"))
        self.assertNotIn("theme", ccbar.layout_of(cfg))
        loaded = ccbar.apply_layout(cfg, ccbar.read_preset("minimal"), "minimal")
        self.assertEqual(loaded["theme"], "nord")
        self.assertEqual(ccbar.apply_layout({}, dict(line({"type": "cost"}), theme="dracula"))["theme"], "none")

    def test_preview_with_a_theme(self):
        with isolated(), redirect_stdout(io.StringIO()) as out:
            ccbar.cmd_preview(["minimal", "-s", "--theme", "catppuccin"])
        self.assertIn("38;2;", out.getvalue())
        with isolated(), redirect_stdout(io.StringIO()) as out:
            ccbar.cmd_preview(["minimal", "-s", "--theme=none"])
        self.assertNotIn("38;2;", out.getvalue())
        with isolated(), self.assertRaises(ValueError) as e:
            ccbar.cmd_preview(["-s", "--theme", "nope"])
        self.assertIn("catppuccin", str(e.exception))


class EditorColors(EditorTest):
    def setUp(self):
        super().setUp()
        self.write_config({"lines": [ccbar.make_line([{"type": "cost"}, {"type": "model"}])]})

    def test_typing_a_hex_color(self):
        # first row of the options is the color: ⏎ types a name or a hex code
        ed, scr = self.run_editor(ENTER, ENTER)
        self.assertIn("Color: a name or #rrggbb", scr.text())
        ed, _scr = self.run_editor(ENTER, ENTER, "\x15", *"#D97757", ENTER, ESC)
        self.assertEqual(ed.lines()[0]["left"][0]["color"], "#d97757")
        ed, _scr = self.run_editor(ENTER, ENTER, "\x15", *"abcdef", ENTER, ESC)
        self.assertEqual(ed.lines()[0]["left"][0]["color"], "#abcdef")
        ed, _scr = self.run_editor(ENTER, ENTER, "\x15", *"pink", ENTER, ESC)
        self.assertEqual(ed.lines()[0]["left"][0]["color"], "pink")
        ed, _scr = self.run_editor(ENTER, ENTER, "\x15", *"#zzz", ENTER, ESC)
        self.assertNotIn("color", ed.lines()[0]["left"][0])

    def test_canvas_uses_the_closest_color(self):
        ed, _scr = self.run_editor()
        ed.attr("#d97757")
        self.assertIn((173, -1), ed.pairs)
        ed.cfg["theme"] = "nord"
        ed.attr("green")
        self.assertIn((ccbar.rgb_to_256(ccbar.hex_rgb("#a3be8c")), -1), ed.pairs)

    def test_theme_setting(self):
        fields = [k for k, _f in ccbar.GLOBAL_FIELDS]
        self.assertIn("theme", fields)


if __name__ == "__main__":
    unittest.main()
