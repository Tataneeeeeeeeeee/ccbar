"""Your own color themes: files in themes/, the theme commands, and their use everywhere a theme goes."""
import io
import json
import os
import unittest
from contextlib import redirect_stdout
from unittest import mock

from .helpers import ccbar, isolated, plain, render
from .test_doctor import titles

MINE = {"base": "nord", "colors": {"claude": "#e07a5f", "cyan": "#00ffcc"}}


def run(fn, *args):
    with redirect_stdout(io.StringIO()) as out:
        fn(list(args))
    return out.getvalue()


class Themes(unittest.TestCase):
    def setUp(self):
        cm = isolated()
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)

    def write(self, name, data):
        os.makedirs(ccbar.THEMES_DIR, exist_ok=True)
        with open(ccbar.theme_path(name), "w", encoding="utf-8") as f:
            f.write(data if isinstance(data, str) else json.dumps(data))

    def test_xterm_shades(self):
        self.assertEqual([ccbar.xterm_hex(i) for i in (0, 9, 173, 236)], ["#000000", "#ff0000", "#d7875f", "#303030"])

    def test_check(self):
        palette, problems = ccbar.check_theme(MINE)
        self.assertEqual(problems, [])
        self.assertEqual((palette["cyan"], palette["red"]), ("#00ffcc", ccbar.THEMES["nord"]["red"]))  # base for the rest
        _p, problems = ccbar.check_theme({"base": "solar", "colors": {"cyan": "teal", "mauve": "#fff", "red": "#f00"}})
        self.assertEqual(len(problems), 3, problems)
        self.assertTrue(ccbar.check_theme({"colors": []})[1])
        self.assertTrue(ccbar.check_theme([])[1])

    def test_used_in_colors_and_render(self):
        self.write("mine", MINE)
        self.assertIn("mine", ccbar.all_themes())
        self.assertEqual(ccbar.resolve_color("cyan", "mine"), (0, 255, 204))
        out = render({"theme": "mine", "lines": [ccbar.make_line([{"type": "model", "color": "cyan"}])]}, 60)
        self.assertIn("\033[38;2;0;255;204mOpus 5.5", out)
        self.assertEqual(ccbar.resolve_color("cyan", "missing"), ccbar.COLORS["cyan"])  # the terminal's

    def test_edits_are_seen(self):
        self.write("mine", MINE)
        self.assertEqual(ccbar.resolve_color("cyan", "mine"), (0, 255, 204))
        self.write("mine", {"colors": {"cyan": "#010203"}})
        st = os.stat(ccbar.theme_path("mine"))
        os.utime(ccbar.theme_path("mine"), ns=(st.st_atime_ns, st.st_mtime_ns + 10**9))
        self.assertEqual(ccbar.resolve_color("cyan", "mine"), (1, 2, 3))

    def test_new(self):
        out = run(ccbar.cmd_theme, "new", "mine")
        self.assertIn("theme 'mine' created", out)
        with open(ccbar.theme_path("mine"), encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data["base"], "none")
        self.assertEqual(sorted(data["colors"]), sorted(ccbar.THEMEABLE))  # every color, to edit
        self.assertEqual(data["colors"]["claude"], "#d7875f")
        run(ccbar.cmd_theme, "new", "from-nord", "nord")
        self.assertEqual(ccbar.theme_palette("from-nord"), ccbar.THEMES["nord"])
        for args, expected in ((["new", "nord"], "built-in theme"), (["new", "mine"], "already have"),
                               (["new", "x y"], "preset names"), (["new", "x", "solar"], "no theme named"),
                               (["frobnicate"], "usage")):
            with self.subTest(args=args), self.assertRaises(ValueError) as e:
                run(ccbar.cmd_theme, *args)
            self.assertIn(expected, str(e.exception))
        run(ccbar.cmd_theme, "new", "mine", "dracula", "--force")
        self.assertEqual(ccbar.theme_palette("mine")["red"], ccbar.THEMES["dracula"]["red"])

    def test_add_from_a_file_and_a_url(self):
        path = os.path.join(ccbar.CONF_DIR, "shared.json")
        ccbar.write_json(path, MINE)
        self.assertIn("theme 'shared' added", run(ccbar.cmd_theme, "add", path))
        self.assertEqual(ccbar.theme_palette("shared")["cyan"], "#00ffcc")
        with mock.patch.object(ccbar, "http_get", return_value=json.dumps(MINE)) as get:
            run(ccbar.cmd_theme, "add", "https://gist.example/raw/sunset.json?x=1")
        get.assert_called_once()
        self.assertIn("sunset", ccbar.custom_themes())
        run(ccbar.cmd_theme, "add", path, "other")
        self.assertIn("other", ccbar.custom_themes())
        with mock.patch("os.path.basename", return_value="from-windows.json"):  # C:\\…\\from-windows.json
            run(ccbar.cmd_theme, "add", path)
        self.assertIn("from-windows", ccbar.custom_themes())

    def test_add_refuses_bad_themes(self):
        path = os.path.join(ccbar.CONF_DIR, "bad.json")
        ccbar.write_json(path, {"colors": {"cyan": "bright"}})
        with self.assertRaises(ValueError) as e:
            run(ccbar.cmd_theme, "add", path)
        self.assertIn("'bright' is not a #rrggbb color", str(e.exception))
        with open(path, "w") as f:
            f.write("{nope")
        self.assertRaises(ValueError, run, ccbar.cmd_theme, "add", path)
        self.assertEqual(ccbar.custom_themes(), [])

    def test_use_and_delete(self):
        self.write("mine", MINE)
        run(ccbar.cmd_theme, "use", "mine")
        self.assertEqual(ccbar.load_config()["theme"], "mine")
        self.assertRaises(ValueError, run, ccbar.cmd_theme, "use", "nope")
        out = run(ccbar.cmd_theme, "delete", "mine")
        self.assertIn("still names it", out)
        self.assertFalse(os.path.exists(ccbar.theme_path("mine")))
        for name in ("mine", "nord", "../x"):
            self.assertRaises(ValueError, run, ccbar.cmd_theme, "delete", name)

    def test_list(self):
        self.write("mine", MINE)
        self.write("broken", {"colors": {"cyan": "nope"}})
        out = plain(run(ccbar.cmd_theme))
        self.assertIn("mine", out)
        self.assertIn("yours", out)
        self.assertIn("⚠ cyan: 'nope' is not a #rrggbb color", out)
        self.assertEqual(out, plain(run(ccbar.cmd_themes)))

    def test_everywhere_a_theme_goes(self):
        self.write("mine", MINE)
        self.assertEqual(ccbar.theme_arg(["--theme", "mine", "x"]), ("mine", ["x"]))
        choices = dict(ccbar.settings_fields())["theme"][2]
        self.assertEqual(choices[-1], "mine")
        self.assertNotIn("mine", ccbar.GLOBAL_FIELDS[[k for k, _f in ccbar.GLOBAL_FIELDS].index("theme")][1][2])

    def test_doctor(self):
        ccbar.write_json(ccbar.CONF_PATH, {"theme": "gone", "lines": [ccbar.make_line([{"type": "model"}])]})
        self.assertIn("no theme named 'gone': your terminal's colors are used", titles(ccbar.doctor_checks(), "warn"))
        self.write("gone", {"colors": {"cyan": "nope"}})
        warns = titles(ccbar.doctor_checks(), "warn")
        self.assertIn("theme 'gone': cyan: 'nope' is not a #rrggbb color", warns)


if __name__ == "__main__":
    unittest.main()
