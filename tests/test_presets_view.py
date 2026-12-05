"""The Presets view (o): the canvas previews the highlighted preset, the list is grouped, a pane tells what it is;
and / searches the presets and the themes."""
import json
import os
from unittest import mock

from .fake_curses import ENTER, ESC, K, click
from .helpers import NOW, ccbar
from .test_editor import EditorTest, find

TAB, BTAB, DOWN, UP = "\t", K.KEY_BTAB, K.KEY_DOWN, K.KEY_UP


class View(EditorTest):
    ZEN = {"lines": [{"left": [{"type": "model"}, {"type": "clock"}]}]}
    RISKY = {"lines": [{"left": [{"type": "model"}, {"type": "cmd", "command": "rm -rf ~/nope"}]}]}
    FETCH = (DOWN,) * 5  # from "+ save…": default, framed, minimal, sections, then the row that downloads the gallery

    def setUp(self):
        super().setUp()
        from .test_gallery import serve
        self.write_config({"lines": [ccbar.make_line([{"type": "model"}])]})
        self.pages = {
            f"{ccbar.GALLERY}/index.json": json.dumps([
                {"name": "zen", "description": "One quiet line", "author": "someone"},
                {"name": "risky", "description": "Runs a command"},
                {"name": "gone", "description": "Listed, but its file is missing"}]),
            f"{ccbar.GALLERY}/zen.json": json.dumps(self.ZEN),
            f"{ccbar.GALLERY}/risky.json": json.dumps(self.RISKY),
        }
        cm = serve(self.pages)
        self.http = cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)
        cm = mock.patch.object(ccbar.subprocess, "run", side_effect=AssertionError("ran a command"))
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)

    def lines(self, scr):
        return scr.text().splitlines()

    def view(self, scr):
        """The view on screen: its tab is highlighted (the editor's own state is reset when the keys run out)."""
        return scr.highlighted(header=True)[0]

    def details(self, scr):
        """The right pane, from its title down."""
        _x, y = find(scr, "── Presets")
        x = self.lines(scr)[y].index("  ──") + 2
        return "\n".join(line[x:].rstrip() for line in self.lines(scr)[y:-3])

    def flat(self, text):
        """Text with its lines joined and spaces squeezed: what a wrapped pane says."""
        return " ".join(text.split())

    def listed(self, scr):
        """The left pane, from its title down."""
        _x, y = find(scr, "── Presets")
        return "\n".join(line[:50].rstrip() for line in self.lines(scr)[y:-3])


