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
        self.assertEqual(opts, dict(presets=True, themes=True, delay=ccbar.DEMO_DELAY, loop=False, gallery=True,
                                    mine=False, only_mine=False))
        self.assertEqual((ccbar.demo_options(["--mine"])["mine"], ccbar.demo_options(["--mine"])["only_mine"]),
                         (True, False))
        self.assertEqual((ccbar.demo_options(["--only-mine"])["mine"], ccbar.demo_options(["--only-mine"])["only_mine"]),
                         (True, True))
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

    # -- yours: --mine and --only-mine
    def write_mine(self):
        """Your saved presets and themes: a command in each line format, the autosave, broken files."""
        cmd = {"type": "cmd", "command": "touch pwned"}
        ccbar.write_json(ccbar.preset_path("solo"), {"lines": [{"left": [{"type": "model"}, cmd]}]})
        ccbar.write_json(ccbar.preset_path("old-style"), {"lines": [[{"type": "text", "text": "legacy"}, cmd]]})
        ccbar.write_json(ccbar.preset_path("autosave"), {"lines": [{"left": [{"type": "text", "text": "kept"}]}]})
        ccbar.write_json(ccbar.preset_path("no-lines"), {"theme": "nord"})
        with open(ccbar.preset_path("garbled"), "w", encoding="utf-8") as f:
            f.write("{not json")
        ccbar.write_json(ccbar.theme_path("brume"), {"base": "nord", "colors": {"red": "#e8594a"}})
        ccbar.write_json(ccbar.theme_path("smudged"), {"base": "nowhere", "colors": {"red": "red-ish"}})

    def test_mine_adds_yours_after_the_others(self):
        self.write_mine()
        steps, notes = ccbar.demo_steps(mine=True)
        got = [(s["kind"], s["source"], s["name"]) for s in steps]
        self.assertEqual(got[:len(ccbar.BUILTIN_PRESETS)], [("preset", "built-in", n) for n in ccbar.BUILTIN_PRESETS])
        mine = [step for step in got if step[1] == "mine"]
        self.assertEqual(mine, [("preset", "mine", "old-style"), ("preset", "mine", "solo"), ("theme", "mine", "brume")])
        self.assertEqual(got.index(("preset", "mine", "solo")) + 1, got.index(("theme", "built-in", "none")))
        self.assertEqual(got[-1], ("theme", "mine", "brume"))
        self.assertEqual(notes, ["your presets garbled, no-lines cannot be read: left out",
                                 "your theme smudged has mistakes: left out"])
        self.assertEqual(ccbar.demo_steps()[0], [s for s in steps if s["source"] != "mine"], "not without --mine")

    def test_mine_piped(self):
        self.write_mine()
        with mock.patch.object(ccbar.subprocess, "run", side_effect=AssertionError("a command ran")), \
                mock.patch.object(ccbar.subprocess, "Popen", side_effect=AssertionError("a command ran")):
            out = self.main("--mine", "--no-gallery")
        shown = plain(out)
        rows = shown.splitlines()
        self.assertIn("solo  your preset", rows)
        self.assertIn("old-style  your preset", rows)
        self.assertIn("brume  your theme", rows)
        self.assertNotIn("autosave", shown)  # the layout ccbar kept on a load, not a preset you saved
        self.assertNotIn("kept", shown)
        self.assertEqual(shown.count("‹cmd›"), 2, "a command is shown, in either line format, never run")
        self.assertNotIn("touch pwned", shown)
        self.assertIn("legacy", shown)
        self.assertIn("(your presets garbled, no-lines cannot be read: left out)", shown)
        self.assertIn("(your theme smudged has mistakes: left out)", shown)
        self.assertNotIn("Traceback", shown)
        self.assertIn("\033[38;2;232;89;74m", out)  # brume's own red
        for code in ("\033[?1049h", "\033[2J"):
            self.assertNotIn(code, out)

    def test_mine_never_your_data(self):
        self.write_mine()
        ccbar.write_json(ccbar.LAST_INPUT, {"model": {"display_name": "Secret Model 9"},
                                            "cost": {"total_cost_usd": 987.65}})
        shown = plain(self.main("--only-mine"))
        self.assertNotIn("Secret Model", shown)
        self.assertNotIn("987.65", shown)
        self.assertIn("$1.84", shown)

    def test_only_mine(self):
        self.write_mine()
        with mock.patch.object(ccbar, "http_get", side_effect=AssertionError("downloaded")):
            steps, notes = ccbar.demo_steps(mine=True, only_mine=True)
            shown = plain(self.main("--only-mine", "--themes"))
        self.assertEqual([(s["kind"], s["name"]) for s in steps],
                         [("preset", "old-style"), ("preset", "solo"), ("theme", "brume")])
        self.assertEqual(len(notes), 2)
        self.assertIn("brume  your theme", shown.splitlines())
        self.assertNotIn("your preset", shown)  # --themes: no preset, no note about them
        self.assertNotIn("built-in", shown)
        self.assertNotIn("gallery theme", shown)

    def test_mine_terminal(self):
        self.write_mine()
        out, clock = self.run_tty("--only-mine", "--delay", "1")
        self.assertEqual(out.count("\033[H\033[2J"), 3)
        self.assertIn("1/3 · sample data", plain(out))
        self.assertEqual(plain(out).count("(your theme smudged has mistakes: left out)"), 4)  # each step, and after
        self.assertIn("\033[?25h\033[?1049l", out)

    def test_mine_none_saved(self):
        shown = plain(self.main("--mine", "--no-gallery"))
        self.assertIn("(you have no presets or themes of your own)", shown)
        self.assertIn("framed", shown)  # and the rest goes on
        self.assertIn("(you have no themes of your own)", plain(self.main("--mine", "--themes", "--no-gallery")))
        ccbar.write_json(ccbar.theme_path("brume"), {"base": "nord"})
        ccbar.write_json(ccbar.preset_path("autosave"), {"lines": []})  # not one of yours
        shown = plain(self.main("--mine", "--no-gallery"))
        self.assertIn("(you have no presets of your own)", shown)
        self.assertNotIn("themes of your own", shown)
        os.remove(ccbar.theme_path("brume"))
        self.assertEqual(plain(self.main("--only-mine")), "(you have no presets or themes of your own)\n")
        out, clock = self.run_tty("--only-mine")
        self.assertEqual(plain(out), "(you have no presets or themes of your own)\n")  # no screen taken
        self.assertEqual(clock.sleeps, [])

    def test_mine_offline(self):
        self.write_mine()
        with mock.patch.object(ccbar, "http_get", side_effect=offline):
            shown = plain(self.main("--mine"))
        self.assertIn("(the gallery could not be downloaded: it is left out)", shown)
        self.assertIn("solo  your preset", shown.splitlines())

    def test_mine_a_file_gone_during_the_tour(self):
        self.write_mine()
        steps = ccbar.demo_steps(mine=True, only_mine=True)[0]
        os.remove(ccbar.preset_path("solo"))
        self.assertIsNone(ccbar.shown_step(steps[1], {}, {}))
        self.assertIn("legacy", plain(ccbar.shown_step(steps[0], {}, {})))

    def test_an_old_format_line_never_runs_its_command(self):
        # a gallery preset whose line is a plain list (the old format): its cmd is shown as ‹cmd› too
        risky = {"lines": [[{"type": "model"}, {"type": "cmd", "command": "touch pwned"}]]}
        layout = ccbar.without_commands(risky)
        self.assertEqual(layout["lines"][0][1], {"type": "text", "text": "‹cmd›", "style": "dim"})
        self.assertEqual(ccbar.layout_commands(layout), [])
        self.assertEqual(risky["lines"][0][1]["type"], "cmd", "a copy")
        for odd in ({"lines": "x"}, {"lines": [None, 3, {"left": "x"}]}, {}):
            self.assertEqual(ccbar.without_commands(odd), odd)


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
        self.assertEqual(set(ccbar.completions(["demo"])),
                         {"--presets", "--themes", "--delay", "--loop", "--no-gallery", "--mine", "--only-mine"})
        self.assertEqual(ccbar.completions(["demo", "--delay"]), [])
        self.assertIn("ccbar demo", ccbar.USAGE)
        self.assertIn("--only-mine", ccbar.USAGE)


if __name__ == "__main__":
    unittest.main()
