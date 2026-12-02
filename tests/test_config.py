import io
import json
import os
import unittest
from contextlib import redirect_stdout

from .helpers import ccbar, isolated


class Config(unittest.TestCase):
    def test_missing_or_broken_config_gives_the_default(self):
        with isolated():
            self.assertEqual(ccbar.layout_of(ccbar.load_config()), ccbar.layout_of(ccbar.DEFAULT_CONFIG))
            os.makedirs(ccbar.CONF_DIR)
            with open(ccbar.CONF_PATH, "w") as f:
                f.write("{not json")
            self.assertEqual(ccbar.layout_of(ccbar.load_config()), ccbar.layout_of(ccbar.DEFAULT_CONFIG))

    def test_legacy_french_values_are_migrated(self):
        with isolated():
            ccbar.write_json(ccbar.CONF_PATH, {"lines": [
                [{"type": "model", "glue": True}, {"type": "rule", "char": "pointillé", "title_pos": "droite"}],
                {"left": [{"type": "cost", "join": "rien", "wrap": "aucun"}]},
            ]})
            lines = ccbar.load_config()["lines"]
        self.assertEqual(lines[0]["left"][0], {"type": "model", "join": "space"})
        self.assertEqual(lines[0]["left"][1], {"type": "rule", "char": "dotted", "title_pos": "right"})
        self.assertEqual(lines[1]["left"][0], {"type": "cost", "join": "none", "wrap": "none"})
        self.assertEqual(lines[1]["center"], [])

    def test_globals_get_defaults(self):
        cfg = ccbar.normalize_config({"lines": []})
        for key, value in ccbar.GLOBAL_DEFAULTS.items():
            self.assertEqual(cfg[key], value)

    def test_pruned_drops_empty_lines(self):
        cfg = {"lines": [ccbar.make_line(), ccbar.make_line([{"type": "model"}])]}
        self.assertEqual(len(ccbar.pruned(cfg)["lines"]), 1)

    def test_every_option_has_a_label(self):
        for key, mod in ccbar.MODULES.items():
            for opt in ccbar.COMMON + mod["opts"]:
                self.assertIn(opt, ccbar.OPTS, f"{key}.{opt}")

    def test_builtin_presets_only_use_known_elements(self):
        for name in ccbar.BUILTIN_PRESETS:
            for line in ccbar.read_preset(name)["lines"]:
                for zone in ccbar.ZONES:
                    for item in line[zone]:
                        self.assertIn(item["type"], ccbar.MODULES, name)


class Settings(unittest.TestCase):
    def test_install_keeps_and_uninstall_restores_the_previous_status_line(self):
        with isolated():
            previous = {"type": "command", "command": "bash ~/.claude/statusline.sh"}
            ccbar.write_json(ccbar.SETTINGS, {"theme": "dark", "statusLine": previous})
            ccbar.install(ccbar.load_config())
            with open(ccbar.SETTINGS) as f:
                settings = json.load(f)
            self.assertTrue(ccbar.is_ours(settings["statusLine"]))
            self.assertEqual(settings["statusLine"]["refreshInterval"], 60)
            self.assertEqual(settings["theme"], "dark")
            self.assertTrue(os.path.exists(ccbar.SETTINGS + ".bak-ccbar"))
            self.assertEqual(ccbar.load_config()["previous_statusline"], previous)

            ccbar.install(ccbar.load_config())  # installing twice keeps the real previous one
            self.assertEqual(ccbar.load_config()["previous_statusline"], previous)

            with redirect_stdout(io.StringIO()):
                ccbar.cmd_uninstall()
            with open(ccbar.SETTINGS) as f:
                self.assertEqual(json.load(f)["statusLine"], previous)

    def test_saving_syncs_refresh_into_settings(self):
        with isolated():
            ccbar.install(ccbar.load_config())
            cfg = ccbar.load_config()
            cfg["refresh"] = 0
            ccbar.sync_if_installed(cfg)
            with open(ccbar.SETTINGS) as f:
                self.assertNotIn("refreshInterval", json.load(f)["statusLine"])


if __name__ == "__main__":
    unittest.main()
