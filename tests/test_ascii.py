"""ASCII mode: nothing but ASCII in the status line, for terminals that cannot show Unicode."""
import contextlib
import glob
import json
import os
import sys
import unittest
from unittest import mock

from .fake_curses import ENTER, K, FakeCurses, FakeScreen, OutOfKeys
from .helpers import ROOT, ccbar, frozen_time, isolated, plain, render

ALL = {"lines": [ccbar.make_line([{"type": t} for t in ccbar.MODULES if t not in ("cmd", "newline")])]}


def layouts():
    for name, cfg in ccbar.BUILTIN_PRESETS.items():
        yield name, cfg
    for path in sorted(glob.glob(os.path.join(ROOT, "presets", "*.json"))):
        if not path.endswith("index.json"):
            with open(path, encoding="utf-8") as f:
                yield os.path.basename(path), json.load(f)


def asc(cfg, **more):
    return dict(cfg, ascii=True, **more)


class Output(unittest.TestCase):
    def test_every_preset_and_element_is_ascii_and_fits(self):
        for name, cfg in list(layouts()) + [("all elements", ALL)]:
            for width in (40, 80, 120):
                with self.subTest(layout=name, width=width):
                    out = render(asc(cfg), width)
                    self.assertTrue(out.isascii(), [c for c in out if not c.isascii()][:5])
                    self.assertNotIn("?", plain(out))  # every character has a real stand-in
                    # exactly as wide as in Unicode: ASCII mode never changes the layout
                    unicode = [ccbar.text_width(r) for r in plain(render(cfg, width)).splitlines()]
                    self.assertEqual([len(r) for r in plain(out).splitlines()], unicode)

    def test_bars_and_rules_keep_their_width(self):
        for bar in ccbar.BARS:
            for kind in ("quota_5h", "context"):
                cfg = {"lines": [ccbar.make_line([{"type": kind, "bar": bar, "width": 10}])]}
                with self.subTest(bar=bar, kind=kind):
                    unicode, ascii = plain(render(cfg, 80)), plain(render(asc(cfg), 80))
                    self.assertEqual(len(ascii), ccbar.text_width(unicode))  # the same layout
                    full, empty = (ccbar.ascii_char(c) for c in ccbar.BARS[bar])
                    self.assertIn(full * 4 + empty * 6 if kind == "context" else full * 6 + empty * 4, ascii)
        for char in ccbar.RULE_CHARS:
            cfg = {"lines": [ccbar.make_line([{"type": "rule", "char": char, "title": "été"}])]}
            with self.subTest(rule=char):
                row = plain(render(asc(cfg), 60)).rstrip("\n")
                self.assertEqual(len(row), 60)
                self.assertIn(" ete ", row)

    def test_stand_ins(self):
        cfg = {"lines": [ccbar.make_line([{"type": "branch"}, {"type": "git_status"}, {"type": "pr"}],
                                         right=[{"type": "quota_5h", "forecast": True, "bar": "pills", "width": 6}])]}
        row = plain(render(asc(cfg), 100))
        for part in ("main *3 ^1 s1", "PR #42 v", "5h ####--", "@ ", "! full"):
            self.assertIn(part, row)
        self.assertEqual(ccbar.ascii_text("→ 54% ⚠ ✓ ✗ … ≥"), "> 54% ! v x . >")
        self.assertEqual(ccbar.ascii_text("Écrits/café"), "Ecrits/cafe")
        self.assertEqual(ccbar.ascii_text("╔═╗║╚╝"), "+=+|++")
        self.assertEqual(ccbar.ascii_text("漢"), "??")  # as wide as what it stands for
        self.assertEqual(ccbar.ascii_text("⇒ ⬆ ◀ ⭐ ✿"), "> ^ < ** *")  # no entry for these; ⭐ is two wide

    def test_separators_frames_symbols_and_user_text(self):
        items = [{"type": "text", "text": "déjà ✻"}, {"type": "model", "wrap": "⟨ ⟩", "label": "→"}]
        items += [{"type": "sep", "symbol": s} for s in ccbar.SEP_CHARS]
        items += [{"type": "deco", "symbol": s} for s in ccbar.DECO_CHARS]
        items += [{"type": "model", "wrap": w} for w in ccbar.WRAPS]
        for sep in ccbar.SEPARATORS:
            with self.subTest(separator=sep):
                out = render(asc({"separator": sep, "lines": [ccbar.make_line(items)]}), 400)
                self.assertTrue(out.isascii(), [c for c in out if not c.isascii()][:5])
        self.assertIn("deja *", plain(render(asc({"lines": [ccbar.make_line(items[:2])]}), 80)))
        self.assertIn("<> Opus 5.5>", plain(render(asc({"lines": [ccbar.make_line(items[1:2])]}), 80)))

    def test_rows_that_start_blank(self):
        cfg = {"lines": [ccbar.make_line(right=[{"type": "model"}]), ccbar.make_line([{"type": "newline"}])]}
        out = render(asc(cfg), 30)
        self.assertTrue(out.isascii())
        self.assertTrue(plain(out).splitlines()[0].endswith("Opus 5.5"))
        self.assertEqual(len(plain(out).splitlines()[0]), 30)

    def test_off_by_default_and_forced(self):
        cfg = {"lines": [ccbar.make_line([{"type": "context"}])]}
        self.assertFalse(render(cfg, 40).isascii())
        with mock.patch.dict(os.environ, {"CCBAR_ASCII": "1"}):
            self.assertTrue(render(cfg, 40).isascii())
        with mock.patch.dict(os.environ, {"CCBAR_ASCII": "0"}):
            self.assertFalse(render(asc(cfg), 40).isascii())


