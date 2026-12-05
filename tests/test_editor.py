"""The editor, driven with keys against a fake screen."""
import contextlib
import json
import sys
import unittest
from unittest import mock

from .fake_curses import ENTER, ESC, K, FakeCurses, FakeScreen, OutOfKeys, click, drag, wheel
from .helpers import ccbar, frozen_time, isolated


def items(line, zone="left"):
    return [item["type"] for item in line[zone]]


class EditorTest(unittest.TestCase):
    rows, cols = 32, 110

    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.tmp = stack.enter_context(isolated())
        stack.enter_context(frozen_time())
        stack.enter_context(mock.patch.dict(sys.modules, {"curses": FakeCurses()}))

    def write_config(self, cfg):
        ccbar.write_json(ccbar.CONF_PATH, cfg)

    def saved(self):
        with open(ccbar.CONF_PATH) as f:
            return json.load(f)

    def run_editor(self, *keys, rows=None, cols=None):
        """Open the editor, press the keys; returns (editor, screen) as they are after the last key."""
        self.screen = FakeScreen(rows or self.rows, cols or self.cols, keys)
        self.editor = ccbar.Editor(self.screen)
        try:
            self.finished = not self.editor.run()
        except OutOfKeys:  # the screen is as the editor drew it before waiting for the next key
            self.finished = False
        return self.editor, self.screen


class Screen(EditorTest):
    def test_first_screen(self):
        ed, scr = self.run_editor()
        text = scr.text()
        for expected in ("✻ ccbar", "◉ sample", "◂ left", "center", "right ▸", "Opus 5.5", "── Selection",
                         "a add", "q quit"):
            self.assertIn(expected, text)
        self.assertEqual(scr.highlighted(), ["Opus 5.5"])
        self.assertIn("Model   line 1 · left zone · position 1/", text)

    def test_terminal_too_small(self):
        ed, scr = self.run_editor(rows=10, cols=50)
        self.assertIn("Terminal too small", scr.text())

    def test_raw_preview_hides_placeholders(self):
        self.write_config({"lines": [ccbar.make_line([{"type": "model"}, {"type": "agent"}, {"type": "vim"}])]})
        sample = dict(ccbar.sample_data())
        sample.pop("agent")
        with mock.patch.object(ccbar, "sample_data", return_value=sample):
            _ed, scr = self.run_editor()
            self.assertIn("‹Agent›", scr.text())
            _ed, scr = self.run_editor("v")
            self.assertNotIn("‹Agent›", scr.text())
            self.assertIn("◉ sample · raw", scr.text())


class Selection(EditorTest):
    def test_left_right_within_a_line(self):
        ed, scr = self.run_editor(K.KEY_RIGHT, K.KEY_RIGHT)
        self.assertEqual(ed.sel, [0, "left", 2])
        self.assertEqual(scr.highlighted(), ["my-app"])
        self.assertIn("Folder", scr.text())
        ed, _scr = self.run_editor(K.KEY_LEFT)  # stays on the first element
        self.assertEqual(ed.sel, [0, "left", 0])

    def test_up_down_between_lines(self):
        # down goes to the element closest in column: the context bar, then the cost rate below it
        ed, scr = self.run_editor(K.KEY_DOWN, K.KEY_DOWN)
        self.assertEqual(ed.sel, [2, "left", 1])
        self.assertEqual(scr.highlighted(), ["$4.36/h"])
        ed, _scr = self.run_editor(K.KEY_DOWN, K.KEY_UP)
        self.assertEqual(ed.sel[0], 0)

    def test_vim_keys(self):
        ed, _scr = self.run_editor("l", "j")
        self.assertEqual(ed.sel[0], 1)


