# ccbar

[![CI](https://github.com/Tataneeeeeeeeeee/ccbar/actions/workflows/ci.yml/badge.svg)](https://github.com/Tataneeeeeeeeeee/ccbar/actions/workflows/ci.yml)

Build your own [Claude Code](https://code.claude.com) status line in a visual terminal editor: pick elements, place them anywhere on a three-zone grid, style them, frame them, and see the result live.

![A framed status line made with ccbar](docs/screenshots/statusline-framed.png)

- **37 elements**: model, effort, context window, tokens, cost and cost per hour, what you spent today or this week across sessions, sparklines of the context, cost rate and quotas, git branch and status, PR review state, 5-hour and weekly quotas with a forecast at the current pace, prompt cache, clock, custom text, any shell command…
- **Free layout**: as many lines as you want, each with a left, center and right zone; line breaks, spacers, rules that stretch to fill the width.
- **Styling**: 20 colors (with automatic green / yellow / red thresholds), backgrounds, margins, bar styles, frames like `[ ]` or `⟨ ⟩`, separators, ornaments.
- **Visual editor**: move elements with the arrow keys, live preview with your real session data, undo.
- **Your colors**: 19 named colors, any hex color (`#d97757`), and themes (catppuccin, nord, dracula, gruvbox, light) that recolor any layout.
- **Per project**: a `.ccbar.json` in a repository gives it its own status line, or just its own theme.
- **Shows what matters when it matters**: an element can wait until its value reaches a threshold, e.g. the weekly quota from 50%.
- **Fits narrow panes**: bars get narrower, then the least important elements (your hide order) drop out when a row does not fit.
- **Presets**: save as many layouts as you want, switch between them, share them as JSON files; four built-in presets and an online [gallery](presets/) to start from.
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

Requirements: Python 3.8+ and a terminal with Unicode and 256 colors.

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

`ccbar update` downloads `ccbar.py`, checks it and replaces the installed file; your config and presets are not touched. In a git checkout of this repository, use `git pull` instead.

## The editor

![The ccbar editor](docs/screenshots/editor.png)

The top of the screen is the status line itself, drawn with sample data (or with your last real Claude Code session, press `p`). The selected element is highlighted; elements that have nothing to show right now appear as `‹placeholders›` so you can still select them (`v` hides them).

| Key | Action |
| --- | --- |
| `←` `→` `↑` `↓` (or `h` `j` `k` `l`) | Select an element |
| `⇧` + arrows (or `H` `J` `K` `L`, or `m` then arrows) | Move the element: along the line and across zones (left → center → right), or to another line |
| `a` | Add an element after the selection |
| `⏎` | Element options |
| `c` / `b` | Cycle the text color / background color |
| `y` | Duplicate the element |
| `d` | Delete the element |
| `n` / `D` | New line / delete the line |
| `u` | Undo |
| `g` | Settings: separator, color thresholds, width, refresh interval, budgets, alerts |
| `v` | Raw preview (exactly what Claude Code will show) |
| `w` | Preview width: editor, Claude Code's last width, 40, 60, 80, 100, 120 columns |
| `p` | Toggle sample data / your real session data |
| `o` | Presets: browse, preview, load, delete |
| `s` | Save |
| `S` | Save the layout as a named preset |
| `i` | Save and install into Claude Code |
| `q` | Quit |

Saving is enough once ccbar is installed: Claude Code picks up the new layout at its next refresh.

The mouse works too: click an element to select it, double-click it for its options, and use the wheel to go from line to line. In the dialogs (options, settings, presets, add), a click picks a row, a click on a value changes it, a double-click is ⏎, and a click outside closes. To select text with the mouse as usual, hold Shift (most terminals), or turn the mouse off with `CCBAR_MOUSE=0`.

### Options

Every element has a color, a background, a style (normal, dim, bold), a prefix, a frame, left and right margins, a link to the previous element (the global separator, a space, or nothing), and a hide order for narrow terminals. Many have their own options too: bar width and style, which parts to show (bar, percentage, reset time, time left), date format, rule pattern and title…

![Element options](docs/screenshots/editor-options.png)

Tip: duplicate an element (`y`) and show different parts on each copy, e.g. a quota's bar on the left and its reset time on the right.

### Colors and themes

A color is one of the 19 names (`claude`, `teal`, `gold`…), `auto` for values that turn yellow then red, or any hex code: in an element's options, select a color field and press ⏎ to type `#d97757` (or a name). Hex colors are shown in 24-bit color, which most terminals support; the editor's canvas uses the closest of its 256 colors.

A **theme** gives the named colors its own shades, so the same layout follows your terminal's palette. Pick one in the settings (`g`), or try one first with `ccbar preview --theme nord -s`. Themes: `none` (your terminal's colors, the default), `catppuccin`, `nord`, `dracula`, `gruvbox`, and `light` for light backgrounds. The theme is not part of a layout: loading a preset keeps yours. Hex colors are never changed by a theme.

**Your own theme** is a small file in `~/.config/ccbar/themes/`: a base theme and the shades you change, for any of the 19 color names.

```json
{ "base": "nord", "colors": { "claude": "#e07a5f", "cyan": "#00ffcc" } }
```

```sh
ccbar themes                       # all themes, yours too, with a swatch of each
ccbar theme new sunset nord        # start from nord: writes every color, to edit
ccbar theme use sunset             # use it (or pick it in the settings, g)
ccbar theme add gallery/ember     # install one from the gallery (a file or a URL works too)
ccbar theme delete sunset
```

The [theme gallery](presets/themes/) collects themes made with ccbar: `ccbar gallery` lists them after the presets, and `ccbar theme add gallery/NAME` installs one. Propose yours with `ccbar share --theme NAME`, which works like sharing a layout, or post its file (a gist's "Raw" link works with `theme add`). Your themes work everywhere a theme does: the settings, `--theme`, a project's `.ccbar.json`. `ccbar doctor` tells when the theme in use is missing or has a color it cannot read.

![The powerline and gauges presets in each theme](docs/screenshots/themes.png)

### Show only from a value

Elements with a value (quotas, spend, context, prompt cache, cost, cost rate, duration, API time, tokens, lines) have a **Show from** option: the element stays hidden until its value reaches the threshold, and its separator goes with it. `0`, the default, always shows it. Decimals work (`0.5`).

| Element | Unit |
|---|---|
| 5h / weekly quota, spend, context, prompt cache | % |
| cost, spent · cost rate | $ · $/h |
| duration, API time | minutes |
| tokens · lines | thousands of tokens · lines added + removed |

For example, the weekly quota from 50%, the cost from $5, the cost rate from $10/h. On the editor's canvas a hidden element stays visible with its condition, e.g. `‹Weekly quota ≥ 50 %›`.

### Show only if

Every element has a **Show only if** option: it appears only when the session matches.

| Condition | Shows the element |
|---|---|
| `branch=main` | on the `main` branch |
| `branch=main\|master` | on either (`\|` separates alternatives) |
| `branch!=main` | anywhere but `main` |
| `model=*opus*` | with an Opus model (name or id) |
| `dir=~/work/*` · `dir=api` | in a folder by path, or by name |
| `project=ccbar` | in sessions started in that project folder |
| `worktree` · `!agent` | when there is a worktree · when there is no agent |
| `branch=main, model=*opus*` | when both hold |

Fields: `model`, `branch`, `dir`, `project`, `effort`, `agent`, `style` (output style), `vim`, `worktree`, `session`. Values are glob patterns (`*`, `?`), case-insensitive. Two copies of an element with opposite conditions give it a color per case, e.g. the branch red on `main` and green elsewhere. On the canvas a hidden element shows its condition (`‹Agent · if branch=dev›`); a condition ccbar cannot read hides nothing, and `ccbar doctor` reports it.

### Color thresholds per element

Percentages turn yellow at 50% and red at 80% (the settings, `g`). Any element with a value can have its own **Yellow from** and **Red from**, in its unit: the cost red from $10, the cost rate yellow from $5/h, the weekly quota yellow from 30% while the context keeps 50%. The element is then green, yellow or red by its value, whatever its color. On percentages `0` keeps the global threshold; elsewhere `0` means no such level. The prompt cache (where more is better) and lines +/- (already green and red) do not have them.

### Narrow terminals

When Claude Code runs in a narrow pane, a row that does not fit is cut at the right, so the right zone disappears first. Give elements a **Hide order if too narrow** level instead: `0` (the default) never hides, `1` is hidden first, then `2`, and so on. When a row is too wide, ccbar first makes its bars narrower (quotas, context, spend; widest first, down to 5 columns). If that is not enough, it hides the row's level-1 elements, then its level-2 ones, until it fits; bars and rules get back the space that frees. Bars that have the same width at full size keep the same width when they shrink, so stacked bars (5h above 7d) stay lined up. The built-in presets already use it, e.g. `minimal`:

```
90 columns │Opus 5.5  my-app main                                   ▰▰▱▱▱ 42%  5h ▰▰▰▰▰▱▱▱  63%  $1.84
40 columns │Opus 5.5     ▰▰▱▱▱ 42%  5h ▰▰▰▰▰▱▱▱  63%
```

The editor keeps every element on its canvas so you can select it. Press `w` to preview at another width: Claude Code's own width (remembered from its last render), then 40, 60, 80, 100 and 120 columns. The canvas then renders exactly as Claude Code would, bars shrunk and elements hidden, and lists what is hidden; a selected element that is hidden says so.

![Previewing at 40 columns](docs/screenshots/editor-width.png)

### Adding elements

![Adding an element](docs/screenshots/editor-add.png)

| Element | Name | Shows |
| --- | --- | --- |
| `model` | Model | Model name (Opus 5.5…) |
| `effort` | Effort | Reasoning effort (low → max) |
| `thinking` | Thinking | Shown when extended thinking is on |
| `fast` | Fast mode | Shown when fast mode is on |
| `output_style` | Output style | Active output style (hidden when default) |
| `session` | Session name | Name from /rename, else the generated title |
| `agent` | Agent | Active agent (--agent) |
| `vim` | Vim mode | NORMAL / INSERT / VISUAL |
| `version` | Version | Claude Code version |
| `context` | Context | Context window usage |
| `over200k` | 200k warning | Shown when the context exceeds 200k tokens |
| `tokens` | Tokens in/out | Session token totals |
| `cache` | Prompt cache | Warm/cold, hit ratio, expiry |
| `cost` | Cost | Estimated session cost |
| `burn` | Cost rate | Session cost per hour ($/h) |
| `spent` | Spent | All sessions, this project or this model: today, this week, 7 days or this month |
| `trend` | Trend | Sparkline ▁▂▅▇ of context, cost rate or a quota over the session |
| `duration` | Duration | Session duration |
| `api_duration` | API time | Time spent waiting for the API |
| `lines` | Lines +/- | Lines added / removed |
| `dir` | Folder | Current folder |
| `branch` | Git branch | Current git branch |
| `git_status` | Git status | Changed files ●, ahead ↑ / behind ↓, stash ⚑ |
| `repo` | Repository | owner/name of the origin remote |
| `worktree` | Worktree | Session worktree |
| `pr` | PR | Open PR + review state (clickable) |
| `quota_5h` | 5h quota | 5-hour window usage + reset |
| `quota_7d` | Weekly quota | Weekly usage + reset |
| `spend` | Spend | Spend vs limit (Claude apps gateway) |
| `clock` | Clock | Current time |
| `text` | Text | Any fixed text |
| `cmd` | Command | Output of a shell command (gets the JSON on stdin) |
| `spacer` | Spacer | Blank of a given width |
| `newline` | Line break | Breaks the line here · alone or doubled: blank line |
| `rule` | Rule | Horizontal line ─── filling the width, optional title |
| `sep` | Separator | A separator you place yourself: │ ┃ · • / ❯ »… |
| `deco` | Ornament | A decorative symbol: ✻ ✦ ◆ ● ▸ ★ ░▒▓… |

The 5-hour and weekly quotas can show a **forecast** at the current pace (usage so far ÷ time elapsed in the window): `⚠ full 16:40` in red when that pace hits the limit before the reset, otherwise `→ 54%`, the usage expected at the reset. There is no forecast in the first 10% of a window, where the pace means little.

**Spent** adds up every session, not only the current one: each time Claude Code renders the status line, ccbar notes what the session spent since its previous render and adds it to that day (`~/.config/ccbar/history.json`, safe with sessions running side by side). Periods: today, this week (from Monday), the last 7 days, this month. It counts from the day you start using a ccbar that has it. `ccbar usage` prints the daily totals of the last 4 weeks (`ccbar usage 8` for 8).

With **Sessions: this project**, Spent counts only the sessions started in the same folder as the current one (Claude Code's project folder): `project today $3.20`. `ccbar usage --projects` lists today, this week and this month per project, the most expensive first. **This model** counts what went to the model the session runs (`Opus 5.5 today $8.20`; a session that switches model sends what follows to the new one), and `ccbar usage --models` lists them the same way. `ccbar usage --csv > usage.csv` exports every day the history keeps (`date,scope,name,cost`: the day's total as `all`, then each `project` and `model`) for a spreadsheet or a chart.

Set a **budget** in the settings (`g`: daily, weekly, monthly; the last 7 days use the weekly one) and Spent shows how much of it is gone: `today $12.40/$20 ██████░░░░ 62%`, green, yellow or red like the quotas. Its **forecast** works like theirs, from what was spent since the start of the period: `→ $28` by the end of it, or `⚠ budget 16:40` in red when the pace passes the budget before then. Budgets are for all sessions: a Spent for this project shows no bar.

**Desktop alerts** (settings, off by default): one notification when the 5-hour or weekly quota reaches the alert level (90% by default) or a budget is passed, e.g. `5h quota at 91%, resets 16:40`. Once per quota window or budget period, however many sessions are open. It uses `notify-send` on Linux, `osascript` on macOS and a Windows PowerShell toast on Windows.

**Trend** draws how a value moved during the session: the context, the cost rate (between two minutes), the 5-hour or the weekly quota. The history keeps a point a minute for the last 4 hours of each session; the sparkline squeezes them into its number of characters (12 by default), ends with the live value, and is green, yellow or red like that value (the cost rate is yellow). It shows once a session has two minutes of history.

![Trends and spending](docs/screenshots/trends.png)

The context element can show a **forecast** too: `42% → full ~25 min`, at the pace of the last 30 minutes since the last compaction, from the points the usage history keeps. It is yellow under 30 minutes and red under 10. It needs 3 minutes of history and is not shown while the context is not growing, or when it would be more than 4 hours.

The git status element shows `●3 ↑1 ↓2 ⚑1`: files changed (staged, unstaged or untracked), commits ahead of and behind the upstream branch, and stash entries. Each part can be turned off, and nothing is shown when the tree is clean and in sync. It runs `git status` at most every 2 seconds, without taking git's index lock.

Quotas and spend only appear for claude.ai subscribers (or behind a gateway with a spend limit), after the first response of a session. The `cmd` element runs its command with the session JSON on stdin and shows the first line it prints, so you can display anything.

## Presets

A preset is a saved layout. Press `o` in the editor to open the preset browser: the canvas previews the highlighted preset live, `⏎` loads it (`u` undoes, `s` keeps it), `d` deletes a saved one, and the first row saves the current layout under a new name (`S` does the same from anywhere).

![The preset browser](docs/screenshots/presets.png)

Four presets are built in: `default`, `framed` (the layout at the top of this page), `minimal` (a single line) and `sections` (titled rules). Saving a preset with the same name as a built-in one replaces it for you.

From the command line:

```sh
ccbar presets                  # list presets (● current, ◐ current but modified)
ccbar save work                # save the current layout as "work"
ccbar load minimal             # switch to a preset
ccbar load ~/Downloads/x.json  # or to a layout file someone shared
ccbar preview sections -s      # look at a preset without loading it
ccbar export my-bar.json       # write the current layout to a file, to share it
ccbar delete work              # delete a saved preset
```

### Gallery and sharing

The [gallery](presets/) collects status lines made with ccbar. In the editor, `o` lists it under your presets: its last row downloads it, the canvas then previews the highlighted one, and ⏎ keeps it as a preset and loads it.

![The gallery in the editor's preset browser](docs/screenshots/editor-gallery.png)

From the command line, `ccbar gallery` lists them, `ccbar preview gallery/NAME -s` shows one, and `ccbar load gallery/NAME` downloads it as a preset and switches to it. Any layout file on the web loads the same way: `ccbar load https://…/my-bar.json` (for a gist, use its "Raw" link). To share yours, `ccbar export my-bar.json` and post the file, or propose it for the gallery:

```sh
ccbar share my-bar                       # your current layout
ccbar share my-bar minimal -d "One calm line"   # or a preset, with its description
```

`ccbar share` checks the layout (no `cmd` elements, a name the gallery does not have yet), shows it with sample data, and opens a prefilled GitHub issue in your browser: you only press Submit. A bot comments with a check and a preview. Once a maintainer labels it `accepted`, the preset, its screenshot and its test are added on a branch, ready for a pull request. Only the layout and its look are shared: not your theme, budgets or alerts.

A `cmd` element runs a shell command at every render, so a downloaded layout that contains one is not loaded until you have seen the commands and agreed (`--allow-commands` when not in a terminal), and a preview never runs them. Gallery presets contain none.

Saved presets are JSON files in `~/.config/ccbar/presets/`, in the same format as the config file. Loading a preset from the command line first keeps the layout you had as the `autosave` preset, unless it is already saved as a preset, so `ccbar load autosave` takes you back.

## Per-project config

A `.ccbar.json` in a project folder (or one of its parents) applies whenever Claude Code runs there. It overrides your config, key by key:

```jsonc
{ "preset": "minimal" }                       // start from one of your presets (by name)
{ "theme": "gruvbox", "separator": " · " }    // only change settings, keep your layout
{ "lines": [ … ] }                            // a layout of its own
```

`ccbar project init [PRESET]` creates one from your current layout or from a preset, and `ccbar edit` opens the editor on it (saving there, not to your config). `ccbar project` tells which file applies in the current folder and what it changes; `ccbar preview` shows the result.

A `.ccbar.json` comes with the repository, so its `cmd` elements could run anything: they are shown as `‹cmd: ccbar trust›` until you have read them (`ccbar project`) and run `ccbar trust`. The trust is for that exact content: when the file changes, after a `git pull` for instance, its commands stop running until you trust it again. Files you create or save with ccbar are trusted. A project's `preset` must be a preset name, never a file path.

## The default layout

![The default layout](docs/screenshots/statusline-default.png)

The framed layout at the top of this page is built from the same elements plus a few `text` pieces for the corners (`╭─`, `─╮`, `├`, `┤`, `╰`, `──╯`), a `text` `│` at the start of the inner lines and another in the right zone, and three `rule`s that fill the remaining width.

## Commands

```
ccbar                 open the editor
ccbar render          render the status line (the command Claude Code runs; JSON on stdin)
ccbar preview [-s]    print the status line in this terminal (-s: sample data)
ccbar install         hook ccbar into ~/.claude/settings.json
ccbar uninstall       restore the status line you had before ccbar
ccbar presets         list saved and built-in presets
ccbar save NAME       save the current layout as a preset
ccbar load NAME|FILE|URL  switch to a preset, a layout file, gallery/NAME or a URL
ccbar gallery         list the presets of the online gallery
ccbar delete NAME     delete a saved preset
ccbar export FILE     write the current layout to a file
ccbar preview NAME    preview a preset without loading it (--theme NAME to try a theme)
ccbar project         which config applies in this folder (a .ccbar.json here or above)
ccbar project init [PRESET]  create ./.ccbar.json from your layout or a preset
ccbar trust [FILE]    let a project's .ccbar.json run its commands
ccbar edit [FILE]     open the editor on a layout file (default: this project's .ccbar.json)
ccbar usage [WEEKS]   what your sessions cost, day by day (--projects, --models; --csv to export)
ccbar themes          list the themes, yours too (ccbar theme new|add|use|delete)
ccbar doctor          find out why the status line does not show (or is slow)
ccbar update          update ccbar (--check, --ref TAG)
ccbar modules         list the available elements
ccbar path            print the config file path
ccbar --version
```

## Configuration

The layout lives in `~/.config/ccbar/config.json` (set `CCBAR_HOME` to use another folder). The editor writes it for you, but it is plain JSON:

```json
{
  "separator": " · ",
  "warn": 50,
  "crit": 80,
  "refresh": 60,
  "lines": [
    {
      "left": [{"type": "model"}, {"type": "effort"}, {"type": "dir"}, {"type": "branch"}],
      "center": [],
      "right": [{"type": "cost", "wrap": "⟨ ⟩"}]
    },
    {
      "left": [{"type": "rule", "title": "quotas", "color": "claude"}],
      "center": [],
      "right": []
    },
    {
      "left": [{"type": "quota_5h", "bar": "pills"}],
      "center": [],
      "right": [{"type": "quota_7d", "width": 0, "remaining": false}]
    }
  ]
}
```

Settings: `separator`, `separator_color`, `separator_style`, `warn` / `crit` (thresholds for `auto` colors, in %), `width` (0 = terminal width), `refresh` (seconds between automatic refreshes, written to Claude Code's `refreshInterval`; 0 = only on events), `padding`, `budget_day` / `budget_week` / `budget_month` (in $, 0 = none), `alerts` (desktop notifications, `false` by default), `alert_at` (quota level for them, %).

Element options only need to be present when they differ from the defaults; `ccbar modules` lists the element types.

## How it works

Claude Code runs the `statusLine` command from its settings and passes the session as JSON on stdin (model, workspace, cost, context window, rate limits, PR…). `ccbar render` reads it, lays out each line for the terminal width (`COLUMNS`), and prints one row per line with ANSI colors.

- Claude Code drops lines that contain only spaces and trims leading spaces, so ccbar draws blank lines and the start of right-aligned rows with `U+2800`, a blank character that is not whitespace.
- Each render saves the last input to `~/.config/ccbar/last-input.json`, which the editor uses for its real-data preview.
- The interface is in English, or in French when your locale is French (`CCBAR_LANG=en` or `fr` to force one).

## Troubleshooting

When the status line does not show, or shows something old, run `ccbar doctor`. It checks Claude Code's settings (status line set, pointing at this copy of ccbar, not overridden by the project, `disableAllHooks`), runs the exact command Claude Code runs and times it, checks your config and the project's, looks for slow elements, tells when Claude Code last called ccbar, and checks the terminal (UTF-8, 24-bit color). Each problem comes with its fix; the exit code is 1 when something is broken.

```
✓ installed in ~/.claude/settings.json
⚠ Claude Code runs another copy of ccbar: ~/.local/share/ccbar/ccbar.py
  this one is ~/ccbar/ccbar.py; ccbar install makes Claude Code use it
✓ the command works: 7 lines in 62 ms
✓ last call from Claude Code 12 s ago
```

Claude Code reads the status line setting when it starts: after `ccbar install`, restart it.

Python never keeps the compiled code of a script it runs directly, so `python3 ccbar.py render` would compile ccbar's thousands of lines at every render. `ccbar install` therefore writes a two-line launcher, `ccbar_run.py`, next to `ccbar.py` and points Claude Code at it: the launcher imports ccbar, whose compiled code Python keeps, and each render takes about half the time. `ccbar update` moves an existing install onto it, and `ccbar doctor` warns when Claude Code still runs `ccbar.py` directly. Packages (pipx, AUR, Homebrew) run their `ccbar` command, which works this way too, with the compiled code made when the package is installed.

## Uninstall

```sh
ccbar uninstall                               # restore your previous status line
rm -rf ~/.local/bin/ccbar ~/.local/share/ccbar ~/.config/ccbar   # the launcher is in ~/.local/share/ccbar
```

## Development

ccbar is a single file with no dependencies, and so is its test suite (`unittest`):

```sh
python3 -m unittest -v                   # run the tests
UPDATE_GOLDEN=1 python3 -m unittest      # accept rendering changes, then review tests/golden/ in the diff
```

The snapshot tests in `tests/golden/` render every built-in preset with the sample data at several widths, at a frozen time, in UTC and in English. The editor is tested by driving it with keys against a fake curses screen (`tests/fake_curses.py`), which records what it draws. CI runs the tests on Python 3.8 to 3.13, macOS and Windows, lints with pyflakes, checks `install.sh` with shellcheck and runs the curl installer on the commit being tested. `tools/screenshot.py` turns `ccbar preview -s` output into the PNG screenshots of the gallery (it needs pyte, Pillow, fontTools and the DejaVu fonts).

### Releasing

1. Bump `__version__` in `ccbar.py` and turn `## [Unreleased]` in `CHANGELOG.md` into `## [X.Y.Z] - date`.
2. Merge to `main`, then tag it: `git tag vX.Y.Z && git push origin vX.Y.Z`.
3. The release workflow checks that the tag matches `__version__` and publishes a GitHub release with the changelog section, `ccbar.py`, `install.sh` and the Python package (sdist and wheel).
4. Packages: `packaging/update.sh X.Y.Z` writes the new version and checksum into the AUR `PKGBUILD` (and its `.SRCINFO`) and the Homebrew formula. Copy `packaging/aur/PKGBUILD` and `.SRCINFO` to the AUR repository `ssh://aur@aur.archlinux.org/ccbar.git`, and `packaging/homebrew/ccbar.rb` to `Formula/ccbar.rb` in a `homebrew-ccbar` repository. PyPI: once pypi.org trusts `release.yml` (trusted publisher, project `ccbar-statusline`, environment `pypi`), set the repository variable `PYPI_PUBLISH` to `true` and each release is published there too.

## License

[MIT](LICENSE)