class Settings(unittest.TestCase):
    def test_a_setting_of_yours(self):
        self.assertIn("ascii", [k for k, _f in ccbar.GLOBAL_FIELDS])
        self.assertIn("ascii", ccbar.PERSONAL)  # loading a preset keeps it

    def test_doctor(self):
        with isolated(), mock.patch.object(ccbar.locale, "getpreferredencoding", return_value="cp1252"):
            ccbar.write_json(ccbar.CONF_PATH, {})
            hints = {t: h for _l, t, h in ccbar.doctor_checks(os.getcwd())}
            self.assertIn("turn on ASCII mode in the settings (g)", hints["the locale is not UTF-8 (cp1252): bars and symbols may show as '?'"])
            ccbar.write_json(ccbar.CONF_PATH, {"ascii": True})
            texts = [t for _l, t, _h in ccbar.doctor_checks(os.getcwd())]
            self.assertIn("ASCII mode is on: no Unicode in the status line", texts)
            self.assertFalse([t for t in texts if "not UTF-8" in t])


if __name__ == "__main__":
    unittest.main()


class Editor(unittest.TestCase):
    """The editor in ASCII mode: nothing it draws is outside ASCII, and nothing moves (but after ⏎, as "Enter")."""
    rows, cols = 40, 110
    SCENES = {"first screen": [], "options": [ENTER], "add": ["a"], "presets": ["o"], "presets search": ["o", "/", "m"],
              "usage": ["$"],
              "settings": ["g"], "width": ["w"], "raw": ["v"], "color": ["c"], "help line": [K.KEY_DOWN, K.KEY_DOWN],
              "themes": ["t"], "all keys": ["?"], "moving": ["m"], "unsaved": ["y"],
              "theme details": ["t", K.KEY_DOWN, K.KEY_DOWN, K.KEY_DOWN], "usage projects": ["$", K.KEY_RIGHT],
              "usage a day": ["$", K.KEY_DOWN], "settings budgets": ["g", "\t", "\t", "\t"]}

    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(isolated())
        stack.enter_context(frozen_time())
        stack.enter_context(mock.patch.dict(sys.modules, {"curses": FakeCurses()}))
        stack.enter_context(mock.patch.object(ccbar, "fetch_gallery", return_value=[("zen", "One quiet line")]))
        stack.enter_context(mock.patch.dict(os.environ, {"CCBAR_ASCII": ""}))
        ccbar.write_json(ccbar.HISTORY, {"days": {"2026-12-02": 5.89, "2026-12-01": 3.81}, "sessions": {},
                                         "projects": {"/w/app": {"2026-12-02": 5.89}}, "models": {"Opus 5.5": {"2026-12-02": 5.89}}})

    def screen(self, keys, ascii):
        cfg = ccbar.apply_layout(dict(ccbar.DEFAULT_CONFIG), ccbar.read_preset("framed"))
        ccbar.write_json(ccbar.CONF_PATH, dict(cfg, ascii=ascii, budget_day=15))
        scr = FakeScreen(self.rows, self.cols, list(keys))
        try:
            ccbar.Editor(scr).run()
        except OutOfKeys:
            pass
        return scr

    def test_everything_is_ascii_and_in_place(self):
        for name, keys in self.SCENES.items():
            with self.subTest(name):
                uni, asc = self.screen(keys, False), self.screen(keys, True)
                text = asc.text()
                self.assertTrue(text.isascii(), [c for c in text if not c.isascii()][:10])
                self.assertNotIn("?", set(text) - set(uni.text()))
                self.assertFalse(uni.text().isascii())  # there was something to translate
                for row_u, row_a in zip(uni.chars, asc.chars):
                    line_u, line_a = "".join(row_u), "".join(row_a)
                    if "ASCII only" in line_u:  # the setting itself: off on one side, on on the other
                        continue
                    if "⏎" in uni.text():  # ⏎ is "Enter", wider: what follows may move, but says the same
                        words = ccbar.ascii_text(line_u.replace("⏎", "Enter")).split()
                        if row_u is uni.chars[-1]:  # the footer: a key may give its room to Enter
                            self.assertLessEqual(set(line_a.split()), set(words))
                        else:
                            self.assertEqual(words, line_a.split())
                    elif line_u.isascii():  # rows already in ASCII are drawn exactly the same
                        self.assertEqual(line_u, line_a)
                    else:  # the others keep their shape: blank where the original is blank
                        self.assertEqual([c == " " for c in row_u], [c == " " for c in row_a], (line_u, line_a))

    def test_boxes_and_marks(self):
        text = self.screen(["t"], True).text()
        self.assertIn("-- Themes ---", text)
        self.assertIn("-- none . built-in ---", text)
        text = self.screen([], True).text()
        self.assertIn("< left", text)
        self.assertIn("right >", text)
        self.assertIn("* ccbar", text)
        text = self.screen(["o", K.KEY_DOWN], True).text()  # the presets view: its panes, the selected row
        self.assertIn("-- Presets ---", text)
        self.assertIn("-- default . built-in ---", text)
        self.assertIn("  >  default\n", text)
        self.assertIn("Enter load it (your layout goes to autosave)", text)

    def test_the_environment_turns_it_on(self):
        with mock.patch.dict(os.environ, {"CCBAR_ASCII": "1"}):
            self.assertTrue(self.screen([], False).text().isascii())
        with mock.patch.dict(os.environ, {"CCBAR_ASCII": "0"}):
            self.assertFalse(self.screen([], True).text().isascii())


