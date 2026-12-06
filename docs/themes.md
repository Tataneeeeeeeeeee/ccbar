[ccbar](../README.md) · [Docs](README.md)

# Colors and themes

A color is one of the 19 names (`claude`, `teal`, `gold`…), `auto` for values that turn yellow then red, or any hex code: in an element's options, select a color field and press ⏎ to type `#d97757` (or a name). Hex colors are shown in 24-bit color, which most terminals support; the editor's canvas uses the closest of its 256 colors.

A **theme** gives the named colors its own shades, so the same layout follows your terminal's palette. In the editor, `t` opens the Themes view (see below) and `⏎` applies the highlighted theme (also in the settings, `g`); or try one first with `ccbar preview --theme nord -s`. Themes: `none` (your terminal's colors, the default), `catppuccin`, `nord`, `dracula`, `gruvbox`, and `light` for light backgrounds. The theme is not part of a layout: loading a preset keeps yours. Hex colors are never changed by a theme.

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

The [theme gallery](../presets/themes/) collects themes made with ccbar: `ccbar gallery` lists them after the presets, and `ccbar theme add gallery/NAME` installs one. Propose yours with `ccbar share --theme NAME`, which works like sharing a layout, or post its file (a gist's "Raw" link works with `theme add`). Your themes work everywhere a theme does: the settings, `--theme`, a project's `.ccbar.json`. `ccbar doctor` tells when the theme in use is missing or has a color it cannot read.

## The Themes view

![The Themes view](screenshots/editor-themes.png)

In the editor, `t` lists the built-in themes, yours and the gallery's, each with a row of its colors, `current` on the one you use. The canvas above shows the highlighted theme on your layout ("Previewing dracula on your layout — nothing changes until you apply it"), and the pane on the right its palette (claude, red, green, yellow, blue, magenta, cyan and gray, with their hex codes) and how many colors it names.

| Key | In the Themes view |
| --- | --- |
| `↑` `↓` | Preview the previous / next theme (Page Up / Down, Home and End too: the first / last theme) |
| `⏎` | Apply it: one step to undo with `u`. A theme of the gallery is installed first, as `ccbar theme add gallery/NAME` does |
| `n` | A new theme of yours, starting from the highlighted one: it asks for a name, then writes every color like `ccbar theme new NAME BASE`, for you to edit |
| `/` | Search the themes by name: esc clears the search, then closes it |
| `d` | Delete one of yours (it asks first) |
| `esc` | Back to the layout, keeping your theme |

The gallery is downloaded only when you press `⏎` on its row (`↓ gallery: themes made by others`). With the mouse, a click on a theme previews it, a double-click applies it, and a click on an action under the palette does it.

To tune a theme color by color, keep a live preview open next to your editor: `ccbar preview -s --watch` (or `-w`) draws the status line again each time you save the theme, your config, a preset or the project's `.ccbar.json`, and when the terminal is resized; Ctrl-C stops it. A file saved half-way shows its error until the next save fixes it. Without `-s` it uses your last real session, and follows it as Claude Code renders.

![The powerline and gauges presets in each theme](screenshots/themes.png)
