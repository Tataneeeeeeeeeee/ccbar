[ccbar](../README.md) · [Docs](README.md) · [Français](fr/troubleshooting.md)

# Troubleshooting

When the status line does not show, or shows something old, run `ccbar doctor`. It checks Claude Code's settings (status line set, pointing at this copy of ccbar, not overridden by the project, `disableAllHooks`), runs the exact command Claude Code runs and times it, checks your config and the project's, times a render of your layout with what Claude Code last sent and names the elements that cost the most (git, the PR, your commands), tells when Claude Code last called ccbar, and checks the terminal (UTF-8, 24-bit color). Each problem comes with its fix; the exit code is 1 when something is broken.

```
✓ installed in ~/.claude/settings.json
⚠ Claude Code runs another copy of ccbar: ~/.local/share/ccbar/ccbar.py
  this one is ~/ccbar/ccbar.py; ccbar install makes Claude Code use it
✓ the command works: 7 lines in 62 ms
✓ last call from Claude Code 12 s ago
```

Claude Code reads the status line setting when it starts: after `ccbar install`, restart it.

## A slow status line

Claude Code starts the status line command at each refresh and waits for it, so ccbar keeps a render short: a new Python process, ccbar's compiled code, the few files it reads, and only what your layout needs (git only in a repository, your `cmd` elements). With the built-in presets it takes a few milliseconds on top of Python's own start. `ccbar doctor` names an element that takes more than 100 ms on its own, with what to do about it:

- **A `cmd` element** runs its command at each refresh: give it a delay, **Run again after** (`every`: 60 runs it once a minute, and the refreshes in between show what it printed), or make the command faster.
- **A `py` element** runs your Python code at each refresh, in ccbar's process: keep `render()` quick, and import what it needs inside it only when it needs it.
- **Git status** in a very large repository: `git config core.untrackedCache true` and `git config core.fsmonitor true` speed `git status` up there, or show the branch alone, which needs no `git status`.

`ccbar doctor --time` adds what the time is made of: the command Claude Code runs (the median of 5 runs), split into Python's start, loading ccbar and the rest (the shell, the files, the elements, git), then each element of your layout as a new process renders it, slowest first:

```
the status line command        36.8 ms  median of 5 runs
  Python starts                10.2 ms
  ccbar loads                  13.0 ms
  the render                   13.5 ms  the rest: files, elements, git
the render, in this process     3.2 ms  each element as in a new process
  Git branch                    2.0 ms
  Git status                    1.9 ms
  12 other elements             0.3 ms
```

Python never keeps the compiled code of a script it runs directly, so `python3 ccbar.py render` would compile ccbar's thousands of lines at every render. `ccbar install` therefore writes a two-line launcher, `ccbar_run.py`, next to `ccbar.py` and points Claude Code at it: the launcher imports ccbar, whose compiled code Python keeps, and each render takes about half the time. An install from an earlier version moves onto it at its first render, and `ccbar doctor` warns when Claude Code still runs `ccbar.py` directly. Packages (pipx, AUR, Homebrew) run their `ccbar` command, which works this way too, with the compiled code made when the package is installed.

## Terminals without Unicode

When bars, arrows and symbols show as `?` or boxes (a terminal that is not UTF-8, a font without them), turn on **ASCII only** in the settings (`g`), or set `CCBAR_ASCII=1` (`0` forces it off). Every character of the status line then gets an ASCII stand-in exactly as wide, so the layout does not move: bars become `###---`, `→` becomes `>`, `✓` becomes `v`, the git stash `s`, the reset time `@`, frames and rules `| - + < >`, and letters lose their accents (`été` → `ete`). It applies to your own text too, since a terminal that cannot show `→` cannot show `é` either, and to the editor: its boxes, arrows and marks, with `⏎` written `Enter` where it names the key. `ccbar doctor` suggests it when the locale is not UTF-8. The setting is yours: loading a preset keeps it.

Claude Code trims the spaces at the start of a row, and the blank character ccbar uses to keep them is not ASCII: in ASCII mode, a row that starts with spaces (a right-aligned zone, a blank line) can move left or disappear.

```
Unicode  5h ▰▰▰▰▱▱  63% ↻ 15:59 ⚠ full 15:46 main ●3 ↑1 ⚑1 │ PR #42 ✓
ASCII    5h ####--  63% @ 15:59 ! full 15:46 main *3 ^1 s1 | PR #42 v
```

![The editor in ASCII mode](screenshots/editor-ascii.png)

## No colors

ccbar follows [`NO_COLOR`](https://no-color.org): when it is set (to anything but an empty value), the status line, `ccbar preview`, the other commands and the editor show no colors. Bold and dim stay, and an element with a background shows in reverse video, so a block stays a block; bars keep their two characters (`█░`, `━─`), which differ without colors. In the editor, the selected element is also underlined. `ccbar doctor` says when it is on. Claude Code passes its environment to the status line, so `NO_COLOR` set where you start `claude` applies there too.

## Uninstall

```sh
ccbar uninstall                               # restore your previous status line
rm -rf ~/.local/bin/ccbar ~/.local/share/ccbar ~/.config/ccbar   # the launcher is in ~/.local/share/ccbar
```
