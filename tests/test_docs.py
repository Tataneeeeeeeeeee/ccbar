"""The docs: the parts written from the code are up to date, every link between the pages leads somewhere, and each
translation (docs/fr/, README.fr.md) translates its English page as it is now."""
import glob
import shutil
import tempfile
import importlib.util
import os
import re
import unittest

from .helpers import ROOT, bundle_only, ccbar

spec = importlib.util.spec_from_file_location("ccbar_docs", os.path.join(ROOT, "tools", "docs.py"))
docs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(docs)

TRANSLATED = [os.path.join(ROOT, "README.fr.md")] + sorted(glob.glob(os.path.join(ROOT, "docs", "fr", "*.md")))
PAGES = [os.path.join(ROOT, "README.md"), os.path.join(ROOT, "CHANGELOG.md")] \
    + sorted(glob.glob(os.path.join(ROOT, "docs", "*.md"))) + sorted(glob.glob(os.path.join(ROOT, "presets", "**", "README.md"), recursive=True)) \
    + TRANSLATED
LINK = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)\)")


def slug(heading):
    """GitHub's anchor for a heading."""
    text = re.sub(r"[`*]", "", heading.strip().lower())
    return re.sub(r"[^\w\- ]", "", text).replace(" ", "-")


def anchors(path):
    with open(path, encoding="utf-8") as f:
        text = re.sub(r"```.*?```", "", f.read(), flags=re.S)
    return {slug(m.group(1)) for m in re.finditer(r"^#+ (.+)$", text, re.M)}


@bundle_only  # tools/docs.py writes the docs from ccbar.py
class Generated(unittest.TestCase):
    def test_up_to_date(self):
        stale = [os.path.relpath(p, ROOT) for p in docs.stale()]
        self.assertEqual(stale, [], "run python3 tools/docs.py")

    def test_every_element_and_command(self):
        with open(os.path.join(ROOT, "docs", "elements.md"), encoding="utf-8") as f:
            text = f.read()
        for kind in ccbar.MODULES:
            self.assertIn(f"\n### {kind}\n", text)
        for key in ccbar.OPTS:
            if any(key in m["opts"] for m in ccbar.MODULES.values()) or key in ccbar.COMMON:
                self.assertIn(f"| `{key}` |", text)
        with open(os.path.join(ROOT, "docs", "commands.md"), encoding="utf-8") as f:
            self.assertIn("ccbar doctor", f.read())

    def test_a_missing_block_is_an_error(self):
        with self.assertRaises(ValueError):
            docs.updated("# Elements\n", {"elements": docs.elements})

    def test_element_count_in_the_readme(self):
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
            self.assertIn(f"**{len(ccbar.MODULES)} elements**", f.read())
        with open(os.path.join(ROOT, "README.fr.md"), encoding="utf-8") as f:
            self.assertIn(f"**{len(ccbar.MODULES)} éléments**", f.read())

    def test_the_french_reference_uses_the_uis_words(self):
        """docs/fr/elements.md shows each element's name, description and option labels as the French UI does."""
        fr = docs.ccbar_in("fr")
        with open(os.path.join(ROOT, "docs", "fr", "elements.md"), encoding="utf-8") as f:
            text = f.read()
        for kind, mod in fr.MODULES.items():
            self.assertIn(f"\n### {kind}\n\n**{mod['name']}** : ", text)
        self.assertIn("| `hide` | Ordre de masquage si étroit | un nombre entier | `0` |", text)
        self.assertIn("**Modèle** : Nom du modèle", text)
        with open(os.path.join(ROOT, "docs", "fr", "commands.md"), encoding="utf-8") as f:
            self.assertIn(docs.commands(), f.read())  # ccbar --help stays English


