[ccbar](../README.md) · [Docs](README.md)

# Commands and configuration

`ccbar --help` prints this list; the command Claude Code runs is `ccbar render`.

<!-- generated: commands -->
```
ccbar                 open the visual editor
ccbar render          render the status line (the command Claude Code runs; JSON on stdin)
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
ccbar share NAME [PRESET]  propose your layout (or a preset) for the gallery (--theme NAME: a theme)
ccbar themes          list the themes, yours too (ccbar theme new|add|use|delete)
ccbar theme new|add|use|delete NAME  make, install, use or delete a theme of yours
ccbar preview NAME    preview a preset without loading it (--theme NAME to try a theme)
ccbar demo            show every preset and theme in turn, the gallery's too, with sample data
                      (--presets or --themes only, --delay SECONDS, --loop, --no-gallery)
ccbar project         which config applies in this folder (a .ccbar.json here or above)
ccbar project init [PRESET]  create ./.ccbar.json from your layout or a preset
ccbar trust [FILE]    let a project's .ccbar.json run its commands
ccbar edit [FILE]     open the editor on a layout file (default: this project's .ccbar.json)
ccbar usage           what your sessions cost, day by day (--projects, --models, --csv)
ccbar backup [FILE]   save your config, presets and themes in one file (--history: your usage too)
ccbar restore FILE    put a backup back, after showing what it changes
ccbar doctor          find out why the status line does not show (or is slow)
ccbar update          update ccbar (--check: only look · --ref TAG: install that version)
ccbar modules         list the available elements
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
```

In a terminal, each step takes the screen, which comes back as it was at the end or on Ctrl-C. Piped or written to a file (`ccbar demo | less -R`), every step is printed once, one after the other, without waiting. Without network, or when the gallery cannot be downloaded, it shows the built-in presets and themes and says so. A gallery preset's commands are never run (gallery presets contain none, and a `cmd` element would show as `‹cmd›`). It follows the terminal's width, `NO_COLOR` and the ASCII mode, as the status line does.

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

```sh
ccbar backup                      # ccbar-backup-2026-12-03.json: config, presets, themes
ccbar backup my.json --history    # with your usage history too (- writes it to stdout)
ccbar restore my.json             # on the other machine: shows what it changes, then asks
```

`ccbar restore` checks the whole file before it writes anything, lists each change (new, replaces yours, already the same) and the shell commands of the layouts it brings, then asks (`--yes` when not in a terminal, plus `--allow-commands` when it brings commands). What it replaces is kept: each replaced file as `.bak`, and your layout as the `autosave` preset unless it is one of your presets already. The usage history is merged, not replaced: each day keeps the larger amount, so restoring twice counts nothing twice. What belongs to the machine stays out of a backup: the status line ccbar replaced, the projects you trusted.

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

Settings: `separator`, `separator_color`, `separator_style`, `warn` / `crit` (thresholds for `auto` colors, in %), `width` (0 = terminal width), `refresh` (seconds between automatic refreshes, written to Claude Code's `refreshInterval`; 0 = only on events), `padding`, `budget_day` / `budget_week` / `budget_month` (in $, 0 = none), `alerts` (desktop notifications, `false` by default), `alert_at` (quota level for them, %), `ascii` (only ASCII characters, `false` by default), `language` (`auto`, the default, or a language: `en`, `de`, `es`, `fr`; see below).

Element options only need to be present when they differ from the defaults; `ccbar modules` lists the element types.

## How it works

Claude Code runs the `statusLine` command from its settings and passes the session as JSON on stdin (model, workspace, cost, context window, rate limits, PR…). `ccbar render` reads it, lays out each line for the terminal width (`COLUMNS`), and prints one row per line with ANSI colors.

- Claude Code drops lines that contain only spaces and trims leading spaces, so ccbar draws blank lines and the start of right-aligned rows with `U+2800`, a blank character that is not whitespace.
- Each render saves the last input to `~/.config/ccbar/last-input.json`, which the editor uses for its real-data preview.
- A render never goes on the network, except for the `update` element when it is in your layout: once a day, it starts a check in the background (a request to `api.github.com` for ccbar's latest release, nothing about you in it) and shows what the last check found, in `~/.config/ccbar/update-check.json`. It shows nothing when ccbar is up to date or installed by a package manager.
- **The language** of the interface is English, French, German or Spanish. By default ccbar follows your locale (`LC_ALL`, `LC_MESSAGES`, then `LANG`: German when it is `de_…`, Spanish when it is `es_…`, French when it is `fr_…`, else English). The **Language** setting (`g`, under Look; `"language"` in the config) picks one whatever the locale, and `CCBAR_LANG=en`, `de`, `es` or `fr` comes before both, for one command or one shell. A language ccbar does not have (`CCBAR_LANG=ja`) gives English. A new setting applies the next time ccbar starts: the status line at its next refresh, the editor when you open it again.
