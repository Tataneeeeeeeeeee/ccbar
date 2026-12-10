[ccbar](../README.md) · [Docs](README.md) · [Français](fr/languages.md)

# Languages

ccbar speaks English, French, Spanish and German: the editor, the messages of its commands, and the words of the status line itself (when a quota resets, the days, the units). What you name stays as you typed it: presets, themes, custom text.

## Choosing the language

The first of these that is set decides:

1. **`CCBAR_LANG`**: `en`, `de`, `es` or `fr`, for one command or one shell (`CCBAR_LANG=es ccbar`).
2. **The Language setting**: in the editor, `g` opens [Settings](editor.md#settings), where Language is under **Look** (`"language"` in the [config file](commands.md#how-it-works)). `auto`, the default, leaves the choice to the locale.
3. **The locale**: `LC_ALL`, `LC_MESSAGES`, then `LANG`, by their start: `fr_FR.UTF-8` is French, `de_AT.UTF-8` German.

A language ccbar does not have (`CCBAR_LANG=ja`) gives English. A new setting applies the next time ccbar starts: the status line at Claude Code's next refresh, the editor when you open it again. To add a language, see [Translations](development.md#translations). These docs are in French too ([Français](fr/README.md)), and so is the [site](https://ethanvertforest.fr/ccbar/fr/).

## Names you type

The editor shows the colors, the styles and the theme `none` in your language (`rouge`, `atténué`, `aucun` in French), and you can type them that way too: in an element's options, ⏎ on a color field takes `rouge` as well as `red`, in any case, with or without accents (`defaut` for `défaut`) or spaces (`gris fonce`). So do `ccbar theme use aucun`, `ccbar theme new NAME aucun` and `--theme aucun`, and `ccbar themes` lists it by that name; a theme of yours named `aucun` would come first. English names work in every language. What ccbar writes stays English (`"color": "red"`, `"theme": "none"`), so a config, a preset or a theme works whatever the language of whoever reads it: in a file you write by hand, such as a theme's `"base"`, use the English names. Commands, options, file names, the keys of a condition (`branch=main`) and `ccbar --help` stay English too.

The screenshots below are the same sample session as in the rest of the docs: the status line, the editor, the Settings view and the first launch.

## Français

![The framed status line, in French](screenshots/fr/statusline-framed.png)

![The editor, in French](screenshots/fr/editor.png)

![The Settings view, in French](screenshots/fr/editor-settings.png)

![The first launch, in French](screenshots/fr/welcome.png)

## Español

![The framed status line, in Spanish](screenshots/es/statusline-framed.png)

![The editor, in Spanish](screenshots/es/editor.png)

![The Settings view, in Spanish](screenshots/es/editor-settings.png)

![The first launch, in Spanish](screenshots/es/welcome.png)

## Deutsch

![The framed status line, in German](screenshots/de/statusline-framed.png)

![The editor, in German](screenshots/de/editor.png)

![The Settings view, in German](screenshots/de/editor-settings.png)

![The first launch, in German](screenshots/de/welcome.png)
