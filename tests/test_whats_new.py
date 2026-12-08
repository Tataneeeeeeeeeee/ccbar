"""What's new: the lines of each version (WHATS_NEW), the last version seen (state.json), the screen the editor
shows after an update, w in Settings and the key list, and what ccbar update prints."""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

from .fake_curses import ENTER, ESC, K, click, wheel
from .helpers import ROOT, RUN, ccbar, isolated
from .test_editor import EditorTest

DOWN, UP, HOME, END = K.KEY_DOWN, K.KEY_UP, K.KEY_HOME, K.KEY_END


def seen():
    try:
        with open(ccbar.STATE_PATH, encoding="utf-8") as f:
            return json.load(f).get("seen")
    except OSError:
        return None


class Lines(unittest.TestCase):
    def test_this_version_has_its_lines(self):
        """A release cannot forget them."""
        self.assertIn(ccbar.__version__, ccbar.WHATS_NEW)

    def test_each_version(self):
        for version, lines in ccbar.WHATS_NEW.items():
            with self.subTest(version=version):
                self.assertTrue(ccbar.parse_version(version))
                patch = ccbar.parse_version(version)[2:3] not in ((), (0,))  # 2.5.1: a fix or two, one line may do
                self.assertTrue((1 if patch else 3) <= len(lines) <= 6, len(lines))
                for line in lines:  # in English: tests/test_i18n.py checks each table translates them
                    self.assertTrue(line.strip())
                    self.assertLessEqual(len(line), 200)  # short lines, for people

    def test_versions_between(self):
        with mock.patch.object(ccbar, "__version__", "2.3.0"):
            self.assertEqual([v for v, _l in ccbar.news_since("2.1.0")], ["2.3.0", "2.2.0"])
            self.assertEqual([v for v, _l in ccbar.news_since("2.1")], ["2.3.0", "2.2.0"])
            self.assertEqual([v for v, _l in ccbar.news_since("2.3.0")], [])
            self.assertEqual([v for v, _l in ccbar.news_since()][:3], ["2.3.0", "2.2.0", "2.1.0"])
        with mock.patch.object(ccbar, "__version__", "2.2.0"):
            self.assertEqual([v for v, _l in ccbar.news_since("2.1.0")], ["2.2.0"])  # not the ones to come


class Start(unittest.TestCase):
    """news_at_start(): what the editor shows as it opens."""

    def setUp(self):
        cm = isolated()
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)
        cm = mock.patch.object(ccbar, "__version__", "2.3.0")
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)

    def test_first_launch(self):
        """The welcome shows, not the news; the version counts as seen."""
        self.assertEqual(ccbar.news_at_start(first=True), [])
        self.assertEqual(seen(), "2.3.0")

    def test_an_update_from_2_1(self):
        ccbar.write_json(ccbar.STATE_PATH, {"seen": "2.1.0"})
        self.assertEqual([v for v, _l in ccbar.news_at_start(first=False)], ["2.3.0", "2.2.0"])
        self.assertEqual(seen(), "2.1.0")  # until the screen closes

    def test_the_same_version(self):
        ccbar.write_json(ccbar.STATE_PATH, {"seen": "2.3.0"})
        self.assertEqual(ccbar.news_at_start(first=False), [])

    def test_before_the_state_file(self):
        """A config but no state.json: ccbar was there before 2.3, which keeps it. An update from 2.2."""
        self.assertEqual([v for v, _l in ccbar.news_at_start(first=False)], ["2.3.0"])

    def test_a_downgrade(self):
        ccbar.write_json(ccbar.STATE_PATH, {"seen": "2.4.0", "other": 1})
        self.assertEqual(ccbar.news_at_start(first=False), [])
        ccbar.remember_seen()
        with open(ccbar.STATE_PATH, encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"seen": "2.4.0", "other": 1})  # kept, and the rest of the file too

    def test_a_broken_state_file(self):
        for text in ("{", "[]", '{"seen": 3}', '{"seen": "soon"}'):
            with self.subTest(text=text):
                os.makedirs(ccbar.CONF_DIR, exist_ok=True)
                with open(ccbar.STATE_PATH, "w", encoding="utf-8") as f:
                    f.write(text)
                self.assertEqual([v for v, _l in ccbar.news_at_start(first=False)], ["2.3.0"])
                ccbar.remember_seen()
                self.assertEqual(seen(), "2.3.0")

    def test_the_editor_without_a_terminal(self):
        """No TTY: the usage, no screen, nothing recorded."""
        from .fake_curses import FakeCurses
        with mock.patch.dict(sys.modules, {"curses": FakeCurses()}), mock.patch.object(sys.stdin, "isatty", return_value=False), \
                redirect_stdout(io.StringIO()):
            ccbar.cmd_editor()
        self.assertIsNone(seen())


