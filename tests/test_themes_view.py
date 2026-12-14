"""The Themes view (t): the built-in themes, yours and the gallery's with their colors, the highlighted one on the
canvas and its palette in a pane; ⏎ applies it, n makes a theme of yours from it, d deletes one of yours."""
import json
import os
import unittest
from unittest import mock

from .fake_curses import ENTER, ESC, K, click, wheel
from .helpers import ROOT, ccbar
from .test_editor import EditorTest, find
from .test_theme_import import LIGHT, kitty

DOWN, UP = K.KEY_DOWN, K.KEY_UP
EMBER = os.path.join(ROOT, "presets", "themes", "ember.json")


def gallery_get(url, *a, **kw):
    """http_get for the theme gallery: its themes from this checkout."""
    if url == f"{ccbar.GALLERY_THEMES}/index.json":
        return json.dumps([{"name": "ember", "description": "Warm shades on a dark background", "author": "someone"}])
    with open(os.path.join(ROOT, "presets", "themes", url.rsplit("/", 1)[1]), encoding="utf-8") as f:
        return f.read()


class View(EditorTest):
    def setUp(self):
        super().setUp()
        self.write_config({"lines": [ccbar.make_line([{"type": "model"}, {"type": "cost"}])]})
        get = mock.patch.object(ccbar, "http_get", side_effect=gallery_get)
        self.get = get.start()
        self.addCleanup(get.stop)

    def mine(self, name="dusk", base="nord", colors=None):
        ccbar.write_theme(name, base, colors or {"claude": "#c98fd8"})

    def footer(self, scr):
        return scr.text().splitlines()[-1]

    def tab(self, scr):
        return scr.highlighted(header=True)[0]

    def row(self, scr, name, width=50, last=False):
        """The list's row of a theme (the last one: a gallery theme that is also yours)."""
        rows = [line[:width] for line in scr.text().splitlines() if line[:width].strip().lstrip("❯ ").startswith(name + " ")]
        return rows[-1 if last else 0]

    # rows: none, catppuccin, nord, dracula, gruvbox, light, then yours, then the gallery
    def to(self, n):
        return ["t"] + [DOWN] * n

    def gallery(self):
        """t, then down to the row of the gallery and ⏎: it is downloaded."""
        return self.to(len(ccbar.THEMES) + len(ccbar.custom_themes())) + [ENTER]


class List(View):
    def test_groups_and_colors(self):
        _ed, scr = self.run_editor("t")
        text = scr.text()
        for expected in ("── Themes ──", "Built-in", "Yours", "Gallery", "none yet: n makes one from a theme",
                         "↓ gallery: themes made by others"):
            self.assertIn(expected, text)
        for name in ccbar.THEMES:
            self.assertIn("██" * 7, self.row(scr, name))  # its colors
        self.assertTrue(self.row(scr, "none").rstrip().endswith("current"))
        self.mine()
        _ed, scr = self.run_editor("t")
        self.assertNotIn("none yet", scr.text())
        lines = scr.text().splitlines()
        yours = next(i for i, line in enumerate(lines) if line[:50].strip() == "Yours")
        self.assertIn("dusk", lines[yours + 1])
        self.assertIn("██" * 7, lines[yours + 1])

    def test_your_theme_is_current(self):
        self.mine()
        self.write_config({"theme": "dusk", "lines": [ccbar.make_line([{"type": "model"}])]})
        _ed, scr = self.run_editor("t")
        self.assertIn("dusk", scr.highlighted())  # highlighted where it is, among yours
        self.assertTrue(self.row(scr, "dusk").rstrip().endswith("current"))
        self.assertFalse(self.row(scr, "none").rstrip().endswith("current"))

    def test_banner_and_details(self):
        _ed, scr = self.run_editor("t")
        self.assertIn("Previewing none, your current theme", scr.text())
        self.assertIn("none: your terminal's own colors", scr.text())
        self.assertIn("⏎ keep it (it is your theme)", scr.text())
        _ed, scr = self.run_editor(*self.to(3))
        text = scr.text()
        self.assertIn("Previewing dracula on your layout — nothing changes until you apply it", text)
        self.assertIn("── dracula · built-in ──", text)
        for color, hexa in ccbar.THEMES["dracula"].items():
            if color in ("claude", "red", "green", "yellow", "blue", "magenta", "cyan", "gray"):
                self.assertIn(f"■ {color:<9}{hexa.lower()}", text)
        for expected in ("Palette", "19 named colors; your elements keep theirs", "⏎ apply it (one step to undo)",
                         "n a new theme of yours, starting from this one", "/ search · d delete (yours only)"):
            self.assertIn(expected, text)
        self.assertEqual(self.footer(scr).split("   ")[:3], [" ↑↓ preview", "⏎ apply", "n new from this"])

    def test_a_theme_of_yours(self):
        self.mine()
        _ed, scr = self.run_editor(*self.to(6))
        text = scr.text()
        self.assertIn("── dusk · yours ──", text)
        self.assertIn("■ claude   #c98fd8", text)
        self.assertIn("dusk.json", text)  # its file, to edit it
        self.assertIn("/ search · d delete it", text)
        self.assertIn("d delete", self.footer(scr))

    def test_apply_one_of_yours_and_undo(self):
        self.mine()
        ed, scr = self.run_editor(*self.to(6), ENTER)
        self.assertEqual(ed.cfg["theme"], "dusk")
        self.assertEqual(self.tab(scr), "Layout")
        self.assertIn("theme dusk · s to save · u to undo", scr.text())
        ed, _scr = self.run_editor(*self.to(6), ENTER, "u")
        self.assertEqual(ed.cfg.get("theme", "none"), "none")
        ed, scr = self.run_editor("t", ENTER)  # the current one: nothing to undo
        self.assertIn("already yours", scr.text())
        self.assertEqual(ed.history, [])