class Layout(View):
    def test_a_view_with_its_tab(self):
        _ed, scr = self.run_editor("o")
        self.assertEqual(self.view(scr), "Presets")
        self.assertNotIn("· line 1 · left zone", scr.text())
        listed = self.listed(scr)
        for expected in ("Yours", "+ save the current layout as…", "Built-in", "default", "sections", "Gallery",
                         "↓ gallery: presets made by others"):
            self.assertIn(expected, listed)
        self.assertLess(listed.index("Yours"), listed.index("Built-in"))
        self.assertLess(listed.index("Built-in"), listed.index("Gallery"))
        footer = self.lines(scr)[-1]
        self.assertTrue(footer.endswith("tab views   ? all keys"))

    def test_banner_and_preview(self):
        _ed, scr = self.run_editor("o")  # no preset is current: your layout, on the row that saves it
        self.assertIn("Your layout as it is now — ⏎ saves it as one of your presets", self.lines(scr)[2])
        self.assertEqual(scr.highlighted(), ["+ save the current layout as…"])
        _ed, scr = self.run_editor("o", DOWN, DOWN)
        self.assertIn("Previewing framed with your session — nothing changes until you load it", self.lines(scr)[2])
        self.assertIn("╭─", scr.text())
        self.assertEqual(scr.highlighted(), ["framed"])

    def test_the_current_preset(self):
        ed, _scr = self.run_editor("o", DOWN, DOWN, DOWN, ENTER)  # minimal loaded
        self.assertEqual(ed.cfg["preset"], "minimal")
        self.run_editor("o", DOWN, DOWN, DOWN, ENTER, "s")
        _ed, scr = self.run_editor("o")  # minimal is highlighted first
        self.assertEqual(scr.highlighted(), ["minimal"])
        self.assertIn("Previewing minimal, your current layout", self.lines(scr)[2])
        self.assertIn("minimal     current", self.listed(scr))
        self.assertIn("Your current layout", self.details(scr))
        _ed, scr = self.run_editor("y", "o")  # changed since
        self.assertIn("— as saved, without your unsaved changes", self.lines(scr)[2])
        self.assertIn("minimal     current · unsaved changes", self.listed(scr))
        self.assertIn("Your current layout, with unsaved changes", self.details(scr))

    def test_yours_with_when_they_were_saved(self):
        ccbar.write_preset("work", ccbar.DEFAULT_CONFIG)
        os.utime(ccbar.preset_path("work"), (NOW - 3 * 3600, NOW - 3 * 3600))
        _ed, scr = self.run_editor("o", UP)
        self.assertIn("work        saved 3 h ago", self.listed(scr))
        details = self.details(scr)
        self.assertIn("── work · yours", details)
        self.assertIn("Saved 3 h ago", details)
        self.assertIn("⏎ load it (your layout goes to autosave)", details)
        self.assertIn("d delete it", details)

    def test_details_of_a_built_in_preset(self):
        _ed, scr = self.run_editor("o", DOWN, DOWN, DOWN)  # minimal
        details = self.details(scr)
        self.assertIn("── minimal · built-in", details)
        self.assertIn(ccbar.PRESET_DESCRIPTIONS["minimal"], " ".join(details.split()))
        self.assertIn("Lines       1", details)
        self.assertIn("Elements Model, Folder, Git branch, Context, 5h quota, Cost", self.flat(details))
        self.assertIn("Commands    none", details)
        self.assertIn("Theme       keeps yours (none)", details)
        self.assertIn("⏎ load it (your layout goes to autosave)", details)
        self.assertIn("s keep a copy as one of your presets", details)
        self.assertNotIn("d delete", details)

    def test_every_built_in_preset_has_a_description(self):
        self.assertEqual(set(ccbar.PRESET_DESCRIPTIONS), set(ccbar.BUILTIN_PRESETS))

    def test_long_lists_of_elements_are_wrapped(self):
        _ed, scr = self.run_editor("o", DOWN, DOWN)  # framed: 13 elements
        details = self.details(scr).splitlines()
        row = next(i for i, line in enumerate(details) if line.startswith("  Elements"))
        self.assertTrue(details[row + 1].startswith(" " * 14 + "Tokens in/out"))
        self.assertTrue(all(len(line) <= 57 for line in details))

    def test_narrow_terminals_hide_the_details(self):
        _ed, scr = self.run_editor("o", DOWN, DOWN, DOWN, cols=70)
        self.assertNotIn("Elements", scr.text())
        self.assertIn("minimal     One calm line", scr.text())  # the description follows the name instead
        _ed, scr = self.run_editor("o", DOWN, DOWN, DOWN, rows=24, cols=80)
        self.assertIn("── minimal · built-in", scr.text())
        self.assertIn("⏎ load it (your layout goes to", scr.text())

    def test_cut_text_ends_with_an_ellipsis(self):
        # when rows or columns run short, a cut text says so instead of stopping mid-sentence
        ccbar.write_preset("work", ccbar.DEFAULT_CONFIG)
        self.write_config(dict(ccbar.read_preset("work"), preset="work"))
        _ed, scr = self.run_editor("o", DOWN, DOWN, DOWN, rows=24, cols=80)  # framed
        lines = scr.text().splitlines()
        self.assertIn("work        current · saved just…", scr.text())
        load = next(line for line in lines if "⏎ load it" in line)
        self.assertTrue(load.endswith("…"), load)  # its second row did not fit: the first one ends with …
        self.assertFalse([line for line in lines if line.rstrip().endswith("goes to")])
        for rows in range(18, 33):  # framed's 13 elements take 3 rows: the … is on the last one kept
            with self.subTest(rows=rows):
                _ed, scr = self.run_editor("o", DOWN, DOWN, rows=rows, cols=110)
                details = self.details(scr).splitlines()
                for i, line in enumerate(details[:-1]):
                    if line.endswith("…"):
                        self.assertFalse(details[i + 1].startswith(" " * 14) and details[i + 1].strip(), details)
        _ed, scr = self.run_editor("o", DOWN, DOWN, DOWN, rows=32, cols=110)  # room: whole
        self.assertIn("⏎ load it (your layout goes to autosave)", scr.text())
        self.assertIn("work        current · saved just now", scr.text())

    def test_tiny_terminals(self):
        for rows, cols in ((24, 80), (16, 60), (10, 40)):
            with self.subTest(size=(rows, cols)):
                self.run_editor("o", *self.FETCH, ENTER, DOWN, DOWN, "/", "z", rows=rows, cols=cols)  # no crash
                self.run_editor("o", DOWN, DOWN, "s", rows=rows, cols=cols)

    def test_the_list_scrolls(self):
        for n in range(8):
            ccbar.write_preset(f"mine-{n}", ccbar.DEFAULT_CONFIG)
        _ed, scr = self.run_editor("o", *[DOWN] * 13, ENTER, DOWN, rows=24, cols=80)  # the gallery's 2nd
        self.assertEqual(scr.highlighted(), ["risky"])
        self.assertNotIn("mine-0", scr.text())
        self.assertIn("Gallery", scr.text())  # the title of the group stays
        _ed, scr = self.run_editor("o", *[DOWN] * 13, ENTER, DOWN, *[UP] * 20, rows=24, cols=80)
        self.assertIn("Yours", scr.text())
        self.assertEqual(scr.highlighted(), ["mine-0"])


