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
HTML = site.html_pages(PAGES)  # PAGES has sitemap.xml, robots.txt and .htaccess too


def _index(*path):
    import json
    with open(os.path.join(ROOT, "presets", *path, "index.json"), encoding="utf-8") as f:
        return [e["name"] for e in json.load(f)]


INDEX = {"presets": _index(), "themes": _index("themes")}


def _gallery_items():
    from .helpers import ccbar
    return [("preset", "ccbar load ", "built-in", list(ccbar.BUILTIN_PRESETS)),
            ("preset", "ccbar load gallery/", "gallery", INDEX["presets"]),
            ("theme", "ccbar theme use ", "built-in", list(ccbar.THEMES)),
            ("theme", "ccbar theme add gallery/", "gallery", INDEX["themes"])]


GALLERY_ITEMS = _gallery_items()  # (kind, its command but the name, where from, names)


def md(text, link=lambda href, image: href):
    return site.Markdown(text, link).html()


class UpToDate(unittest.TestCase):
    def test_site_is_up_to_date(self):
        self.assertEqual(site.stale(PAGES), [], "run python3 tools/site.py")

    def test_no_problem(self):
        self.assertEqual(PROBLEMS, [])

    def test_every_doc_has_a_page(self):
        for lang in site.LANGS:
            folder = os.path.join(ROOT, "docs", *([lang] if lang != "en" else []))
            for f in os.listdir(folder):
                if f.endswith(".md"):
                    self.assertIn(site.doc_page(f[:-3], lang), PAGES)
            for page in ("index.html", "gallery.html", "changelog.html", "404.html", "search-index.js", ".htaccess"):
                self.assertIn(site.prefix(lang) + page, PAGES)

    def test_version_and_footer(self):
        version = site.version(ROOT)
        for page, text in HTML.items():
            with self.subTest(page):
                self.assertIn(f"ccbar {version} · ", text)
                self.assertIn('<a href="https://ethanvertforest.fr/">ethanvertforest.fr</a>', text)
                self.assertIn(f'<html lang="{site.lang_of(page)}">', text)
                self.assertIn('<main id="main">', text)

    def test_the_gallery_has_every_preset_and_theme(self):
        """Built-in and of the gallery, each with its command, and no screenshot: the previews are text."""
        from .helpers import ccbar
        for page in ("gallery.html", "fr/gallery.html"):
            gallery = PAGES[page]
            with self.subTest(page):
                for kind, cmd, source, names in GALLERY_ITEMS:
                    for name in names:
                        self.assertIn(f"$ </span>{cmd}{name}</code>", gallery)
                        cid = name if kind == "preset" else "theme-" + name
                        self.assertRegex(gallery, f'<li class="g-card {kind}" id="{cid}" data-source="{source}"')
                self.assertNotIn("<img", gallery)
                self.assertEqual(gallery.count('<li class="g-card preset"'), len(ccbar.BUILTIN_PRESETS) + len(INDEX["presets"]))
                self.assertEqual(gallery.count('<li class="g-card theme"'), len(ccbar.THEMES) + len(INDEX["themes"]))

    def test_existing_anchors_keep_working(self):
        """A link to docs/x.md#anchor works on GitHub: the same anchor exists on the site's page."""
        from .test_docs import anchors
        for lang in site.LANGS:
            for name, shown in site.doc_pages(ROOT, lang):
                if shown != lang:
                    continue
                page = site.doc_page(name, lang)
                ids = set(re.findall(r' id="([^"]+)"', PAGES[page]))
                with self.subTest(page):
                    self.assertLessEqual(anchors(os.path.join(ROOT, *site.doc_source(name, lang).split("/"))), ids)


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
        for page, text in HTML.items():
            with self.subTest(page):
                if site.is_404(page):  # served at any depth: absolute paths, in /ccbar/, only
                    self.assertNotRegex(text, r'(src|href)="(?!/ccbar/|#|https://)')
                else:  # relative links only: the site is in /ccbar/ and opens from disk too
                    self.assertNotRegex(text, r'(src|href)="/(?!/)')
                self.assertNotRegex(text, r'<(script|img)[^>]+(src|href)="(https?:)?//')
                self.assertNotRegex(text, r'<link (?!rel="(canonical|alternate)")[^>]*href="(https?:)?//')
                self.assertNotIn("fonts.googleapis", text)

    def test_the_404_page_links_relative_or_elsewhere(self):
        """The 404 page needs absolute paths in /ccbar/: a relative one, or one outside /ccbar/, is caught."""
        out = self.found({"404.html": '<a href="docs/index.html">a</a><a href="/other/x.html">b</a>'
                                      '<a href="/ccbar/nope.html">c</a><a href="/ccbar/docs/themes.html#nope">d</a>'})
        out = [p for p in out if p.startswith("404.html")]
        self.assertTrue(any("docs/index.html: the 404 page is served at any depth" in p for p in out), out)
        self.assertTrue(any("/other/x.html: the 404 page" in p for p in out), out)
        self.assertTrue(any("/ccbar/nope.html leads nowhere" in p for p in out), out)
        self.assertTrue(any("no #nope in docs/themes.html" in p for p in out), out)
        self.assertEqual(self.found({"404.html": '<a href="/ccbar/">home</a><a href="#t" id="t">x</a>'}), [])

    def test_canonical_and_open_graph(self):
        page = PAGES["gallery.html"]
        self.assertEqual(self.found({"gallery.html": page.replace('<meta property="og:image"', '<meta property="x"')}),
                         ["gallery.html: no og:image"])
        out = self.found({"gallery.html": page.replace('ccbar/gallery.html"', 'ccbar/changelog.html"')})
        self.assertIn("gallery.html: canonical is https://ethanvertforest.fr/ccbar/changelog.html, not "
                      "https://ethanvertforest.fr/ccbar/gallery.html", out)


