"""The add dialog (a): categories, the search, the details of an element, the caret on the canvas."""
import os
import unittest
from unittest import mock

from .fake_curses import ENTER, ESC, K, _curses, click, wheel
from .helpers import ccbar
from .test_editor import EditorTest, find, items


class Categories(unittest.TestCase):
    def test_every_element_is_in_exactly_one(self):
        keys = [key for _name, keys in ccbar.CATEGORIES for key in keys]
        self.assertEqual(sorted(keys), sorted(ccbar.MODULES))  # none left out, none twice, none unknown
        self.assertEqual(len(ccbar.CATEGORIES), 8)

    def test_names_fit_their_column(self):
        for name, _keys in ccbar.CATEGORIES:
            self.assertLessEqual(ccbar.text_width(name), 18, name)

    def test_needs_are_for_elements(self):
        self.assertLessEqual(set(ccbar.NEEDS), set(ccbar.MODULES))

    def test_search(self):
        self.assertEqual(ccbar.Editor.add_matches("git"), [(3, "branch"), (3, "git_status")])
        self.assertEqual(len(ccbar.Editor.add_matches("")), len(ccbar.MODULES))
        self.assertEqual(ccbar.Editor.add_matches("WORKTREE"), [(3, "worktree")])  # any case
        self.assertEqual(ccbar.Editor.add_matches("zzz"), [])


