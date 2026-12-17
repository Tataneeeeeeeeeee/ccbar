"""ccbar render --format tmux|waybar|polybar|plain: the status line in another bar, from the last input."""
import json
import os
import re
import subprocess
import tempfile
import unittest

from .helpers import RUN, ccbar, frozen_time, isolated


def untmux(text):
    return re.sub(r"#\[[^\]]*\]", "", text).replace("##", "#")


def output(*args):
    opts = ccbar.parse_format_args(list(args))
    with frozen_time():
        return ccbar.format_output(opts)


class Spans(unittest.TestCase):
    def test_colors(self):
        line = ("\033[36mOpus\033[0m \033[2m|\033[0m \033[38;5;173mmy\033[0m \033[38;2;1;2;3;1mx\033[0m"
                "\033[41;97mbg\033[0m\033]8;;https://x\alink\033]8;;\a")
        self.assertEqual(ccbar.spans(line), [
            ("Opus ", "#00cdcd", None, False, False), ("| ", None, None, False, True),
            ("my ", "#d7875f", None, False, False), ("x", "#010203", None, True, False),
            ("bg", "#ffffff", "#cd0000", False, False), ("link", None, None, False, False)])

    def test_blanks_take_the_color_before(self):
        self.assertEqual(ccbar.spans("\033[31ma\033[0m \033[31mb\033[0m"), [("a b", "#cd0000", None, False, False)])


class Markup(unittest.TestCase):
    def test_tmux(self):
        self.assertEqual(ccbar.to_tmux("\033[1;31m#1\033[0m"), "#[fg=#cd0000,bg=default,bold,nodim]##1#[default]")
        self.assertEqual(ccbar.to_tmux(""), "")

    def test_polybar(self):
        self.assertEqual(ccbar.to_polybar("\033[31m50%\033[0m"), "%{F#cd0000}50%%%{F-}")
        self.assertEqual(ccbar.to_polybar("\033[2;31mx\033[0m"), "%{F#80cd0000}x%{F-}")
        self.assertEqual(ccbar.to_polybar("\033[41mx\033[0m"), "%{B#cd0000}x%{B-}")

    def test_pango(self):
        self.assertEqual(ccbar.to_pango("\033[1;2;32m<a&b>\033[0m"),
                         '<span foreground="#00cd00" weight="bold" alpha="60%">&lt;a&amp;b&gt;</span>')


class Output(unittest.TestCase):
    def setUp(self):
        cm = isolated()
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)

    def test_zones_in_one_row(self):
        ccbar.write_json(ccbar.CONF_PATH, {"lines": [
            ccbar.make_line([{"type": "model"}], [{"type": "rule"}], [{"type": "cost"}]),
            ccbar.make_line([{"type": "dir"}])]})
        self.assertEqual(output("--format", "plain", "-s"), "Opus 5.5 | $1.84\nmy-app\n")
        self.assertEqual(output("--format", "plain", "-s", "--line", "2"), "my-app\n")
        self.assertEqual(untmux(output("--format", "tmux", "-s").strip()), "Opus 5.5 | $1.84  my-app")
        self.assertEqual(untmux(output("--format", "tmux", "-s", "--join", " · ").strip()),
                         "Opus 5.5 | $1.84 · my-app")

    def test_a_preset_and_a_width(self):
        out = output("--format", "plain", "-s", "--preset", "minimal")
        self.assertIn("Opus 5.5", out)
        wide = output("--format", "plain", "-s", "--preset", "minimal", "--width", "120")
        self.assertEqual(len(wide.splitlines()[0]), 120 - 0)  # zones spread over the width asked
        self.assertEqual(len(wide.splitlines()[0].rstrip()), len(wide.splitlines()[0]))

    def test_waybar(self):
        out = json.loads(output("--format", "waybar", "-s", "--preset", "minimal"))
        self.assertEqual(out["class"], "warn")  # the 5h quota at 63%, past the yellow threshold
        self.assertEqual(out["percentage"], 63)
        self.assertIn("<span", out["text"])
        self.assertIn("Opus 5.5", out["tooltip"])

    def test_the_last_input(self):
        ccbar.write_json(ccbar.CONF_PATH, {"lines": [ccbar.make_line([{"type": "model"}])]})
        self.assertEqual(output("--format", "plain"), "")  # Claude Code never ran ccbar
        with open(ccbar.LAST_INPUT, "w", encoding="utf-8") as f:
            json.dump({"model": {"display_name": "Sonnet 5.5"}}, f)
        self.assertEqual(output("--format", "plain"), "Sonnet 5.5\n")

    def test_no_color_does_not_drop_the_bar_s_colors(self):
        os.environ["NO_COLOR"] = "1"
        self.addCleanup(os.environ.pop, "NO_COLOR", None)
        self.assertIn("#[fg=#", output("--format", "tmux", "-s", "--preset", "minimal"))
        self.assertEqual(os.environ.get("NO_COLOR"), "1")

    def test_mistakes(self):
        for args in ([], ["--format", "html"], ["--format"], ["--format", "tmux", "--line", "0"],
                     ["--format", "tmux", "--width", "x"], ["--format", "tmux", "--bogus"]):
            with self.subTest(args=args), self.assertRaises(ValueError):
                ccbar.parse_format_args(args)
        ccbar.write_json(ccbar.CONF_PATH, {"lines": [ccbar.make_line([{"type": "model"}])]})
        with self.assertRaisesRegex(ValueError, "the layout has 1 line"):
            output("--format", "plain", "-s", "--line", "3")


class Process(unittest.TestCase):
    def test_never_waits_for_the_standard_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, CCBAR_HOME=os.path.join(tmp, "ccbar"), PYTHONUTF8="1")
            p = subprocess.Popen([*RUN, "render", "--format", "plain", "-s"], stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, text=True, encoding="utf-8")
            try:
                out, err = p.communicate(timeout=20)  # stdin stays open: a read would wait forever
            finally:
                p.kill()
            self.assertEqual(p.returncode, 0, err)
            self.assertIn("Opus 5.5", out)
            r = subprocess.run([*RUN, "render", "--format", "html"], capture_output=True, text=True, env=env,
                               stdin=subprocess.DEVNULL, timeout=20)
            self.assertEqual(r.returncode, 1)
            self.assertIn("--format", r.stderr)


if __name__ == "__main__":
    unittest.main()
