"""Every editor screen in every language that has a table (src/ccbar/locales/), at three sizes: nothing crashes,
nothing goes past the screen's edge, no translated text is cut without "…" (nor glued to what follows it), the
footer keeps ⏎ and esc, and no English string shows where a translation exists.

The language is read when ccbar is imported (module-level strings like the footer's keys are translated then), so
the tests load a copy of ccbar (ccbar.py, or src/ccbar/) per language, with CCBAR_LANG set to it. A new language
gets these tests as soon as LANGUAGES has it. To check a new screen, add a line to SCENES.
"""
import ast
import bisect
import contextlib
import glob
import json
import os
import re
import string
import subprocess
import sys
import traceback
import unicodedata
import unittest
from unittest import mock

from .fake_curses import ENTER, K, FakeCurses, FakeScreen, OutOfKeys
from .helpers import FROM_SRC, PACKAGE, SCRIPT, ccbar, frozen_time, isolated, load, plain
from .test_usage_view import HISTORY

CODES = [code for code in ccbar.LANGUAGES if code != "en"]  # English is the source: it has no table


def load_language(code):
    module = load(f"ccbar_{code}", {"CCBAR_LANG": code})
    assert module.LANG == code
    return module


COPIES = {code: load_language(code) for code in CODES}
fr = COPIES["fr"]


def source_trees():
    """The code of ccbar under test, parsed: ccbar.py, or each module of src/ccbar/."""
    paths = sorted(glob.glob(os.path.join(PACKAGE, "**", "*.py"), recursive=True)) if FROM_SRC else [SCRIPT]
    for path in paths:
        with open(path, encoding="utf-8") as f:
            yield ast.parse(f.read())


SIZES = ((110, 32), (80, 24), (60, 16))
DOWN = K.KEY_DOWN
GALLERY = (DOWN,) * 5 + (ENTER, DOWN, DOWN)  # Presets: down to the gallery's row, download it, then its 2nd preset
# name: (keys, first launch[, the folder the editor runs in has its own layout]). One line per screen.
SCENES = {
    "main": ([], False),
    "options in place": ([ENTER], False),
    "options, a quota's pace": ([DOWN, DOWN, DOWN, ENTER, *(DOWN,) * 11], False),
    "add": (["a"], False),
    "add, searching": (["a", "c", "o"], False),
    "add, context & tokens": (["a", K.KEY_RIGHT, DOWN, DOWN, DOWN], False),  # the prompt cache, its name and help
    "add, project & git": (["a", *(K.KEY_RIGHT,) * 3, *(DOWN,) * 4], False),  # the worktree
    "presets": (["o"], False),
    "presets, gallery": (["o", *GALLERY], False),
    "themes": (["t"], False),
    "themes, a theme's palette": (["t", DOWN, DOWN, DOWN], False),
    "themes, gallery": (["t", *(DOWN,) * 6, ENTER, DOWN], False),
    "themes, a theme's colors": (["t", DOWN, DOWN, "e", ENTER, "\t", K.KEY_RIGHT], False),
    "themes, colors unsaved": (["t", DOWN, DOWN, "e", ENTER, K.KEY_RIGHT, "\x1b"], False),
    "themes, import, no such file": (["t", "i", *"nope.conf", ENTER], False),
    "usage": (["$"], False),
    "usage, a day picked": (["$", DOWN], False),
    "usage, projects": (["$", K.KEY_RIGHT], False),
    "usage, models": (["$", K.KEY_RIGHT, K.KEY_RIGHT, DOWN], False),
    "settings": (["g"], False),
    "settings, budgets": (["g", "\t", "\t", "\t"], False),
    "settings, alerts' pace": (["g", *("\t",) * 4, DOWN, DOWN, DOWN], False),
    "settings, this folder": (["g", *("\t",) * 5], False),
    "settings, this folder, its own": (["g", *("\t",) * 5], False, True),  # True: the folder has a .ccbar.json
    "settings, this folder, used": (["g", "f"], False),
    "settings, this folder, back?": (["g", "f"], False, True),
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
    f"{ccbar.GALLERY}/index.json": json.dumps([
        {"name": "zen", "description": "Rien que le modèle et l'heure", "author": "quelqu'un"},
        {"name": "risky", "description": "Lance une commande"}]),
    f"{ccbar.GALLERY}/zen.json": json.dumps({"lines": [{"left": [{"type": "model"}, {"type": "clock"}]}]}),
    f"{ccbar.GALLERY}/risky.json": json.dumps({"lines": [{"left": [{"type": "model"}, {"type": "cmd", "command": "x"}]}]}),
    f"{ccbar.GALLERY_THEMES}/index.json": json.dumps([{"name": "braise", "description": "Des tons chauds sur fond sombre"}]),
    f"{ccbar.GALLERY_THEMES}/braise.json": json.dumps({"base": "none", "colors": {"claude": "#e07040", "red": "#e8594a"}}),
}


