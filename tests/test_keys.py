"""Keys a screen does not handle leave it as it is, on every screen: the views, the Layout screen, the dialogs with
their own loop (options in place, add, the key list) and the welcome steps. That includes Home, End and the other
keys a terminal sends as an escape sequence that curses does not decode: curses hands esc, then the characters."""
import contextlib
import unittest
from unittest import mock

from .fake_curses import ENTER, ESC, K, FakeScreen, OutOfKeys
from .helpers import ccbar
from .test_editor import EditorTest

DOWN, UP, HOME, END = K.KEY_DOWN, K.KEY_UP, K.KEY_HOME, K.KEY_END
# the screens, with the keys that open them and the tab the header highlights there
SCREENS = {
    "layout": ([], "Layout"), "options": ([ENTER], "Layout"), "add": (["a"], "Layout"), "keys": (["?"], "Layout"),
    "themes": (["t"], "Themes"), "themes search": (["t", "/"], "Themes"), "presets": (["o"], "Presets"),
    "presets search": (["o", "/"], "Presets"), "usage": (["$"], "Usage"), "settings": (["g"], "Settings"),
    "settings, this folder": (["g", *["\t"] * 5], "Settings"),  # the Layout of This folder, an action
    "theme colors": (["t", *[DOWN] * len(ccbar.THEMES), "e"], "Themes"),  # dusk, a theme of yours (Keys.setUp)
    "share": (["o", UP, "P"], "Presets"), "share, done": (["o", UP, "P", "x", ENTER], "Presets"),  # your layout
}
TYPING = ("add", "themes search", "presets search", "share")  # a letter goes into the search (a field) there
WITH_HOME_END = ("options", "add", "keys", "themes", "themes search", "presets", "presets search", "usage", "settings",
                 "settings, this folder", "theme colors")
SEQUENCES = {"\x1b[F": END, "\x1b[4~": END, "\x1b[8~": END, "\x1bOF": END, "\x1b[H": HOME, "\x1b[1~": HOME,
             "\x1b[7~": HOME, "\x1bOH": HOME}
UNKNOWN = ("\x1b[15~", "\x1b[1;5P", "\x1bOP", "\x1b[200~")  # F5, ctrl-F1 and F1 as some terminals send them, a paste


class Keys(EditorTest):
    def setUp(self):
        super().setUp()
        self.write_config({"lines": [ccbar.make_line([{"type": "model"}, {"type": "cost"}])]})
        ccbar.write_theme("dusk", "nord", {"claude": "#c98fd8"})
        for patch in (mock.patch.object(ccbar, "http_get", side_effect=ValueError("offline")),
                      mock.patch("webbrowser.open", return_value=False)):
            patch.start()
            self.addCleanup(patch.stop)

    def state(self, *keys):
        """What a screen shows after the keys, and whether the editor still runs."""
        ed, scr = self.run_editor(*keys)
        return scr.text(), scr.highlighted(header=True)[0], self.finished, ed.cfg, len(ed.history)

    def assertIgnored(self, screen, key):
        keys, tab = SCREENS[screen]
        with self.subTest(screen=screen, key=key):
            before = self.state(*keys)
            self.assertEqual(before[1], tab)
            after = self.state(*keys, key)
            self.assertEqual(after[1], tab)  # the view is still open
            self.assertFalse(after[2])  # the editor too
            self.assertEqual(after, before)  # and nothing changed


class Unhandled(Keys):
    def test_function_keys_and_others(self):
        for screen in SCREENS:
            for key in (K.KEY_F5, K.KEY_F12, K.KEY_IC, K.KEY_BEG):
                self.assertIgnored(screen, key)

    def test_a_letter_without_a_meaning(self):
        for screen in SCREENS:
            if screen not in TYPING:
                self.assertIgnored(screen, "Z")

    def test_home_and_end_where_they_mean_nothing(self):
        for screen in SCREENS:
            if screen not in WITH_HOME_END:
                for key in (HOME, END):
                    self.assertIgnored(screen, key)

    def test_an_escape_sequence_curses_does_not_know(self):
        """It closed the view (and quit the editor from Layout), read as esc."""
        for screen in SCREENS:
            for seq in UNKNOWN:
                self.assertIgnored(screen, seq)