class Sharing(unittest.TestCase):
    """What search engines and link previews read: canonical URLs, Open Graph and Twitter tags, the sitemap, the 404."""

    def test_one_base(self):
        self.assertEqual(site.BASE, "https://ethanvertforest.fr/ccbar/")
        self.assertEqual(site.BASE_PATH, "/ccbar/")
        self.assertEqual(site.canonical("index.html"), site.BASE)
        self.assertEqual(site.canonical("docs/index.html"), site.BASE + "docs/")
        self.assertEqual(site.canonical("docs/editor.html"), site.BASE + "docs/editor.html")

    def test_every_page_has_its_tags(self):
        for page, text in HTML.items():
            with self.subTest(page):
                self.assertRegex(text, r'<meta name="description" content="[^"]{30,200}">')
                self.assertIn('<meta name="theme-color" content="#101113">', text)
                if site.is_404(page):
                    self.assertIn('<meta name="robots" content="noindex">', text)
                    self.assertNotIn("canonical", text)
                    self.assertNotIn("og:", text)
                    continue
                url = site.canonical(page)
                self.assertIn(f'<link rel="canonical" href="{url}">', text)
                self.assertIn(f'<meta property="og:url" content="{url}">', text)
                title = re.search(r"<title>(.*?)</title>", text).group(1)
                description = re.search(r'<meta name="description" content="([^"]*)">', text).group(1)
                for key in ("og:title", "twitter:title"):
                    self.assertRegex(text, f'<meta (property|name)="{key}" content="{re.escape(title)}">')
                for key in ("og:description", "twitter:description"):
                    self.assertRegex(text, f'<meta (property|name)="{key}" content="{re.escape(description)}">')
                for key in ("og:image", "twitter:image"):
                    self.assertRegex(text, f'<meta (property|name)="{key}" content="{site.BASE}assets/og.png">')
                self.assertIn('<meta name="twitter:card" content="summary_large_image">', text)
                self.assertIn('<meta property="og:image:width" content="1200">', text)

    def test_the_descriptions(self):
        """The docs pages are described by their line in the docs index; no two pages share a description."""
        found = {page: re.search(r'<meta name="description" content="([^"]*)">', text).group(1)
                 for page, text in HTML.items()}
        self.assertEqual(found["docs/editor.html"], "The editor, in the ccbar docs: keys and mouse, element options, "
                         "show from a value, show only if, color thresholds, narrow terminals.")
        self.assertTrue(found["index.html"].startswith("Build your own Claude Code status line"))
        self.assertEqual(len(set(found.values())), len(found))

    def test_the_picture(self):
        """og.png is made by tools/screenshots.py (recipe "og"), 1200x630 and small."""
        spec = importlib.util.spec_from_file_location("ccbar_screenshots", os.path.join(ROOT, "tools", "screenshots.py"))
        shots = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(shots)
        self.assertEqual(shots.recipes()["og"][0], "site/" + site.OG_IMAGE[0])
        path = os.path.join(ROOT, "site", *site.OG_IMAGE[0].split("/"))
        self.assertEqual(site.image_size(path), (1200, 630))
        self.assertLess(os.path.getsize(path), 80_000)

    def test_the_sitemap(self):
        import xml.etree.ElementTree as ET
        ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
        urls = [u.text for u in ET.fromstring(PAGES["sitemap.xml"].encode()).iter(ns + "loc")]
        self.assertEqual(urls, [site.canonical(p) for p in HTML if not site.is_404(p)])
        self.assertEqual(len(urls), len(HTML) - len(site.LANGS))  # a 404 page per language
        self.assertIn(site.BASE + "docs/themes.html", urls)
        self.assertIn(site.BASE + "fr/docs/themes.html", urls)
        self.assertIn(site.BASE + "fr/", urls)
        self.assertIn(f"Sitemap: {site.BASE}sitemap.xml", PAGES["robots.txt"].splitlines())

    def test_the_htaccess_only_sets_the_404_page(self):
        """Apache applies ccbar/.htaccess to ccbar/ and below only; it sets nothing but the 404 page there, by path
        (a URL would make Apache redirect, and the status would not be 404)."""
        lines = [line for line in PAGES[".htaccess"].splitlines() if line.strip() and not line.startswith("#")]
        self.assertEqual(lines, ["ErrorDocument 404 /ccbar/404.html"])
        self.assertIn(site.NOT_FOUND, PAGES)
        lines = [line for line in PAGES["fr/.htaccess"].splitlines() if line.strip() and not line.startswith("#")]
        self.assertEqual(lines, ["ErrorDocument 404 /ccbar/fr/404.html"])  # fr/ and below: the French one
        self.assertIn("fr/" + site.NOT_FOUND, PAGES)