# Ids the editor shows as names, in every language: the built-in presets (default, framed…) and themes (nord, light…)
NAMES = sorted(set(ccbar.BUILTIN_PRESETS) | set(ccbar.THEMES) - {"none"}, key=len, reverse=True)
# The contexts of the values the editor shows by name (yellow, dim, high, the theme none): configs keep them in
# English, the editor translates them, short words included
VALUES = ("color", "style", "effort", "theme")


# What the checks for English leftovers share, here and in tests/test_cli_languages.py: a word (two letters or
# more), and the words that are never leftovers, in any language: an abbreviation (api, ctx, min), a command (ccbar
# update), a name (PR)
WORD = r"[^\W\d_]{2,}"
ALLOWED = {"api", "ctx", "min", "cpu", "ccbar", "update", "PR"}


def words(text):
    return set(re.findall(WORD, text))


def same_words(table, clean=str):
    """The words a language has too: in a translation and in its English (in, max, Cache in German), not counting
    their {placeholders}, nor what clean() takes out of both (tests/test_cli_languages.py: the commands they name)."""
    def text(template):
        return clean(" ".join(literal_parts(template)))
    return {w for k, v in table.items() for w in words(text(v)) & words(text(k[0] if isinstance(k, tuple) else k))}


def leftovers(english, shown, same, given=()):
    """The words of ccbar's own left in English in `shown`, what ccbar shows in a language, when it shows `english`
    in English: the words both have, but those of `given` (what the data or the layout gave: a label, the model,
    the branch…), those the language has too (`same`: same_words() of its table), and ALLOWED."""
    return (words(english) & words(shown)) - words(" ".join(map(str, given))) - same - ALLOWED


def english_strings(texts, text):
    """The English strings of a table (Texts.english) found in a text."""
    return [s for s in texts.english if re.search(r"(?<!\w)" + re.escape(s) + r"(?!\w|\.\w)", text)]


def literal_parts(template):
    """The text of a template around its {placeholders}."""
    return [literal for literal, _f, _s, _c in string.Formatter().parse(template) if literal]


def constants():
    """Every string of ccbar, in any language."""
    return {node.value.strip() for tree in source_trees() for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)}


CONSTANTS = constants()


class Texts:
    """What a language's table holds, for the checks: its texts (without placeholders), and the English ones that
    must not show in it."""

    def __init__(self, code):
        self.table_class = ccbar.LANGUAGES[code]
        self.table = self.table_class.strings()
        self.translated = sorted({p.strip() for value in self.table.values() for p in literal_parts(value) if p.strip()})
        self.translated_set = set(self.translated)
        english = {p.strip() for key in self.table for p in literal_parts(key[0] if isinstance(key, tuple) else key)}
        self.whole = self.translated_set | english | CONSTANTS  # a text that is one of these is not cut
        self.words = {w for s in self.whole for w in re.findall(r"\w\w+", s)}  # nor one that ends on one of these
        self.english = self.english_leaks()

    def cut_in(self, text, below=()):
        """(the end of `text`, the translated string it is the start of) when that string is cut: in the middle
        of a word, or (when it is all of `text`) between words, with its next word not on the rows `below`, where
        a wrapped text goes on."""
        for i in range(len(text)):
            if i and not text[i - 1].isspace():
                continue
            tail = text[i:]
            if len(tail) < 3 or tail in self.whole or not tail[-1].isalnum():
                continue
            mid_word = re.search(r"\w+$", tail).group() not in self.words  # "élément" is a word, "éléments" cut
            k = bisect.bisect_left(self.translated, tail)
            while k < len(self.translated) and self.translated[k].startswith(tail):
                whole, k = self.translated[k], k + 1
                rest = whole[len(tail):]
                if mid_word and rest[0].isalnum():
                    return tail, whole
                if not i and not rest[0].isalnum() and rest.strip():  # cut between words, or before a ")"
                    word = rest.split()[0]
                    if not any(re.search(r"(^|\s)" + re.escape(word), row) for row in below):
                        return tail, whole
        return None

    def english_leaks(self):
        """English strings that must not show: templates without placeholders of 5 characters or more, translated
        to something else, and never a word of the translations; and the values the editor shows (a color, a style,
        an effort level, the theme none), short as they are, unless another value or a date of the language has
        the same word (dim. is Sunday in French)."""
        text = "\n".join(self.translated)
        dates = self.table_class.dates or {}
        values = "\n".join([v for k, v in self.table.items() if isinstance(k, tuple) and k[1] in VALUES]
                           + [d for names in dates.values() for d in names])
        out = set()
        for key, value in self.table.items():
            en = key[0] if isinstance(key, tuple) else key
            if "{" in en or en == value:
                continue
            s = en.strip()
            short = isinstance(key, tuple) and key[1] in VALUES
            if len(s) >= (1 if short else 5) and re.search(r"\w", s) and \
                    not re.search(r"(?<!\w)" + re.escape(s) + r"(?!\w)", values if short else text):
                out.add(s)
        return sorted(out)


