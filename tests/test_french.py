"""Every editor screen in French, at three sizes: nothing crashes, nothing goes past the screen's edge, no French
text is cut without "…" (nor glued to what follows it), the footer keeps ⏎ and esc, and no English string shows
where a French one exists.

The language is read when ccbar is imported (module-level strings like the footer's keys are translated then), so
the tests load a second copy of ccbar (ccbar.py, or src/ccbar/) with CCBAR_LANG=fr. To check a new screen, add a
line to SCENES.
"""
import ast
import bisect
import contextlib
import glob
import json
import os
import re
import sys
import traceback
import unittest
from unittest import mock

from .fake_curses import ENTER, K, FakeCurses, FakeScreen, OutOfKeys
from .helpers import FROM_SRC, PACKAGE, SCRIPT, ccbar, frozen_time, isolated, load
from .test_usage_view import HISTORY


def load_french():
    module = load("ccbar_fr", {"CCBAR_LANG": "fr"})
    assert module.LANG == "fr"
    return module


def source_trees():
    """The code of ccbar under test, parsed: ccbar.py, or each module of src/ccbar/."""
    paths = sorted(glob.glob(os.path.join(PACKAGE, "**", "*.py"), recursive=True)) if FROM_SRC else [SCRIPT]
    for path in paths:
        with open(path, encoding="utf-8") as f:
            yield ast.parse(f.read())


fr = load_french()

SIZES = ((110, 32), (80, 24), (60, 16))
DOWN = K.KEY_DOWN
GALLERY = (DOWN,) * 5 + (ENTER, DOWN, DOWN)  # Presets: down to the gallery's row, download it, then its 2nd preset
# name: (keys, first launch). One line per screen.
SCENES = {
    "main": ([], False),
    "options in place": ([ENTER], False),
    "add": (["a"], False),
    "add, searching": (["a", "c", "o"], False),
    "presets": (["o"], False),
    "presets, gallery": (["o", *GALLERY], False),
    "themes": (["t"], False),
    "themes, a theme's palette": (["t", DOWN, DOWN, DOWN], False),
    "themes, gallery": (["t", *(DOWN,) * 6, ENTER, DOWN], False),
    "themes, a theme's colors": (["t", DOWN, DOWN, "e", ENTER, "\t", K.KEY_RIGHT], False),
    "themes, colors unsaved": (["t", DOWN, DOWN, "e", ENTER, K.KEY_RIGHT, "\x1b"], False),
    "usage": (["$"], False),
    "usage, a day picked": (["$", DOWN], False),
    "usage, projects": (["$", K.KEY_RIGHT], False),
    "usage, models": (["$", K.KEY_RIGHT, K.KEY_RIGHT, DOWN], False),
    "settings": (["g"], False),
    "settings, budgets": (["g", "\t", "\t", "\t"], False),
    "keys": (["?"], False),
    "share": (["o", K.KEY_UP, "P", "x"], False),
    "share, done": (["o", K.KEY_UP, "P", "x", ENTER], False),
    "share, done, a long description": (["o", K.KEY_UP, "P", *"x" * 100, ENTER], False),  # 60×16: the link in a file
    "what's new": (["g", "w"], False),
    "welcome 1 layout": ([], True),
    "welcome 2 colors": ([ENTER], True),
    "welcome 3 claude code": ([ENTER, ENTER], True),
    "quit unsaved": (["y", "q"], False),
}
PAGES = {
    f"{fr.GALLERY}/index.json": json.dumps([
        {"name": "zen", "description": "Rien que le modèle et l'heure", "author": "quelqu'un"},
        {"name": "risky", "description": "Lance une commande"}]),
    f"{fr.GALLERY}/zen.json": json.dumps({"lines": [{"left": [{"type": "model"}, {"type": "clock"}]}]}),
    f"{fr.GALLERY}/risky.json": json.dumps({"lines": [{"left": [{"type": "model"}, {"type": "cmd", "command": "x"}]}]}),
    f"{fr.GALLERY_THEMES}/index.json": json.dumps([{"name": "braise", "description": "Des tons chauds sur fond sombre"}]),
    f"{fr.GALLERY_THEMES}/braise.json": json.dumps({"base": "none", "colors": {"claude": "#e07040", "red": "#e8594a"}}),
}


