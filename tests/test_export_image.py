"""ccbar export FILE.svg: a picture of the status line, with the sample data unless --live."""
import io
import json
import os
import unittest
import xml.etree.ElementTree as ET
from contextlib import redirect_stdout

from .helpers import ccbar, frozen_time, isolated

SVG = "{http://www.w3.org/2000/svg}"


class Image(unittest.TestCase):
    def setUp(self):
        cm = isolated()
        self.tmp = cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)
        self.path = os.path.join(self.tmp, "out", "line.svg")

    def export(self, *args):
        with redirect_stdout(io.StringIO()) as out, frozen_time():
            ccbar.cmd_export([self.path, *args])
        with open(self.path, encoding="utf-8") as f:
            return ET.fromstring(f.read()), out.getvalue()

    def text(self, root):
        return ["".join(t.text or "" for t in row.iter(SVG + "tspan")) for row in root.iter(SVG + "text")]

    def test_a_preset(self):
        root, said = self.export("minimal", "--theme", "catppuccin")
        self.assertIn("(sample data)", said)
        rows = self.text(root)
        self.assertTrue(rows[0].startswith("Opus 5.5"))
        fills = {t.get("fill") for t in root.iter(SVG + "tspan")}
        self.assertIn("#94e2d5", fills)  # catppuccin's cyan, the model's color
        self.assertEqual(root.find(SVG + "rect").get("fill"), "#1e1e2e")  # a dark terminal
        root, _said = self.export("minimal", "--theme", "light")
        self.assertEqual(root.find(SVG + "rect").get("fill"), "#fafafa")  # a light one for a light theme

    def test_columns_and_width(self):
        root, _said = self.export("default", "--width", "60")
        self.assertLessEqual(max(ccbar.text_width(r) for r in self.text(root)), 60)
        self.assertLessEqual(int(root.get("width")), round(60 * ccbar.SVG_SIZE * 0.6 + 2 * ccbar.SVG_PAD))

    def test_xml_is_escaped(self):
        ccbar.write_json(ccbar.CONF_PATH, {"lines": [ccbar.make_line([{"type": "text", "text": "<a & \"b\">"}])]})
        root, _said = self.export()
        self.assertEqual(self.text(root), ['<a & "b">'])

    def test_your_commands_are_not_run_for_the_sample(self):
        ccbar.write_json(ccbar.CONF_PATH, {"lines": [ccbar.make_line([{"type": "cmd", "command": "echo secret"},
                                                                     {"type": "py", "plugin": "mine"}])]})
        root, _said = self.export()
        self.assertEqual(self.text(root), ["‹cmd› | ‹py›"])
        with open(ccbar.LAST_INPUT, "w", encoding="utf-8") as f:
            json.dump({"session_id": "s"}, f)
        root, said = self.export("--live")  # your data: your commands run
        self.assertEqual(self.text(root), ["secret"])
        self.assertNotIn("sample", said)

    def test_the_layout_is_still_exported_as_json(self):
        path = os.path.join(self.tmp, "layout.json")
        with redirect_stdout(io.StringIO()):
            ccbar.cmd_export([path])
        with open(path, encoding="utf-8") as f:
            self.assertIn("lines", json.load(f))

    def test_mistakes(self):
        for args in (["--width", "5"], ["--width", "x"], ["--theme", "nope"], ["--bogus"], ["a", "b"]):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.export(*args)


if __name__ == "__main__":
    unittest.main()
