"""ccbar demo: the presets and the themes, built-in and the gallery's, one after the other, with sample data."""
import copy
import io
import json
import os
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from .helpers import ROOT, ccbar, frozen_time, isolated, plain

GALLERY = os.path.join(ROOT, "presets")


def gallery_get(url, *a, **k):
    """http_get, from the gallery of the checkout."""
    for base, folder in ((ccbar.GALLERY_THEMES, os.path.join(GALLERY, "themes")), (ccbar.GALLERY, GALLERY)):
        if url.startswith(base + "/"):
            path = os.path.join(folder, url[len(base) + 1:])
            if os.sep not in url[len(base) + 1:] and "/" not in url[len(base) + 1:] and os.path.exists(path):
                with open(path, encoding="utf-8") as f:
                    return f.read()
    raise ValueError(f"cannot download {url}: HTTP Error 404: Not Found")


def offline(url, *a, **k):
    raise ValueError(f"cannot download {url}: <urlopen error [Errno -3] Temporary failure in name resolution>")


def gallery_index(kind="presets"):
    with open(os.path.join(GALLERY, "themes" if kind == "themes" else "", "index.json"), encoding="utf-8") as f:
        return [e["name"] for e in json.load(f)]


class Clock:
    """time.monotonic and time.sleep of a run, without waiting: a sleep moves the clock, a download too."""

    def __init__(self, stop_after=None):
        self.now, self.sleeps, self.stop_after = 0.0, [], stop_after

    def clock(self):
        return self.now

    def sleep(self, seconds):
        if self.stop_after is not None and len(self.sleeps) >= self.stop_after:
            raise KeyboardInterrupt  # Ctrl-C
        self.sleeps.append(seconds)
        self.now += seconds


