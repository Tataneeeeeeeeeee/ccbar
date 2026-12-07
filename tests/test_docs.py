"""The docs: the parts written from the code are up to date, and every link between the pages leads somewhere."""
import glob
import importlib.util
import os
import re
import unittest

from .helpers import ROOT, bundle_only, ccbar

spec = importlib.util.spec_from_file_location("ccbar_docs", os.path.join(ROOT, "tools", "docs.py"))
docs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(docs)

PAGES = [os.path.join(ROOT, "README.md"), os.path.join(ROOT, "CHANGELOG.md")] \
    + sorted(glob.glob(os.path.join(ROOT, "docs", "*.md"))) + sorted(glob.glob(os.path.join(ROOT, "presets", "**", "README.md"), recursive=True))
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
        with open(os.path.join(ROOT, "docs", "README.md"), encoding="utf-8") as f:
            index = f.read()
        for page in glob.glob(os.path.join(ROOT, "docs", "*.md")):
            if not page.endswith("README.md"):
                self.assertIn(f"({os.path.basename(page)})", index)


if __name__ == "__main__":
    unittest.main()