class Editing(EditorTest):
    def setUp(self):
        super().setUp()
        self.write_config({"lines": [ccbar.make_line([{"type": "model"}, {"type": "cost"}], [], [{"type": "dir"}]),
                                     ccbar.make_line([{"type": "duration"}])]})

    def test_add_with_the_filter(self):
        ed, scr = self.run_editor("a", "c", "l", "o", "c", "k")
        self.assertIn("Add an element", scr.text())
        self.assertIn("Clock", scr.text())
        ed, scr = self.run_editor("a", "c", "l", "o", "c", "k", ENTER)
        self.assertEqual(items(ed.lines()[0]), ["model", "clock", "cost"])
        self.assertEqual(ed.sel, [0, "left", 1])
        self.assertIn("Clock added", scr.text())

    def test_add_cancelled(self):
        ed, _scr = self.run_editor("a", "x", ESC)
        self.assertEqual(items(ed.lines()[0]), ["model", "cost"])

    def test_move_along_the_line_and_across_zones(self):
        ed, _scr = self.run_editor(K.KEY_SRIGHT)
        self.assertEqual(items(ed.lines()[0]), ["cost", "model"])
        ed, _scr = self.run_editor(K.KEY_SRIGHT, K.KEY_SRIGHT)  # past the end of left: into center
        self.assertEqual((items(ed.lines()[0]), items(ed.lines()[0], "center")), (["cost"], ["model"]))
        ed, _scr = self.run_editor(K.KEY_SRIGHT, K.KEY_SRIGHT, K.KEY_SRIGHT)  # then into right, first
        self.assertEqual(items(ed.lines()[0], "right"), ["model", "dir"])

    def test_move_to_another_line(self):
        ed, _scr = self.run_editor(K.KEY_SF)
        self.assertEqual(items(ed.lines()[1]), ["model", "duration"])
        self.assertEqual(ed.sel, [1, "left", 0])
        ed, _scr = self.run_editor(K.KEY_SR)  # above the first line: a new line is created
        self.assertEqual(len(ed.lines()), 3)
        self.assertEqual(items(ed.lines()[0]), ["model"])

    def test_move_mode(self):
        ed, scr = self.run_editor("m")
        self.assertIn("MOVING", scr.text())
        ed, _scr = self.run_editor("m", K.KEY_RIGHT, ENTER)
        self.assertEqual(items(ed.lines()[0]), ["cost", "model"])
        self.assertFalse(ed.moving)

    def test_duplicate_delete_undo(self):
        ed, _scr = self.run_editor("y")
        self.assertEqual(items(ed.lines()[0]), ["model", "model", "cost"])
        ed, _scr = self.run_editor("d")
        self.assertEqual(items(ed.lines()[0]), ["cost"])
        ed, scr = self.run_editor("d", "y", "u", "u")
        self.assertEqual(items(ed.lines()[0]), ["model", "cost"])
        self.assertIn("undone", scr.text())

    def test_color_and_background(self):
        ed, _scr = self.run_editor("c")
        self.assertNotEqual(ed.lines()[0]["left"][0].get("color"), None)
        ed, _scr = self.run_editor("b")
        self.assertIn("bg", ed.lines()[0]["left"][0])

    def test_new_and_delete_line(self):
        ed, scr = self.run_editor("n")
        self.assertEqual(len(ed.lines()), 3)
        self.assertIn("(empty line · a to add an element)", scr.text())
        ed, scr = self.run_editor("D")
        self.assertIn("Delete line 1 and its 3 elements? (y/n)", scr.text())
        ed, _scr = self.run_editor("D", "n")
        self.assertEqual(len(ed.lines()), 2)
        ed, _scr = self.run_editor("D", "y")
        self.assertEqual([items(line) for line in ed.lines()], [["duration"]])