class Actions(View):
    def test_load_keeps_your_layout_in_autosave(self):
        ed, scr = self.run_editor("o", DOWN, DOWN, ENTER)
        self.assertEqual((self.view(scr), ed.cfg["preset"]), ("Layout", "framed"))
        self.assertIn("preset 'framed' loaded · s to keep it · u to undo", scr.text())
        self.assertEqual(ccbar.read_preset("autosave")["lines"][0]["left"], [{"type": "model"}])
        ed, _scr = self.run_editor("o", DOWN, DOWN, ENTER, "u")
        self.assertEqual([i["type"] for i in ed.lines()[0]["left"]], ["model"])

    def test_keep_a_copy_of_a_built_in_preset(self):
        _ed, scr = self.run_editor("o", DOWN, DOWN, "s")
        self.assertIn("Keep a copy of 'framed' as:› my-framed", scr.text())
        ed, scr = self.run_editor("o", DOWN, DOWN, "s", ENTER)
        self.assertIn("my-framed", ccbar.saved_presets())
        self.assertEqual(ccbar.read_preset("my-framed")["lines"], ccbar.layout_of(
            ccbar.normalize_config(ccbar.read_preset("framed")))["lines"])
        self.assertIn("kept as your preset 'my-framed'", scr.text())
        self.assertEqual(scr.highlighted(), ["my-framed"])  # under Yours now
        self.assertEqual(self.view(scr), "Presets")  # nothing loaded
        self.assertNotIn("preset", ed.cfg)

    def test_keep_with_a_bad_name_or_an_existing_one(self):
        _ed, scr = self.run_editor("o", DOWN, DOWN, "s", "\x15", "a", " ", "b", ENTER)
        self.assertIn("preset names use", scr.text())
        self.assertEqual(ccbar.saved_presets(), [])
        ccbar.write_preset("my-framed", ccbar.DEFAULT_CONFIG)
        _ed, scr = self.run_editor("o", DOWN, DOWN, "s", ENTER)  # yours come first now
        self.assertIn("Replace preset 'my-framed'?", scr.text())
        self.run_editor("o", DOWN, DOWN, "s", ENTER, "n")
        self.assertEqual(len(ccbar.read_preset("my-framed")["lines"]), 5)
        self.run_editor("o", DOWN, DOWN, "s", ENTER, "y")
        self.assertEqual(len(ccbar.read_preset("my-framed")["lines"]), 7)

    def test_keep_one_of_yours(self):
        ccbar.write_preset("work", ccbar.DEFAULT_CONFIG)
        _ed, scr = self.run_editor("o", UP, "s")
        self.assertIn("'work' is one of yours already", scr.text())

    def test_delete_yours_only(self):
        _ed, scr = self.run_editor("o", DOWN, "d")
        self.assertIn("d deletes your own presets only", scr.text())
        ccbar.write_preset("work", ccbar.DEFAULT_CONFIG)
        _ed, scr = self.run_editor("o", UP, "d")
        self.assertIn("Delete preset 'work'? (y/n)", scr.text())
        ed, scr = self.run_editor("o", UP, "d", "y")
        self.assertEqual(ccbar.saved_presets(), [])
        self.assertIn("preset 'work' deleted", scr.text())
        self.assertEqual(scr.highlighted(), ["+ save the current layout as…"])
        self.assertEqual(self.view(scr), "Presets")

    def test_save_the_current_layout(self):
        ed, scr = self.run_editor("o", ENTER, *"mine", ENTER)
        self.assertIn("mine", ccbar.saved_presets())
        self.assertEqual(self.saved()["preset"], "mine")
        self.assertEqual(self.view(scr), "Presets")  # still there, on the new preset
        self.assertEqual(scr.highlighted(), ["mine"])
        self.assertIn("mine        current", self.listed(scr))
        ed, _scr = self.run_editor("o", DOWN, "S", "\x15", *"other", ENTER)  # S does it from any row
        self.assertIn("other", ccbar.saved_presets())
        self.assertEqual(ed.cfg["preset"], "other")
        self.assertEqual([i["type"] for i in ed.lines()[0]["left"]], ["model"])  # yours, not the previewed one

    def test_esc_q_and_o_go_back(self):
        for key in (ESC, "q", "o"):
            with self.subTest(key):
                ed, scr = self.run_editor("o", DOWN, key)
                self.assertEqual(self.view(scr), "Layout")
                self.assertFalse(self.finished)
                self.assertIn("· line 1 · left zone", scr.text())
                self.assertEqual([i["type"] for i in ed.lines()[0]["left"]], ["model"])


