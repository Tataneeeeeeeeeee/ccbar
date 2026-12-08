"""tools/screenshots.py: every image the pages show has a recipe and exists, and every screenshot is shown."""
import importlib.util
import os
import time
import unittest
from unittest import mock

from .helpers import ROOT

spec = importlib.util.spec_from_file_location("ccbar_screenshots", os.path.join(ROOT, "tools", "screenshots.py"))
shots = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shots)


class Screenshots(unittest.TestCase):
    def test_every_image_has_a_recipe_and_a_page(self):
        self.assertEqual(shots.problems(), [])

    def test_what_the_check_finds(self):
        real = shots.shown()
        extra = dict(real, **{"docs/screenshots/new.png": ["docs/editor.md"]})
        unused = {k: v for k, v in real.items() if k != "docs/screenshots/trends.png"}
        with mock.patch.object(shots, "shown", return_value=extra):
            found = shots.problems()
        self.assertIn("docs/screenshots/new.png (shown in docs/editor.md) has no recipe in tools/screenshots.py", found)
        self.assertIn("docs/screenshots/new.png (shown in docs/editor.md) does not exist: python3 tools/screenshots.py", found)
        with mock.patch.object(shots, "shown", return_value=unused):
            self.assertEqual(shots.problems(), ["docs/screenshots/trends.png is shown by no page"])

    def test_images_in_the_pages(self):
        used = shots.shown()
        self.assertEqual(used["docs/screenshots/editor.png"], ["README.md", "docs/editor.md"])
        self.assertIn("presets/themes/screenshots/ember.png", used)

    def test_the_gallery_has_a_recipe_each(self):
        names = shots.recipes()
        for name in ("gallery-zen", "gallery-powerline", "theme-ember"):
            self.assertIn(name, names)

    def test_a_few_in_every_language(self):
        names = shots.recipes()
        self.assertEqual(shots.languages(), ["de", "es", "fr"])
        self.assertEqual(names["editor"][0], "docs/screenshots/editor.png")  # English keeps its paths
        self.assertEqual(names["fr/editor"][0], "docs/screenshots/fr/editor.png")
        for lang in shots.languages():
            for name in shots.TRANSLATED:
                self.assertEqual(names[f"{lang}/{name}"][0], shots.localized(names[name][0], lang))
        self.assertEqual(len(names), len(shots.english()) + 3 * len(shots.TRANSLATED))

    def test_the_check_covers_the_languages(self):
        real = shots.shown()
        self.assertEqual(real["docs/screenshots/de/welcome.png"], ["docs/languages.md"])
        unused = {k: v for k, v in real.items() if k != "docs/screenshots/es/editor-settings.png"}
        with mock.patch.object(shots, "shown", return_value=unused):
            self.assertEqual(shots.problems(), ["docs/screenshots/es/editor-settings.png is shown by no page"])

    def test_choosing_the_language(self):
        self.assertEqual(shots.chosen(["--lang", "fr"]), [f"fr/{n}" for n in shots.TRANSLATED])
        self.assertEqual(shots.chosen(["--lang", "fr,de", "editor"]), ["fr/editor", "de/editor"])
        self.assertEqual(shots.chosen(["editor", "fr/welcome"]), ["editor", "fr/welcome"])
        self.assertEqual(shots.chosen(["--lang", "en"]), list(shots.english()))
        self.assertEqual(shots.chosen([]), list(shots.recipes()))
        for bad in (["--lang", "ja"], ["--lang"]):
            with self.assertRaises(SystemExit):
                shots.chosen(bad)

    def test_a_language_recipe_speaks_it(self):
        def line(lang):
            with shots.Env(lang) as env:
                self.assertEqual(env.vars["CCBAR_LANG"], lang)
                env.setup(preset="framed")
                return env.preview()
        english = line("en")
        self.assertIn("(in 1h", english)
        french = line("fr")
        self.assertIn("(dans 1h", french)
        self.assertNotIn("(in ", french)  # nothing of the English left
        for lang in ("de", "es"):
            self.assertNotEqual(line(lang), english)

    def test_sample_history(self):
        h = shots.sample_history("/home/x")
        days = h["days"]
        self.assertEqual(len(days), 20)
        for day in days:  # nothing on weekends
            self.assertLess(time.strptime(day, "%Y-%m-%d").tm_wday, 5)
        today = time.strftime("%Y-%m-%d", time.gmtime(shots.NOW))
        self.assertEqual(days[today], 5.89)
        self.assertEqual(sorted(h["projects"]), [os.path.join("/home/x", p) for p in ("notes", "work/api", "work/my-app")])
        self.assertAlmostEqual(sum(m[today] for m in h["models"].values()), 5.89, places=1)


if __name__ == "__main__":
    unittest.main()


def load_screenshot():
    """tools/screenshot.py, or None without pyte, Pillow, fontTools or the DejaVu fonts (CI has none of them)."""
    try:
        spec = importlib.util.spec_from_file_location("ccbar_screenshot", os.path.join(ROOT, "tools", "screenshot.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    except (ImportError, SystemExit):
        return None


@unittest.skipUnless(load_screenshot(), "needs pyte, Pillow, fontTools and the DejaVu fonts")
class Drawing(unittest.TestCase):
    def test_underline(self):
        import tempfile
        from PIL import Image
        shot = load_screenshot()
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "u.png")
            shot.screenshot("\x1b[4mab\x1b[0m cd", 10, out)
            img = Image.open(out).convert("RGB")
        pad, bar = 22 * shot.S, 30 * shot.S
        y = bar + pad - 6 * shot.S + shot.ASC + 2 * shot.S  # the underline's row, under the first text row

        def lit(col):  # some pixel of that row, in cell `col`, drawn in the text's color
            return any(img.getpixel((pad + col * shot.CW + dx, y)) == shot.FG for dx in range(shot.CW))
        self.assertTrue(lit(0) and lit(1))  # "ab", underlined
        self.assertFalse(lit(3) or lit(4))  # "cd", not