class Recorder:
    """Runs the editor of `module` (ccbar, or a copy in another language) on a fake screen and records its
    drawing: what put() was asked to draw past the edge, what it drew, and the footer's keys."""

    def __init__(self, module, keys, welcome, cols, rows, own=False):
        self.module = module
        self.overflows, self.drawn, self.footer, self.crash = [], [], None, None
        with contextlib.ExitStack() as stack:
            tmp = stack.enter_context(isolated(module))
            folder = os.path.join(tmp, "work", "my-app")  # where the editor runs (Settings, This folder)
            os.makedirs(folder)
            stack.callback(os.chdir, os.getcwd())
            os.chdir(folder)
            stack.enter_context(frozen_time())
            stack.enter_context(mock.patch.dict(sys.modules, {"curses": FakeCurses()}))
            stack.enter_context(mock.patch.object(module, "http_get", side_effect=lambda url, *a, **k: PAGES[url]))
            stack.enter_context(mock.patch.object(subprocess, "run", side_effect=AssertionError("ran a command")))
            stack.enter_context(mock.patch("webbrowser.open", return_value=False))
            stack.enter_context(mock.patch.object(module.Editor, "browser_in_terminal", return_value=False))
            if not welcome:  # a config: the editor, not the first launch
                module.write_json(module.CONF_PATH, module.load_config())
            module.write_json(module.HISTORY, HISTORY)
            if own:
                module.write_json(os.path.join(folder, ".ccbar.json"), {"lines": [module.make_line([{"type": "model"}])]})
            self.screen = FakeScreen(rows, cols, keys)
            editor = self.editor = module.Editor(self.screen, module.start_path() if own else None, welcome=welcome)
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
                shown = self.module.clip(s, w - x - (1 if y == h - 1 else 0))  # put() cuts the rest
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
                shown, x = shown + ch, x + self.module.char_width(ch)
            yield y, shown, x