class Gallery(View):
    def test_downloaded_on_demand(self):
        _ed, scr = self.run_editor("o", *self.FETCH)
        self.assertEqual(self.http.call_count, 0)
        self.assertIn("── Gallery · presets made by others", self.details(scr))
        self.assertIn("⏎ download the list", self.details(scr))
        self.assertIn("⏎ download the gallery", self.lines(scr)[-1])
        _ed, scr = self.run_editor("o", *self.FETCH, ENTER)
        listed = self.listed(scr)
        self.assertLess(listed.index("gone"), listed.index("risky"))  # by name
        self.assertLess(listed.index("risky"), listed.index("zen"))
        self.assertEqual(scr.highlighted(), ["gone"])

    def test_details_of_a_gallery_preset(self):
        _ed, scr = self.run_editor("o", *self.FETCH, ENTER, DOWN, DOWN)
        details = self.details(scr)
        self.assertIn("── zen · from the gallery", details)
        self.assertIn("One quiet line", details)
        self.assertIn("by someone", details)
        self.assertIn("Elements    Model, Clock", details)
        self.assertIn("s keep it as one of your presets", details)
        self.assertIn("Previewing zen with your session", self.lines(scr)[2])

    def test_commands_are_removed(self):
        _ed, scr = self.run_editor("o", *self.FETCH, ENTER, DOWN)
        self.assertIn("‹cmd›", scr.text())
        details = self.details(scr)
        self.assertIn("Commands 1, removed until you load it with ccbar load gallery/risky", self.flat(details))
        self.assertNotIn("⏎ load it", details)
        _ed, scr = self.run_editor("o", *self.FETCH, ENTER, DOWN, "s")
        self.assertIn("'risky' runs commands: ccbar load gallery/risky shows them first", scr.text())
        self.assertNotIn("risky", ccbar.saved_presets())

    def test_a_preset_that_cannot_be_downloaded(self):
        _ed, scr = self.run_editor("o", *self.FETCH, ENTER)
        self.assertIn("gone        ✗ cannot download", self.listed(scr))
        self.assertIn("✗ cannot download", self.lines(scr)[2])
        self.assertIn("⏎ try again", self.details(scr))
        calls = self.http.call_count
        self.run_editor("o", *self.FETCH, ENTER, ENTER)
        self.assertEqual(self.http.call_count, 2 * calls + 1)  # downloaded again

    def test_keep_without_loading(self):
        ed, scr = self.run_editor("o", *self.FETCH, ENTER, DOWN, DOWN, "s")
        self.assertIn("zen", ccbar.saved_presets())
        self.assertIn("'zen' is one of your presets now · ⏎ loads it", scr.text())
        self.assertIn("zen         also yours", self.listed(scr))
        self.assertEqual(self.view(scr), "Presets")
        self.assertNotIn("preset", ed.cfg)

    def test_load(self):
        ed, scr = self.run_editor("o", *self.FETCH, ENTER, DOWN, DOWN, ENTER)
        self.assertEqual(ed.cfg["preset"], "zen")
        self.assertIn("zen", ccbar.saved_presets())

    def test_offline(self):
        del self.pages[f"{ccbar.GALLERY}/index.json"]
        _ed, scr = self.run_editor("o", *self.FETCH, ENTER)
        self.assertIn("✗ gallery: cannot download", self.listed(scr))
        self.assertIn("✗ gallery: cannot download", self.lines(scr)[2])
        self.assertIn("⏎ try again", self.details(scr))


