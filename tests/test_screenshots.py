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