class EnterKey(unittest.TestCase):
    """In ASCII mode ⏎ is "Enter": its one-character stand-in "<" read as half of "<>" (←→)."""

    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(mock.patch.dict(os.environ, {"CCBAR_ASCII": "1"}))

    def test_every_screen(self):
        from .test_languages import SCENES, SIZES, Recorder  # every screen of the editor, in English here
        for name, (keys, welcome) in SCENES.items():
            for cols, rows in SIZES:
                rec = Recorder(ccbar, keys, welcome, cols, rows)
                with self.subTest(name, size=(cols, rows)):
                    self.assertIsNone(rec.crash)
                    self.assertEqual([text for _y, _x, text in rec.drawn if "⏎" in text], [])
                    self.assertEqual(rec.overflows, [])
                    self.assertTrue(rec.screen.text().isascii())

    def test_footer_key_list_and_tips(self):
        from .test_languages import Recorder
        rec = Recorder(ccbar, [], False, 110, 32)
        self.assertIn("Enter options   a add", rec.lines[-1])
        self.assertIn("Enter all options    c color", rec.screen.text())
        rec = Recorder(ccbar, ["?"], False, 110, 32)
        self.assertIn("Enter  options", rec.screen.text())  # in its column, right-aligned like the others
        self.assertIn("    d  delete", rec.screen.text())
        rec = Recorder(ccbar, ["o", K.KEY_DOWN], False, 110, 32)  # the presets view: its actions
        self.assertIn("Enter load it", rec.screen.text())
        self.assertEqual(ccbar.ASCII_MAP["⏎"], "<")  # elsewhere (it is not a key there), still as wide