class Search(View):
    def test_filters_as_you_type(self):
        _ed, scr = self.run_editor("o", "/", "m", "i")
        self.assertIn("── Presets / mi▏", scr.text())
        listed = self.listed(scr)
        self.assertIn("minimal", listed)
        self.assertNotIn("default", listed)
        self.assertNotIn("Yours", listed)
        self.assertIn("↓ gallery", listed)  # the gallery may have more
        self.assertEqual(scr.highlighted(), ["minimal"])
        self.assertIn("Previewing minimal", self.lines(scr)[2])
        self.assertTrue(self.lines(scr)[-1].startswith(" type to filter   ↑↓ preview   ⏎ load"))

    def test_descriptions_and_the_gallery_match_too(self):
        _ed, scr = self.run_editor("o", *self.FETCH, ENTER, "/", *"quiet")
        self.assertEqual(scr.highlighted(), ["zen"])
        self.assertNotIn("risky", self.listed(scr))
        _ed, scr = self.run_editor("o", *self.FETCH, ENTER, "/", *"someone")  # the author
        self.assertEqual(scr.highlighted(), ["zen"])

    def test_keys_are_text_while_typing(self):
        _ed, scr = self.run_editor("o", "/", *"qtods?")
        self.assertEqual(self.view(scr), "Presets")
        self.assertIn("/ qtods?▏", scr.text())
        self.assertEqual(scr.highlighted(), ["↓ gallery: presets made by others"])  # it may have one

    def test_nothing_matches(self):
        _ed, scr = self.run_editor("o", *self.FETCH, ENTER, "/", *"xyz")
        self.assertIn("nothing matches 'xyz'", scr.text())
        self.assertIn("No preset matches: this is your layout", self.lines(scr)[2])
        self.assertIn("esc clear the search", self.details(scr))

    def test_esc_clears_then_closes(self):
        _ed, scr = self.run_editor("o", "/", "m", "i", ESC)
        self.assertIn("── Presets / ▏", scr.text())
        self.assertIn("default", self.listed(scr))
        self.assertEqual(scr.highlighted(), ["minimal"])  # still on it
        ed, scr = self.run_editor("o", "/", "m", "i", ESC, ESC)
        self.assertNotIn("/ ", self.lines(scr)[find(scr, "── Presets")[1]])
        self.assertTrue(self.lines(scr)[-1].startswith(" ↑↓ preview   ⏎ load"))
        self.assertEqual(self.view(scr), "Presets")
        ed, _scr = self.run_editor("o", "/", "m", "i", ESC, ESC, "s", ENTER)  # the keys work again: s keeps it
        self.assertIn("my-minimal", ccbar.saved_presets())

    def test_backspace(self):
        _ed, scr = self.run_editor("o", "/", "m", "i", "\x7f", "\x7f", *"sec")
        self.assertEqual(scr.highlighted(), ["sections"])
        _ed, scr = self.run_editor("o", "/", "\x7f")  # on an empty search: closes it
        self.assertNotIn("/ ▏", scr.text())

    def test_enter_loads(self):
        ed, scr = self.run_editor("o", "/", *"sect", ENTER)
        self.assertEqual(ed.cfg["preset"], "sections")
        self.assertEqual(self.view(scr), "Layout")


