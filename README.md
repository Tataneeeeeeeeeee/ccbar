# ccbar

[![CI](https://github.com/Tataneeeeeeeeeee/ccbar/actions/workflows/ci.yml/badge.svg)](https://github.com/Tataneeeeeeeeeee/ccbar/actions/workflows/ci.yml)

**English** · [Français](README.fr.md)

Build your own [Claude Code](https://code.claude.com) status line in a visual terminal editor: pick elements, place them anywhere on a three-zone grid, style them, frame them, and see the result live.

![A framed status line made with ccbar](docs/screenshots/statusline-framed.png)

- **47 elements**: model, effort, context window, tokens, cost and cost per hour, what you spent today or this week across sessions, sparklines of the context, cost rate and quotas, git branch and status, PR review state and CI checks, 5-hour and weekly quotas with a forecast at the current pace, prompt cache, Claude's task list, the tool it is running, its subagents and the compactions, battery, processor and memory, clock, custom text, any shell command, a notice when a newer ccbar is out…
- **Free layout**: as many lines as you want, each with a left, center and right zone; line breaks, spacers, rules that stretch to fill the width.
- **Styling**: 20 colors (with automatic green / yellow / red thresholds), backgrounds, margins, bar styles, frames like `[ ]` or `⟨ ⟩`, separators, ornaments.
- **Visual editor**: your status line drawn live as you edit it, with your real session data or a sample; move elements with the arrow keys or the mouse, change their options in place while the line follows, add them by category or by name, undo and redo. Themes, presets, usage and settings are views one `tab` away, and `?` lists every key.
- **Your colors**: 19 named colors, any hex color (`#d97757`), and themes (catppuccin, nord, dracula, gruvbox, light) that recolor any layout, or your own, edited color by color in the editor or made of your terminal's color scheme (`ccbar theme import`).
- **Per project**: a `.ccbar.json` in a repository gives it its own status line, or just its own theme.
- **Shows what matters when it matters**: an element can wait until its value reaches a threshold, e.g. the weekly quota from 50%.
- **Fits narrow panes**: bars get narrower, then the least important elements (your hide order) drop out, then the rest gets shorter, so a row never goes past the edge and a frame stays closed.
- **What you spend**: across sessions, per project and per model, with budgets, forecasts and desktop alerts.
- **Presets**: save as many layouts as you want, switch between them, share them as JSON files; four built-in presets and an online [gallery](presets/) to start from, with [themes](presets/themes/) too.
- **Your own elements**: any shell command, kept as long as you say, or a few lines of Python in `~/.config/ccbar/elements/`.
- **Beyond Claude Code**: the same status line in tmux, waybar or polybar (`ccbar render --format`), a live dashboard for a second screen (`ccbar watch`), and a picture of it to share (`ccbar export line.svg`).
- **No dependencies**: a single Python file (3.8+).

## Install

```sh
curl -fsSL https://raw.githubusercontent.com/Tataneeeeeeeeeee/ccbar/main/install.sh | sh
```

This puts `ccbar` in `~/.local/bin`. Then hook it into Claude Code and open the editor:

```sh
ccbar install   # sets the statusLine command in ~/.claude/settings.json
ccbar           # open the editor
```

`ccbar install` keeps your previous status line (and a backup of `settings.json` as `settings.json.bak-ccbar`); `ccbar uninstall` puts it back.

To install a specific version, pass its tag (see the [releases](https://github.com/Tataneeeeeeeeeee/ccbar/releases) and the [changelog](CHANGELOG.md)):

```sh
curl -fsSL https://raw.githubusercontent.com/Tataneeeeeeeeeee/ccbar/main/install.sh | CCBAR_REF=v1.1.0 sh
```

With [pipx](https://pipx.pypa.io) instead (the Python package is named `ccbar-statusline`, the command is still `ccbar`):

```sh
pipx install git+https://github.com/Tataneeeeeeeeeee/ccbar
```

A copy installed by a package manager is updated by it (`pipx upgrade ccbar-statusline`), not by `ccbar update`, and `ccbar install` then points Claude Code at its `ccbar` command, which keeps working across upgrades. Packaging files for the AUR and a Homebrew tap are in [packaging/](packaging/).

Requirements: Python 3.8+. It looks best in a terminal with Unicode and 256 colors; without them, see [ASCII mode](docs/troubleshooting.md#terminals-without-unicode) and [`NO_COLOR`](docs/troubleshooting.md#no-colors).

#### Windows

The shell installer is for Linux and macOS (and WSL). On Windows, install the package with pipx or pip, which also brings `windows-curses` for the editor, then hook it in:

```powershell
pipx install git+https://github.com/Tataneeeeeeeeeee/ccbar   # or: py -m pip install --user git+https://github.com/Tataneeeeeeeeeee/ccbar
ccbar install
ccbar
```

`ccbar install` writes the full path of `ccbar.exe` in double quotes, which both cmd.exe and the Git Bash that Claude Code uses on Windows can run. Everything works as on the other systems, desktop alerts included (a toast from Windows PowerShell). `cmd` elements run their command with cmd.exe, so use commands it understands. Use Windows Terminal, whose fonts have the bar and block characters.

### Update

```sh
ccbar update                 # install the latest version
ccbar update --check         # only tell whether there is one
ccbar update --ref v1.0.0    # install a given version (downgrades included)
```

`ccbar update` downloads `ccbar.py`, checks it and replaces the installed file; your config and presets are not touched. It prints what the new version brings, and the editor shows it too the next time it opens ([What's new](docs/editor.md#whats-new)). In a git checkout of this repository, use `git pull` instead.

## Getting started

Run `ccbar`. The first time, three steps pick a layout, colors, and whether Claude Code shows it now. Then the editor: your status line at the top, drawn with sample data, and under it the inspector for the selected element. Select an element with the arrow keys, move it with `⇧` + arrows, add one with `a`, change its options with `⏎`, and save with `s`; once ccbar is installed, Claude Code shows the new layout at its next refresh. `tab` goes through the views in the header: Themes (`t`), Presets and the gallery (`o`), Usage (`$`) and Settings (`g`). The bottom line shows the keys for what you are doing, `?` all of them.

![The ccbar editor](docs/screenshots/editor.png)

Nothing showing? `ccbar doctor` says why.

Just looking? `ccbar demo` shows every preset and theme in turn, the gallery's too, with sample data, and changes nothing ([more](docs/commands.md#a-tour-ccbar-demo)).

### In your language

ccbar speaks English, French, Spanish and German: it follows your locale, or the **Language** setting (`g`), or `CCBAR_LANG=en|de|es|fr` ([more](docs/languages.md)).

| Français | Español | Deutsch |
| --- | --- | --- |
| [![The editor in French](docs/screenshots/fr/editor.png)](docs/screenshots/fr/editor.png) | [![The editor in Spanish](docs/screenshots/es/editor.png)](docs/screenshots/es/editor.png) | [![The editor in German](docs/screenshots/de/editor.png)](docs/screenshots/de/editor.png) |

## Documentation

- [The editor](docs/editor.md): keys and mouse, options, conditions, narrow terminals
- [Elements](docs/elements.md): all 47, with their options, and your own in Python
- [Colors and themes](docs/themes.md)
- [Usage, budgets and alerts](docs/usage.md)
- [Presets and projects](docs/presets.md): the gallery, sharing, a `.ccbar.json` per project
- [Commands and configuration](docs/commands.md)
- [Languages](docs/languages.md): choosing one, with screenshots in each
- [Troubleshooting](docs/troubleshooting.md) · [Development](docs/development.md) · [Changelog](CHANGELOG.md)

The same pages, with the gallery and the changelog, are also made into a website for https://ethanvertforest.fr/ccbar/ ([how](docs/development.md#the-site)). The docs and the site are in French too: [README.fr.md](README.fr.md), [docs/fr/](docs/fr/README.md), https://ethanvertforest.fr/ccbar/fr/.

## License

[MIT](LICENSE)