class Screen(EditorTest):
    def setUp(self):
        super().setUp()
        self.write_config({"lines": [ccbar.make_line([{"type": "model"}, {"type": "cost"}])]})
        cm = mock.patch.object(ccbar, "__version__", "2.3.0")
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)

    def open(self, *keys, since="2.1.0", rows=None, cols=None):
        """The editor as it opens after an update from `since`."""
        from .fake_curses import FakeScreen, OutOfKeys
        self.screen = FakeScreen(rows or self.rows, cols or self.cols, keys)
        self.editor = ccbar.Editor(self.screen, news=ccbar.news_since(since))
        try:
            self.editor.run()
        except OutOfKeys:
            pass
        return self.screen.text()

    def test_after_an_update(self):
        text = self.open()
        self.assertIn("What's new in ccbar 2.3.0 · since your last update", text)
        self.assertLess(text.index("── 2.3.0"), text.index("── 2.2.0"))  # the newest first
        self.assertNotIn("── 2.1.0", text)
        self.assertIn("• P in Presets and Themes proposes one of your presets", text)
        self.assertIn("⏎/esc continue", text.splitlines()[-1])
        self.assertIsNone(seen())  # not yet: it is on screen

    def test_any_key_closes_it_and_records_the_version(self):
        for key in (ENTER, ESC, "x", K.KEY_F5, click(5, 10)):
            with self.subTest(key=key):
                text = self.open(key)
                self.assertNotIn("What's new", text)
                self.assertIn("◂ left", text)  # the layout
                self.assertEqual(seen(), "2.3.0")
                os.remove(ccbar.STATE_PATH)

    def test_scrolls_when_long(self):
        text = self.open(since="2.0.0", rows=16, cols=60)
        self.assertIn("↑↓ scroll", text.splitlines()[-1])
        self.assertRegex(text.splitlines()[2], r"1-10/\d+$")
        self.assertNotIn("── 2.1.0", text)
        for keys in ([END], [DOWN] * 30, [K.KEY_NPAGE] * 3, [wheel()] * 30):
            with self.subTest(keys=keys):
                text = self.open(*keys, since="2.0.0", rows=16, cols=60)
                self.assertIn("── 2.1.0", text)
                self.assertIn("What's new", text)  # still open
                self.assertIsNone(seen())
        text = self.open(END, HOME, since="2.0.0", rows=16, cols=60)
        self.assertIn("── 2.3.0", text)
        self.assertEqual(self.open(END, UP, since="2.0.0", rows=16, cols=60),
                         self.open(*[DOWN] * 30, UP, since="2.0.0", rows=16, cols=60))

    def test_nothing_new(self):
        text = self.open(since="2.3.0")
        self.assertNotIn("What's new", text)
        self.assertIsNone(seen())

    def test_the_first_launch_shows_the_welcome(self):
        from .fake_curses import FakeScreen, OutOfKeys
        scr = FakeScreen(self.rows, self.cols, [])
        with self.assertRaises(OutOfKeys):
            ccbar.Editor(scr, welcome=True, news=ccbar.news_since("2.1.0")).run()
        self.assertIn("Welcome", scr.text().splitlines()[0])
        self.assertNotIn("What's new", scr.text())

    def test_again_from_settings(self):
        _ed, scr = self.run_editor("g", "w")
        text = scr.text()
        self.assertIn("What's new in ccbar 2.3.0 · the last versions", text)
        self.assertIn("── 2.1.0", text)
        _ed, scr = self.run_editor("g", "w", ESC)
        self.assertIn("── Settings", scr.text())  # back where it was
        self.assertEqual(seen(), "2.3.0")
        _ed, scr = self.run_editor("g")
        self.assertIn("ccbar 2.3.0  w what's new", scr.text())  # the About block
        self.assertIn("w what's new", scr.text().splitlines()[-1])

    def test_again_from_the_key_list(self):
        _ed, scr = self.run_editor("?", "w")
        self.assertIn("What's new in ccbar 2.3.0", scr.text())
        _ed, scr = self.run_editor("?", "w", ENTER)
        self.assertIn("All keys", scr.text())
        self.assertIn("w what's new", scr.text().splitlines()[-1])

    def test_small_terminals_no_color_and_ascii(self):
        for cols, rows in ((80, 24), (60, 16)):
            with self.subTest(size=f"{cols}×{rows}"):
                text = self.open(rows=rows, cols=cols)
                self.assertIn("What's new in ccbar 2.3.0", text)
                self.assertTrue(all(len(row) <= cols for row in text.splitlines()))
        with mock.patch.dict(os.environ, {"NO_COLOR": "1"}):
            self.assertIn("── 2.3.0", self.open())
        with mock.patch.dict(os.environ, {"CCBAR_ASCII": "1"}):
            text = self.open()
        self.assertIn("-- 2.3.0 ---", text)
        self.assertIn("* P in Presets", text)
        self.assertIn("Enter/esc continue", text)
        self.assertTrue(text.isascii())

    def test_too_small(self):
        text = self.open(rows=10, cols=50)
        self.assertIn("Terminal too small", text)
        self.open("x", rows=10, cols=50)
        self.assertEqual(seen(), "2.3.0")