class Dialogs(EditorTest):
    def setUp(self):
        super().setUp()
        self.write_config({"lines": [ccbar.make_line([{"type": "quota_5h"}, {"type": "cost"}])]})

    def test_options_dialog(self):
        ed, scr = self.run_editor(ENTER)
        self.assertIn("Options · 5h quota", scr.text())
        self.assertIn("Forecast at the current pace", scr.text())
        # first row is the color: ← → change it, esc closes
        ed, _scr = self.run_editor(ENTER, K.KEY_RIGHT, ESC)
        self.assertNotEqual(ed.lines()[0]["left"][0].get("color", "auto"), "auto")
        # r puts the default back
        ed, _scr = self.run_editor(ENTER, K.KEY_RIGHT, "r", ESC)
        self.assertNotIn("color", ed.lines()[0]["left"][0])

    def test_typing_a_value(self):
        # the label (prefix) is a text field: ⏎ opens a prompt
        ed, _scr = self.run_editor(ENTER, K.KEY_DOWN, K.KEY_DOWN, K.KEY_DOWN, ENTER, "\x15", "Q", ENTER, ESC)
        self.assertEqual(ed.lines()[0]["left"][0]["label"], "Q")

    def test_show_from(self):
        row = (ccbar.COMMON + ccbar.MODULES["quota_5h"]["opts"]).index("show_from")
        down = [K.KEY_DOWN] * row
        ed, scr = self.run_editor(ENTER, *down)
        self.assertIn("Show from (%, 0 = always)", scr.text())
        self.assertIn("‹ always ›", scr.text())
        ed, _scr = self.run_editor(ENTER, *down, ENTER, "\x15", "4", "0", ",", "5", ENTER, ESC)
        self.assertEqual(ed.lines()[0]["left"][0]["show_from"], 40.5)
        ed, _scr = self.run_editor(ENTER, *down, K.KEY_RIGHT, K.KEY_RIGHT, ESC)
        self.assertEqual(ed.lines()[0]["left"][0]["show_from"], 2)
        # the canvas keeps a hidden element visible, with its condition
        ed, scr = self.run_editor(ENTER, *down, ENTER, "\x15", "9", "9", ENTER, ESC)
        self.assertIn("‹5h quota ≥ 99 %›", scr.text())

    def test_settings(self):
        ed, scr = self.run_editor("g")
        self.assertIn("Settings", scr.text())
        ed, _scr = self.run_editor("g", K.KEY_RIGHT, ESC)
        self.assertNotEqual(ed.cfg["separator"], ccbar.DEFAULT_CONFIG["separator"])


class Saving(EditorTest):
    def setUp(self):
        super().setUp()
        self.write_config({"lines": [ccbar.make_line([{"type": "model"}])]})

    def test_save(self):
        ed, scr = self.run_editor("y", "s")
        self.assertEqual(items(self.saved()["lines"][0]), ["model", "model"])
        self.assertIn("saved to", scr.text())
        self.assertFalse(ed.dirty())

    def test_quit(self):
        self.run_editor("q")
        self.assertTrue(self.finished)

    def test_quit_with_unsaved_changes(self):
        _ed, scr = self.run_editor("y", "q")
        self.assertIn("Unsaved changes", scr.text())
        self.run_editor("y", "q", ESC)  # cancel: still open
        self.assertFalse(self.finished)
        self.run_editor("y", "q", "q")  # quit without saving
        self.assertTrue(self.finished)
        self.assertEqual(items(self.saved()["lines"][0]), ["model"])
        self.run_editor("y", "q", "s")  # save and quit
        self.assertTrue(self.finished)
        self.assertEqual(items(self.saved()["lines"][0]), ["model", "model"])

    def test_install(self):
        self.run_editor("i")
        with open(ccbar.SETTINGS) as f:
            self.assertTrue(ccbar.is_ours(json.load(f)["statusLine"]))


