[ccbar](../README.md) · [Docs](README.md)

# The editor

![The ccbar editor](screenshots/editor.png)

## First launch

The first time, before there is a config, `ccbar` opens on three steps, shown in a step bar at the top (`✓ Layout framed ── 2 Colors ── 3 Claude Code`: the steps done in green with what you picked, the current one highlighted). The status line is drawn under it as you go, showing the row you are on:

1. **Layout**: a layout to start from, among the built-in presets or the online gallery (`↓ more in the gallery…` downloads its list).
2. **Colors**: a theme, each with a row of its colors, or `none` for your terminal's own colors. Only the status line changes color: your terminal and Claude Code keep theirs.
3. **Claude Code**: show it in Claude Code now (`ccbar install`, which sets the `statusLine` in `~/.claude/settings.json` and keeps the one you had for `ccbar uninstall`), or not now (`i` installs it later, from the editor).

| Key | Action |
| --- | --- |
| `↑` `↓` | Look at a row: the status line above shows it |
| `⏎` | Choose it and go to the next step |
| `←` | Back a step, keeping what you chose (or click a step done in the step bar) |
| `esc` | Skip this step: the layout or colors stay as they are, and step 3 means not now |
| `q` | Skip the rest and open the editor |

The mouse works too: a click picks a row, a double-click chooses it, the wheel moves. Whatever you do, your config is written at the end, so this shows only once, and everything can be changed in the editor afterwards.

![The first launch: picking colors](screenshots/welcome.png)

The header has the editor's views as tabs (Layout, Themes, Presets, Usage, Settings: `tab` and shift-`tab` go from one to the next) and, on the right, where you stand: `◆ framed` when the layout comes from a preset, `● unsaved` when there are changes to save, `◉ sample` or `◉ real` for the data of the preview, and `✓ installed` when Claude Code shows ccbar (`✗ not installed` otherwise). On a narrow terminal the least important of these go first.

Under it is the status line itself, drawn with sample data (or with your last real Claude Code session, press `p`). The selected element is highlighted, and so is its zone on the ruler above; the width of the canvas is under its right edge. Elements that have nothing to show right now appear as `‹placeholders›` so you can still select them (`v` hides them).

The bottom line lists the keys for what you are doing (editing, moving an element, a dialog), with a tip or the last message above it. `?` shows all the keys at once:

![All the keys (?)](screenshots/editor-keys.png)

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
| `u` / `U` | Undo / redo (redo works until the next change) |
| `g` | Settings: separator, color thresholds, theme, width, refresh interval, budgets, alerts |
| `v` | Raw preview (exactly what Claude Code will show) |
| `w` | Preview width: editor, Claude Code's last width, 40, 60, 80, 100, 120 columns |
| `p` | Toggle sample data / your real session data |
| `tab` / shift-`tab` | Next / previous view: Layout, Themes, Presets, Usage, Settings |
| `t` | Themes: the canvas shows each one on your layout; `⏎` applies it (`u` undoes it) |
| `o` | Presets: browse, preview, load, delete |
| `$` | [Usage](usage.md#in-the-editor): what your sessions spent, by day, project and model |
| `?` | All the keys, grouped |
| `s` | Save |
| `S` | Save the layout as a named preset |
| `i` | Save and install into Claude Code |
| `q` | Quit |

Saving is enough once ccbar is installed: Claude Code picks up the new layout at its next refresh.

The mouse works too: click a tab to open its view, click an element to select it, double-click it for its options, drag it to move it, and use the wheel to go from line to line. Dropped on another element, it takes its place; dropped on the empty part of a line, it goes to the zone under the pointer (left, center or right). A drag is one step to undo. In the dialogs (options, settings, presets, add), a click picks a row, a click on a value changes it, a double-click is ⏎, and a click outside closes. To select text with the mouse as usual, hold Shift (most terminals), or turn the mouse off with `CCBAR_MOUSE=0`.

## Options

Every element has a color, a background, a style (normal, dim, bold), a prefix, a frame, left and right margins, a link to the previous element (the global separator, a space, or nothing), and a hide order for narrow terminals. Many have their own options too: bar width and style, which parts to show (bar, percentage, reset time, time left), date format, rule pattern and title…

![Element options](screenshots/editor-options.png)

Tip: duplicate an element (`y`) and show different parts on each copy, e.g. a quota's bar on the left and its reset time on the right.


## Show only from a value

Elements with a value (quotas, spend, context, prompt cache, cost, cost rate, duration, API time, tokens, lines) have a **Show from** option: the element stays hidden until its value reaches the threshold, and its separator goes with it. `0`, the default, always shows it. Decimals work (`0.5`).

| Element | Unit |
|---|---|
| 5h / weekly quota, spend, context, prompt cache | % |
| cost, spent · cost rate | $ · $/h |
| duration, API time | minutes |
| tokens · lines | thousands of tokens · lines added + removed |

For example, the weekly quota from 50%, the cost from $5, the cost rate from $10/h. On the editor's canvas a hidden element stays visible with its condition, e.g. `‹Weekly quota ≥ 50 %›`.

## Show only if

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

## Color thresholds per element

Percentages turn yellow at 50% and red at 80% (the settings, `g`). Any element with a value can have its own **Yellow from** and **Red from**, in its unit: the cost red from $10, the cost rate yellow from $5/h, the weekly quota yellow from 30% while the context keeps 50%. The element is then green, yellow or red by its value, whatever its color. On percentages `0` keeps the global threshold; elsewhere `0` means no such level. The prompt cache (where more is better) and lines +/- (already green and red) do not have them.

## Narrow terminals

When Claude Code runs in a narrow pane, a row that does not fit is cut at the right, so the right zone disappears first. Give elements a **Hide order if too narrow** level instead: `0` (the default) never hides, `1` is hidden first, then `2`, and so on. When a row is too wide, ccbar first makes its bars narrower (quotas, context, spend; widest first, down to 5 columns). If that is not enough, it hides the row's level-1 elements, then its level-2 ones, until it fits; bars and rules get back the space that frees. Bars that have the same width at full size keep the same width when they shrink, so stacked bars (5h above 7d) stay lined up. The built-in presets already use it, e.g. `minimal`:

```
90 columns │Opus 5.5  my-app main                                   ▰▰▱▱▱ 42%  5h ▰▰▰▰▰▱▱▱  63%  $1.84
40 columns │Opus 5.5     ▰▰▱▱▱ 42%  5h ▰▰▰▰▰▱▱▱  63%
```

The editor keeps every element on its canvas so you can select it. Press `w` to preview at another width: Claude Code's own width (remembered from its last render), then 40, 60, 80, 100 and 120 columns. The canvas then renders exactly as Claude Code would, bars shrunk and elements hidden, and lists what is hidden; a selected element that is hidden says so.

![Previewing at 40 columns](screenshots/editor-width.png)

## Adding elements

![Adding an element](screenshots/editor-add.png)

Pick an element in the list: the [element reference](elements.md) has what each one shows and its options. `ccbar modules` lists them in the terminal.

Colors and themes have [their own page](themes.md).
