"""Elements of your own in Python (the py element): ~/.config/ccbar/elements/NAME.py and its render()."""
import json
import os
import unittest

from .helpers import ccbar, isolated, plain, render


def row(item, width=100, data=None):
    return plain(render({"lines": [ccbar.make_line([item])]}, width, data)).strip().strip(ccbar.BLANK)


class Plugins(unittest.TestCase):
    def setUp(self):
        cm = isolated()
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)
        os.makedirs(ccbar.PLUGINS_DIR)

    def plugin(self, name, code):
        with open(ccbar.plugin_path(name), "w", encoding="utf-8") as f:
            f.write(code)

    def test_text_and_parts(self):
        self.plugin("hello", "def render(session, options):\n"
                             "    return [('hi ', 'green', 'bold'), (options['arg'] or session['model']['id'],)]\n")
        self.assertEqual(row({"type": "py", "plugin": "hello"}), "hi claude-opus-5-5")
        self.assertEqual(row({"type": "py", "plugin": "hello", "arg": "there"}), "hi there")
        out = render({"theme": "none", "lines": [ccbar.make_line([{"type": "py", "plugin": "hello"}])]}, 80)
        self.assertIn("\033[32m\033[1mhi ", out)

    def test_options(self):
        self.plugin("opts", "def render(session, options):\n"
                            "    if options['compact']:\n        return 'short'\n"
                            "    return 'a sample, quite long' if options['sample'] else type(options['now']).__name__\n")
        self.assertEqual(row({"type": "py", "plugin": "opts"}), "a sample, quite long")
        self.assertEqual(row({"type": "py", "plugin": "opts"}, data={"session_id": "s"}), "float")
        self.assertEqual(row({"type": "py", "plugin": "opts"}, width=12), "short")  # a row too narrow

    def test_nothing_shown_when_it_goes_wrong(self):
        self.plugin("broken", "def render(:\n")
        self.plugin("raises", "def render(session, options):\n    raise RuntimeError('no')\n")
        self.plugin("norender", "x = 1\n")
        self.plugin("odd", "def render(session, options):\n    return {'a': 1}\n")
        for name in ("broken", "raises", "norender", "odd", "missing", "../../etc/passwd", ""):
            with self.subTest(name):
                self.assertEqual(row({"type": "py", "plugin": name}), "")
        with self.assertRaisesRegex(ValueError, "SyntaxError"):
            ccbar.load_plugin("broken")
        with self.assertRaisesRegex(ValueError, "no function render"):
            ccbar.load_plugin("norender")
        with self.assertRaisesRegex(ValueError, "not a plugin name"):
            ccbar.load_plugin("../x")

    def test_no_escape_sequences(self):
        self.plugin("esc", "def render(session, options):\n    return '\\x1b[2Jboo\\n'\n")
        self.assertEqual(row({"type": "py", "plugin": "esc"}), "[2Jboo")
        self.assertEqual(ccbar.plugin_parts(["a", ("b", 3, "blink")]), [("a", None, ""), ("b", None, "")])
        self.assertIsNone(ccbar.plugin_parts([("a",), 5]))

    def test_changed_file_is_read_again(self):
        self.plugin("v", "def render(session, options):\n    return 'one'\n")
        self.assertEqual(row({"type": "py", "plugin": "v"}), "one")
        self.plugin("v", "def render(session, options):\n    return 'two!'\n")  # another size
        self.assertEqual(row({"type": "py", "plugin": "v"}), "two!")

    def test_listed(self):
        self.plugin("b", "")
        self.plugin("a", "")
        self.plugin("not a name", "")
        self.assertEqual(ccbar.list_plugins(), ["a", "b"])


class LikeACommand(unittest.TestCase):
    """A layout you did not write never runs a py element: it is code, as a command is."""
    LAYOUT = {"lines": [{"left": [{"type": "model"}, {"type": "py", "plugin": "secret"}]}]}

    def test_listed_with_the_commands(self):
        self.assertEqual(ccbar.layout_commands(self.LAYOUT), ["python: secret"])
        shown = ccbar.without_commands(self.LAYOUT)
        self.assertEqual(shown["lines"][0]["left"][1], {"type": "text", "text": "‹py›", "style": "dim"})

    def test_an_untrusted_project(self):
        with isolated() as tmp:
            os.makedirs(ccbar.PLUGINS_DIR)
            with open(ccbar.plugin_path("secret"), "w", encoding="utf-8") as f:
                f.write("def render(session, options):\n    return 'ran'\n")
            root = os.path.join(tmp, "repo")
            ccbar.write_json(os.path.join(root, ".ccbar.json"), self.LAYOUT)
            data = ccbar.sample_data()
            data["workspace"]["current_dir"] = root
            cfg, _path = ccbar.effective_config(ccbar.session_folder(data))
            out = plain(ccbar.render_text(data, cfg, json.dumps(data), True))
            self.assertNotIn("ran", out)
            self.assertIn("‹py: ccbar trust›", out)
            ccbar.trust(os.path.join(root, ".ccbar.json"))
            cfg = ccbar.effective_config(root)[0]
            self.assertIn("ran", plain(ccbar.render_text(data, cfg, json.dumps(data), True)))


if __name__ == "__main__":
    unittest.main()