class Add(EditorTest):
    def setUp(self):
        super().setUp()
        self.write_config({"lines": [ccbar.make_line([{"type": "model"}, {"type": "cost"}], [], [{"type": "dir"}]),
                                     ccbar.make_line([{"type": "duration"}])]})

    def hl(self, scr):
        """What is in reverse video, as one string."""
        return " | ".join(scr.highlighted())

    def below(self, scr, start):
        """The screen's rows from the one with `start` on."""
        lines = scr.text().splitlines()
        return lines[find(scr, start)[1]:]

    def test_opens_under_the_canvas(self):
        _ed, scr = self.run_editor("a")
        text = scr.text()
        self.assertIn("── Add an element · it goes after Model on line 1, left zone ──", text)
        self.assertIn("Search ▏ type to search all 46 elements", text)
        self.assertIn("Opus 5.5", text.splitlines()[3])  # the canvas stays
        self.assertLess(find(scr, "25m20s")[1], find(scr, "Add an element")[1])
        rows = self.below(scr, "Model & session")
        for row, (name, count) in zip(rows, (("Model & session", 10), ("Context & tokens", 4), ("Cost & time", 7),
                                             ("Project & git", 8), ("Claude at work", 4), ("Limits", 3),
                                             ("This machine", 3), ("Text & layout", 7))):
            self.assertIn(f"{name:<18}{count:>3}", row)
        self.assertIn("❯ Model", rows[0])  # in the category of the selected element, on its first one
        self.assertIn("Model & session", self.hl(scr))

    def test_details(self):
        _ed, scr = self.run_editor("a", K.KEY_RIGHT, K.KEY_RIGHT, K.KEY_RIGHT, K.KEY_DOWN)  # Project & git
        rows = self.below(scr, "Model & session")
        self.assertIn("❯ Git branch", rows[1])
        x = rows[0].index("Git branch")
        self.assertEqual(rows[0][x:].strip(), "Git branch")
        self.assertEqual(rows[1][x:].strip(), "Current git branch")
        self.assertEqual(rows[3][x:].strip(), "Looks like  main")
        self.assertEqual(rows[4][x:].strip(), "On line 1   Opus 5.5 main | $1.84")
        self.assertTrue(rows[6][x:].startswith("Options     color, style, prefix"))
        self.assertEqual(rows[7][x:].strip(), "Needs       a git repository; hidden elsewhere")
        self.assertIn("main", self.hl(scr))  # in place, highlighted

    def test_no_needs_when_it_always_shows(self):
        _ed, scr = self.run_editor("a", K.KEY_RIGHT, K.KEY_RIGHT)  # Cost & time: Cost
        self.assertIn("Looks like  $1.84", scr.text())
        self.assertNotIn("Needs", scr.text())

    def test_categories_go_round(self):
        _ed, scr = self.run_editor("a", K.KEY_LEFT)
        self.assertIn("❯ Text", scr.text())
        self.assertIn("Text & layout", self.hl(scr))
        _ed, scr = self.run_editor("a", K.KEY_LEFT, K.KEY_RIGHT)
        self.assertIn("❯ Model", scr.text())

    def test_pick(self):
        _ed, scr = self.run_editor("a", K.KEY_DOWN, K.KEY_DOWN)
        self.assertIn("❯ Thinking", scr.text())
        _ed, scr = self.run_editor("a", K.KEY_UP)  # stays on the first
        self.assertIn("❯ Model", scr.text())
        _ed, scr = self.run_editor("a", *[K.KEY_DOWN] * 20)  # and on the last
        self.assertIn("❯ Update", scr.text())

    def test_search(self):
        _ed, scr = self.run_editor("a", *"git")
        self.assertIn("Search git▏ 2 matches", scr.text())
        rows = self.below(scr, "Model & session")
        self.assertIn(f"{'Model & session':<18}{0:>3}", rows[0])
        self.assertIn(f"{'Project & git':<18}{2:>3}", rows[3])
        self.assertIn("❯ Git branch", rows[0])
        self.assertIn("Git status", rows[1])
        self.assertIn(f"{'Project & git':<18}{2:>2}", self.hl(scr))

    def test_search_across_categories(self):
        # "quota": the trend (Cost & time) and the quotas (Limits); ←→ go from one category to the other
        _ed, scr = self.run_editor("a", *"quota")
        self.assertIn("❯ Trend", scr.text())
        self.assertIn(f"{'Cost & time':<18}{1:>2}", self.hl(scr))
        _ed, scr = self.run_editor("a", *"quota", K.KEY_RIGHT)
        self.assertIn("❯ 5h quota", scr.text())
        self.assertIn(f"{'Limits':<18}{2:>2}", self.hl(scr))
        _ed, scr = self.run_editor("a", *"quota", K.KEY_RIGHT, K.KEY_RIGHT)  # no category with matches after
        self.assertIn("❯ 5h quota", scr.text())
        _ed, scr = self.run_editor("a", *"quota", K.KEY_RIGHT, K.KEY_LEFT)
        self.assertIn("❯ Trend", scr.text())

    def test_backspace_and_question_mark(self):
        _ed, scr = self.run_editor("a", *"gi?", "\x7f")
        self.assertIn("Search gi▏", scr.text())
        _ed, scr = self.run_editor("a", "?")  # not the key list: it is searched for
        self.assertIn("Search ?▏", scr.text())
        self.assertNotIn("All keys", scr.text())
        # the focused element stays focused; emptied, the list is its category
        _ed, scr = self.run_editor("a", *"git", K.KEY_DOWN, "\x7f")
        self.assertIn("❯ Git status", scr.text())
        _ed, scr = self.run_editor("a", *"git", K.KEY_DOWN, *["\x7f"] * 3)
        self.assertIn("Search ▏ type to search", scr.text())
        self.assertIn("❯ Git status", scr.text())
        self.assertIn(f"{'Project & git':<18}{8:>2}", self.hl(scr))

    def test_no_match(self):
        ed, scr = self.run_editor("a", *"zzz")
        self.assertIn("Search zzz▏ no element matches", scr.text())
        self.assertIn("nothing here", scr.text())
        ed, scr = self.run_editor("a", *"zzz", ENTER)  # nothing to add: the dialog stays
        self.assertIn("Add an element", scr.text())
        self.assertEqual(items(ed.lines()[0]), ["model", "cost"])

    def test_caret(self):
        _ed, scr = self.run_editor("a")
        row = scr.text().splitlines()[3]
        self.assertIn("Opus 5.5▌| $1.84", row)
        self.assertIn("▌ on line 1 marks where it goes · ⇧←→ moves it after adding", scr.text().splitlines()[-3])
        x = row.index("▌")
        self.assertTrue(scr.attrs[3][x] & _curses.A_BOLD)
        self.assertNotIn("Opus 5.5", scr.highlighted()[0])  # the caret, not the selection
        _ed, scr = self.run_editor(K.KEY_RIGHT, K.KEY_RIGHT, "a")  # after the last element of the right zone
        self.assertIn("my-app▌┊", scr.text().splitlines()[3])
        self.assertIn("it goes after Folder on line 1, right zone", scr.text())

    def test_on_an_empty_line(self):
        ed, scr = self.run_editor(K.KEY_DOWN, "n", "a")
        self.assertIn("it goes at the start of line 3, left zone", scr.text())
        self.assertIn("3▸▌(empty line", scr.text())
        self.assertIn("On line 3   Opus 5.5", scr.text())
        ed, _scr = self.run_editor(K.KEY_DOWN, "n", "a", ENTER)
        self.assertEqual(items(ed.lines()[2]), ["model"])
        self.assertEqual(ed.sel, [2, "left", 0])

    def test_add_here(self):
        ed, scr = self.run_editor("a", K.KEY_DOWN, ENTER)
        self.assertEqual(items(ed.lines()[0]), ["model", "effort", "cost"])
        self.assertEqual(ed.sel, [0, "left", 1])
        self.assertIn("Effort added", scr.text())
        self.assertNotIn("Add an element", scr.text())
        ed, _scr = self.run_editor("a", K.KEY_DOWN, ENTER, "u")  # one step to undo
        self.assertEqual(items(ed.lines()[0]), ["model", "cost"])

    def test_add_in_the_right_zone(self):
        ed, _scr = self.run_editor(K.KEY_RIGHT, K.KEY_RIGHT, "a", *"clock", ENTER)
        self.assertEqual(items(ed.lines()[0], "right"), ["dir", "clock"])
        self.assertEqual(ed.sel, [0, "right", 1])

    def test_cancel(self):
        for close in (ESC, click(1, 0)):
            with self.subTest(close):
                ed, scr = self.run_editor("a", K.KEY_DOWN, close)
                self.assertEqual(items(ed.lines()[0]), ["model", "cost"])
                self.assertNotIn("Add an element", scr.text())
                self.assertNotIn("▌", scr.text())
                self.assertFalse(self.finished)

    def test_footer(self):
        _ed, scr = self.run_editor("a")
        self.assertEqual(scr.text().splitlines()[-1].rstrip(),
                         " type to search   ↑↓ pick   ←→ category   ⏎ add here   esc cancel")

    def test_mouse(self):
        _ed, scr = self.run_editor("a")
        x, y = find(scr, "Limits")
        _ed, scr = self.run_editor("a", click(x, y))
        self.assertIn("❯ 5h quota", scr.text())
        x, y = find(scr, "Weekly quota")
        _ed, scr = self.run_editor("a", click(*find(scr, "Limits")), click(x, y))
        self.assertIn("❯ Weekly quota", scr.text())
        ed, _scr = self.run_editor("a", click(*find(scr, "Limits")), click(x, y, double=True))
        self.assertEqual(items(ed.lines()[0]), ["model", "quota_7d", "cost"])
        _ed, scr = self.run_editor("a", wheel(), wheel())
        self.assertIn("❯ Thinking", scr.text())
        _ed, scr = self.run_editor("a", click(*find(scr, "Effort")))  # a click on the inspector's empty part stays
        self.assertIn("Add an element", scr.text())

    def test_mouse_in_a_search(self):
        _ed, scr = self.run_editor("a", *"quota")
        ed, scr = self.run_editor("a", *"quota", click(*find(scr, "Limits")))
        self.assertIn("❯ 5h quota", scr.text())

    def test_narrow(self):
        _ed, scr = self.run_editor("a", rows=24, cols=80)
        text = scr.text()
        self.assertIn("◂ Model & session 10 ▸", text)
        self.assertNotIn("Context & tokens", text)  # no column of categories
        self.assertIn("❯ Model", text)
        self.assertIn("Looks like  Opus 5.5", text)
        self.assertIn("type to search", scr.text().splitlines()[-1])
        ed, scr = self.run_editor("a", K.KEY_RIGHT, rows=24, cols=80)
        self.assertIn("◂ Context & tokens 4 ▸", scr.text())
        x, y = find(scr, "◂ Context & tokens 4 ▸")
        _ed, scr = self.run_editor("a", K.KEY_RIGHT, click(x + 21, y), rows=24, cols=80)  # on ▸
        self.assertIn("◂ Cost & time 7 ▸", scr.text())
        ed, _scr = self.run_editor("a", K.KEY_RIGHT, K.KEY_DOWN, ENTER, rows=24, cols=80)
        self.assertEqual(items(ed.lines()[0]), ["model", "over200k", "cost"])

    def test_a_long_line_is_cut_on_the_left(self):
        self.write_config({"lines": [ccbar.make_line([{"type": "model"}, {"type": "context"}, {"type": "tokens"}])]})
        _ed, scr = self.run_editor(K.KEY_RIGHT, K.KEY_RIGHT, "a", *"trend", rows=24, cols=80)
        row = next(r for r in scr.text().splitlines() if "On line 1" in r)
        self.assertIn("On line 1   … in 152.3k out 9.9k | ctx ▁▁▂▂▂▂▃▃▃▃▄▄", row)  # whole elements, the new one in

    def test_a_long_line_is_cut_on_the_right(self):
        # a stretching rule makes the zone as wide as the preview: what follows the new element ends with "…"
        self.write_config({"lines": [ccbar.make_line([{"type": "model"}, {"type": "context"}, {"type": "tokens"},
                                                      {"type": "rule"}, {"type": "cost"}])]})
        for cols, rows in ((80, 24), (110, 32)):
            _ed, scr = self.run_editor("a", rows=rows, cols=cols)
            row = next(r for r in scr.text().splitlines() if "On line 1" in r)
            self.assertTrue(row.endswith("On line 1   Opus 5.5 | Opus 5.5 …"), row)  # whole elements, then …
        self.write_config({})  # the default layout: no rule, just longer than the pane
        _ed, scr = self.run_editor("a", rows=24, cols=80)
        row = next(r for r in scr.text().splitlines() if "On line 1" in r)
        self.assertTrue(row.endswith("On line 1   Opus 5.5 | Opus 5.5 high | my-app main …"), row)

    def test_the_list_scrolls(self):
        self.write_config({"lines": [ccbar.make_line([{"type": "model"}])] * 9})
        _ed, scr = self.run_editor("a", *[K.KEY_DOWN] * 9, rows=24, cols=80)
        self.assertIn("❯ Update", scr.text())
        self.assertIn("↑ Session name", scr.text())  # the first ones are above

    def test_small_terminals(self):
        for rows, cols in ((16, 60), (10, 40)):
            with self.subTest((rows, cols)):
                _ed, scr = self.run_editor("a", *"git", K.KEY_DOWN, K.KEY_LEFT, rows=rows, cols=cols)
                self.assertTrue(scr.text().strip())
                ed, _scr = self.run_editor("a", *"git", ENTER, rows=rows, cols=cols)
                self.assertEqual(items(ed.lines()[0]), ["model", "branch", "cost"])

    def test_no_color(self):
        with mock.patch.dict(os.environ, {"NO_COLOR": "1"}):
            _ed, scr = self.run_editor("a", K.KEY_RIGHT, K.KEY_RIGHT, K.KEY_RIGHT, K.KEY_DOWN)
        self.assertEqual([a for row in scr.attrs for a in row if a & _curses.A_COLOR], [])
        self.assertIn(f"{'Project & git':<18}{8:>2}", self.hl(scr))  # the category, and the new element in place
        self.assertIn("main", self.hl(scr))
        self.assertIn("▌", scr.text())


if __name__ == "__main__":
    unittest.main()