class NewAndDelete(View):
    def test_new_from_a_built_in_theme(self):
        _ed, scr = self.run_editor(*self.to(3), "n")
        self.assertIn("A new theme of yours, from dracula, named:› my-dracula", scr.text())
        ed, scr = self.run_editor(*self.to(3), "n", "\x15", *"night", ENTER)
        self.assertEqual(ccbar.custom_themes(), ["night"])
        palette, problems = ccbar.read_theme("night")
        self.assertEqual(problems, [])
        self.assertEqual(palette, ccbar.THEMES["dracula"])  # as ccbar theme new night dracula makes it
        with open(ccbar.theme_path("night"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["base"], "dracula")
        self.assertIn("night", scr.highlighted())  # the new one, highlighted
        self.assertIn("theme 'night' made from dracula", scr.text())
        self.assertEqual(ed.cfg.get("theme", "none"), "none")  # made, not applied
        self.assertEqual(ed.view, "layout")

    def test_new_from_none_writes_the_usual_shades(self):
        self.run_editor("t", "n", ENTER)
        palette = ccbar.read_theme("my-none")[0]
        self.assertEqual(palette["claude"], ccbar.xterm_hex(173))
        self.assertEqual(len(palette), len(ccbar.THEMEABLE))

    def test_refused_names(self):
        _ed, scr = self.run_editor("t", "n", "\x15", *"nord", ENTER)
        self.assertIn("built-in theme", scr.text())
        _ed, scr = self.run_editor("t", "n", "\x15", *"a/b", ENTER)
        self.assertEqual(ccbar.custom_themes(), [])
        _ed, scr = self.run_editor("t", "n", ESC)
        self.assertEqual(ccbar.custom_themes(), [])
        self.mine("taken", colors={"claude": "#123456"})
        self.run_editor(*self.to(2), "n", "\x15", *"taken", ENTER, "n")  # replace it? no
        self.assertEqual(ccbar.read_theme("taken")[0]["claude"], "#123456")
        self.run_editor(*self.to(2), "n", "\x15", *"taken", ENTER, "y")
        self.assertEqual(ccbar.read_theme("taken")[0], ccbar.THEMES["nord"])

    def test_delete_yours(self):
        self.mine()
        _ed, scr = self.run_editor(*self.to(6), "d")
        self.assertIn("Delete theme 'dusk'? (y/n)", scr.text())
        self.run_editor(*self.to(6), "d", "n")
        self.assertEqual(ccbar.custom_themes(), ["dusk"])
        _ed, scr = self.run_editor(*self.to(6), "d", "y")
        self.assertEqual(ccbar.custom_themes(), [])
        self.assertIn("theme 'dusk' deleted", scr.text())
        self.assertIn("none yet", scr.text())

    def test_delete_the_one_in_use(self):
        self.mine()
        self.write_config({"theme": "dusk", "lines": [ccbar.make_line([{"type": "model"}])]})
        _ed, scr = self.run_editor("t", "d", "y")
        self.assertIn("your layout still names it", scr.text())

    def test_only_yours_are_deleted(self):
        _ed, scr = self.run_editor(*self.to(2), "d")
        self.assertIn("d deletes your own themes only", scr.text())
        self.assertNotIn("d delete", self.footer(scr))


class Import(View):
    """i: a theme of yours from a terminal's color scheme, as ccbar theme import does."""

    def scheme(self, name="paper.conf", text=None):
        path = os.path.join(ccbar.CONF_DIR, name)
        os.makedirs(ccbar.CONF_DIR, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(kitty(LIGHT, "Paper Day") if text is None else text)
        return path

    def test_import(self):
        path = self.scheme()
        _ed, scr = self.run_editor("t", "i")
        self.assertIn("Import a scheme, file:›", scr.text())
        _ed, scr = self.run_editor("t", "i", *path, ENTER)
        self.assertIn("Name of the theme:› paper-day", scr.text())  # the scheme's own name
        ed, scr = self.run_editor("t", "i", *path, ENTER, ENTER)
        self.assertEqual(ccbar.custom_themes(), ["paper-day"])
        palette, problems = ccbar.read_theme("paper-day")
        self.assertEqual(problems, [])
        self.assertEqual(palette, ccbar.scheme_theme(LIGHT)[1])
        self.assertIn("theme 'paper-day' imported · ⏎ applies it · 2 colors made easier to read", scr.text())
        self.assertIn("paper-day", scr.highlighted())  # the new one, highlighted
        self.assertEqual(ed.cfg.get("theme", "none"), "none")  # made, not applied
        self.run_editor("t", "i", *path, ENTER, ENTER, "n")  # replace it? no
        self.run_editor("t", "i", *path, ENTER, "\x15", *"other", ENTER)
        self.assertEqual(ccbar.custom_themes(), ["other", "paper-day"])

    def test_refused(self):
        _ed, scr = self.run_editor("t", "i", *os.path.join(ccbar.CONF_DIR, "nope.conf"), ENTER)
        self.assertIn("✗ cannot read", scr.text())
        _ed, scr = self.run_editor("t", "i", *self.scheme("notes.txt", "hello\n"), ENTER)
        self.assertIn("✗ notes.txt: cannot tell which terminal it is for", scr.text())
        _ed, scr = self.run_editor("t", "i", *self.scheme(), ENTER, "\x15", *"nord", ENTER)
        self.assertIn("built-in theme", scr.text())
        self.run_editor("t", "i", ESC)
        self.run_editor("t", "i", *self.scheme(), ENTER, ESC)
        self.assertEqual(ccbar.custom_themes(), [])


class Gallery(View):
    def test_download_preview_and_install(self):
        _ed, scr = self.run_editor(*self.to(6))
        self.assertIn("Your layout — ⏎ downloads the gallery: themes made by others", scr.text())
        self.assertIn("⏎ download the gallery", self.footer(scr))
        self.get.assert_not_called()  # on demand only
        ed, scr = self.run_editor(*self.gallery())
        text = scr.text()
        self.assertIn("ember", scr.highlighted())
        self.assertIn("██" * 7, self.row(scr, "ember"))
        for expected in ("Previewing ember on your layout", "── ember · from the gallery ──",
                         "Warm shades on a dark background", "by someone", "■ claude   #f08a4b",
                         "⏎ install it, then apply it (one step to undo)"):
            self.assertIn(expected, text)
        self.assertIn("⏎ install and apply", self.footer(scr))
        self.assertEqual(ccbar.custom_themes(), [])  # not installed by looking
        self.assertEqual(ed.cfg.get("theme", "none"), "none")
        ed, scr = self.run_editor(*self.gallery(), ENTER)
        self.assertEqual(ccbar.custom_themes(), ["ember"])
        with open(EMBER, encoding="utf-8") as f:
            self.assertEqual(ccbar.read_theme("ember")[0], ccbar.check_theme(json.load(f))[0])
        self.assertEqual(ed.cfg["theme"], "ember")
        self.assertIn("theme ember", scr.text())

    def test_installed_already(self):
        with open(EMBER, encoding="utf-8") as f:
            data = json.load(f)
        ccbar.write_theme("ember", data["base"], data["colors"])
        _ed, scr = self.run_editor(*self.gallery(), DOWN)
        self.assertTrue(self.row(scr, "ember", last=True).rstrip().endswith("also yours"))
        ed, _scr = self.run_editor(*self.gallery(), DOWN, ENTER)  # the same: no question
        self.assertEqual(ed.cfg["theme"], "ember")
        ccbar.write_theme("ember", "none", {"claude": "#000000"})  # yours changed: asked first
        _ed, scr = self.run_editor(*self.gallery(), DOWN, ENTER)
        self.assertIn("Replace your theme 'ember' with the gallery's?", scr.text())
        ed, _scr = self.run_editor(*self.gallery(), DOWN, ENTER, "n")
        self.assertEqual(ccbar.read_theme("ember")[0]["claude"], "#000000")

    def test_new_from_a_gallery_theme(self):
        self.run_editor(*self.gallery(), "n", ENTER)
        with open(EMBER, encoding="utf-8") as f:
            colors = json.load(f)["colors"]
        self.assertEqual(ccbar.read_theme("my-ember")[0]["claude"], colors["claude"])

    def test_cannot_download(self):
        self.get.side_effect = ValueError("cannot download it: offline")
        _ed, scr = self.run_editor(*self.gallery())
        self.assertIn("✗ gallery: cannot download it: offline", scr.text())
        self.assertIn("⏎ try again", scr.text())
        self.get.side_effect = gallery_get
        _ed, scr = self.run_editor(*self.gallery(), ENTER)
        self.assertIn("ember", scr.text())


class Search(View):
    def test_search_finds_yours_and_the_gallery(self):
        self.mine()
        _ed, scr = self.run_editor("t", "/", *"dus")
        self.assertEqual([h for h in scr.highlighted() if "dusk" in h], ["dusk"])
        self.assertNotIn("nord ", scr.text())
        self.assertNotIn("none yet", scr.text())  # a search lists what matches only


class Mouse(View):
    def test_rows_actions_and_tabs(self):
        _ed, scr = self.run_editor("t")
        x, y = find(scr, "dracula")
        ed, scr = self.run_editor("t", click(x, y))  # previews it
        self.assertIn("── dracula · built-in", scr.text())
        self.assertEqual(ed.cfg.get("theme", "none"), "none")
        ed, scr = self.run_editor("t", click(x, y, double=True))  # applies it
        self.assertEqual(ed.cfg["theme"], "dracula")
        ed, scr = self.run_editor("t", wheel(), wheel())
        self.assertIn("── nord · built-in", scr.text())
        _ed, scr = self.run_editor("t", DOWN)
        nx, ny = find(scr, "n a new theme")
        _ed, scr = self.run_editor("t", DOWN, click(nx, ny))  # an action under the details
        self.assertIn("named:› my-catppuccin", scr.text())
        x, y = find(scr, "Usage")
        _ed, scr = self.run_editor("t", click(x + 1, y))
        self.assertEqual(self.tab(scr), "Usage")


class Narrow(View):
    def test_80_columns(self):
        _ed, scr = self.run_editor("t", rows=24, cols=80)
        self.assertTrue(self.row(scr, "none", width=42).rstrip().endswith("current"))
        self.assertIn("── none · built-in", scr.text())
        self.assertIn("esc back", self.footer(scr))

    def test_no_room_for_the_details(self):
        _ed, scr = self.run_editor("t", DOWN, rows=24, cols=70)
        self.assertNotIn("· built-in", scr.text())
        self.assertIn("catppuccin", scr.highlighted())

    def test_tiny(self):
        for keys in (["t"], self.to(7), ["t", "/", "x"]):
            self.run_editor(*keys, rows=16, cols=60)
            self.run_editor(*keys, rows=10, cols=40)


if __name__ == "__main__":
    unittest.main()