class Presets(EditorTest):
    def setUp(self):
        super().setUp()
        self.write_config({"lines": [ccbar.make_line([{"type": "model"}])]})

    def test_browser_previews_without_changing_the_layout(self):
        # rows: "+ save…" (highlighted first: no preset is current), default, framed, minimal, sections
        ed, scr = self.run_editor("o", K.KEY_DOWN, K.KEY_DOWN)
        self.assertIn("Presets", scr.text())
        self.assertIn("╭─", scr.text())  # canvas shows framed
        self.assertNotIn("unsaved", scr.text())
        ed, scr = self.run_editor("o", K.KEY_DOWN, K.KEY_DOWN, ESC)
        self.assertEqual(items(ed.lines()[0]), ["model"])
        self.assertNotIn("╭─", scr.text())

    def test_load_then_undo(self):
        ed, scr = self.run_editor("o", K.KEY_DOWN, K.KEY_DOWN, K.KEY_DOWN, ENTER)
        self.assertEqual(ed.cfg["preset"], "minimal")
        self.assertIn("◆ minimal", scr.text())
        ed, _scr = self.run_editor("o", K.KEY_DOWN, K.KEY_DOWN, K.KEY_DOWN, ENTER, "u")
        self.assertEqual(items(ed.lines()[0]), ["model"])

    def test_save_as_and_delete(self):
        self.run_editor("S", "m", "i", "n", "e", ENTER)
        self.assertIn("mine", ccbar.saved_presets())
        self.assertEqual(self.saved()["preset"], "mine")
        # the saved preset comes first, under "Yours", highlighted as the current one
        _ed, scr = self.run_editor("o")
        self.assertIn("mine        current · saved just now", scr.text())
        self.assertEqual(scr.highlighted(), ["mine"])
        self.run_editor("o", "d", "n")
        self.assertIn("mine", ccbar.saved_presets())
        self.run_editor("o", "d", "y")
        self.assertNotIn("mine", ccbar.saved_presets())

    def test_bad_preset_name(self):
        _ed, scr = self.run_editor("S", "a", " ", "b", ENTER)
        self.assertIn("preset names use", scr.text())
        self.assertEqual(ccbar.saved_presets(), [])


class PreviewWidth(EditorTest):
    def test_cycles_through_the_widths(self):
        ed, scr = self.run_editor("w")
        self.assertEqual(ed.preview_width, ("fixed", 40))
        self.assertIn("◉ sample · 40 cols", scr.text().splitlines()[0])
        ed, _scr = self.run_editor(*["w"] * 5)
        self.assertEqual(ed.preview_width, ("fixed", 120))
        ed, scr = self.run_editor(*["w"] * 6)  # back to the editor's width
        self.assertIsNone(ed.preview_width)
        self.assertNotIn("cols", scr.text().splitlines()[0])

    def test_claude_code_width_comes_first_when_known(self):
        ccbar.write_json(ccbar.LAST_INPUT, ccbar.sample_data())
        with open(ccbar.LAST_COLUMNS, "w") as f:
            f.write("98")
        ed, scr = self.run_editor("w")
        self.assertEqual(ed.preview_width, ("claude", 94))  # 98 - 4: Claude Code's margin
        self.assertIn("preview at Claude Code's width (94 columns)", scr.text())

    def test_lists_what_is_hidden(self):
        # default preset at 40 columns: git status and PR (level 2) and tokens (level 1) go
        _ed, scr = self.run_editor("w")
        self.assertIn("at 40 columns, hidden: Git status (line 1), PR (line 1), Tokens in/out (line 2)", scr.text())
        canvas = scr.text().split("── Selection")[0]
        self.assertNotIn("PR #42", canvas)
        self.assertNotIn("in 152.3k", canvas)
        # shrunk bars: the quota rows are no wider than the edge
        for row in canvas.splitlines()[3:]:
            if "5h" in row or "7d" in row:
                self.assertLessEqual(ccbar.text_width(row.split("┊")[0].rstrip()), 5 + 40)

    def test_selected_element_hidden_at_this_width(self):
        # model, effort, folder, branch, git status: the fifth element is hidden at 40 columns
        _ed, scr = self.run_editor(*[K.KEY_RIGHT] * 4, "w")
        self.assertIn("Git status", scr.text())
        self.assertIn("(not shown at this width)", scr.text())

    def test_wider_than_the_editor(self):
        _ed, scr = self.run_editor(*["w"] * 5, cols=100)
        self.assertIn("wider than the editor", scr.text())


if __name__ == "__main__":
    unittest.main()