class Links(unittest.TestCase):
    def test_links_lead_somewhere(self):
        for page in PAGES:
            with open(page, encoding="utf-8") as f:
                text = re.sub(r"```.*?```", "", f.read(), flags=re.S)
            for target in LINK.findall(text):
                if re.match(r"[a-z]+:", target):
                    continue
                with self.subTest(page=os.path.relpath(page, ROOT), link=target):
                    path, _, anchor = target.partition("#")
                    full = os.path.normpath(os.path.join(os.path.dirname(page), path)) if path else page
                    self.assertTrue(os.path.exists(full), "no such file")
                    if anchor and full.endswith(".md"):
                        self.assertIn(anchor, anchors(full), "no such heading")

    def test_the_docs_are_linked(self):
        for folder in (os.path.join(ROOT, "docs"), os.path.join(ROOT, "docs", "fr")):
            with open(os.path.join(folder, "README.md"), encoding="utf-8") as f:
                index = f.read()
            for page in glob.glob(os.path.join(folder, "*.md")):
                if not page.endswith("README.md"):
                    self.assertIn(f"({os.path.basename(page)})", index)

    def test_a_translation_links_to_translations(self):
        """A French page links to the French version of a page that has one, not to the English (its anchors are
        the French headings'): only the pages that stay English (development.md) are linked in English."""
        for page in TRANSLATED:
            with open(page, encoding="utf-8") as f:
                text = re.sub(r"```.*?```", "", f.read(), flags=re.S)
            text = re.sub(r"\[English\]\([^)]*\)", "", text)  # the link to the English page, atop each one
            for target in LINK.findall(text):
                path = os.path.normpath(os.path.join(os.path.dirname(page), target.partition("#")[0]))
                rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
                with self.subTest(page=os.path.relpath(page, ROOT), link=target):
                    if rel == "README.md" or re.fullmatch(r"docs/[\w-]+\.md", rel):
                        twin = "README.fr.md" if rel == "README.md" else "docs/fr/" + rel[5:]
                        self.assertFalse(os.path.exists(os.path.join(ROOT, twin)), f"link to {twin} instead")

    def test_translated_screenshots(self):
        """A French page shows the French screenshot of a view when there is one (docs/screenshots/fr/)."""
        for page in TRANSLATED:
            with open(page, encoding="utf-8") as f:
                text = f.read()
            for src in re.findall(r"!\[[^\]]*\]\(([^)\s]+)\)", text):
                path = os.path.normpath(os.path.join(os.path.dirname(page), src))
                french = os.path.join(os.path.dirname(path), "fr", os.path.basename(path))
                with self.subTest(page=os.path.relpath(page, ROOT), image=src):
                    if os.path.basename(os.path.dirname(path)) == "screenshots":
                        self.assertFalse(os.path.exists(french), f"show {os.path.relpath(french, ROOT)} instead")


class Translations(unittest.TestCase):
    """Each translated page records the version of the English page it translates; a change to the English page
    makes it stale until someone updates the translation and records it (python3 tools/docs.py --translated)."""

    def test_every_translation_is_up_to_date(self):
        self.assertEqual(docs.stale_translations(git=False), [])

    def test_every_page_is_translated(self):
        """Every page of the docs has its French page, but development.md (for contributors: in English), and
        none translates a page that does not exist."""
        pages = docs.translations()
        english = {"README.md"} | {"docs/" + os.path.basename(p) for p in glob.glob(os.path.join(ROOT, "docs", "*.md"))}
        self.assertEqual(set(pages.values()), english - {"docs/development.md"})
        self.assertEqual(sorted(pages), sorted(os.path.relpath(p, ROOT).replace(os.sep, "/") for p in TRANSLATED))

    def test_tu_not_vous(self):
        """The French UI says tu: so do the French docs."""
        for page in TRANSLATED:
            with open(page, encoding="utf-8") as f:
                text = re.sub(r"```.*?```|`[^`]*`", "", f.read(), flags=re.S)
            with self.subTest(os.path.relpath(page, ROOT)):
                self.assertNotRegex(text, r"(?i)\b(vous|votre|vos)\b")

    def test_the_version_leaves_out_the_generated_parts(self):
        text = "# Elements\n\nSome text.\n\n<!-- generated: elements -->\n| a |\n<!-- end generated -->\nMore.\n"
        regenerated = text.replace("| a |", "| a |\n| b |")
        self.assertEqual(docs.version(text), docs.version(regenerated))
        self.assertEqual(docs.version(text), docs.version(text.replace("\n", "\r\n")))  # a Windows checkout
        self.assertNotEqual(docs.version(text), docs.version(text.replace("Some text", "Other text")))

    def test_a_changed_english_page_makes_its_translation_stale(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "docs", "fr"))
            for path in ("docs/usage.md", "docs/fr/usage.md"):
                shutil.copyfile(os.path.join(ROOT, *path.split("/")), os.path.join(tmp, *path.split("/")))
            self.assertEqual(docs.stale_translations(tmp, git=False), [])
            with open(os.path.join(tmp, "docs", "usage.md"), "a", encoding="utf-8") as f:
                f.write("\nA new paragraph.\n")
            out = docs.stale_translations(tmp, git=False)
            self.assertEqual(len(out), 1)
            self.assertIn("docs/fr/usage.md is behind docs/usage.md", out[0])
            self.assertIn("python3 tools/docs.py --translated docs/fr/usage.md", out[0])
            docs.mark_translated("docs/fr/usage.md", tmp)  # once the translation is updated
            self.assertEqual(docs.stale_translations(tmp, git=False), [])
            with open(os.path.join(tmp, "docs", "fr", "usage.md"), encoding="utf-8") as f:
                self.assertEqual(f.read().count("<!-- translated from docs/usage.md: source "), 1)
            # a page without its header, or naming another page, is caught too
            with open(os.path.join(tmp, "docs", "fr", "usage.md"), "w", encoding="utf-8") as f:
                f.write("# Usage\n")
            self.assertIn("must start with <!-- translated from docs/usage.md", docs.stale_translations(tmp, git=False)[0])
            with open(os.path.join(tmp, "docs", "fr", "extra.md"), "w", encoding="utf-8") as f:
                f.write("x")
            self.assertIn("docs/fr/extra.md translates docs/extra.md, which does not exist",
                          docs.stale_translations(tmp, git=False))


if __name__ == "__main__":
    unittest.main()