class Command(unittest.TestCase):
    def run_cmd(self, *args):
        with redirect_stdout(io.StringIO()) as out, mock.patch.object(ccbar, "__version__", "2.3.0"):
            ccbar.cmd_whats_new(list(args))
        return out.getvalue()

    def test_hidden_command(self):
        out = self.run_cmd()
        self.assertTrue(out.startswith("What's new in 2.3.0:\n  • "))
        self.assertNotIn("2.2.0", out)
        out = self.run_cmd("2.1.0")
        self.assertIn("What's new in 2.2.0:", out)
        got = json.loads(self.run_cmd("2.1.0", "--json"))
        self.assertEqual([v for v, _l in got], ["2.3.0", "2.2.0"])
        line = ccbar.WHATS_NEW["2.3.0"][0]
        self.assertEqual(got[0][1][0], [line, line])  # [English, in the UI's language]
        out = subprocess.run(RUN + ["whats-new", "2.1.0", "--json"], capture_output=True, check=True,
                             env=dict(os.environ, CCBAR_LANG="fr"))
        got = json.loads(out.stdout.decode("utf-8"))
        line = ccbar.WHATS_NEW[ccbar.__version__][0]  # this copy's version, the newest
        self.assertEqual(got[0][1][0], [line, ccbar.French.strings()[line]])  # what a copy older than the tables shows too
        self.assertNotIn("whats-new", ccbar.__doc__)  # not listed


class Update(unittest.TestCase):
    """ccbar update asks the copy it installed for its news, then says to run ccbar."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="ccbar-update-")
        self.path = os.path.join(self.dir, "ccbar.py")
        self.addCleanup(shutil.rmtree, self.dir)

    def update(self, new_source, current="2.2.0"):
        with open(self.path, "w") as f:
            f.write("old")
        with isolated(), mock.patch.multiple(ccbar, SELF=self.path, fetch_source=mock.Mock(return_value=new_source),
                                             __version__=current), \
                mock.patch.object(ccbar, "refresh_command"), redirect_stdout(io.StringIO()) as out:
            ccbar.cmd_update([])
        return out.getvalue()

    def test_the_new_copy_tells_its_news(self):
        with open(os.path.join(ROOT, "ccbar.py"), encoding="utf-8") as f:
            new = f.read().replace(f'__version__ = "{ccbar.__version__}"', '__version__ = "2.3.0"', 1)
        out = self.update(new, current="2.2.0")
        self.assertIn("✓ ccbar 2.2.0 → 2.3.0\n  What's new in 2.3.0:\n    • P in Presets and Themes", out)
        self.assertNotIn("What's new in 2.2.0", out)
        self.assertTrue(out.rstrip().endswith("Run ccbar to see what's new · https://github.com/Tataneeeeeeeeeee/ccbar/releases"))

    def test_a_copy_that_cannot(self):
        """An older copy, or one without the command: only the line to run ccbar."""
        for body in ("print('hi')\n", "import sys; sys.exit(1)\n", "print('[[1, [[2]]]]')\n"):
            with self.subTest(body=body):
                out = self.update(f'__version__ = "9.0.0"\n{body}')
                self.assertEqual(out.splitlines()[1:], ["  Run ccbar to see what's new · https://github.com/Tataneeeeeeeeeee/ccbar/releases"])


if __name__ == "__main__":
    unittest.main()