class GalleryInTheBrowser(EditorTest):
    """o then the last row: the online gallery, downloaded on demand (the network is faked)."""

    ZEN = {"lines": [{"left": [{"type": "model"}, {"type": "clock"}]}]}
    RISKY = {"lines": [{"left": [{"type": "model"}, {"type": "cmd", "command": "rm -rf ~/nope"}]}]}
    FETCH = (K.KEY_DOWN,) * 5  # rows: + save…, default, framed, minimal, sections, gallery
    # once downloaded, the gallery is listed by name: risky, then zen

    def setUp(self):
        super().setUp()
        from .test_gallery import serve
        self.write_config({"lines": [ccbar.make_line([{"type": "cost"}])]})
        self.pages = {
            f"{ccbar.GALLERY}/index.json": json.dumps([{"name": "zen", "description": "One quiet line"},
                                                       {"name": "risky", "description": "Runs a command"},
                                                       {"name": "../bad", "description": "never listed"}]),
            f"{ccbar.GALLERY}/zen.json": json.dumps(self.ZEN),
            f"{ccbar.GALLERY}/risky.json": json.dumps(self.RISKY),
        }
        self.http = self.enter(serve(self.pages))
        self.enter(mock.patch.object(ccbar.subprocess, "run", side_effect=AssertionError("ran a command")))

    def enter(self, cm):
        value = cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)
        return value

    def test_downloaded_on_demand(self):
        _ed, scr = self.run_editor("o", *self.FETCH)
        self.assertIn("↓ gallery: presets made by others", scr.text())
        self.assertEqual(self.http.call_count, 0)  # nothing downloaded until asked
        _ed, scr = self.run_editor("o", *self.FETCH, ENTER)
        self.assertEqual(scr.highlighted(), ["risky"])  # the first of the gallery
        self.assertIn("zen", scr.text())
        self.assertNotIn("../bad", scr.text())
        _ed, scr = self.run_editor("o", *self.FETCH, ENTER, K.KEY_DOWN)
        self.assertIn("── zen · from the gallery", scr.text())
        self.assertIn("One quiet line", scr.text())
        self.assertIn("Previewing zen", scr.text())
        self.assertIn("Opus 5.5 | ", scr.text())  # the canvas shows zen: the model, then the clock

    def test_load_a_gallery_preset(self):
        ed, scr = self.run_editor("o", *self.FETCH, ENTER, K.KEY_DOWN, ENTER)
        self.assertIn("zen", ccbar.saved_presets())
        self.assertEqual(ed.cfg["preset"], "zen")
        self.assertEqual(items(ed.lines()[0]), ["model", "clock"])
        self.assertIn("preset 'zen' loaded", scr.text())

    def test_presets_with_commands_are_not_taken(self):
        ed, scr = self.run_editor("o", *self.FETCH, ENTER)
        self.assertIn("‹cmd›", scr.text())  # previewed without running it
        ed, scr = self.run_editor("o", *self.FETCH, ENTER, ENTER)
        self.assertIn("'risky' runs commands", scr.text())
        self.assertNotIn("risky", ccbar.saved_presets())
        self.assertEqual(items(ed.lines()[0]), ["cost"])

    def test_your_preset_of_the_same_name(self):
        ccbar.write_json(ccbar.preset_path("zen"), {"lines": [{"left": [{"type": "dir"}]}]})
        rows = ("o",) + self.FETCH + (ENTER, K.KEY_DOWN)  # your 'zen' comes before "+ save…", highlighted first
        ed, scr = self.run_editor(*rows, ENTER)  # download the gallery, then take its zen
        self.assertIn("Replace your preset 'zen' with the gallery's?", scr.text())
        self.run_editor(*rows, ENTER, "n")
        self.assertEqual(ccbar.read_preset("zen")["lines"][0]["left"], [{"type": "dir"}])
        self.run_editor(*rows, ENTER, "y")
        self.assertEqual(ccbar.read_preset("zen")["lines"][0]["left"][0]["type"], "model")

    def test_offline(self):
        del self.pages[f"{ccbar.GALLERY}/index.json"]
        _ed, scr = self.run_editor("o", *self.FETCH, ENTER)
        self.assertIn("✗ gallery: cannot download", scr.text())
        self.run_editor("o", *self.FETCH, ENTER, ENTER)
        self.assertEqual(self.http.call_count, 3)  # ⏎ tries again


