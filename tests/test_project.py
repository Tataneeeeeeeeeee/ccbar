"""Per-project config: a .ccbar.json in a project folder overrides the global config there."""
import contextlib
import io
import json
import os
import subprocess
import unittest
from contextlib import redirect_stdout
from unittest import mock

from .helpers import ccbar, isolated, plain, render
from .test_editor import EditorTest

CMD_LINE = {"left": [{"type": "model"}, {"type": "cmd", "command": "echo hi"}]}


@contextlib.contextmanager
def project(content=None, sub=""):
    """An isolated config and a project folder with a .ccbar.json; yields (project folder, sub folder)."""
    with isolated() as tmp:
        root = os.path.join(tmp, "repo")
        folder = os.path.join(root, sub)
        os.makedirs(folder, exist_ok=True)
        if content is not None:
            with open(os.path.join(root, ".ccbar.json"), "w") as f:
                f.write(content if isinstance(content, str) else json.dumps(content))
        ccbar.write_json(ccbar.CONF_PATH, {"lines": [ccbar.make_line([{"type": "cost"}])], "theme": "nord"})
        cwd = os.getcwd()
        os.chdir(folder)
        try:
            yield root, folder
        finally:
            os.chdir(cwd)


def out(fn, *args):
    with redirect_stdout(io.StringIO()) as buf:
        fn(list(args))
    return plain(buf.getvalue())


def rendered(folder):
    data = ccbar.sample_data()
    data["workspace"]["current_dir"] = folder
    cfg = ccbar.effective_config(ccbar.session_folder(data))[0]
    return plain(render(cfg, 80, data)).strip()


class Lookup(unittest.TestCase):
    def test_found_in_the_folder_or_a_parent(self):
        with project({"lines": []}, sub="src/deep") as (root, folder):
            self.assertEqual(ccbar.find_project(folder), os.path.join(root, ".ccbar.json"))
            self.assertEqual(ccbar.find_project(root), os.path.join(root, ".ccbar.json"))
        with project(None) as (root, folder):
            self.assertIsNone(ccbar.find_project(folder))
        self.assertIsNone(ccbar.find_project(None))

    def test_render_uses_the_session_folder(self):
        with project({"lines": [ccbar.make_line([{"type": "model"}])]}, sub="src") as (root, folder):
            self.assertEqual(rendered(folder), "Opus 5.5")
            self.assertEqual(rendered(os.path.dirname(root)), "$1.84")  # outside the project: yours


class Merge(unittest.TestCase):
    def cfg(self, content):
        with project(content) as (root, _folder):
            return ccbar.effective_config(root)

    def test_lines_replace_your_layout(self):
        cfg, path = self.cfg({"lines": [ccbar.make_line([{"type": "model"}])]})
        self.assertTrue(path.endswith(".ccbar.json"))
        self.assertEqual([i["type"] for i in cfg["lines"][0]["left"]], ["model"])
        self.assertEqual(cfg["theme"], "nord")  # your settings stay

    def test_settings_alone(self):
        cfg, _path = self.cfg({"theme": "dracula", "separator": " · ", "previous_statusline": {"x": 1}})
        self.assertEqual((cfg["theme"], cfg["separator"]), ("dracula", " · "))
        self.assertEqual([i["type"] for i in cfg["lines"][0]["left"]], ["cost"])
        self.assertNotIn("previous_statusline", cfg)

    def test_a_preset_then_overrides(self):
        cfg, _path = self.cfg({"preset": "minimal", "warn": 10})
        self.assertEqual(cfg["lines"], ccbar.normalize_config(ccbar.read_preset("minimal"))["lines"])
        self.assertEqual((cfg["warn"], cfg["theme"]), (10, "nord"))

    def test_broken_files_fall_back_to_yours(self):
        for content in ("{nope", "[1, 2]", {"lines": "x"}, {"preset": "../../etc/x"}, {"preset": "missing"}):
            with self.subTest(content=content):
                cfg, path = self.cfg(content)
                self.assertIsNone(path)
                self.assertEqual([i["type"] for i in cfg["lines"][0]["left"]], ["cost"])

    def test_odd_lines_do_not_break_rendering(self):
        with project({"lines": [5, "x", {"left": [{"type": "nope"}, 3, {"type": "model"}]}]}) as (root, _f):
            self.assertIn("Opus 5.5", rendered(root))


class Trust(unittest.TestCase):
    def test_commands_of_an_untrusted_file_never_run(self):
        with project({"lines": [CMD_LINE]}) as (root, _folder), \
                mock.patch.object(subprocess, "run", side_effect=AssertionError("ran a command")):
            self.assertEqual(rendered(root), "Opus 5.5 | ‹cmd: ccbar trust›")
            self.assertIn("not trusted", out(ccbar.cmd_project))
            self.assertIn("$ echo hi", out(ccbar.cmd_project))

    def test_trust_then_a_change_withdraws_it(self):
        with project({"lines": [CMD_LINE]}) as (root, _folder):
            self.assertIn("trusted", out(ccbar.cmd_trust))
            self.assertEqual(rendered(root), "Opus 5.5 | hi")
            with open(os.path.join(root, ".ccbar.json"), "a") as f:
                f.write("\n")
            self.assertEqual(rendered(root), "Opus 5.5 | ‹cmd: ccbar trust›")

    def test_trust_without_a_file(self):
        with project(None), self.assertRaises(ValueError):
            out(ccbar.cmd_trust)

    def test_a_preset_cannot_be_a_file(self):
        # a file named as a preset would bring commands in without asking
        with project({"preset": "../evil.json"}) as (root, _folder), \
                mock.patch.object(subprocess, "run", side_effect=AssertionError("ran a command")):
            ccbar.write_json(os.path.join(os.path.dirname(root), "evil.json"), {"lines": [CMD_LINE]})
            self.assertEqual(rendered(root), "$1.84")

    def test_no_commands_needs_no_trust(self):
        with project({"lines": [ccbar.make_line([{"type": "model"}])]}) as (root, _folder):
            self.assertEqual(rendered(root), "Opus 5.5")
            self.assertNotIn("commands", out(ccbar.cmd_project))


