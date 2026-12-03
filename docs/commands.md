[ccbar](../README.md) · [Docs](README.md)

# Commands and configuration

`ccbar --help` prints this list; the command Claude Code runs is `ccbar render`.

<!-- generated: commands -->
```
ccbar                 open the visual editor
ccbar render          render the status line (the command Claude Code runs; JSON on stdin)
ccbar preview [-s]    print the status line in this terminal (-s: sample data)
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
ccbar preview NAME    preview a preset without loading it (--theme NAME to try a theme)
ccbar project         which config applies in this folder (a .ccbar.json here or above)
ccbar project init [PRESET]  create ./.ccbar.json from your layout or a preset
ccbar trust [FILE]    let a project's .ccbar.json run its commands
ccbar edit [FILE]     open the editor on a layout file (default: this project's .ccbar.json)
ccbar usage           what your sessions cost, day by day (--projects, --models, --csv)
ccbar doctor          find out why the status line does not show (or is slow)
ccbar update          update ccbar (--check: only look · --ref TAG: install that version)
ccbar modules         list the available elements
ccbar path            print the config file path
```
<!-- end generated -->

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

Settings: `separator`, `separator_color`, `separator_style`, `warn` / `crit` (thresholds for `auto` colors, in %), `width` (0 = terminal width), `refresh` (seconds between automatic refreshes, written to Claude Code's `refreshInterval`; 0 = only on events), `padding`, `budget_day` / `budget_week` / `budget_month` (in $, 0 = none), `alerts` (desktop notifications, `false` by default), `alert_at` (quota level for them, %), `ascii` (only ASCII characters, `false` by default).

Element options only need to be present when they differ from the defaults; `ccbar modules` lists the element types.

## How it works

Claude Code runs the `statusLine` command from its settings and passes the session as JSON on stdin (model, workspace, cost, context window, rate limits, PR…). `ccbar render` reads it, lays out each line for the terminal width (`COLUMNS`), and prints one row per line with ANSI colors.

- Claude Code drops lines that contain only spaces and trims leading spaces, so ccbar draws blank lines and the start of right-aligned rows with `U+2800`, a blank character that is not whitespace.
- Each render saves the last input to `~/.config/ccbar/last-input.json`, which the editor uses for its real-data preview.
- The interface is in English, or in French when your locale is French (`CCBAR_LANG=en` or `fr` to force one).