class Languages(unittest.TestCase):
    """The site in each language: English at the root, French in fr/, each page linking to itself in the other."""

    def test_every_page_has_the_switch(self):
        b = site.Builder(ROOT)
        for page, text in HTML.items():
            lang = site.lang_of(page)
            switch = re.search(r'<span class="langs" role="group" aria-label="[^"]+">(.*?)</span></nav>', text).group(1)
            with self.subTest(page):
                self.assertIn(f'<span aria-current="true" lang="{lang}">{lang}</span>', switch)
                for other in site.LANGS:
                    if other == lang:
                        continue
                    twin = b.twins(page).get(other, site.prefix(other) + "index.html")
                    href = re.search(f'<a href="([^"]+)" hreflang="{other}"', switch).group(1)
                    self.assertEqual(site.target(page, href), twin if not site.is_404(page) else twin)

    def test_alternates(self):
        en, fr = PAGES["docs/editor.html"], PAGES["fr/docs/editor.html"]
        for text in (en, fr):
            self.assertIn('<link rel="alternate" hreflang="en" href="https://ethanvertforest.fr/ccbar/docs/editor.html">', text)
            self.assertIn('<link rel="alternate" hreflang="fr" href="https://ethanvertforest.fr/ccbar/fr/docs/editor.html">', text)
            self.assertIn('<link rel="alternate" hreflang="x-default" href="https://ethanvertforest.fr/ccbar/docs/editor.html">', text)
        self.assertIn('<meta property="og:locale" content="fr_FR">', fr)
        self.assertIn('<meta property="og:locale:alternate" content="en_US">', fr)
        self.assertIn('<link rel="canonical" href="https://ethanvertforest.fr/ccbar/fr/">', PAGES["fr/index.html"])
        # a page only English has: no alternate, and the switch leads to the French docs' home
        dev = PAGES["docs/development.html"]
        self.assertNotIn('rel="alternate"', dev)
        self.assertIn('<a href="../fr/index.html" hreflang="fr" lang="fr" aria-label="Français">fr</a>', dev)

    def test_the_french_nav_links_to_the_english_development_page(self):
        nav = re.search(r'<nav class="docnav".*?</nav>', PAGES["fr/docs/usage.html"], re.S).group(0)
        self.assertIn('<a href="../../docs/development.html" hreflang="en">développement', nav)
        self.assertIn("(en anglais)", nav)
        self.assertIn('<a href="editor.html">éditeur</a>', nav)

    def test_no_english_left_in_the_french_chrome(self):
        english = ["Skip to the content", "on this page", "Read the docs", "search the docs", "Link to this section",
                   "made by", "Table: ", "docs menu", "Previous and next pages", "sample data", "Page not found",
                   "Made a good one?", "Copy the command", "Results"]
        for page, text in HTML.items():
            if site.lang_of(page) != "fr":
                continue
            with self.subTest(page):
                text = re.sub(r'<div lang="en">.*?</div>\n</article>', "", text, flags=re.S)  # the changelog itself
                text = re.sub(r"<pre\b.*?</pre>", "", text, flags=re.S)  # code: ccbar --help stays English
                for words in english:
                    self.assertNotIn(words, text)

    def test_english_content_is_marked(self):
        """What stays English on a French page (the changelog, the gallery's descriptions) says so to a screen reader."""
        self.assertIn('<div lang="en">', PAGES["fr/changelog.html"])
        self.assertRegex(PAGES["fr/gallery.html"], r'<p lang="en">[^<]+</p>')

    def test_the_french_404(self):
        text = PAGES["fr/404.html"]
        self.assertIn('<html lang="fr">', text)
        self.assertIn('href="/ccbar/fr/docs/index.html"', text)
        self.assertIn('href="/ccbar/assets/site.css"', text)
        self.assertIn('<a href="/ccbar/404.html" hreflang="en"', text)

    def test_a_wrong_alternate_or_locale_is_caught(self):
        page = PAGES["fr/gallery.html"]
        out = site.problems(dict(PAGES, **{"fr/gallery.html": page.replace('content="fr_FR"', 'content="en_US"')
                                           .replace('hreflang="fr" href="https://ethanvertforest.fr/ccbar/fr/gallery.html"',
                                                    'hreflang="fr" href="https://ethanvertforest.fr/ccbar/fr/nope.html"')}))
        self.assertIn("fr/gallery.html: og:locale is en_US, not fr_FR", out)
        self.assertTrue(any("alternate fr: https://ethanvertforest.fr/ccbar/fr/nope.html is not a page" in p for p in out), out)


