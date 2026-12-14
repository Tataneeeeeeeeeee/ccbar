[ccbar](../README.md) · [Docs](README.md) · [Français](fr/editor.md)

# The editor

![The ccbar editor](screenshots/editor.png)

Run `ccbar` to open the editor. From top to bottom: a header with the views as tabs and where you stand, your status line drawn live on a canvas, the inspector for the selected element, and a line with the keys for what you are doing. Every key of the 1.x editor still works; 2.0 adds `tab` (the views), `t` (themes), `/` (search a list) and `?` (all the keys); in 2.1 Themes, Usage and Settings are full views like Presets, with `n` and `d` in Themes (make and delete a theme of yours), `g` in Usage (the budgets), and Home and End to go to the first or last row of a list; 2.2 adds `e` in Themes, which edits a theme's colors; 2.3 adds `P` in Presets and Themes, which shares one of yours to the gallery, and a [What's new](#whats-new) screen after an update (`w` in Settings and in `?` shows it again). Your config, presets and themes are the same files as before.

## The screen

The **header** has the editor's views as tabs (Layout, Themes, Presets, Usage, Settings: `tab` and shift-`tab` go from one to the next) and, on the right, where you stand: `◆ framed` when the layout comes from a preset (`◆ folder my-app` when you edit a folder's own layout, see [This folder](#this-folder), and `◆ global` when the folder has one but you edit yours), `● unsaved` when there are changes to save, `◉ sample` or `◉ real` for the data of the preview, and `✓ installed` when Claude Code shows ccbar (`✗ not installed` otherwise). On a narrow terminal the least important of these go first.

Under it is the **canvas**: the status line itself, drawn with sample data (or with your last real Claude Code session, press `p`). The selected element is highlighted, and so is its zone on the ruler above; the width of the canvas is under its right edge. Elements that have nothing to show right now appear as `‹placeholders›` so you can still select them (`v` hides them).

Under the canvas, the **inspector** shows the selected element: its name and where it sits (`Cost · line 3 · left zone · 2nd of 4`), what it shows, and its main options with their values (the colors in their color, the thresholds in yellow and red). On the right, when the terminal is wide enough (about 100 columns), the selected line zone by zone, the selected element underlined, then the layout in numbers: lines, elements, width, theme and how long it takes to render. An empty line says so, and that `a` adds an element.

The bottom line lists the keys for what you are doing (editing, moving an element, a view, a dialog), with a tip or the last message above it; when the terminal is narrow, the least useful keys go first and what you are there for stays, with `⏎` and `esc` (at 60 columns, Usage keeps `←→ days · projects · models`); `tab views` and `? all keys` are among the first to go, but the tabs stay in the header and `?` still works. `?` shows all the keys at once, grouped, from the editor, its views and its options (in the add list, `?` is a letter of the search); when they do not fit, `↑` `↓`, Page Up / Down, Home and End or the wheel scroll them, and `esc`, `?` or `q` close it; `w` there shows [what's new](#whats-new):

![All the keys (?)](screenshots/editor-keys.png)

## Keys

| Key | Action |
| --- | --- |
| `←` `→` `↑` `↓` (or `h` `j` `k` `l`) | Select an element |
| `⇧` + arrows (or `H` `J` `K` `L`, or `m` then arrows) | Move the element: along the line and across zones (left → center → right), or to another line |
| `a` | Add an element after the selection (by category or by name, see below) |
| `⏎` | The element's options, in place of the inspector |
| `c` / `b` | Cycle the text color / background color |
| `y` | Duplicate the element |
| `d` (or `x`, Delete) | Delete the element |
| `n` / `D` | New line / delete the line |
| `u` / `U` | Undo / redo (redo works until the next change) |
| `g` | [Settings](#settings): theme, separator, color thresholds, width, padding, refresh interval, budgets, alerts, ASCII only, language |
| `v` | Raw preview (exactly what Claude Code will show) |
| `w` | Preview width: editor, Claude Code's last width, 40, 60, 80, 100, 120 columns |
| `p` | Toggle sample data / your real session data |
| `tab` / shift-`tab` | Next / previous view: Layout, Themes, Presets, Usage, Settings |
| `t` | [Themes](themes.md#the-themes-view): the canvas shows each one on your layout; `⏎` applies it (`u` undoes it), `n` makes a theme of yours from it, `e` edits its colors, `d` deletes one of yours, `P` shares one of yours to the gallery |
| `o` | [Presets](presets.md): yours, the built-in ones and the gallery, previewed on the canvas; `⏎` loads one, `s` keeps it as yours, `d` deletes one of yours, `P` shares one of yours (or your layout) to the gallery |
| `/` | Search the list, in Presets and Themes: it filters as you type; esc clears the search, then closes it |
| `$` | [Usage](usage.md#in-the-editor): what your sessions spent, by day, project and model; `g` there sets the budgets |
| `?` | All the keys, grouped |
| `s` | Save |
| `S` | Save the layout as a named preset |
| `i` | Save and install into Claude Code |
| `R` | Back to the default layout (it asks first; `u` undoes it) |
| `q` | Quit (it asks first when there are unsaved changes: `s` saves, `q` does not) |

Saving is enough once ccbar is installed: Claude Code picks up the new layout at its next refresh.

The mouse works too: click a tab to open its view, click an element to select it, double-click it for its options, drag it to move it, and use the wheel to go from line to line. Dropped on another element, it takes its place; dropped on the empty part of a line, it goes to the zone under the pointer (left, center or right). A drag is one step to undo. In the options, a click picks one, a click on its value changes it, a double-click is ⏎, the wheel goes from one to the next, and a click on the canvas goes back to the line (selecting what you clicked). In the Presets and Themes views, a click on a row previews it, a double-click loads or applies it, and a click on an action under its details does it. In Usage, a click picks a tab or a row. In Settings, as in the options, a click picks a setting, a click on its value changes it and a double-click is ⏎; a click on `w what's new` in the About block shows [what's new](#whats-new). In the add dialog, a click picks a row, a double-click adds it, and a click outside closes. To select text with the mouse as usual, hold Shift (most terminals), or turn the mouse off with `CCBAR_MOUSE=0`.

## Views

The tabs of the header are views: `tab` and shift-`tab` go from one to the next, `t`, `o`, `$` and `g` open one directly, a click on a tab opens it, and `esc` (or `q`) goes back to the layout.

- **Themes** (`t`): the built-in themes, yours and the gallery's, each with a row of its colors; the canvas shows the highlighted one on your layout and a pane its palette. `⏎` applies it (one step to undo; a gallery theme is installed first), `n` makes a new theme of yours from it, `e` edits its colors ([below](#a-themes-colors)), `d` deletes one of yours, `P` shares one of yours to the gallery ([below](#sharing-to-the-gallery)), `esc` keeps yours. More in [Colors and themes](themes.md#the-themes-view).
- **Presets** (`o`): yours, the built-in ones and the gallery, the highlighted one previewed on the canvas with your session; `⏎` loads it (your layout goes to autosave), `s` keeps it as one of yours, `d` deletes one of yours, `P` shares one of yours, or your layout, to the gallery ([below](#sharing-to-the-gallery)). More in [Presets](presets.md).
- **Usage** (`$`): a screen of its own. Today, this week and this month against your budgets; the last 28 days with a bar each and your daily budget as a dotted line, or the projects, or the models (`←` `→`); `↑` `↓` pick one, and a pane gives its details. `g` sets the budgets. More in [Usage](usage.md#in-the-editor).
- **Settings** (`g`): the settings of the whole status line, changed in place like an element's options, the canvas showing each change. More [below](#settings).

In Presets and Themes, `/` searches the list: it filters as you type (letters are text then, `q` included), `↑` `↓` still move, `⏎` loads or applies, `esc` clears the search, then closes it.

The views share their keys, so that one learned in a view works in the others:

| Key | Themes | Presets | Usage | Settings |
| --- | --- | --- | --- | --- |
| `↑` `↓` (or `k` `j`) | Preview the previous / next theme | Preview the previous / next preset | Pick a day, project or model | The previous / next setting |
| Page Up / Down | A page up / down | A page up / down | A page up / down | |
| Home / End | The first / last theme | The first / last preset | The first / last row | The first / last setting |
| `←` `→` | | | Days, Projects, Models | Change the setting |
| `⏎` | Apply it | Load it | | Type a value |
| Its own keys | `n` a theme of yours from it, `e` edit its colors, `d` delete one of yours, `P` share one of yours | `s` keep it, `S` save your layout as a preset, `d` delete one of yours, `P` share one of yours | `g` the budgets | `r` reset, `tab` / shift-`tab` the next / previous group, `f` [this folder](#this-folder) |
| `/` | Search | Search | | |
| `tab` / shift-`tab` | The next / previous view | The next / previous view | The next / previous view | (the next / previous group) |
| `esc` or `q` | Back to the layout | Back to the layout | Back to the layout | Back to the layout |
| `?` | All the keys | All the keys | All the keys | All the keys |

While a view previews a preset or a theme, the header keeps showing your own layout's state (`◆` its preset, `● unsaved`), not the previewed one's.

## Settings

![The Settings view](screenshots/editor-settings.png)

`g` opens the settings of the whole status line under the canvas, which shows each change as you make it. They are in groups: **Look** (theme, separator, its color and style, ASCII only, the language: auto follows your locale, and a new one applies the next time ccbar starts), **Thresholds** (the yellow and red levels of percentages), **Size** (total width, Claude Code's padding, how often Claude Code refreshes it), **Budgets** (day, week, month) and **Alerts** (desktop alerts, the quota level that sends one, how many minutes ahead to warn before a quota or the context is full, at which pace, and the level after which a quota's reset sends one when it is available again). **This folder** tells which layout Claude Code shows in the folder the editor runs in ([below](#this-folder)). Under them, a sentence on the focused setting; on a wide terminal, an About block: the ccbar version (with `w`, [what's new](#whats-new)), whether Claude Code shows it, your config file, and `ccbar doctor` when it does not show.

The keys are the options' (below): `↑` `↓` pick a setting, Home and End the first and the last, `←` `→` change it, `⏎` types a value, `r` resets it, `tab` / shift-`tab` go to the next / previous group, `w` shows [what's new](#whats-new), `f` is This folder's action, and `esc` (or `q`) goes back. Everything changed in the settings is one step to undo. The other views' keys (`t`, `o`, `$`) open them; in Settings, `tab` is the next group rather than the next view. Budgets and alerts are [in Usage](usage.md#budgets).

### This folder

A folder can have a layout of its own: a `.ccbar.json` in it (or in a parent), which Claude Code shows in the sessions started there instead of your global layout ([per-project config](presets.md#per-project-config)). The editor runs in your shell's folder and finds that file as the status line and `ccbar project` do. **This folder**, in Settings, says which layout applies there: `global`, with the folder, or `its own`, with its file.

- **Use this layout here** (`f`, or `⏎` on Layout): the layout you are editing, unsaved changes included, becomes the folder's own, written to `.ccbar.json` in the folder, as `ccbar project init` does. Your global layout stays as it was saved, and the editor goes on with the folder's file: `s` saves there.
- **Back to the global layout** (`f` again): after you answer `y`, the folder's `.ccbar.json` goes, and the editor goes back to your global layout as saved.

Plain `ccbar`, run in a folder that has its own layout, opens the editor on it, as `ccbar edit` does, and says so: the header shows `◆ folder my-app`, saving writes the folder's file, and the canvas shows what Claude Code shows there. The settings that are yours whatever the layout (budgets, alerts, ASCII only, language) still go to your config. When the folder's file has commands you have not trusted (`ccbar trust`), or an error, the editor opens your global layout instead, with `◆ global` in the header and a message that tells why.

## A theme's colors

`e` in Themes opens the highlighted theme's colors under the canvas, which shows the theme as you change it (a built-in or gallery theme: a copy of yours first, which it asks a name for). They work like the settings: the colors in three groups (Base, Colors, Accents), each with a swatch, its hex code and `from` its base while it is the base's; `↑` `↓` pick one (Home and End: the first and the last), `tab` goes to the next group, `←` `→` make it darker or lighter, `⏎` types a hex code, `r` takes the base's back, `s` saves, and `esc` goes back to the list, asking first when there are unsaved colors (`s` save, `d` discard, `esc` keep editing). Saving keeps the base and the colors that differ from it; `⏎` in the list applies the theme. More in [Colors and themes](themes.md#editing-a-themes-colors).

## Sharing to the gallery

![Sharing a preset to the gallery](screenshots/editor-share.png)

`P` proposes what is highlighted to the [gallery](presets.md#gallery-and-sharing), as `ccbar share` does: in Presets, one of your presets, or your layout as it is now (the `+ save the current layout as…` row); in Themes, one of your themes. A built-in preset or theme comes with ccbar already: keep a copy of yours first (`s` in Presets, `n` in Themes), then share that. A dialog opens under the canvas, which keeps showing what you share:

- **Name**: the name it gets in the gallery, filled in with yours; letters, digits, `.`, `-` and `_`. The gallery's names are checked in the background, so you can type meanwhile: one it has already is refused. Offline, it says it could not check them, and you can share anyway (the gallery's bot checks it again).
- **Description**: one line, at most 100 characters, without `<` `>` `` ` `` `[` `]`.
- What stops it, if anything (a `cmd` element, an option ccbar does not know, a color it cannot read…): a list with ✗, and nothing to type until you change it.

`↑` `↓` (or `tab`) go from one field to the other, `⏎` goes to the description, then shares, `ctrl-u` clears a field, and `esc` cancels. Sharing opens a prefilled GitHub issue in your browser, and shows its link, to copy into a browser when none opens (over SSH). Nothing is public until you press Submit on GitHub. When the link would be too long (or too long to copy from the screen), the layout goes to `~/.config/ccbar/share-NAME.json`, to paste into the issue: the dialog says where. When even the link without it does not fit in the window (a long description in a small terminal), the whole link goes to `~/.config/ccbar/share-NAME.url` instead, and the dialog shows that file: it never shows a link cut. Only the layout and its look are shared, not your theme, budgets or alerts; for a theme, only its colors.

## Options

Every element has a color, a background, a style (normal, dim, bold), a prefix, a frame, left and right margins, a link to the previous element (the global separator, a space, or nothing), and a hide order for narrow terminals. Many have their own options too: bar width and style, which parts to show (bar, percentage, reset time, time left), date format, rule pattern and title…

`⏎` (or a double-click on the element) opens them in place of the inspector, so the canvas stays in view and shows each change as you make it. They are grouped: Appearance (color, background, style, frame), Text (the prefix), the element's own options under its name, Spacing (margins, link to the previous element) and Visibility (hide if narrow, show only if). The groups sit in columns, fewer on a narrow terminal, and scroll when they do not fit. Under them, the colors to pick from and a sentence on the focused option.

| Key | In the options |
| --- | --- |
| `↑` `↓` | The previous / next option (from the last, `↓` goes round to the first) |
| Home / End | The first / last option |
| `←` `→` | Change its value |
| `⏎` | Type a value (a color as a name or `#rrggbb`, a number, a text, a condition) |
| `r` | Back to its default |
| `tab` / shift-`tab` | The first option of the next / previous group |
| `esc` | Back to the line; `u` then undoes everything changed in the options |
| `?` | All the keys |

![Element options](screenshots/editor-options.png)

Tip: duplicate an element (`y`) and show different parts on each copy, e.g. a quota's bar on the left and its reset time on the right.

## Adding elements

![Adding an element](screenshots/editor-add.png)

`a` opens the list of elements under the canvas, which stays in sight: a caret `▌` marks where the new element goes, right after the selected one (at the start of an empty line), and the title says it too.

- The elements are in six categories: Model & session, Context & tokens, Cost & time, Project & git, Limits, Text & layout. `←→` changes the category, `↑↓` picks an element, Home and End the first and the last.
- Type to search all the elements by name or description: the categories then count the matches, and the list shows them all; `←→` jumps to the next category that has some. Backspace edits the search.
- The right side shows the element picked: what it is, how it looks with the current data, the line with it in place (highlighted), its options and, when it shows only in some sessions, what it needs (a git repository, an open pull request, a claude.ai subscription…).
- `⏎` adds it (`u` undoes it), `esc` cancels. With the mouse, a click picks a category or an element, a double-click adds it.

In a terminal narrower than 100 columns, the category is a line above the list (`◂ Cost & time 7 ▸`, a click on the arrows changes it) instead of a column. The [element reference](elements.md) has what each element shows and its options; `ccbar modules` lists them in the terminal.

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

When Claude Code runs in a narrow pane, it would cut a row too wide at the right, the right zone (or a frame's border) first: ccbar makes every row fit the width instead. Give elements a **Hide if narrow** level to choose what goes: `0` (the default) never hides, `1` is hidden first, then `2`, and so on. When a row is too wide, ccbar first makes its bars narrower (quotas, context, spend; widest first, down to 5 columns). If that is not enough, it hides the row's level-1 elements, then its level-2 ones, until it fits; bars and rules get back the space that frees. When nothing is left to hide, elements take shorter forms, one step at a time from the right of the row: a quota drops its time left (its reset time says it too), then its forecast, its reset time and its bar; the context its forecast, its tokens and its bar. Then, the same way, elements take compact forms that still read: the model `Opus 5.5` becomes `Op5.5`, `O5.5`, then `O5` (the first letters of its family and its version, for every model), the effort `high` becomes `hi`, a duration `25m20s` becomes `25m`, tokens `152.3k` become `152k`, `PR #42` becomes `#42`, a branch `feat/narrow-forms` becomes `narrow-forms`, the version `v2.1.300` becomes `2.1.300`, and so on (each element's are in the [element reference](elements.md#narrow-terminals)). As a last resort, elements are cut with `…`, the widest first: names and words first (a folder, a branch or a repository in its middle, `narr…orms`, a prefix before the value it names, `ses… $1.84`), numbers only when that is not enough (a cut number reads as another), fixed texts last, and separators, rules and ornaments never. So a row is never wider than the width, and a frame stays closed: the built-in presets fit from 25 columns, in every language. Bars that have the same width at full size keep the same width when they shrink, so stacked bars (5h above 7d) stay lined up. The built-in presets already use it, e.g. `minimal`:

```
90 columns │Opus 5.5  my-app main                                   ▰▰▱▱▱ 42%  5h ▰▰▰▰▰▱▱▱  63%  $1.84
40 columns │Opus 5.5     ▰▰▱▱▱ 42%  5h ▰▰▰▰▰▱▱▱  63%
```

The editor keeps every element on its canvas so you can select it. Press `w` to preview at another width: Claude Code's own width (remembered from its last render), then 40, 60, 80, 100 and 120 columns. The canvas then renders exactly as Claude Code would, bars shrunk and elements hidden, and lists what is hidden; a selected element that is hidden says so.

![Previewing at 40 columns](screenshots/editor-width.png)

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

## What's new

![What's new after an update](screenshots/editor-whats-new.png)

After an update (`ccbar update`, a package upgrade or a new `ccbar.py`), the editor opens on a **What's new in ccbar X** screen: a few lines on each version since the last one you saw, the newest first. `↑` `↓`, Page Up / Down, Home, End and the wheel scroll it when it does not fit; any other key, or a click, closes it, and it does not show again for that version. `w` in Settings (the About block) and in the key list (`?`) shows it again, with the last versions.

It does not show on the very first launch (the welcome does), nor when ccbar runs without a terminal. ccbar remembers the last version you saw in `~/.config/ccbar/state.json`, apart from your config; if you used ccbar before it kept that file (2.2 and earlier), you see the news of 2.3 only. `ccbar update` prints the new version's lines too, then reminds you to run `ccbar`.

Colors and themes have [their own page](themes.md).