def ui_strings():
    """The (English, French) strings of ccbar's _() calls; for an f-string, its literal parts."""
    def parts(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return [node.value]
        if isinstance(node, ast.JoinedStr):
            return [v.value for v in node.values if isinstance(v, ast.Constant)]
        return []
    pairs = []
    for node in (n for tree in source_trees() for n in ast.walk(tree)):
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "_" and len(node.args) == 2:
            en, french = map(parts, node.args)
            pairs.append((en, french, all(isinstance(a, ast.Constant) for a in node.args)))
    return pairs


def constants():
    """Every string of ccbar, in any language."""
    return {node.value.strip() for tree in source_trees() for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)}


PAIRS = ui_strings() + [([en], [french], True) for lines in fr.WHATS_NEW.values() for en, french in lines]
FRENCH = sorted({p.strip() for _en, french, _c in PAIRS for p in french if p.strip()})
FRENCH_SET = set(FRENCH)
WHOLE = FRENCH_SET | constants()  # a text that is one of these is not cut
WORDS = {w for s in WHOLE for w in re.findall(r"\w\w+", s)}  # nor one that ends on one of these words


def cut_in(text, below=()):
    """(the end of `text`, the French string it is the start of) when that string is cut: in the middle of a
    word, or (when it is all of `text`) between words, with its next word not on the rows `below`, where a
    wrapped text goes on."""
    for i in range(len(text)):
        if i and not text[i - 1].isspace():
            continue
        tail = text[i:]
        if len(tail) < 3 or tail in WHOLE or not tail[-1].isalnum():
            continue
        mid_word = re.search(r"\w+$", tail).group() not in WORDS  # "élément" is a word, not "éléments" cut
        k = bisect.bisect_left(FRENCH, tail)
        while k < len(FRENCH) and FRENCH[k].startswith(tail):
            whole, k = FRENCH[k], k + 1
            rest = whole[len(tail):]
            if mid_word and rest[0].isalnum():
                return tail, whole
            if not i and not rest[0].isalnum() and rest.strip():  # cut between words, or before a ")"
                word = rest.split()[0]
                if not any(re.search(r"(^|\s)" + re.escape(word), row) for row in below):
                    return tail, whole
    return None


def english_leaks():
    """English strings that must not show in French: constants of 5 characters or more, never a French word."""
    french_text = "\n".join(FRENCH)
    out = set()
    for en, french, constant in PAIRS:
        if not constant or en == french:
            continue
        s = en[0].strip()
        if len(s) >= 5 and re.search(r"\w", s) and not re.search(r"(?<!\w)" + re.escape(s) + r"(?!\w)", french_text):
            out.add(s)
    return sorted(out)


ENGLISH = english_leaks()


class Recorder:
    """Runs the editor of `module` (ccbar, or its French copy) on a fake screen and records its drawing: what
    put() was asked to draw past the edge, what it drew, and the footer's keys."""

    def __init__(self, module, keys, welcome, cols, rows):
        self.overflows, self.drawn, self.footer, self.crash = [], [], None, None
        with contextlib.ExitStack() as stack:
            stack.enter_context(isolated(module))
            stack.enter_context(frozen_time())
            stack.enter_context(mock.patch.dict(sys.modules, {"curses": FakeCurses()}))
            stack.enter_context(mock.patch.object(module, "http_get", side_effect=lambda url, *a, **k: PAGES[url]))
            stack.enter_context(mock.patch.object(module.subprocess, "run", side_effect=AssertionError("ran a command")))
            stack.enter_context(mock.patch("webbrowser.open", return_value=False))
            stack.enter_context(mock.patch.object(module.Editor, "browser_in_terminal", return_value=False))
            if not welcome:  # a config: the editor, not the first launch
                module.write_json(module.CONF_PATH, module.load_config())
            module.write_json(module.HISTORY, HISTORY)
            self.screen = FakeScreen(rows, cols, keys)
            editor = module.Editor(self.screen, welcome=welcome)
            self.wrap(editor)
            try:
                editor.run()
            except OutOfKeys:  # the screen is as the editor drew it before waiting for the next key
                pass
            except Exception:
                self.crash = traceback.format_exc()
        self.lines = self.screen.text().splitlines()

    def wrap(self, editor):
        put, draw_keys, erase = editor.put, editor.draw_keys, editor.scr.erase

        def recording_put(y, x, s, a=0):
            h, w = editor.scr.getmaxyx()
            if 0 <= y < h and 0 <= x < w:
                shown = fr.clip(s, w - x - (1 if y == h - 1 else 0))  # put() cuts the rest
                if s[len(shown):].strip():
                    self.overflows.append((y, x, s))
                self.drawn.append((y, x, shown))
            return put(y, x, s, a)

        def recording_keys(y, w, keys, right, *order):
            self.footer = (y, keys)
            return draw_keys(y, w, keys, right, *order)

        def recording_erase():  # a new frame
            self.drawn, self.footer = [], None
            erase()

        editor.put, editor.draw_keys, editor.scr.erase = recording_put, recording_keys, recording_erase

    def visible(self):
        """What was drawn, as (y, text, the column after it), with only the start of each text that is still on
        screen: what was drawn over it later (a dialog over the canvas, a scroll mark) cuts it too."""
        for y, x, text in self.drawn:
            row, shown = self.screen.chars[y], ""
            for ch in text:
                if row[x] != ch:
                    break
                shown, x = shown + ch, x + fr.char_width(ch)
            yield y, shown, x


