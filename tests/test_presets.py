import io
import json
import os
import unittest
from contextlib import redirect_stdout

from .helpers import ccbar, isolated


def run(fn, *args):
    with redirect_stdout(io.StringIO()) as out:
        fn(list(args))
    return out.getvalue()


class Presets(unittest.TestCase):
    def test_builtin_presets_are_listed(self):
        with isolated():
            self.assertEqual([n for n, _k in ccbar.list_presets()], list(ccbar.BUILTIN_PRESETS))

    def test_save_load_delete(self):
        with isolated():
            run(ccbar.cmd_load, "minimal")
            self.assertEqual(ccbar.preset_status(ccbar.load_config()), ("minimal", False))
            run(ccbar.cmd_save, "work")
            self.assertTrue(os.path.exists(ccbar.preset_path("work")))
            self.assertEqual(ccbar.list_presets()[0], ("work", "saved"))
            with open(ccbar.preset_path("work")) as f:
                saved = json.load(f)
            self.assertNotIn("preset", saved)
            self.assertNotIn("previous_statusline", saved)

            run(ccbar.cmd_load, "sections")
            self.assertEqual(ccbar.load_config()["preset"], "sections")
            run(ccbar.cmd_load, "work")
            self.assertEqual(ccbar.layout_of(ccbar.load_config()),
                             ccbar.layout_of(ccbar.normalize_config(ccbar.read_preset("minimal"))))
            run(ccbar.cmd_delete, "work")
            self.assertNotIn("work", ccbar.saved_presets())

    def test_modified_preset_is_reported(self):
        with isolated():
            run(ccbar.cmd_load, "default")
            cfg = ccbar.load_config()
            cfg["lines"][0]["left"].pop()
            self.assertEqual(ccbar.preset_status(cfg), ("default", True))

    def test_load_keeps_an_unsaved_layout_as_autosave(self):
        with isolated():
            ccbar.write_json(ccbar.CONF_PATH, {"lines": [ccbar.make_line([{"type": "clock"}])]})
            out = run(ccbar.cmd_load, "minimal")
            self.assertIn("autosave", out)
            self.assertEqual(ccbar.read_preset("autosave")["lines"][0]["left"], [{"type": "clock"}])
            # the layout is now a preset: loading again does not overwrite the autosave
            run(ccbar.cmd_load, "default")
            self.assertEqual(ccbar.read_preset("autosave")["lines"][0]["left"], [{"type": "clock"}])

    def test_load_keeps_the_previous_status_line(self):
        with isolated():
            ccbar.write_json(ccbar.CONF_PATH, {"lines": [], "previous_statusline": {"type": "command", "command": "x"}})
            run(ccbar.cmd_load, "framed")
            self.assertEqual(ccbar.load_config()["previous_statusline"]["command"], "x")

    def test_export_and_load_a_file(self):
        with isolated() as tmp:
            run(ccbar.cmd_load, "sections")
            path = os.path.join(tmp, "shared.json")
            run(ccbar.cmd_export, path)
            run(ccbar.cmd_load, "default")
            run(ccbar.cmd_load, path)
            cfg = ccbar.load_config()
            self.assertNotIn("preset", cfg)  # a file is not a named preset
            self.assertEqual(ccbar.layout_of(cfg), ccbar.layout_of(ccbar.normalize_config(ccbar.read_preset("sections"))))

    def test_errors(self):
        with isolated() as tmp:
            for fn, args in ((ccbar.cmd_save, ["bad name"]), (ccbar.cmd_save, ["../x"]),
                             (ccbar.cmd_load, ["nope"]), (ccbar.cmd_delete, ["default"]), (ccbar.cmd_save, [])):
                with self.subTest(fn=fn.__name__, args=args), self.assertRaises(ValueError):
                    run(fn, *args)
            bad = os.path.join(tmp, "bad.json")
            with open(bad, "w") as f:
                json.dump({"no": "lines"}, f)
            with self.assertRaises(ValueError):
                ccbar.read_preset(bad)


if __name__ == "__main__":
    unittest.main()
