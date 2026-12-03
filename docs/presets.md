[ccbar](../README.md) · [Docs](README.md)

# Presets and projects

A preset is a saved layout. Press `o` in the editor to open the preset browser: the canvas previews the highlighted preset live, `⏎` loads it (`u` undoes, `s` keeps it), `d` deletes a saved one, and the first row saves the current layout under a new name (`S` does the same from anywhere).

![The preset browser](screenshots/presets.png)

Four presets are built in: `default`, `framed` (the layout at the top of the [README](../README.md)), `minimal` (a single line) and `sections` (titled rules). Saving a preset with the same name as a built-in one replaces it for you.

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

## Gallery and sharing

The [gallery](../presets/) collects status lines made with ccbar. In the editor, `o` lists it under your presets: its last row downloads it, the canvas then previews the highlighted one, and ⏎ keeps it as a preset and loads it.

![The gallery in the editor's preset browser](screenshots/editor-gallery.png)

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

![The default layout](screenshots/statusline-default.png)

The framed layout at the top of the README is built from the same elements plus a few `text` pieces for the corners (`╭─`, `─╮`, `├`, `┤`, `╰`, `──╯`), a `text` `│` at the start of the inner lines and another in the right zone, and three `rule`s that fill the remaining width.
