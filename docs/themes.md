[ccbar](../README.md) · [Docs](README.md) · [Français](fr/themes.md)

# Colors and themes

A color is one of the 19 names (`claude`, `teal`, `gold`…), `auto` for values that turn yellow then red, or any hex code: in an element's options, select a color field and press ⏎ to type `#d97757` (or a name, in English or as the editor shows it in your [language](languages.md#names-you-type)). Hex colors are shown in 24-bit color, which most terminals support; the editor's canvas uses the closest of its 256 colors.

A **theme** gives the named colors its own shades, so the same layout follows your terminal's palette. In the editor, `t` opens the Themes view (see below) and `⏎` applies the highlighted theme (also in the settings, `g`); or try one first with `ccbar preview --theme nord -s`. Themes: `none` (your terminal's colors, the default), `catppuccin`, `nord`, `dracula`, `gruvbox`, and `light` for light backgrounds. The theme is not part of a layout: loading a preset keeps yours. Hex colors are never changed by a theme.

**Your own theme** is a small file in `~/.config/ccbar/themes/`: a base theme and the shades you change, for any of the 19 color names. The editor edits it for you (`e` in the Themes view, [below](#editing-a-themes-colors)), or you can write it by hand.

```json
{ "base": "nord", "colors": { "claude": "#e07a5f", "cyan": "#00ffcc" } }
```

```sh
ccbar themes                       # all themes, yours too, with a swatch of each
ccbar demo --themes                # every theme in turn, the gallery's too, on the default layout
ccbar theme new sunset nord        # start from nord: writes every color, to edit
ccbar theme use sunset             # use it (or pick it in the settings, g)
ccbar theme add gallery/ember     # install one from the gallery (a file or a URL works too)
ccbar theme import kitty.conf      # your terminal's own colors (below)
ccbar theme delete sunset
```

The [theme gallery](../presets/themes/) collects themes made with ccbar: `ccbar gallery` lists them after the presets, and `ccbar theme add gallery/NAME` installs one. Propose yours with `ccbar share --theme NAME`, which works like sharing a layout (or `P` on it in the editor's Themes view), or post its file (a gist's "Raw" link works with `theme add`). Your themes work everywhere a theme does: the settings, `--theme`, a project's `.ccbar.json`. `ccbar doctor` tells when the theme in use is missing or has a color it cannot read.

## Your terminal's colors

`ccbar theme import FILE` makes a theme of your terminal's color scheme, so that the status line has exactly the colors of the rest of your terminal: the scheme's red for what is red, its own blue, its text and its grays.

```sh
ccbar theme import ~/.config/alacritty/themes/tokyo-night.toml
ccbar theme import ~/.config/kitty/current-theme.conf --use   # and use it at once
ccbar theme import Dracula.itermcolors --name dracula-iterm
ccbar theme import settings.json --scheme "One Half Dark"     # Windows Terminal: one of its schemes
cat scheme.yaml | ccbar theme import - --name mine            # - reads the standard input
```

| Terminal | File | What ccbar reads |
| --- | --- | --- |
| Alacritty | `.toml` (or the older `.yml`) | `[colors.primary]`, `[colors.normal]` and `[colors.bright]` |
| Kitty | `.conf` | `background`, `foreground`, `color0` to `color15`, and the name of its `## name:` line |
| iTerm2 | `.itermcolors` | the background, foreground and 16 ANSI colors (XML or binary) |
| base16, base24 | `.yaml` | `base00` to `base0F` (and base24's bright colors), with `scheme:` or `name:` |
| Windows Terminal | `.json` | a scheme, or `settings.json` (comments allowed): `--scheme NAME` picks one of its `schemes` |
| Xresources | `.Xresources` | `*.background`, `*.foreground`, `*.color0` to `*.color15`, `#define`s, `rgb:rr/gg/bb` |
| Ghostty | its theme file | `background`, `foreground` and `palette = 0=#…` |

ccbar tells the format by the file's extension, else by its content; `--format alacritty|kitty|iterm|base16|windows-terminal|xresources|ghostty` forces it. A scheme needs its background, its foreground and the six colors of ANSI 1 to 6; ccbar makes what else it lacks from these. Python 3.11 and later read Alacritty's TOML themselves; on Python 3.8 to 3.10, which cannot, ccbar uses a small reader of its own for what color files use (tables, dotted keys, strings, inline tables), and says on which line a file goes beyond it.

The theme is named after the scheme (`--scheme`, or the name its file gives) or its file (`tokyo-night.toml` gives `tokyo-night`), `my-dracula` when that is a built-in theme's name; `--name NAME` names it. ccbar does not replace a theme of yours without `--force`. It prints the theme's colors, your layout in it with the sample data, and how to use it; `--use` uses it at once. What it writes is a theme of yours like any other (its base is `light` for a light scheme, `none` for a dark one), to edit in the editor (`e`) or by hand.

**How the colors map.** ccbar's 19 color names come from the scheme's background, foreground and 16 ANSI colors:

| ccbar | From the scheme |
| --- | --- |
| `white` | the foreground: the text |
| `red` `green` `yellow` `blue` `magenta` `cyan` | ANSI 1 to 6 |
| `gray` | ANSI 8 (bright black), the dim text; the foreground faded toward the background when ANSI 8 stands out more than the text does |
| `lime` `gold` `sky` `purple` `teal` | ANSI 10 to 14: bright green, yellow, blue, magenta and cyan. A bright color that is a gray (as in Solarized) gives way to its normal one |
| `orange` `claude` | base16's `base09`, else ANSI 1 and 3 mixed |
| `pink` | ANSI 5 with a third of ANSI 9 |
| `black` | ANSI 0 on a dark scheme, ANSI 7 on a light one: the color on the background's side, for text on the colored backgrounds (as in the `light` theme); `darkgray` when it is the background itself |
| `darkgray` | a surface, for a bar's track, a rule or a background: base16's `base01`, else the background moved 15% toward the text |
| `navy` | a background: the background with a quarter of ANSI 4 |

**Contrast.** Each color is checked against the background with the WCAG contrast ratio: at least 4.5 for the text (`white`), and 3 for the other colors (WCAG's minimum for large text and the parts of an interface). A color short of it is made lighter on a dark background, or darker on a light one, its hue kept, just as far as needed; `darkgray` and `navy` are chosen so that the text stays readable on them, and `darkgray` so that it stands apart from the background. ccbar lists what it changed, from the scheme's color to its own, with the contrast before and after. `--exact` keeps the scheme's colors as they are, and only lists the ones that are hard to read.

## The Themes view

![The Themes view](screenshots/editor-themes.png)

In the editor, `t` lists the built-in themes, yours and the gallery's, each with a row of its colors, `current` on the one you use. The canvas above shows the highlighted theme on your layout ("Previewing dracula on your layout — nothing changes until you apply it"), and the pane on the right its palette (claude, red, green, yellow, blue, magenta, cyan and gray, with their hex codes) and how many colors it names.

| Key | In the Themes view |
| --- | --- |
| `↑` `↓` | Preview the previous / next theme (Page Up / Down, Home and End too: the first / last theme) |
| `⏎` | Apply it: one step to undo with `u`. A theme of the gallery is installed first, as `ccbar theme add gallery/NAME` does |
| `n` | A new theme of yours, starting from the highlighted one: it asks for a name, then writes every color like `ccbar theme new NAME BASE`, for you to edit |
| `i` | Import your terminal's colors: it asks for the file of a color scheme, then a name, and makes a theme of yours like `ccbar theme import FILE` ([above](#your-terminals-colors)) |
| `e` | Edit its colors (below). On a built-in or gallery theme, it asks for a name and makes a copy of yours first, as `n` does |
| `/` | Search the themes by name: esc clears the search, then closes it |
| `d` | Delete one of yours (it asks first) |
| `P` | Share one of yours to the gallery, as `ccbar share --theme NAME` does ([Sharing to the gallery](editor.md#sharing-to-the-gallery)) |
| `esc` | Back to the layout, keeping your theme |

The gallery is downloaded only when you press `⏎` on its row (`↓ gallery: themes made by others`). With the mouse, a click on a theme previews it, a double-click applies it, and a click on an action under the palette does it.

To tune a theme by hand in its file instead, keep a live preview open next to your text editor: `ccbar preview -s --watch` (or `-w`) draws the status line again each time you save the theme, your config, a preset or the project's `.ccbar.json`, and when the terminal is resized; Ctrl-C stops it. A file saved half-way shows its error until the next save fixes it. Without `-s` it uses your last real session, and follows it as Claude Code renders.

## Editing a theme's colors

![Editing a theme's colors](screenshots/editor-theme-edit.png)

`e` on one of your themes opens its colors under the canvas, which shows the theme on your layout as you change it. The 19 colors are in three groups: **Base** (black, white, gray, darkgray), **Colors** (red, green, yellow, blue, magenta, cyan) and **Accents** (claude, orange, gold, lime, teal, sky, navy, purple, pink). Each row has a swatch, the name and the hex code, and `from nord` (the theme's base) while the color is the base's. Under them, the focused color and what changing it does; on a small terminal that goes to the message line.

| Key | In a theme's colors |
| --- | --- |
| `↑` `↓` | The previous / next color (Home and End: the first / last) |
| `tab` / shift-`tab` | The first color of the next / previous group |
| `←` `→` | Darker / lighter, a small step at a time, keeping its hue |
| `⏎` | Type a hex code: `#rgb` or `#rrggbb` (the `#` can be left out); anything else is refused, with a message |
| `r` | Back to the base's value |
| `s` | Save |
| `esc` (or `q`) | Back to the list of themes; with unsaved colors, it asks first: `s` saves, `d` discards them, `esc` keeps editing |
| `?` | All the keys |

With the mouse, a click picks a color, a double-click types its hex code, and the wheel goes from one to the next. With `NO_COLOR` the swatches are `[]` and the hex codes say it all; in ASCII mode they are `##`.

Saving writes the theme's file as you would by hand: its base, and only the colors that differ from it (`{"base": "nord", "colors": {"claude": "#e07a5f"}}`), so a theme made with `n`, which writes every color, keeps only the ones you changed once saved from here. With the base `none`, a color left as it is stays your terminal's own (the editor shows its usual shade). Saving does not apply the theme: `⏎` in the list does. When the theme you edit is the one you use, the canvas and your status line in Claude Code follow at its next refresh.

![The powerline and gauges presets in each theme](screenshots/themes.png)
