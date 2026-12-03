[ccbar](../README.md) · [Docs](README.md)

# Troubleshooting

When the status line does not show, or shows something old, run `ccbar doctor`. It checks Claude Code's settings (status line set, pointing at this copy of ccbar, not overridden by the project, `disableAllHooks`), runs the exact command Claude Code runs and times it, checks your config and the project's, looks for slow elements, tells when Claude Code last called ccbar, and checks the terminal (UTF-8, 24-bit color). Each problem comes with its fix; the exit code is 1 when something is broken.

```
✓ installed in ~/.claude/settings.json
⚠ Claude Code runs another copy of ccbar: ~/.local/share/ccbar/ccbar.py
  this one is ~/ccbar/ccbar.py; ccbar install makes Claude Code use it
✓ the command works: 7 lines in 62 ms
✓ last call from Claude Code 12 s ago
```

Claude Code reads the status line setting when it starts: after `ccbar install`, restart it.

Python never keeps the compiled code of a script it runs directly, so `python3 ccbar.py render` would compile ccbar's thousands of lines at every render. `ccbar install` therefore writes a two-line launcher, `ccbar_run.py`, next to `ccbar.py` and points Claude Code at it: the launcher imports ccbar, whose compiled code Python keeps, and each render takes about half the time. An install from an earlier version moves onto it at its first render, and `ccbar doctor` warns when Claude Code still runs `ccbar.py` directly. Packages (pipx, AUR, Homebrew) run their `ccbar` command, which works this way too, with the compiled code made when the package is installed.

## Uninstall

```sh
ccbar uninstall                               # restore your previous status line
rm -rf ~/.local/bin/ccbar ~/.local/share/ccbar ~/.config/ccbar   # the launcher is in ~/.local/share/ccbar
```
