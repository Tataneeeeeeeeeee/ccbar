"""The theme gallery (presets/themes/): its files, ccbar theme add gallery/NAME, ccbar share --theme,
and theme issues in the gallery workflow."""
import io
import json
import os
import shutil
import tempfile
import unittest
import urllib.parse
from contextlib import redirect_stdout
from unittest import mock

from .helpers import ROOT, ccbar, isolated, plain
from .test_share import submission

THEMES = os.path.join(ROOT, "presets", "themes")
MINE = {"base": "nord", "colors": {"claude": "#e07a5f", "cyan": "#00ffcc"}}


def theme_files():
    return sorted(f[:-5] for f in os.listdir(THEMES) if f.endswith(".json") and f != "index.json")


class Files(unittest.TestCase):
    def test_index_lists_every_theme(self):
        with open(os.path.join(THEMES, "index.json"), encoding="utf-8") as f:
            index = json.load(f)
        self.assertEqual(sorted(e["name"] for e in index), theme_files())
        for entry in index:
            self.assertTrue(entry.get("description") and entry.get("author"), entry)

    def test_themes_are_valid_and_pictured(self):
        for name in theme_files():
            with self.subTest(theme=name):
                ccbar.check_preset_name(name)
                self.assertNotIn(name, ccbar.THEMES)
                with open(os.path.join(THEMES, name + ".json"), encoding="utf-8") as f:
                    data = json.load(f)
                self.assertEqual(set(data), {"base", "colors"})
                self.assertEqual(ccbar.check_theme(data)[1], [])
                self.assertTrue(os.path.exists(os.path.join(THEMES, "screenshots", name + ".png")))

    def test_themes_pass_the_checks_of_a_submission(self):
        """Each one, proposed in an issue to a gallery without it, gets the bot's ✅, as a user's would need."""
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root)
        os.makedirs(os.path.join(root, "presets", "themes"))
        with open(os.path.join(THEMES, "index.json"), encoding="utf-8") as f:
            index = json.load(f)
        for entry in index:
            with self.subTest(theme=entry["name"]):
                with open(os.path.join(THEMES, entry["name"] + ".json"), encoding="utf-8") as f:
                    data = json.load(f)
                sub = submission.read_submission(theme_event(entry["name"], entry["description"], data), root)
                self.assertEqual(sub["problems"], [])
                self.assertEqual(sub["layout"], data)


def run(fn, *args):
    with redirect_stdout(io.StringIO()) as out:
        fn(list(args))
    return out.getvalue()


class Commands(unittest.TestCase):
    def test_add_from_the_gallery(self):
        with isolated(), mock.patch.object(ccbar, "http_get", return_value=json.dumps(MINE)) as get:
            run(ccbar.cmd_theme, "add", "gallery/dusk")
            self.assertIn("dusk", ccbar.custom_themes())
            self.assertRaises(ValueError, run, ccbar.cmd_theme, "add", "gallery/../x")
        self.assertEqual(get.call_args.args[0], f"{ccbar.GALLERY}/themes/dusk.json")

    def test_gallery_lists_the_themes(self):
        def fetch(timeout=20, url=None):
            return [("ember", "Warm")] if url == ccbar.GALLERY_THEMES else [("zen", "Calm")]
        with mock.patch.object(ccbar, "fetch_gallery", side_effect=fetch), redirect_stdout(io.StringIO()) as out:
            ccbar.cmd_gallery()
        text = plain(out.getvalue())
        self.assertLess(text.index("zen"), text.index("Themes"))
        self.assertIn("ember", text)
        self.assertIn("ccbar theme add gallery/NAME", text)

    def test_preview_in_a_theme_not_installed(self):
        out = ccbar.theme_preview(MINE)
        self.assertIn("\033[38;2;0;255;204mOpus 5.5", out)  # the model is cyan in the default layout