class French(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls.screens = {f"{name} {cols}×{rows}": Recorder(fr, keys, welcome, cols, rows)
                       for name, (keys, welcome) in SCENES.items() for cols, rows in SIZES}

    def problems(self, find):
        """{screen: what find(recorder) returns}, for the screens where it finds something."""
        found = {where: find(rec) for where, rec in self.screens.items()}
        return {where: what for where, what in found.items() if what}

    def test_nothing_crashes(self):
        self.assertEqual(self.problems(lambda rec: rec.crash), {})

    def test_nothing_goes_past_the_edge(self):
        self.assertEqual(self.problems(lambda rec: rec.overflows), {})

    def test_nothing_is_cut(self):
        def cuts(rec):
            return [(y, text, cut) for y, text, _x in rec.visible() for cut in [cut_in(text, rec.lines[y + 1:y + 4])]
                    if cut]
        self.assertEqual(self.problems(cuts), {})

    def test_nothing_is_glued_to_what_follows(self):
        # a French label drawn whole, then a value right against it: "Rafraîchissement (s)60"
        def glued(rec):
            return [(y, text, rec.lines[y][x:x + 3]) for y, text, x in rec.visible()
                    if text.strip() in FRENCH_SET and len(text.strip()) > 3 and text[-1] not in " …"
                    and rec.screen.chars[y][x:x + 1] not in ([" "], [""], [])]
        self.assertEqual(self.problems(glued), {})

    def test_the_footer_keeps_enter_and_esc(self):
        # and every answer of a question (quit without saving?): none of them may go
        questions = [fr.Editor.FOOTER[name][0] for name in ("prompt", "confirm", "quit", "theme-unsaved")]

        def missing(rec):
            if rec.footer is None:
                return ["no footer"]
            y, keys = rec.footer
            return [f"{key} {label}" for key, label in keys if f"{key} {label}" not in rec.lines[y]
                    and (key in ("⏎", fr.Editor.ESC) or keys in questions)]
        self.assertEqual(self.problems(missing), {})

    def test_no_english(self):
        days = re.compile(r"\b(Mon|Tue|Wed|Thu|Fri|Sat|Sun)\b")  # dates too: the system's locale is C here

        def leaks(rec):
            text = "\n".join(rec.lines)
            return [s for s in ENGLISH if re.search(r"(?<!\w)" + re.escape(s) + r"(?!\w)", text)] + days.findall(text)
        self.assertEqual(self.problems(leaks), {})
        self.assertIn("mer. 02/12", "\n".join(self.screens["usage 110×32"].lines))

    def test_the_checks_see_problems(self):
        # the English screens show English strings, and a French string cut short is found
        rec = Recorder(ccbar, ["g"], False, 110, 32)
        self.assertIn("Yellow from", [s for s in ENGLISH if s in "\n".join(rec.lines)])
        self.assertEqual(cut_in("Thème de coul"), ("Thème de coul", "Thème de couleurs"))
        self.assertEqual(cut_in("Thème de", ["   ailleurs"]), ("Thème de", "Thème de couleurs"))
        self.assertIsNone(cut_in("Thème de", ["   couleurs"]))  # wrapped: the rest is on the next row
        self.assertIsNone(cut_in("Thème de couleurs"))
        self.assertIsNone(cut_in("Thème de cou…"))


if __name__ == "__main__":
    unittest.main()
