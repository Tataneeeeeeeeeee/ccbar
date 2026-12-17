"""ccbar - build your own Claude Code status line.

Usage:
  ccbar                 open the visual editor
  ccbar render          render the status line (the command Claude Code runs; JSON on stdin)
  ccbar render --format tmux|waybar|polybar|plain  the status line for another bar, from the last session
                        (--preset NAME, --line N, --width N, --join TEXT, -s: sample data)
  ccbar watch           a live dashboard: quotas, spending, what Claude is doing, the last days
                        (--interval SECONDS, --once, -s: sample data)
  ccbar preview [-s]    print the status line in this terminal (-s: sample data, -w: follow changes)
  ccbar install         hook ccbar into ~/.claude/settings.json
  ccbar uninstall       restore the status line you had before ccbar
  ccbar presets         list saved and built-in presets
  ccbar save NAME       save the current layout as a preset
  ccbar load NAME|FILE|URL  switch to a preset, a layout file, gallery/NAME or a URL
                        (the current layout goes to 'autosave')
  ccbar delete NAME     delete a saved preset
  ccbar gallery         list the presets of the online gallery (ccbar load gallery/NAME)
  ccbar export FILE     write the current layout to a file, to share it
  ccbar export FILE.svg [PRESET]  a picture of the status line, with the sample data
                        (--theme NAME, --width N, --live: your last session's data)
  ccbar share NAME [PRESET]  propose your layout (or a preset) for the gallery (--theme NAME: a theme)
  ccbar themes          list the themes, yours too (ccbar theme new|add|import|use|delete)
  ccbar theme new|add|use|delete NAME  make, install, use or delete a theme of yours
  ccbar theme import FILE  make a theme of your terminal's colors: an Alacritty, Kitty, iTerm2, base16,
                        Windows Terminal, Xresources or Ghostty scheme (--use: use it, --name NAME)
  ccbar preview NAME    preview a preset without loading it (--theme NAME to try a theme)
  ccbar demo            show every preset and theme in turn, the gallery's too, with sample data
                        (--presets or --themes only, --delay SECONDS, --loop, --no-gallery,
                        --mine: yours too, --only-mine: yours only)
  ccbar project         which config applies in this folder (a .ccbar.json here or above)
  ccbar project init [PRESET]  create ./.ccbar.json from your layout or a preset
  ccbar trust [FILE]    let a project's .ccbar.json run its commands
  ccbar edit [FILE]     open the editor on a layout file (default: this project's .ccbar.json)
  ccbar usage           what your sessions cost, day by day (--projects, --models, --csv)
  ccbar stats           the last 7 days: cost per day, quota peaks, busiest hours
                        (--days N: the last N days, up to 90 · --json · --no-color)
  ccbar backup [FILE]   save your config, presets and themes in one file, to move them to another machine
                        (--history: your usage too)
  ccbar restore FILE    put a backup back, after showing what it changes (--undo: take the last restore back)
  ccbar doctor          find out why the status line does not show (or is slow)
                        (--time: what a render's time is made of, element by element)
  ccbar update          update ccbar (--check: only look · --ref TAG: install that version)
  ccbar modules         list the available elements, and your Python elements (py)
  ccbar completion SHELL  print the Tab completion for bash, zsh, fish or powershell (see docs/commands.md)
                        (powershell --install: add it to your PowerShell profile, --uninstall: take it out)
  ccbar path            print the config file path

Every line has three zones (left, center, right). Elements can be moved
anywhere, duplicated and styled (colors, background, margins, frames...).
Config: ~/.config/ccbar/config.json (override the folder with CCBAR_HOME);
a .ccbar.json in a project folder overrides it there.
"""

__version__ = "2.8.0"
USAGE = __doc__  # for ccbar --help: in the package, each module has a __doc__ of its own

# The package's entry point, as ccbar.py has it: import ccbar; ccbar.main(). Imported last, once __version__ is
# there for the modules that import it. tools/bundle.py leaves these lines out of ccbar.py, which defines main().
from .cli import main  # noqa: E402
__all__ = ["main"]