class Share(unittest.TestCase):
    def share(self, *args, taken=()):
        def fetch(timeout=20, url=None):
            assert url == ccbar.GALLERY_THEMES
            return [(n, "") for n in taken]
        with mock.patch.object(ccbar, "fetch_gallery", side_effect=fetch), redirect_stdout(io.StringIO()) as out:
            ccbar.cmd_share(list(args))
        return out.getvalue()

    def write(self, name, data):
        os.makedirs(ccbar.THEMES_DIR, exist_ok=True)
        ccbar.write_json(ccbar.theme_path(name), data)

    def test_share_a_theme(self):
        with isolated():
            self.write("dusk", MINE)
            out = self.share("--theme", "dusk", "-d", "Dusk colors")
        url = out.strip().splitlines()[-1]
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
        self.assertEqual((q["template"], q["title"]), (["theme.yml"], ["Theme: dusk"]))
        self.assertEqual(json.loads(q["theme"][0]), MINE)
        self.assertNotIn("layout", q)
        self.assertIn("Opus 5.5", out)  # a status line in it

    def test_refusals(self):
        with isolated():
            self.write("dusk", MINE)
            self.write("broken", {"colors": {"cyan": "nope"}})
            for args, taken, expected in ((["--theme", "nord", "-d", "x"], (), "no theme named 'nord'"),
                                          (["--theme", "nope", "-d", "x"], (), "no theme named 'nope'"),
                                          (["--theme", "broken", "-d", "x"], (), "'nope' is not a #rrggbb color"),
                                          (["--theme", "dusk", "-d", "x"], ("dusk",), "already has a theme named"),
                                          (["--theme", "dusk", "extra", "-d", "x"], (), "usage")):
                with self.subTest(args=args), self.assertRaises(ValueError) as e:
                    self.share(*args, taken=taken)
                self.assertIn(expected, str(e.exception))

    def test_no_theme_index_yet(self):
        with isolated():
            self.write("dusk", MINE)
            with mock.patch.object(ccbar, "fetch_gallery", side_effect=ValueError("HTTP Error 404: Not Found")), \
                    redirect_stdout(io.StringIO()) as out:
                ccbar.cmd_share(["--theme", "dusk", "-d", "x"])
        self.assertNotIn("could not check", out.getvalue())


BODY = """### Name

{name}

### Description

{description}

### Theme

```json
{theme}
```

### Public

- [X] This theme may be shared under the MIT license."""


def theme_event(name="dusk", description="Dusk colors", theme=None):
    body = BODY.format(name=name, description=description, theme=json.dumps(theme or MINE, indent=2))
    return {"issue": {"labels": [{"name": "theme"}], "user": {"login": "someone"}, "body": body}}


class Submissions(unittest.TestCase):
    """On a copy of the gallery, without any 'dusk' it may come to hold."""

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        shutil.copytree(os.path.join(ROOT, "presets"), os.path.join(self.root, "presets"))
        for folder in ("", "screenshots"):
            path = os.path.join(self.root, "presets", "themes", folder)
            for name in os.listdir(path) if os.path.isdir(path) else []:
                if name.startswith("dusk."):
                    os.remove(os.path.join(path, name))

    def test_a_good_one(self):
        sub = submission.read_submission(theme_event(), self.root)
        self.assertEqual((sub["kind"], sub["problems"]), ("theme", []))
        text = submission.comment(sub)
        self.assertIn("✅ `dusk` is ready for the gallery, on `nord`", text)
        self.assertIn("| cyan | `#00ffcc` |", text)
        self.assertIn("| red | `#bf616a` |", text)  # from the base

    def test_bad_ones(self):
        for ev, expected in ((theme_event(name="ember"), "already has a theme named 'ember'"),
                             (theme_event(name="nord"), "built-in theme"),
                             (theme_event(theme={"colors": {"cyan": "nope"}}), "Theme: cyan"),
                             (theme_event(theme={"base": "solar"}), "unknown base")):
            with self.subTest(expected):
                sub = submission.read_submission(ev, self.root)
                self.assertTrue(any(expected in p for p in sub["problems"]), sub["problems"])
                self.assertIn("❌ This theme", submission.comment(sub))

    def test_add(self):
        shutil.rmtree(os.path.join(self.root, "presets", "themes"))  # the first theme ever
        sub = submission.read_submission(theme_event(), self.root)
        submission.add(sub, self.root, screenshot=False)
        folder = os.path.join(self.root, "presets", "themes")
        with open(os.path.join(folder, "dusk.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), MINE)
        with open(os.path.join(folder, "index.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), [{"name": "dusk", "description": "Dusk colors", "author": "someone"}])
        with open(os.path.join(folder, "README.md"), encoding="utf-8") as f:
            self.assertIn("Dusk colors. `ccbar theme add gallery/dusk`", f.read())


if __name__ == "__main__":
    unittest.main()
