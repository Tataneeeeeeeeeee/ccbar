[ccbar](../README.md) · [Docs](README.md)

# Development

ccbar ships as a single file with no dependencies, `ccbar.py`, made from the modules in `src/ccbar/`; its test suite has no dependencies either (`unittest`):

```sh
python3 tools/bundle.py                  # after changing src/ccbar/: write ccbar.py again
python3 -m unittest -v                   # run the tests (on ccbar.py)
CCBAR_TEST_TARGET=src python3 -m unittest  # run them on the package, src/ccbar/
UPDATE_GOLDEN=1 python3 -m unittest      # accept rendering changes, then review tests/golden/ in the diff
python3 src/ccbar preview -s             # run ccbar from src/ccbar/, without bundling
```

## The code

**Edit `src/ccbar/`, then run `python3 tools/bundle.py`; never edit `ccbar.py` by hand.** `ccbar.py` is generated, but committed: it is what ships. `install.sh` and `ccbar update` download it from the repository, the release attaches it, the AUR and Homebrew packages and the Python package install it, Claude Code's launcher imports it, and the tests and tools use it. So it stays one complete file on `main` and in every tag, and a test and CI fail while it is not what `src/ccbar/` makes (`python3 tools/bundle.py --check`).

The modules follow what ccbar does:

