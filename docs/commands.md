[ccbar](../README.md) · [Docs](README.md) · [Français](fr/commands.md)

# Commands and configuration

`ccbar --help` prints this list; the command Claude Code runs is `ccbar render`.

<!-- generated: commands -->
```
ccbar                 open the visual editor
ccbar render          render the status line (the command Claude Code runs; JSON on stdin)
ccbar render --format tmux|waybar|polybar|plain  the status line for another bar, from the last session
                      (--preset NAME, --line N, --width N, --join TEXT, -s: sample data)
ccbar watch           a live dashboard: quotas, spending, what Claude is doing, the last days
                      (--interval SECONDS, --once, -s: sample data)
ccbar preview [-s]    print the status line in this terminal (-s: sample data, -w: follow changes)
ccbar install         hook ccbar into ~/.claude/settings.json
ccbar uninstall       restore the status line you had before ccbar
ccbar presets         list saved and built-in presets
ccbar save NAME       save the current layout as a preset
ccbar load NAME|FILE|URL  switch to a preset, a layout file, gallery/NAME or a URL
                      (the current layout goes to 'autosave')
ccbar delete NAME     delete a saved preset
ccbar gallery         list the presets of the online gallery (ccbar load gallery/NAME)
ccbar export FILE     write the current layout to a file, to share it
ccbar export FILE.svg [PRESET]  a picture of the status line, with the sample data
                      (--theme NAME, --width N, --live: your last session's data)
ccbar share NAME [PRESET]  propose your layout (or a preset) for the gallery (--theme NAME: a theme)
ccbar themes          list the themes, yours too (ccbar theme new|add|import|use|delete)
ccbar theme new|add|use|delete NAME  make, install, use or delete a theme of yours
ccbar theme import FILE  make a theme of your terminal's colors: an Alacritty, Kitty, iTerm2, base16,
                      Windows Terminal, Xresources or Ghostty scheme (--use: use it, --name NAME)
ccbar preview NAME    preview a preset without loading it (--theme NAME to try a theme)
ccbar demo            show every preset and theme in turn, the gallery's too, with sample data
                      (--presets or --themes only, --delay SECONDS, --loop, --no-gallery,
                      --mine: yours too, --only-mine: yours only)
ccbar project         which config applies in this folder (a .ccbar.json here or above)
ccbar project init [PRESET]  create ./.ccbar.json from your layout or a preset
ccbar trust [FILE]    let a project's .ccbar.json run its commands
ccbar edit [FILE]     open the editor on a layout file (default: this project's .ccbar.json)
ccbar usage           what your sessions cost, day by day (--projects, --models, --csv)
ccbar stats           the last 7 days: cost per day, quota peaks, busiest hours
                      (--days N: the last N days, up to 90 · --json · --no-color)
ccbar backup [FILE]   save your config, presets and themes in one file, to move them to another machine
                      (--history: your usage too)
ccbar restore FILE    put a backup back, after showing what it changes (--undo: take the last restore back)
ccbar doctor          find out why the status line does not show (or is slow)
                      (--time: what a render's time is made of, element by element)
ccbar update          update ccbar (--check: only look · --ref TAG: install that version)
ccbar modules         list the available elements, and your Python elements (py)
ccbar completion SHELL  print the Tab completion for bash, zsh, fish or powershell (see docs/commands.md)
                      (powershell --install: add it to your PowerShell profile, --uninstall: take it out)
ccbar path            print the config file path
```
<!-- end generated -->