class Demo(unittest.TestCase):
    def setUp(self):
        cm = isolated()
        self.tmp = cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)
        for patch in (mock.patch.dict(os.environ, {"COLUMNS": "100"}), frozen_time(),
                      mock.patch.object(ccbar, "http_get", side_effect=gallery_get)):
            patch.__enter__()
            self.addCleanup(patch.__exit__, None, None, None)
        for name in ("NO_COLOR", "CCBAR_ASCII"):
            env = mock.patch.dict(os.environ)
            env.start()
            self.addCleanup(env.stop)
            os.environ.pop(name, None)

    def main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, "argv", ["ccbar", "demo", *args]), redirect_stdout(out), redirect_stderr(err):
            try:
                ccbar.main()
            except SystemExit as e:
                self.assertEqual(err.getvalue(), "")
                raise AssertionError(f"exit {e.code}")
        self.assertEqual(err.getvalue(), "")
        return out.getvalue()

    def run_tty(self, *args, clock=None):
        clock = clock or Clock()
        out = io.StringIO()
        ccbar.run_demo(ccbar.demo_options(list(args)), out=out, sleep=clock.sleep, clock=clock.clock, tty=True)
        return out.getvalue(), clock

    # -- what it shows
    def test_options(self):
        opts = ccbar.demo_options([])
        self.assertEqual(opts, dict(presets=True, themes=True, delay=ccbar.DEMO_DELAY, loop=False, gallery=True))
        self.assertEqual(ccbar.demo_options(["--themes"])["presets"], False)
        self.assertEqual(ccbar.demo_options(["--presets"])["themes"], False)
        self.assertTrue(all(ccbar.demo_options(["--presets", "--themes"])[k] for k in ("presets", "themes")))
        self.assertEqual(ccbar.demo_options(["--delay", "1.5"])["delay"], 1.5)
        self.assertEqual(ccbar.demo_options(["--delay=0"])["delay"], 0)
        self.assertEqual(ccbar.demo_options(["--no-gallery", "--loop"])["gallery"], False)
        for bad in (["--delay"], ["--delay", "soon"], ["--delay", "-1"], ["--delay=nan"], ["--delay", "1e9"]):
            with self.subTest(args=bad), self.assertRaisesRegex(ValueError, "--delay"):
                ccbar.demo_options(bad)
        with self.assertRaisesRegex(ValueError, "usage: ccbar demo"):
            ccbar.demo_options(["zen"])

    def test_steps_presets_then_themes_built_in_then_gallery(self):
        steps, notes = ccbar.demo_steps()
        self.assertEqual(notes, [])
        expected = [("preset", "built-in", n) for n in ccbar.BUILTIN_PRESETS]
        expected += [("preset", "gallery", n) for n in gallery_index()]
        expected += [("theme", "built-in", n) for n in ccbar.THEMES]
        expected += [("theme", "gallery", n) for n in gallery_index("themes")]
        self.assertEqual([(s["kind"], s["source"], s["name"]) for s in steps], expected)
        self.assertTrue(all(s["desc"] for s in steps), "every step has its description")
        self.assertEqual(set(ccbar.THEME_DESCRIPTIONS), set(ccbar.THEMES))

    def test_piped_every_step_once_without_animation(self):
        out = self.main()
        shown = plain(out)
        for name in [*ccbar.BUILTIN_PRESETS, *gallery_index(), *list(ccbar.THEMES)[1:], *gallery_index("themes")]:
            self.assertEqual(len([line for line in shown.splitlines() if line.split("  ")[0] == name]), 1, name)
        for text in [*ccbar.PRESET_DESCRIPTIONS.values(), *ccbar.THEME_DESCRIPTIONS.values(),
                     "Colored blocks, like a shell prompt", "Warm shades on a dark background",
                     "gallery preset", "built-in theme", "(sample data)", "ccbar load NAME"]:
            self.assertIn(text, shown)
        for code in ("\033[?1049h", "\033[?25l", "\033[2J"):  # no screen taken, no cursor hidden
            self.assertNotIn(code, out)
        self.assertGreater(shown.count("Opus 5.5"), 20)  # a status line per step
        self.assertIn("\033[38;2;", out)  # the themes' colors

    def test_a_theme_is_shown_on_the_default_layout_in_its_colors(self):
        steps = {(s["kind"], s["name"]): s for s in ccbar.demo_steps()[0]}
        for name in ("nord", "ember"):
            with self.subTest(theme=name):
                cfg = ccbar.step_config(steps["theme", name], {}, {})
                self.assertEqual(cfg["lines"], ccbar.normalize_config(copy.deepcopy(ccbar.DEFAULT_CONFIG))["lines"])
                self.assertIn(ccbar.ansi_code("cyan", 30, cfg["theme"]), ccbar.step_text(steps["theme", name], cfg, 100))
        self.assertIsInstance(ccbar.step_config(steps["theme", "ember"], {}, {})["theme"], dict)  # not installed
        self.assertEqual(ccbar.custom_themes(), [])
        self.assertEqual(ccbar.saved_presets(), [])

    def test_only_presets_or_only_themes(self):
        presets = plain(self.main("--presets")).split("(sample data)")[0]  # the hint names both
        self.assertIn("powerline", presets)
        self.assertNotIn("catppuccin", presets)
        self.assertNotIn("theme", presets)
        themes = plain(self.main("--themes")).split("(sample data)")[0]
        self.assertIn("catppuccin", themes)
        self.assertIn("lagoon", themes)
        self.assertNotIn("powerline", themes)
        self.assertNotIn("preset", themes)

    def test_sample_data_never_yours(self):
        mine = {"model": {"display_name": "Secret Model 9"}, "cost": {"total_cost_usd": 987.65},
                "workspace": {"current_dir": "/home/someone/secret-project"}}
        ccbar.write_json(ccbar.LAST_INPUT, mine)
        ccbar.write_json(ccbar.CONF_PATH, {"lines": [ccbar.make_line([{"type": "text", "text": "my own line"}])],
                                           "budget_day": 777, "theme": "nord"})
        shown = plain(self.main())
        for secret in ("Secret Model", "987.65", "secret-project", "my own line", "777"):
            self.assertNotIn(secret, shown)
        self.assertIn("$1.84", shown)

    def test_your_theme_on_the_presets_and_your_ascii_mode(self):
        ccbar.write_json(ccbar.CONF_PATH, {"theme": "nord"})
        steps = ccbar.demo_steps(themes=False, gallery=False)[0]
        cfg = ccbar.step_config(steps[0], ccbar.demo_base(), {})
        self.assertEqual(cfg["theme"], "nord")
        ccbar.write_json(ccbar.CONF_PATH, {"ascii": True})
        shown = self.main("--no-gallery")
        self.assertTrue(shown.isascii(), [c for c in shown if not c.isascii()][:5])

    def test_ascii_and_no_color(self):
        with mock.patch.dict(os.environ, {"CCBAR_ASCII": "1", "NO_COLOR": "1"}):
            out = self.main()
        self.assertTrue(out.isascii(), [c for c in out if not c.isascii()][:5])
        self.assertNotRegex(out, r"\033\[(3\d|4\d|38;|48;)")

    def test_terminal_width(self):
        for columns in (60, 80, 140):
            with self.subTest(columns=columns), mock.patch.dict(os.environ, {"COLUMNS": str(columns)}):
                lines = plain(self.main("--no-gallery")).splitlines()  # a gallery preset may not fit in 60
                self.assertLessEqual(max(ccbar.text_width(line) for line in lines if "ccbar " not in line),
                                     columns)
                if columns == 140:  # the layouts take the room they are given, as in Claude Code
                    self.assertGreater(max(ccbar.text_width(line) for line in lines), 100)

    def test_never_runs_a_command(self):
        risky = {"lines": [{"left": [{"type": "model"}, {"type": "cmd", "command": "touch pwned"}]}]}
        pages = {f"{ccbar.GALLERY}/index.json": json.dumps([{"name": "risky", "description": "Runs a command"}]),
                 f"{ccbar.GALLERY}/risky.json": json.dumps(risky)}

        def get(url, *a, **k):
            if url in pages:
                return pages[url]
            return gallery_get(url)
        with mock.patch.object(ccbar, "http_get", side_effect=get), \
                mock.patch.object(ccbar.subprocess, "run", side_effect=AssertionError("a command ran")):
            shown = plain(self.main("--presets"))
        self.assertIn("risky", shown)
        self.assertIn("‹cmd›", shown)
        self.assertNotIn("touch pwned", shown)

    def test_gallery_text_cannot_act_on_the_terminal(self):
        index = [{"name": "sly", "description": "Nice\033]0;owned\007 \033[2Jlayout\nsecond line"}]
        pages = {f"{ccbar.GALLERY}/index.json": json.dumps(index),
                 f"{ccbar.GALLERY}/sly.json": json.dumps({"lines": [{"left": [{"type": "model"}]}]})}
        with mock.patch.object(ccbar, "http_get", side_effect=lambda url, *a, **k: pages.get(url) or offline(url)):
            out = self.main("--presets")
        self.assertIn("Nice]0;owned [2Jlayoutsecond line", out)
        self.assertNotIn("\033]0;", out)

    # -- without the gallery
    def test_offline_built_in_ones_and_a_note(self):
        with mock.patch.object(ccbar, "http_get", side_effect=offline) as get:
            out = self.main()
        self.assertEqual(get.call_count, 1, "one failed download is enough to know")
        shown = plain(out)
        self.assertIn("(the gallery could not be downloaded: built-in presets and themes only)", shown)
        for name in [*ccbar.BUILTIN_PRESETS, *list(ccbar.THEMES)[1:]]:
            self.assertIn(name, shown)
        self.assertNotIn("powerline", shown)
        self.assertNotIn("Error", shown)

    def test_no_gallery_never_downloads(self):
        with mock.patch.object(ccbar, "http_get", side_effect=AssertionError("downloaded")):
            shown = plain(self.main("--no-gallery"))
        self.assertIn("framed", shown)
        self.assertNotIn("could not be downloaded", shown)

    def test_a_gallery_item_that_does_not_download_is_skipped(self):
        def get(url, *a, **k):
            if url.endswith(("/zen.json", "/ember.json")):
                raise ValueError(f"cannot download {url}: timed out")
            if url.endswith("/lagoon.json"):
                return json.dumps({"base": "nowhere", "colors": {"red": "not a color"}})
            if url.endswith("/gauges.json"):  # a layout that does not render
                return json.dumps({"lines": [{"left": [{"type": "model"}]}], "width": "wide"})
            return gallery_get(url)
        with mock.patch.object(ccbar, "http_get", side_effect=get):
            shown = plain(self.main())
        names = [line.split("  ")[0] for line in shown.splitlines()]
        for gone in ("zen", "ember", "lagoon", "gauges"):
            self.assertNotIn(gone, names)
        for kept in ("powerline", "pastel"):
            self.assertIn(kept, names)

    # -- in a terminal
    def test_terminal_a_screen_per_step_at_the_pace_asked(self):
        out, clock = self.run_tty("--no-gallery", "--delay", "2.5")
        steps = len(ccbar.BUILTIN_PRESETS) + len(ccbar.THEMES)
        self.assertTrue(out.startswith("\033[?1049h\033[?25l"))
        self.assertEqual(out.count("\033[H\033[2J"), steps)
        self.assertEqual(clock.sleeps, [2.5] * steps)  # between the steps, and after the last one
        frames = out.split("\033[H\033[2J")[1:]
        self.assertIn(f"1/{steps} · sample data · Ctrl-C to stop", plain(frames[0]))
        self.assertIn("A line each for the session", plain(frames[0]))
        self.assertIn("Cool, muted arctic blues", plain(frames[len(ccbar.BUILTIN_PRESETS) + 2]))
        self.assertIn("\033[?25h\033[?1049l", frames[-1])
        self.assertTrue(plain(out).rstrip().endswith("or ccbar theme add gallery/NAME"))

    def test_downloads_take_from_the_wait(self):
        clock = Clock()

        def slow(url, *a, **k):
            clock.now += 1.5
            return gallery_get(url)
        with mock.patch.object(ccbar, "http_get", side_effect=slow):
            _out, clock = self.run_tty("--presets", "--delay", "4", clock=clock)
        built_in = len(ccbar.BUILTIN_PRESETS)
        self.assertEqual(clock.sleeps[:built_in - 1], [4] * (built_in - 1))
        self.assertEqual(clock.sleeps[built_in - 1:-1], [2.5] * len(gallery_index()))  # 4 s minus the download

    def test_ctrl_c_restores_the_terminal(self):
        out, clock = self.run_tty("--no-gallery", clock=Clock(stop_after=2))
        self.assertEqual(out.count("\033[H\033[2J"), 3)
        self.assertTrue(out.rstrip().endswith(plain(ccbar.demo_hint()).strip() + "\033[0m"))
        self.assertIn("\033[?25h\033[?1049l", out)
        self.assertLess(out.index("\033[?25l"), out.index("\033[?25h"))

    def test_ctrl_c_while_the_gallery_downloads(self):
        with mock.patch.object(ccbar, "http_get", side_effect=KeyboardInterrupt):
            out = self.main()
        self.assertEqual(out, "\n")

    def test_loop_starts_over_until_ctrl_c(self):
        steps = len(ccbar.BUILTIN_PRESETS) + len(ccbar.THEMES)
        out, _clock = self.run_tty("--no-gallery", "--loop", "--delay", "1", clock=Clock(stop_after=steps + 3))
        self.assertEqual(out.count("\033[H\033[2J"), steps + 4)
        self.assertEqual(out.count(f"1/{steps} ·"), 2)
        self.assertIn("\033[?25h\033[?1049l", out)

    def test_loop_piped_shows_each_once(self):
        shown = plain(self.main("--no-gallery", "--loop"))
        self.assertEqual(shown.count("A line each for the session"), 1)

    def test_bad_arguments(self):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, "argv", ["ccbar", "demo", "--delay", "x"]), redirect_stdout(out), \
                redirect_stderr(err), self.assertRaises(SystemExit) as stop:
            ccbar.main()
        self.assertEqual(stop.exception.code, 1)
        self.assertIn("--delay takes a number of seconds", err.getvalue())

    def test_completion(self):
        self.assertIn("demo", ccbar.completions([]))
        self.assertEqual(set(ccbar.completions(["demo"])), {"--presets", "--themes", "--delay", "--loop", "--no-gallery"})
        self.assertEqual(ccbar.completions(["demo", "--delay"]), [])
        self.assertIn("ccbar demo", ccbar.USAGE)


if __name__ == "__main__":
    unittest.main()