- `__init__.py`: the usage text (`ccbar --help`, and the command list of the docs) and `__version__`.
- `paths.py` (where the files are), `locales/` (one translation table per language, see [Translations](#translations)), `i18n.py` (the UI's language: `_()`, `_n()`, `fmt_date()`), `style.py` (colors, themes, glyphs, ASCII mode), `helpers.py` (text width, formats, git, the render context).
- `elements.py` (the elements and their conditions), `config.py` (options and the config file), `presets.py`, `render.py` (layout and colors), `usage.py` (the usage history, budgets, trends, `ccbar usage`), `alerts.py`.
- The commands: `commands.py` (render, preview, install, save, load…), `project.py` (`.ccbar.json` and trust), `settings.py` (Claude Code's settings and the launcher), `themes.py`, `gallery.py`, `share.py`, `backup.py`, `update.py`, `completion.py`, `doctor.py`, and `cli.py` (`main()`).
- `editor/`: the visual editor. `class Editor` (`editor/editor.py`) is made of mixins, one per concern: `core.py` (state, undo, drawing, the layout screen and its keys), `input.py` (keys, escape sequences, mouse, prompts), `chrome.py` (the views, header and footer: how a view works is explained at the top of `ChromeMixin`), `inspector.py` (the inspector and the options in place), `add_dialog.py`, `themes_view.py`, `theme_editor.py`, `presets_view.py`, `usage_view.py`, `settings_view.py`, `welcome.py` and `key_list.py` (`?`). `options.py` holds the editor's texts for values and options.

Each module imports what it uses from the others by name (`from .config import load_config`), so `pyflakes src` finds a name used but defined nowhere. In `ccbar.py` the modules share one namespace: `tools/bundle.py` writes the usage text, the standard library imports once, then each module in dependency order, without the imports between them. It refuses, with the file and line, a top-level name defined in two modules, a name imported from a module that does not define it, modules that need each other while they load, and code that runs at import time (a constant, a default value, a class body) using a name defined further down. Functions may use each other in any order. A new module goes into `ORDER` in `tools/bundle.py`, which sets where it lands in the file.

### The package

`src/ccbar/` is also a package that imports and runs on its own, which is how the tests can check it directly:

- `python3 src/ccbar ARGS` runs it (`src/ccbar/__main__.py`), as does `python3 -m ccbar ARGS` with `src/` on `PYTHONPATH`, from any folder but the repository's root, where `ccbar.py` comes first. `import ccbar; ccbar.main()` works too: `__init__.py` imports `main` last. `__main__.py` and that import are left out of `ccbar.py`.
- Run that way, ccbar's own copy (`SELF`, `src/ccbar/paths.py`) is the folder `src/ccbar`: `ccbar install` writes the launcher next to it, `src/ccbar_run.py`, which imports the package, so Claude Code's command works. Update the checkout with git, not `ccbar update`.
- **No cycles at import time.** Modules cannot import each other at the top: one would find the other half loaded. When two modules need each other, the import that can wait goes inside the function that uses it, with why: `from .presets import PRESET_NAME  # here, not at the top: presets imports style`. `tools/bundle.py` refuses a cycle of imports at the top (and names the chain), drops the imports made inside functions from `ccbar.py` (they must be on lines of their own, and not alone in a block) and refuses one in a class body.

## Tests on ccbar.py and on the package

The tests run on `ccbar.py` by default, and on `src/ccbar/` with `CCBAR_TEST_TARGET=src`; CI runs both. Either way they use one `ccbar` from `tests/helpers.py`: the module `ccbar.py`, or a view of the whole package as one module (`helpers.Package`), with the names of all its modules. `helpers.RUN` is the command that runs the one under test in a process, `helpers.load()` imports another copy (one per language in `tests/test_languages.py`).

**Patch on `ccbar`, by name**: `mock.patch.object(ccbar, "CONF_PATH", path)`, `isolated()`. In the package, `from .paths import CONF_PATH` gives `config.py` its own binding, which patching `ccbar.paths` alone would miss; the view sets the name in every module that holds it, so each function reads the new value, as in `ccbar.py`. Patch a module (`ccbar.subprocess`, `"time.time"`) or a class (`ccbar.Editor`) as usual. A test about `ccbar.py` itself (how it is made, a copy of it run alone) is marked `@bundle_only` and skipped on the package.

## Checks

The snapshot tests in `tests/golden/` render every built-in preset with the sample data at several widths, at a frozen time, in UTC and in English. The editor is tested by driving it with keys against a fake curses screen (`tests/fake_curses.py`), which records what it draws. `tests/test_languages.py` runs every editor screen in every language that has a table, at 110×32, 80×24 and 60×16, and fails when a row goes past the edge, a translated text is cut without `…` or glued to the next one, the footer loses `⏎` or esc, or an English string shows; to check a new screen, add a line to its `SCENES`. `tests/test_cli_languages.py` does the same for the commands: it runs each one of its `COMMANDS` (the doctor, the lists, backup and restore, the errors of bad arguments…) in English and in each language, in isolated folders with sample data and no network, and fails on a word both outputs show, with the status line's check (`leftovers()` in `tests/test_languages.py`, which both share, with its `ALLOWED` words). Not a leftover: a word the data gave, a word the language has too, a product's name, and what `scrub()` takes out first: the usage text (`ccbar --help` stays English), commands, options, paths, URLs, file names and ids; `python3 -m tests.test_cli_languages fr` prints what each command shows. A new command or message gets a line in `COMMANDS`. CI runs the tests on Python 3.8 to 3.13, macOS and Windows, on `ccbar.py` and on the package, lints `ccbar.py`, `src/`, `tests/` and `tools/` with pyflakes, checks that `ccbar.py` and the generated docs are up to date (`tools/bundle.py --check`, `tools/docs.py --check`), checks `install.sh` with shellcheck and runs the curl installer on the commit being tested. Another workflow, every week and on the changes to `ccbar.py` or `src/`, runs the real Claude Code with ccbar as its status line (`python3 tools/claude_code_e2e.py`, which needs `claude` and pyte): it starts it in a pseudo-terminal, with a throwaway config, no account and an API address that answers nothing, reads the screen and checks that each row of the status line is where ccbar renders it, a centered row included, that Claude Code passes its width, and that its JSON still has the fields ccbar reads. A change on Claude Code's side shows up there first. The reference parts of these docs come from the code: after changing an element, an option or a command, run `python3 tools/bundle.py`, then `python3 tools/docs.py` (a test fails while they are out of date, and another checks every link between the pages). Every screenshot of these docs and of the gallery is made again by `python3 tools/screenshots.py` (or `tools/screenshots.py editor themes…` for some of them; `--list` names them). Each one is a recipe: a preview, or the editor run in a pseudo-terminal with keys sent to it, from an empty config, the built-in presets and a sample usage history, at a frozen instant, in English and UTC, with the gallery read from the checkout. So it shows nothing of yours, and running it twice gives the same files. A few of them (`TRANSLATED`: the status line, the editor, Settings and the welcome screen) are made again in each language that has a table, into `docs/screenshots/<lang>/` for [Languages](languages.md): `fr/editor` is one, `tools/screenshots.py --lang fr` makes the French ones, and a new language gets its own, which that page must show. It needs pyte, Pillow, fontTools and the DejaVu fonts. A test fails when a page shows an image with no recipe, or a screenshot is shown by no page; a new screenshot needs a line in `recipes()`.

## Translations

ccbar is written in English, and English is the source language: the code holds the English text, and each other language has a table in `src/ccbar/locales/`, `{English template: translation}`, such as `de.py` (German), `es.py` (Spanish) and `fr.py` (French).

- **In the code**, a UI text is `_()` with its English template, then the values of its placeholders as keyword arguments: `_("you have no theme named '{name}'", name=name)`. `_()` looks the template up in the table of the UI's language and fills it in with `str.format`, after the lookup, so the key never changes. A text a table lacks shows in English.
- **Placeholders** are plain names (`{name}`, `{n}`), no expressions, indexes or format specs: compute the value in the call (`pct=format(v / total * 100, ".0f")`). Braces that are text are doubled (`{{`, `}}`), in the templates and in the translations, since every text goes through `str.format`. A translation has exactly the placeholders of its template, in any order.
- **A count:** `_n("{n} match", "{n} matches", len(shown))` picks the singular or the plural as the language counts (`singular(n)` in its class: 1 in English, 0 and 1 in French) and fills in `{n}`.
- **The same English, two translations:** when one place needs another translation (French has "supprimer" in the key list but "suppr." in the footer), it gives a context, `_("delete", context="short")`, and the tables have an entry `("delete", "short")`. Use it only when a language needs it.
- **Data:** the lines of `WHATS_NEW` are English; `_(line)` shows them, and the tables translate them like the rest.
- **Values shown by name** (a color, a style, the theme `none`) keep their English name in configs; `color_label()`, `style_label()` and `theme_label()` (`style.py`) show them in the language. Where one is typed, `typed_color()`, `typed_theme()` or `typed_name()` read the English name or the shown one and give the English: a shown name that is another value's English name means that value, and `TypedNames` in `tests/test_languages.py` lists such collisions per language (none so far).
- **The language** is read once, as ccbar starts: `CCBAR_LANG`, then the `language` setting of the config (unless `auto`), then the locale (`LC_ALL`, `LC_MESSAGES`, `LANG`). The first one set decides, by its start (`fr_FR.UTF-8` is `fr`); one without a table gives English. Only that language's table is built (`strings()` is a function), so `ccbar render` does not pay for the others. Code that depends on the language goes through `language()`, its class: `fmt_date()` uses its day and month names, `ordinal()` its ordinals, `_n()` its plural.

Each language is a module of `src/ccbar/locales/` with one class, which inherits from `English` (`en.py`) and may change: `name` (how the language calls itself, shown in the settings), `dates` (day and month names, `None` to leave them to the system's locale), `capital_nouns` (`True` when nouns keep their capital inside a sentence, as in German: `lowercase()` then leaves a label as it is), `singular(n)`, `ordinal(n)`, and `strings()`, its table, grouped by the file that first uses each text.

**To add a language** (Italian here):

1. `python3 tools/i18n.py new it Italian Italiano` writes `src/ccbar/locales/it.py`: `class Italian(English)` with a table that has every entry, each with its English text and `# to translate`.
2. Add it to `LANGUAGES` in `src/ccbar/locales/__init__.py` (`from .it import Italian`, then `"it": Italian,`).
3. Translate every entry and drop its `# to translate`; set `dates`, `singular()` and `ordinal()` if the language differs from English there. Questions name the yes key as `_("y")` translates it (`(s/n)` in Spanish, `(j/n)` in German): when it is not one of `y`, `o`, `j` and `s`, add it where they are answered (`confirm()` in `editor/input.py`, the `[y/N]` prompts of `backup.py` and `share.py`); a test checks the editor's. Keep the placeholders, and keep the texts about as short as the English ones: the editor runs at 60×16.
4. `python3 tools/bundle.py`, then the tests: `python3 -m unittest tests.test_i18n tests.test_languages` (both test modes, as for any change). `tests/test_i18n.py` checks every table against the templates of the code (missing and stale entries, placeholders, formatting), and `tests/test_languages.py` runs every editor screen in each language and fails on a text cut, glued, past the edge or left in English. Look at the screens too: `CCBAR_LANG=it python3 src/ccbar`.

**When the code changes**, a new or changed English template is missing from every table: `python3 tools/i18n.py` says how many entries each language misses, `python3 tools/i18n.py check fr` lists them (and the stale ones), and `python3 tools/i18n.py update fr` writes them into the table with their English text, marked `# to translate`, and drops the stale ones. A test fails until each is translated.

## The site

The docs are also a website, https://ethanvertforest.fr/ccbar/, generated from the repository by `tools/site.py` (standard library only): the home page from the README (its feature list, install and getting started), one page per `docs/*.md` with `docs/README.md` as the index, the gallery from `presets/index.json`, `presets/themes/index.json` and their screenshots, and the changelog. The version in the footer is `__version__`.

```sh
python3 tools/site.py                 # after changing the docs, the README, the gallery or the changelog
python3 tools/site.py --check         # what a test and CI run
python3 tools/site.py --build         # a preview in build/site/, with the screenshots: open build/site/index.html
python3 -m http.server -d build/site  # or serve it, at http://localhost:8000/
```

- **What is committed:** the pages in `site/` with `404.html`, `sitemap.xml`, `robots.txt` and `.htaccess` (generated: never edit them, a test fails while they differ from what `tools/site.py` writes), and `site/assets/`, written by hand: `site.css`, `site.js` (the copy button, the docs menu on a phone, where you are in "on this page"; every page works without it) and the fonts, with `og.png` (made by `tools/screenshots.py`). The screenshots are not copied into `site/`: the pages point at their paths in the repository (`docs/screenshots/…`, `presets/screenshots/…`), and `--build DIR` copies the ones they show next to them.
- **Markdown:** a small converter for what the docs use (headings, paragraphs, lists, fenced code, tables, inline code, bold and italics, links, images). Headings get GitHub's ids, so `docs/editor.md#settings` and `editor.html#settings` lead to the same place. Links are rewritten: a page of the docs to its page, `../README.md` to the home page, `../presets/` to the gallery, `CHANGELOG.md` to the changelog, any other file of the repository to GitHub. Every link is relative, as the site lives in a sub-folder and opens from disk too.
- **Checks:** `--check` (and `tests/test_site.py`) fail when `site/` is out of date, or a page shows an image that does not exist, links to a page, file or anchor that does not, uses an absolute path, loads anything from another site, or has an image without alt text. A new page of `docs/` gets its page on its own; it is listed in the docs nav in the order of `docs/README.md`.
- **Search engines and link previews:** each page has a description (a docs page's is its line in the docs index), its canonical URL, Open Graph and Twitter tags and a `theme-color`, all on one base, `BASE` in `tools/site.py` (`https://ethanvertforest.fr/ccbar/`). The picture of a link preview is `site/assets/og.png`, 1200×630: the home page's title over the framed status line, made by `python3 tools/screenshots.py og` (committed, like the screenshots). `tools/site.py` also writes `sitemap.xml` (every page), `robots.txt` (which names it: crawlers only read the one at the root of the host, so the web site's own `robots.txt` should name `https://ethanvertforest.fr/ccbar/sitemap.xml` too), and `404.html`, which the server shows for a missing URL of the site at any depth, so its links are absolute paths (`/ccbar/…`, the one page that has them; the check reads them as the root's). The server is told by `site/.htaccess`, `ErrorDocument 404 /ccbar/404.html`: Apache applies an `.htaccess` to its folder and the folders under it only, so it changes nothing for the rest of the web site. In a preview (from disk or `http.server`) the 404 page's links lead nowhere: they need the site at `/ccbar/`.
- **Fonts:** Inter and JetBrains Mono, both under the SIL Open Font License (their licences are in `site/assets/fonts/`), subset to Latin and the symbols the docs use and served by the site itself: no page makes a request to another site. A character they lack falls back to the system's fonts.

### Uploading it

`.github/workflows/site.yml` builds the site from the tag and uploads it by FTP on each release tag (`v*`), and by hand: **Actions › Site › Run workflow**, on `main` or a tag, or `gh workflow run site.yml --ref main` (it builds the ref you choose). It never runs on a pull request. It uploads as the [Portfolio](https://github.com/Tataneeeeeeeeeee/Portfolio) repository does the rest of the web site, with the same action ([FTP-Deploy-Action](https://github.com/SamKirkland/FTP-Deploy-Action) v4.3.5, pinned to its commit), plain FTP on port 21 and the same four secrets.

It reads these repository secrets: create them in **Settings › Secrets and variables › Actions › New repository secret** of this repository, with **the same values as in the Portfolio repository**. A release tag pushed before they exist leaves a warning and uploads nothing; a run by hand fails, naming the ones missing.

| Secret | Value |
| --- | --- |
| `FTP_SERVER` | the FTP server of the hosting (for OVH: the FTP server of the FTP-SSH tab) |
| `FTP_USERNAME` | the FTP login |
| `FTP_PASSWORD` | its password |
| `FTP_SERVER_DIR` | the web site's root folder on the server, the Portfolio's value (such as `www/`) |

The site goes into the `ccbar/` folder of that root (`www/ccbar/`, served as https://ethanvertforest.fr/ccbar/): the workflow adds `ccbar/` to `FTP_SERVER_DIR`, unless the value already ends with it. It refuses a value with `..`, `~`, a `.` inside it or anything but letters, digits, `.`, `_`, `-` and `/` (`python3 tools/site.py --deploy-dir www/` prints the folder it would use).

**What the upload deletes.** Only files the site no longer has, and only in `ccbar/`. The action keeps a record of what it uploaded, `.ftp-deploy-sync-state.json`, in the folder it uploads to, and deletes what that record lists and the new build lacks; it never lists the server to decide (and `dangerous-clean-slate`, which would empty the folder, is never set). So:

- ccbar's upload changes nothing outside `ccbar/`, and inside it never deletes a file it did not put there.
- The Portfolio's upload keeps its own record at the root, which lists only the Portfolio's files: it never deletes `ccbar/`, as long as the Portfolio repository has no `ccbar` folder of its own and does not set `dangerous-clean-slate`.

CI runs this upload, with the same pinned action, against an FTP server on the runner: a fake Portfolio deployed at a root, the site uploaded into its `ccbar/` with `FTP_SERVER_DIR` set to the root and then to `root/ccbar`, a page and a folder dropped from the site and deleted from `ccbar/` only, and the Portfolio deploying again without touching `ccbar/`. Nothing secret is printed: the secrets reach the action through `with:` and the check before it through its environment.

## Releasing

1. Bump `__version__` in `src/ccbar/__init__.py`, run `python3 tools/bundle.py`, and turn `## [Unreleased]` in `CHANGELOG.md` into `## [X.Y.Z] - date`.
2. Merge to `main`, then tag it: `git tag vX.Y.Z && git push origin vX.Y.Z`.
3. The release workflow checks that `ccbar.py` is up to date and that the tag matches its `__version__`, and publishes a GitHub release with the changelog section, `ccbar.py`, `install.sh` and the Python package (sdist and wheel). The site workflow uploads the [site](#the-site) of that tag.
4. Packages: `packaging/update.sh X.Y.Z` writes the new version and checksum into the AUR `PKGBUILD` (and its `.SRCINFO`) and the Homebrew formula. Copy `packaging/aur/PKGBUILD` and `.SRCINFO` to the AUR repository `ssh://aur@aur.archlinux.org/ccbar.git`, and `packaging/homebrew/ccbar.rb` to `Formula/ccbar.rb` in a `homebrew-ccbar` repository. PyPI: once pypi.org trusts `release.yml` (trusted publisher, project `ccbar-statusline`, environment `pypi`), set the repository variable `PYPI_PUBLISH` to `true` and each release is published there too.
