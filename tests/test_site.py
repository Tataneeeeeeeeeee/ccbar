"""The documentation site (tools/site.py): site/ is up to date, its pages link only to what exists, the Markdown
converter shows the docs as GitHub does, and the upload only ever goes into a folder named ccbar."""
import importlib.util
import os
import re
import shutil
import tempfile
import unittest

from .helpers import ROOT

spec = importlib.util.spec_from_file_location("ccbar_site", os.path.join(ROOT, "tools", "site.py"))
site = importlib.util.module_from_spec(spec)
spec.loader.exec_module(site)

PAGES, PROBLEMS = site.generate()


def md(text, link=lambda href, image: href):
    return site.Markdown(text, link).html()


class UpToDate(unittest.TestCase):
    def test_site_is_up_to_date(self):
        self.assertEqual(site.stale(PAGES), [], "run python3 tools/site.py")

    def test_no_problem(self):
        self.assertEqual(PROBLEMS, [])

    def test_every_doc_has_a_page(self):
        for f in os.listdir(os.path.join(ROOT, "docs")):
            if f.endswith(".md"):
                self.assertIn("docs/" + ("index" if f == "README.md" else f[:-3]) + ".html", PAGES)
        for page in ("index.html", "gallery.html", "changelog.html"):
            self.assertIn(page, PAGES)

    def test_version_and_footer(self):
        version = site.version(ROOT)
        for page, text in PAGES.items():
            with self.subTest(page):
                self.assertIn(f"ccbar {version} · ", text)
                self.assertIn('<a href="https://ethanvertforest.fr/">ethanvertforest.fr</a>', text)
                self.assertIn('<html lang="en">', text)
                self.assertIn('<main id="main">', text)

    def test_the_gallery_has_every_preset_and_theme(self):
        import json
        gallery = PAGES["gallery.html"]
        with open(os.path.join(ROOT, "presets", "index.json"), encoding="utf-8") as f:
            for p in json.load(f):
                self.assertIn(f"ccbar load gallery/{p['name']}", gallery)
                self.assertIn(f'src="presets/screenshots/{p["name"]}.png"', gallery)
        with open(os.path.join(ROOT, "presets", "themes", "index.json"), encoding="utf-8") as f:
            for t in json.load(f):
                self.assertIn(f"ccbar theme add gallery/{t['name']}", gallery)

    def test_existing_anchors_keep_working(self):
        """A link to docs/x.md#anchor works on GitHub: the same anchor exists on the site's page."""
        from .test_docs import anchors
        for name in site.doc_pages(ROOT):
            page = "docs/" + ("index" if name == "README" else name) + ".html"
            ids = set(re.findall(r' id="([^"]+)"', PAGES[page]))
            with self.subTest(page):
                self.assertLessEqual(anchors(os.path.join(ROOT, "docs", name + ".md")), ids)


class Checks(unittest.TestCase):
    """problems() catches what would break on the site."""

    def found(self, pages):
        return site.problems(dict(PAGES, **pages))

    def test_a_missing_image(self):
        out = self.found({"docs/x.html": '<img src="screenshots/nope.png" alt="x">'})
        self.assertTrue(any("no such image" in p and "nope.png" in p for p in out), out)

    def test_a_broken_link(self):
        out = self.found({"docs/x.html": '<a href="nope.html">x</a>'})
        self.assertTrue(any("nope.html leads nowhere" in p for p in out), out)

    def test_a_missing_anchor(self):
        out = self.found({"docs/x.html": '<a href="themes.html#no-such-heading">x</a><a href="#nor-here">y</a>'})
        self.assertEqual(len([p for p in out if "no #" in p]), 2, out)

    def test_absolute_paths_and_other_sites(self):
        out = self.found({"x.html": '<a href="/ccbar/index.html">a</a><script src="https://cdn.example/x.js"></script>'
                                    '<link href="//fonts.example/css" rel="stylesheet"><img src="https://x/y.png" alt="">'})
        self.assertTrue(any("absolute" in p for p in out), out)
        self.assertEqual(len([p for p in out if "another site" in p]), 3, out)

    def test_an_image_without_alt(self):
        self.assertTrue(any("alt" in p for p in self.found({"x.html": '<img src="docs/screenshots/editor.png">'})))

    def test_a_link_to_a_missing_file_of_the_repository(self):
        b = site.Builder(ROOT)
        b.markdown("[x](../nope.py) ![y](screenshots/nope.png)", "docs/editor.md", "docs/editor.html").html()
        self.assertTrue(any("nope.py leads nowhere" in p for p in b.problems), b.problems)

    def test_the_generated_site_has_none_of_them(self):
        for page, text in PAGES.items():
            with self.subTest(page):
                self.assertNotRegex(text, r'(src|href)="/(?!/)')  # relative links only: the site is in /ccbar/
                self.assertNotRegex(text, r'<(script|link|img)[^>]+(src|href)="(https?:)?//')
                self.assertNotIn("fonts.googleapis", text)


