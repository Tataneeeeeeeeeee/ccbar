"""A layout you did not write (a download, a gallery preset, a project's .ccbar.json, a backup) never runs its shell
commands (cmd elements) before you agree, in either format of a line: zones, or a plain list (the old format, which
ccbar still reads as the left zone). Each path a layout comes in by is checked with both."""
import contextlib
import io
import json
import os
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from unittest import mock

from .fake_curses import ENTER, K, FakeCurses, FakeScreen, OutOfKeys
from .helpers import ccbar, frozen_time, isolated, plain
from .test_presets_view import View

CMD = {"type": "cmd", "command": "touch pwned"}
FORMATS = {
    "zones": {"lines": [{"left": [{"type": "model"}, CMD]}]},
    "old format": {"lines": [[{"type": "model"}, CMD]]},
}
URL = "https://x.example/risky.json"


@contextlib.contextmanager
def no_command():
    """Fails the test if anything tries to start a process (a cmd element would catch the error: the calls are
    counted too)."""
    with mock.patch.object(subprocess, "run", side_effect=AssertionError("a command ran")) as run_, \
            mock.patch.object(subprocess, "Popen", side_effect=AssertionError("a command ran")) as popen:
        yield
    calls = run_.call_args_list + popen.call_args_list
    if calls:
        raise AssertionError(f"a command ran: {calls}")


def serve(pages):
    def get(url, *a, **k):
        if url not in pages:
            raise ValueError(f"cannot download {url}: HTTP Error 404: Not Found")
        return pages[url]
    return mock.patch.object(ccbar, "http_get", side_effect=get)


def run(fn, *args, tty=False):
    with redirect_stdout(io.StringIO()) as out, mock.patch.object(ccbar.sys.stdin, "isatty", return_value=tty):
        fn(list(args))
    return plain(out.getvalue())


def has_cmd(cfg):
    return any(item.get("type") == "cmd" for line in cfg["lines"] for zone in ccbar.ZONES for item in line[zone])


class Layouts(unittest.TestCase):
    def test_commands_are_found(self):
        # what the consent prompts list (ccbar load, restore, project, trust)
        for name, layout in FORMATS.items():
            with self.subTest(name):
                self.assertEqual(ccbar.layout_commands(layout), ["touch pwned"])

    def test_without_commands(self):
        for name, layout in FORMATS.items():
            with self.subTest(name):
                shown = ccbar.without_commands(layout)
                self.assertEqual(ccbar.layout_commands(shown), [])
                self.assertFalse(has_cmd(ccbar.normalize_config(json.loads(json.dumps(shown)))))
                self.assertFalse(has_cmd(ccbar.apply_layout(ccbar.normalize_config({}), shown)))
                self.assertIn({"type": "text", "text": "‹cmd›", "style": "dim"},
                              ccbar.normalize_config(shown)["lines"][0]["left"])
                self.assertEqual(ccbar.layout_commands(layout), ["touch pwned"], "a copy: the layout is unchanged")
        for odd in ({"lines": "x"}, {"lines": [None, 3, {"left": "x"}, [5, "y"]]}, {}):
            self.assertEqual(ccbar.without_commands(odd), odd)


class Downloaded(unittest.TestCase):
    def setUp(self):
        cm = isolated()
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)

    def test_preview(self):
        for name, layout in FORMATS.items():
            with self.subTest(name), serve({URL: json.dumps(layout)}), no_command():
                out = run(ccbar.cmd_preview, URL, "-s")
                self.assertIn("(commands are not run in a preview)", out)
                self.assertIn("Opus 5.5 | ‹cmd›", out)
                # --watch downloads once, then shows it again
                self.assertIn("‹cmd›", plain(ccbar.preview_text([URL, "-s"], fetched=layout)))

    def test_load_asks_first(self):
        for name, layout in FORMATS.items():
            with self.subTest(name), serve({URL: json.dumps(layout)}), no_command():
                with self.assertRaises(ValueError) as e:
                    run(ccbar.cmd_load, URL)
                self.assertIn("$ touch pwned", str(e.exception))
                self.assertIn("--allow-commands", str(e.exception))
                with mock.patch("builtins.input", return_value="n") as asked, self.assertRaises(ValueError):
                    run(ccbar.cmd_load, URL, tty=True)
                asked.assert_called_once()
                self.assertEqual(ccbar.saved_presets(), [])
                self.assertFalse(os.path.exists(ccbar.CONF_PATH))
                run(ccbar.cmd_load, URL, "--allow-commands")  # agreed: loaded, still not run by the load
                self.assertEqual(ccbar.layout_commands(ccbar.load_config()), ["touch pwned"])
                ccbar.delete_preset("risky")
                os.remove(ccbar.CONF_PATH)

    def test_demo(self):
        index = [{"name": "risky", "description": "Runs a command"}]
        for name, layout in FORMATS.items():
            pages = {f"{ccbar.GALLERY}/index.json": json.dumps(index),
                     f"{ccbar.GALLERY}/risky.json": json.dumps(layout)}
            with self.subTest(name), serve(pages), no_command(), frozen_time():
                out = io.StringIO()
                ccbar.run_demo(ccbar.demo_options(["--presets"]), out=out, tty=False)
                shown = plain(out.getvalue())
                self.assertIn("risky", shown)
                self.assertIn("‹cmd›", shown)

    def test_demo_of_yours(self):
        # ccbar demo --mine / --only-mine: your saved presets are shown with the sample data, their commands too
        for name, layout in FORMATS.items():
            ccbar.write_json(ccbar.preset_path("risky"), layout)
            for flag in ("--mine", "--only-mine"):
                with self.subTest(name, flag=flag), serve({}), no_command(), frozen_time():
                    out = io.StringIO()
                    ccbar.run_demo(ccbar.demo_options(["--presets", "--no-gallery", flag]), out=out, tty=False)
                    shown = plain(out.getvalue())
                    self.assertIn("risky  your preset", shown)
                    self.assertIn("‹cmd›", shown)
                    self.assertNotIn("touch pwned", shown)

    def test_share_refuses_them(self):
        # ccbar share, and the gallery's check of a submission, which renders it only when it has no problem
        for name, layout in FORMATS.items():
            with self.subTest(name), no_command(), serve({}):
                problem = "it has Command elements: they run shell commands, which the gallery does not take"
                self.assertIn(problem, ccbar.gallery_problems(layout))
                self.assertIn(problem, ccbar.gallery_problems(ccbar.share_layout(layout)))
                ccbar.write_json(ccbar.preset_path("mine"), layout)
                with self.assertRaises(ValueError) as e:
                    run(ccbar.cmd_share, "mine", "mine", "-d", "Mine", "--print")
                self.assertIn(problem, str(e.exception))