class Scenes:
    """The checks of one language's screens: a subclass per language (code) is made below."""
    maxDiff = None
    code = None

    @classmethod
    def setUpClass(cls):
        cls.module, cls.texts = COPIES[cls.code], Texts(cls.code)
        cls.screens = {f"{name} {cols}×{rows}": Recorder(cls.module, *scene[:2], cols, rows, *scene[2:])
                       for name, scene in SCENES.items() for cols, rows in SIZES}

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
            # a row that starts with the ↓ of a list that scrolls (What's new) goes on below, out of sight
            return [(y, text, cut) for y, text, _x in rec.visible() if not rec.lines[y].startswith("↓")
                    for cut in [self.texts.cut_in(text, rec.lines[y + 1:y + 4])] if cut]
        self.assertEqual(self.problems(cuts), {})

    def test_nothing_is_glued_to_what_follows(self):
        # a label drawn whole, then a value right against it: "Rafraîchissement (s)60"; not a word, then its
        # punctuation: "Aperçu : aucun, ton thème actuel"
        def glued(rec):
            return [(y, text, rec.lines[y][x:x + 3]) for y, text, x in rec.visible()
                    if text.strip() in self.texts.translated_set and len(text.strip()) > 3 and text[-1] not in " …"
                    and rec.screen.chars[y][x:x + 1] not in ([" "], [""], [], [","], ["."])]
        self.assertEqual(self.problems(glued), {})

    def test_the_footer_keeps_enter_and_esc(self):
        # and every answer of a question (quit without saving?): none of them may go
        editor = self.module.Editor
        questions = [editor.FOOTER[name][0] for name in ("prompt", "confirm", "quit", "theme-unsaved")]

        def missing(rec):
            if rec.footer is None:
                return ["no footer"]
            y, keys = rec.footer
            return [f"{key} {label}" for key, label in keys if f"{key} {label}" not in rec.lines[y]
                    and (key in ("⏎", editor.ESC) or keys in questions)]
        self.assertEqual(self.problems(missing), {})

    def test_no_english(self):
        dates = self.module.LANGUAGES[self.code].dates
        days = re.compile(r"\b(Mon|Tue|Wed|Thu|Fri|Sat|Sun)\b")  # the system's locale is C here

        def leaks(rec):
            # not a command (ccbar usage) nor a file name (config.json), nor an id shown as a name (the preset
            # default): those are not translated
            text = re.sub(r"\bccbar [a-z]+", "", "\n".join(rec.lines))
            text = re.sub(r"(?<!\w)(" + "|".join(map(re.escape, NAMES)) + r")(?!\w)", "", text)
            found = english_strings(self.texts, text)
            return found + (days.findall(text) if dates else [])
        self.assertEqual(self.problems(leaks), {})
        if dates:  # the usage view's days in this language: Wednesday 2 December
            self.assertIn(f"{dates['a'][2]} 02/12", "\n".join(self.screens["usage 110×32"].lines))


for _code in CODES:
    _name = "Scenes" + ccbar.LANGUAGES[_code].__name__  # ScenesFrench
    globals()[_name] = type(_name, (Scenes, unittest.TestCase), {"code": _code, "__qualname__": _name})
del _code, _name


