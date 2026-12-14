"""P in the Presets and Themes views: the share dialog, which proposes one of your presets, your layout or one of
your themes to the gallery, as ccbar share does."""
import json
import os
import re
import subprocess
import urllib.parse
from unittest import mock

from .fake_curses import ENTER, ESC, K, click
from .helpers import ccbar
from .test_editor import EditorTest
from .test_gallery import serve

DOWN, UP, HOME, END = K.KEY_DOWN, K.KEY_UP, K.KEY_HOME, K.KEY_END
MINE = {"lines": [{"left": [{"type": "model"}, {"type": "cost"}]}], "separator": " · "}
RISKY = {"lines": [{"left": [{"type": "model"}, {"type": "cmd", "command": "id"}]}]}
BIG = {"lines": [{"left": [{"type": "text", "text": "y" * 200}] * 30}]}  # a link too long: the layout goes to a file


def shown_link(text):
    """The link as the dialog shows it, on as many rows as it takes."""
    rows = text.splitlines()
    start = next(i for i, row in enumerate(rows) if row.startswith("    https://"))
    out = ""
    for row in rows[start:]:
        if not re.match(r"    \S", row):
            break
        out += row.strip()
    return out


def query(url):
    return {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlsplit(url).query).items()}


class Dialog(EditorTest):
    """Presets: yours are mine and risky (HOME: mine), then the row of your layout, where the view opens."""

    def setUp(self):
        super().setUp()
        self.write_config({"lines": [ccbar.make_line([{"type": "model"}, {"type": "cost"}])]})
        ccbar.write_preset("mine", MINE)
        ccbar.write_preset("risky", RISKY)
        ccbar.write_theme("dusk", "nord", {"claude": "#c98fd8"})
        self.pages = {f"{ccbar.GALLERY}/index.json": json.dumps([{"name": "zen", "description": "Calm"}]),
                      f"{ccbar.GALLERY_THEMES}/index.json": json.dumps([{"name": "ember", "description": "Warm"}])}
        for patch in (serve(self.pages), mock.patch.object(subprocess, "run", side_effect=AssertionError("ran a command")),
                      mock.patch.object(ccbar.Editor, "browser_in_terminal", return_value=False),
                      mock.patch("webbrowser.open", return_value=True)):
            got = patch.start()
            self.addCleanup(patch.stop)
        self.browser = got

    def share(self, *keys, rows=None, cols=None):
        ed, scr = self.run_editor(*keys, rows=rows, cols=cols)
        return scr.text()

    def footer(self):
        return self.screen.text().splitlines()[-1]

    def opened(self):
        """The query of the link the browser got."""
        self.browser.assert_called_once()
        return query(self.browser.call_args[0][0])

    def test_a_preset_of_yours(self):
        text = self.share("o", HOME, "P")
        for expected in ("── Share to the gallery · your preset mine", "Name         mine", "Description  ▏",
                         "✓ no such name in the gallery yet", "0/100",
                         "opens a prefilled GitHub issue in your browser; it becomes public once you submit it",
                         "Sharing your preset mine — the gallery shows it with sample data", "⏎ share", "esc cancel"):
            self.assertIn(expected, text)
        self.assertIn("⏎ share", self.footer())  # the name is there: the description is next
        text = self.share("o", HOME, "P", *"Calm,   but mine", ENTER)
        q = self.opened()
        self.assertEqual(json.loads(q.pop("layout")), ccbar.share_layout(MINE))
        self.assertEqual(q, {"template": "preset.yml", "title": "Preset: mine", "name": "mine",
                             "description": "Calm, but mine"})
        self.assertIn("── Shared · your preset mine", text)
        self.assertIn("Opened in your browser: check it and press Submit. The link, in case:", text)
        self.assertIn("https://github.com/Tataneeeeeeeeeee/ccbar/issues/new?template=preset.yml", text)
        self.assertIn("✓ opened in your browser", text)
        self.assertIn("⏎ close", self.footer())
        text = self.share("o", HOME, "P", *"Calm", ENTER, ENTER)  # closes, back in the list
        self.assertIn("── Presets", text)
        self.assertEqual(os.listdir(ccbar.CONF_DIR).count("share-mine.json"), 0)

    def test_the_whole_link_is_shown(self):
        """No browser (over SSH): the link is there to copy, all of it, on as many rows as it takes."""
        self.browser.return_value = False
        text = self.share("o", HOME, "P", "x", ENTER)
        url = self.browser.call_args[0][0]
        self.assertIn("No browser opened: open this link in one, check it and press Submit:", text)
        self.assertEqual(shown_link(text), url)

    def test_a_link_too_long_to_copy_leaves_the_layout_in_a_file(self):
        self.browser.return_value = False
        text = self.share("o", HOME, "P", "x", ENTER, rows=16, cols=60)
        path = os.path.join(ccbar.CONF_DIR, "share-mine.json")
        with open(path, encoding="utf-8") as f:
            self.assertEqual(json.load(f), ccbar.share_layout(MINE))
        self.assertIn("It is too long for a link: paste the content of", text)
        url = shown_link(text)
        self.assertTrue(url.endswith("description=x"), url)
        self.assertNotIn("layout", query(url))

    def test_a_link_is_never_cut(self):
        """A long description in a small window: even the link without the layout does not fit. The whole link
        (layout included) goes to share-NAME.url, and the dialog shows that file's path: never a link cut."""
        description = ("a long description " * 6)[:100].strip()
        self.browser.return_value = False
        for cols, rows, opened in ((60, 16, False), (60, 16, True), (80, 24, False), (110, 32, False)):
            with self.subTest(size=f"{cols}×{rows}", opened=opened):
                for name in ("share-mine.url", "share-mine.json"):
                    if os.path.exists(os.path.join(ccbar.CONF_DIR, name)):
                        os.remove(os.path.join(ccbar.CONF_DIR, name))
                self.browser.reset_mock()
                self.browser.return_value = opened
                text = self.share("o", HOME, "P", *description, ENTER, rows=rows, cols=cols)
                url = self.browser.call_args[0][0]
                link = os.path.join(ccbar.CONF_DIR, "share-mine.url")
                self.assertNotIn("…", text.split("── Shared")[1])
                if cols == 60:  # 4 rows of 54 columns: too few
                    with open(link, encoding="utf-8") as f:
                        self.assertEqual(f.read(), url + "\n")  # all of it: nothing to paste
                    self.assertEqual(json.loads(query(url)["layout"]), ccbar.share_layout(MINE))
                    self.assertFalse(os.path.exists(os.path.join(ccbar.CONF_DIR, "share-mine.json")))
                    self.assertNotIn("https://", text)
                    self.assertIn("The link, too long to show here, is in:", text)
                    rows = text.split("The link, too long to show here, is in:\n")[1].splitlines()
                    shown = "".join(row.strip() for row in rows[:next(i for i, r in enumerate(rows) if not r.strip())])
                    self.assertEqual(shown, ccbar.short_home(link))  # all of it, on as many rows as it takes
                    self.assertIn("Opened in your browser: check it and press Submit." if opened else
                                  "No browser opened: open the link in one, check it and", text)
                else:  # the whole link, on as many rows as it takes
                    self.assertFalse(os.path.exists(link))
                    self.assertEqual(shown_link(text), url)
                    self.assertNotIn("share-mine", text)

    def test_a_desktop_browser_prints_nothing_on_the_editor(self):
        """What the browser (and what it starts: xdg-open, Firefox, Chrome) prints to file descriptors 1 and 2
        goes to the null device, which they inherit; they are back right after. Then the screen is drawn again,
        all of it."""
        import sys
        import tempfile

        def noisy(url):
            os.write(1, b"Opening in existing browser session.\n")
            os.write(2, b"[4242:ERROR:gpu_init.cc] Passthrough is not supported\n")
            return True

        self.browser.side_effect = noisy
        for in_terminal in (False, True):
            with self.subTest(in_terminal=in_terminal), tempfile.TemporaryFile() as out, \
                    mock.patch.object(ccbar.Editor, "browser_in_terminal", return_value=in_terminal):
                sys.stdout.flush()
                sys.stderr.flush()
                saved = os.dup(1), os.dup(2)
                os.dup2(out.fileno(), 1)
                os.dup2(out.fileno(), 2)
                try:
                    _ed, scr = self.run_editor("o", HOME, "P", "x", ENTER)
                    os.write(1, b"1 is back\n")
                    os.write(2, b"2 is back\n")
                finally:
                    os.dup2(saved[0], 1)
                    os.dup2(saved[1], 2)
                    os.close(saved[0])
                    os.close(saved[1])
                out.seek(0)
                printed = out.read().decode()
                self.assertTrue(self.browser.called)
                self.assertIn("Shared", scr.text())
                if in_terminal:  # lynx, w3m: the terminal is theirs, output included
                    self.assertIn("Opening in existing browser session.", printed)
                else:
                    self.assertEqual(printed, "1 is back\n2 is back\n")
                self.assertEqual(getattr(scr, "repaints", 0), 1)  # the next refresh draws every cell
        _ed, scr = self.run_editor("o", HOME, "P", "x", ESC)
        self.assertEqual(getattr(scr, "repaints", 0), 0)

    def test_which_browsers_have_the_terminal(self):
        import webbrowser
        console = type("Console", (webbrowser.UnixBrowser,), {"background": False})("elinks")
        for browser, in_terminal in ((webbrowser.BackgroundBrowser("xdg-open"), False),
                                     (webbrowser.Mozilla("firefox"), False), (webbrowser.Chrome("chrome"), False),
                                     (webbrowser.GenericBrowser("lynx"), True), (console, True),
                                     (webbrowser.BaseBrowser("default"), False)):  # macOS's, Windows' (os.startfile)
            with self.subTest(type(browser).__name__), mock.patch.object(webbrowser, "get", return_value=browser):
                self.assertEqual(ccbar.ShareMixin.browser_in_terminal(webbrowser), in_terminal)
        with mock.patch.object(webbrowser, "get", side_effect=webbrowser.Error("none")):
            self.assertFalse(ccbar.ShareMixin.browser_in_terminal(webbrowser))

    def test_too_long_for_a_link(self):
        ccbar.write_preset("big", BIG)
        text = self.share("o", HOME, "P", "x", ENTER, rows=40)
        self.assertNotIn("layout", self.opened())
        path = os.path.join(ccbar.CONF_DIR, "share-big.json")
        self.assertTrue(os.path.exists(path))
        self.assertIn("It is too long for a link: paste the content of", text)
        self.assertIn("share-big.json", text)

    def test_your_layout(self):
        text = self.share("o", "P")
        self.assertIn("── Share to the gallery · your layout as it is now", text)
        self.assertIn("Name         my-layout", text)
        self.assertIn("⏎ share", self.footer())
        self.share("o", "P", UP, "\x15", *"two", "\t", *"Model and cost", ENTER)  # ctrl-u clears the name
        self.assertEqual(self.opened()["name"], "two")
        self.assertEqual(json.loads(self.opened()["layout"]), ccbar.share_layout(self.saved()))

    def test_a_name_the_gallery_has(self):
        self.pages[f"{ccbar.GALLERY}/index.json"] = json.dumps([{"name": "mine", "description": "Taken"}])
        text = self.share("o", HOME, "P", *"Calm", ENTER)
        self.assertIn("✗ the gallery already has a preset named 'mine': pick another name", text)
        self.browser.assert_not_called()
        self.assertIn("⏎ next", self.footer())  # back on the name
        self.share("o", HOME, "P", *"Calm", ENTER, "2", ENTER, ENTER)
        self.assertEqual(self.opened()["name"], "mine2")

    def test_a_name_that_is_no_name(self):
        text = self.share("o", HOME, "P", UP, *" x", ENTER)
        self.assertIn("✗ preset names use letters, digits, '.', '-' and '_'", text)
        self.share("o", HOME, "P", UP, "\x15", ENTER, "d", ENTER)  # an empty name
        self.browser.assert_not_called()
        self.assertIn("✗ preset names use", self.screen.text())

    def test_offline(self):
        """The names cannot be checked: it says so, and sharing goes on, as ccbar share does."""
        del self.pages[f"{ccbar.GALLERY}/index.json"]
        text = self.share("o", HOME, "P")
        self.assertIn("could not check the gallery's names: cannot download", text)
        self.assertIn("you can share anyway", text)
        self.share("o", HOME, "P", "x", ENTER)
        self.assertEqual(self.opened()["name"], "mine")

    def test_the_names_come_in_the_background(self):
        """The dialog does not wait for the network: it shows that it checks, and the answer when it comes;
        ⏎ waits for it."""
        import threading
        answer = threading.Event()

        def slow(timeout=20, url=None, full=False):
            answer.wait(5)
            return [("mine", "")]
        with mock.patch.object(ccbar, "fetch_gallery", side_effect=slow), \
                mock.patch.object(ccbar.Editor, "SHARE_WAIT", (0, 5)):
            text = self.share("o", HOME, "P", "x")
            self.assertIn("checking the gallery's names…", text)
            answer.set()
            self.share("o", HOME, "P", "x", ENTER)
        self.browser.assert_not_called()  # it was taken
        self.assertIn("already has a preset named 'mine'", self.screen.text())

    def test_what_stops_it(self):
        text = self.share("o", HOME, DOWN, "P")
        self.assertIn("── Cannot share · your preset risky", text)
        self.assertIn("This layout cannot go into the gallery:", text)
        self.assertIn("✗ it has Command elements", text)
        self.assertNotIn("Description", text)
        self.assertNotIn("⏎", self.footer())
        self.assertIn("esc close", text)
        self.share("o", HOME, DOWN, "P", "x", ENTER)  # nothing to type, nothing to share: ⏎ closes
        self.browser.assert_not_called()
        self.assertIn("── Presets", self.screen.text())

    def test_cancel(self):
        text = self.share("o", HOME, "P", *"Calm", ESC)
        self.browser.assert_not_called()
        self.assertIn("── Presets", text)
        self.assertIn("not shared", text)

    def test_what_is_not_yours(self):
        for keys, expected in ((["o", END, UP], "'sections' comes with ccbar: s keeps a copy of yours, which P then shares"),
                               (["t"], "'none' comes with ccbar: n makes a theme of yours from it, which P then shares"),
                               (["o", END], "P shares one of your presets, or your layout"),
                               (["t", END], "P shares one of your themes")):
            with self.subTest(keys=keys):
                text = self.share(*keys, "P")
                self.assertIn(expected, text)
                self.assertNotIn("Share to the gallery", text)

    def test_a_theme_of_yours(self):
        text = self.share("t", END, UP, "P")
        self.assertIn("── Share to the gallery · your theme dusk", text)
        self.assertIn("Only its colors are shared.", text)
        self.assertIn("on its default layout", text)
        self.share("t", END, UP, "P", *"Plum on nord", ENTER)
        q = self.opened()
        self.assertEqual((q["template"], q["name"], q["description"]), ("theme.yml", "dusk", "Plum on nord"))
        self.assertEqual(json.loads(q["theme"]), {"base": "nord", "colors": {"claude": "#c98fd8"}})

    def test_a_theme_name_the_gallery_has(self):
        self.pages[f"{ccbar.GALLERY_THEMES}/index.json"] = json.dumps([{"name": "dusk"}])
        text = self.share("t", END, UP, "P", "x", ENTER)
        self.assertIn("the gallery already has a theme named 'dusk'", text)
        self.browser.assert_not_called()

    def test_the_gallery_downloaded_already(self):
        """The names the view downloaded serve: no second download."""
        self.share("o", END, ENTER, HOME, "P")
        self.assertIn("✓ no such name in the gallery yet", self.screen.text())
        index = [c for c in ccbar.http_get.call_args_list if c[0][0].endswith("/index.json")]
        self.assertEqual(len(index), 1)

    def test_description_rules(self):
        text = self.share("o", HOME, "P", *"a [link]", ENTER)
        self.assertIn("✗ the description takes one line of at most 100 characters, without < > ` [ ]", text)
        self.browser.assert_not_called()
        text = self.share("o", HOME, "P", *"x" * 101)
        self.assertIn("101/100", text)
        self.share("o", HOME, "P", ENTER)  # none
        self.browser.assert_not_called()

    def test_mouse(self):
        self.share("o", HOME, "P")
        name_row = next(y for y, row in enumerate(self.screen.text().splitlines()) if row.startswith("    Name"))
        notice = next(y for y, row in enumerate(self.screen.text().splitlines()) if "opens a prefilled" in row)
        self.share("o", HOME, "P", click(20, name_row), "2", click(10, notice))  # the name, then ⏎ on it: next
        self.assertIn("⏎ share", self.footer())
        self.share("o", HOME, "P", click(20, name_row), "2", DOWN, "x", click(10, notice))
        self.assertEqual(self.opened()["name"], "mine2")

    def test_small_terminals(self):
        for cols, rows in ((80, 24), (60, 16)):
            with self.subTest(size=f"{cols}×{rows}"):
                text = self.share("o", HOME, "P", "x", rows=rows, cols=cols)
                for expected in ("Share to the gallery", "Name", "Description", "x▏", "public"):
                    self.assertIn(expected, text)
                text = self.share("o", HOME, DOWN, "P", rows=rows, cols=cols)
                self.assertIn("✗ it has Command elements", text)

    def test_ascii_and_no_color(self):
        self.write_config({"lines": [ccbar.make_line([{"type": "model"}])], "ascii": True})
        text = self.share("o", HOME, "P")
        self.assertIn("Enter opens a prefilled", text)
        self.assertIn("Enter share", text)
        with mock.patch.dict(os.environ, {"NO_COLOR": "1"}):
            text = self.share("o", HOME, "P", "x", ENTER)
        self.assertIn("Shared", text)

    def test_the_key_is_listed(self):
        for context in ("presets-yours", "presets-save", "themes-yours"):
            self.assertIn(("P", "share"), ccbar.Editor.FOOTER[context][0])
        keys = [k for column in ccbar.Editor.KEY_LIST for _group, pairs in column for k, _label in pairs]
        self.assertIn("P", keys)