A folder of its own: `ccbar project`, `ccbar project init` and `ccbar edit` give a folder its own layout, in a `.ccbar.json` ([per-project config](presets.md#per-project-config)). The editor does it too: `g` (Settings), then [This folder](editor.md#this-folder), shows which layout applies in the current folder, uses the layout you edit for it, or goes back to the global layout; and plain `ccbar`, in a folder that has its own layout, edits that one.

## A tour: ccbar demo

`ccbar demo` shows what ccbar can look like, without changing anything: every built-in preset, then the gallery's, then every theme, built-in and the gallery's, each with its name, where it comes from, its description and the status line it gives. It always uses the sample data, never your sessions; of your config it keeps only your theme (on the presets) and the ASCII mode. A theme is shown on the default layout, and a gallery theme is not installed to be shown.

```sh
ccbar demo                  # everything, a step every 4 seconds; Ctrl-C stops
ccbar demo --themes         # only the themes (--presets: only the presets)
ccbar demo --delay 2 --loop # faster, and again from the start until Ctrl-C
ccbar demo --no-gallery     # only the built-in ones, without the network
ccbar demo --mine           # your own presets and themes too (--only-mine: only yours)
```

In a terminal, each step takes the screen, which comes back as it was at the end or on Ctrl-C. Piped or written to a file (`ccbar demo | less -R`), every step is printed once, one after the other, without waiting. Without network, or when the gallery cannot be downloaded, it shows the built-in presets and themes and says so. A gallery preset's commands are never run (gallery presets contain none, and a `cmd` element would show as `‹cmd›`). It follows the terminal's width, `NO_COLOR` and the ASCII mode, as the status line does.

Your own presets and themes are left out, unless you ask: `--mine` adds them, after the built-in and gallery ones of their kind, labelled "your preset" and "your theme"; `--only-mine` shows only yours, and downloads nothing. Your presets are the ones you saved (`ccbar presets` lists them), without `autosave`, the layout ccbar keeps when you load another, which is not one you chose to keep. They show with the sample data too, never your sessions, and **the demo never runs a command**: a `cmd` element of yours shows as `‹cmd›`, as a gallery preset's does. A preset file that cannot be read, or a theme with a mistake (`ccbar themes` names it), is left out with a short note; when you have none, the demo says so and goes on with the others. It combines with the rest: `ccbar demo --only-mine --themes` goes through your themes only.

## Another bar: tmux, waybar, polybar

The quotas, what you spent today or the context also matter outside Claude Code. `ccbar render --format` prints your status line for another bar, with the last input Claude Code sent (so it follows the session that refreshed last), in its own markup:

```sh
ccbar render --format tmux                  # #[fg=#a6e3a1]…: for tmux's status-right
ccbar render --format waybar                # JSON for waybar: text, tooltip, class, percentage
ccbar render --format polybar               # %{F#a6e3a1}…%{F-}: for a polybar module
ccbar render --format plain --line 2        # no colors; only the second line of the layout
ccbar render --format tmux --preset minimal # another layout than yours
```

A line's three zones come one after the other, and a rule that fills the line is left out, since a bar has no terminal width to spread them over; `--width N` lays them out over N columns instead. The lines of the layout are joined with two spaces (`--join TEXT` for another separator), or one is picked with `--line N`. It never reads the standard input, so a bar can run it on its own; `-s` uses the sample data, to try it. Colors are the theme's, as hex colors; `NO_COLOR` does not apply, since the bar draws them.

```sh
# ~/.tmux.conf
set -g status-interval 15
set -g status-right '#(ccbar render --format tmux --preset minimal)'
```

```jsonc
// ~/.config/waybar/config
"custom/claude": {"exec": "ccbar render --format waybar --line 1", "return-type": "json", "interval": 30}
```

For waybar, `class` is `ok`, `warn` or `crit`, by the highest of the 5-hour quota, the weekly quota and the context against your thresholds, and `percentage` is that value, for your CSS (`#custom-claude.crit { color: red; }`); the tooltip holds every line.

## A dashboard: ccbar watch

`ccbar watch` fills the terminal with a dashboard that follows your sessions, for a second screen or a pane of its own: your status line, then the 5-hour and weekly quotas, the context and the spend limit with long bars and their forecasts, what you spent today, this week and this month, what Claude is doing (its tasks, the tool it runs, its subagents, the compactions), the machine (battery, processor, memory), how many sessions were active in the last 10 minutes, and the cost of each of the last 7 days, as [`ccbar stats`](usage.md#the-last-days-ccbar-stats) draws it.

```sh
ccbar watch                   # drawn again every 5 seconds, and at once when Claude Code sends something
ccbar watch --interval 2      # more often
ccbar watch --once            # once, then back to the prompt (piped, it is drawn once too)
ccbar watch -s                # with the sample data
```

It uses the last input Claude Code sent, your theme, thresholds, budgets and ASCII mode. It takes the terminal's other screen and gives it back on Ctrl-C.

## A picture: ccbar export FILE.svg

`ccbar export` with a file ending in `.svg` writes a picture of your status line instead of the layout: to show it in a README, an issue or a proposal for the [gallery](presets.md#gallery-and-sharing). It is an SVG drawn as a terminal draws it, a cell per column, on a dark background, or a light one for a theme made for light terminals.

```sh
ccbar export line.svg                     # your layout, with the sample data
ccbar export line.svg framed --theme nord # a preset (or a layout file), in a theme
ccbar export line.svg --width 120         # 92 columns otherwise
ccbar export line.svg --live              # with your last session's data
```

By default it uses the sample data, so the picture shows nothing of yours: no folder, branch or cost, and your `cmd` and `py` elements show as `‹cmd›` and `‹py›`, since what they print is yours. `--live` uses the last input Claude Code sent, and runs them.

## Tab completion

`ccbar completion bash|zsh|fish|powershell` prints a completion script: commands, options, and the names of your presets and themes where a command takes one (`ccbar load <Tab>`, `--theme <Tab>`), files too where a command takes a file. Turn it on once:

```sh
ccbar completion bash > ~/.local/share/bash-completion/completions/ccbar     # bash
echo 'eval "$(ccbar completion bash)"' >> ~/.bash_profile                      # or this: macOS's bash 3.2
echo 'eval "$(ccbar completion zsh)"' >> ~/.zshrc                              # zsh, after compinit
ccbar completion fish > ~/.config/fish/completions/ccbar.fish                 # fish
```

In PowerShell (Windows PowerShell 5.1 or PowerShell 7, on any system), one command adds it to your profile:

```powershell
ccbar completion powershell --install
```

It asks each PowerShell where its profile is (`$PROFILE.CurrentUserAllHosts`: on Windows, PowerShell 7 and Windows PowerShell 5.1 each have their own, both get it, wherever Documents is), creates the file if needed and adds a block between `# >>> ccbar completion >>>` and `# <<< ccbar completion <<<`, keeping the rest of the file and its encoding. Running it again changes nothing. It takes effect in a new PowerShell session. `ccbar completion powershell --uninstall` takes the block out, and so does `ccbar uninstall`.

Or add the line to your profile, the file `$PROFILE` names, yourself:

```powershell
New-Item -ItemType Directory -Force (Split-Path $PROFILE) | Out-Null
Add-Content $PROFILE 'ccbar completion powershell | Out-String | Invoke-Expression'
```

If PowerShell then says that running scripts is disabled, it cannot run your profile at all: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` allows it (`--install` tells you when your policy blocks it). `ccbar completion pwsh` works too.

At each Tab the script asks `ccbar complete` what fits, so new presets and themes show at once; nothing goes on the network. The AUR and Homebrew packages install it for bash, zsh and fish.

## Moving to another machine

One file holds your whole setup, to move it to another machine (or keep it safe):

```sh
ccbar backup                      # ccbar-backup-2026-12-03.json: config, presets, themes
ccbar backup my.json --history    # with your usage history too (- writes it to stdout)
ccbar restore my.json             # on the other machine: shows what it changes, then asks
ccbar restore --undo              # changed your mind: back to how things were before
```

**What the file holds:** your layout (its lines, the separator, the thresholds, the width, the refresh and the padding, and which preset it came from), your settings (theme, language, ASCII only), your budgets, your alerts, every preset you saved and every theme you made. With `--history`, your usage history too: the cost of each day, per project folder and per model.

**What stays out:** what belongs to this machine or tells about you: the status line ccbar replaced (`ccbar uninstall` puts it back), the projects you trusted to run commands, the `.ccbar.json` of your project folders, the last input Claude Code sent (with its folders and session), the editor's state and the last update check; and your usage history unless you add `--history` (even then, without what [`ccbar stats`](usage.md#the-last-days-ccbar-stats) notes besides the costs: the quota peaks and the hours you work). A backup holds nothing secret of ccbar's own, but it holds the shell commands of your Command elements as they are: `ccbar backup` lists them, so you can check that none has a password, a token or a path of this machine before you send the file. A preset or theme broken by hand, which a restore would refuse, is left out, and `ccbar backup` names it.

**Restoring** checks the whole file before it writes anything, then shows each change, part by part: the layout, the settings, the budgets and the alerts (each setting that changes, from your value to the file's, as the Settings view shows them; a setting the file does not have, from an older ccbar, stays yours), then each preset and theme: new, replaces yours, or already the same. The usage history is merged, not replaced: each day keeps the larger amount, so restoring twice counts nothing twice. It asks before it writes; `--yes` restores without asking, for scripts. A file whose layouts run shell commands (Command elements) follows the rule of a downloaded layout: they are listed, and `--yes` does not cover them: in a terminal it still asks, elsewhere it needs `--allow-commands` too. Commands your own layouts already run need no consent again.

**Undoing:** before it writes, each restore keeps how things were in `~/.config/ccbar/backups/` (the 10 latest), with what it adds. `ccbar restore --undo` restores the latest one, after showing what it changes as any restore does: what the restore replaced comes back, what it added (presets, themes, your config if you had none, the days of usage it merged) goes, unless you changed it since. Run it again to redo. What a restore replaces is also kept next to it: each replaced file as `.bak`, and your layout as the `autosave` preset unless it is one of your presets.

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

Settings: `separator`, `separator_color`, `separator_style`, `warn` / `crit` (thresholds for `auto` colors, in %), `width` (0 = terminal width), `refresh` (seconds between automatic refreshes, written to Claude Code's `refreshInterval`; 0 = only on events), `padding`, `budget_day` / `budget_week` / `budget_month` (in $, 0 = none), `alerts` (desktop notifications, `false` by default), `alert_at` (quota level for them, %), `alert_ahead` (minutes: an alert when a quota or the context will be full that soon at the current pace; 30 by default, 0 = off), `alert_pace` (the quotas' pace for it: `window`, `recent` or `sooner`, the default; see [Desktop alerts](usage.md#desktop-alerts)), `alert_reset` (%: an alert when a quota is available again, as its window resets after reaching that level; 90 by default, 0 = off), `ascii` (only ASCII characters, `false` by default), `language` (`auto`, the default, or a language: `en`, `de`, `es`, `fr`; see below).

Element options only need to be present when they differ from the defaults; `ccbar modules` lists the element types.

## How it works

Claude Code runs the `statusLine` command from its settings and passes the session as JSON on stdin (model, workspace, cost, context window, rate limits, PR…). `ccbar render` reads it, lays out each line for the terminal width (`COLUMNS`), and prints one row per line with ANSI colors.

- Claude Code drops lines that contain only spaces and trims leading spaces, so ccbar draws blank lines and the start of right-aligned rows with `U+2800`, a blank character that is not whitespace.
- Each render saves the last input to `~/.config/ccbar/last-input.json`, which the editor uses for its real-data preview.
- A render never goes on the network, except for the `update` element when it is in your layout: once a day, it starts a check in the background (a request to `api.github.com` for ccbar's latest release, nothing about you in it) and shows what the last check found, in `~/.config/ccbar/update-check.json`. It shows nothing when ccbar is up to date or installed by a package manager.
- The PR element with **CI checks** on is the other one: it starts `gh pr view` in the background for the pull request Claude Code names, with your own gh login, and shows what the last one found, in `~/.config/ccbar/pr-checks.json` (see [Elements](elements.md)).
- The elements about what Claude is doing read the session's transcript (`transcript_path`), and keep how far they read each one in `~/.config/ccbar/transcripts.json`: the tasks, the last tool and its file or command, the subagents and the compactions of the last sessions, nothing else.
- **The language** of the interface is English, French, German or Spanish. By default ccbar follows your locale (`LC_ALL`, `LC_MESSAGES`, then `LANG`: German when it is `de_…`, Spanish when it is `es_…`, French when it is `fr_…`, else English). The **Language** setting (`g`, under Look; `"language"` in the config) picks one whatever the locale, and `CCBAR_LANG=en`, `de`, `es` or `fr` comes before both, for one command or one shell. A language ccbar does not have (`CCBAR_LANG=ja`) gives English. A new setting applies the next time ccbar starts: the status line at its next refresh, the editor when you open it again.