class Links(unittest.TestCase):
    def link(self, href, source="docs/themes.md", page="docs/themes.html"):
        return site.Builder(ROOT).linker(source, page)(href, False)

    def test_rewrites(self):
        self.assertEqual(self.link("editor.md"), "editor.html")
        self.assertEqual(self.link("editor.md#settings"), "editor.html#settings")
        self.assertEqual(self.link("README.md"), "index.html")
        self.assertEqual(self.link("#the-themes-view"), "#the-themes-view")
        self.assertEqual(self.link("../README.md"), "../index.html")
        self.assertEqual(self.link("../README.md#install"), "../index.html#install")
        self.assertEqual(self.link("../CHANGELOG.md"), "../changelog.html")
        self.assertEqual(self.link("../presets/"), "../gallery.html")
        self.assertEqual(self.link("../presets/themes/"), "../gallery.html#themes")
        self.assertEqual(self.link("https://example.com/a"), "https://example.com/a")
        self.assertEqual(self.link("../LICENSE"), site.REPO + "/blob/main/LICENSE")
        self.assertEqual(self.link("../packaging/"), site.REPO + "/tree/main/packaging")
        self.assertEqual(self.link("screenshots/themes.png"), "screenshots/themes.png")
        self.assertEqual(self.link("docs/editor.md", "README.md", "index.html"), "docs/editor.html")
        self.assertEqual(self.link("presets/", "README.md", "index.html"), "gallery.html")
        self.assertEqual(self.link("docs/screenshots/editor.png", "README.md", "index.html"), "docs/screenshots/editor.png")

    def test_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = os.path.join(tmp, "out")
            site.build(dest)
            for page in PAGES:
                self.assertTrue(os.path.isfile(os.path.join(dest, *page.split("/"))))
            self.assertTrue(os.path.isfile(os.path.join(dest, "assets", "site.css")))
            self.assertTrue(os.path.isfile(os.path.join(dest, "assets", "fonts", "OFL-Inter.txt")))
            shown = site.images(PAGES)
            self.assertIn("docs/screenshots/statusline-framed.png", shown)
            self.assertIn("presets/themes/screenshots/amber.png", shown)
            for image in shown:
                self.assertTrue(os.path.isfile(os.path.join(dest, *image.split("/"))), image)
            # a folder that is not empty is not ours to replace
            with self.assertRaises(SystemExit):
                site.build(dest)

    def test_stale_and_extra_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(os.path.join(ROOT, "site"), os.path.join(tmp, "site"))
            self.assertEqual(site.stale(PAGES, tmp), [])
            with open(os.path.join(tmp, "site", "docs", "old.html"), "w") as f:
                f.write("x")
            with open(os.path.join(tmp, "site", "index.html"), "a") as f:
                f.write("x")
            self.assertEqual(site.stale(PAGES, tmp), ["index.html", "docs/old.html (no longer made)"])


class Markdown(unittest.TestCase):
    def test_headings_get_githubs_ids(self):
        out = md("# Colors and themes\n\n## The `ccbar` view!\n\n### Added\n\n### Added\n\n## [2.5.2] - 2026-12-08\n\n"
                 "[2.5.2]: https://example.com/c")
        self.assertIn('<h1 id="colors-and-themes">', out)
        self.assertIn('<h2 id="the-ccbar-view">The <code>ccbar</code> view!', out)
        self.assertIn('<h3 id="added">', out)
        self.assertIn('<h3 id="added-1">', out)
        self.assertIn('<h2 id="252---2026-12-08"><a href="https://example.com/c" rel="noopener">2.5.2</a> - 2026-12-08', out)

    def test_escaping(self):
        out = md('A <script>alert(1)</script> & "q" `<b>` and [x](javascript:"a")\n\n```\n<i>&</i>\n```')
        self.assertIn("A &lt;script&gt;alert(1)&lt;/script&gt; &amp; &quot;q&quot; <code>&lt;b&gt;</code>", out)
        self.assertIn('href="javascript:&quot;a&quot;"', out)
        self.assertIn("<pre tabindex=\"0\"><code>&lt;i&gt;&amp;&lt;/i&gt;</code></pre>", out)
        self.assertNotIn("<script>", out)

    def test_inline(self):
        out = md(r"**bold** *it* _it_ snake_case_name `a|b` model=\*opus\* [l **b**](x.md) ![alt](i.png)")
        self.assertIn("<strong>bold</strong> <em>it</em> <em>it</em> snake_case_name <code>a|b</code> model=*opus*", out)
        self.assertIn('<a href="x.md">l <strong>b</strong></a>', out)
        self.assertIn('<img src="i.png" alt="alt" loading="lazy">', out)

    def test_an_image_alone_and_a_linked_image(self):
        self.assertEqual(md("![The editor](e.png)"), '<p class="shot"><img src="e.png" alt="The editor" loading="lazy"></p>')
        self.assertIn('<a href="b.png"><img src="a.png" alt="x" loading="lazy"></a>', md("[![x](a.png)](b.png)"))

    def test_lists(self):
        out = md("- one\n  continued\n- two\n  - nested\n  - nested 2\nlazy\n\n1. first\n2. second\n\n3. third")
        self.assertIn("<ul>\n<li>one\ncontinued</li>\n<li>two\n<ul>\n<li>nested</li>\n<li>nested 2\nlazy</li>\n</ul></li>\n</ul>", out)
        self.assertIn("<ol>\n<li><p>first</p></li>", out)  # a blank line between items: a loose list
        self.assertIn("<li><p>third</p></li>\n</ol>", out)

    def test_tables(self):
        out = md("| Key | Does |\n| --- | :-: |\n| `a\\|b` | x **y** |\n| c |")
        self.assertIn('aria-label="Table: Key, Does"', out)
        self.assertIn('<th>Key</th><th style="text-align:center">Does</th>', out)
        self.assertIn('<td><code>a|b</code></td><td style="text-align:center">x <strong>y</strong></td>', out)
        self.assertIn("<tr><td>c</td><td style=\"text-align:center\"></td></tr>", out)

    def test_code_fences_and_comments(self):
        out = md("<!-- generated: x -->\n```sh\nccbar  # two spaces\n\n  indented\n```\n<!-- end generated -->\ntext")
        self.assertEqual(out, '<pre tabindex="0"><code class="language-sh">ccbar  # two spaces\n\n  indented</code></pre>\n'
                              "<p>text</p>")

    def test_links_in_paragraphs(self):
        self.assertEqual(md("See <https://a.b/c> or https://x.y/z."),
                         '<p>See <a href="https://a.b/c" rel="noopener">https://a.b/c</a> or '
                         '<a href="https://x.y/z" rel="noopener">https://x.y/z</a>.</p>')