def find(scr, text):
    """(x, y) of the first place `text` is drawn on the fake screen."""
    for y, line in enumerate(scr.text().split("\n")):
        if text in line:
            return line.index(text), y
    raise AssertionError(f"{text!r} is not on the screen")


class Mouse(EditorTest):
    def setUp(self):
        super().setUp()
        self.write_config({"lines": [ccbar.make_line([{"type": "model"}, {"type": "cost"}], [], [{"type": "dir"}]),
                                     ccbar.make_line([{"type": "duration"}])]})
        _ed, self.first = self.run_editor()

    def test_click_selects_an_element(self):
        x, y = find(self.first, "$1.84")
        ed, scr = self.run_editor(click(x + 1, y))
        self.assertEqual(ed.sel, [0, "left", 1])
        self.assertIn("$1.84", scr.highlighted())
        x, y = find(self.first, "my-app")
        ed, _scr = self.run_editor(click(x, y))
        self.assertEqual(ed.sel, [0, "right", 0])

    def test_click_between_elements_or_in_the_gutter(self):
        x, y = find(self.first, "25m20s")
        ed, _scr = self.run_editor(click(x + 30, y))  # right of the only element of line 2
        self.assertEqual(ed.sel, [1, "left", 0])
        ed, _scr = self.run_editor(click(x + 30, y), click(1, find(self.first, "Opus 5.5")[1]))  # line number 1
        self.assertEqual(ed.sel[0], 0)
        ed, _scr = self.run_editor(click(5, 0))  # the header: nothing happens
        self.assertEqual(ed.sel, [0, "left", 0])

    def test_double_click_opens_the_options(self):
        x, y = find(self.first, "$1.84")
        _ed, scr = self.run_editor(click(x, y, double=True))
        self.assertIn("Options · Cost", scr.text())

    def test_wheel_moves_between_lines(self):
        ed, _scr = self.run_editor(wheel())
        self.assertEqual(ed.sel[0], 1)
        ed, _scr = self.run_editor(wheel(), wheel(down=False))
        self.assertEqual(ed.sel[0], 0)

    def test_options_dialog(self):
        _ed, scr = self.run_editor(ENTER)
        x, y = find(scr, "Style")
        ed, scr = self.run_editor(ENTER, click(x, y))
        self.assertIn("❯ Style", scr.text())
        vx = find(scr, "normal")[0]
        ed, _scr = self.run_editor(ENTER, click(vx, y), ESC)  # a click on the value changes it
        self.assertEqual(ed.lines()[0]["left"][0]["style"], "dim")
        _ed, scr = self.run_editor(ENTER, click(1, 1))  # outside the box: closed
        self.assertNotIn("Options · Model", scr.text())

    def test_preset_browser(self):
        _ed, scr = self.run_editor("o")
        x, y = find(scr, "framed")
        _ed, scr = self.run_editor("o", click(x, y))
        self.assertIn("╭─", scr.text())  # previewed
        ed, _scr = self.run_editor("o", click(x, y, double=True))
        self.assertEqual(ed.cfg["preset"], "framed")

    def test_add_dialog(self):
        _ed, scr = self.run_editor("a", *"clo")
        x, y = find(scr, "Clock")
        ed, _scr = self.run_editor("a", *"clo", click(x, y, double=True))
        self.assertEqual(items(ed.lines()[0]), ["model", "clock", "cost"])

    def test_can_be_turned_off(self):
        self.assertTrue(self.editor.c.mask)
        del self.editor.c.mask
        with mock.patch.dict("os.environ", {"CCBAR_MOUSE": "0"}):
            ed, _scr = self.run_editor()
        self.assertFalse(hasattr(ed.c, "mask"))