def unaccented(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def typed_kinds(module):
    """{kind: ({English name: shown name}, the function that reads a typed name)}: what you can type by name."""
    styles = {n: module.style_label(n) for n in module.STYLES}
    return {"color": ({n: module.color_label(n) for n in module.COLOR_NAMES}, module.typed_color),
            # no prompt takes a style (←→ and ⏎ step through them): typed_name() as one would
            "style": (styles, lambda text: module.typed_name(text, styles)),
            "theme": ({n: module.theme_label(n) for n in module.THEMES}, module.typed_theme)}


# A shown name of a language that is the English name of another value, per language and kind: English wins there.
# None so far; a new translation that makes one fails test_collisions until it is listed here (or renamed).
COLLISIONS = {code: {} for code in CODES}


class TypedNames(unittest.TestCase):
    """A color, a style or the theme none typed as the UI shows it (rouge, atténué, aucun: in any case, with or
    without accents or spaces), or in English: ccbar keeps the English name."""

    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        for module in COPIES.values():
            stack.enter_context(isolated(module))  # no theme of yours named aucun

    def test_shown_names(self):
        for code, module in COPIES.items():
            for kind, (labels, typed) in typed_kinds(module).items():
                for name, shown in labels.items():
                    folded = module.folded(shown)
                    for text in (shown, shown.upper(), f" {shown.title()} ", unaccented(shown), folded, name,
                                 name.upper()):
                        with self.subTest(code=code, kind=kind, text=text):
                            self.assertEqual(typed(text), name)
        self.assertEqual(fr.typed_color("Gris fonce"), "darkgray")
        self.assertEqual(COPIES["de"].typed_color("weiss"), "white")
        self.assertEqual(fr.typed_color("abc"), "#abc")  # not a name: a hex color without its #
        self.assertEqual(fr.typed_color("#D97757"), "#d97757")
        for wrong in ("", "  ", "rougee", "#12", "bleu marine"):
            self.assertIsNone(fr.typed_color(wrong), wrong)
        self.assertEqual(fr.typed_theme("nord"), "nord")
        self.assertEqual(fr.typed_theme("nowhere"), "nowhere")  # as it is: the caller says it has no such theme

    def test_collisions(self):
        # a shown name that reads as the English name of another value (or as another shown name, or as a hex
        # color) would be ambiguous: English wins, then the name; the hex needs its #
        for code, module in COPIES.items():
            found = {}
            for kind, (labels, typed) in typed_kinds(module).items():
                english = {module.folded(n): n for n in labels}
                shown = {}
                for name, label in labels.items():
                    key = module.folded(label)
                    other = english.get(key, name)
                    if other != name:
                        found[(kind, label)] = other
                        self.assertEqual(typed(label), other)  # English wins
                    self.assertEqual(shown.setdefault(key, name), name, (code, kind, label))  # two values, one name
                    if kind == "color" and re.fullmatch(r"[0-9a-f]{3}|[0-9a-f]{6}", key):
                        found[(kind, label)] = "#" + key
            self.assertEqual(found, COLLISIONS[code], code)

    def test_in_the_editor(self):
        # the options' color prompt: the shown name or the English one, stored in English; the prompt shows the
        # current color by its shown name; a wrong one is told in the language
        for code, typed, stored in (("fr", "rouge", "red"), ("fr", "Gris fonce", "darkgray"), ("fr", "yellow", "yellow"),
                                    ("es", "Amarillo", "yellow"), ("de", "weiß", "white"), ("de", "ff8800", "#ff8800")):
            module = COPIES[code]
            rec = Recorder(module, [ENTER, ENTER, "\x15", *typed, ENTER, ENTER], False, 110, 32)
            with self.subTest(code=code, typed=typed):
                self.assertEqual(rec.editor.lines()[0]["left"][0]["color"], stored)
                prompt = module._("Color: a name or #rrggbb")
                self.assertIn(f"{prompt}› {module.color_label(stored)}", "\n".join(rec.lines))
        rec = Recorder(fr, [ENTER, ENTER, "\x15", *"bleuu", ENTER], False, 110, 32)
        self.assertIn("✗ " + fr._("not a color: {color}", color="bleuu"), "\n".join(rec.lines))
        self.assertNotEqual(fr._("not a color: {color}", color="x"), "not a color: x")


class Checks(unittest.TestCase):
    def test_the_checks_see_problems(self):
        # the English screens show English strings, and a French string cut short is found
        texts = Texts("fr")
        rec = Recorder(ccbar, ["g"], False, 110, 32)
        self.assertIn("Yellow from", [s for s in texts.english if s in "\n".join(rec.lines)])
        self.assertEqual(texts.cut_in("Thème de coul"), ("Thème de coul", "Thème de couleurs"))
        self.assertEqual(texts.cut_in("Thème de", ["   ailleurs"]), ("Thème de", "Thème de couleurs"))
        self.assertIsNone(texts.cut_in("Thème de", ["   couleurs"]))  # wrapped: the rest is on the next row
        self.assertIsNone(texts.cut_in("Thème de couleurs"))
        self.assertIsNone(texts.cut_in("Thème de cou…"))

    def test_french_dates(self):
        self.assertIn("mer. 02/12", "\n".join(Recorder(fr, ["$"], False, 110, 32).lines))

    def test_german_nouns_and_yes(self):
        # German keeps its nouns' capital in a list of options, and j answers yes
        de = COPIES["de"]
        self.assertIn("Farbe, Stil, Präfix, Nur zeigen, wenn…", "\n".join(Recorder(de, ["a"], False, 80, 24).lines))
        self.assertIn("color, style, prefix", "\n".join(Recorder(ccbar, ["a"], False, 80, 24).lines))
        lines = Recorder(de, ["D", "j"], False, 80, 24).lines
        self.assertTrue(lines[3].startswith("  1▸ ▰▰▱▱▱"), lines[3])  # the first line, deleted

    def test_element_names(self):
        # the editor shows each element by its name and description in the language's table (Réflexion, Mode
        # rapide…): every one is an entry there, so a name left in English fails here as well as in test_i18n
        for code, module in COPIES.items():
            table = module.LANGUAGES[code].strings()
            for key, mod in ccbar.MODULES.items():
                for field in ("name", "desc"):
                    english = mod[field]
                    entry = next((k for k in ((english, "element"), english) if k in table), None)  # Text: a context
                    with self.subTest(code=code, element=key, field=field):
                        self.assertIsNotNone(entry, f"{english!r} is not in the {code} table")
                        self.assertEqual(module.MODULES[key][field], table[entry])

    def test_element_ids_stay(self):
        # the ids are in configs and presets: no language changes them, and a layout renders in every language
        cfg = {"lines": [{"left": [{"type": key} for key in ("model", "thinking", "fast", "agent", "version",
                                                                 "cache", "worktree", "pr")]}]}
        for code, module in COPIES.items():
            with self.subTest(code):
                self.assertEqual(list(module.MODULES), list(ccbar.MODULES))
                self.assertEqual([keys for _name, keys in module.CATEGORIES], [keys for _n, keys in ccbar.CATEGORIES])
                self.assertEqual(set(module.NEEDS), set(ccbar.NEEDS))
                self.assertEqual(set(module.METRICS), set(ccbar.METRICS))
                self.assertEqual(module.normalize_config(cfg)["lines"], ccbar.normalize_config(cfg)["lines"])

    def test_the_status_line_words(self):
        # the status line's own words are in the language, short (fitting a row depends on them): the tokens' in /
        # out, the effort, thinking, fast, the cache; @agent, v2.1…, ⎇ and PR are not words
        cfg = {"width": 200, "lines": [{"left": [{"type": key} for key in (
            "cache", "effort", "thinking", "fast", "agent", "version", "worktree", "pr", "tokens")]}]}
        words = {"en": ("cache warm", "high", "thinking", "fast", "in 152.3k out 9.9k"),
                 "fr": ("cache chaud", "élevé", "réflexion", "rapide", "ent. 152.3k sort. 9.9k"),
                 "es": ("caché caliente", "alto", "pensando", "rápido", "ent. 152.3k sal. 9.9k"),
                 "de": ("Cache warm", "hoch", "thinking", "fast", "ein 152.3k aus 9.9k")}  # German says Thinking
        for code, module in [("en", ccbar), *COPIES.items()]:
            with self.subTest(code), frozen_time():
                out = plain(module.render_text(module.sample_data(), module.normalize_config(cfg), "", sample=True))
                out = out.strip()
                for word in words[code]:
                    self.assertIn(f" {word} ", f" {out} ")
                for same in (" @", " v2.", "⎇ ", "PR #"):
                    self.assertIn(same, out)
                english = [w for w in words["en"] if f" {w} " in f" {out} "]
                self.assertEqual(english, [] if code in ("fr", "es") else ["thinking", "fast"] if code == "de"
                                 else list(words["en"]))
        for code, module in COPIES.items():  # each word about as wide as the English: at most 2 columns more
            for key in ["in {input} out {output}", *((w, "effort") for w in ("low", "medium", "high", "xhigh", "max")),
                        "thinking", "fast", "draft"]:
                english = (key[0] if isinstance(key, tuple) else key).split()
                shown = module.LANGUAGES[code].strings()[key].split()
                with self.subTest(code=code, key=key):
                    self.assertEqual(len(shown), len(english))
                    for en, word in zip(english, shown):
                        self.assertLessEqual(len(word), len(en) + (4 if en == "draft" else 2), word)

    def test_no_english_in_the_status_line(self):
        # every built-in preset and every element (with each effort level and review state) in each language: a
        # word of ccbar's own in English is a leftover. Not one: what the layout or the session gives (a rule's
        # title, a label, the model, the branch…), a word the language has too (in, max, Cache in German), or one
        # of ALLOWED: an abbreviation (api, ctx, min), a command (ccbar update), a name (PR)
        layouts = dict(ccbar.BUILTIN_PRESETS)
        layouts["every element"] = {"lines": [{"left": [dict(item, type=key)]} for key in ccbar.MODULES if key != "cmd"
                                              for item in ([{"period": p} for p in ccbar.PERIODS] if key == "spent"
                                                           else [{"show_name": True, "how": True, "forecast": True,
                                                                  "misses": True, "amount": True}])]}
        variants = [{"effort": {"level": level}, "pr": {"number": 7, "review_state": state}}
                    for level, state in zip(("low", "medium", "high", "xhigh", "max"),
                                            ("draft", "approved", "changes_requested", "pending", "draft"))]

        def shown(module, layout, extra):
            data = dict(module.sample_data(), **extra)
            cfg = module.normalize_config(dict(layout, width=250))
            return plain(module.render_text(data, cfg, "", sample=True))

        for code, module in COPIES.items():
            same = same_words(module.LANGUAGES[code].strings())
            for name, layout in layouts.items():
                given = [item.get(f) for line in layout["lines"] for zone in line.values() for item in zone
                         for f in ("label", "title", "text")] + ["main"]  # and the sample's branch
                given += [text for _status, text in ccbar.TRANSCRIPT_SAMPLE["todos"]]  # and its tasks: Claude's words
                data = dict(ccbar.sample_data(), effort=None, pr=None)  # ccbar words these two
                for extra in [{}] + variants:
                    with self.subTest(code=code, layout=name, data=extra), frozen_time():
                        left = leftovers(shown(ccbar, layout, extra), shown(module, layout, extra), same,
                                         given + [json.dumps(data)])
                        self.assertEqual(left, set())

    def test_colors_and_styles_in_the_language(self):
        # the editor shows a color, a style and the theme none in the language; the config keeps the English
        text = "\n".join(Recorder(fr, [ENTER], False, 110, 32).lines)
        for shown in ("■ défaut", "■ rouge", "■ jaune", "Couleur    cyan", "normal  atténué  gras"):
            self.assertIn(shown, text)
        settings = "\n".join(Recorder(COPIES["de"], ["g"], False, 110, 32).lines)
        for shown in ("Theme           keins", "Trennerfarbe    Standard", "Trennerstil     blass"):
            self.assertIn(shown, settings)
        self.assertEqual((fr.color_label("yellow"), fr.color_label("#d97757"), fr.color_label("claude")),
                         ("jaune", "#d97757", "claude"))
        self.assertEqual(fr.DEFAULT_CONFIG["theme"], "none")  # nothing stored changes
        self.assertEqual(fr.normalize_config({"lines": [{"left": [{"type": "cost", "color": "yellow"}]}]})
                         ["lines"][0]["left"][0]["color"], "yellow")

    def test_the_welcome_leaves_no_word_alone(self):
        # a wrapped paragraph of the welcome screen (its notes, the install step's explanation) never ends with a
        # line of one short word, in any language, at any size: "später mit" / "i." becomes "oder" / "später mit i."
        for code, module in [("en", ccbar), *COPIES.items()]:
            wrapped = []
            wrap = module.wrap_words

            def recording(words, width):
                lines = wrap(words, width)
                wrapped.append((words, width, lines))
                return lines

            with mock.patch.object(module, "wrap_words", recording):
                for name, (keys, welcome, *own) in SCENES.items():
                    if name.startswith("welcome"):
                        for cols, rows in SIZES:
                            Recorder(module, keys, welcome, cols, rows, *own)
            self.assertTrue(wrapped, code)
            alone = [(words, width, lines) for words, width, lines in wrapped
                     if len(lines) > 1 and len(lines[-1].split()) == 1 and len(lines[-1]) <= 3]
            self.assertEqual(alone, [], code)

    def test_wrapping(self):
        wrap = ccbar.wrap_words
        self.assertEqual(wrap("Jetzt in Claude Code zeigen, oder später mit i.", 45),
                         ["Jetzt in Claude Code zeigen, oder", "später mit i."])  # balanced, i. kept with mit
        self.assertEqual(wrap("Muéstralo en Claude Code ahora, o más tarde con i.", 45),
                         ["Muéstralo en Claude Code ahora, o más", "tarde con i."])
        self.assertEqual(wrap("ab cd : ef", 5), ["ab", "cd :", "ef"])  # a French : never starts a line
        self.assertEqual(wrap("un\u00a0deux trois", 8), ["un\u00a0deux", "trois"])  # a no-break space holds
        self.assertEqual(wrap("a long enough first line, then one", 30), ["a long enough first line,", "then one"])
        self.assertEqual(wrap("a long enough first line, then a longer one", 30),
                         ["a long enough first line, then", "a longer one"])  # not short: as it was
        self.assertEqual(wrap(["Model,", "Effort,", "Git branch,", "PR"], 20), ["Model, Effort,", "Git branch, PR"])
        self.assertEqual(wrap("", 10), [])

    def test_the_yes_key_of_each_language(self):
        # a question says (y/n), (o/n), (s/n)…: the key it names answers yes
        for code, module in [("en", ccbar), *COPIES.items()]:
            yes = module._("y")
            self.assertIn(f"({yes}/n)", module._(" (y/n)"), code)
            for key, answer in ((yes, True), (yes.upper(), True), ("n", False)):
                editor = mock.MagicMock()
                editor.key.return_value = key
                self.assertIs(module.Editor.confirm(editor, "?"), answer, (code, key))


if __name__ == "__main__":
    unittest.main()