class Demo(unittest.TestCase):
    """The home page's terminal: every step of ccbar demo, drawn from ccbar's own output."""

    @classmethod
    def setUpClass(cls):
        home = PAGES["index.html"]
        cls.figure = re.search(r'<figure class="term demo".*?</figure>', home, re.S).group(0)
        # {kind: (columns, lines, frames)}: ccbar demo 92 columns wide, and as narrow as a phone
        cls.screens = {kind: (int(cols), int(lines), re.findall(r'<pre class="demo-frame"[^>]*>(.*?)</pre>', body, re.S))
                       for kind, lines, cols, body in re.findall(
                           r'<div class="demo-screen (\w+)" style="--lines:(\d+);--cols:(\d+)">(.*?)</div></div>',
                           cls.figure, re.S)}
        cls.frames = cls.screens["wide"][2]

    @staticmethod
    def text(fragment):
        """The frame's text as the terminal shows it: a bar's box is its blocks again."""
        def blocks(m):
            return "█" * int(m.group(1) or 1)
        return site.plain(re.sub(r'<i class="b"(?: style="width:(\d+)ch")?></i>', blocks, fragment))

    def test_a_frame_per_preset_and_theme(self):
        from .helpers import ccbar
        self.assertEqual(sorted(self.screens), ["narrow", "wide"])
        self.assertEqual((self.screens["wide"][0], self.screens["narrow"][0]), (site.DEMO_COLUMNS, site.DEMO_COLUMNS_NARROW))
        for kind, (_cols, _lines, frames) in self.screens.items():
            names = [re.match(r"<b>([^<]+)</b>", f).group(1) for f in frames]
            self.assertEqual(names[0], "framed")  # first, and the one shown without motion
            self.assertEqual(sorted(names), sorted(list(ccbar.BUILTIN_PRESETS) + list(ccbar.THEMES)))
            for frame, name in zip(frames, names):
                with self.subTest(kind=kind, name=name):
                    self.assertIn("built-in preset" if name in ccbar.BUILTIN_PRESETS else "built-in theme", frame)
            self.assertIn(f'--n:{len(frames)}"', self.figure)
            self.assertTrue(self.text(frames[0]).rstrip().endswith(f"1/{len(frames)} · sample data"))

    def test_the_frames_are_as_tall_as_each_other_and_fit(self):
        for kind, (cols, lines, frames) in self.screens.items():
            for frame in frames:
                with self.subTest(kind=kind, frame=frame[:40]):
                    self.assertEqual(frame.count("\n") + 1, lines)
                    for row in self.text(frame).split("\n"):  # nothing cut by the edge of the terminal
                        self.assertLessEqual(site.cells(row), cols, row)

    def test_the_status_lines_are_ccbar_demos(self):
        """Each frame shows the rows ccbar demo prints for its step, at the same width, instant and language."""
        import contextlib
        import io
        from unittest import mock
        from .helpers import ccbar, frozen_time, isolated, plain
        for kind, (cols, _lines, frames) in self.screens.items():
            out = io.StringIO()
            opts = dict(presets=True, themes=True, delay=0, loop=False, gallery=False)
            with isolated(), frozen_time(), mock.patch.dict(os.environ, {"COLUMNS": str(cols)}), \
                    contextlib.redirect_stdout(io.StringIO()):
                ccbar.run_demo(opts, out=out, tty=False)
            printed = plain(out.getvalue())
            for frame in frames:
                rows = self.text(frame).split("\n")
                with self.subTest(kind=kind, step=rows[0]):
                    body = [r for r in rows[3:-1] if r.strip()]
                    self.assertTrue(body)
                    self.assertIn("\n".join(body), printed)
                    self.assertIn(rows[0] + "\n" + rows[1] + "\n", printed)  # name, where it comes from, description

    def test_readable_on_a_phone(self):
        """The 92 columns show where their text is 11px or more; under that, the narrow frames, 11px or more on a
        360px screen; only one of them shows at a time."""
        with open(os.path.join(ROOT, "site", "assets", "site.css"), encoding="utf-8") as f:
            css = f.read()
        query = re.search(r"@container \(max-width: (\d+)px\) \{(.*?)\n\}", css, re.S)
        self.assertIsNotNone(query)
        self.assertIn(".demo-screen.wide { display: none; }", query.group(2))
        self.assertIn(".demo-screen.narrow { display: block; }", query.group(2))
        self.assertRegex(css, r"\.demo-screen\.narrow \{ display: none;")

        def text_px(figure, cols):  # the font size site.css gives the frames in a figure that wide
            dpad = min(22, max(10, 0.024 * figure))
            return (figure - 2 * dpad - 2) / (cols * 0.6)
        self.assertGreaterEqual(text_px(int(query.group(1)) + 1, site.DEMO_COLUMNS), 11)
        self.assertGreaterEqual(text_px(360 - 2 * 20, site.DEMO_COLUMNS_NARROW), 11)  # --pad is 20px on a phone

    def test_the_french_frames_are_ccbar_demo_in_french(self):
        """The French home page plays ccbar demo as it shows in French: labels, descriptions and status lines."""
        import contextlib
        import io
        import tempfile as tf
        from unittest import mock
        from .helpers import frozen_time, isolated, load, plain
        figure = re.search(r'<figure class="term demo".*?</figure>', PAGES["fr/index.html"], re.S).group(0)
        screens = {kind: (int(cols), re.findall(r'<pre class="demo-frame"[^>]*>(.*?)</pre>', body, re.S))
                   for kind, cols, body in re.findall(
                       r'<div class="demo-screen (\w+)" style="--lines:\d+;--cols:(\d+)">(.*?)</div></div>', figure, re.S)}
        self.assertEqual({k: (c, len(f)) for k, (c, f) in screens.items()},
                         {k: (c, len(f)) for k, (c, _l, f) in self.screens.items()})
        with tf.TemporaryDirectory() as home:
            fr = load("ccbar_site_fr", {"CCBAR_LANG": "fr", "CCBAR_HOME": os.path.join(home, "ccbar"), "HOME": home})
            for kind, (cols, frames) in screens.items():
                out = io.StringIO()
                opts = dict(presets=True, themes=True, delay=0, loop=False, gallery=False)
                with isolated(fr), frozen_time(), mock.patch.dict(os.environ, {"COLUMNS": str(cols)}), \
                        contextlib.redirect_stdout(io.StringIO()):
                    fr.run_demo(opts, out=out, tty=False)
                printed = plain(out.getvalue())
                for frame in frames:
                    rows = self.text(frame).split("\n")
                    with self.subTest(kind=kind, step=rows[0]):
                        self.assertRegex(rows[0], "(preset|thème) fourni$")
                        self.assertIn(rows[0] + "\n" + rows[1] + "\n", printed)
                        self.assertIn("\n".join(r for r in rows[3:-1] if r.strip()), printed)
                        self.assertTrue(rows[-1].endswith(" · données d'exemple"))

    def test_no_motion_and_no_js_needed(self):
        with open(os.path.join(ROOT, "site", "assets", "site.css"), encoding="utf-8") as f:
            css = f.read()
        reduced = re.search(r"@media \(prefers-reduced-motion: reduce\) \{(.*?)\n\}", css, re.S).group(1)
        self.assertIn(".demo-strip { animation: none; }", reduced)
        self.assertIn('<div class="demo-win" aria-hidden="true">', self.figure)  # the caption says what it shows
        self.assertIn("<figcaption>", self.figure)
        self.assertIn('<label for="demo-pause"', self.figure)
        self.assertNotIn("<script", self.figure)

    def test_ansi(self):
        fg, bg = site.TERM_FG, site.TERM_BG
        row, = site.ansi_html("a\x1b[31mb\x1b[1mc\x1b[0m\x1b[38;5;173md\x1b[0m\x1b[38;2;1;2;3me\x1b[39m"
                              "\x1b[2mf\x1b[22m\x1b[7mg\x1b[0m\x1b]8;;https://x.y/\x07h\x1b]8;;\x07", fg, bg)
        self.assertEqual(row, 'a<span style="color:#e06c75">b</span><span style="color:#e06c75;font-weight:700">c</span>'
                              '<span style="color:#d7875f">d</span><span style="color:#010203">e</span>'
                              '<span style="color:#868a8f">f</span><span style="color:#1e2127;background:#dcdfe4">g</span>h')

    def test_symbols_keep_their_cell(self):
        self.assertEqual(site.cell_text("a ▰▰▱ 5h ↻ <b>"), 'a <i class="g" style="width:3ch">▰▰▱</i> 5h '
                                                         '<i class="g">↻</i> &lt;b&gt;')
        self.assertEqual(site.cell_text("██░"), '<i class="b" style="width:2ch"></i><i class="g">░</i>')
        self.assertEqual(site.cells("界a"), 3)

    def test_the_colors_are_the_screenshots(self):
        import ast
        with open(os.path.join(ROOT, "tools", "screenshot.py"), encoding="utf-8") as f:
            tree = ast.parse(f.read())
        found = {}
        for node in tree.body:
            if isinstance(node, ast.Assign):
                for t in node.targets:
                    pairs = isinstance(t, ast.Tuple) and isinstance(node.value, ast.Tuple)
                    names = [e.id for e in t.elts] if pairs else [getattr(t, "id", None)]
                    values = node.value.elts if pairs else [node.value]
                    for n, v in zip(names, values):
                        if n in ("PALETTE", "BG", "FG", "LIGHT_BG", "LIGHT_FG"):
                            found[n] = ast.literal_eval(v)
        self.assertEqual(found["PALETTE"], site.PALETTE)
        self.assertEqual((found["BG"], found["FG"]), (site.TERM_BG, site.TERM_FG))
        self.assertEqual((found["LIGHT_BG"], found["LIGHT_FG"]), (site.LIGHT_BG, site.LIGHT_FG))