class Sequences(Keys):
    def test_home_and_end_as_terminals_send_them(self):
        """End sent as ESC [ F, ESC [ 4 ~… does what End does, on every screen."""
        for screen, (keys, _tab) in SCREENS.items():
            for seq, key in SEQUENCES.items():
                with self.subTest(screen=screen, seq=seq):
                    self.assertEqual(self.state(*keys, DOWN, seq), self.state(*keys, DOWN, key))

    def test_arrows_page_keys_and_delete(self):
        for seq, key in (("\x1b[B", DOWN), ("\x1b[A", UP), ("\x1b[C", K.KEY_RIGHT), ("\x1b[D", K.KEY_LEFT),
                         ("\x1b[6~", K.KEY_NPAGE), ("\x1b[5~", K.KEY_PPAGE), ("\x1b[3~", K.KEY_DC)):
            for keys in ([], ["t"]):
                with self.subTest(seq=seq, keys=keys):
                    self.assertEqual(self.state(*keys, seq), self.state(*keys, key))

    def test_home_in_layout_does_not_quit(self):
        self.assertFalse(self.state("\x1b[H")[2])
        self.assertTrue(self.state(ESC)[2])

    def test_esc_still_closes(self):
        self.assertEqual(self.state("t", ESC)[1], "Layout")
        self.assertEqual(self.state("t", "/", "n", ESC, ESC, ESC)[1], "Layout")  # the query, the search, the view
        self.assertEqual(self.state("t", ESC, "o")[1], "Presets")
        self.assertEqual(self.state("t", "\x1bo")[1], "Presets")  # alt-o: esc, then o
        self.assertEqual(self.state("t", "\x1b\x1b")[1:3], ("Layout", True))  # esc twice: Themes, then the editor


class HomeEnd(Keys):
    def highlighted(self, *keys):
        self.run_editor(*keys)
        return self.screen.highlighted()

    def test_first_and_last_row(self):
        for screen in ("themes", "presets"):
            keys = SCREENS[screen][0]
            with self.subTest(screen=screen):
                self.assertEqual(self.highlighted(*keys, END), self.highlighted(*keys, *[DOWN] * 60))
                self.assertNotEqual(self.highlighted(*keys, END), self.highlighted(*keys))
                self.assertEqual(self.highlighted(*keys, DOWN, DOWN, HOME), self.highlighted(*keys))

    def test_first_and_last_element_to_add(self):
        keys = SCREENS["add"][0]
        self.assertEqual(self.highlighted(*keys, END), self.highlighted(*keys, *[DOWN] * 30))
        self.assertNotEqual(self.highlighted(*keys, END), self.highlighted(*keys))
        self.assertEqual(self.highlighted(*keys, DOWN, DOWN, HOME), self.highlighted(*keys))

    def test_top_and_bottom_of_the_key_list(self):
        self.rows, self.cols = 24, 80  # it scrolls there
        self.assertEqual(self.state("?", END)[0], self.state("?", *[DOWN] * 30)[0])
        self.assertNotEqual(self.state("?", END)[0], self.state("?")[0])
        self.assertEqual(self.state("?", DOWN, DOWN, HOME)[0], self.state("?")[0])

    def test_first_and_last_option(self):
        for screen in ("options", "settings", "theme colors"):
            keys = SCREENS[screen][0]
            with self.subTest(screen=screen):
                self.assertEqual(self.state(*keys, END), self.state(*keys, UP))  # ↑ on the first goes round
                self.assertNotEqual(self.state(*keys, END), self.state(*keys))
                self.assertEqual(self.state(*keys, DOWN, DOWN, HOME), self.state(*keys))


class WhatsNew(Keys):
    """Any key closes it, but for the ones that scroll it; a sequence curses does not know is no key."""

    def test_keys(self):
        self.rows, self.cols = 16, 60  # it scrolls there
        opened = self.state("?", "w")
        self.assertIn("What's new in ccbar", opened[0])
        for seq in UNKNOWN:
            with self.subTest(seq=seq):
                self.assertEqual(self.state("?", "w", seq), opened)
        for key in (K.KEY_F5, "Z", ENTER, ESC):
            with self.subTest(key=key):
                self.assertIn("All keys", self.state("?", "w", key)[0])  # back to the key list
        self.assertNotEqual(self.state("?", "w", END), opened)
        self.assertEqual(self.state("?", "w", END, HOME), opened)
        for seq, key in SEQUENCES.items():
            with self.subTest(seq=seq):
                self.assertEqual(self.state("?", "w", seq), self.state("?", "w", key))


class Welcome(Keys):
    def setUp(self):
        super().setUp()
        zen = {"lines": [ccbar.make_line([{"type": "model"}])]}
        for patch in (mock.patch.object(ccbar, "fetch_gallery", return_value=[("zen", "One quiet line")]),
                      mock.patch.object(ccbar, "fetch_layout", return_value=("zen", zen))):
            patch.start()
            self.addCleanup(patch.stop)

    def welcome(self, *keys):
        scr = FakeScreen(self.rows, self.cols, keys)
        ed = ccbar.Editor(scr, welcome=True)
        with contextlib.suppress(OutOfKeys):
            ed.run()
        return scr.text()

    def test_every_step(self):
        for step, keys in (("layout", []), ("colors", [ENTER]), ("install", [ENTER, ENTER])):
            for key in (K.KEY_F5, "Z", HOME, END, "\x1b[F", "\x1b[1~", "\x1b[15~"):
                with self.subTest(step=step, key=key):
                    before = self.welcome(*keys)
                    self.assertIn("Welcome", before.splitlines()[0])
                    self.assertEqual(self.welcome(*keys, key), before)


if __name__ == "__main__":
    unittest.main()
