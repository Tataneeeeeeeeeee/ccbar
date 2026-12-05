"""Show only if: elements that appear only with some model, branch, folder…"""
import unittest
from unittest import mock

from .fake_curses import ENTER, K
from .helpers import ccbar, isolated, plain, render
from .test_doctor import titles
from .test_editor import EditorTest

DATA = {"session_id": "s", "model": {"id": "claude-opus-5-5", "display_name": "Opus 5.5"},
        "workspace": {"current_dir": "/home/u/work/app/src", "project_dir": "/home/u/work/app"},
        "agent": {"name": "reviewer"}, "effort": {"level": "high"}}


def shown(when, data=DATA, branch="main"):
    cfg = {"lines": [ccbar.make_line([{"type": "text", "text": "X", "when": when}])]}
    with mock.patch.object(ccbar, "git_branch", return_value=branch), mock.patch("os.path.isdir", return_value=True):
        return plain(render(cfg, 60, data)).strip() == "X"


class Conditions(unittest.TestCase):
    def test_fields(self):
        self.assertTrue(shown("branch=main"))
        self.assertFalse(shown("branch=main", branch="feat/x"))
        self.assertTrue(shown("branch=feat/*", branch="feat/x"))
        self.assertTrue(shown("model=*opus*"))  # the id or the display name
        self.assertTrue(shown("model=opus 5.5"))
        self.assertFalse(shown("model=sonnet*"))
        self.assertTrue(shown("dir=src"))  # the folder's name
        self.assertTrue(shown("dir=/home/u/work/*"))  # or its path
        self.assertTrue(shown("project=app"))
        self.assertTrue(shown("effort=high|max"))

    def test_operators(self):
        self.assertTrue(shown("branch!=main|master", branch="dev"))
        self.assertFalse(shown("branch != main | master", branch="Master"))  # spaces, any case
        self.assertTrue(shown("agent"))
        self.assertFalse(shown("!agent"))
        self.assertFalse(shown("worktree"))
        self.assertTrue(shown("!worktree"))
        self.assertTrue(shown("branch=main, model=*opus*"))
        self.assertFalse(shown("branch=main, model=*sonnet*"))

    def test_home_in_paths(self):
        with mock.patch("os.path.expanduser", lambda p: p.replace("~", "/home/u", 1)):
            self.assertTrue(shown("dir=~/work/*"))

    def test_no_value(self):
        self.assertFalse(shown("branch=main", branch=None))
        self.assertTrue(shown("branch!=main", branch=None))
        self.assertFalse(shown("model=*opus*", data={"session_id": "s"}))

    def test_unreadable_conditions_never_hide(self):
        for when in ("colour=red", "branch==main", "!branch=main", "branch=", "branch=main|", "=x"):
            with self.subTest(when=when):
                self.assertRaises(ValueError, ccbar.parse_when, when)
                self.assertTrue(shown(when))
        self.assertEqual(ccbar.parse_when(" , "), [])

    def test_sample(self):
        cfg = {"lines": [ccbar.make_line([{"type": "branch", "color": "red", "when": "branch=main"},
                                          {"type": "branch", "when": "branch!=main"}])]}
        out = render(cfg, 60)
        self.assertEqual(plain(out).strip(), "main")
        self.assertIn("\033[31mmain", out)

    def test_with_show_from(self):
        cfg = {"lines": [ccbar.make_line([{"type": "cost", "show_from": 1, "when": "model=*opus*"}])]}
        self.assertEqual(plain(render(cfg, 60)).strip(), "$1.84")
        cfg["lines"][0]["left"][0]["show_from"] = 5
        self.assertEqual(plain(render(cfg, 60)).strip(), "")


class Placeholder(unittest.TestCase):
    def test_name(self):
        self.assertEqual(ccbar.placeholder_name({"type": "agent", "when": "branch=main"}), "Agent · if branch=main")
        self.assertEqual(ccbar.placeholder_name({"type": "cost", "show_from": 5, "when": "dir=app"}),
                         "Cost ≥ 5 $ · if dir=app")


class InTheEditor(EditorTest):
    def test_hidden_element_on_the_canvas(self):
        self.write_config({"lines": [ccbar.make_line([{"type": "model"}, {"type": "agent", "when": "branch=dev"}])]})
        _ed, scr = self.run_editor()
        self.assertIn("‹Agent · if branch=dev›", scr.text())

    def test_typing_a_condition(self):
        self.write_config({"lines": [ccbar.make_line([{"type": "model"}])]})
        row = [k for _t, keys in ccbar.option_groups({"type": "model"}) for k in keys].index("when")
        ed, scr = self.run_editor(ENTER, *[K.KEY_DOWN] * row, ENTER, *"branch=main", ENTER)
        self.assertIn("Show only if     branch=main", scr.text())
        self.assertEqual(ed.lines()[0]["left"][0]["when"], "branch=main")


class DoctorReports(unittest.TestCase):
    def test_unreadable_condition(self):
        with isolated() as tmp:
            ccbar.write_json(ccbar.CONF_PATH, {"lines": [ccbar.make_line([{"type": "model", "when": "colour=red"},
                                                                          {"type": "agent", "when": "agent"}])]})
            warns = titles(ccbar.doctor_checks(tmp), "warn")
        self.assertEqual([t for t in warns if "condition" in t], ["Model: its condition 'colour=red' is ignored"])


if __name__ == "__main__":
    unittest.main()