class Gallery(unittest.TestCase):
    """The gallery's previews: each preset rendered once, its colors left as names, each theme a class of the page
    that gives the names their shades; gallery.js recolors a preview by changing its class."""

    @classmethod
    def setUpClass(cls):
        cls.page = PAGES["gallery.html"]
        style = re.search(r"<style>\n(.*?)\n</style>", cls.page, re.S).group(1)
        cls.themes = {name: dict(re.findall(r"(--[\w-]+):(#[0-9a-f]{6})", body))
                      for name, body in re.findall(r"^\.th-([\w-]+)\{([^}]*)\}$", style, re.M)}
        cls.cards = {cid: body for cid, body in re.findall(r'<li class="g-card [^"]*" id="([^"]+)"(.*?)</li>', cls.page, re.S)}

    @staticmethod
    def palette(name):
        """A theme as ccbar reads it: a built-in's name, or a gallery theme's palette."""
        import json
        from .helpers import ccbar
        if name in ccbar.THEMES:
            return name
        with open(os.path.join(ROOT, "presets", "themes", name + ".json"), encoding="utf-8") as f:
            palette, problems = ccbar.check_theme(json.load(f))
        assert not problems, problems
        return palette

    @staticmethod
    def layout(name):
        import json
        from .helpers import ccbar
        if name in ccbar.BUILTIN_PRESETS:
            return ccbar.BUILTIN_PRESETS[name]
        with open(os.path.join(ROOT, "presets", name + ".json"), encoding="utf-8") as f:
            return json.load(f)

    @staticmethod
    def drawn(text, light):
        """ccbar's output as tools/screenshot.py draws it: per row, [(character, color, background, bold)]."""
        fg, bg = (site.LIGHT_FG, site.LIGHT_BG) if light else (site.TERM_FG, site.TERM_BG)
        rows = []
        for line in text.rstrip("\n").split("\n"):
            row = []
            for chunk, state in site.sgr_runs(line):
                f, b = state["fg"] or fg, state["bg"] or bg
                if state["dim"]:
                    f = site.mix(f, b, 0.45)
                row += [(ch, f, b, state["bold"]) for ch in chunk]
            rows.append(row)
        return rows

    @staticmethod
    def shown(pre, theme):
        """A preview's rows as a browser shows them in a theme (its custom properties): what site.css does with the
        classes and the custom properties, per character."""
        rgb = site.rgb
        rows = []
        for line in pre.split("\n"):
            row = []
            for m in re.finditer(r'<span(?: class="([^"]*)")?(?: style="([^"]*)")?>(.*?)</span>|((?:[^<]|<i [^>]*>[^<]*</i>)+)', line):
                cls = (m.group(1) or "").split()
                props = dict(p.split(":") for p in (m.group(2) or "").split(";") if p)
                f, b = rgb(theme["--t-fg"]), rgb(theme["--t-bg"])
                for c in cls:
                    if c.startswith("f-"):
                        f = rgb(theme["--c-" + c[2:]])
                    elif c.startswith("k-"):
                        b = rgb(theme["--c-" + c[2:]])
                f, b = rgb(props.get("--f", "")) or f, rgb(props.get("--k", "")) or b
                if "d" in cls:
                    f = site.mix(f, b, 0.45)
                text = re.sub(r'<i class="b"(?: style="width:(\d+)ch")?></i>', lambda n: "█" * int(n.group(1) or 1),
                              m.group(3) if m.group(4) is None else m.group(4))
                row += [(ch, f, b, "o" in cls) for ch in site.plain(text)]
            rows.append(row)
        return rows

    def test_every_preset_in_every_theme_is_ccbars(self):
        """Each preset, at each width, shown in each theme (the class gallery.js gives it) has the characters, colors,
        backgrounds and bold of ccbar's own render in that theme, as the screenshots draw it: the shades of the
        theme's names, the 16 and 256 colors of a name it leaves to the terminal, a layout's hex colors unchanged."""
        import json
        from .helpers import ccbar, frozen_time, isolated
        themes = [name for _k, _c, _s, names in GALLERY_ITEMS[2:] for name in names]
        self.assertEqual(sorted(self.themes), sorted(themes))
        checked = 0
        with isolated(), frozen_time():
            data = ccbar.sample_data()
            for _kind, _cmd, _source, names in GALLERY_ITEMS[:2]:
                for name in names:
                    body = self.cards[name]
                    self.assertIn('class="pv th-none"', body)  # its own theme: none, without JS
                    pres = {int(w): pre for w, pre in re.findall(r'<div class="pv-[wn]" style="--cols:(\d+)">(.*?)</div>', body, re.S)}
                    self.assertEqual(sorted(pres), sorted(site.GALLERY_WIDTHS))
                    cfg = ccbar.apply_layout({}, ccbar.without_commands(self.layout(name)))
                    for theme in themes:
                        palette = self.palette(theme)
                        white = site.rgb(ccbar.theme_palette(palette).get("white") or "")
                        light = bool(white) and sum(white) < 3 * 128
                        for width, pre in pres.items():
                            text = ccbar.render_text(data, dict(cfg, theme=palette, width=width), json.dumps(data), True)
                            with self.subTest(preset=name, theme=theme, width=width):
                                self.assertEqual(self.shown(pre, self.themes[theme]), self.drawn(text, light))
                            checked += 1
        self.assertEqual(checked, len(themes) * 2 * sum(len(n) for _k, _c, _s, n in GALLERY_ITEMS[:2]))

    def test_the_themes_cards(self):
        """A theme's card: its 19 shades, then the default layout in it, as narrow as a phone (the cards are)."""
        from .helpers import ccbar
        default = re.search(r'<div class="pv-n"[^>]*>.*?</div>', self.cards["default"], re.S).group(0)
        for name in self.themes:
            body = self.cards["theme-" + name]
            with self.subTest(name):
                swatches = re.search(rf'<div class="sw th-{name}" role="img" aria-label="([^"]+)">(.*?)</div>', body)
                self.assertEqual(swatches.group(1), f"The 19 colors of {name}")
                self.assertEqual(re.findall(r'<i class="k-([\w]+)" title="\1"></i>', swatches.group(2)), ccbar.THEMEABLE)
                self.assertIn(f'<div class="pv th-{name}" role="img" aria-label="The {name} theme', body)
                self.assertIn(default, body)
                self.assertNotIn('class="pv-w"', body)

    def test_the_shades(self):
        """none leaves the names to the terminal: the 16 colors for the 8 basic ones and gray, the 256 for the
        others (claude is 173); a light theme is shown in a light terminal; a name a theme does not shade keeps
        its base's."""
        none = self.themes["none"]
        self.assertEqual(none["--c-red"], site.hexcolor(site.PALETTE["red"]))
        self.assertEqual(none["--c-gray"], site.hexcolor(site.PALETTE["brightblack"]))
        self.assertEqual(none["--c-claude"], site.hexcolor(site.xterm(173)))
        self.assertEqual(none["--c-claude"], "#d7875f")
        self.assertEqual((none["--t-bg"], none["--t-fg"]), (site.hexcolor(site.TERM_BG), site.hexcolor(site.TERM_FG)))
        self.assertEqual(self.themes["nord"]["--c-red"], "#bf616a")
        for light in ("light", "paper"):
            self.assertEqual(self.themes[light]["--t-bg"], site.hexcolor(site.LIGHT_BG))
        self.assertEqual(self.themes["dracula"]["--t-bg"], site.hexcolor(site.TERM_BG))

    def test_preview_rows(self):
        """A name is a class (f- its text, k- its background), a hex color a value, d dim, o bold; a style the
        previews do not draw is refused."""
        names = ["red", "navy"]
        mark = "%d;%d;%d" % tuple((site.MARK + 1).to_bytes(3, "big"))
        red = "%d;%d;%d" % tuple(site.MARK.to_bytes(3, "big"))
        row, = site.preview_rows(f"a\x1b[38;2;{red}m\x1b[48;2;{mark}m\x1b[1mb\x1b[0m\x1b[38;2;255;136;0m\x1b[2mc\x1b[0m▰", names)
        self.assertEqual(row, 'a<span class="f-red k-navy o">b</span><span class="d" style="--f:#ff8800">c</span>'
                              '<i class="g">▰</i>')
        with self.assertRaises(ValueError):
            site.preview_rows("\x1b[7mreversed\x1b[0m", names)

    def test_the_css_shades_every_name(self):
        from .helpers import ccbar
        with open(os.path.join(ROOT, "site", "assets", "site.css"), encoding="utf-8") as f:
            css = f.read()
        for letter, prop in (("f", "--f"), ("k", "--k")):
            rules = re.findall(rf"\.{letter}-([\w]+) \{{ {prop}: var\(--c-([\w]+)\); \}}", css)
            self.assertEqual([a for a, b in rules if a == b], ccbar.THEMEABLE)
            self.assertEqual(len(rules), len(ccbar.THEMEABLE))
        for theme in self.themes.values():
            self.assertEqual(sorted(theme), sorted(["--t-bg", "--t-fg"] + ["--c-" + n for n in ccbar.THEMEABLE]))

    def test_light(self):
        """The page stays light: no picture, the status lines are text (sizes in the docs: python3 tools/site.py)."""
        import gzip
        for page in ("gallery.html", "fr/gallery.html"):
            raw = PAGES[page].encode("utf-8")
            with self.subTest(page):
                self.assertLess(len(raw), 150_000)
                self.assertLess(len(gzip.compress(raw)), 15_000)

    def test_without_js_and_the_words(self):
        """The filters and pickers are hidden without JS (every card shows, each preset in its own theme); the
        words gallery.js shows are the page's, in its language; gallery.js has none of its own."""
        with open(os.path.join(ROOT, "site", "assets", "gallery.js"), encoding="utf-8") as f:
            js = f.read()
        read = {"data-" + k for k in re.findall(r'word\("([\w-]+)"\)', js)}
        self.assertEqual(read, {"data-shown-one", "data-shown-many", "data-shown-zero", "data-colors-pick",
                                "data-preset-alt-theme", "data-try-theme"})
        for lang in site.LANGS:
            page = PAGES[site.prefix(lang) + "gallery.html"]
            t = site.TEXT[lang]
            with self.subTest(lang):
                tools = re.search(r'<div class="g-tools" id="g-tools" hidden ([^>]*)>(.*?)\n</div>\n</section>', page, re.S)
                self.assertIsNotNone(tools)
                for attr in read:
                    self.assertIn(f'{attr}="{site.esc(t[attr[5:].replace("-", " ")])}"', tools.group(1))
                self.assertIn(f'<script src="{"../" if lang != "en" else ""}assets/gallery.js" defer></script>', page)
                self.assertEqual(len(re.findall(r'<button type="button" class="tab" data-(kind|source)="[^"]*" aria-pressed="(true|false)">', tools.group(2))), 6)
                self.assertEqual(re.findall(r'<option value="([\w-]+)">', tools.group(2)), sorted(self.themes, key=list(self.themes).index))
                self.assertIn('<p class="sr-only" role="status" aria-live="polite"></p>', tools.group(2))
                self.assertRegex(page, r'<p class="wrap g-none" hidden>')
                for key in ("shown one", "shown many", "shown zero", "colors pick", "try theme", "colors own"):
                    self.assertNotIn(f'"{t[key]}"', js)
        node = shutil.which("node")
        if node:
            import subprocess
            out = subprocess.run([node, "--check", os.path.join(ROOT, "site", "assets", "gallery.js")],
                                 capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)

    def test_french(self):
        """The French gallery: its chrome and the built-ins' descriptions in French (ccbar's), the status lines as
        ccbar renders them in French, the gallery's descriptions English and marked so."""
        page = PAGES["fr/gallery.html"]
        cards = dict(re.findall(r'<li class="g-card [^"]*" id="([^"]+)"(.*?)</li>', page, re.S))
        self.assertIn('<span class="g-src built-in">fourni</span>', cards["framed"])
        self.assertIn("<p>Tout dans un cadre", cards["framed"])
        self.assertRegex(cards["zen"], r'<p lang="en">One quiet line')
        self.assertRegex(cards["theme-ember"], r'<p lang="en">Warm shades')
        self.assertNotIn('lang="en"', cards["theme-nord"])
        self.assertNotEqual(re.search(r'<div class="pv-w".*?</div>', cards["default"], re.S).group(0),
                            re.search(r'<div class="pv-w".*?</div>', self.cards["default"], re.S).group(0))