class Commands(unittest.TestCase):
    def test_project_status(self):
        with project(None):
            self.assertIn("No .ccbar.json here", out(ccbar.cmd_project))
        with project({"preset": "minimal", "theme": "light"}, sub="a") as (root, _folder):
            text = out(ccbar.cmd_project)
            self.assertIn(os.path.join(root, ".ccbar.json"), text)
            self.assertIn("starts from preset minimal", text)
            self.assertIn("theme=light", text)

    def test_init_from_your_layout_or_a_preset(self):
        with project(None) as (root, _folder):
            self.assertIn("created", out(ccbar.cmd_project, "init"))
            with open(".ccbar.json") as f:
                saved = json.load(f)
            self.assertEqual([i["type"] for i in saved["lines"][0]["left"]], ["cost"])
            self.assertNotIn("theme", saved)
            with self.assertRaises(ValueError):
                out(ccbar.cmd_project, "init", "minimal")
            out(ccbar.cmd_project, "init", "minimal", "--force")
            with open(".ccbar.json") as f:
                self.assertEqual(json.load(f), {"preset": "minimal"})
            with self.assertRaises(ValueError):
                out(ccbar.cmd_project, "init", "nope", "--force")

    def test_preview_shows_the_project_config(self):
        with project({"lines": [ccbar.make_line([{"type": "model"}])]}, sub="src") as (root, _folder):
            text = out(ccbar.cmd_preview, "-s")
        self.assertIn("(project config: ", text)
        self.assertIn("Opus 5.5", text)


class TheEditorHere(unittest.TestCase):
    """Plain ccbar, in a folder with its own layout, opens the editor on it (start_path), as ccbar edit does:
    the canvas shows what Claude Code shows there, and saving goes there. Not when it cannot be edited."""

    def test_which_file(self):
        with project(None) as (root, folder):
            self.assertIsNone(ccbar.start_path())
            self.assertEqual(ccbar.folder_layout(folder), (root, None))
        line = {"lines": [ccbar.make_line([{"type": "model"}])]}
        with project(line, sub="src") as (root, folder):
            path = os.path.join(root, ".ccbar.json")
            self.assertTrue(ccbar.same_file(ccbar.start_path(), path))  # in a parent folder too, as the status line finds it
            self.assertEqual(ccbar.folder_layout(folder), (root, path))
            os.remove(ccbar.CONF_PATH)
            self.assertIsNone(ccbar.start_path())  # the first launch: the welcome, on your config
        for content in ({"lines": [CMD_LINE]}, "{nope"):  # commands not trusted, an error: your config
            with self.subTest(content=content), project(content):
                self.assertIsNone(ccbar.start_path())


class EditAFile(EditorTest):
    def run_on(self, path, *keys):
        self.screen_keys = keys
        from .fake_curses import FakeScreen, OutOfKeys
        self.screen = FakeScreen(self.rows, self.cols, keys)
        self.editor = ccbar.Editor(self.screen, path)
        try:
            self.editor.run()
        except OutOfKeys:
            pass
        return self.editor, self.screen

    def setUp(self):
        super().setUp()
        self.write_config({"lines": [ccbar.make_line([{"type": "cost"}])], "theme": "nord"})
        self.path = os.path.join(self.tmp, ".ccbar.json")

    def test_new_file_starts_from_your_layout(self):
        ed, scr = self.run_on(self.path, "a", *"clock", "\n", "s")
        self.assertIn(".ccbar.json", scr.text())
        with open(self.path) as f:
            saved = json.load(f)
        self.assertEqual([i["type"] for i in saved["lines"][0]["left"]], ["cost", "clock"])
        self.assertNotIn("theme", saved)
        with open(ccbar.CONF_PATH) as f:
            self.assertEqual(len(json.load(f)["lines"][0]["left"]), 1)  # your config is untouched

    def test_existing_file(self):
        ccbar.write_json(self.path, {"preset": "minimal", "theme": "gruvbox"})
        ed, _scr = self.run_on(self.path, "d", "s")
        with open(self.path) as f:
            saved = json.load(f)
        self.assertEqual(saved["theme"], "gruvbox")
        self.assertEqual(len(saved["lines"][0]["left"]),
                         len(ccbar.normalize_config(ccbar.read_preset("minimal"))["lines"][0]["left"]) - 1)

    def test_untrusted_commands_are_refused(self):
        ccbar.write_json(self.path, {"lines": [CMD_LINE]})
        with self.assertRaises(ValueError):
            ccbar.Editor(None, self.path)
        ccbar.trust(self.path)
        ed, _scr = self.run_on(self.path, "s")  # saving your own edit keeps it trusted
        self.assertTrue(ccbar.is_trusted(self.path))


if __name__ == "__main__":
    unittest.main()
