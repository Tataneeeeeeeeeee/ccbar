[ccbar](../README.md) · [Docs](README.md)

# Development

ccbar is a single file with no dependencies, and so is its test suite (`unittest`):

```sh
python3 -m unittest -v                   # run the tests
UPDATE_GOLDEN=1 python3 -m unittest      # accept rendering changes, then review tests/golden/ in the diff
```

The snapshot tests in `tests/golden/` render every built-in preset with the sample data at several widths, at a frozen time, in UTC and in English. The editor is tested by driving it with keys against a fake curses screen (`tests/fake_curses.py`), which records what it draws. `tests/test_french.py` runs every editor screen in French at 110×32, 80×24 and 60×16 and fails when a row goes past the edge, a French text is cut without `…` or glued to the next one, the footer loses `⏎` or esc, or an English string shows; to check a new screen, add a line to its `SCENES`. CI runs the tests on Python 3.8 to 3.13, macOS and Windows, lints with pyflakes, checks `install.sh` with shellcheck and runs the curl installer on the commit being tested. Another workflow, every week and on the changes to `ccbar.py`, runs the real Claude Code with ccbar as its status line (`python3 tools/claude_code_e2e.py`, which needs `claude` and pyte): it starts it in a pseudo-terminal, with a throwaway config, no account and an API address that answers nothing, reads the screen and checks that each row of the status line is where ccbar renders it, a centered row included, that Claude Code passes its width, and that its JSON still has the fields ccbar reads. A change on Claude Code's side shows up there first. The reference parts of these docs come from the code: after changing an element, an option or a command, run `python3 tools/docs.py` (a test fails while they are out of date, and another checks every link between the pages). Every screenshot of these docs and of the gallery is made again by `python3 tools/screenshots.py` (or `tools/screenshots.py editor themes…` for some of them; `--list` names them). Each one is a recipe: a preview, or the editor run in a pseudo-terminal with keys sent to it, from an empty config, the built-in presets and a sample usage history, at a frozen instant, in English and UTC, with the gallery read from the checkout. So it shows nothing of yours, and running it twice gives the same files. It needs pyte, Pillow, fontTools and the DejaVu fonts. A test fails when a page shows an image with no recipe, or a screenshot is shown by no page; a new screenshot needs a line in `recipes()`.

## Releasing

1. Bump `__version__` in `ccbar.py` and turn `## [Unreleased]` in `CHANGELOG.md` into `## [X.Y.Z] - date`.
2. Merge to `main`, then tag it: `git tag vX.Y.Z && git push origin vX.Y.Z`.
3. The release workflow checks that the tag matches `__version__` and publishes a GitHub release with the changelog section, `ccbar.py`, `install.sh` and the Python package (sdist and wheel).
4. Packages: `packaging/update.sh X.Y.Z` writes the new version and checksum into the AUR `PKGBUILD` (and its `.SRCINFO`) and the Homebrew formula. Copy `packaging/aur/PKGBUILD` and `.SRCINFO` to the AUR repository `ssh://aur@aur.archlinux.org/ccbar.git`, and `packaging/homebrew/ccbar.rb` to `Formula/ccbar.rb` in a `homebrew-ccbar` repository. PyPI: once pypi.org trusts `release.yml` (trusted publisher, project `ccbar-statusline`, environment `pypi`), set the repository variable `PYPI_PUBLISH` to `true` and each release is published there too.