class CopyButtons(unittest.TestCase):
    """A copy button on every command of the gallery, the install command and every code block of the docs, the
    home page and the changelog: hidden in the page, shown by site.js where the Clipboard API is."""

    @staticmethod
    def button(label, lang="en"):
        """The button, in the language lang (marked with it: it can stand in English content)."""
        mark = f' lang="{lang}"' if lang != "en" else ""
        return (f'<button type="button" class="copy" aria-label="{site.esc(site.TEXT[lang][label])}"{mark} hidden>'
                f'{site.esc(site.TEXT[lang]["copy"])}</button>')

    def test_every_code_block_has_one(self):
        blocks = 0
        for page, text in HTML.items():
            button = self.button("copy_code", site.lang_of(page))
            with self.subTest(page):
                text = re.sub(r'<figure class="term demo".*?</figure>', "", text, flags=re.S)  # the demo is no code
                pres = re.findall(r"<pre\b[^>]*>", text)
                wrapped = re.findall(r'<div class="copyable"><pre tabindex="0"><code[^>]*>.*?</code></pre>(<button[^>]*>[^<]*</button>)</div>',
                                     text, re.S)
                self.assertEqual(len(wrapped), len(pres))
                self.assertEqual(set(wrapped) | {button}, {button})
                blocks += len(pres)
        self.assertGreater(blocks, 20)
        self.assertIn('<div class="copyable"><pre', PAGES["docs/commands.html"])

    def test_every_command_of_the_gallery_and_the_install_command(self):
        commands = [cmd + name for _kind, cmd, _source, names in GALLERY_ITEMS for name in names]
        for lang in site.LANGS:
            button = self.button("copy_command", lang)
            gallery = PAGES[site.prefix(lang) + "gallery.html"]
            for cmd in commands + ["ccbar share my-bar"]:
                with self.subTest(lang=lang, cmd=cmd):
                    self.assertRegex(gallery, r'<code class="cmd[^"]*"><span class="ps" aria-hidden="true">\$ </span>'
                                     + re.escape(cmd) + "</code>" + re.escape(button) + "</div>")
            self.assertEqual(gallery.count('class="copy"'), len(commands) + 1)
            self.assertRegex(PAGES[site.prefix(lang) + "index.html"],
                             r'<div class="install">\n<span class="ps" aria-hidden="true">\$</span>'
                             r"<code>curl [^<]+ \| sh</code>\n" + re.escape(button))

    def test_the_live_region_and_the_words(self):
        """One live region on each page with a button, which has the words site.js shows; site.js has none of its
        own, so that the site can be translated in tools/site.py."""
        with open(os.path.join(ROOT, "site", "assets", "site.js"), encoding="utf-8") as f:
            js = f.read()
        read = set(re.findall(r'getAttribute\("(data-[\w-]+)"\)', js))
        self.assertEqual(read, {"data-copied", "data-copied-status", "data-copy-failed", "data-copy-failed-status"})
        for page, text in HTML.items():
            with self.subTest(page):
                regions = re.findall(r'<p class="sr-only" id="copy-status" role="status" aria-live="polite"([^>]*)></p>', text)
                self.assertEqual(len(regions), 1 if 'class="copy"' in text else 0)
                self.assertEqual(text.count('class="copy"'), text.count('class="copy" aria-label="'))
                self.assertEqual(text.count('class="copy"'), len(re.findall(r'<button type="button" class="copy"[^>]* hidden>', text)))
                for attr in read if regions else ():
                    key = attr[5:].replace("-", "_")
                    self.assertIn(f'{attr}="{site.esc(site.TEXT[site.lang_of(page)][key])}"', regions[0])
        for lang in site.LANGS:
            for key in ("copy", "copy_command", "copy_code", "copied", "copied_status", "copy_failed", "copy_failed_status"):
                self.assertNotIn(f'"{site.TEXT[lang][key]}"', js)

    def test_the_script(self):
        with open(os.path.join(ROOT, "site", "assets", "site.js"), encoding="utf-8") as f:
            js = f.read()
        self.assertIn("navigator.clipboard && navigator.clipboard.writeText", js)  # else the buttons stay hidden
        self.assertIn('querySelectorAll(".ps")', js)  # copied without the prompt
        self.assertIn(r'.replace(/\n+$/, "")', js)  # and without a trailing newline
        self.assertNotIn("execCommand", js)
        node = shutil.which("node")
        if node:
            import subprocess
            out = subprocess.run([node, "--check", os.path.join(ROOT, "site", "assets", "site.js")],
                                 capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)

    def test_not_in_the_search_index(self):
        """The index has the text of the docs, without the buttons' word after each code block."""
        import json
        index = json.loads(re.search(r"^ccbarSearchIndex\((.*)\);$", PAGES["search-index.js"], re.M).group(1))
        commands = next(body for _p, hid, _h, body in index["sections"] if hid == "commands-and-configuration")
        self.assertIn("ccbar path print the config file path A folder of its own", commands)