class DeployDir(unittest.TestCase):
    """The upload deletes what the site no longer has: it only ever targets the ccbar folder of the site's root
    (FTP_SERVER_DIR, the same value as the Portfolio's), given plainly."""

    def test_the_root_gets_ccbar_added(self):
        for value, out in (("www", "www/ccbar/"), ("www/", "www/ccbar/"), (" www//site/ ", "www/site/ccbar/"),
                           ("./", "ccbar/"), (".", "ccbar/"), ("./www/", "www/ccbar/"), ("/", "/ccbar/"),
                           ("/home/u/www", "/home/u/www/ccbar/"), ("www\n", "www/ccbar/"), ("www/ccbar2", "www/ccbar2/ccbar/"),
                           ("www/ccbar/sub", "www/ccbar/sub/ccbar/"), ("www/CCBAR", "www/CCBAR/ccbar/")):
            with self.subTest(value):
                self.assertEqual(site.deploy_dir(value), out)

    def test_a_ccbar_folder_is_used_as_it_is(self):
        for value, out in (("www/ccbar", "www/ccbar/"), ("www/ccbar/", "www/ccbar/"), ("ccbar", "ccbar/"),
                           ("./ccbar/", "ccbar/"), ("/home/u/www/ccbar", "/home/u/www/ccbar/"), ("root/ccbar", "root/ccbar/")):
            with self.subTest(value):
                self.assertEqual(site.deploy_dir(value), out)

    def test_the_result_always_ends_with_ccbar(self):
        for value in ("www", "./", "/", "a/b/c", "ccbar/ccbar", "ccbar/x"):
            with self.subTest(value):
                self.assertTrue(("/" + site.deploy_dir(value)).endswith("/ccbar/"))

    def test_refused(self):
        for value in ("", "  ", "\n", "..", "../", "../www", "www/..", "www/../ccbar", "www/./ccbar", "www/.", "/./www",
                      "~", "~/www", "www/~x", "www/cc bar", "www/$x", "www;rm", "'www'", "www\\ccbar", "ftp://h/www",
                      "www/ccbar\n/..", None):
            with self.subTest(value), self.assertRaises(ValueError):
                site.deploy_dir(value)

    def test_the_command(self):
        import contextlib
        import io
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(site.main(["--deploy-dir", "www/../x"]), 2)
            self.assertEqual(site.main(["--deploy-dir", "www/"]), 0)
            self.assertEqual(site.main(["--deploy-dir", "www/ccbar"]), 0)
        self.assertIn("must be a plain path", err.getvalue())
        self.assertEqual(out.getvalue(), "www/ccbar/\nwww/ccbar/\n")

    def test_the_command_reads_the_secret_from_the_environment(self):
        import contextlib
        import io
        from unittest import mock
        out = io.StringIO()
        with mock.patch.dict(os.environ, {"FTP_SERVER_DIR": "root"}), contextlib.redirect_stdout(out):
            self.assertEqual(site.main(["--deploy-dir"]), 0)
        self.assertEqual(out.getvalue(), "root/ccbar/\n")


if __name__ == "__main__":
    unittest.main()
