[ccbar](../README.md) · [Docs](README.md) · [Français](fr/presets.md)

# Presets and projects

A preset is a saved layout. Press `o` in the editor (or `tab` to its Presets tab): the canvas previews the highlighted preset with your session, and nothing changes until you load it. The list is grouped: yours (with when you saved them), the built-in ones, then the gallery; the current one is marked, with "unsaved changes" when your layout differs from it. Next to it, the highlighted preset's details: what it is, who made it (gallery), its lines and elements, whether it runs commands, and the theme (loading a preset always keeps yours).

- `↑` `↓` preview the previous / next preset (Page Up / Down, Home and End too: the first / last one).
- `⏎` loads it; your layout goes to the `autosave` preset first (unless it is already a preset), and `u` undoes it.
- `s` keeps it as one of your presets: a gallery preset is downloaded, a built-in one is copied under the name you give.
- `d` deletes one of yours, after asking.
- `P` shares one of yours, or your layout (on the row under yours), to the gallery ([below](#gallery-and-sharing)).
- `/` searches the names, descriptions and authors as you type; esc clears the search, then closes it.
- The row under yours saves the current layout under a new name (`S` does the same from anywhere).

On a narrow terminal the details are left out and the list shows each preset's description instead.

![The Presets view](screenshots/presets.png)

Four presets are built in: `default`, `framed` (the layout at the top of the [README](../README.md)), `minimal` (a single line) and `sections` (titled rules). Saving a preset with the same name as a built-in one replaces it for you.

From the command line:

```sh
ccbar presets                  # list presets (● current, ◐ current but modified)
ccbar save work                # save the current layout as "work"
ccbar load minimal             # switch to a preset
ccbar load ~/Downloads/x.json  # or to a layout file someone shared
ccbar preview sections -s      # look at a preset without loading it
ccbar demo --presets           # every preset in turn, the gallery's too, with sample data
ccbar export my-bar.json       # write the current layout to a file, to share it
ccbar delete work              # delete a saved preset
```

## Gallery and sharing

The [gallery](../presets/) collects status lines made with ccbar. In the editor's Presets view (`o`), the last row downloads its list; the canvas then previews the highlighted one, `⏎` keeps it as a preset and loads it, and `s` only keeps it.

![The gallery in the editor's Presets view](screenshots/editor-gallery.png)

From the command line, `ccbar gallery` lists them, `ccbar preview gallery/NAME -s` shows one, and `ccbar load gallery/NAME` downloads it as a preset and switches to it. Any layout file on the web loads the same way: `ccbar load https://…/my-bar.json` (for a gist, use its "Raw" link). To share yours, `ccbar export my-bar.json` and post the file, or propose it for the gallery:

```sh
ccbar share my-bar                       # your current layout
ccbar share my-bar minimal -d "One calm line"   # or a preset, with its description
```

`ccbar share` checks the layout (no `cmd` elements, a name the gallery does not have yet), shows it with sample data, and opens a prefilled GitHub issue in your browser: you only press Submit. In the editor, `P` in the Presets view does the same for one of your presets, or your layout as it is now ([Sharing to the gallery](editor.md#sharing-to-the-gallery)). A bot comments with a check and a preview. Once a maintainer labels it `accepted`, the preset, its screenshot and its test are added on a branch, ready for a pull request. Only the layout and its look are shared: not your theme, budgets or alerts.

A `cmd` element runs a shell command at every render, so a downloaded layout that contains one is not loaded until you have seen the commands and agreed (`--allow-commands` when not in a terminal), and a preview never runs them: the editor shows them as `‹cmd›` and sends you to `ccbar load gallery/NAME`. Gallery presets contain none.

Saved presets are JSON files in `~/.config/ccbar/presets/`, in the same format as the config file. Loading a preset, from the command line or the editor, first keeps the layout you had as the `autosave` preset, unless it is already saved as a preset, so `ccbar load autosave` takes you back.

## Per-project config

A `.ccbar.json` in a project folder (or one of its parents) applies whenever Claude Code runs there. It overrides your config, key by key:

```jsonc
{ "preset": "minimal" }                       // start from one of your presets (by name)
{ "theme": "gruvbox", "separator": " · " }    // only change settings, keep your layout
{ "lines": [ … ] }                            // a layout of its own
```

`ccbar project init [PRESET]` creates one from your current layout or from a preset, and `ccbar edit` (or plain `ccbar`, in that folder) opens the editor on it (saving there, not to your config). `ccbar project` tells which file applies in the current folder and what it changes; `ccbar preview` shows the result. In the editor, Settings → [This folder](editor.md#this-folder) does the same without the command line: it shows which layout applies, gives the folder the layout you are editing, or takes its own away.

A `.ccbar.json` comes with the repository, so its `cmd` elements could run anything: they are shown as `‹cmd: ccbar trust›` until you have read them (`ccbar project`) and run `ccbar trust`. The trust is for that exact content: when the file changes, after a `git pull` for instance, its commands stop running until you trust it again. Files you create or save with ccbar are trusted. A project's `preset` must be a preset name, never a file path.

## The default layout

![The default layout](screenshots/statusline-default.png)

The framed layout at the top of the README is built from the same elements plus a few `text` pieces for the corners (`╭─`, `─╮`, `├`, `┤`, `╰`, `──╯`), a `text` `│` at the start of the inner lines and another in the right zone, and three `rule`s that fill the remaining width.
