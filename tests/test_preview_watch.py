"""ccbar preview --watch: the preview drawn again when a file it reads changes, or the terminal's size."""
import io
import os
import shutil
import time
import unittest
from unittest import mock

from .helpers import ccbar, isolated, plain

CLEAR = "\033[H\033[2J"


def layout(*kinds):
    return {"lines": [ccbar.make_line([{"type": k} for k in kinds])]}


def touch(path, data):
    ccbar.write_json(path, data)
    st = os.stat(path)
    os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns + 10_000_000))  # a later mtime, whatever the clock


class Watch(unittest.TestCase):
    def setUp(self):
        cm = isolated()
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)
        env = mock.patch.dict(os.environ, {"COLUMNS": "100"})
        env.start()
        self.addCleanup(env.stop)
        ccbar.write_json(ccbar.CONF_PATH, layout("model"))

    def watch(self, args, steps, sizes=None):
        """Run the watch; before each wait it does the next step, then stops (Ctrl-C) when there are none."""
        steps, out = list(steps), io.StringIO()

        def sleep(_s):
            if not steps:
                raise KeyboardInterrupt
            steps.pop(0)()
        size = mock.patch.object(shutil, "get_terminal_size",
                                 side_effect=lambda *_a: os.terminal_size(sizes.pop(0) if sizes and len(sizes) > 1
                                                                          else (sizes[0] if sizes else (100, 24))))
        with size:
            ccbar.watch_preview(args, out=out, sleep=sleep)
        text = out.getvalue()
        return text, [plain(f) for f in text.split(CLEAR)[1:]]

    def test_redraws_on_change_only(self):
        text, frames = self.watch(["-s"], [lambda: None, lambda: touch(ccbar.CONF_PATH, layout("model", "cost")),
                                           lambda: None])
        self.assertEqual(len(frames), 2)
        self.assertIn("Opus 5.5", frames[0])
        self.assertNotIn("$1.84", frames[0])
        self.assertIn("Opus 5.5 | $1.84", frames[1])
        self.assertIn("(sample data)", frames[1])
        self.assertIn("watching · updated", frames[1])
        self.assertTrue(text.startswith("\033[?25l") and text.endswith("\033[?25h"))  # the cursor comes back

    def test_themes_presets_and_project_files(self):
        project = os.path.join(os.getcwd(), ccbar.PROJECT_FILE)
        self.assertFalse(os.path.exists(project))
        steps = [lambda: touch(ccbar.theme_path("dusk"), {"base": "nord", "colors": {}}),
                 lambda: touch(ccbar.preset_path("work"), layout("dir"))]
        _text, frames = self.watch(["-s"], steps)
        self.assertEqual(len(frames), 3)

    def test_an_error_shows_until_fixed(self):
        touch(ccbar.preset_path("work"), layout("model"))

        def broken():
            with open(ccbar.preset_path("work"), "w") as f:
                f.write("{ half")
            os.utime(ccbar.preset_path("work"), ns=(0, time.time_ns() + 20_000_000))
        _text, frames = self.watch(["work", "-s"], [broken, lambda: touch(ccbar.preset_path("work"), layout("cost"))])
        self.assertEqual(len(frames), 3)
        self.assertIn("✗ cannot read", frames[1])
        self.assertIn("$1.84", frames[2])

    def test_resize(self):
        ccbar.write_json(ccbar.CONF_PATH, {"lines": [ccbar.make_line([{"type": "rule"}])]})
        _text, frames = self.watch(["-s"], [lambda: None], sizes=[(80, 24), (50, 24)])
        self.assertEqual(len(frames), 2)
        widths = [len(f.splitlines()[0]) for f in frames]
        self.assertEqual(widths, [80 - 4, 50 - 4])  # Claude Code's margin, as in a render

    def test_a_layout_from_the_web_is_downloaded_once(self):
        fetch = mock.Mock(return_value=("x", layout("cost")))
        with mock.patch.object(ccbar, "fetch_layout", fetch):
            _text, frames = self.watch(["https://example.com/x.json", "-s"],
                                       [lambda: touch(ccbar.CONF_PATH, layout("model", "dir"))])
        self.assertEqual(len(frames), 2)
        self.assertEqual(fetch.call_count, 1)
        self.assertIn("$1.84", frames[1])

    def test_the_command(self):
        with mock.patch.object(ccbar, "watch_preview") as watch:
            ccbar.cmd_preview(["-s", "--watch", "--theme", "nord"])
        watch.assert_called_once_with(["-s", "--theme", "nord"])


if __name__ == "__main__":
    unittest.main()