class Search(unittest.TestCase):
    """The search index of the docs (search-index.js) and the box that uses it (assets/search.js)."""

    @staticmethod
    def load(lang):
        import json
        text = PAGES[site.prefix(lang) + "search-index.js"]
        index = json.loads(re.search(r"^ccbarSearchIndex\((.*)\);$", text, re.M).group(1))
        return index, [(index["pages"][p][0], hid, heading, body) for p, hid, heading, body in index["sections"]]

    @classmethod
    def setUpClass(cls):
        cls.index, cls.sections = cls.load("en")

    def test_every_heading_of_the_docs_in_order(self):
        for lang in site.LANGS:
            index, sections = self.load(lang)
            pages = [site.doc_page(n, lang) for n, shown in site.doc_pages(ROOT, lang) if shown == lang]
            want = []
            for page in pages:
                article = re.search(r'<article class="prose">(.*)</article>', PAGES[page], re.S).group(1)
                for hid, inner in re.findall(r'<h[1-6] id="([^"]+)">(.*?)<a class="hash"', article, re.S):
                    want.append((page, hid, site.plain(inner)))
            with self.subTest(lang):
                self.assertEqual([s[:3] for s in sections], want)
                self.assertEqual([p for p, _t in index["pages"]], pages)

    def test_each_language_searches_its_own_docs(self):
        """The French box loads the French index (fr/search-index.js), which has the French docs only."""
        _index, sections = self.load("fr")
        self.assertTrue(all(page.startswith("fr/docs/") for page, *_ in sections))
        bodies = {f"{p}#{h}": b for p, h, _x, b in sections}
        self.assertIn("lance ccbar doctor", bodies["fr/docs/troubleshooting.html#dépannage"])
        self.assertIn('data-index="fr/search-index.js"', PAGES["fr/docs/editor.html"])
        self.assertIn('data-index="search-index.js"', PAGES["docs/editor.html"])
        self.assertIn('data-none="Rien dans la doc pour « {query} »"', PAGES["fr/gallery.html"])

    def test_every_anchor_exists(self):
        for page, hid, heading, _body in self.sections:
            with self.subTest(f"{page}#{hid}"):
                self.assertIn(page, PAGES)
                self.assertRegex(PAGES[page], f'<h[1-6] id="{re.escape(hid)}">')
                self.assertNotIn("#", heading)  # the heading's link is not part of it

    def test_the_text(self):
        bodies = {f"{p}#{h}": b for p, h, _x, b in self.sections}
        self.assertIn("run ccbar doctor", bodies["docs/troubleshooting.html#troubleshooting"])
        self.assertIn("ccbar theme add gallery/ember", bodies["docs/themes.html#colors-and-themes"])  # code too
        for key, body in bodies.items():
            with self.subTest(key):
                self.assertNotRegex(body, r"</?(a|p|code|strong|em|td|li|pre)\b|&(lt|gt|amp|quot);|\s\s")
        titles = dict(self.index["pages"])
        self.assertEqual(titles["docs/editor.html"], "The editor")

    def test_small(self):
        self.assertLess(len(PAGES["search-index.js"].encode("utf-8")), 150_000)

    def test_the_box_is_hidden_without_js(self):
        for page, text in HTML.items():
            with self.subTest(page):
                self.assertRegex(text, r'<form class="search" role="search" data-index="[^"]+"[^>]* hidden>')
                self.assertIn('role="combobox"', text)
                src = re.search(r'<script src="([^"]*assets/search\.js)" defer></script>', text).group(1)
                self.assertTrue(src.startswith("/ccbar/") if site.is_404(page) else not src.startswith("/"))

    def test_the_script(self):
        with open(os.path.join(ROOT, "site", "assets", "search.js"), encoding="utf-8") as f:
            js = f.read()
        self.assertIn('"search-index.js"', js)  # loaded from the site's root, beside the pages
        self.assertNotRegex(js, r"https?://|fetch\(|innerHTML")  # no other site; results built as nodes
        for key in ('"/"', '"ArrowDown"', '"ArrowUp"', '"Enter"', '"Escape"'):
            self.assertIn(key, js)
        node = shutil.which("node")
        if node:
            import subprocess
            out = subprocess.run([node, "--check", os.path.join(ROOT, "site", "assets", "search.js")],
                                 capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)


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
        # a French page: its own pages, the English ones it names, and the French gallery and changelog
        fr = dict(source="docs/fr/themes.md", page="fr/docs/themes.html")
        self.assertEqual(self.link("editor.md#réglages", **fr), "editor.html#réglages")
        self.assertEqual(self.link("README.md", **fr), "index.html")
        self.assertEqual(self.link("../development.md#the-site", **fr), "../../docs/development.html#the-site")
        self.assertEqual(self.link("../../README.fr.md", **fr), "../index.html")
        self.assertEqual(self.link("../../presets/", **fr), "../gallery.html")
        self.assertEqual(self.link("../../presets/themes/", **fr), "../gallery.html#themes")
        self.assertEqual(self.link("../../CHANGELOG.md", **fr), "../changelog.html")
        self.assertEqual(self.link("../screenshots/fr/editor.png", **fr), "../../docs/screenshots/fr/editor.png")
        self.assertEqual(self.link("docs/fr/usage.md", "README.fr.md", "fr/index.html"), "docs/usage.html")

    def test_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = os.path.join(tmp, "out")
            site.build(dest)
            for page in PAGES:
                self.assertTrue(os.path.isfile(os.path.join(dest, *page.split("/"))))
            self.assertTrue(os.path.isfile(os.path.join(dest, "assets", "site.css")))
            self.assertTrue(os.path.isfile(os.path.join(dest, "assets", "fonts", "OFL-Inter.txt")))
            shown = site.images(PAGES)
            self.assertIn("docs/screenshots/editor.png", shown)
            self.assertFalse([i for i in shown if i.startswith("presets/")])  # the gallery's status lines are text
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

    def test_labels_in_the_pages_language(self):
        out = site.Markdown("## Réglages\n\n| Touche | Action |\n| --- | --- |\n| a | b |", lang="fr").html()
        self.assertIn('<h2 id="réglages">Réglages<a class="hash" href="#réglages" aria-label="Lien vers cette section">', out)
        self.assertIn('aria-label="Tableau : Touche, Action"', out)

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