class ThemesSearch(View):
    def test_filters_the_themes(self):
        _ed, scr = self.run_editor("t", "/", "n", "o", "r")
        self.assertIn("/ nor▏", scr.text())
        self.assertEqual(scr.highlighted(), ["nord"])
        self.assertNotIn("dracula", scr.text())
        self.assertTrue(self.lines(scr)[-1].startswith(" type to filter   ↑↓ preview   ⏎ apply"))
        ed, _scr = self.run_editor("t", "/", "n", "o", "r", ENTER)
        self.assertEqual(ed.cfg["theme"], "nord")

    def test_esc_clears_then_closes(self):
        _ed, scr = self.run_editor("t", "/", "x", "y", "z")
        self.assertIn("── Themes / xyz▏", scr.text())
        self.assertNotIn("dracula", scr.text())  # only the row that downloads the gallery, whose themes may match
        _ed, scr = self.run_editor("t", "/", "x", "y", "z", ESC)
        self.assertIn("dracula", scr.text())
        self.assertIn("/ ▏", scr.text())
        ed, scr = self.run_editor("t", "/", "x", ESC, ESC)
        self.assertNotIn("/ ▏", scr.text())
        self.assertEqual(self.view(scr), "Themes")
        ed, scr = self.run_editor("t", "/", "x", ESC, ESC, ESC)
        self.assertEqual(self.view(scr), "Layout")
        self.assertEqual(ed.cfg.get("theme", "none"), "none")

    def test_letters_are_text(self):
        ed, scr = self.run_editor("t", "/", "q", "o", "k")
        self.assertEqual(self.view(scr), "Themes")
        self.assertIn("/ qok▏", scr.text())


class Views(View):
    def test_tab_and_the_view_keys(self):
        for keys, view in (([TAB], "Usage"), ([BTAB], "Themes"), (["t"], "Themes"), (["$"], "Usage"),
                           (["g"], "Settings"), (["/", "m", TAB], "Usage"), (["/", BTAB], "Themes")):
            with self.subTest(keys):
                ed, scr = self.run_editor("o", DOWN, *keys)
                self.assertEqual(self.view(scr), view)
                self.assertNotIn("preset", ed.cfg)  # the preview stayed a preview
        _ed, scr = self.run_editor(TAB, "/", "n", TAB)  # from the themes' search
        self.assertEqual(self.view(scr), "Presets")

    def test_click_a_tab(self):
        _ed, scr = self.run_editor("o")
        x, y = find(scr, "Usage")
        _ed, scr2 = self.run_editor("o", click(x + 1, y))
        self.assertEqual(self.view(scr2), "Usage")
        x, y = find(scr, "Layout")
        ed, scr = self.run_editor("o", click(x + 1, y))
        self.assertEqual(self.view(scr), "Layout")
        self.assertIn("· line 1 · left zone", scr.text())

    def test_the_key_list(self):
        ed, scr = self.run_editor("o", "?")
        self.assertIn("/  search a list", scr.text())
        self.assertIn("New in 2.0: tab switches views, t opens themes, / searches a list", scr.text())
        ed, scr = self.run_editor("o", "?", ESC)
        self.assertEqual(self.view(scr), "Presets")


class Mouse(View):
    def test_click_double_click_and_actions(self):
        _ed, scr = self.run_editor("o")
        x, y = find(scr, "minimal")
        _ed, scr = self.run_editor("o", click(x, y))
        self.assertEqual(scr.highlighted(), ["minimal"])
        x2, y2 = find(scr, "keep a copy as one of your presets")
        _ed, scr = self.run_editor("o", click(x, y), click(x2, y2))
        self.assertIn("Keep a copy of 'minimal' as:", scr.text())
        ed, scr = self.run_editor("o", click(x, y), click(*find(scr, "⏎ load it")))
        self.assertEqual(ed.cfg["preset"], "minimal")
        self.assertIn("preset 'minimal' loaded", scr.text())
        ed, _scr = self.run_editor("o", click(x, y + 1, double=True))  # autosave is listed now: a row lower
        self.assertEqual(ed.cfg["preset"], "minimal")

    def test_wheel(self):
        _ed, scr = self.run_editor("o", ("mouse", (0, 30, 15, 0, getattr(K, "BUTTON5_PRESSED", 0x200000))))
        self.assertEqual(scr.highlighted(), ["default"])