class Redo(EditorTest):
    def setUp(self):
        super().setUp()
        self.write_config({"lines": [ccbar.make_line([{"type": "model"}, {"type": "cost"}])]})

    def test_redo_what_was_undone(self):
        ed, _scr = self.run_editor("d", "d", "u", "u", "U")
        self.assertEqual(items(ed.lines()[0]), ["cost"])
        self.assertIn("redone", ed.msg)
        ed, _scr = self.run_editor("d", "d", "u", "u", "U", "U")
        self.assertEqual(items(ed.lines()[0]), [])
        ed, _scr = self.run_editor("d", "u", "U", "U")
        self.assertEqual(ed.msg, "nothing to redo")

    def test_a_change_drops_what_was_undone(self):
        ed, _scr = self.run_editor("d", "u", "y", "U")
        self.assertEqual(items(ed.lines()[0]), ["model", "model", "cost"])
        self.assertEqual(ed.msg, "nothing to redo")

    def test_looking_is_not_a_change(self):
        # options opened and closed, settings opened and closed: u undoes the delete before them, U redoes it
        ed, _scr = self.run_editor("d", "u", ENTER, ESC, "g", ESC, "U")
        self.assertEqual(items(ed.lines()[0]), ["cost"])
        ed, _scr = self.run_editor("d", ENTER, ESC, "u")
        self.assertEqual(items(ed.lines()[0]), ["model", "cost"])



class Drag(EditorTest):
    def setUp(self):
        super().setUp()
        self.write_config({"lines": [ccbar.make_line([{"type": "model"}, {"type": "cost"}], [], [{"type": "dir"}]),
                                     ccbar.make_line([{"type": "duration"}])]})
        _ed, self.first = self.run_editor()

    def test_onto_another_element(self):
        x0, y0 = find(self.first, "Opus 5.5")
        x1, y1 = find(self.first, "$1.84")
        ed, scr = self.run_editor(*drag(x0, y0, x1, y1))
        self.assertEqual(items(ed.lines()[0]), ["cost", "model"])
        self.assertEqual(ed.sel, [0, "left", 1])
        self.assertIn("Model moved", ed.msg)
        x1, y1 = find(self.first, "25m20s")
        ed, _scr = self.run_editor(*drag(x0, y0, x1, y1))  # onto another line
        self.assertEqual(items(ed.lines()[0]), ["cost"])
        self.assertEqual(items(ed.lines()[1]), ["model", "duration"])

    def test_onto_an_empty_zone(self):
        x0, y0 = find(self.first, "$1.84")
        _x, y1 = find(self.first, "25m20s")
        ed, _scr = self.run_editor(*drag(x0, y0, self.cols // 2, y1))  # the middle of line 2
        self.assertEqual(items(ed.lines()[1], "center"), ["cost"])
        ed, _scr = self.run_editor(*drag(x0, y0, self.cols - 4, y1))
        self.assertEqual(items(ed.lines()[1], "right"), ["cost"])
        x2, _y = find(self.first, "my-app")
        ed, _scr = self.run_editor(*drag(x0, y0, x2 - 3, y0))  # just left of the right zone: its start
        self.assertEqual(items(ed.lines()[0], "right"), ["cost", "dir"])

    def test_one_step_to_undo(self):
        x0, y0 = find(self.first, "Opus 5.5")
        x1, y1 = find(self.first, "25m20s")
        ed, _scr = self.run_editor(*drag(x0, y0, x1, y1), "u")
        self.assertEqual(items(ed.lines()[0]), ["model", "cost"])
        self.assertEqual(items(ed.lines()[1]), ["duration"])

    def test_nothing_moves(self):
        x0, y0 = find(self.first, "Opus 5.5")
        for x1, y1 in ((x0 + 1, y0), (5, 0), (x0, self.rows - 1)):  # itself, the header, the help line
            ed, _scr = self.run_editor(*drag(x0, y0, x1, y1))
            self.assertEqual(items(ed.lines()[0]), ["model", "cost"])
            self.assertEqual(ed.history, [])
        ed, _scr = self.run_editor(("mouse", (0, 0, 0, 0, K.BUTTON1_RELEASED)))  # a release without a press
        self.assertEqual(ed.history, [])
        ed, _scr = self.run_editor(*drag(x0, y0, x0, y0)[:1])  # pressed: it selects, like a click
        self.assertEqual(ed.sel, [0, "left", 0])