class InTheEditor(View):
    """The Presets view previews a gallery preset with its commands as ‹cmd›, and does not load or keep it."""

    def test_gallery_preview(self):
        for name, layout in FORMATS.items():
            with self.subTest(name), no_command():
                self.pages[f"{ccbar.GALLERY}/risky.json"] = json.dumps(layout)
                _ed, scr = self.run_editor("o", *self.FETCH, ENTER, K.KEY_DOWN)
                self.assertIn("‹cmd›", scr.text())
                self.assertIn("Commands 1, removed until you load it with ccbar load gallery/risky",
                              self.flat(self.details(scr)))
                _ed, scr = self.run_editor("o", *self.FETCH, ENTER, K.KEY_DOWN, ENTER, "s")
                self.assertIn("'risky' runs commands: ccbar load gallery/risky shows them first", scr.text())
                self.assertNotIn("risky", ccbar.saved_presets())


class InTheWelcome(unittest.TestCase):
    """The first launch previews the gallery's layouts too."""

    def test_gallery_preview(self):
        down = [K.KEY_DOWN] * 4
        for name, layout in FORMATS.items():
            with self.subTest(name), isolated(), frozen_time(), no_command(), \
                    mock.patch.dict(sys.modules, {"curses": FakeCurses()}), \
                    mock.patch.object(ccbar, "fetch_gallery", return_value=[("risky", "Runs a command")]), \
                    mock.patch.object(ccbar, "fetch_layout", return_value=("risky", layout)):
                for keys in (down + [ENTER] + down, down + [ENTER] + down + [ENTER]):
                    screen = FakeScreen(32, 110, list(keys))
                    with contextlib.suppress(OutOfKeys):
                        ccbar.Editor(screen, welcome=True).run()
                    self.assertIn("‹cmd›", screen.text())
                self.assertIn("'risky' runs commands", screen.text())
                self.assertNotIn("risky", ccbar.saved_presets())
                self.assertFalse(os.path.exists(ccbar.CONF_PATH))


class InAProject(unittest.TestCase):
    """A .ccbar.json (in a repository you cloned) runs its commands once you trust it, not before."""

    def test_untrusted(self):
        for name, layout in FORMATS.items():
            with self.subTest(name), isolated() as tmp, no_command():
                root = os.path.join(tmp, "repo")
                ccbar.write_json(os.path.join(root, ".ccbar.json"), layout)
                data = ccbar.sample_data()
                data["workspace"]["current_dir"] = root
                cfg, path = ccbar.effective_config(ccbar.session_folder(data))
                self.assertEqual(path, os.path.join(root, ".ccbar.json"))
                self.assertFalse(has_cmd(cfg))
                self.assertIn("‹cmd: ccbar trust›", plain(ccbar.render_text(data, cfg, json.dumps(data), True)))
                cwd = os.getcwd()
                os.chdir(root)
                try:
                    shown = run(ccbar.cmd_project)
                finally:
                    os.chdir(cwd)
                self.assertIn("not trusted", shown)
                self.assertIn("$ touch pwned", shown)
                with self.assertRaises(ValueError):  # the editor does not open it either
                    ccbar.editable_config(path)
                ccbar.trust(path)
                self.assertTrue(has_cmd(ccbar.effective_config(root)[0]))  # trusted: now it would run


class Restored(unittest.TestCase):
    """ccbar restore: --yes is not consent to a backup's commands, in its config or its presets."""

    def test_restore_asks_first(self):
        for name, layout in FORMATS.items():
            for part in ("config", "presets"):
                with self.subTest(name, part=part), isolated() as tmp, no_command():
                    backup = os.path.join(tmp, "b.json")
                    data = {"kind": "ccbar backup", "config": layout} if part == "config" else \
                        {"kind": "ccbar backup", "presets": {"x": layout}}
                    ccbar.write_json(backup, data)
                    with self.assertRaises(ValueError) as e:
                        run(ccbar.cmd_restore, backup, "--yes")
                    self.assertIn("--allow-commands", str(e.exception))
                    with mock.patch("builtins.input", return_value="n") as asked, self.assertRaises(ValueError):
                        run(ccbar.cmd_restore, backup, "--yes", tty=True)
                    asked.assert_called_once()
                    with redirect_stdout(io.StringIO()) as out, \
                            mock.patch.object(ccbar.sys.stdin, "isatty", return_value=False), \
                            self.assertRaises(ValueError):
                        ccbar.cmd_restore([backup, "--yes"])
                    self.assertIn("$ touch pwned", out.getvalue())
                    self.assertFalse(os.path.exists(ccbar.CONF_PATH))
                    self.assertEqual(ccbar.saved_presets(), [])


if __name__ == "__main__":
    unittest.main()
