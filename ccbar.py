#!/usr/bin/env python3
"""ccbar - build your own Claude Code status line.

Usage:
  ccbar                 open the visual editor
  ccbar render          render the status line (the command Claude Code runs; JSON on stdin)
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
  ccbar share NAME [PRESET]  propose your layout (or a preset) for the gallery (--theme NAME: a theme)
  ccbar themes          list the themes, yours too (ccbar theme new|add|use|delete)
  ccbar theme new|add|use|delete NAME  make, install, use or delete a theme of yours
  ccbar preview NAME    preview a preset without loading it (--theme NAME to try a theme)
  ccbar project         which config applies in this folder (a .ccbar.json here or above)
  ccbar project init [PRESET]  create ./.ccbar.json from your layout or a preset
  ccbar trust [FILE]    let a project's .ccbar.json run its commands
  ccbar edit [FILE]     open the editor on a layout file (default: this project's .ccbar.json)
  ccbar usage           what your sessions cost, day by day (--projects, --models, --csv)
  ccbar backup [FILE]   save your config, presets and themes in one file (--history: your usage too)
  ccbar restore FILE    put a backup back, after showing what it changes
  ccbar doctor          find out why the status line does not show (or is slow)
  ccbar update          update ccbar (--check: only look · --ref TAG: install that version)
  ccbar modules         list the available elements
  ccbar completion SHELL  print the Tab completion for bash, zsh, fish or powershell (see docs/commands.md)
  ccbar path            print the config file path

Every line has three zones (left, center, right). Elements can be moved
anywhere, duplicated and styled (colors, background, margins, frames...).
Config: ~/.config/ccbar/config.json (override the folder with CCBAR_HOME);
a .ccbar.json in a project folder overrides it there.
"""
import contextlib
import copy
import datetime
import fnmatch
import json
import locale
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
import unicodedata

__version__ = "2.2.0"
REPO = "Tataneeeeeeeeeee/ccbar"

HOME = os.path.expanduser("~")
WINDOWS = os.name == "nt"
# A fixed path (not XDG_CONFIG_HOME): the editor and Claude Code must read the same file.
CONF_DIR = os.environ.get("CCBAR_HOME") or os.path.join(HOME, ".config", "ccbar")
CONF_PATH = os.path.join(CONF_DIR, "config.json")
LAST_INPUT = os.path.join(CONF_DIR, "last-input.json")
LAST_COLUMNS = os.path.join(CONF_DIR, "last-columns")  # Claude Code's terminal width at the last render
PRESETS_DIR = os.path.join(CONF_DIR, "presets")
TRUST_PATH = os.path.join(CONF_DIR, "trusted.json")  # project files allowed to run commands: path -> sha256
HISTORY = os.path.join(CONF_DIR, "history.json")  # cost per day, last cost and trend points per session
THEMES_DIR = os.path.join(CONF_DIR, "themes")  # your own themes, NAME.json
UPDATE_CHECK = os.path.join(CONF_DIR, "update-check.json")  # the update element's last check: when, what it found
PROJECT_FILE = ".ccbar.json"
SETTINGS = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(HOME, ".claude"), "settings.json")
SELF = os.path.realpath(__file__)


def _detect_lang():
    for var in ("CCBAR_LANG", "LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(var)
        if value:
            return "fr" if value.lower().startswith("fr") else "en"
    return "en"


LANG = _detect_lang()


def _(en, fr=None):
    """Pick the UI string for the current language (English unless the locale is French)."""
    return fr if LANG == "fr" and fr else en


# --------------------------------------------------------------------------- colors, styles, glyphs

COLORS = {
    "default": None, "auto": "auto",
    "black": 0, "red": 1, "green": 2, "yellow": 3, "blue": 4, "magenta": 5, "cyan": 6, "white": 7, "gray": 8,
    "darkgray": 236, "claude": 173, "orange": 208, "gold": 220, "lime": 154, "teal": 37, "sky": 117,
    "navy": 17, "purple": 141, "pink": 211,
}
COLOR_NAMES = list(COLORS)
BG_NAMES = [c for c in COLOR_NAMES if c != "auto"]
# 256-color fallback for terminals limited to 8 colors
COLOR_FALLBACK = {173: 3, 208: 3, 220: 3, 154: 2, 37: 6, 117: 6, 141: 5, 211: 5, 236: 0, 17: 4}
COLOR_KEYS = ("color", "bg", "title_color", "separator_color")
HEX = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})$")

# A theme gives each color name its own shade; "none" keeps the terminal's colors.
THEMES = {
    "none": {},
    "catppuccin": {
        "black": "#45475a", "red": "#f38ba8", "green": "#a6e3a1", "yellow": "#f9e2af", "blue": "#89b4fa",
        "magenta": "#cba6f7", "cyan": "#94e2d5", "white": "#cdd6f4", "gray": "#7f849c", "darkgray": "#313244",
        "claude": "#fab387", "orange": "#fab387", "gold": "#f9e2af", "lime": "#a6e3a1", "teal": "#94e2d5",
        "sky": "#89dceb", "navy": "#313d5c", "purple": "#b4befe", "pink": "#f5c2e7",
    },
    "nord": {
        "black": "#3b4252", "red": "#bf616a", "green": "#a3be8c", "yellow": "#ebcb8b", "blue": "#81a1c1",
        "magenta": "#b48ead", "cyan": "#88c0d0", "white": "#e5e9f0", "gray": "#7b88a1", "darkgray": "#434c5e",
        "claude": "#d08770", "orange": "#d08770", "gold": "#ebcb8b", "lime": "#a3be8c", "teal": "#8fbcbb",
        "sky": "#88c0d0", "navy": "#5e81ac", "purple": "#b48ead", "pink": "#c895bf",
    },
    "dracula": {
        "black": "#44475a", "red": "#ff5555", "green": "#50fa7b", "yellow": "#f1fa8c", "blue": "#bd93f9",
        "magenta": "#ff79c6", "cyan": "#8be9fd", "white": "#f8f8f2", "gray": "#6272a4", "darkgray": "#44475a",
        "claude": "#ffb86c", "orange": "#ffb86c", "gold": "#f1fa8c", "lime": "#50fa7b", "teal": "#8be9fd",
        "sky": "#8be9fd", "navy": "#44475a", "purple": "#bd93f9", "pink": "#ff79c6",
    },
    "gruvbox": {
        "black": "#3c3836", "red": "#fb4934", "green": "#b8bb26", "yellow": "#fabd2f", "blue": "#83a598",
        "magenta": "#d3869b", "cyan": "#8ec07c", "white": "#ebdbb2", "gray": "#928374", "darkgray": "#504945",
        "claude": "#fe8019", "orange": "#fe8019", "gold": "#fabd2f", "lime": "#b8bb26", "teal": "#8ec07c",
        "sky": "#83a598", "navy": "#076678", "purple": "#d3869b", "pink": "#d3869b",
    },
    "light": {  # for light terminals: dark text, light backgrounds
        "black": "#d4d4d8", "red": "#c8312b", "green": "#3f8f3f", "yellow": "#a86b00", "blue": "#2f62d6",
        "magenta": "#a626a4", "cyan": "#0f7f86", "white": "#383a42", "gray": "#6e7079", "darkgray": "#c4c5cb",
        "claude": "#c15f3c", "orange": "#c25400", "gold": "#9a7700", "lime": "#4d8a1f", "teal": "#0f7f86",
        "sky": "#2f7fc1", "navy": "#dce6f7", "purple": "#7c4dcc", "pink": "#c2477f",
    },
}
BASIC_RGB = [(0, 0, 0), (205, 49, 49), (13, 188, 121), (229, 229, 16), (36, 114, 200), (188, 63, 188),
             (17, 168, 205), (229, 229, 229)]


def hex_rgb(value):
    m = HEX.match(value) if isinstance(value, str) else None
    if not m:
        return None
    h = m.group(1) if len(m.group(1)) == 6 else "".join(c * 2 for c in m.group(1))
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def is_color(value):
    return value in COLORS or hex_rgb(value) is not None


THEMEABLE = [c for c in COLOR_NAMES if c not in ("default", "auto")]  # the 19 names a theme shades
XTERM16 = ["#000000", "#cd0000", "#00cd00", "#cdcd00", "#0000ee", "#cd00cd", "#00cdcd", "#e5e5e5",
           "#7f7f7f", "#ff0000", "#00ff00", "#ffff00", "#5c5cff", "#ff00ff", "#00ffff", "#ffffff"]


def xterm_hex(index):
    """The usual shade of a 256-color index."""
    if index < 16:
        return XTERM16[index]
    if index >= 232:
        v = 8 + (index - 232) * 10
        return f"#{v:02x}{v:02x}{v:02x}"
    i = index - 16
    steps = [0, 95, 135, 175, 215, 255]
    return "#" + "".join(f"{steps[c]:02x}" for c in (i // 36, i // 6 % 6, i % 6))


def theme_path(name):
    return os.path.join(THEMES_DIR, name + ".json")


def custom_themes():
    try:
        files = os.listdir(THEMES_DIR)
    except OSError:
        return []
    return sorted(f[:-5] for f in files if f.endswith(".json") and PRESET_NAME.match(f[:-5]) and f[:-5] not in THEMES)


def all_themes():
    return list(THEMES) + custom_themes()


def check_theme(data):
    """(palette, problems) of a theme's JSON: its base's shades with its own colors over them."""
    if not isinstance(data, dict):
        return {}, [_("a theme is a JSON object", "un thème est un objet JSON")]
    problems = []
    base = data.get("base", "none")
    if base not in THEMES:
        problems.append(_(f"unknown base '{base}' (bases: {', '.join(THEMES)})",
                          f"base inconnue « {base} » (bases : {', '.join(THEMES)})"))
        base = "none"
    palette = dict(THEMES[base])
    colors = data.get("colors", {})
    if not isinstance(colors, dict):
        return palette, problems + [_("\"colors\" is not an object", "\"colors\" n'est pas un objet")]
    for key, value in colors.items():
        if key not in THEMEABLE:
            problems.append(_(f"unknown color name '{key}'", f"nom de couleur inconnu « {key} »"))
        elif not isinstance(value, str) or not HEX.match(value):
            problems.append(_(f"{key}: '{value}' is not a #rrggbb color", f"{key} : « {value} » n'est pas une couleur #rrvvbb"))
        else:
            palette[key] = value
    return palette, problems


_theme_cache = {}


def read_theme(name):
    """(palette, problems) of one of your themes; ({}, [why]) when it cannot be read."""
    path = theme_path(name)
    try:
        mtime = os.stat(path).st_mtime_ns
    except OSError:
        return {}, [_(f"no theme named '{name}'", f"aucun thème nommé « {name} »")]
    hit = _theme_cache.get(path)
    if hit and hit[0] == mtime:
        return hit[1]
    try:
        with open(path, encoding="utf-8") as f:
            result = check_theme(json.load(f))
    except (OSError, ValueError) as e:
        result = ({}, [_(f"cannot read {path}: {e}", f"impossible de lire {path} : {e}")])
    _theme_cache[path] = (mtime, result)
    return result


def theme_palette(theme):
    if isinstance(theme, dict):  # a palette itself: previews of a theme that is not installed
        return theme
    if not isinstance(theme, str) or theme in THEMES or not PRESET_NAME.match(theme):
        return THEMES.get(theme, {}) if isinstance(theme, str) else {}
    return read_theme(theme)[0]


def resolve_color(name, theme=None):
    """What the terminal gets for a color: a 256-color index, an (r, g, b) tuple, or None (its default)."""
    if not isinstance(name, str):
        return None
    if name.startswith("#"):
        return hex_rgb(name)
    themed = theme_palette(theme or "none").get(name)
    if themed:
        return hex_rgb(themed)
    c = COLORS.get(name)
    return c if isinstance(c, int) else None


def rgb_to_256(rgb):
    """Closest xterm-256 color (6x6x6 cube or gray ramp)."""
    levels = [0, 95, 135, 175, 215, 255]
    idx = [min(range(6), key=lambda i: abs(levels[i] - v)) for v in rgb]
    cube = tuple(levels[i] for i in idx)
    gray = max(0, min(23, round((sum(rgb) / 3 - 8) / 10)))
    gray_rgb = (8 + gray * 10,) * 3

    def dist(a):
        return sum((x - y) ** 2 for x, y in zip(a, rgb))
    return 16 + 36 * idx[0] + 6 * idx[1] + idx[2] if dist(cube) <= dist(gray_rgb) else 232 + gray


def rgb_to_8(rgb):
    return min(range(8), key=lambda i: sum((x - y) ** 2 for x, y in zip(BASIC_RGB[i], rgb)))


STYLES = ["normal", "dim", "bold"]
JOINS = ["sep", "space", "none"]
ZONES = ["left", "center", "right"]

BARS = {
    "blocks": ("█", "░"), "pills": ("▰", "▱"), "squares": ("■", "□"), "line": ("━", "─"),
    "dots": ("●", "○"), "braille": ("⣿", "⣀"), "ascii": ("#", "-"),
}
RULE_CHARS = {
    "thin": "─", "thick": "━", "double": "═", "dotted": "┄", "dashed": "╌", "dots": "·",
    "bullets": "•", "hyphen": "-", "equals": "=", "wave": "~", "block": "▀", "shade": "░",
}
SEP_CHARS = ["│", "┃", "┆", "┊", "║", "·", "•", "/", "⟩", "❯", "▸", "»", "—", "◆", "⋮"]
DECO_CHARS = ["✻", "✦", "✧", "◆", "◇", "●", "○", "■", "□", "▶", "▸", "❯", "➜", "★", "☆", "❖", "⟡", "∙",
              "⋯", "▌", "▐", "░", "▒", "▓", "█", "╱", "╲", "⣿"]
WRAPS = {"[ ]": ("[", "]"), "( )": ("(", ")"), "⟨ ⟩": ("⟨", "⟩"), "{ }": ("{", "}"), "« »": ("« ", " »"),
         "‹ ›": ("‹", "›"), "▕ ▏": ("▕", "▏"), "│ │": ("│ ", " │"), "⌈ ⌋": ("⌈", "⌋"), "╭ ╯": ("╭ ", " ╯")}
SEPARATORS = [" | ", " │ ", " ┃ ", " ┊ ", " · ", " • ", " / ", " ❯ ", " » ", " ⟩ ", " ─ ", " ◆ ", "  ", "   "]

# Claude Code drops lines made only of spaces and trims leading spaces. U+2800 (braille blank)
# looks empty but is not whitespace, so it keeps blank lines and right-aligned zones in place.
BLANK = "⠀"


# ASCII mode, for terminals that cannot show Unicode: every character gets a stand-in exactly as wide, so the
# layout is the same as in Unicode. Letters lose their accents (é → e).
ASCII_MAP = {
    "█": "#", "░": "-", "▒": "=", "▓": "#", "▰": "#", "▱": "-", "■": "#", "□": "-", "━": "=", "─": "-",
    "═": "=", "┄": "-", "╌": "-", "▀": "#", "▌": "|", "▐": "|", "▕": "|", "▏": "|", "⣿": "#", "⣀": ".",
    "▁": "_", "▂": "_", "▃": ".", "▄": "-", "▅": "-", "▆": "=", "▇": "#",
    "●": "*", "○": "o", "◉": "o", "◐": "o", "◦": "o", "◆": "*", "◇": "o", "★": "*", "☆": "+", "✦": "*", "✧": "+",
    "✻": "*", "❖": "*", "⟡": "*", "∙": ".", "·": ".", "•": "*", "⋮": ":", "⋯": ".", "…": ".", "—": "-",
    "│": "|", "┃": "|", "┆": "|", "┊": "|", "║": "|", "╱": "/", "╲": "\\",
    "╭": "+", "╮": "+", "╯": "+", "╰": "+", "├": "+", "┤": "+",
    "⟨": "<", "⟩": ">", "‹": "<", "›": ">", "«": "<", "»": ">", "⌈": "[", "⌋": "]",
    "❯": ">", "▸": ">", "▶": ">", "➜": ">", "→": ">", "←": "<", "↑": "^", "↓": "v", "↻": "@", "↵": "<",
    "⚑": "s", "⚠": "!", "✓": "v", "✗": "x", "≥": ">", "⎇": "&", "⏎": "<",
}
_ascii_cache = {}


def ascii_char(ch):
    """The ASCII stand-in of a character, as wide as it."""
    if ch < "\x80":
        return ch
    hit = _ascii_cache.get(ch)
    if hit is not None:
        return hit
    out = ASCII_MAP.get(ch)
    if out is None:
        folded = "".join(c for c in unicodedata.normalize("NFKD", ch) if c < "\x80")
        name = unicodedata.name(ch, "")
        if folded:
            out = folded
        elif ch == "\u2800":  # the braille blank
            out = " "
        elif name.startswith("BOX DRAWINGS"):
            out = "|" if "VERTICAL" in name and "HORIZONTAL" not in name else "-" if "HORIZONTAL" in name else "+"
        elif name.startswith(("BRAILLE", "FULL BLOCK", "LOWER", "UPPER")) or "SHADE" in name:
            out = "#"
        elif "ARROW" in name:
            out = next((v for k, v in (("RIGHT", ">"), ("LEFT", "<"), ("UP", "^"), ("DOWN", "v")) if k in name), ">")
        elif "TRIANGLE" in name or "ANGLE" in name:
            out = "<" if "LEFT" in name else ">"
        elif any(k in name for k in ("BULLET", "CIRCLE", "STAR", "DIAMOND", "ASTERISK", "SQUARE", "FLORETTE")):
            out = "o" if "WHITE" in name and ("CIRCLE" in name or "BULLET" in name) else "*"
        else:
            out = "?"
    width = char_width(ch)
    out = (out * width)[:width] if len(out) == 1 else (out + " " * width)[:width]
    _ascii_cache[ch] = out
    return out


def ascii_text(text):
    return text if text.isascii() else "".join(ascii_char(c) for c in text)


def ascii_mode(cfg):
    """ASCII mode: the setting, or CCBAR_ASCII=1 / 0 to force it."""
    forced = os.environ.get("CCBAR_ASCII", "")
    if forced in ("0", "1"):
        return forced == "1"
    return bool(isinstance(cfg, dict) and cfg.get("ascii"))


def seg(text, color=None, style="", link=None, bg=None):
    """A styled run of text: (text, color, style, hyperlink, background)."""
    return (str(text), color, style, link, bg)


# --------------------------------------------------------------------------- helpers

def char_width(ch):
    if unicodedata.combining(ch):
        return 0
    return 2 if unicodedata.east_asian_width(ch) in "WF" else 1


def text_width(s):
    return sum(char_width(c) for c in s)


def clip(s, width):
    out, w = "", 0
    for c in s:
        k = char_width(c)
        if w + k > width:
            break
        out += c
        w += k
    return out


def fit(s, width):
    """The text in `width` columns, cut with "…" when it is longer."""
    return s if text_width(s) <= width else clip(s, max(0, width - 1)) + "…" if width > 0 else ""


def segs_width(segs):
    return sum(text_width(s[0]) for s in segs)


def get(data, path, default=None):
    """Dotted lookup in nested dicts; None and missing keys give `default`."""
    cur = data
    for key in path.split("."):
        if isinstance(cur, dict) and cur.get(key) is not None:
            cur = cur[key]
        else:
            return default
    return cur


def fmt_tokens(n):
    n = float(n)
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1000:
        return f"{n / 1000:.1f}k"
    return f"{n:.0f}"


def fmt_duration(sec):
    sec = int(sec)
    if sec >= 3600:
        return f"{sec // 3600}h{(sec % 3600) // 60:02d}m"
    if sec >= 60:
        return f"{sec // 60}m{sec % 60:02d}s"
    return f"{sec}s"


def fmt_remaining(epoch, now):
    d = max(0, int(float(epoch) - now))
    if d >= 86400:
        return f"{d // 86400}{_('d', 'j')}{(d % 86400) // 3600}h"
    if d >= 3600:
        return f"{d // 3600}h{(d % 3600) // 60:02d}"
    return f"{d // 60}m"


def bar(pct, width, style):
    full, empty = BARS.get(style, BARS["blocks"])
    width = max(0, int(width))
    n = int(round(max(0.0, min(100.0, float(pct))) * width / 100))
    return full * n + empty * (width - n)


def join_spaced(parts):
    """Join groups of segments with single spaces, skipping empty groups."""
    out = []
    for part in parts:
        if part:
            if out:
                out.append(seg(" "))
            out += part
    return out


_git_cache = {}


def git_branch(path):
    hit = _git_cache.get(path)
    if hit and time.time() - hit[0] < 2:
        return hit[1]
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    branch = None
    for args in (["symbolic-ref", "--short", "-q", "HEAD"], ["rev-parse", "--short", "HEAD"]):
        try:
            r = subprocess.run(["git", "-C", path, *args], capture_output=True, text=True, timeout=0.8, env=env)
        except Exception:
            break
        if r.returncode == 0 and r.stdout.strip():
            branch = r.stdout.strip()
            break
    _git_cache[path] = (time.time(), branch)
    return branch


_status_cache = {}


def _git(path, *args, timeout=1.0):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")  # never take the index lock a running git command needs
    return subprocess.run(["git", "-C", path, *args], capture_output=True, text=True, timeout=timeout, env=env)


def git_status(path):
    """{changed, ahead, behind, stash} for the repository at path (cached 2 s), or None outside a repository."""
    hit = _status_cache.get(path)
    if hit and time.time() - hit[0] < 2:
        return hit[1]
    status = None
    try:
        r = _git(path, "status", "--porcelain=v2", "--branch")
        if r.returncode == 0:
            status = {"changed": 0, "ahead": 0, "behind": 0, "stash": 0, "branch": None}
            oid = None
            for line in r.stdout.splitlines():
                if line.startswith("# branch.head "):
                    head = line[len("# branch.head "):].strip()
                    status["branch"] = None if head == "(detached)" else head
                elif line.startswith("# branch.oid "):
                    oid = line.split()[2]
                elif line.startswith("# branch.ab "):
                    ahead, behind = line.split()[2:4]
                    status["ahead"], status["behind"] = int(ahead), -int(behind)
                elif line[:1] in ("1", "2", "u", "?"):
                    status["changed"] += 1
            if not status["branch"] and oid and oid != "(initial)":
                status["branch"] = oid[:7]  # detached: the commit, as git_branch shows it
            s = _git(path, "rev-list", "--walk-reflogs", "--count", "refs/stash")
            if s.returncode == 0 and s.stdout.strip().isdigit():
                status["stash"] = int(s.stdout.strip())
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        status = None
    _status_cache[path] = (time.time(), status)
    return status


class Ctx:
    """What a module needs to render: the session JSON, the config, the clock."""

    def __init__(self, data, cfg, raw="", sample=False):
        self.d = data if isinstance(data, dict) else {}
        self.cfg = cfg
        self.raw = raw
        self.sample = sample
        self.now = time.time()
        self._history = None
        self.levels = None  # (yellow from, red from) of the element being rendered, when it has its own
        self.ascii = ascii_mode(cfg)

    def history(self):
        if self._history is None:
            self._history = read_history()
        return self._history

    def color(self, name, pct=None):
        """Resolve 'auto' to green / yellow / red from a percentage and the thresholds."""
        if name != "auto":
            return name
        if pct is None:
            return None
        warn, crit = self.cfg.get("warn", 50), self.cfg.get("crit", 80)
        if self.levels:
            warn, crit = self.levels[0] or warn, self.levels[1] or crit
        return level_color(float(pct), float(warn), float(crit))


# --------------------------------------------------------------------------- usage history
# ccbar render adds what each session spent since its previous render to the day it happened, so totals
# cover every session, including the ones running side by side.

HISTORY_STEP = 60  # seconds between two trend points of a session
HISTORY_POINTS = 240  # points kept per session (4 hours)
SESSION_KEEP = 14 * 86400  # a session not seen for that long is forgotten (its spending stays in the days)
POINTS_KEEP = 2 * 86400  # ...and its trend points sooner
DAYS_KEEP = 400


def read_history():
    try:
        with open(HISTORY, encoding="utf-8") as f:
            h = json.load(f)
    except (OSError, ValueError):
        h = {}
    if not isinstance(h, dict):
        h = {}
    for key in ("days", "sessions", "projects", "models"):
        if not isinstance(h.get(key), dict):
            h[key] = {}
    return h


class locked:
    """An exclusive lock on a file next to the history, where the platform has one (no-op otherwise)."""

    def __init__(self, path):
        self.path, self.f = path, None

    def __enter__(self):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            self.f = open(self.path, "a+")
            if WINDOWS:
                import msvcrt
                self.f.seek(0)
                msvcrt.locking(self.f.fileno(), msvcrt.LK_LOCK, 1)  # retries for 10 s, then OSError
            else:
                import fcntl
                fcntl.flock(self.f, fcntl.LOCK_EX)
        except (ImportError, OSError):
            if self.f:
                self.f.close()
            self.f = None
        return self

    def __exit__(self, *exc):
        if self.f:
            if WINDOWS:
                import msvcrt
                try:
                    self.f.seek(0)
                    msvcrt.locking(self.f.fileno(), msvcrt.LK_UNLCK, 1)
                except OSError:
                    pass
            self.f.close()  # closing releases the lock


def day_key(t):
    return time.strftime("%Y-%m-%d", time.localtime(t))


# Day and month names in French, as a French locale writes them: when the UI is French, dates use them whatever
# locale the system has (often none in French), so they match the words around them.
FRENCH_DATES = {
    "a": ("lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."),
    "A": ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"),
    "b": ("janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."),
    "B": ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre",
          "décembre"),
}


def fmt_date(when, fmt):
    """when.strftime(fmt) (a datetime or a date), with French day and month names (%a %A %b %B) in French."""
    if LANG == "fr":
        def name(m):
            code = m.group(1)
            if code not in FRENCH_DATES:
                return m.group()
            return FRENCH_DATES[code][when.weekday() if code in "aA" else when.month - 1].replace("%", "%%")
        fmt = re.sub(r"%(.)", name, fmt)
    return when.strftime(fmt)


def _point(data, now):
    def num(path):
        v = get(data, path)
        try:
            return None if v is None else round(float(v), 4)
        except (TypeError, ValueError):
            return None
    return [int(now), num("context_window.used_percentage"), num("cost.total_cost_usd"),
            num("rate_limits.five_hour.used_percentage"), num("rate_limits.seven_day.used_percentage")]


def project_key(data):
    """The project a session belongs to: the folder Claude Code was started in."""
    folder = get(data, "workspace.project_dir") or session_folder(data)
    return folder.rstrip("/") or "/" if isinstance(folder, str) and folder else None


def model_key(data):
    """The model a session runs, as Claude Code names it (Opus 5.5…)."""
    model = get(data, "model.display_name") or get(data, "model.id")
    return str(model).strip() or None if model else None


def _add_to(group, key, day, delta):
    days = group.get(key)
    days = days if isinstance(days, dict) else {}
    days[day] = round(float(days.get(day) or 0) + delta, 6)
    group[key] = days


def record_usage(data, now=None):
    """Note a render of a real session: its new spending and, once a minute, a trend point."""
    sid = data.get("session_id") if isinstance(data, dict) else None
    try:
        cost = float(get(data, "cost.total_cost_usd"))
    except (TypeError, ValueError):
        return
    if not isinstance(sid, str) or not sid or sid == "sample":
        return
    now = time.time() if now is None else now
    with locked(HISTORY + ".lock"):
        h = read_history()
        s = h["sessions"].get(sid)
        s = s if isinstance(s, dict) else {}
        last = s.get("cost")
        # a lower cost than last time: the session started again from zero (resumed), all of it is new
        delta = cost - last if isinstance(last, (int, float)) and cost >= last else cost
        points = s.get("points") if isinstance(s.get("points"), list) else []
        new_point = not points or now - points[-1][0] >= HISTORY_STEP
        if delta <= 0 and not new_point and s:
            return  # nothing to write
        if delta > 0:
            today = day_key(now)
            h["days"][today] = round(float(h["days"].get(today) or 0) + delta, 6)
            for group, key in (("projects", project_key(data)), ("models", model_key(data))):
                if key:
                    _add_to(h[group], key, today, delta)
        if new_point:
            points = (points + [_point(data, now)])[-HISTORY_POINTS:]
        h["sessions"][sid] = {"cost": cost, "seen": int(now), "points": points}
        # forget what is old
        oldest_day = day_key(now - DAYS_KEEP * 86400)
        h["days"] = {d: v for d, v in h["days"].items() if d >= oldest_day}
        for group in ("projects", "models"):
            for key, days in list(h[group].items()):
                days = {d: v for d, v in days.items() if d >= oldest_day} if isinstance(days, dict) else {}
                if days:
                    h[group][key] = days
                else:
                    del h[group][key]
        for key, sess in list(h["sessions"].items()):
            seen = sess.get("seen", 0) if isinstance(sess, dict) else 0
            if now - seen > SESSION_KEEP:
                del h["sessions"][key]
            elif now - seen > POINTS_KEEP and sess.get("points"):
                sess["points"] = []
        try:
            write_json(HISTORY, h)
        except OSError:
            pass


PERIODS = ["today", "week", "7d", "month"]


def spent(history, period, now, project=None, model=None):
    """What all sessions (or those of a project, or a model) spent in the period: today, this week (from
    Monday), the last 7 days, this month."""
    today = datetime.date.fromtimestamp(now)
    if period == "week":
        first = today - datetime.timedelta(days=today.weekday())
    elif period == "7d":
        first = today - datetime.timedelta(days=6)
    elif period == "month":
        first = today.replace(day=1)
    else:
        first = today
    lo, hi = first.isoformat(), today.isoformat()
    if project is not None:
        days = history["projects"].get(project)
    elif model is not None:
        days = history["models"].get(model)
    else:
        days = history["days"]
    return sum(float(v or 0) for d, v in (days if isinstance(days, dict) else {}).items() if lo <= d <= hi)


SAMPLE_SPENT = {"today": 12.40, "week": 58.10, "7d": 61.35, "month": 214.80}
SAMPLE_PROJECT_SPENT = {"today": 3.20, "week": 17.45, "7d": 18.90, "month": 64.30}
SAMPLE_MODEL_SPENT = {"today": 8.20, "week": 41.75, "7d": 44.10, "month": 158.60}
SCOPES = ["all", "project", "model"]


def spent_value(c, o):
    o = o or {}
    period = o.get("period", "today")
    scope = o.get("scope")
    if c.sample:
        return {"project": SAMPLE_PROJECT_SPENT, "model": SAMPLE_MODEL_SPENT}.get(scope, SAMPLE_SPENT).get(period, 12.40)
    if scope == "project":
        key = project_key(c.d)
        return None if key is None else spent(c.history(), period, c.now, project=key)
    if scope == "model":
        key = model_key(c.d)
        return None if key is None else spent(c.history(), period, c.now, model=key)
    return spent(c.history(), period, c.now)


BUDGET_KEYS = {"today": "budget_day", "week": "budget_week", "7d": "budget_week", "month": "budget_month"}


def budget_for(cfg, period):
    """The budget of a period from the settings, or 0 (the last 7 days use the weekly one)."""
    try:
        return max(0.0, float(cfg.get(BUDGET_KEYS.get(period, "budget_day")) or 0))
    except (TypeError, ValueError):
        return 0.0


def period_bounds(period, now):
    """(start, end) timestamps of the calendar period holding `now`; None for the rolling 7 days."""
    today = datetime.date.fromtimestamp(now)
    if period == "week":
        first = today - datetime.timedelta(days=today.weekday())
        last = first + datetime.timedelta(days=7)
    elif period == "month":
        first = today.replace(day=1)
        last = (first + datetime.timedelta(days=32)).replace(day=1)
    elif period == "today":
        first, last = today, today + datetime.timedelta(days=1)
    else:
        return None
    return time.mktime(first.timetuple()), time.mktime(last.timetuple())


def spend_forecast(value, period, now, budget):
    """Like the quotas: ("full", when) if the pace passes the budget before the period ends, else ("end", amount).

    None in the first 10% of the period, with nothing spent, or with the budget already passed."""
    bounds = period_bounds(period, now)
    if not bounds or value <= 0 or (budget and value >= budget):
        return None
    start, end = bounds
    elapsed = now - start
    if elapsed < (end - start) * 0.1:
        return None
    rate = value / elapsed
    if budget and now + (budget - value) / rate < end:
        return "full", now + (budget - value) / rate
    return "end", value + rate * (end - now)


def fmt_money(v):
    return f"${v:.0f}" if float(v).is_integer() else f"${v:.2f}"


def m_spent(c, o):
    v = spent_value(c, o)
    if v is None:
        return None
    period = o.get("period") if o.get("period") in PERIODS else "today"
    scope = o.get("scope") if o.get("scope") in SCOPES else "all"
    budget = budget_for(c.cfg, period) if scope == "all" else 0.0  # the budgets are for all sessions
    pct = v * 100 / budget if budget else None
    color = c.color(o["color"], pct)
    if o["color"] == "auto" and pct is None:
        color = "yellow"
    parts = []
    if o.get("period_name", True):
        word = {"today": _("today", "aujourd'hui"), "week": _("this week", "cette semaine"), "7d": _("7 days", "7 jours"),
                "month": _("this month", "ce mois")}[period]
        prefix = {"project": _("project", "projet"), "model": model_key(c.d) or ("Opus 5.5" if c.sample else "")}
        parts.append([seg(f"{prefix[scope]} {word}" if scope in prefix else word, None, "dim")])
    amount = [seg(f"${v:.2f}", color, o["style"])]
    if budget:
        amount.append(seg("/" + fmt_money(budget), None, "dim"))
    parts.append(amount)
    if budget and int(o.get("width") or 0) > 0:
        parts.append([seg(bar(pct, o["width"], o["bar"]), color)])
    if budget and o.get("pct"):
        parts.append([seg(f"{pct:.0f}%", color, o["style"])])
    f = spend_forecast(v, period, c.now, budget) if o.get("forecast") else None
    if f and f[0] == "full":
        when = fmt_date(datetime.datetime.fromtimestamp(f[1]), {"today": "%H:%M", "week": "%a %Hh"}.get(period, "%d/%m"))
        parts.append([seg(f"⚠ {_('budget', 'budget')} {when}", "red")])
    elif f:
        parts.append([seg(f"→ {fmt_money(round(f[1]))}", None, "dim")])
    return join_spaced(parts)


TREND_METRICS = ["context", "burn", "quota_5h", "quota_7d"]
SPARK = "▁▂▃▄▅▆▇█"
SAMPLE_TRENDS = {
    "context": [8, 10, 14, 15, 19, 23, 26, 30, 33, 35, 38, 42],
    "burn": [2.1, 3.4, 5.0, 4.2, 3.8, 6.1, 5.5, 4.4, 4.0, 4.6, 4.3, 4.36],
    "quota_5h": [20, 24, 29, 33, 38, 41, 46, 50, 54, 57, 60, 63],
    "quota_7d": [21, 21, 22, 23, 23, 24, 25, 25, 26, 26, 27, 27],
}


def trend_values(points, metric):
    """The values of a metric along a session's points; the cost rate is computed between two points."""
    if metric == "burn":
        return [max(0.0, (b[2] - a[2]) * 3600 / (b[0] - a[0])) for a, b in zip(points, points[1:])
                if a[2] is not None and b[2] is not None and b[0] > a[0]]
    i = {"context": 1, "quota_5h": 3, "quota_7d": 4}[metric]
    return [float(p[i]) for p in points if len(p) > i and p[i] is not None]


def downsample(values, n):
    """At most n values: the mean of each of n equal slices."""
    if n <= 0 or len(values) <= n:
        return list(values)
    out = []
    for k in range(n):
        chunk = values[k * len(values) // n:(k + 1) * len(values) // n] or [values[-1]]
        out.append(sum(chunk) / len(chunk))
    return out


def sparkline(values, top=None):
    """▁▂▃▅▇: 0 at the bottom, `top` (default: the highest value) at the top."""
    top = top or max(values) or 1
    return "".join(SPARK[max(0, min(len(SPARK) - 1, int(v / top * len(SPARK))))] for v in values)


def session_points(c, live=None):
    """The session's trend points from the history, with the live values as the last one."""
    sess = c.history()["sessions"].get(c.d.get("session_id"))
    points = list(sess.get("points") or []) if isinstance(sess, dict) else []
    now = live or _point(c.d, c.now)
    if not points or now[0] > points[-1][0]:
        points.append(now)
    return points


def context_forecast(points, now):
    """Minutes until the context window is full at the pace of the last 30 minutes since the last compaction.

    None without enough history (3 points over 3 minutes), when it is not growing, or beyond 4 hours."""
    pts = [(float(p[0]), float(p[1])) for p in points if len(p) > 1 and p[1] is not None]
    start = 0
    for i in range(1, len(pts)):
        if pts[i][1] < pts[i - 1][1] - 5:  # compacted (or cleared): the pace starts again
            start = i
    pts = [p for p in pts[start:] if now - p[0] <= 1800]
    if len(pts) < 3 or pts[-1][0] - pts[0][0] < 180:
        return None
    mt = sum(t for t, _v in pts) / len(pts)
    mv = sum(v for _t, v in pts) / len(pts)
    slope = sum((t - mt) * (v - mv) for t, v in pts) / sum((t - mt) ** 2 for t, _v in pts)  # % per second
    left = 100 - pts[-1][1]
    if slope <= 0 or left <= 0:
        return None
    minutes = left / slope / 60
    return minutes if minutes <= 240 else None


def fmt_minutes(m):
    m = max(1, round(m))
    return f"{m} min" if m < 60 else f"{m // 60}h{m % 60:02d}"


def m_trend(c, o):
    metric = o.get("metric") if o.get("metric") in TREND_METRICS else "context"
    if c.sample:
        values = list(SAMPLE_TRENDS[metric])
    else:
        values = trend_values(session_points(c), metric)
    if len(values) < 2:
        return None
    pct = metric != "burn"
    last = values[-1]
    try:
        n = max(2, int(o.get("points") or 12))
    except (TypeError, ValueError):
        n = 12
    line = sparkline(downsample(values, n), 100 if pct else None)
    color = o["color"]
    if color == "auto":
        color = c.color("auto", last) if pct else "yellow"
    out = []
    if o.get("show_name", True):
        name = {"context": "ctx", "burn": "$/h", "quota_5h": "5h", "quota_7d": _("7d", "7j")}[metric]
        out.append(seg(name + " ", None, "dim"))
    out.append(seg(line, color, o["style"]))
    if o.get("show_value"):
        out.append(seg(" " + (f"{last:.0f}%" if pct else f"${last:.2f}/h"), color, o["style"]))
    return out


def usage_csv(h, out):
    """Every day of the history as date,scope,name,cost rows: the day's total, then per project and model."""
    import csv
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["date", "scope", "name", "cost"])
    rows = [(d, 0, "all", "", v) for d, v in h["days"].items()]
    for order, (group, scope) in enumerate((("projects", "project"), ("models", "model")), 1):
        for name, days in h[group].items():
            rows += [(d, order, scope, name, v) for d, v in (days if isinstance(days, dict) else {}).items()]
    for d, _order, scope, name, v in sorted(rows, key=lambda r: (r[0], r[1], r[3])):
        try:
            w.writerow([d, scope, name, f"{float(v):.4f}"])
        except (TypeError, ValueError):
            continue


def cmd_usage(args):
    """Daily totals of the last weeks, with a bar each."""
    h = read_history()
    if "--csv" in args:
        return usage_csv(h, sys.stdout)
    set_time_locale()
    now = time.time()
    if not h["days"]:
        print(_("No usage yet: ccbar notes what your sessions spend each time Claude Code renders the status line.",
                "Pas encore d'usage : ccbar note ce que tes sessions dépensent à chaque rendu de la status line."))
        return
    if any(a in ("--projects", "-p") for a in args):
        return usage_by_project(h, now)
    if any(a in ("--models", "-m") for a in args):
        return usage_table(h, now, "models", _("model", "modèle"))
    weeks = 4
    for a in args:
        if a.isdigit():
            weeks = max(1, int(a))
    today = datetime.date.fromtimestamp(now)
    days = [today - datetime.timedelta(days=k) for k in range(weeks * 7 - 1, -1, -1)]
    values = [float(h["days"].get(d.isoformat()) or 0) for d in days]
    top = max(values) or 1
    for d, v in zip(days, values):
        bar = "█" * round(v / top * 30)
        mark = "\033[1m" if d == today else ""
        print(f"  {mark}{fmt_date(d, '%a %d/%m')}\033[0m  \033[33m{bar:<30}\033[0m {'$%.2f' % v if v else '·'}")
    print()
    for period, label in (("today", _("today", "aujourd'hui")), ("week", _("this week", "cette semaine")),
                          ("month", _("this month", "ce mois"))):
        print(f"  {label:<14} \033[33m${spent(h, period, now):.2f}\033[0m")


USAGE_TABS = ["days", "projects", "models"]


def short_home(path):
    """~ for the home folder, whichever separator the path uses (Claude Code on Windows may send either)."""
    return "~" + path[len(HOME):] if path == HOME or path.startswith((HOME + "/", HOME + os.sep)) else path


def cost_of(v):
    """A cost of the history as a number: 0 for what a hand edit broke."""
    try:
        return max(0.0, float(v or 0))
    except (TypeError, ValueError):
        return 0.0


def usage_days(h, now, days=28):
    """[(date, cost)] of the last days, today first."""
    today = datetime.date.fromtimestamp(now)
    return [(d, cost_of(h["days"].get(d.isoformat()))) for d in (today - datetime.timedelta(days=k) for k in range(days))]


def usage_totals(h, group, now, days=28):
    """[(name, cost)] of the projects or models ("projects", "models") over the last days, the most first."""
    today = datetime.date.fromtimestamp(now)
    lo, hi = (today - datetime.timedelta(days=days - 1)).isoformat(), today.isoformat()
    out = []
    for name, per_day in (h.get(group) or {}).items():
        if isinstance(per_day, dict):
            v = sum(cost_of(c) for d, c in per_day.items() if lo <= d <= hi)
            if v > 0:
                out.append((name, v))
    return sorted(out, key=lambda r: (-r[1], r[0]))


def usage_split(h, group, day):
    """[(name, cost)] of a day (YYYY-MM-DD) per project or model, the most first."""
    out = [(name, cost_of(per_day.get(day))) for name, per_day in (h.get(group) or {}).items()
           if isinstance(per_day, dict)]
    return sorted((r for r in out if r[1] > 0), key=lambda r: (-r[1], r[0]))


def usage_item_days(h, group, name, now, days=28):
    """[(date, cost)] of the days a project or model spent something, among the last days, the latest first."""
    per_day = (h.get(group) or {}).get(name)
    per_day = per_day if isinstance(per_day, dict) else {}
    return [(d, v) for d, v in ((d, cost_of(per_day.get(d.isoformat()))) for d, _v in usage_days(h, now, days)) if v > 0]


def day_label(d):
    """A day as the Usage view lists it: Wed 02/12 (mer. 02/12 in French)."""
    return fmt_date(d, "%a %d/%m")


def fit_start(s, width):
    """s in `width` columns, its start cut with … when it is longer: a path keeps its last folders."""
    s = str(s)
    if text_width(s) <= width:
        return s
    if width <= 1:
        return "…"[:max(0, width)]
    while s and text_width(s) > width - 1:
        s = s[1:]
    return "…" + s


# --------------------------------------------------------------------------- alerts
# One desktop notification when a quota reaches the alert level or a budget is passed: once per quota window
# or budget period, whatever the number of sessions (the state is in the history, under its lock). There is
# no custom command on purpose: settings can come from a project's .ccbar.json, which never runs anything.

# A Windows toast from Windows PowerShell (on every Windows 10 and 11). The message comes from CCBAR_MESSAGE,
# never from the script's text, and the toast is sent as PowerShell, an app Windows already knows.
TOAST = r"""$ErrorActionPreference = 'Stop'
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
$xml = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02)
$texts = $xml.GetElementsByTagName('text')
$texts.Item(0).AppendChild($xml.CreateTextNode('ccbar')) | Out-Null
$texts.Item(1).AppendChild($xml.CreateTextNode($env:CCBAR_MESSAGE)) | Out-Null
$app = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($app).Show([Windows.UI.Notifications.ToastNotification]::new($xml))
"""


def notifier(message):
    """The command that shows a desktop notification here, or None. The message is also in CCBAR_MESSAGE."""
    if WINDOWS:
        powershell = shutil.which("powershell")  # Windows PowerShell: pwsh cannot load the toast classes
        if not powershell:
            return None
        import base64
        encoded = base64.b64encode(TOAST.encode("utf-16-le")).decode()
        return [powershell, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-EncodedCommand", encoded]
    if sys.platform == "darwin" and shutil.which("osascript"):
        text = json.dumps(message, ensure_ascii=False)  # an AppleScript string: same quotes and escapes
        return ["osascript", "-e", f'display notification {text} with title "ccbar"']
    if shutil.which("notify-send"):
        return ["notify-send", "-a", "ccbar", "ccbar", message]
    return None


def notify(message):
    cmd = notifier(message)
    if cmd:
        # detached, without a console window on Windows: the status line never waits for it
        extra = {"creationflags": 0x08000000} if WINDOWS else {"start_new_session": True}  # CREATE_NO_WINDOW
        try:
            subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             env=dict(os.environ, CCBAR_MESSAGE=message), **extra)
        except OSError:
            pass


def due_alerts(data, cfg, h, now):
    """[(key, window, message)] of the alerts that apply now, sent or not."""
    out = []
    try:
        level = float(cfg.get("alert_at") or 0)
    except (TypeError, ValueError):
        level = 0
    for key, path, name in (("quota_5h", "rate_limits.five_hour", _("5h quota", "Quota 5h")),
                            ("quota_7d", "rate_limits.seven_day", _("Weekly quota", "Quota semaine"))):
        try:
            pct = float(get(data, path + ".used_percentage"))
        except (TypeError, ValueError):
            continue
        if level <= 0 or pct < level:
            continue
        resets = get(data, path + ".resets_at")
        try:
            window, when = int(float(resets) // 60), datetime.datetime.fromtimestamp(float(resets))
        except (TypeError, ValueError, OverflowError, OSError):
            window, when = day_key(now), None
        fmt = "%H:%M" if key == "quota_5h" else "%a %H:%M"
        message = _(f"{name} at {pct:.0f}%", f"{name} à {pct:.0f} %")
        if when:
            message += _(f", resets {fmt_date(when, fmt)}", f", reset {fmt_date(when, fmt)}")
        out.append((key, window, message))
    for period, name in (("today", _("Today's budget", "Budget du jour")),
                         ("week", _("This week's budget", "Budget de la semaine")),
                         ("month", _("This month's budget", "Budget du mois"))):
        budget = budget_for(cfg, period)
        value = spent(h, period, now) if budget else 0
        if budget and value >= budget:
            window = day_key(period_bounds(period, now)[0])
            out.append(("budget_" + period, window,
                        _(f"{name} passed: ${value:.2f} of {fmt_money(budget)}",
                          f"{name} dépassé : ${value:.2f} sur {fmt_money(budget)}")))
    return out


def check_alerts(data, cfg, now=None):
    """Send the alerts that are due and not sent yet in their window; returns their messages."""
    sid = data.get("session_id") if isinstance(data, dict) else None
    if not cfg.get("alerts") or not isinstance(sid, str) or not sid or sid == "sample":
        return []
    now = time.time() if now is None else now
    sent = []
    with locked(HISTORY + ".lock"):
        h = read_history()
        state = h.get("alerts") if isinstance(h.get("alerts"), dict) else {}
        for key, window, message in due_alerts(data, cfg, h, now):
            if state.get(key) != window:
                state[key] = window
                sent.append(message)
        if sent:
            h["alerts"] = state
            try:
                write_json(HISTORY, h)
            except OSError:
                return []  # could not note them: better silent than sent at every render
    for message in sent:
        notify(message)
    return sent


def usage_by_project(h, now, top=20):
    """Today / this week / this month per project, the most expensive this month first."""
    usage_table(h, now, "projects", _("project", "projet"), top)


def usage_table(h, now, group, heading, top=20):
    """Today / this week / this month per project or model, the most expensive this month first."""
    key = "project" if group == "projects" else "model"
    rows = [(k, [spent(h, period, now, **{key: k}) for period in ("today", "week", "month")]) for k in h[group]]
    rows = sorted((r for r in rows if r[1][2] > 0), key=lambda r: -r[1][2])
    if not rows:
        print(_("No spending this month.", "Aucune dépense ce mois-ci."))
        return
    names = [short_home(p) if group == "projects" else p for p, _v in rows[:top]]
    w = min(50, max(text_width(n) for n in names + [heading]))
    heads = [_("today", "aujourd'hui"), _("week", "semaine"), _("month", "mois")]
    print(f"  {heading:<{w}}  " + "  ".join(f"{t:>11}" for t in heads))
    for name, (_p, values) in zip(names, rows[:top]):
        name = name if text_width(name) <= w else "…" + name[-(w - 1):]
        print(f"  {name:<{w}}  " + "  ".join(f"\033[33m{'$%.2f' % v:>11}\033[0m" if v else f"{'·':>11}"
                                             for v in values))
    if len(rows) > top:
        print(_(f"  … and {len(rows) - top} more", f"  … et {len(rows) - top} autres"))


# --------------------------------------------------------------------------- modules
# A module function takes (ctx, opts) and returns a string, a list of segments, or None (nothing to show).

def field(path, fmt="{}"):
    def fn(c, o):
        v = get(c.d, path)
        return None if v in (None, "") else fmt.format(v)
    return fn


def flag(path, text):
    return lambda c, o: text if get(c.d, path) is True else None


def m_output_style(c, o):
    v = get(c.d, "output_style.name")
    return None if not v or v == "default" else v


def m_vim(c, o):
    mode = get(c.d, "vim.mode")
    if not mode:
        return None
    col = o["color"]
    if col == "auto":
        col = {"INSERT": "green", "NORMAL": "blue"}.get(mode, "magenta")
    return [seg(mode, col, o["style"])]


def m_context(c, o):
    size = get(c.d, "context_window.context_window_size")
    pct = get(c.d, "context_window.used_percentage")
    usage = get(c.d, "context_window.current_usage")
    used = None
    if isinstance(usage, dict):
        used = sum((usage.get(k) or 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    if not used and pct is not None and size:
        used = float(pct) * size / 100
    if pct is None and used and size:
        pct = used * 100 / size
    if pct is None:
        return None
    col = c.color(o["color"], pct)
    parts = []
    if int(o.get("width") or 0) > 0:
        parts.append([seg(bar(pct, o["width"], o["bar"]), col)])
    if o.get("pct"):
        parts.append([seg(f"{float(pct):.0f}%", col, o["style"])])
    if o.get("show_tokens") and used is not None and size:
        parts.append([seg(f"{fmt_tokens(used)}/{fmt_tokens(size)}", None, "dim")])
    if o.get("forecast"):
        live = [int(c.now), float(pct)]
        minutes = 38 if c.sample else context_forecast(session_points(c, live), c.now)
        if minutes is not None:
            warn = "red" if minutes < 10 else ("yellow" if minutes < 30 else None)
            parts.append([seg(f"→ {_('full', 'plein')} ~{fmt_minutes(minutes)}", warn, "" if warn else "dim")])
    return join_spaced(parts)


def m_tokens(c, o):
    tin = get(c.d, "context_window.total_input_tokens")
    tout = get(c.d, "context_window.total_output_tokens")
    if tin is None and tout is None:
        return None
    return f"in {fmt_tokens(tin or 0)} out {fmt_tokens(tout or 0)}"


def m_cache(c, o):
    pc = get(c.d, "prompt_cache")
    if not isinstance(pc, dict):
        return None
    warm = bool(pc.get("warm"))
    txt = "cache " + (_("warm", "chaud") if warm else _("cold", "froid"))
    if pc.get("hit_ratio") is not None:
        txt += f" {float(pc['hit_ratio']) * 100:.0f}%"
    if warm and pc.get("expires_at"):
        txt += f" ({fmt_remaining(pc['expires_at'], c.now)})"
    col = o["color"] if o["color"] != "auto" else ("green" if warm else "gray")
    return [seg(txt, col, o["style"])]


def m_cost(c, o):
    v = get(c.d, "cost.total_cost_usd")
    return None if v is None else f"${float(v):.2f}"


def m_burn(c, o):
    cost, ms = get(c.d, "cost.total_cost_usd"), get(c.d, "cost.total_duration_ms")
    if cost is None or not ms or float(ms) < 60_000:  # meaningless during the first minute
        return None
    return f"${float(cost) * 3_600_000 / float(ms):.2f}/h"


def m_duration(c, o):
    v = get(c.d, "cost.total_duration_ms")
    return None if v is None else fmt_duration(float(v) / 1000)


def m_api_duration(c, o):
    v = get(c.d, "cost.total_api_duration_ms")
    return None if v is None else "api " + fmt_duration(float(v) / 1000)


def m_lines(c, o):
    added = get(c.d, "cost.total_lines_added")
    removed = get(c.d, "cost.total_lines_removed")
    if added is None and removed is None:
        return None
    return [seg(f"+{added or 0}", "green", o["style"]), seg("/", None, "dim"),
            seg(f"-{removed or 0}", "red", o["style"])]


def _current_dir(c):
    return get(c.d, "workspace.current_dir") or get(c.d, "cwd")


def m_dir(c, o):
    d = _current_dir(c)
    if not d:
        return None
    if o.get("full"):
        return "~" + d[len(HOME):] if d == HOME or d.startswith(HOME + "/") else d
    return os.path.basename(d.rstrip("/")) or d


def uses(cfg, kind):
    """Whether a line of the layout shows an element of this type."""
    return any(isinstance(item, dict) and item.get("type") == kind
               for line in cfg.get("lines") or [] if isinstance(line, dict)
               for zone in line.values() if isinstance(zone, list) for item in zone)


def m_branch(c, o):
    if c.sample:
        return "main"
    d = _current_dir(c)
    if not (d and os.path.isdir(d)):
        return None
    if uses(c.cfg, "git_status"):  # one git command for both elements
        st = git_status(d)
        return st["branch"] if st else None
    return git_branch(d)


def m_git_status(c, o):
    if c.sample:
        st = {"changed": 3, "ahead": 1, "behind": 0, "stash": 1}
    else:
        d = _current_dir(c)
        st = git_status(d) if d and os.path.isdir(d) else None
    if not st:
        return None
    own = o["color"] if o["color"] not in ("default", "auto") else None
    parts = []
    if o.get("changes") and st["changed"]:
        parts.append([seg(f"●{st['changed']}", own or "yellow", o["style"])])
    if o.get("sync") and st["ahead"]:
        parts.append([seg(f"↑{st['ahead']}", own or "green", o["style"])])
    if o.get("sync") and st["behind"]:
        parts.append([seg(f"↓{st['behind']}", own or "red", o["style"])])
    if o.get("stash") and st["stash"]:
        parts.append([seg(f"⚑{st['stash']}", own, "dim")])
    return join_spaced(parts) or None


def m_repo(c, o):
    owner, name = get(c.d, "workspace.repo.owner"), get(c.d, "workspace.repo.name")
    return f"{owner}/{name}" if owner and name else None


def m_pr(c, o):
    number = get(c.d, "pr.number")
    if number is None:
        return None
    label = ("!" if get(c.d, "pr.kind") == "mr" else "#") + str(number)
    out = [seg("PR ", o["color"], o["style"]), seg(label, o["color"], o["style"], get(c.d, "pr.url"))]
    state = {
        "approved": ("✓", "green", ""), "changes_requested": ("✗", "red", ""),
        "pending": ("●", "yellow", ""), "draft": ("draft", None, "dim"),
    }.get(get(c.d, "pr.review_state"))
    if state:
        out += [seg(" "), seg(*state)]
    return out


def forecast(pct, resets, now, window):
    """Where the current pace leads: ("full", when) if it hits 100% before the reset, else ("end", pct at reset).

    None when it means little: start of the window (under 10% elapsed), nothing used yet, already full.
    """
    pct, resets = float(pct), float(resets)
    elapsed = now - (resets - window)
    if elapsed < window * 0.1 or pct <= 0 or pct >= 100 or resets <= now:
        return None
    rate = pct / elapsed  # % per second
    full_at = now + (100 - pct) / rate
    if full_at < resets:
        return "full", full_at
    return "end", min(100.0, pct + rate * (resets - now))


def quota(path, datefmt, window=None):
    def fn(c, o):
        p = get(c.d, path + ".used_percentage")
        if p is None:
            return None
        col = c.color(o["color"], p)
        parts = []
        if int(o.get("width") or 0) > 0:
            parts.append([seg(bar(p, o["width"], o["bar"]), col)])
        if o.get("pct"):
            # padded to 3 digits after a bar, so stacked bars stay aligned
            parts.append([seg(f"{float(p):3.0f}%" if parts else f"{float(p):.0f}%", col, o["style"])])
        resets = get(c.d, path + ".resets_at")
        if resets and o.get("reset"):
            when = fmt_date(datetime.datetime.fromtimestamp(float(resets)), o.get("format") or datefmt)
            parts.append([seg("↻ " + when, None, "dim")])
        if resets and o.get("remaining"):
            txt = f"{_('in', 'dans')} {fmt_remaining(resets, c.now)}"
            parts.append([seg(f"({txt})" if o.get("reset") else txt, None, "dim")])
        f = forecast(p, resets, c.now, window) if (resets and window and o.get("forecast")) else None
        if f and f[0] == "full":
            when = fmt_date(datetime.datetime.fromtimestamp(f[1]), o.get("format") or datefmt)
            parts.append([seg(f"⚠ {_('full', 'plein')} {when}", "red")])
        elif f:
            end_color = c.color("auto", f[1]) if o["color"] == "auto" else None
            parts.append([seg(f"→ {f[1]:.0f}%", end_color, "" if end_color else "dim")])
        return join_spaced(parts)
    return fn


def m_clock(c, o):
    return fmt_date(datetime.datetime.now(), o.get("format") or "%H:%M")


def m_text(c, o):
    return o.get("text") or None


def m_spacer(c, o):
    return [seg(" " * max(1, int(o.get("width") or 1)))]


def rule_min_width(o):
    title = o.get("title") or ""
    return (text_width(title) + 2 if title else 0) + 4


def m_rule(c, o):
    ch = RULE_CHARS.get(o.get("char"), "─")
    n = o.get("_fill")  # set by the layout when the rule stretches to fill the row
    n = int(o.get("width") or 0) if n is None else n
    n = max(n, rule_min_width(o))
    col = c.color(o["color"])
    title = o.get("title") or ""
    if not title:
        return [seg(ch * n, col, o["style"])]
    title = f" {title} "
    rest = n - text_width(title)
    pos = o.get("title_pos")
    a = rest // 2 if pos == "center" else (rest - 2 if pos == "right" else 2)
    title_color = o.get("title_color") if o.get("title_color") != "default" else None
    return [seg(ch * a, col, o["style"]), seg(title, title_color, "bold"), seg(ch * (rest - a), col, o["style"])]


def m_sep(c, o):
    s = o.get("symbol") or "│"
    return f" {s} " if o.get("spaces") else s


def m_deco(c, o):
    return (o.get("symbol") or "✻") * max(1, int(o.get("count") or 1))


def m_cmd(c, o):
    cmd = o.get("command")
    if not cmd:
        return None
    try:
        r = subprocess.run(cmd, shell=True, input=c.raw, capture_output=True, text=True, timeout=1.5)
    except Exception:
        return None
    lines = (r.stdout or "").strip().splitlines()
    return lines[0] if lines else None


def m_update(c, o):
    """⇡ ccbar 1.15.0 when a newer release exists; nothing when up to date, offline, or updated by a package
    manager or git. The check runs in the background, at most once a day."""
    if c.sample:
        major, minor = (parse_version(__version__) + (0, 0))[:2]
        new = f"{major}.{minor + 1}.0"
    else:
        if managed_by() or is_git_checkout(SELF):
            return None
        new = update_available(c.now)
        if not new:
            return None
    out = [seg(f"⇡ ccbar {new}", o["color"], o["style"], f"https://github.com/{REPO}/releases/tag/v{new}")]
    if o.get("how"):
        out += [seg(" "), seg("ccbar update", None, "dim")]
    return out


def module(name, desc, fn, opts=(), choices=None, **defaults):
    return {"name": name, "desc": desc, "fn": fn, "opts": list(opts), "choices": choices or {}, "defaults": defaults}


QUOTA_OPTS = ["width", "bar", "pct", "reset", "remaining", "format"]
WINDOW_OPTS = QUOTA_OPTS[:5] + ["forecast"] + QUOTA_OPTS[5:]

MODULES = {
    # session
    "model": module(_("Model", "Modèle"), _("Model name (Opus 5.5…)", "Nom du modèle (Opus 5.5…)"),
                    field("model.display_name"), color="cyan"),
    "effort": module(_("Effort", "Effort"), _("Reasoning effort (low → max)", "Niveau d'effort (low → max)"),
                     field("effort.level"), style="dim", join="space"),
    "thinking": module("Thinking", _("Shown when extended thinking is on", "Affiché si la réflexion étendue est active"),
                       flag("thinking.enabled", "thinking"), color="purple"),
    "fast": module("Fast mode", _("Shown when fast mode is on", "Affiché si le mode rapide est actif"),
                   flag("fast_mode", "fast"), color="gold"),
    "output_style": module(_("Output style", "Style de sortie"),
                           _("Active output style (hidden when default)", "Output style actif (masqué si default)"),
                           m_output_style, style="dim"),
    "session": module(_("Session name", "Nom de session"),
                      _("Name from /rename, else the generated title", "Nom donné par /rename, sinon titre auto"),
                      field("session_name"), color="white"),
    "agent": module("Agent", _("Active agent (--agent)", "Agent actif (--agent)"), field("agent.name", "@{}"),
                    color="pink"),
    "vim": module(_("Vim mode", "Mode vim"), "NORMAL / INSERT / VISUAL", m_vim, color="auto"),
    "update": module(_("Update", "Mise à jour"), _("A newer ccbar exists (checked once a day)",
                                                     "Un ccbar plus récent existe (vérifié une fois par jour)"),
                     m_update, ["how"], color="claude", how=False),
    "version": module("Version", _("Claude Code version", "Version de Claude Code"), field("version", "v{}"),
                      style="dim"),
    # context & cost
    "context": module(_("Context", "Contexte"), _("Context window usage", "Remplissage de la fenêtre de contexte"),
                      m_context, ["width", "bar", "pct", "show_tokens", "forecast"],
                      color="auto", width=5, bar="pills", pct=True, show_tokens=True, forecast=False),
    "over200k": module(_("200k warning", "Alerte 200k"),
                       _("Shown when the context exceeds 200k tokens", "Affiché si le contexte dépasse 200k tokens"),
                       flag("exceeds_200k_tokens", ">200k"), color="red", style="bold"),
    "tokens": module(_("Tokens in/out", "Tokens in/out"), _("Session token totals", "Tokens consommés sur la session"),
                     m_tokens, color="blue"),
    "cache": module("Prompt cache", _("Warm/cold, hit ratio, expiry", "Chaud/froid, hit ratio, expiration"),
                    m_cache, color="auto"),
    "cost": module(_("Cost", "Coût"), _("Estimated session cost", "Coût estimé de la session"), m_cost,
                   color="yellow"),
    "burn": module(_("Cost rate", "Coût horaire"), _("Session cost per hour ($/h)", "Coût de la session par heure ($/h)"),
                   m_burn, color="yellow", style="dim"),
    "spent": module(_("Spent", "Dépensé"),
                    _("All sessions, this project or this model: today, this week, 7 days or this month",
                      "Toutes les sessions, ce projet ou ce modèle : aujourd'hui, la semaine, 7 jours ou le mois"),
                    m_spent, ["period", "scope", "period_name", "width", "bar", "pct", "forecast"], color="auto",
                    period="today", scope="all", period_name=True, width=10, bar="blocks", pct=True, forecast=False),
    "trend": module(_("Trend", "Tendance"), _("Sparkline ▁▂▅▇ of context, cost rate or a quota over the session",
                                               "Mini-graphe ▁▂▅▇ du contexte, du coût horaire ou d'un quota sur la session"),
                    m_trend, ["metric", "points", "show_name", "show_value"], color="auto", metric="context",
                    points=12, show_name=True, show_value=False),
    "duration": module(_("Duration", "Durée"), _("Session duration", "Durée de la session"), m_duration,
                       style="dim"),
    "api_duration": module(_("API time", "Durée API"), _("Time spent waiting for the API", "Temps passé à attendre l'API"),
                           m_api_duration, style="dim"),
    "lines": module(_("Lines +/-", "Lignes +/-"), _("Lines added / removed", "Lignes ajoutées / supprimées"), m_lines),
    # workspace
    "dir": module(_("Folder", "Dossier"), _("Current folder", "Dossier courant"), m_dir, ["full"], color="magenta"),
    "branch": module(_("Git branch", "Branche git"), _("Current git branch", "Branche git courante"), m_branch,
                     color="green", join="space"),
    "git_status": module(_("Git status", "Statut git"),
                         _("Changed files ●, ahead ↑ / behind ↓, stash ⚑", "Fichiers modifiés ●, avance ↑ / retard ↓, stash ⚑"),
                         m_git_status, ["changes", "sync", "stash"], join="space", changes=True, sync=True, stash=True),
    "repo": module(_("Repository", "Dépôt"), _("owner/name of the origin remote", "owner/nom du dépôt (remote origin)"),
                   m_repo, style="dim"),
    "worktree": module("Worktree", _("Session worktree", "Worktree de la session"), field("worktree.name", "⎇ {}"),
                       color="teal"),
    "pr": module("PR", _("Open PR + review state (clickable)", "PR ouverte + état de review (cliquable)"), m_pr,
                 color="blue"),
    # limits
    "quota_5h": module(_("5h quota", "Quota 5h"), _("5-hour window usage + reset", "Usage de la fenêtre de 5h + reset"),
                       quota("rate_limits.five_hour", "%H:%M", 5 * 3600), WINDOW_OPTS, color="auto", label="5h",
                       width=20, bar="blocks", pct=True, reset=True, remaining=True, forecast=False, format=""),
    "quota_7d": module(_("Weekly quota", "Quota semaine"), _("Weekly usage + reset", "Usage hebdomadaire + reset"),
                       quota("rate_limits.seven_day", "%a %Hh", 7 * 86400), WINDOW_OPTS, color="auto",
                       label=_("7d", "7j"), width=20, bar="blocks", pct=True, reset=True, remaining=True,
                       forecast=False, format=""),
    "spend": module(_("Spend", "Budget"), _("Spend vs limit (Claude apps gateway)", "Dépense vs limite (gateway Claude apps)"),
                    quota("rate_limits.spend_limit", "%d/%m"), QUOTA_OPTS, color="auto", label=_("spend", "budget"),
                    width=20, bar="blocks", pct=True, reset=True, remaining=False, format=""),
    # misc
    "clock": module(_("Clock", "Heure"), _("Current time", "Heure actuelle"), m_clock, ["format"], style="dim",
                    format="%H:%M"),
    "text": module(_("Text", "Texte libre"), _("Any fixed text", "Un texte fixe de ton choix"), m_text, ["text"],
                   text="✻", color="claude"),
    "cmd": module(_("Command", "Commande"),
                  _("Output of a shell command (gets the JSON on stdin)", "Sortie d'une commande shell (reçoit le JSON sur stdin)"),
                  m_cmd, ["command"], command="date +%A"),
    # layout & decoration
    "spacer": module(_("Spacer", "Espace"), _("Blank of a given width", "Un blanc de la largeur voulue"), m_spacer,
                     ["width"], width=4, join="none"),
    "newline": module(_("Line break", "Saut de ligne"),
                      _("Breaks the line here · alone or doubled: blank line", "Coupe la ligne ici · seul ou doublé : ligne vide"),
                      lambda c, o: None, join="space"),
    "rule": module(_("Rule", "Trait"),
                   _("Horizontal line ─── filling the width, optional title", "Ligne horizontale ─── qui remplit la largeur, titre possible"),
                   m_rule, ["char", "width", "title", "title_pos", "title_color"],
                   color="gray", char="thin", width=0, title="", title_pos="left", title_color="default"),
    "sep": module(_("Separator", "Séparateur"), _("A separator you place yourself: │ ┃ · • / ❯ »…", "Un séparateur à placer à la main : │ ┃ · • / ❯ »…"),
                  m_sep, ["symbol", "spaces"], choices={"symbol": SEP_CHARS}, color="gray", symbol="│", spaces=True),
    "deco": module(_("Ornament", "Ornement"), _("A decorative symbol: ✻ ✦ ◆ ● ▸ ★ ░▒▓…", "Un symbole décoratif : ✻ ✦ ◆ ● ▸ ★ ░▒▓…"),
                   m_deco, ["symbol", "count"], color="claude", symbol="✻", count=1),
}

# The categories of the add dialog (a), in order: every element of MODULES is in exactly one (a test checks it)
CATEGORIES = [
    (_("Model & session", "Modèle et session"),
     ["model", "effort", "thinking", "fast", "output_style", "session", "agent", "vim", "version", "update"]),
    (_("Context & tokens", "Contexte et tokens"), ["context", "over200k", "tokens", "cache"]),
    (_("Cost & time", "Coût et temps"), ["cost", "burn", "spent", "trend", "duration", "api_duration", "clock"]),
    (_("Project & git", "Projet et git"), ["dir", "branch", "git_status", "repo", "worktree", "pr", "lines"]),
    (_("Limits", "Limites"), ["quota_5h", "quota_7d", "spend"]),
    (_("Text & layout", "Texte et décor"), ["text", "cmd", "spacer", "newline", "rule", "sep", "deco"]),
]

# What an element needs to show anything, for the add dialog (the others always show)
_GIT = _("a git repository; hidden elsewhere", "un dépôt git ; masqué ailleurs")
NEEDS = {
    "agent": _("a session started with --agent", "une session lancée avec --agent"),
    "vim": _("vim mode on in Claude Code", "le mode vim actif dans Claude Code"),
    "thinking": _("extended thinking on", "la réflexion étendue active"),
    "fast": _("fast mode on", "le mode rapide actif"),
    "update": _("a ccbar installed by hand (not by a package manager or git)",
                "un ccbar installé à la main (pas par un gestionnaire de paquets ni git)"),
    "over200k": _("a context over 200k tokens", "un contexte de plus de 200k tokens"),
    "trend": _("a few refreshes of the session", "quelques rafraîchissements de la session"),
    "branch": _GIT, "git_status": _GIT,
    "repo": _("a git repository with a remote", "un dépôt git avec un remote"),
    "worktree": _("a session in a worktree", "une session dans un worktree"),
    "pr": _("an open pull request for the branch", "une pull request ouverte pour la branche"),
    "quota_5h": _("a claude.ai subscription, from the first response", "un abonnement claude.ai, dès la 1re réponse"),
    "quota_7d": _("a claude.ai subscription, from the first response", "un abonnement claude.ai, dès la 1re réponse"),
    "spend": _("a gateway with a spend limit", "une gateway avec une limite de dépense"),
}

# The value of an element, for its "show from" condition: (function of the context, unit)


def _num(*paths, scale=1.0):
    def fn(c, o=None):
        values = [get(c.d, p) for p in paths]
        if all(v is None for v in values):
            return None
        return sum(float(v or 0) for v in values) * scale
    return fn


def _burn_value(c, o=None):
    cost, ms = get(c.d, "cost.total_cost_usd"), get(c.d, "cost.total_duration_ms")
    if cost is None or not ms or float(ms) < 60_000:
        return None
    return float(cost) * 3_600_000 / float(ms)


METRICS = {
    "context": (_num("context_window.used_percentage"), "%"),
    "quota_5h": (_num("rate_limits.five_hour.used_percentage"), "%"),
    "quota_7d": (_num("rate_limits.seven_day.used_percentage"), "%"),
    "spend": (_num("rate_limits.spend_limit.used_percentage"), "%"),
    "cache": (_num("prompt_cache.hit_ratio", scale=100), "%"),
    "cost": (_num("cost.total_cost_usd"), "$"),
    "burn": (_burn_value, "$/h"),
    "duration": (_num("cost.total_duration_ms", scale=1 / 60_000), "min"),
    "api_duration": (_num("cost.total_api_duration_ms", scale=1 / 60_000), "min"),
    "tokens": (_num("context_window.total_input_tokens", "context_window.total_output_tokens", scale=1 / 1000),
               _("k tokens", "k tokens")),
    "lines": (_num("cost.total_lines_added", "cost.total_lines_removed"), _("lines", "lignes")),
    "spent": (spent_value, "$"),
}
for _key in METRICS:
    MODULES[_key]["opts"].append("show_from")
    MODULES[_key]["defaults"]["show_from"] = 0
# own yellow / red thresholds; not the cache (higher is better) nor lines (green / red already)
LEVEL_METRICS = [k for k in METRICS if k not in ("cache", "lines")]
for _key in LEVEL_METRICS:
    MODULES[_key]["opts"] += ["warn_at", "crit_at"]
    MODULES[_key]["defaults"].update(warn_at=0, crit_at=0)


def own_levels(item, o):
    """(yellow from, red from) of an element that has its own thresholds, else None."""
    if item.get("type") not in LEVEL_METRICS:
        return None
    try:
        levels = (max(0.0, float(o.get("warn_at") or 0)), max(0.0, float(o.get("crit_at") or 0)))
    except (TypeError, ValueError):
        return None
    return levels if any(levels) else None


def level_color(value, warn, crit):
    if crit > 0 and value >= crit:
        return "red"
    if warn > 0 and value >= warn:
        return "yellow"
    return "green"


def fmt_num(v):
    v = float(v)
    return str(int(v)) if v == int(v) else f"{v:g}"


# "Show only if": branch=main · model=*opus*|*sonnet* · dir!=~/scratch/* · worktree · !agent
# Clauses separated by commas must all hold; patterns are globs, case-insensitive, alternatives with |.

def _folder_values(folder):
    return [folder, os.path.basename(folder.rstrip("/\\"))] if folder else []


WHEN_FIELDS = {
    "model": lambda c: [get(c.d, "model.display_name"), get(c.d, "model.id")],
    "branch": lambda c: [m_branch(c, {})],
    "dir": lambda c: _folder_values(_current_dir(c)),
    "project": lambda c: _folder_values(project_key(c.d)),
    "effort": lambda c: [get(c.d, "effort.level")],
    "agent": lambda c: [get(c.d, "agent.name")],
    "style": lambda c: [get(c.d, "output_style.name")],
    "vim": lambda c: [get(c.d, "vim.mode")],
    "worktree": lambda c: [get(c.d, "worktree.name")],
    "session": lambda c: [get(c.d, "session_name")],
}


def parse_when(text):
    """[(field, negated, patterns or None)] from a condition; ValueError with the reason if it cannot be read."""
    clauses = []
    for part in str(text or "").split(","):
        part = part.strip()
        if not part:
            continue
        m = re.fullmatch(r"(!?)\s*([a-z_]+)\s*(?:(!?=)\s*(.*))?", part, re.I)
        if not m or (m.group(1) and m.group(3)):
            raise ValueError(_(f"cannot read '{part}'", f"illisible : « {part} »"))
        field = m.group(2).lower()
        if field not in WHEN_FIELDS:
            raise ValueError(_(f"unknown field '{field}' (fields: {', '.join(WHEN_FIELDS)})",
                               f"champ inconnu « {field} » (champs : {', '.join(WHEN_FIELDS)})"))
        if m.group(3) is None:
            clauses.append((field, bool(m.group(1)), None))
            continue
        patterns = [p.strip() for p in m.group(4).split("|")]
        if patterns[0].startswith("="):
            raise ValueError(_(f"one = is enough in '{part}'", f"un seul = suffit dans « {part} »"))
        if not all(patterns):
            raise ValueError(_(f"empty value in '{part}'", f"valeur vide dans « {part} »"))
        clauses.append((field, m.group(3) == "!=", patterns))
    return clauses


def when_met(ctx, text):
    """True when the condition holds; an unreadable condition never hides an element (the doctor reports it)."""
    if not text:
        return True
    try:
        clauses = parse_when(text)
    except ValueError:
        return True
    for field, negated, patterns in clauses:
        values = [str(v) for v in WHEN_FIELDS[field](ctx) if v not in (None, "")]
        if patterns is None:
            ok = bool(values)
        else:
            pats = [os.path.expanduser(p) if field in ("dir", "project") else p for p in patterns]
            ok = any(fnmatch.fnmatchcase(v.lower(), p.lower()) for v in values for p in pats)
        if ok == negated:
            return False
    return True


def condition_met(ctx, item, o):
    """False when the element's "show only if" does not hold, or its "show from" threshold is not reached."""
    if not when_met(ctx, o.get("when")):
        return False
    threshold = o.get("show_from") or 0
    metric = METRICS.get(item.get("type"))
    if not metric:
        return True
    try:
        threshold = float(threshold)
    except (TypeError, ValueError):
        return True
    if threshold <= 0:
        return True
    try:
        value = metric[0](ctx, o)
    except (TypeError, ValueError, ZeroDivisionError):
        value = None
    return value is not None and value >= threshold


# --------------------------------------------------------------------------- options & config

# key -> (label, kind, choices); kinds: choice, combo (choice or free text), bool, int, text
OPTS = {
    "color": (_("Color", "Couleur"), "choice", COLOR_NAMES),
    "bg": (_("Background", "Fond"), "choice", BG_NAMES),
    "style": ("Style", "choice", STYLES),
    "label": (_("Prefix", "Préfixe"), "text", None),
    "wrap": (_("Frame", "Encadrer"), "choice", ["none"] + list(WRAPS)),
    "join": (_("Link to previous element", "Lien avec l'élément précédent"), "choice", JOINS),
    "pad_left": (_("Left margin (spaces)", "Marge à gauche (espaces)"), "int", None),
    "pad_right": (_("Right margin (spaces)", "Marge à droite (espaces)"), "int", None),
    "hide": (_("Hide order if too narrow", "Ordre de masquage si étroit"),
             "int", None),
    "width": (_("Width (0 = none / full line)", "Largeur (0 = aucune / toute la ligne)"), "int", None),
    "bar": (_("Bar style", "Style de barre"), "choice", list(BARS)),
    "pct": (_("Show %", "Afficher le %"), "bool", None),
    "show_tokens": (_("Show tokens", "Afficher les tokens"), "bool", None),
    "reset": (_("Reset time", "Heure de reset"), "bool", None),
    "remaining": (_("Time left", "Temps restant"), "bool", None),
    "forecast": (_("Forecast at the current pace", "Prévision au rythme actuel"), "bool", None),
    "period": (_("Period", "Période"), "choice", PERIODS),
    "scope": (_("Sessions", "Sessions"), "choice", SCOPES),
    "metric": (_("Value", "Valeur"), "choice", TREND_METRICS),
    "points": (_("Points (characters)", "Points (caractères)"), "int", None),
    "show_name": (_("Show the name", "Afficher le nom"), "bool", None),
    "show_value": (_("Show the current value", "Afficher la valeur actuelle"), "bool", None),
    "how": (_("Show the command (ccbar update)", "Afficher la commande (ccbar update)"), "bool", None),
    "period_name": (_("Show the period", "Afficher la période"), "bool", None),
    "show_from": (_("Show from (0 = always)", "Afficher à partir de (0 = toujours)"), "num", None),
    "when": (_("Show only if (branch=main, model=*opus*…)", "Afficher seulement si (branch=main, model=*opus*…)"),
             "text", None),
    "warn_at": (_("Yellow from", "Jaune à partir de"), "num", None),
    "crit_at": (_("Red from", "Rouge à partir de"), "num", None),
    "changes": (_("Changed files ●", "Fichiers modifiés ●"), "bool", None),
    "sync": (_("Ahead ↑ / behind ↓", "Avance ↑ / retard ↓"), "bool", None),
    "stash": (_("Stash ⚑", "Stash ⚑"), "bool", None),
    "full": (_("Full path", "Chemin complet"), "bool", None),
    "format": (_("Date format (strftime, empty = auto)", "Format de date (strftime, vide = auto)"), "text", None),
    "text": (_("Text", "Texte"), "text", None),
    "command": (_("Shell command", "Commande shell"), "text", None),
    "char": (_("Rule pattern", "Motif du trait"), "choice", list(RULE_CHARS)),
    "title": (_("Title in the rule", "Titre dans le trait"), "text", None),
    "title_pos": (_("Title position", "Position du titre"), "choice", ZONES),
    "title_color": (_("Title color", "Couleur du titre"), "choice", COLOR_NAMES),
    "symbol": (_("Symbol (←→ pick · ⏎ type)", "Symbole (←→ choisir · ⏎ taper)"), "combo", DECO_CHARS),
    "count": (_("Repeat", "Répétitions"), "int", None),
    "spaces": (_("Spaces around", "Espaces autour"), "bool", None),
}
COMMON = ["color", "bg", "style", "label", "wrap", "join", "pad_left", "pad_right", "hide", "when"]
COMMON_DEFAULTS = {"color": "default", "bg": "default", "style": "normal", "label": "", "wrap": "none",
                   "join": "sep", "pad_left": 0, "pad_right": 0, "hide": 0, "when": ""}

VALUE_LABELS = {
    "today": _("today", "aujourd'hui"), "week": _("this week (from Monday)", "cette semaine (depuis lundi)"),
    "7d": _("last 7 days", "7 derniers jours"), "month": _("this month", "ce mois"),
    "all": _("all", "toutes"), "project": _("this project", "ce projet"), "model": _("this model", "ce modèle"),
    "context": _("context", "contexte"), "burn": _("cost rate", "coût horaire"), "quota_5h": _("5h quota", "quota 5h"),
    "quota_7d": _("weekly quota", "quota semaine"),
    "sep": _("separator", "séparateur"), "space": _("space", "espace"), "none": _("none", "aucun"),
    "left": _("left", "gauche"), "center": _("center", "centre"), "right": _("right", "droite"),
    "thin": _("thin", "fin"), "thick": _("thick", "épais"), "double": "double", "dotted": _("dotted", "pointillé"),
    "dashed": _("dashed", "tirets"), "dots": _("dots", "points"), "bullets": _("bullets", "puces"),
    "hyphen": _("hyphen", "tiret"), "equals": _("equals", "égal"), "wave": _("wave", "vague"),
    "block": _("block", "bloc"), "shade": _("shade", "ombre"),
}

GLOBAL_FIELDS = [
    ("separator", (_("Separator (←→ pick · ⏎ type)", "Séparateur (←→ choisir · ⏎ taper)"), "combo", SEPARATORS)),
    ("separator_color", (_("Separator color", "Couleur du séparateur"), "choice", COLOR_NAMES)),
    ("separator_style", (_("Separator style", "Style du séparateur"), "choice", STYLES)),
    ("theme", (_("Color theme", "Thème de couleurs"), "choice", list(THEMES))),
    ("warn", (_("Yellow threshold (%)", "Seuil jaune (%)"), "int", None)),
    ("crit", (_("Red threshold (%)", "Seuil rouge (%)"), "int", None)),
    ("width", (_("Total width (0 = auto)", "Largeur totale (0 = auto)"), "int", None)),
    ("refresh", (_("Auto refresh (s, 0 = off)", "Rafraîchissement (s, 0 = jamais)"), "int", None)),
    ("padding", (_("Claude Code padding", "Padding Claude Code"), "int", None)),
    ("budget_day", (_("Daily budget ($, 0 = none)", "Budget par jour ($, 0 = aucun)"), "num", None)),
    ("budget_week", (_("Weekly budget ($, 0 = none)", "Budget par semaine ($, 0 = aucun)"), "num", None)),
    ("budget_month", (_("Monthly budget ($, 0 = none)", "Budget par mois ($, 0 = aucun)"), "num", None)),
    ("alerts", (_("Desktop alerts (quotas, budgets)", "Alertes bureau (quotas, budgets)"), "bool", None)),
    ("alert_at", (_("Alert when a quota reaches (%)", "Alerte quand un quota atteint (%)"), "int", None)),
    ("ascii", (_("ASCII only (terminals without Unicode)", "ASCII seulement (terminaux sans Unicode)"), "bool", None)),
]


def settings_fields():
    """The settings, with your own themes among the theme choices."""
    return [(key, (f[0], f[1], all_themes()) if key == "theme" else f) for key, f in GLOBAL_FIELDS]


def make_line(left=(), center=(), right=()):
    return {"left": list(left), "center": list(center), "right": list(right)}


DEFAULT_CONFIG = {
    "separator": " | ", "separator_color": "default", "separator_style": "dim",
    "warn": 50, "crit": 80, "width": 0, "refresh": 60, "padding": 0, "theme": "none",
    "budget_day": 0, "budget_week": 0, "budget_month": 0, "alerts": False, "alert_at": 90, "ascii": False,
    "lines": [
        make_line([{"type": "model"}, {"type": "effort", "hide": 3}, {"type": "dir"}, {"type": "branch"},
                   {"type": "git_status", "hide": 2}, {"type": "pr", "hide": 2}]),
        make_line([{"type": "context"}, {"type": "tokens", "hide": 1}]),
        make_line([{"type": "cost"}, {"type": "burn", "hide": 1}, {"type": "duration", "hide": 2},
                   {"type": "lines", "hide": 1}]),
        make_line([{"type": "quota_5h", "forecast": True}]),
        make_line([{"type": "quota_7d", "forecast": True}]),
    ],
}
GLOBAL_DEFAULTS = {k: v for k, v in DEFAULT_CONFIG.items() if k != "lines"}

# Values written by earlier (French-only) versions of ccbar
LEGACY_VALUES = {
    "join": {"séparateur": "sep", "espace": "space", "rien": "none"},
    "wrap": {"aucun": "none"},
    "title_pos": {"gauche": "left", "centre": "center", "droite": "right"},
    "char": {"fin": "thin", "épais": "thick", "pointillé": "dotted", "tirets": "dashed", "points": "dots",
             "puces": "bullets", "tiret": "hyphen", "égal": "equals", "vague": "wave", "bloc": "block",
             "ombre": "shade"},
}


def normalize_item(item):
    if "glue" in item:
        if item.pop("glue"):
            item["join"] = "space"
    for key, mapping in LEGACY_VALUES.items():
        if item.get(key) in mapping:
            item[key] = mapping[item[key]]
    return item


def normalize_line(line):
    if isinstance(line, list):  # old format: a plain list is the left zone
        line = {"left": line}
    if not isinstance(line, dict):
        line = {}
    return {z: [normalize_item(i) for i in line.get(z, []) if isinstance(i, dict)] for z in ZONES}


def load_config():
    try:
        with open(CONF_PATH, encoding="utf-8") as f:
            cfg = json.load(f)
    except Exception:
        cfg = copy.deepcopy(DEFAULT_CONFIG)
    return normalize_config(cfg)


def normalize_config(cfg):
    if not isinstance(cfg, dict):
        cfg = {}
    for key, value in GLOBAL_DEFAULTS.items():
        cfg.setdefault(key, value)
    if not isinstance(cfg.get("lines"), list):
        cfg["lines"] = copy.deepcopy(DEFAULT_CONFIG["lines"])
    cfg["lines"] = [normalize_line(line) for line in cfg["lines"]]
    return cfg


def pruned(cfg):
    """Copy of the config without empty lines: what gets written to disk."""
    c = copy.deepcopy(cfg)
    c["lines"] = [line for line in c["lines"] if any(line[z] for z in ZONES)]
    return c


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.tmp{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)


# --------------------------------------------------------------------------- presets


def _t(text, **o):
    return {"type": "text", "text": text, **o}


def _framed_line(*left, right=()):
    return make_line([_t("│"), *left], (), [*right, _t("│", join="space") if right else _t("│")])


BUILTIN_PRESETS = {
    "default": DEFAULT_CONFIG,
    "framed": {
        "separator": " · ", "lines": [
            make_line([_t("╭─"), {"type": "deco", "hide": 1}, {"type": "model"}, {"type": "effort", "hide": 2},
                       {"type": "rule", "color": "claude"}, {"type": "dir", "hide": 3}, {"type": "branch"},
                       _t("─╮", join="space")]),
            _framed_line({"type": "context", "join": "space"}, {"type": "tokens", "hide": 1}),
            _framed_line({"type": "cost", "join": "space"}, {"type": "duration", "hide": 2},
                         {"type": "lines", "hide": 1}, right=[{"type": "pr", "hide": 3}]),
            make_line([_t("├"), {"type": "rule", "color": "claude", "title": "quotas", "join": "none"},
                       _t("┤", join="none")]),
            _framed_line({"type": "quota_5h", "join": "space"}),
            _framed_line({"type": "quota_7d", "join": "space"}),
            make_line([_t("╰"), {"type": "rule", "color": "claude", "join": "none"}, {"type": "version"},
                       _t("──╯", join="space")]),
        ],
    },
    "minimal": {
        "separator": "  ", "lines": [
            make_line([{"type": "model"}, {"type": "dir", "hide": 2}, {"type": "branch", "hide": 1}],
                      (),
                      [{"type": "context", "show_tokens": False},
                       {"type": "quota_5h", "width": 8, "bar": "pills", "reset": False, "remaining": False},
                       {"type": "cost", "hide": 3}]),
        ],
    },
    "sections": {
        "separator": " · ", "lines": [
            make_line([{"type": "rule", "title": "session", "title_color": "claude", "width": 3}, {"type": "model"},
                       {"type": "effort", "hide": 1}, {"type": "rule", "join": "space"}],
                      (), [{"type": "dir", "hide": 2}, {"type": "branch"}, {"type": "git_status", "hide": 2},
                           {"type": "pr", "hide": 1}]),
            make_line([{"type": "context"}, {"type": "tokens", "hide": 1}],
                      (), [{"type": "cost"}, {"type": "burn", "hide": 1}, {"type": "duration", "hide": 2},
                           {"type": "lines", "hide": 1}]),
            make_line([{"type": "rule", "title": "usage", "title_color": "claude"}]),
            make_line([{"type": "quota_5h", "width": 10, "remaining": False}],
                      (), [{"type": "quota_7d", "width": 10, "remaining": False, "hide": 1}]),
        ],
    },
}
# What the built-in presets look like, for the editor's Presets view
PRESET_DESCRIPTIONS = {
    "default": _("A line each for the session, the context, the spend and the two quotas",
                 "Une ligne chacun pour la session, le contexte, la dépense et les deux quotas"),
    "framed": _("Everything in a frame, the quotas under a titled rule",
                "Tout dans un cadre, les quotas sous une règle titrée"),
    "minimal": _("One calm line: model and folder, then context and the 5h quota",
                 "Une seule ligne calme : modèle et dossier, puis contexte et quota 5h"),
    "sections": _("Titled rules split the session from the usage",
                  "Des règles titrées séparent la session de l'usage"),
}
PERSONAL = ("budget_day", "budget_week", "budget_month", "alerts", "alert_at", "ascii")  # yours, whatever the layout
LAYOUT_ONLY = ("previous_statusline", "preset", "theme") + PERSONAL  # config keys that are not part of a layout
KEPT_ON_LOAD = ("previous_statusline", "theme") + PERSONAL  # ...and those of them that a new layout keeps
PRESET_NAME = re.compile(r"^[\w][\w.-]{0,63}$")


def layout_of(cfg):
    """The part of a config that makes a preset: settings + lines."""
    c = pruned(cfg)
    for key in LAYOUT_ONLY:
        c.pop(key, None)
    return c


def apply_layout(cfg, layout, name=None):
    """A new config with the layout of a preset, keeping what is not part of the layout."""
    new = copy.deepcopy(layout)
    for key in LAYOUT_ONLY:
        new.pop(key, None)
    for key in KEPT_ON_LOAD:
        if cfg.get(key):
            new[key] = cfg[key]
    if name:
        new["preset"] = name
    return normalize_config(new)


def preset_path(name):
    return os.path.join(PRESETS_DIR, name + ".json")


def saved_presets():
    try:
        files = sorted(f for f in os.listdir(PRESETS_DIR) if f.endswith(".json"))
    except OSError:
        return []
    return [f[:-5] for f in files]


def list_presets():
    """[(name, kind)] with kind 'saved' or 'built-in'; a saved preset hides a built-in one of the same name."""
    saved = saved_presets()
    return [(n, "saved") for n in saved] + [(n, "built-in") for n in BUILTIN_PRESETS if n not in saved]


def read_preset(ref):
    """Layout of a preset name or of a JSON file path. Raises ValueError with a readable message."""
    is_file = os.sep in ref or ref.endswith(".json") or ref.startswith(".")
    path = os.path.expanduser(ref) if is_file else preset_path(ref)
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                layout = json.load(f)
        except (OSError, ValueError) as e:
            raise ValueError(_(f"cannot read {path}: {e}", f"impossible de lire {path} : {e}"))
        return check_layout(layout, path)
    if not is_file and ref in BUILTIN_PRESETS:
        return copy.deepcopy(BUILTIN_PRESETS[ref])
    raise ValueError(_(f"no preset or file named '{ref}'", f"aucun preset ni fichier nommé « {ref} »"))


def check_layout(layout, source):
    if not isinstance(layout, dict) or not isinstance(layout.get("lines"), list):
        raise ValueError(_(f"{source} is not a ccbar layout (no \"lines\")",
                           f"{source} n'est pas une disposition ccbar (pas de \"lines\")"))
    return layout


def layout_commands(layout):
    """Shell commands a layout would run (cmd elements)."""
    out = []
    for line in layout.get("lines", []):
        zones = line if isinstance(line, dict) else {"left": line}
        for zone in ZONES:
            for item in zones.get(zone, []) if isinstance(zones.get(zone), list) else []:
                if isinstance(item, dict) and item.get("type") == "cmd":
                    out.append(str(item.get("command") or MODULES["cmd"]["defaults"]["command"]))
    return out


def check_preset_name(name):
    if not PRESET_NAME.match(name or ""):
        raise ValueError(_("preset names use letters, digits, '.', '-' and '_'",
                           "un nom de preset contient des lettres, chiffres, « . », « - » et « _ »"))
    return name


def write_preset(name, cfg):
    write_json(preset_path(check_preset_name(name)), layout_of(cfg))


def delete_preset(name):
    path = preset_path(check_preset_name(name))
    if not os.path.exists(path):
        raise ValueError(_(f"no saved preset named '{name}'", f"aucun preset sauvé nommé « {name} »"))
    os.remove(path)


def preset_status(cfg):
    """(name, modified) for the preset last loaded or saved, or (None, False)."""
    name = cfg.get("preset")
    if not name:
        return None, False
    try:
        return name, layout_of(normalize_config(read_preset(name))) != layout_of(cfg)
    except ValueError:
        return name, True


def autosave(cfg):
    """Keep the current layout as the 'autosave' preset before replacing it (unless it is already a preset)."""
    layout = layout_of(cfg)
    for name, _kind in list_presets():
        try:
            if layout_of(normalize_config(read_preset(name))) == layout:
                return None
        except ValueError:
            pass
    write_json(preset_path("autosave"), layout)
    return "autosave"


def item_opts(item):
    mod = MODULES.get(item.get("type"), {"defaults": {}})
    return {**COMMON_DEFAULTS, **mod["defaults"], **item}


def item_name(item):
    return MODULES.get(item.get("type"), {}).get("name", item.get("type", "?"))

# --------------------------------------------------------------------------- rendering & layout


def render_item(ctx, item, fill_width=None):
    mod = MODULES.get(item.get("type"))
    if not mod:
        return None
    o = item_opts(item)
    o["style"] = "" if o.get("style") == "normal" else o.get("style", "")
    o["_fill"] = fill_width
    if not condition_met(ctx, item, o):
        return None
    levels = own_levels(item, o)
    if levels and METRICS[item["type"]][1] == "%":
        o["color"], ctx.levels = "auto", levels  # its own thresholds instead of the global ones
    elif levels:
        try:
            value = METRICS[item["type"]][0](ctx, o)
        except (TypeError, ValueError, ZeroDivisionError):
            value = None
        if value is not None:
            o["color"] = level_color(value, *levels)
    try:
        r = mod["fn"](ctx, o)
    except Exception:
        return None
    finally:
        ctx.levels = None
    if not r:
        return None
    if isinstance(r, str):
        r = [seg(r, ctx.color(o["color"]), o["style"])]
    if o.get("label"):
        r = [seg(o["label"] + " ", None, "dim")] + r
    frame = WRAPS.get(o.get("wrap"))
    if frame:
        fc = ctx.color(o["color"])
        fc = fc if fc not in (None, "auto", "default") else None
        r = [seg(frame[0], fc, "dim")] + r + [seg(frame[1], fc, "dim")]
    pl, pr = int(o.get("pad_left") or 0), int(o.get("pad_right") or 0)
    if pl:
        r = [seg(" " * pl)] + r
    if pr:
        r = r + [seg(" " * pr)]
    bg = o.get("bg")
    if bg and bg not in ("default", "auto"):
        r = [(t, c, s, link, bg) for (t, c, s, link, _bg) in r]
    if ctx.ascii:
        r = [(ascii_text(t), c, s, link, b) for (t, c, s, link, b) in r]
    return r


def joiner(cfg, join):
    if join == "none":
        return None
    if join == "space":
        return seg(" ")
    style = cfg.get("separator_style", "dim")
    text = cfg.get("separator", " | ")
    return seg(ascii_text(text) if ascii_mode(cfg) else text, cfg.get("separator_color"), "" if style == "normal" else style)


def is_break(item):
    return item.get("type") == "newline"


def is_fill(item):
    return item.get("type") == "rule" and not int(item_opts(item).get("width") or 0)


def auto_join(prev, item):
    """Spacing around decoration elements, unless the user picked a link explicitly."""
    if "join" in item:
        return None
    types = (prev.get("type"), item.get("type"))
    if "sep" in types:
        return "none"  # a separator carries its own spaces
    if "deco" in types or "rule" in types:
        return "space"
    return None


def hide_level(item):
    try:
        return max(0, int(item_opts(item).get("hide") or 0))
    except (TypeError, ValueError):
        return 0


def placeholder_name(item):
    name = item_name(item)
    metric = METRICS.get(item.get("type"))
    try:
        threshold = float(item.get("show_from") or 0)
    except (TypeError, ValueError):
        threshold = 0
    name = f"{name} ≥ {fmt_num(threshold)} {metric[1]}" if metric and threshold > 0 else name
    when = str(item.get("when") or "").strip()
    return f"{name} · {_('if', 'si')} {when}" if when else name


def _zone_pieces(ctx, cfg, pairs, zone, placeholders, cache):
    pieces, prev = [], None
    for i, item in pairs:
        if (zone, i) not in cache:  # each element is rendered once per row, even when the row is laid out again
            cache[zone, i] = render_item(ctx, item, 0 if is_fill(item) else None)
        r = cache[zone, i]
        placeholder = False
        if not r:
            if not placeholders:
                continue
            r = [seg("↵", "claude")] if is_break(item) else [seg(f"‹{placeholder_name(item)}›", None, "dim")]
            placeholder = True
        if pieces:
            j = joiner(cfg, auto_join(prev, item) or item_opts(item).get("join", "sep"))
            if j:
                pieces.append({"segs": [j], "ref": None, "ph": False})
        piece = {"segs": r, "ref": (zone, i), "ph": placeholder}
        if is_fill(item):
            piece["fill"] = item
        pieces.append(piece)
        prev = item
    return pieces


def _row_width(zones):
    """Width the row needs: its pieces (rules at their minimum) and 2 columns between zones."""
    used = sum(segs_width(p["segs"]) for z in ZONES for p in zones[z])
    return used + 2 * max(0, sum(1 for z in ZONES if zones[z]) - 1)


BAR_MIN = 5  # bars never shrink below this many columns


def shrinkable_bar(item):
    mod = MODULES.get(item.get("type"), {})
    try:
        return "bar" in mod.get("opts", ()) and int(item_opts(item).get("width") or 0) > BAR_MIN
    except (TypeError, ValueError):
        return False


def _shrink_widths(bars, over):
    """Take `over` columns from the bars, one at a time from the widest, never below BAR_MIN."""
    widths = dict(bars)
    for _step in range(over):
        key = max(widths, key=lambda k: widths[k])
        if widths[key] <= BAR_MIN:
            break
        widths[key] -= 1
    return widths


def _fit_row(ctx, cfg, row, width, placeholders, shrink, caps=None, report=None):
    """Lay out the zones of a row so that it fits, when shrink is on.

    First the bars get narrower (down to BAR_MIN). When that is not enough, the elements of the lowest
    'hide' level are hidden and the bars start again from their own width, so they keep what hiding frees.
    caps: {full width: width} bars of that full width start at most that wide (see layout_all).
    report: filled with {full width: [final widths]} of the bars shown.
    """
    cache, hidden = {}, set()
    full = {(z, i): int(item_opts(it)["width"]) for z in ZONES for i, it in row[z] if shrinkable_bar(it)}
    if caps:
        row = {z: [(i, dict(it, width=caps[full[z, i]]) if caps.get(full.get((z, i))) else it)
                   for i, it in row[z]] for z in ZONES}

    def done(zones, widths):
        if shrink and report is not None:
            for k, w in widths.items():
                report.setdefault(full[k], []).append(w)
        return zones

    def lay_out(rendered):
        return {z: _zone_pieces(ctx, cfg, [(i, it) for i, it in row[z] if (z, i) not in hidden], z,
                                placeholders, rendered) for z in ZONES}

    while True:
        zones = lay_out(cache)
        over = _row_width(zones) - width
        visible = {(z, i): it for z in ZONES for i, it in row[z] if (z, i) not in hidden and cache.get((z, i))}
        bars = {k: int(item_opts(it)["width"]) for k, it in visible.items() if shrinkable_bar(it)}
        if not shrink or over <= 0:
            return done(zones, bars)
        levels = {hide_level(it) for it in visible.values()} - {0}
        if bars and (sum(w - BAR_MIN for w in bars.values()) >= over or not levels):
            narrower, widths = dict(cache), _shrink_widths(bars, over)
            for k, w in widths.items():
                if w != bars[k]:
                    narrower[k] = render_item(ctx, dict(visible[k], width=w), None) or cache[k]
            return done(lay_out(narrower), widths)
        if not levels:
            return done(zones, bars)  # nothing left to shrink or hide: Claude Code cuts the end of the row
        low = min(levels)
        hidden |= {(z, i) for z in ZONES for i, it in row[z] if hide_level(it) == low}


def _stretch_rules(ctx, zones, width):
    """Rules without a fixed width share the free space of the row."""
    fills = [p for z in ZONES for p in zones[z] if p.get("fill")]
    if not fills:
        return
    used = sum(segs_width(p["segs"]) for z in ZONES for p in zones[z])
    gaps = 2 * (sum(1 for z in ZONES if zones[z]) - 1)
    share, extra = divmod(max(0, width - used - gaps), len(fills))
    for k, p in enumerate(fills):
        n = rule_min_width(item_opts(p["fill"])) + share + (1 if k < extra else 0)
        p["segs"] = render_item(ctx, p["fill"], n) or p["segs"]


def _place(zones, width):
    w = {z: sum(segs_width(p["segs"]) for p in zones[z]) for z in ZONES}
    xc = (width - w["center"]) // 2
    xr = width - w["right"]
    if w["center"]:
        xc = max(xc, w["left"] + (2 if w["left"] else 0))
        xr = max(xr, xc + w["center"] + 2)
    else:
        xr = max(xr, w["left"] + (2 if w["left"] else 0))
    out = []
    for zone, x in (("left", 0), ("center", xc), ("right", xr)):
        for p in zones[zone]:
            p["x"] = x
            x += segs_width(p["segs"])
            out.append(p)
    return out


def layout_rows(ctx, cfg, line, width, placeholders=False, shrink=None, caps=None, report=None):
    """Split a line at its line breaks, then lay out each row.

    Returns [(placed, cut)]: placed = [{x, segs, ref, ph}] where ref = (zone, index), or None for a
    separator; cut = the row ends with a line break (so it is shown even when empty).
    shrink: hide elements by 'hide' level when a row is too wide (default: not in the editor's
    placeholder view, where every element must stay selectable).
    """
    if shrink is None:
        shrink = not placeholders
    rows, cuts = [{z: [] for z in ZONES}], [False]
    for zone in ZONES:
        for i, item in enumerate(line.get(zone, [])):
            rows[-1][zone].append((i, item))
            if is_break(item):
                cuts[-1] = True
                rows.append({z: [] for z in ZONES})
                cuts.append(False)
    out = []
    for row, cut in zip(rows, cuts):
        zones = _fit_row(ctx, cfg, row, width, placeholders, shrink, caps, report)
        _stretch_rules(ctx, zones, width)
        out.append((_place(zones, width), cut))
    return out


def ansi_code(name, base, theme=None):
    c = resolve_color(name, theme)
    if isinstance(c, tuple):
        return f"\033[{base + 8};2;{c[0]};{c[1]};{c[2]}m"
    if not isinstance(c, int):
        return ""
    if c < 8:
        return f"\033[{base + c}m"
    if c == 8:
        return f"\033[{base + 60}m"
    return f"\033[{base + 8};5;{c}m"


def no_color():
    """NO_COLOR (https://no-color.org), set and not empty: no colors anywhere."""
    return bool(os.environ.get("NO_COLOR"))


SGR = re.compile(r"\033\[([0-9;]*)m")


def _uncolor_sgr(m):
    params, out, i = m.group(1).split(";"), [], 0
    while i < len(params):
        p = params[i]
        n = int(p) if p.isdigit() else 0
        if n in (38, 48):  # 38;5;N or 38;2;R;G;B
            i += 3 if params[i + 1:i + 2] == ["5"] else 5
            if n == 48:
                out.append("7")
            continue
        if 40 <= n <= 47 or 100 <= n <= 107:
            out.append("7")  # a background shows as reverse video, so a colored block stays a block
        elif not (30 <= n <= 39 or 90 <= n <= 97 or n == 49):
            out.append(p)
        i += 1
    out = list(dict.fromkeys(out))
    return f"\033[{';'.join(out)}m" if out or not m.group(1) else ""


def uncolor(text):
    """Text without its colors: bold, dim and links stay, a background becomes reverse video."""
    return SGR.sub(_uncolor_sgr, text) if "\033[" in text else text


class Uncolored:
    """A stream that drops the colors of what is written to it (NO_COLOR)."""

    def __init__(self, stream):
        self.stream = stream

    def write(self, text):
        return self.stream.write(uncolor(text))

    def __getattr__(self, name):
        return getattr(self.stream, name)


def placed_to_ansi(placed, theme=None):
    s, x = "", 0
    for p in sorted(placed, key=lambda p: p["x"]):
        if p["x"] > x:
            s += " " * (p["x"] - x)
            x = p["x"]
        for text, color, style, link, bg in p["segs"]:
            x += text_width(text)
            code = ansi_code(color, 30, theme) + ansi_code(bg, 40, theme) + {"dim": "\033[2m", "bold": "\033[1m"}.get(style, "")
            if link:
                text = f"\033]8;;{link}\a{text}\033]8;;\a"
            s += f"{code}{text}\033[0m" if code else text
    return s


ESCAPES = re.compile(r"(?:\033\[[0-9;]*m|\033\]8;;[^\a]*\a)*")


def protect_blanks(s):
    """Claude Code drops blank lines and trims leading spaces: put a non-space blank in front."""
    plain = s.replace("\033[0m", "")
    if not plain.strip() and "\033[" not in plain:
        return BLANK
    k = ESCAPES.match(s).end()  # the first visible character may come after color codes
    if s[k:k + 1] == " ":
        return s[:k] + BLANK + s[k + 1:]
    return s


def output_width(cfg, columns=None):
    if int(cfg.get("width") or 0) > 0:
        return int(cfg["width"])
    cols = columns
    if cols is None:
        try:
            cols = int(os.environ.get("COLUMNS", ""))
        except ValueError:
            cols = 0
    if cols <= 0:
        return 100
    # Claude Code truncates with "…" without this margin (see its status line docs)
    return max(20, cols - 4 - 2 * int(cfg.get("padding") or 0))


def layout_all(ctx, cfg, width):
    """(rows of every line, caps) as Claude Code shows them.

    Bars that have the same width at full size stay the same width when some of them shrink: they all
    take the width of the narrowest, so stacked bars (5h above 7d) stay lined up. Nothing is laid out
    twice unless bars of the same width came out different."""
    caps = {}
    for _attempt in range(6):
        report = {}
        rows = [layout_rows(ctx, cfg, line, width, caps=caps, report=report) for line in cfg.get("lines", [])]
        narrowest = {w: min(ws) for w, ws in report.items() if min(ws) < max(ws)}
        if not narrowest:
            break
        caps.update(narrowest)  # widths only go down, so this ends
    return rows, caps


def render_text(data, cfg, raw="", sample=False):
    ctx = Ctx(data, cfg, raw, sample)
    width = output_width(cfg)
    out = []
    for laid in layout_all(ctx, cfg, width)[0]:
        for placed, cut in laid:
            if placed:
                out.append(protect_blanks(placed_to_ansi(placed, cfg.get("theme"))))
            elif cut:
                out.append(BLANK)
    if ctx.ascii:  # what the layout added (…, the blank that keeps rows in place)
        out = [ascii_text(line) for line in out]
    if no_color():
        out = [uncolor(line) for line in out]
    return "\n".join(out) + ("\n" if out else "")


def sample_data():
    n = int(time.time())
    proj = os.path.join(HOME, "code", "my-app")
    return {
        "session_id": "sample", "session_name": "auth refactor", "version": "2.1.300",
        "cwd": proj, "model": {"id": "claude-opus-5-5", "display_name": "Opus 5.5"},
        "workspace": {"current_dir": proj, "project_dir": proj,
                      "repo": {"host": "github.com", "owner": "acme", "name": "my-app"}},
        "output_style": {"name": "Explanatory"},
        "cost": {"total_cost_usd": 1.84, "total_duration_ms": 1_520_000, "total_api_duration_ms": 610_000,
                 "total_lines_added": 156, "total_lines_removed": 23},
        "context_window": {"total_input_tokens": 152_300, "total_output_tokens": 9_870, "context_window_size": 200_000,
                           "used_percentage": 42, "remaining_percentage": 58,
                           "current_usage": {"input_tokens": 1200, "output_tokens": 800,
                                             "cache_creation_input_tokens": 3000, "cache_read_input_tokens": 79_800}},
        "exceeds_200k_tokens": False,
        "prompt_cache": {"warm": True, "ttl": "1h", "expires_at": n + 2400, "hit_ratio": 0.91},
        "fast_mode": True, "effort": {"level": "high"}, "thinking": {"enabled": True},
        "rate_limits": {"five_hour": {"used_percentage": 63, "resets_at": n + 7140},
                        "seven_day": {"used_percentage": 27, "resets_at": n + 300_000},
                        "spend_limit": {"used_percentage": 12, "resets_at": n + 1_500_000}},
        "vim": {"mode": "INSERT"}, "agent": {"name": "reviewer"},
        "pr": {"number": 42, "url": "https://github.com/acme/my-app/pull/42", "review_state": "approved"},
        "worktree": {"name": "feature-auth"},
    }


def load_last_input():
    try:
        with open(LAST_INPUT, encoding="utf-8") as f:
            raw = f.read()
        return json.loads(raw), raw
    except Exception:
        return None, ""

# --------------------------------------------------------------------------- Claude Code settings


def read_settings():
    try:
        with open(SETTINGS, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def is_ours(status_line):
    return isinstance(status_line, dict) and "ccbar" in str(status_line.get("command", ""))


def managed_by(path=None):
    """The package manager that installed this copy of ccbar (None for the curl installer or a clone)."""
    path = path or SELF
    if path.startswith(sys.prefix + os.sep) and os.path.exists(os.path.join(sys.prefix, "pipx_metadata.json")):
        return "pipx"
    path = path.replace("\\", "/")
    if "/pipx/venvs/" in path:
        return "pipx"
    if "/Cellar/" in path:
        return "brew"
    if path.startswith("/usr/lib/ccbar/"):
        return "pacman"
    if "/site-packages/" in path or "/dist-packages/" in path:
        return "pip"
    return None


UPGRADE = {"pipx": "pipx upgrade ccbar-statusline", "brew": "brew upgrade ccbar",
           "pacman": _("your AUR helper, e.g. yay -Syu ccbar", "ton assistant AUR, par ex. yay -Syu ccbar"),
           "pip": "pip install -U ccbar-statusline"}


LAUNCHER = "ccbar_run.py"
LAUNCHER_CODE = """# Written by ccbar install. Python never keeps the compiled code of a script it runs directly, so
# running ccbar.py would compile its thousands of lines at every render; imported, it is compiled once.
import ccbar

ccbar.main()
"""


def same_file(a, b):
    """Whether two paths name the same file (links, case on Windows, ~)."""
    def norm(p):
        return os.path.normcase(os.path.realpath(os.path.expanduser(p)))
    return norm(a) == norm(b)


def launcher():
    """The launcher next to this copy, written if needed; None where it cannot be."""
    path = os.path.join(os.path.dirname(SELF), LAUNCHER)
    try:
        with open(path, encoding="utf-8") as f:
            if f.read() == LAUNCHER_CODE:
                return path
    except OSError:
        pass
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(LAUNCHER_CODE)
        return path
    except OSError:
        return None


def statusline_command():
    """What Claude Code runs. A package's own files move when it is upgraded (or Python is): its ccbar
    command on the PATH does not. Other copies run through the launcher, which imports ccbar."""
    if managed_by():
        found = shutil.which("ccbar")
        if found:
            return f"{quote_path(found)} render"
    target = launcher() or SELF
    if WINDOWS:
        return f"{quote_path(sys.executable)} {quote_path(target)} render"
    return f"python3 {shlex.quote(target)} render"


def quote_path(path):
    """A path for a command line: shell quoting, or on Windows double quotes and forward slashes, which both
    cmd.exe and the bash Claude Code uses there understand."""
    if WINDOWS:
        return '"' + path.replace("\\", "/") + '"'
    return shlex.quote(path)


def statusline_entry(cfg):
    entry = {"type": "command", "command": statusline_command()}
    if int(cfg.get("refresh") or 0) > 0:
        entry["refreshInterval"] = int(cfg["refresh"])
    if int(cfg.get("padding") or 0) > 0:
        entry["padding"] = int(cfg["padding"])
    return entry


def install(cfg):
    cfg = pruned(cfg)
    settings = read_settings()
    previous = settings.get("statusLine")
    if previous and not is_ours(previous):
        cfg["previous_statusline"] = previous
        with open(SETTINGS + ".bak-ccbar", "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2, ensure_ascii=False)
    write_json(CONF_PATH, cfg)
    settings["statusLine"] = statusline_entry(cfg)
    write_json(SETTINGS, settings)
    return cfg


def sync_if_installed(cfg):
    """After a save: carry refresh / padding over to settings.json when ccbar is installed."""
    try:
        settings = read_settings()
        if is_ours(settings.get("statusLine")) and settings["statusLine"] != statusline_entry(cfg):
            settings["statusLine"] = statusline_entry(cfg)
            write_json(SETTINGS, settings)
    except Exception:
        pass

# --------------------------------------------------------------------------- commands


def set_time_locale():
    try:
        locale.setlocale(locale.LC_TIME, "")
    except Exception:
        pass


# --------------------------------------------------------------------------- per-project config


def find_project(start):
    """The .ccbar.json that applies in folder `start`: in it or in the closest parent. None if there is none."""
    if not isinstance(start, str) or not start:
        return None
    d = os.path.abspath(os.path.expanduser(start))
    while True:
        path = os.path.join(d, PROJECT_FILE)
        if os.path.isfile(path):
            return path
        parent = os.path.dirname(d)
        if parent == d:
            return None
        d = parent


def file_hash(path):
    with open(path, "rb") as f:
        import hashlib
        return hashlib.sha256(f.read()).hexdigest()


def read_trust():
    try:
        with open(TRUST_PATH, encoding="utf-8") as f:
            trusted = json.load(f)
        return trusted if isinstance(trusted, dict) else {}
    except (OSError, ValueError):
        return {}


def is_trusted(path):
    try:
        return read_trust().get(os.path.realpath(path)) == file_hash(path)
    except OSError:
        return False


def trust(path):
    trusted = read_trust()
    trusted[os.path.realpath(path)] = file_hash(path)
    write_json(TRUST_PATH, trusted)


def read_project(path):
    try:
        with open(path, encoding="utf-8") as f:
            proj = json.load(f)
    except (OSError, ValueError) as e:
        raise ValueError(_(f"cannot read {path}: {e}", f"impossible de lire {path} : {e}"))
    if not isinstance(proj, dict):
        raise ValueError(_(f"{path} is not a JSON object", f"{path} n'est pas un objet JSON"))
    if "lines" in proj and not isinstance(proj["lines"], list):
        raise ValueError(_(f"{path}: \"lines\" must be a list", f"{path} : « lines » doit être une liste"))
    return proj


def project_config(cfg, path):
    """(config, commands, trusted): the global config with the project file applied over it.

    "preset" starts from one of your presets (by name only), "lines" replaces the layout, and display
    settings replace yours. Commands of an untrusted file are shown as text, never run."""
    proj = read_project(path)
    new = copy.deepcopy(cfg)
    if proj.get("preset"):
        name = str(proj["preset"])
        check_preset_name(name)
        new = apply_layout(cfg, read_preset(name), name)
    if "lines" in proj:
        new["lines"] = copy.deepcopy(proj["lines"])
        new.pop("preset", None)
    for key, value in proj.items():
        if key in GLOBAL_DEFAULTS:
            new[key] = value
    new = normalize_config(new)
    commands = layout_commands({"lines": proj.get("lines", [])})
    trusted = not commands or is_trusted(path)
    if not trusted:
        new = without_commands(new, _("‹cmd: ccbar trust›", "‹cmd : ccbar trust›"))
    return new, commands, trusted


def effective_config(folder):
    """(config, project file or None) for a session running in `folder`. A broken project file is ignored."""
    cfg = load_config()
    path = find_project(folder)
    if path:
        try:
            return project_config(cfg, path)[0], path
        except (ValueError, OSError):
            pass
    return cfg, None


def session_folder(data):
    return get(data, "workspace.current_dir") or get(data, "cwd") or get(data, "workspace.project_dir")


def cmd_project(args):
    if args[:1] == ["init"]:
        return cmd_project_init(args[1:])
    path = find_project(os.getcwd())
    if not path:
        print(_(f"No {PROJECT_FILE} here or in a parent folder: your config applies ({CONF_PATH}).",
                f"Aucun {PROJECT_FILE} ici ni plus haut : ta config s'applique ({CONF_PATH})."))
        print("\033[2m  " + _("ccbar project init [PRESET] creates one", "ccbar project init [PRESET] en crée un")
              + "\033[0m")
        return
    proj = read_project(path)
    print(_("Project config: ", "Config du projet : ") + path)
    if proj.get("preset"):
        print("  " + _("starts from preset ", "part du preset ") + str(proj["preset"]))
    if "lines" in proj:
        n = len(proj["lines"])
        print("  " + _(f"its own layout ({n} line{'s' * (n != 1)})", f"sa propre disposition ({n} ligne{'s' * (n > 1)})"))
    settings = [k for k in proj if k in GLOBAL_DEFAULTS]
    if settings:
        print("  " + _("settings: ", "réglages : ") + ", ".join(f"{k}={proj[k]}" for k in settings))
    _cfg, commands, trusted = project_config(load_config(), path)
    if commands:
        state = _("trusted: they run", "approuvées : elles tournent") if trusted else \
            _("not trusted: shown as text (ccbar trust)", "non approuvées : affichées en texte (ccbar trust)")
        print("  " + _(f"commands ({state}):", f"commandes ({state}) :"))
        for c in commands:
            print(f"    $ {c}")


def cmd_project_init(args):
    names = [a for a in args if not a.startswith("--")]
    path = os.path.abspath(PROJECT_FILE)
    if os.path.exists(path) and "--force" not in args:
        raise ValueError(_(f"{path} already exists (--force to replace it)", f"{path} existe déjà (--force pour le remplacer)"))
    if names:
        check_preset_name(names[0])
        read_preset(names[0])  # must exist
        proj = {"preset": names[0]}
    else:
        proj = layout_of(load_config())
    write_json(path, proj)
    if layout_commands(proj):
        trust(path)  # you wrote it
    print("✓ " + _("created", "créé") + f" {path}")
    print("\033[2m  " + _("ccbar edit .ccbar.json to change it; commit it to share it",
                           "ccbar edit .ccbar.json pour le modifier ; commite-le pour le partager") + "\033[0m")


def cmd_trust(args):
    path = os.path.abspath(args[0]) if args else find_project(os.getcwd())
    if not path or not os.path.isfile(path):
        raise ValueError(_(f"no {PROJECT_FILE} here or in a parent folder", f"aucun {PROJECT_FILE} ici ni plus haut"))
    commands = layout_commands({"lines": read_project(path).get("lines", [])})
    trust(path)
    print("✓ " + _("trusted", "approuvé") + f" {path}")
    for c in commands:
        print(f"    $ {c}")
    print("\033[2m  " + _("a change to the file withdraws the trust", "une modification du fichier retire l'approbation")
          + "\033[0m")


def cmd_render():
    set_time_locale()
    stdin = getattr(sys.stdin, "buffer", None)  # Claude Code sends UTF-8, whatever the platform's encoding
    raw = stdin.read().decode("utf-8", "replace") if stdin else sys.stdin.read()
    try:
        data = json.loads(raw) if raw.strip() else {}
    except Exception:
        data = {}
    if data and not os.environ.get("CCBAR_DOCTOR"):  # keep the last real input so the editor can preview with it
        try:
            os.makedirs(CONF_DIR, exist_ok=True)
            tmp = f"{LAST_INPUT}.tmp{os.getpid()}"
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(raw)
            os.replace(tmp, LAST_INPUT)
            cols = os.environ.get("COLUMNS", "")
            if cols.isdigit() and cols != load_last_columns(raw=True):
                with open(LAST_COLUMNS, "w", encoding="utf-8") as f:
                    f.write(cols)
        except Exception:
            pass
    cfg = effective_config(session_folder(data))[0]
    if data and not os.environ.get("CCBAR_DOCTOR"):
        try:
            record_usage(data)
            check_alerts(data, cfg)
        except Exception:
            pass  # never break the status line
    sys.stdout.write(render_text(data, cfg, raw))


def load_last_columns(raw=False):
    """Terminal width Claude Code gave the last render (None if unknown)."""
    try:
        with open(LAST_COLUMNS, encoding="utf-8") as f:
            text = f.read().strip()
    except OSError:
        return None
    if raw:
        return text
    return int(text) if text.isdigit() else None


def theme_arg(args):
    """(--theme value or None, the other arguments)."""
    rest, theme, it = [], None, iter(args)
    for a in it:
        if a == "--theme":
            theme = next(it, "")
        elif a.startswith("--theme="):
            theme = a.split("=", 1)[1]
        else:
            rest.append(a)
    if theme is not None and theme not in all_themes():
        raise ValueError(_(f"no theme named '{theme}' (themes: {', '.join(all_themes())})",
                           f"aucun thème nommé « {theme} » (thèmes : {', '.join(all_themes())})"))
    return theme, rest


def preview_text(args, fetched=None):
    """What ccbar preview prints. fetched: a layout downloaded once (the watch does not download it again)."""
    theme, args = theme_arg(args)
    names = [a for a in args if not a.startswith("-")]
    notes = []
    if names and is_remote(names[0]):
        layout = fetched if fetched is not None else fetch_layout(names[0])[1]
        if layout_commands(layout):
            notes.append(_("(commands are not run in a preview)", "(les commandes ne sont pas lancées en aperçu)"))
        cfg = apply_layout(load_config(), without_commands(layout))
    else:
        cfg = apply_layout(load_config(), read_preset(names[0])) if names else None
    if cfg is None:
        cfg, project = effective_config(os.getcwd())
        if project:
            notes.append(_("(project config: ", "(config du projet : ") + project + ")")
    if theme is not None:
        cfg["theme"] = theme
    data, raw = (None, "") if ("-s" in args or "--sample" in args) else load_last_input()
    sample = data is None
    if sample:
        data = sample_data()
        raw = json.dumps(data)
    text = "".join(f"\033[2m{n}\033[0m\n" for n in notes) + render_text(data, cfg, raw, sample)
    if sample:
        text += "\033[2m" + _("(sample data)", "(données d'exemple)") + "\033[0m\n"
    return text


def watched_files():
    """The files a preview depends on: the config, the project's .ccbar.json, presets, themes, the last input."""
    paths = [CONF_PATH, LAST_INPUT, find_project(os.getcwd())]
    for folder in (PRESETS_DIR, THEMES_DIR):
        try:
            paths += [os.path.join(folder, f) for f in sorted(os.listdir(folder)) if f.endswith(".json")]
        except OSError:
            pass
    return [p for p in paths if p]


def watch_state():
    state = []
    for path in watched_files():
        try:
            st = os.stat(path)
            state.append((path, st.st_mtime_ns, st.st_size))
        except OSError:
            state.append((path, None, None))
    return state, tuple(shutil.get_terminal_size((100, 24)))


def watch_preview(args, out=None, sleep=time.sleep, interval=0.5):
    """ccbar preview --watch: draw the preview again whenever a file it reads changes, or the terminal's size.
    Ctrl-C stops it. A file saved half-way (a JSON error…) shows its error until it is fixed."""
    out = out or sys.stdout
    names = [a for a in args if not a.startswith("-")]
    fetched = fetch_layout(names[0])[1] if names and is_remote(names[0]) else None
    last = None
    out.write("\033[?25l")  # hide the cursor
    try:
        while True:
            state = watch_state()
            if state != last:
                last = state
                columns = state[1][0]
                os.environ["COLUMNS"] = str(columns)
                try:
                    body = preview_text(args, fetched)
                except Exception as e:  # keep watching: the next save may fix it
                    body = f"\033[31m✗ {e}\033[0m\n"
                stamp = time.strftime("%H:%M:%S")
                footer = _(f"watching · updated {stamp} · Ctrl-C to stop", f"surveillance · mis à jour à {stamp} · Ctrl-C pour arrêter")
                out.write("\033[H\033[2J" + body + f"\033[2m{footer}\033[0m\n")
                out.flush()
            sleep(interval)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\033[?25h")
        out.flush()


def cmd_preview(args):
    set_time_locale()
    if "--watch" in args or "-w" in args:
        return watch_preview([a for a in args if a not in ("--watch", "-w")])
    sys.stdout.write(preview_text(args))


def cmd_install():
    cfg = install(load_config())
    print("✓ " + _("ccbar installed in", "ccbar installé dans") + f" {SETTINGS}")
    if cfg.get("previous_statusline"):
        print("  " + _("previous status line saved (ccbar uninstall restores it)",
                       "ancienne status line sauvegardée (ccbar uninstall pour la restaurer)"))
    print("\033[2m  " + _("Tab completion in your shell: ccbar completion bash|zsh|fish|powershell (see docs/commands.md)",
                           "complétion avec Tab dans ton shell : ccbar completion bash|zsh|fish|powershell "
                           "(voir docs/commands.md)")
          + "\033[0m")


def cmd_uninstall():
    cfg = load_config()
    settings = read_settings()
    if not is_ours(settings.get("statusLine")):
        print(_("ccbar is not installed.", "ccbar n'est pas installé."))
        return
    if cfg.get("previous_statusline"):
        settings["statusLine"] = cfg["previous_statusline"]
        print("✓ " + _("previous status line restored", "ancienne status line restaurée"))
    else:
        settings.pop("statusLine", None)
        print("✓ " + _("status line removed", "status line retirée"))
    write_json(SETTINGS, settings)


def cmd_presets():
    current, modified = preset_status(load_config())
    for name, kind in list_presets():
        mark = ("◐" if modified else "●") if name == current else " "
        label = _("saved", "sauvé") if kind == "saved" else _("built-in", "fourni")
        print(f"  {mark} \033[1m{name:<20}\033[0m \033[2m{label}\033[0m")
    if modified:
        print("\033[2m  ◐ " + _("loaded, then modified", "chargé puis modifié") + "\033[0m")
    print("\033[2m  " + _(f"saved presets live in {PRESETS_DIR}", f"les presets sauvés sont dans {PRESETS_DIR}")
          + "\033[0m")


def cmd_save(args):
    if not args:
        raise ValueError(_("usage: ccbar save NAME", "usage : ccbar save NOM"))
    name = args[0]
    existed = os.path.exists(preset_path(check_preset_name(name)))
    cfg = load_config()
    write_preset(name, cfg)
    cfg["preset"] = name
    write_json(CONF_PATH, pruned(cfg))
    print("✓ " + (_("preset updated:", "preset mis à jour :") if existed else _("preset saved:", "preset sauvé :"))
          + f" {name}  \033[2m{preset_path(name)}\033[0m")


def cmd_load(args):
    refs = [a for a in args if not a.startswith("--")]
    if not refs:
        raise ValueError(_("usage: ccbar load NAME|FILE|URL", "usage : ccbar load NOM|FICHIER|URL"))
    ref = refs[0]
    if is_remote(ref):
        # a download becomes a saved preset, then loads like one
        name, layout = fetch_layout(ref)
        confirm_commands(layout_commands(layout), "--allow-commands" in args)
        store_download(name, layout, "--force" in args)
        print("✓ " + _("downloaded as preset", "téléchargé dans le preset") + f" {name}")
        ref = name
    layout = read_preset(ref)
    cfg = load_config()
    backup = autosave(cfg)
    name = None if (os.sep in ref or ref.endswith(".json")) else ref
    new = apply_layout(cfg, layout, name)
    write_json(CONF_PATH, pruned(new))
    sync_if_installed(new)
    print("✓ " + _("loaded", "chargé") + f" {ref}")
    if backup:
        print("  " + _("the previous layout was kept as preset 'autosave' (ccbar load autosave)",
                       "l'ancienne disposition est gardée dans le preset « autosave » (ccbar load autosave)"))


def cmd_delete(args):
    if not args:
        raise ValueError(_("usage: ccbar delete NAME", "usage : ccbar delete NOM"))
    delete_preset(args[0])
    print("✓ " + _("deleted", "supprimé") + f" {args[0]}")


def cmd_export(args):
    if not args:
        raise ValueError(_("usage: ccbar export FILE", "usage : ccbar export FICHIER"))
    path = os.path.abspath(os.path.expanduser(args[0]))
    write_json(path, layout_of(load_config()))
    print("✓ " + _("exported to", "exporté dans") + f" {path}")


def parse_version(v):
    return tuple(int(x) for x in re.findall(r"\d+", v.split("-")[0])[:3])


def http_get(url, limit=2_000_000, timeout=20):
    """Text at url (http or https only, at most `limit` bytes). Raises ValueError with a readable message."""
    import urllib.error
    import urllib.request
    if not url.startswith(("https://", "http://")):
        raise ValueError(_(f"not a web address: {url}", f"pas une adresse web : {url}"))
    req = urllib.request.Request(url, headers={"User-Agent": f"ccbar/{__version__}"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(limit + 1)
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise ValueError(_(f"cannot download {url}: {e}", f"téléchargement impossible de {url} : {e}"))
    if len(body) > limit:
        raise ValueError(_(f"{url} is too big", f"{url} est trop gros"))
    try:
        return body.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError(_(f"{url} is not text", f"{url} n'est pas du texte"))


def fetch_source(ref):
    return http_get(f"https://raw.githubusercontent.com/{REPO}/{ref}/ccbar.py")


GALLERY = f"https://raw.githubusercontent.com/{REPO}/main/presets"


def is_remote(ref):
    return ref.startswith(("gallery/", "https://", "http://"))


GALLERY_THEMES = f"{GALLERY}/themes"


def fetch_gallery(timeout=20, url=None, full=False):
    """[(name, description)] of the online gallery (its themes with url=GALLERY_THEMES); full: with the author,
    [(name, description, author)]."""
    try:
        index = json.loads(http_get(f"{url or GALLERY}/index.json", timeout=timeout))
    except json.JSONDecodeError:
        raise ValueError(_("the gallery index is not JSON", "l'index de la galerie n'est pas du JSON"))
    return [(str(e["name"]), str(e.get("description", ""))) + ((str(e.get("author", "")),) if full else ())
            for e in (index if isinstance(index, list) else [])
            if isinstance(e, dict) and PRESET_NAME.match(str(e.get("name", "")))]


# --------------------------------------------------------------------------- your own themes

SWATCH = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white", "gray", "claude", "orange",
          "gold", "lime", "teal", "sky", "navy", "purple", "pink"]


def swatch(theme):
    return "".join(ansi_code(c, 30, theme) + "■\033[0m" for c in SWATCH)


def cmd_themes(args=()):
    current = load_config().get("theme", "none")
    for name in all_themes():
        mark = "●" if name == current else " "
        kind = "" if name in THEMES else "\033[2m" + _("yours", "à toi") + "\033[0m"
        problems = [] if name in THEMES else read_theme(name)[1]
        warn = f" \033[33m⚠ {problems[0]}\033[0m" if problems else ""
        print(f"  {mark} {name:<16} {swatch(name)}  {kind}{warn}")
    print("\033[2m  " + _("ccbar theme use NAME · ccbar theme new NAME [BASE] · ccbar theme add FILE|URL [NAME]",
                           "ccbar theme use NOM · ccbar theme new NOM [BASE] · ccbar theme add FICHIER|URL [NOM]")
          + "\033[0m")


def check_theme_name(name, force=False):
    check_preset_name(name)
    if name in THEMES:
        raise ValueError(_(f"'{name}' is a built-in theme: pick another name",
                           f"« {name} » est un thème intégré : choisis un autre nom"))
    if os.path.exists(theme_path(name)) and not force:
        raise ValueError(_(f"you already have a theme named '{name}': add --force to replace it",
                           f"tu as déjà un thème nommé « {name} » : ajoute --force pour le remplacer"))


def write_theme(name, base, colors):
    write_json(theme_path(name), {"base": base, "colors": colors})
    _theme_cache.pop(theme_path(name), None)


def create_theme(name, base, palette=None, force=False):
    """ccbar theme new NAME BASE: a theme of yours with each of the named colors written out, the base's shades or
    the terminal's usual ones. `palette`: the base's colors when it is not installed (a theme of the gallery)."""
    check_theme_name(name, force)
    if palette is None:
        if base not in all_themes():
            raise ValueError(_(f"no theme named '{base}'", f"aucun thème nommé « {base} »"))
        palette = theme_palette(base)
    colors = {c: palette.get(c) or xterm_hex(COLORS[c]) for c in THEMEABLE}
    write_theme(name, base if base in THEMES else "none", colors)


def norm_hex(value):
    """A color typed as #rgb or #rrggbb (the # may be left out) as #rrggbb in lower case; None if it is not one."""
    v = value.strip() if isinstance(value, str) else ""
    rgb = hex_rgb(v if v.startswith("#") else "#" + v) if v else None
    return "#%02x%02x%02x" % rgb if rgb else None


def base_color(base, name):
    """What a theme's base gives a named color: its shade, or the terminal's usual one (base none)."""
    return (THEMES.get(base, {}).get(name) or xterm_hex(COLORS[name])).lower()


def shift_lightness(hexa, step, hls=None):
    """(hex, (h, l, s)): the color lighter (step > 0) or darker, its hue and saturation kept. hls is where the last
    step left it, so that a color taken to black or white and back keeps its hue."""
    import colorsys
    if hls is None:
        hls = colorsys.rgb_to_hls(*(v / 255 for v in hex_rgb(hexa)))
    h, light, sat = hls
    light = max(0.0, min(1.0, light + step))
    rgb = colorsys.hls_to_rgb(h, light, sat)
    return "#" + "".join(f"{round(v * 255):02x}" for v in rgb), (h, light, sat)


def cmd_theme(args):
    args = list(args)
    force = "--force" in args
    args = [a for a in args if a != "--force"]
    sub, rest = (args[0], args[1:]) if args else ("list", [])
    if sub == "list":
        return cmd_themes()
    if sub == "new" and 1 <= len(rest) <= 2:
        name, base = rest[0], rest[1] if len(rest) > 1 else "none"
        create_theme(name, base, force=force)
        print("✓ " + _(f"theme '{name}' created: edit {theme_path(name)}, then ccbar theme use {name}",
                       f"thème « {name} » créé : modifie {theme_path(name)}, puis ccbar theme use {name}"))
        return
    if sub == "add" and 1 <= len(rest) <= 2:
        src = rest[0]
        if src.startswith("gallery/"):
            check_preset_name(src[len("gallery/"):])
            src = f"{GALLERY_THEMES}/{src[len('gallery/'):]}.json"
        url = src.startswith(("https://", "http://"))
        if url:
            text = http_get(src, limit=100_000)
        else:
            with open(os.path.expanduser(src), encoding="utf-8") as f:
                text = f.read()
        if len(rest) > 1:
            name = rest[1]
        elif url:  # its last part, without the query
            name = re.sub(r"\.json$", "", src.split("?")[0].rstrip("/").rsplit("/", 1)[-1])
        else:  # a file: its name, whatever the separator
            name = re.sub(r"\.json$", "", os.path.basename(os.path.expanduser(src)))
        check_theme_name(name, force)
        try:
            data = json.loads(text)
        except ValueError as e:
            raise ValueError(_(f"{src} is not JSON: {e}", f"{src} n'est pas du JSON : {e}"))
        _palette, problems = check_theme(data)
        if problems:
            raise ValueError(_(f"{src} is not a ccbar theme:", f"{src} n'est pas un thème ccbar :")
                             + "".join("\n  ✗ " + p for p in problems))
        write_theme(name, data.get("base", "none"), data.get("colors", {}))
        print("✓ " + _(f"theme '{name}' added: ccbar theme use {name}", f"thème « {name} » ajouté : ccbar theme use {name}"))
        print(f"  {swatch(name)}")
        return
    if sub == "use" and len(rest) == 1:
        name = rest[0]
        if name not in all_themes():
            raise ValueError(_(f"no theme named '{name}' (themes: {', '.join(all_themes())})",
                               f"aucun thème nommé « {name} » (thèmes : {', '.join(all_themes())})"))
        cfg = load_config()
        cfg["theme"] = name
        write_json(CONF_PATH, pruned(cfg))
        print("✓ " + _(f"theme: {name}", f"thème : {name}") + f"  {swatch(name)}")
        return
    if sub == "delete" and len(rest) == 1:
        name = rest[0]
        if name in THEMES or not PRESET_NAME.match(name) or not os.path.exists(theme_path(name)):
            raise ValueError(_(f"you have no theme named '{name}'", f"tu n'as pas de thème nommé « {name} »"))
        os.remove(theme_path(name))
        print("✓ " + _(f"theme '{name}' deleted", f"thème « {name} » supprimé"))
        if load_config().get("theme") == name:
            print(_("  your config still names it: its colors are your terminal's until you pick another",
                    "  ta config le nomme encore : ses couleurs sont celles du terminal tant que tu n'en choisis pas un autre"))
        return
    raise ValueError(_("usage: ccbar theme [list | new NAME [BASE] | add FILE|URL|gallery/NAME [NAME] | use NAME | delete NAME]",
                       "usage : ccbar theme [list | new NOM [BASE] | add FICHIER|URL|gallery/NOM [NOM] | use NOM | delete NOM]"))


# --------------------------------------------------------------------------- sharing to the gallery
# ccbar share opens a prefilled issue (.github/ISSUE_TEMPLATE/preset.yml); a workflow checks it with
# gallery_problems and, once a maintainer accepts it, adds it to presets/ (.github/gallery_submission.py).

SHARED_SETTINGS = ("separator", "separator_color", "separator_style", "warn", "crit")
SHARE_MAX = 16_000  # bytes of JSON
SHARE_URL_MAX = 7_500  # GitHub refuses longer links


def share_layout(layout):
    """What a shared layout holds: its lines and the look settings that differ from the defaults."""
    cfg = normalize_config(copy.deepcopy(layout) if isinstance(layout, dict) else {})
    out = {k: cfg[k] for k in SHARED_SETTINGS if k in cfg and cfg[k] != GLOBAL_DEFAULTS.get(k)}
    out["lines"] = pruned(cfg)["lines"]
    return out


def gallery_problems(layout):
    """Why a layout cannot go into the gallery ([] when it can)."""
    if not isinstance(layout, dict) or not isinstance(layout.get("lines"), list):
        return [_("it is not a ccbar layout (no \"lines\")", "ce n'est pas une disposition ccbar (pas de \"lines\")")]
    out = []
    cfg = normalize_config(copy.deepcopy(layout))
    items = [it for line in cfg["lines"] for z in ZONES for it in line[z]]
    if not items:
        out.append(_("it is empty", "elle est vide"))
    if layout_commands(cfg):
        out.append(_("it has Command elements: they run shell commands, which the gallery does not take",
                     "elle contient des éléments Commande : ils lancent des commandes shell, refusées par la galerie"))
    for it in items:
        mod = MODULES.get(it.get("type"))
        if not mod:
            out.append(_(f"unknown element: {it.get('type')}", f"élément inconnu : {it.get('type')}"))
            continue
        unknown = sorted(set(it) - {"type"} - set(COMMON) - set(mod["opts"]))
        if unknown:
            out.append(_(f"{item_name(it)}: unknown options {', '.join(unknown)}",
                         f"{item_name(it)} : options inconnues {', '.join(unknown)}"))
    if len(json.dumps(layout, ensure_ascii=False).encode()) > SHARE_MAX:
        out.append(_(f"it is too big (over {SHARE_MAX // 1000} KB)", f"elle est trop grosse (plus de {SHARE_MAX // 1000} Ko)"))
    if not out:
        try:
            shown = re.sub(r"\x1b\[[0-9;]*m|\x1b\]8;;[^\x07]*\x07", "", share_preview(layout)).strip()
        except Exception as e:
            shown, out = "", [_(f"it does not render: {e}", f"elle ne s'affiche pas : {e}")]
        if not shown and not out:
            out.append(_("it shows nothing with sample data", "elle n'affiche rien avec les données d'exemple"))
    return out


def share_preview(layout, width=90):
    cfg = normalize_config(copy.deepcopy(layout))
    cfg["width"] = width
    return render_text(sample_data(), cfg, "", True)


def theme_preview(theme, width=90):
    """The default layout with sample data in a theme (a palette, or the JSON of a theme file)."""
    palette = check_theme(theme)[0] if isinstance(theme, dict) and "colors" in theme else theme
    cfg = normalize_config({"lines": copy.deepcopy(DEFAULT_CONFIG["lines"])})
    cfg["width"], cfg["theme"] = width, palette
    return render_text(sample_data(), cfg, "", True)


def share_url(name, description, layout, kind="preset"):
    """The prefilled gallery issue; the layout (or theme) is left out when it would make the link too long."""
    import urllib.parse
    base = f"https://github.com/{REPO}/issues/new?"
    q = {"template": f"{kind}.yml", "title": f"{kind.title()}: {name}", "name": name, "description": description}
    for indent in (2, None):
        text = json.dumps(layout, ensure_ascii=False, indent=indent, separators=None if indent else (",", ":"))
        url = base + urllib.parse.urlencode(dict(q, **{"layout" if kind == "preset" else "theme": text}),
                                            quote_via=urllib.parse.quote)
        if len(url) <= SHARE_URL_MAX:
            return url, True
    return base + urllib.parse.urlencode(q, quote_via=urllib.parse.quote), False


def cmd_share(args):
    """ccbar share NAME [PRESET|FILE] [-d DESCRIPTION] [--print] · ccbar share --theme NAME [-d …]"""
    args, description, open_it = list(args), None, True
    kind = "theme" if "--theme" in args else "preset"
    args = [a for a in args if a != "--theme"]
    if "-d" in args:
        i = args.index("-d")
        if i + 1 >= len(args):
            raise ValueError(_("-d needs a description", "-d attend une description"))
        description = args.pop(i + 1)
        args.pop(i)
    if "--print" in args:
        args.remove("--print")
        open_it = False
    if not args or len(args) > (1 if kind == "theme" else 2):
        raise ValueError(_("usage: ccbar share NAME [PRESET|FILE] [-d DESCRIPTION] [--print] · ccbar share --theme NAME",
                           "usage : ccbar share NOM [PRESET|FICHIER] [-d DESCRIPTION] [--print] · ccbar share --theme NOM"))
    name = args[0]
    check_preset_name(name)
    width = min(shutil.get_terminal_size((90, 24)).columns, 100)
    if kind == "theme":
        if name in THEMES or name not in custom_themes():
            raise ValueError(_(f"you have no theme named '{name}' (ccbar themes)", f"tu n'as pas de thème nommé « {name} » (ccbar themes)"))
        with open(theme_path(name), encoding="utf-8") as f:
            data = json.load(f)
        layout = {"base": data.get("base", "none"), "colors": data.get("colors", {})}
        problems = check_theme(layout)[1]
        preview = theme_preview(layout, width)
    else:
        layout = share_layout(read_preset(args[1]) if len(args) > 1 else load_config())
        problems = gallery_problems(layout)
        preview = None
    try:
        taken = [n for n, _d in fetch_gallery(timeout=10, url=GALLERY_THEMES if kind == "theme" else None)]
        if name in taken:
            problems.append(_(f"the gallery already has a {kind} named '{name}': pick another name",
                              f"la galerie a déjà un {'thème' if kind == 'theme' else 'preset'} nommé « {name} » : choisis un autre nom"))
    except ValueError as e:
        if kind == "preset" or "404" not in str(e):  # no theme index yet: no name is taken
            print(_(f"(could not check the gallery's names: {e})", f"(impossible de vérifier les noms de la galerie : {e})"))
    if problems:
        what = _("this theme", "ce thème") if kind == "theme" else _("this layout", "cette disposition")
        raise ValueError(_(f"{what} cannot go into the gallery:", f"{what} ne peut pas aller dans la galerie :")
                         + "".join("\n  ✗ " + p for p in problems))
    print((preview or share_preview(layout, width)).rstrip("\n"))
    print("\033[2m" + _("(sample data: this is how the gallery will show it)",
                        "(données d'exemple : c'est ainsi que la galerie l'affichera)") + "\033[0m")
    if description is None:
        if not sys.stdin.isatty():
            raise ValueError(_("add a description: -d \"…\"", "ajoute une description : -d \"…\""))
        description = input(_("One-line description: ", "Description en une ligne : "))
    description = " ".join(description.split())
    if not description or len(description) > 100 or re.search(r"[<>`\[\]]", description):
        raise ValueError(_("the description takes one line of at most 100 characters, without < > ` [ ]",
                           "la description tient sur une ligne de 100 caractères au plus, sans < > ` [ ]"))
    url, complete = share_url(name, description, layout, kind)
    if not complete:
        path = os.path.join(CONF_DIR, f"share-{name}.json")
        write_json(path, layout)
        field = "Theme" if kind == "theme" else "Layout"
        print(_(f"It is too long for a link: paste the content of {path} into the issue's {field} field.",
                f"C'est trop long pour un lien : colle le contenu de {path} dans le champ {field} de l'issue."))
    print(_("Everything you shared is public once you submit the issue. A maintainer then adds it to the gallery.",
            "Tout ce que tu partages devient public une fois l'issue envoyée. Un mainteneur l'ajoute ensuite à la galerie."))
    if open_it and sys.stdout.isatty():
        import webbrowser
        if webbrowser.open(url):
            print(_("Opened in your browser: check it and press Submit. The link, in case:",
                    "Ouvert dans ton navigateur : relis et clique sur Submit. Le lien, au cas où :"))
    print(url)


class PresetExists(ValueError):
    pass


def store_download(name, layout, force=False):
    """Save a downloaded layout as preset `name`; PresetExists if you have a different one by that name."""
    layout = layout_of(normalize_config(copy.deepcopy(layout)))
    if name in saved_presets() and not force and layout_of(normalize_config(read_preset(name))) != layout:
        raise PresetExists(_(f"you already have a different preset named '{name}': add --force to replace it",
                             f"tu as déjà un autre preset nommé « {name} » : ajoute --force pour le remplacer"))
    write_json(preset_path(name), layout)
    return layout


def fetch_layout(ref, timeout=20):
    """(preset name, layout) for gallery/NAME or a URL to a layout JSON file."""
    if ref.startswith("gallery/"):
        name = check_preset_name(ref.split("/", 1)[1])
        url = f"{GALLERY}/{name}.json"
    else:
        url = ref
        from urllib.parse import unquote
        base = os.path.basename(unquote(url.split("?")[0].split("#")[0]).rstrip("/"))
        base = base[:-5] if base.endswith(".json") else base
        name = re.sub(r"[^\w.-]+", "-", base).strip(".-")[:64] or "downloaded"
    try:
        layout = json.loads(http_get(url, timeout=timeout))
    except ValueError as e:
        if isinstance(e, json.JSONDecodeError):
            raise ValueError(_(f"{url} is not JSON", f"{url} n'est pas du JSON"))
        raise
    return name, check_layout(layout, url)


def without_commands(layout, label="‹cmd›"):
    """Copy of a layout whose cmd elements are shown as text instead of being run."""
    layout = copy.deepcopy(layout)
    for line in layout.get("lines", []):
        for zone in ZONES:
            for k, item in enumerate(line.get(zone, []) if isinstance(line, dict) else []):
                if isinstance(item, dict) and item.get("type") == "cmd":
                    line[zone][k] = {"type": "text", "text": label, "style": "dim"}
    return layout


def confirm_commands(commands, allowed):
    if not commands or allowed:
        return
    listing = "\n".join(f"    $ {c}" for c in commands)
    warning = _(f"this preset runs shell commands at every render:\n{listing}",
                f"ce preset exécute des commandes shell à chaque rendu :\n{listing}")
    if not sys.stdin.isatty():
        raise ValueError(warning + "\n" + _("load it with --allow-commands if you trust them",
                                             "charge-le avec --allow-commands si tu leur fais confiance"))
    print("⚠ " + warning)
    if input(_("Load it anyway? [y/N] ", "Le charger quand même ? [o/N] ")).strip().lower() not in ("y", "yes", "o", "oui"):
        raise ValueError(_("cancelled", "annulé"))


# --------------------------------------------------------------------------- backup & restore
# One file with what makes your status line yours, to move it to another machine. What belongs to this machine
# stays out: the status line ccbar replaced, the projects you trusted, the last input.

BACKUP_KIND = "ccbar backup"
HISTORY_KEYS = ("days", "projects", "models")


def make_backup(history=False):
    data = {"kind": BACKUP_KIND, "version": __version__,
            "created": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
            "config": None, "presets": {}, "themes": {}}
    if os.path.exists(CONF_PATH):
        cfg = pruned(load_config())
        cfg.pop("previous_statusline", None)
        data["config"] = cfg
    for name in saved_presets():
        try:
            data["presets"][name] = read_preset(preset_path(name))
        except ValueError:
            pass
    for name in custom_themes():
        try:
            with open(theme_path(name), encoding="utf-8") as f:
                data["themes"][name] = json.load(f)
        except (OSError, ValueError):
            pass
    if history:
        h = read_history()
        data["history"] = {k: h[k] for k in HISTORY_KEYS}
    return data


def read_backup(path):
    """A backup file, checked: ValueError with every problem when anything in it is wrong."""
    try:
        with open(os.path.expanduser(path), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise ValueError(_(f"cannot read {path}: {e}", f"impossible de lire {path} : {e}"))
    if not isinstance(data, dict) or data.get("kind") != BACKUP_KIND:
        raise ValueError(_(f"{path} is not a ccbar backup (ccbar backup makes one)",
                           f"{path} n'est pas une sauvegarde ccbar (ccbar backup en fait une)"))
    problems = []
    if data.get("config") is not None and not (isinstance(data["config"], dict) and isinstance(data["config"].get("lines"), list)):
        problems.append(_("config: not a ccbar config", "config : pas une config ccbar"))
    for group in ("presets", "themes"):
        if not isinstance(data.get(group, {}), dict):
            problems.append(f"{group}: " + _("not an object", "pas un objet"))
            data[group] = {}
    for name, layout in (data.get("presets") or {}).items():
        if not PRESET_NAME.match(str(name)):
            problems.append(_(f"preset '{name}': not a preset name", f"preset « {name} » : nom invalide"))
        elif not (isinstance(layout, dict) and isinstance(layout.get("lines"), list)):
            problems.append(_(f"preset '{name}': not a layout", f"preset « {name} » : pas une disposition"))
    for name, theme in (data.get("themes") or {}).items():
        if not PRESET_NAME.match(str(name)) or name in THEMES:
            problems.append(_(f"theme '{name}': not a name for your own theme", f"thème « {name} » : nom invalide"))
        else:
            problems += [_(f"theme '{name}': ", f"thème « {name} » : ") + p for p in check_theme(theme)[1]]
    hist = data.get("history")
    if hist is not None and not (isinstance(hist, dict) and all(isinstance(hist.get(k, {}), dict) for k in HISTORY_KEYS)):
        problems.append(_("history: not a usage history", "historique : pas un historique d'usage"))
    if problems:
        raise ValueError(_(f"{path} cannot be restored:", f"{path} ne peut pas être restauré :")
                         + "".join("\n  ✗ " + p for p in problems))
    return data


def _current_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def restore_plan(data):
    """[(what, name, action)]: action is new, replace or same."""
    plan = []

    def comparable(cfg):
        c = pruned(normalize_config(copy.deepcopy(cfg)))
        c.pop("previous_statusline", None)
        return c
    if data.get("config") is not None:
        mine = comparable(load_config()) if os.path.exists(CONF_PATH) else None
        theirs = comparable(data["config"])
        plan.append(("config", "", "new" if mine is None else "same" if mine == theirs else "replace"))
    for group, path in (("presets", preset_path), ("themes", theme_path)):
        for name, value in sorted((data.get(group) or {}).items()):
            current = _current_json(path(name))
            plan.append((group[:-1], name, "new" if current is None else "same" if current == value else "replace"))
    if data.get("history"):
        h = read_history()
        plan.append(("history", "", "same" if merged_history(h, data["history"]) == h else "merge"))
    return plan


def _keep(path):
    if os.path.exists(path):
        shutil.copyfile(path, path + ".bak")


def merged_history(h, theirs):
    """The history with a backup's merged in: each day keeps the larger of the two amounts, so restoring the
    same backup twice counts nothing twice."""
    h = copy.deepcopy(h)
    for key in HISTORY_KEYS:
        part = theirs.get(key) or {}
        if key == "days":
            groups = [(h["days"], part)]
        else:
            groups = [(h[key].setdefault(name, {}), days) for name, days in part.items() if isinstance(days, dict)]
        for mine, days in groups:
            for day, value in days.items():
                try:
                    value = float(value)
                except (TypeError, ValueError):
                    continue
                if value > float(mine.get(day) or 0):
                    mine[day] = value
    return h


def merge_history(theirs):
    with locked(HISTORY + ".lock"):
        write_json(HISTORY, merged_history(read_history(), theirs))


def apply_backup(data, plan):
    for what, name, action in plan:
        if action == "same":
            continue
        if what == "config":
            current = load_config() if os.path.exists(CONF_PATH) else None
            new = normalize_config(copy.deepcopy(data["config"]))
            new.pop("previous_statusline", None)  # this machine's, not the backup's
            if current is not None:
                autosave(current)
                _keep(CONF_PATH)
                if current.get("previous_statusline"):
                    new["previous_statusline"] = current["previous_statusline"]
            write_json(CONF_PATH, pruned(new))
            sync_if_installed(new)
        elif what == "preset":
            _keep(preset_path(name))
            write_json(preset_path(name), data["presets"][name])
        elif what == "theme":
            _keep(theme_path(name))
            write_json(theme_path(name), data["themes"][name])
            _theme_cache.pop(theme_path(name), None)
        elif what == "history":
            merge_history(data["history"])


def cmd_backup(args):
    """ccbar backup [FILE] [--history] [--force]"""
    args = list(args)
    history, force = "--history" in args, "--force" in args
    rest = [a for a in args if a not in ("--history", "--force")]
    if len(rest) > 1:
        raise ValueError(_("usage: ccbar backup [FILE] [--history] [--force]",
                           "usage : ccbar backup [FICHIER] [--history] [--force]"))
    path = rest[0] if rest else f"ccbar-backup-{datetime.date.today().isoformat()}.json"
    data = make_backup(history)
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    if path == "-":
        sys.stdout.write(text)
        return
    path = os.path.expanduser(path)
    if os.path.exists(path) and not force:
        raise ValueError(_(f"{path} already exists: add --force to replace it", f"{path} existe déjà : ajoute --force pour le remplacer"))
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    parts = [_("config", "config")] if data["config"] else []
    parts.append(_(f"{len(data['presets'])} presets", f"{len(data['presets'])} presets"))
    parts.append(_(f"{len(data['themes'])} themes", f"{len(data['themes'])} thèmes"))
    if history:
        parts.append(_(f"usage of {len(data['history']['days'])} days", f"usage de {len(data['history']['days'])} jours"))
    print("✓ " + ", ".join(parts) + f" → {path}")
    print("  " + _(f"on the other machine: ccbar restore {os.path.basename(path)}",
                   f"sur l'autre machine : ccbar restore {os.path.basename(path)}"))


def cmd_restore(args):
    """ccbar restore FILE [--yes] [--allow-commands]"""
    args = list(args)
    yes, allow = "--yes" in args or "-y" in args, "--allow-commands" in args
    rest = [a for a in args if a not in ("--yes", "-y", "--allow-commands")]
    if len(rest) != 1:
        raise ValueError(_("usage: ccbar restore FILE [--yes] [--allow-commands]",
                           "usage : ccbar restore FICHIER [--yes] [--allow-commands]"))
    data = read_backup(rest[0])
    plan = restore_plan(data)
    labels = {"new": _("new", "nouveau"), "replace": _("replaces yours (kept as .bak)", "remplace le tien (gardé en .bak)"),
              "same": _("already the same", "déjà identique"), "merge": _("merged with yours", "fusionné avec le tien")}
    print(_(f"Backup of ccbar {data.get('version', '?')}, {data.get('created', '?')}:",
            f"Sauvegarde de ccbar {data.get('version', '?')}, {data.get('created', '?')} :"))
    for what, name, action in plan:
        label = labels[action]
        if what == "config" and action == "replace":
            label = _("replaces yours (kept as .bak; your layout as the autosave preset unless it is one already)",
                      "remplace la tienne (gardée en .bak ; ta disposition dans le preset autosave si ce n'est pas déjà un preset)")
        if what == "history":
            label += f" ({len((data['history'].get('days') or {}))} " + _("days", "jours") + ")"
        print(f"  {what:<8} {name:<16} {label}")
    changes = [p for p in plan if p[2] != "same"]
    if not changes:
        print(_("Nothing to change.", "Rien à changer."))
        return
    layouts = ([data["config"]] if data.get("config") is not None else []) + list((data.get("presets") or {}).values())
    commands = sorted({c for layout in layouts for c in layout_commands(layout)})
    if commands:
        print("⚠ " + _("these layouts run shell commands at every render:", "ces dispositions exécutent des commandes shell à chaque rendu :"))
        for c in commands:
            print(f"    $ {c}")
    if not yes:
        if not sys.stdin.isatty():
            raise ValueError(_("add --yes to restore it", "ajoute --yes pour la restaurer"))
        if input(_("Restore? [y/N] ", "Restaurer ? [o/N] ")).strip().lower() not in ("y", "yes", "o", "oui"):
            raise ValueError(_("cancelled", "annulé"))
    elif commands and not allow and not sys.stdin.isatty():
        raise ValueError(_("add --allow-commands if you trust these commands",
                           "ajoute --allow-commands si tu fais confiance à ces commandes"))
    apply_backup(data, changes)
    print("✓ " + _(f"restored: {len(changes)} changes", f"restauré : {len(changes)} changements"))


def cmd_gallery():
    for name, description in fetch_gallery():
        print(f"  \033[1m{name:<14}\033[0m {description}")
    print("\033[2m  " + _("ccbar preview gallery/NAME -s to look · ccbar load gallery/NAME to use",
                           "ccbar preview gallery/NOM -s pour voir · ccbar load gallery/NOM pour l'utiliser"))
    print(f"  https://github.com/{REPO}/tree/main/presets\033[0m")
    try:
        themes = fetch_gallery(url=GALLERY_THEMES)
    except ValueError:
        themes = []
    if themes:
        print("\n" + _("Themes", "Thèmes"))
        for name, description in themes:
            print(f"  \033[1m{name:<14}\033[0m {description}")
        print("\033[2m  " + _("ccbar theme add gallery/NAME to install one", "ccbar theme add gallery/NOM pour en installer un"))
        print(f"  https://github.com/{REPO}/tree/main/presets/themes\033[0m")


def is_git_checkout(path):
    return os.path.exists(os.path.join(os.path.dirname(path), ".git"))


DAY = 86400


def latest_release(timeout=10):
    """The version of ccbar's latest release, from GitHub."""
    data = json.loads(http_get(f"https://api.github.com/repos/{REPO}/releases/latest", limit=500_000, timeout=timeout))
    version = str(data.get("tag_name") or "").lstrip("v") if isinstance(data, dict) else ""
    if not re.fullmatch(r"\d+\.\d+(\.\d+)?", version):
        raise ValueError(_("no version in the latest release", "pas de version dans la dernière release"))
    return version


def update_available(now):
    """The newer version the last check found, or None. When that check is a day old (or never ran), another
    runs in the background: a render never waits for the network. A failed check waits a day too."""
    try:
        with open(UPDATE_CHECK, encoding="utf-8") as f:
            state = json.load(f)
        if not isinstance(state, dict):
            state = {}
    except (OSError, ValueError):
        state = {}
    checked = state.get("checked")
    if not isinstance(checked, (int, float)) or not 0 <= now - checked < DAY:
        try:
            write_json(UPDATE_CHECK, dict(state, checked=now))  # first, so that the next renders do not start one
            check_in_background()
        except OSError:
            pass
    latest = state.get("latest")
    if isinstance(latest, str) and parse_version(latest) > parse_version(__version__):
        return latest
    return None


def check_in_background():
    kw = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if WINDOWS:
        kw["creationflags"] = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    else:
        kw["start_new_session"] = True
    subprocess.Popen([sys.executable, SELF, "check-update"], **kw)


def cmd_check_update(_args):
    """The update element's check: writes what it found for the next renders."""
    try:
        latest = latest_release()
    except ValueError:
        return
    write_json(UPDATE_CHECK, {"checked": time.time(), "latest": latest})


def cmd_update(args):
    check, force, ref = "--check" in args, "--force" in args, None
    for i, a in enumerate(args):
        if a.startswith("--ref="):
            ref = a.split("=", 1)[1]
        elif a == "--ref" and i + 1 < len(args):
            ref = args[i + 1]
    manager = managed_by()
    if manager and not force:
        raise ValueError(_(f"this ccbar was installed with {manager}: update it with {UPGRADE[manager]}",
                           f"ce ccbar a été installé avec {manager} : mets-le à jour avec {UPGRADE[manager]}"))
    if is_git_checkout(SELF) and not force:
        raise ValueError(_(f"{os.path.dirname(SELF)} is a git checkout: update it with git pull",
                           f"{os.path.dirname(SELF)} est un dépôt git : mets-le à jour avec git pull"))
    src = fetch_source(ref or "main")
    m = re.search(r'^__version__ = "([^"]+)"', src, re.M)
    if not m:
        raise ValueError(_("the downloaded file is not ccbar", "le fichier téléchargé n'est pas ccbar"))
    try:
        compile(src, "ccbar.py", "exec")
    except SyntaxError as e:
        raise ValueError(_(f"the downloaded file does not compile: {e}", f"le fichier téléchargé ne compile pas : {e}"))
    new, old = m.group(1), __version__
    newer = parse_version(new) > parse_version(old)
    if not force and (new == old or (not ref and not newer)):
        print("✓ " + _(f"ccbar {old} is up to date", f"ccbar {old} est à jour"))
        return
    if check:
        print(_(f"update available: {old} → {new}   (ccbar update)", f"mise à jour disponible : {old} → {new}   (ccbar update)"))
        return
    tmp = f"{SELF}.download"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(src)
        os.chmod(tmp, os.stat(SELF).st_mode)
        os.replace(tmp, SELF)
    except OSError as e:
        raise ValueError(_(f"cannot write {SELF}: {e}", f"impossible d'écrire {SELF} : {e}"))
    print("✓ " + _(f"ccbar {old} → {new}", f"ccbar {old} → {new}"))
    print("  " + _("what's new:", "nouveautés :") + f" https://github.com/{REPO}/releases")
    refresh_command()


def move_to_launcher():
    """An install from before the launcher: Claude Code runs this ccbar.py itself, which Python compiles at every
    render. Point its command at the launcher, once. The copy that ran `ccbar update` was the old one, which could
    not do it. Package installs and commands that run some other script are left alone."""
    try:
        line = read_settings().get("statusLine")
        if managed_by() or not is_ours(line):
            return
        command = line["command"]
        words = shlex.split(command.replace("\\", "/") if WINDOWS else command)
        if any(w.endswith(".py") and same_file(w, SELF) for w in words) and launcher():
            sync_if_installed(load_config())
    except Exception:
        pass


def refresh_command():
    """After an update, the new copy writes Claude Code's command: it may run differently (a launcher…)."""
    try:
        if is_ours(read_settings().get("statusLine")):
            code = "import sys; sys.path.insert(0, sys.argv[1]); import ccbar; ccbar.sync_if_installed(ccbar.load_config())"
            subprocess.run([sys.executable, "-c", code, os.path.dirname(SELF)], capture_output=True, timeout=30)
    except Exception:
        pass


# --------------------------------------------------------------------------- shell completion
# The shells' scripts are small: at each Tab they ask `ccbar complete WORD...` (the words before the one being
# typed) and offer what it prints. FILES in its output means: file names too, which the shell completes itself.

FILES = "@files"
THEME_OPT = ["--theme"]
COMPLETE = {  # command: (its options, what its arguments are)
    "render": ([], None), "install": ([], None), "uninstall": ([], None), "presets": ([], None),
    "gallery": ([], None), "themes": ([], None), "doctor": ([], None), "modules": ([], None), "path": ([], None),
    "preview": (["-s", "--sample", "-w", "--watch"] + THEME_OPT, "layouts"),
    "load": (["--force", "--allow-commands"], "layouts"),
    "save": ([], "saved"), "delete": ([], "saved"), "export": ([], "files"),
    "share": (["--print"] + THEME_OPT, "presets"),
    "theme": (["--force"], "theme"), "project": ([], "project"),
    "trust": ([], "files"), "edit": ([], "files"),
    "usage": (["--projects", "--models", "--csv"], None),
    "backup": (["--history", "--force"], "files"), "restore": (["--yes", "--allow-commands"], "files"),
    "update": (["--check", "--ref", "--force"], None),
    "completion": ([], "shells"),
}


def completions(words):
    """What can come after `ccbar WORD...`: commands, options, names; FILES for file names."""
    if not words:
        return sorted(COMPLETE)
    cmd, rest = words[0], words[1:]
    if cmd not in COMPLETE:
        return []
    if rest and rest[-1] == "--theme":
        return all_themes()
    if rest and rest[-1] == "--ref":
        return []
    options, kind = COMPLETE[cmd]
    args = [w for w in rest if not w.startswith("-")]
    if kind == "theme":
        if not args:
            kind = "subcommands"
            names = ["new", "add", "use", "delete"]
        else:
            names = custom_themes() if args[0] == "delete" else ([FILES, "gallery/"] if args[0] == "add" else all_themes())
            if args[0] == "new" and len(args) > 2 or args[0] in ("use", "delete", "add") and len(args) > 1:
                names = []
        return options + names
    if kind == "project":
        return ["init"] if not args else ([n for n, _k in list_presets()] if args == ["init"] else [])
    if kind == "shells":
        return [] if args else ["bash", "zsh", "fish", "powershell"]
    if args and kind not in ("layouts",) or len(args) > 1:
        return options
    names = {"layouts": lambda: [n for n, _k in list_presets()] + ["gallery/", FILES],
             "presets": lambda: [n for n, _k in list_presets()],
             "saved": saved_presets, "files": lambda: [FILES]}.get(kind, list)()
    return options + names


def cmd_complete(args):
    try:
        print("\n".join(completions(list(args))))
    except Exception:  # a Tab never shows an error
        pass


COMPLETION_SCRIPTS = {
    "bash": r"""# ccbar completion for bash: ccbar completion bash > ~/.local/share/bash-completion/completions/ccbar
_ccbar() {
    local cur=${COMP_WORDS[COMP_CWORD]} items
    items=$(ccbar complete "${COMP_WORDS[@]:1:COMP_CWORD-1}" 2>/dev/null)
    local IFS=$'\n'  # only now: bash 3.2 joins the slice above into one word when IFS is changed
    COMPREPLY=($(compgen -W "${items//@files/}" -- "$cur"))
    if [[ $items == *@files* ]]; then
        COMPREPLY+=($(compgen -f -- "$cur"))
    fi
    [[ ${COMPREPLY[0]} == */ ]] && compopt -o nospace 2>/dev/null
    return 0
}
complete -o filenames -F _ccbar ccbar
""",
    "zsh": r"""#compdef ccbar
# ccbar completion for zsh: eval "$(ccbar completion zsh)" in ~/.zshrc (after compinit)
_ccbar() {
    local -a items
    items=("${(@f)$(ccbar complete "${(@)words[2,CURRENT-1]}" 2>/dev/null)}")
    if (( ${items[(I)@files]} )); then
        items=("${(@)items:#@files}")
        _files
    fi
    items=("${(@)items:#}")
    compadd -S '' -- ${(M)items:#*/}
    compadd -- ${items:#*/}
}
if [ "$funcstack[1]" = "_ccbar" ]; then
    _ccbar "$@"
else
    compdef _ccbar ccbar
fi
""",
    "fish": r"""# ccbar completion for fish: ccbar completion fish > ~/.config/fish/completions/ccbar.fish
function __ccbar_complete
    ccbar complete (commandline -opc)[2..-1] 2>/dev/null
end
complete -c ccbar -f -a '(__ccbar_complete | string match -v @files)'
complete -c ccbar -F -n '__ccbar_complete | string match -q @files'
""",
    "powershell": r"""# ccbar completion for PowerShell (5.1 and 7+): add this line to your $PROFILE
#   ccbar completion powershell | Out-String | Invoke-Expression
Register-ArgumentCompleter -Native -CommandName ccbar, ccbar.exe -ScriptBlock {
    param($wordToComplete, $commandAst, $cursorPosition)
    $words = @()  # the words before the one being typed, unquoted
    $elements = $commandAst.CommandElements
    for ($i = 1; $i -lt $elements.Count -and $elements[$i].Extent.EndOffset -lt $cursorPosition; $i++) {
        if ($elements[$i] -is [System.Management.Automation.Language.StringConstantExpressionAst]) {
            $words += $elements[$i].Value
        } else {
            $words += $elements[$i].Extent.Text
        }
    }
    $word = "$wordToComplete" -replace '^[''"]|[''"]$', ''
    $quote = { param($s) if ($s -match '[\s''"`$&|;,(){}<>@#]') { "'" + ($s -replace "'", "''") + "'" } else { $s } }
    $items = @(& ccbar complete @words 2>$null)
    foreach ($item in $items) {
        if ($item -and $item -ne '@files' -and $item.StartsWith($word, [StringComparison]::OrdinalIgnoreCase)) {
            # a container (gallery/) gets no space after it, so that the name can follow
            $type = if ($item.StartsWith('-')) { 'ParameterName' } elseif ($item.EndsWith('/')) { 'ProviderContainer' } else { 'ParameterValue' }
            [System.Management.Automation.CompletionResult]::new((& $quote $item), $item, $type, $item)
        }
    }
    if ($items -contains '@files') {
        $cut = $word.LastIndexOfAny([char[]]'/\') + 1
        $dir = $word.Substring(0, $cut)
        $leaf = $word.Substring($cut)
        $base = if ($dir) { $dir } else { '.' }
        Get-ChildItem -LiteralPath $base -Force:($leaf.StartsWith('.')) -ErrorAction SilentlyContinue |
            Where-Object { $_.Name.StartsWith($leaf, [StringComparison]::OrdinalIgnoreCase) } |
            ForEach-Object {
                $path = $dir + $_.Name
                $type = 'ProviderItem'
                if ($_.PSIsContainer) { $path += [IO.Path]::DirectorySeparatorChar; $type = 'ProviderContainer' }
                [System.Management.Automation.CompletionResult]::new((& $quote $path), $_.Name, $type, $path)
            }
    }
}
""",
}


def cmd_completion(args):
    shell = {"pwsh": "powershell"}.get(args[0], args[0]) if len(args) == 1 else None
    if shell not in COMPLETION_SCRIPTS:
        raise ValueError(_("usage: ccbar completion bash|zsh|fish|powershell",
                           "usage : ccbar completion bash|zsh|fish|powershell"))
    sys.stdout.write(COMPLETION_SCRIPTS[shell])


def cmd_modules():
    for key, m in MODULES.items():
        print(f"  \033[1m{key:<13}\033[0m {m['name']:<16} \033[2m{m['desc']}\033[0m")

# --------------------------------------------------------------------------- visual editor


TRANSLATED_CHOICES = ("join", "wrap", "title_pos", "char", "period", "metric", "scope")


def fmt_value(key, kind, value):
    if kind == "bool":
        return _("yes", "oui") if value else _("no", "non")
    if kind in ("text", "combo"):
        return f'"{value}"' if value else _("(empty)", "(vide)")
    if key == "hide" and not value:
        return _("never", "jamais")
    if kind == "num" and key in ("warn_at", "crit_at"):
        return _("off", "non") if not value else fmt_num(value)
    if kind == "num" and key.startswith("budget_"):
        return _("none", "aucun") if not value else "$" + fmt_num(value)
    if kind == "num":
        return _("always", "toujours") if not value else fmt_num(value)
    if key == "char" and value in RULE_CHARS:
        return f"{VALUE_LABELS.get(value, value)}  {RULE_CHARS[value] * 3}"
    if key in TRANSLATED_CHOICES:
        return VALUE_LABELS.get(value, str(value))
    return str(value)


def ordinal(n):
    """1st, 2nd, 3rd, 4th… (1er, 2e… in French)."""
    if LANG == "fr":
        return "1er" if n == 1 else f"{n}e"
    return f"{n}" + ("th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th"))


def fmt_amount(value, unit):
    """A threshold in the element's unit: $5, 50%, $3/h, 20 min."""
    try:
        n = fmt_num(value)
    except (TypeError, ValueError):  # a hand-edited config
        return str(value)
    if unit == "$":
        return "$" + n
    if unit == "$/h":
        return f"${n}/h"
    if unit == "%":
        return n + "%"
    return f"{n} {unit}" if unit else n


# The options in place (⏎ in the editor): short labels for the columns, and a sentence of help per option
OPT_SHORT = {
    "label": _("Prefix", "Préfixe"), "wrap": _("Frame", "Cadre"), "join": _("Join previous", "Lien au précédent"),
    "pad_left": _("Left margin", "Marge gauche"), "pad_right": _("Right margin", "Marge droite"),
    "hide": _("Hide if narrow", "Masquer si étroit"), "when": _("Show only if", "Seulement si"),
    "width": _("Width", "Largeur"), "forecast": _("Forecast", "Prévision"), "show_tokens": _("Tokens", "Tokens"),
    "points": _("Points", "Points"), "show_value": _("Current value", "Valeur actuelle"),
    "how": _("Show the command", "Montrer la commande"), "period_name": _("Period name", "Nom de la période"),
    "show_from": _("Show from", "Afficher dès"), "format": _("Date format", "Format de date"),
    "command": _("Command", "Commande"), "char": _("Pattern", "Motif"), "title": _("Title", "Titre"),
    "title_pos": _("Title position", "Position du titre"), "title_color": _("Title color", "Couleur du titre"),
    "symbol": _("Symbol", "Symbole"), "sync": _("Ahead / behind", "Avance / retard"),
    "warn_at": _("Yellow from", "Jaune dès"), "crit_at": _("Red from", "Rouge dès"),
}

OPT_HELP = {
    "color": _("The text's color; auto follows the level: green, then yellow, then red.",
               "La couleur du texte ; auto suit le niveau : vert, puis jaune, puis rouge."),
    "bg": _("A background behind the element; none keeps the terminal's.",
            "Un fond derrière l'élément ; aucun garde celui du terminal."),
    "style": _("Normal, bold or dim text.", "Texte normal, gras ou atténué."),
    "wrap": _("Brackets around the element: [ ] ( ) ⟨ ⟩…", "Des crochets autour de l'élément : [ ] ( ) ⟨ ⟩…"),
    "label": _("A text shown before the value, like 5h before a quota.",
               "Un texte affiché avant la valeur, comme 5h avant un quota."),
    "join": _("What links it to the element before: the separator, a space or nothing.",
              "Ce qui le lie à l'élément d'avant : le séparateur, une espace ou rien."),
    "pad_left": _("Spaces added on its left.", "Espaces ajoutées à sa gauche."),
    "pad_right": _("Spaces added on its right.", "Espaces ajoutées à sa droite."),
    "hide": _("When the line is too narrow, the highest numbers go first; never keeps it.",
              "Quand la ligne est trop étroite, les plus grands numéros partent d'abord ; jamais le garde."),
    "when": _("Show it only when this holds: branch=main, model=*opus*, !agent… Empty: always.",
              "Ne l'afficher que si c'est vrai : branch=main, model=*opus*, !agent… Vide : toujours."),
    "width": _("Its width in characters; 0: no bar (a rule: the whole line).",
               "Sa largeur en caractères ; 0 : pas de barre (un trait : toute la ligne)."),
    "bar": _("The look of the bar.", "L'allure de la barre."),
    "pct": _("Show the percentage.", "Afficher le pourcentage."),
    "show_tokens": _("Show the tokens used, out of the window's size.", "Afficher les tokens utilisés, sur la taille de la fenêtre."),
    "reset": _("Show when the window resets.", "Afficher l'heure de remise à zéro."),
    "remaining": _("Show the time left until the reset.", "Afficher le temps restant avant la remise à zéro."),
    "forecast": _("Where it will be at the end, at the current pace.", "Où il en sera à la fin, au rythme actuel."),
    "period": _("Which days it adds up.", "Quels jours il additionne."),
    "scope": _("All the sessions, or only this project's or this model's.",
               "Toutes les sessions, ou seulement celles de ce projet ou de ce modèle."),
    "metric": _("What the sparkline follows.", "Ce que suit le mini-graphe."),
    "points": _("How many points the sparkline keeps, one character each.",
                "Combien de points garde le mini-graphe, un caractère chacun."),
    "show_name": _("Show what it follows before the sparkline.", "Afficher ce qu'il suit avant le mini-graphe."),
    "show_value": _("Show the current value after the sparkline.", "Afficher la valeur actuelle après le mini-graphe."),
    "how": _("Add the command that updates: ccbar update.", "Ajouter la commande qui met à jour : ccbar update."),
    "period_name": _("Show the period's name before the amount.", "Afficher le nom de la période avant le montant."),
    "changes": _("Show the number of changed files ●.", "Afficher le nombre de fichiers modifiés ●."),
    "sync": _("Show the commits ahead ↑ and behind ↓ the remote.", "Afficher les commits d'avance ↑ et de retard ↓."),
    "stash": _("Show the stashes ⚑.", "Afficher les stashs ⚑."),
    "full": _("The whole path instead of the folder's name.", "Le chemin entier au lieu du nom du dossier."),
    "format": _("A strftime format like %H:%M or %a %d; empty picks one.",
                "Un format strftime comme %H:%M ou %a %d ; vide en choisit un."),
    "text": _("The text it shows.", "Le texte qu'il affiche."),
    "command": _("A shell command; it gets the session's JSON on stdin, its first line shows.",
                 "Une commande shell ; elle reçoit le JSON de la session sur stdin, sa première ligne s'affiche."),
    "char": _("The pattern the rule repeats.", "Le motif que le trait répète."),
    "title": _("A title inside the rule; empty: none.", "Un titre dans le trait ; vide : aucun."),
    "title_pos": _("Where the title sits in the rule.", "Où le titre se place dans le trait."),
    "title_color": _("The title's color.", "La couleur du titre."),
    "symbol": _("←→ picks one, ⏎ types any.", "←→ en choisit un, ⏎ en tape un."),
    "count": _("How many times the symbol repeats.", "Combien de fois le symbole se répète."),
    "spaces": _("A space on each side of it.", "Une espace de chaque côté."),
}
SWATCHES = ("default", "claude", "red", "green", "yellow", "blue", "magenta", "cyan")


def wrap_words(words, width):
    """Words put on lines of at most `width` columns, a space between them, a word too long cut: `words` is a
    text (cut between words) or a list of pieces."""
    if isinstance(words, str):
        words = words.split()
    lines = []
    for word in words:
        if lines and text_width(lines[-1]) + 1 + text_width(word) <= width:
            lines[-1] += " " + word
        else:
            lines.append(clip(word, width))
    return lines


def option_groups(item):
    """The element's options as the options panel groups them: [(title, [keys])], empty groups left out."""
    mod = MODULES[item["type"]]
    text = _("Text", "Texte")
    groups = [(_("Appearance", "Apparence"), ["color", "bg", "style", "wrap"]), (text, ["label"]),
              (mod["name"], list(mod["opts"])),
              (_("Spacing", "Espacement"), ["pad_left", "pad_right", "join"]),
              (_("Visibility", "Visibilité"), ["hide", "when"])]
    if mod["name"] == text:  # the Text element: its text goes with its prefix
        groups[1] = (text, mod["opts"] + ["label"])
        del groups[2]
    return [(title, keys) for title, keys in groups if keys]


def item_fields(item):
    """{key: (label, kind, choices)} of an element's options, thresholds labeled with their unit."""
    mod = MODULES[item["type"]]
    unit = METRICS.get(item["type"], (None, ""))[1]
    zero = {"show_from": _("always", "toujours"),
            "warn_at": _("global", "global") if unit == "%" else _("never", "jamais")}
    zero["crit_at"] = zero["warn_at"]
    out = {}
    for f in COMMON + mod["opts"]:
        label, kind, choices = OPTS[f][0], OPTS[f][1], mod["choices"].get(f, OPTS[f][2])
        if f in zero:
            label = f"{label.split(' (')[0]} ({unit}, 0 = {zero[f]})"
        out[f] = (label, kind, choices)
    return out


def short_label(key):
    return OPT_SHORT.get(key) or OPTS[key][0].split(" (")[0]


def option_help(item, key):
    """A sentence on an option of the element, with its own values where they say more."""
    unit = METRICS.get(item.get("type"), (None, ""))[1]
    name = item_name(item)
    name = name[0].lower() + name[1:] if name[1:2].islower() else name  # "the cost", not "the PR"
    if key in ("warn_at", "crit_at"):
        w, c = item.get("warn_at") or 0, item.get("crit_at") or 0
        first = ""
        if w and c:
            first = _(f"From {fmt_amount(w, unit)} the {name} turns yellow, from {fmt_amount(c, unit)} red. ",
                      f"Dès {fmt_amount(w, unit)} : {name} en jaune, dès {fmt_amount(c, unit)} en rouge. ")
        elif w or c:
            first = _(f"From {fmt_amount(w or c, unit)} the {name} turns {'yellow' if w else 'red'}. ",
                      f"Dès {fmt_amount(w or c, unit)} : {name} en {'jaune' if w else 'rouge'}. ")
        off = _("0 uses the global thresholds.", "0 garde les seuils globaux.") if unit == "%" else \
            _("0 turns that step off.", "0 désactive ce palier.")
        return first + off
    if key == "show_from":
        return _(f"Hidden until the value reaches this ({unit}); 0 shows it always.",
                 f"Masqué tant que la valeur n'atteint pas ce seuil ({unit}) ; 0 l'affiche toujours.")
    return OPT_HELP.get(key) or OPTS[key][0]


class Editor:
    # The views, the tabs of the header: (name, label, method, key). A view is a method that runs until the view
    # closes, with its own loop (self.draw(), then what it shows over it, then a key). open_view() sets self.view
    # to its name meanwhile, so the header highlights its tab and draw() can tell what is on screen. Inside a view,
    # self.view_switch(k) handles tab / shift-tab and the other views' keys: it returns True when the view must
    # return, with self.next_view telling open_view() which view comes next (None: back to Layout). To make a
    # view a screen of its own instead of a dialog over the layout, give it a method that draws it: draw_header()
    # and draw_footer() frame any screen, and self.context picks the footer's keys (FOOTER).
    VIEWS = (
        ("layout", _("Layout", "Disposition"), None, None),
        ("themes", _("Themes", "Thèmes"), "themes", "t"),
        ("presets", _("Presets", "Presets"), "presets", "o"),
        ("usage", _("Usage", "Usage"), "usage", "$"),
        ("settings", _("Settings", "Réglages"), "settings", "g"),
    )
    VIEW_KEYS = {key: name for name, _label, _method, key in VIEWS if key}

    # The footer: the keys of what you are doing, per context (self.context), as (left, right) lists of
    # (key, label). Register a context with Editor.FOOTER["name"] = (keys, right), then draw with
    # `with self.in_context("name"):` around the loop of a dialog or view.
    ESC = _("esc", "échap")
    ALL_KEYS = ("?", _("all keys", "touches"))
    QUIT = ("q", _("quit", "quitter"))
    TAB = ("tab", _("views", "vues"))
    ESC_CLOSE = (ESC, _("close", "fermer"))
    TYPE = _("type", "tape")
    FOOTER = {
        "normal": ([("←→↑↓", _("select", "choisir")), ("⇧←→", _("move", "bouger")), ("⏎", _("options", "options")),
                    ("a", _("add", "ajouter")), ("d", _("delete", "suppr.")), ("u", _("undo", "annuler")),
                    ("s", _("save", "sauver")), TAB], [ALL_KEYS, QUIT]),
        "moving": ([("←→", _("along the line and across zones", "dans la ligne et entre zones")),
                    ("↑↓", _("to another line", "vers une autre ligne")), ("⏎", _("done", "terminé"))], []),
        "add": ([(TYPE, _("to search", "pour chercher")), ("↑↓", _("pick", "choisir")),
                 ("←→", _("category", "catégorie")), ("⏎", _("add here", "ajouter ici")),
                 (ESC, _("cancel", "annuler"))], []),
        "options": ([("↑↓", _("option", "option")), ("←→", _("change", "changer")),
                     ("⏎", _("type a value", "taper une valeur")), ("r", _("reset", "défaut")),
                     ("tab", _("next group", "groupe suivant")), (ESC, _("back to the line", "retour à la ligne"))],
                    [ALL_KEYS]),
        "settings": ([("↑↓", _("setting", "réglage")), ("←→", _("change", "changer")),
                      ("⏎", _("type a value", "taper une valeur")), ("r", _("reset", "défaut")),
                      ("tab", _("next group", "groupe suivant")), (ESC, _("back", "retour"))], [ALL_KEYS]),
        "presets": ([("↑↓", _("preview", "aperçu")), ("⏎", _("load", "charger")), ("s", _("keep", "garder")),
                     ("/", _("search", "chercher")), ("d", _("delete yours", "suppr. les tiens")),
                     (ESC, _("back", "retour"))], [TAB, ALL_KEYS]),
        "presets-gallery": ([("↑↓", _("preview", "aperçu")), ("⏎", _("load", "charger")), ("s", _("keep", "garder")),
                             ("/", _("search", "chercher")), (ESC, _("back", "retour"))], [TAB, ALL_KEYS]),
        "presets-save": ([("↑↓", _("preview", "aperçu")), ("⏎", _("save your layout as…", "sauver sous…")),
                          ("/", _("search", "chercher")), (ESC, _("back", "retour"))], [TAB, ALL_KEYS]),
        "presets-fetch": ([("↑↓", _("preview", "aperçu")), ("⏎", _("download the gallery", "télécharger la galerie")),
                           ("/", _("search", "chercher")), (ESC, _("back", "retour"))], [TAB, ALL_KEYS]),
        "presets-search": ([(TYPE, _("to filter", "pour filtrer")), ("↑↓", _("preview", "aperçu")),
                            ("⏎", _("load", "charger")), (ESC, _("clear · close", "effacer · fermer"))], [TAB]),
        "usage": ([("←→", _("days · projects · models", "jours · projets · modèles")), ("↑↓", _("pick a day", "choisir un jour")),
                   ("g", _("budgets", "budgets")), (ESC, _("back", "retour"))], [TAB, ALL_KEYS]),
        "usage-projects": ([("←→", _("days · projects · models", "jours · projets · modèles")),
                            ("↑↓", _("pick a project", "choisir un projet")), ("g", _("budgets", "budgets")),
                            (ESC, _("back", "retour"))], [TAB, ALL_KEYS]),
        "usage-models": ([("←→", _("days · projects · models", "jours · projets · modèles")),
                          ("↑↓", _("pick a model", "choisir un modèle")), ("g", _("budgets", "budgets")),
                          (ESC, _("back", "retour"))], [TAB, ALL_KEYS]),
        "themes": ([("↑↓", _("preview", "aperçu")), ("⏎", _("apply", "appliquer")), ("n", _("new from this", "nouveau depuis")),
                    ("e", _("edit", "modifier")), ("/", _("search", "chercher")),
                    (ESC, _("back", "retour"))], [TAB, ALL_KEYS]),
        "themes-yours": ([("↑↓", _("preview", "aperçu")), ("⏎", _("apply", "appliquer")),
                          ("e", _("edit", "modifier")), ("n", _("new from this", "nouveau depuis")),
                          ("/", _("search", "chercher")), ("d", _("delete", "supprimer")), (ESC, _("back", "retour"))],
                         [TAB, ALL_KEYS]),
        "themes-gallery": ([("↑↓", _("preview", "aperçu")), ("⏎", _("install and apply", "installer et appliquer")),
                            ("n", _("new from this", "nouveau depuis")), ("e", _("edit", "modifier")),
                            ("/", _("search", "chercher")), (ESC, _("back", "retour"))], [TAB, ALL_KEYS]),
        "theme-edit": ([("↑↓", _("color", "couleur")), ("←→", _("darker · lighter", "plus sombre · plus clair")),
                        ("⏎", _("type a hex", "taper un hex")), ("r", _("reset", "défaut")), ("s", _("save", "sauver")),
                        ("tab", _("next group", "groupe suivant")), (ESC, _("back", "retour"))], [ALL_KEYS]),
        "theme-unsaved": ([("s", _("save", "sauver")), ("d", _("discard", "abandonner")),
                           (ESC, _("keep editing", "continuer"))], []),
        "themes-fetch": ([("↑↓", _("preview", "aperçu")), ("⏎", _("download the gallery", "télécharger la galerie")),
                          ("/", _("search", "chercher")), (ESC, _("back", "retour"))], [TAB, ALL_KEYS]),
        "themes-search": ([(TYPE, _("to filter", "pour filtrer")), ("↑↓", _("preview", "aperçu")),
                           ("⏎", _("apply", "appliquer")), (ESC, _("clear · close", "effacer · fermer"))], [TAB]),
        "help": ([ESC_CLOSE], []),
        "help-scroll": ([("↑↓", _("scroll", "défiler")), ESC_CLOSE], []),
        "welcome-layout": ([("↑↓", _("look", "regarder")), ("⏎", _("choose", "choisir")),
                            (ESC, _("skip this step", "passer cette étape"))], [("q", _("skip all", "tout passer"))]),
        "welcome-colors": ([("↑↓", _("look", "regarder")), ("⏎", _("choose", "choisir")),
                            ("←", _("back to layouts", "retour aux dispositions")),
                            (ESC, _("skip this step", "passer cette étape"))], [("q", _("skip all", "tout passer"))]),
        "welcome-install": ([("↑↓", _("pick", "choisir")), ("⏎", _("choose", "valider")),
                             ("←", _("back to colors", "retour aux couleurs")),
                             (ESC, _("not now", "pas maintenant"))], [("q", _("skip all", "tout passer"))]),
        "prompt": ([("⏎", _("confirm", "valider")), (ESC, _("cancel", "annuler")), ("ctrl-u", _("clear", "effacer"))],
                   []),
        "confirm": ([(_("y", "o"), _("yes", "oui")), ("n", _("no", "non"))], []),
        "quit": ([("s", _("save and quit", "sauver et quitter")), ("q", _("quit without saving", "ne pas sauver")),
                  (ESC, _("cancel", "annuler"))], []),
    }
    # Which keys of a context's footer stay when they do not all fit (60 columns, or French), the most useful
    # first: the main action and the way back, then the keys of what the context is for. The keys not listed go
    # first, from the end. A context without an order keeps ⏎ and esc, then its right side. ? works without its hint.
    FOOTER_ORDER = {
        "normal": ("⏎", "a", "←→↑↓", "q", "?", "⇧←→", "d", "u", "s", "tab"),
        "add": ("⏎", ESC, TYPE, "↑↓", "←→"),
        "options": ("⏎", ESC, "←→", "↑↓", "?", "r", "tab"),
        "settings": ("⏎", ESC, "←→", "↑↓", "?", "r", "tab"),
        "presets": ("⏎", ESC, "↑↓", "s", "/", "?", "d", "tab"),
        "presets-gallery": ("⏎", ESC, "↑↓", "s", "/", "?", "tab"),
        "presets-save": ("⏎", ESC, "↑↓", "/", "?", "tab"),
        "presets-fetch": ("⏎", ESC, "↑↓", "/", "?", "tab"),
        "presets-search": (TYPE, "⏎", ESC, "↑↓", "tab"),
        "usage": ("←→", ESC, "↑↓", "g", "?", "tab"),
        "usage-projects": ("←→", ESC, "↑↓", "g", "?", "tab"),
        "usage-models": ("←→", ESC, "↑↓", "g", "?", "tab"),
        "themes": ("⏎", ESC, "↑↓", "n", "e", "/", "?", "tab"),
        "themes-yours": ("⏎", ESC, "↑↓", "e", "n", "d", "/", "?", "tab"),
        "themes-gallery": ("⏎", ESC, "↑↓", "n", "e", "/", "?", "tab"),
        "theme-edit": ("⏎", ESC, "←→", "s", "↑↓", "r", "?", "tab"),
        "themes-fetch": ("⏎", ESC, "↑↓", "/", "?", "tab"),
        "themes-search": (TYPE, "⏎", ESC, "↑↓", "tab"),
        "welcome-layout": ("⏎", ESC, "↑↓", "q"),
        "welcome-colors": ("⏎", ESC, "↑↓", "q", "←"),
        "welcome-install": ("⏎", ESC, "↑↓", "q", "←"),
    }
    TIPS = (
        _("drag an element with the mouse to move it; double-click opens its options.",
          "glisse un élément à la souris pour le déplacer ; un double-clic ouvre ses options."),
        _("y duplicates an element: show its bar on one copy and its reset time on the other.",
          "y duplique un élément : sa barre sur une copie, son heure de reset sur l'autre."),
        _("w previews the line at Claude Code's width, and lists what it hides.",
          "w montre la ligne à la largeur de Claude Code, et liste ce qu'elle masque."),
        _("p shows your last real Claude Code session instead of the sample.",
          "p montre ta dernière vraie session Claude Code au lieu de l'exemple."),
        _("t tries the themes on your layout; ⏎ keeps one, u undoes it.",
          "t essaie les thèmes sur ta disposition ; ⏎ en garde un, u l'annule."),
    )
    # The ? screen: columns of (group, [(key, what it does)])
    KEY_LIST = (
        ((_("Select & move", "Choisir et bouger"), [
            ("←→↑↓", _("select an element", "choisir un élément")), ("hjkl", _("the same", "pareil")),
            (_("⇧+arrows", "⇧+flèches"), _("move it", "le déplacer")), ("m", _("move mode", "mode déplacement")),
            (_("click", "clic"), _("select", "choisir")), (_("drag", "glisser"), _("move with the mouse", "déplacer à la souris")),
            (_("double-click", "double-clic"), _("its options", "ses options")),
            (_("wheel", "molette"), _("line to line", "de ligne en ligne"))]),
         (_("In the views", "Dans les vues"), [("n", _("Themes: new from it", "Thèmes : nouveau depuis")),
                                               ("e", _("Themes: edit colors", "Thèmes : modif. couleurs")),
                                               ("d", _("Themes: delete yours", "Thèmes : suppr. les tiens")),
                                               ("g", _("Usage: budgets", "Usage : budgets")),
                                               (_("Home End", "Début Fin"), _("first, last row", "1re, dernière ligne"))])),
        ((_("Edit", "Modifier"), [
            ("a", _("add an element", "ajouter un élément")), ("y", _("duplicate", "dupliquer")),
            ("d", _("delete", "supprimer")), ("⏎", _("options", "options")), ("c", _("color", "couleur")),
            ("b", _("background", "fond")), ("u", _("undo", "annuler")), ("U", _("redo", "rétablir"))]),
         (_("Lines", "Lignes"), [("n", _("new line below", "nouvelle ligne dessous")),
                                 ("D", _("delete the line", "supprimer la ligne"))]),
         (_("Preview", "Aperçu"), [("p", _("real session / sample", "vraie session / exemple")),
                                   ("w", _("width", "largeur")),
                                   ("v", _("raw, as Claude Code shows it", "brut, comme Claude Code"))])),
        ((_("Views", "Vues"), [
            ("tab", _("next view", "vue suivante")), ("⇧tab", _("previous view", "vue précédente")),
            ("o", _("presets", "presets")), ("t", _("themes", "thèmes")), ("$", _("usage", "usage")),
            ("g", _("settings", "réglages")), ("/", _("search a list", "chercher dans une liste")),
            ("?", _("this list", "cette liste"))]),
         (_("Layout", "Disposition"), [
            ("s", _("save", "sauver")), ("S", _("save as a preset", "sauver comme preset")),
            ("i", _("show it in Claude Code", "l'afficher dans Claude Code")),
            ("R", _("back to the default", "revenir au défaut")), ("q", _("quit", "quitter"))])),
    )
    NEW_IN = (_("New in 2.2:", "Nouveau en 2.2 :"),
              _("e in Themes edits a theme's colors, live on your layout.",
                "e dans Thèmes modifie les couleurs d'un thème, en direct sur ta disposition."))
    GUTTER = 5

    def __init__(self, scr, path=None, welcome=False):
        import curses
        self.welcoming = welcome  # the first launch: pick a layout and a theme before the editor
        self.welcome_view = None  # during the first launch: what its screen shows (draw_welcome)
        self.c = curses
        self.scr = scr
        self.path = path  # a layout file (e.g. a project's .ccbar.json) instead of your config
        self.cfg = editable_config(path) if path else load_config()
        if not self.cfg["lines"]:
            self.cfg["lines"].append(make_line())
        self.saved = self.snapshot()
        self.sel = [0, None, None]  # [line, zone, index]
        self.fix_sel()
        self.history = []
        self.future = []  # what u undid, for U, as long as nothing changed since
        self.redo_from = None
        self.drag = None  # the element under the mouse button, while it is held
        self.canvas_w = 0
        self.moving = False
        self.clean = False
        self.real = os.path.exists(LAST_INPUT)
        self.msg = ""
        self.pairs = {}
        self.rowpos = []
        self.sel_row = 0
        self.ctop = 0
        self.overlay_top = 2
        self.dialog = False  # a dialog covers the selection panel
        self.adding = False  # the add dialog is open: the canvas shows a caret, not the selection
        self.previewing = False  # the canvas shows a preset, not the layout being edited
        self.own = None  # while a view previews another layout or theme (previewing): yours, for the header
        self.te = None  # while the Themes view edits a theme's colors (e): their state
        self.preview_width = None  # None: the editor's width; else render like Claude Code at that width
        self._preset_cache = (None, (None, False))
        self.mouse = None  # (x, y, kind) of the last mouse event
        self.pending = None  # a key to hand out before reading the terminal
        self.hits = []  # canvas areas as drawn: (y, x0, x1, (line, zone, index))
        self.view = "layout"  # the view on screen (VIEWS), its tab highlighted
        self.next_view = None  # set by view_switch(): the view to open when the current one returns
        self.context = "normal"  # which keys the footer shows (FOOTER)
        self.tabs = []  # the header's tabs as drawn: (x0, x1, view name)
        self.inspector = (0, 0)  # rows [top, bottom) between the canvas and the footer, all columns
        self.layer = None  # what a view draws over the screen at the end of draw(), so prompts keep it
        self.page = None  # a view drawn instead of the canvas and the inspector (usage): page(h, w)
        self.settings_focus = None  # the setting the Settings view opens on (g in Usage: the budgets)
        self.editing = None  # the options in place (edit_item): the element, its groups, the focused option
        self.opt_hits = []  # the options as drawn: (y, x0, x1, index, x of the value)
        self.layout_cols = 0  # the canvas's width, as its label says
        self._render_ms = (None, 0.0)  # (what was rendered, how long it took)
        self._installed = (None, False)  # (settings.json's stat, whether ccbar is its statusLine)
        self.tip = int(time.time() // 86400) % len(self.TIPS)  # one tip a day
        if os.environ.get("CCBAR_MOUSE", "1") != "0":
            try:  # the wheel down is BUTTON5_PRESSED (0x200000 in ncurses 6; older Pythons lack the name)
                curses.mousemask(curses.BUTTON1_CLICKED | curses.BUTTON1_DOUBLE_CLICKED | curses.BUTTON1_PRESSED
                                 | curses.BUTTON1_RELEASED | curses.BUTTON4_PRESSED
                                 | getattr(curses, "BUTTON5_PRESSED", 0x200000))
                curses.mouseinterval(250)
            except curses.error:
                pass
        self.gallery = None  # None: not downloaded yet; [(name, description)]; or an error message
        self.gallery_layouts = {}  # name -> layout or error message
        self.gallery_authors = {}  # name -> who made it
        self.theme_gallery = None  # the same for the themes: None, [(name, description, author)] or an error
        self.gallery_themes = {}  # name -> the theme's JSON (a dict) or an error message
        curses.curs_set(0)
        if curses.has_colors():
            curses.start_color()
            curses.use_default_colors()
        scr.keypad(True)

    # -- state
    def lines(self):
        return self.cfg["lines"]

    def snapshot(self, cfg=None):
        return json.dumps(pruned(self.cfg if cfg is None else cfg), sort_keys=True)

    def dirty(self, cfg=None):
        return self.snapshot(cfg) != self.saved

    def yours(self):
        """Your layout: the one being edited, also while a view previews another one on the canvas."""
        return self.own if self.previewing and self.own is not None else self.cfg

    def checkpoint(self):
        self.history.append((copy.deepcopy(self.cfg), list(self.sel)))
        del self.history[:-100]

    def undo(self):
        now = self.snapshot()
        while self.history and json.dumps(pruned(self.history[-1][0]), sort_keys=True) == now:
            self.history.pop()  # a step that changed nothing (options opened and closed)
        if not self.history:
            self.msg = _("nothing to undo", "rien à annuler")
            return
        self.future.append((copy.deepcopy(self.cfg), list(self.sel)))
        self.cfg, self.sel = self.history.pop()
        self.redo_from = self.snapshot()
        self.fix_sel()
        self.msg = "↶ " + _("undone · U to redo", "annulé · U pour rétablir")

    def redo(self):
        if not self.future or self.snapshot() != self.redo_from:  # changed since: what was undone is gone
            self.future = []
            self.msg = _("nothing to redo", "rien à rétablir")
            return
        self.history.append((copy.deepcopy(self.cfg), list(self.sel)))
        self.cfg, self.sel = self.future.pop()
        self.redo_from = self.snapshot()
        self.fix_sel()
        self.msg = "↷ " + _("redone", "rétabli")

    def preset_status(self, cfg=None):
        cfg = self.cfg if cfg is None else cfg
        key = (self.snapshot(cfg), cfg.get("preset"))
        if self._preset_cache[0] != key:
            self._preset_cache = (key, preset_status(cfg))
        return self._preset_cache[1]

    def flat(self, li):
        line = self.lines()[li]
        return [(z, i) for z in ZONES for i in range(len(line[z]))]

    def fix_sel(self):
        if not self.lines():
            self.lines().append(make_line())
        li, zone, i = self.sel
        li = max(0, min(li, len(self.lines()) - 1))
        line = self.lines()[li]
        if zone not in ZONES or not line[zone] or i is None:
            items = self.flat(li)
            zone, i = items[0] if items else (None, None)
        else:
            i = max(0, min(i, len(line[zone]) - 1))
        self.sel = [li, zone, i]

    def sel_item(self):
        li, zone, i = self.sel
        return self.lines()[li][zone][i] if zone else None

    def data(self):
        if self.real:
            d, raw = load_last_input()
            if d is not None:
                return d, raw, False
        d = sample_data()
        return d, json.dumps(d), True

    # -- drawing
    def attr(self, color=None, style="", bg=None, theme=None):
        """A curses attribute: a color (and background) of the config's theme, or of `theme`."""
        c = self.c
        if theme is None and isinstance(getattr(self, "cfg", None), dict):
            theme = self.cfg.get("theme")

        def index(name):
            n = resolve_color(name, theme)
            if isinstance(n, tuple):
                return rgb_to_256(n) if c.COLORS >= 256 else rgb_to_8(n)
            if not isinstance(n, int):
                return -1
            return COLOR_FALLBACK.get(n, 7) if n >= c.COLORS else n

        a = 0
        key = (index(color), index(bg))
        if no_color():  # a background shows as reverse video, as in the status line
            key, a = (-1, -1), (c.A_REVERSE if key[1] != -1 else 0)
        if key != (-1, -1) and c.has_colors():
            if key not in self.pairs and len(self.pairs) + 1 < c.COLOR_PAIRS:
                c.init_pair(len(self.pairs) + 1, *key)
                self.pairs[key] = len(self.pairs) + 1
            if key in self.pairs:
                a |= c.color_pair(self.pairs[key])
        if style == "dim":
            a |= c.A_DIM
        elif style == "bold":
            a |= c.A_BOLD
        return a

    def put(self, y, x, s, a=0):
        """Everything the editor draws goes through here: in ASCII mode, each character gets its stand-in, as
        wide as it, so nothing moves."""
        h, w = self.scr.getmaxyx()
        if y < 0 or y >= h or x >= w or x < 0:
            return 0
        if not s.isascii() and ascii_mode(self.cfg):
            s = ascii_text(s)
        s = clip(s, w - x - (1 if y == h - 1 else 0))
        try:
            self.scr.addstr(y, x, s, a)
        except self.c.error:
            pass
        return text_width(s)

    def keys_text(self, s):
        """A text naming keys, as the editor shows it: in ASCII mode ⏎ is "Enter", since its one-character stand-in
        "<" reads as half of "<>" (←→). Wider than ⏎: measure the text after this."""
        return s.replace("⏎", "Enter") if "⏎" in s and ascii_mode(self.cfg) else s

    def put_segs(self, y, x, segs, extra=0, maxx=None):
        for text, color, style, _link, bg in segs:
            if maxx is not None:
                text = clip(text, max(0, maxx - x))
            x += self.put(y, x, text, self.attr(color, style, bg) | extra)
        return x

    def box(self, y, x, h, w, title):
        b = self.attr("claude")
        for i in range(h):
            self.put(y + i, x, " " * w)
        self.put(y, x, "╭" + "─" * (w - 2) + "╮", b)
        for i in range(1, h - 1):
            self.put(y + i, x, "│", b)
            self.put(y + i, x + w - 1, "│", b)
        self.put(y + h - 1, x, "╰" + "─" * (w - 2) + "╯", b)
        self.put(y, x + 2, f" {title} ", self.attr("claude", "bold"))

    def overlay_geom(self, want_h, want_w=80):
        """Place dialogs under the canvas so the live preview stays visible."""
        h, w = self.scr.getmaxyx()
        bw = min(want_w, w - 4)
        by = self.overlay_top
        if h - 3 - by < min(want_h, 8):
            by = 2
        bh = max(5, min(want_h, h - 3 - by))
        return by, (w - bw) // 2, bh, bw

    WIDTHS = (40, 60, 80, 100, 120)

    def width_steps(self):
        """None (editor width), Claude Code's last width when known, then fixed widths."""
        steps = [None]
        cols = load_last_columns()
        if cols:
            steps.append(("claude", output_width(self.cfg, cols)))
        return steps + [("fixed", w) for w in self.WIDTHS]

    def cycle_width(self):
        steps = self.width_steps()
        i = steps.index(self.preview_width) if self.preview_width in steps else 0
        self.preview_width = steps[(i + 1) % len(steps)]
        if self.preview_width is None:
            self.msg = _("preview at the editor's width", "aperçu à la largeur de l'éditeur")
        else:
            self.msg = _("preview at", "aperçu à") + " " + self.width_label() + " · " + _(
                "elements are shrunk and hidden as in Claude Code", "éléments réduits et masqués comme dans Claude Code")

    def width_label(self):
        kind, w = self.preview_width
        cols = _(f"{w} columns", f"{w} colonnes")
        return _(f"Claude Code's width ({cols})", f"la largeur de Claude Code ({cols})") if kind == "claude" else cols

    def hidden_at_width(self, ctx, width):
        """[(line index, element name)] shown at full width but hidden at `width`."""
        out = []
        caps = layout_all(ctx, self.cfg, width)[1]
        for li, line in enumerate(self.lines()):
            def refs(w, shrink):
                return {p["ref"] for placed, _cut in layout_rows(ctx, self.cfg, line, w, shrink=shrink,
                                                                 caps=caps if shrink else None)
                        for p in placed if p["ref"]}
            gone = refs(1000, False) - refs(width, True)
            out += [(li, item_name(line[z][i])) for z, i in sorted(gone, key=lambda r: (ZONES.index(r[0]), r[1]))]
        return out

    @contextlib.contextmanager
    def in_context(self, name):
        """The footer shows the keys of `name` (FOOTER) until the block ends."""
        before, self.context = self.context, name
        try:
            yield
        finally:
            self.context = before

    def installed(self):
        """Whether Claude Code runs ccbar as its status line; settings.json is read again when it changes."""
        try:
            st = os.stat(SETTINGS)
            stamp = (st.st_mtime_ns, st.st_size)
        except OSError:
            return False
        if self._installed[0] != stamp:
            try:
                ours = is_ours(read_settings().get("statusLine"))
            except (OSError, ValueError, AttributeError):
                ours = False
            self._installed = (stamp, ours)
        return self._installed[1]

    def header_state(self, sample, short=False):
        """The right of the header, [(text, attr)] by importance: the preset (or layout file), unsaved changes,
        the preview's data, whether Claude Code shows it. Short: without the preset's "(modified)". While a view
        previews a preset or a theme, the preset and unsaved changes are your layout's, not the previewed one's."""
        parts = []
        cfg = self.yours()
        name, modified = self.preset_status(cfg)
        if self.path:
            parts.append(("◆ " + clip(os.path.basename(self.path), 30), self.attr("claude")))
        elif name:
            parts.append((f"◆ {name}" + (_(" (modified)", " (modifié)") if modified and not short else ""),
                          self.attr("claude")))
        if self.dirty(cfg):
            parts.append(("● " + _("unsaved", "non sauvé"), self.attr("yellow")))
        data = "◉ " + (_("sample", "exemple") if sample else _("real", "réel"))
        if self.clean:
            data += _(" · raw", " · brut")
        if self.preview_width:
            data += f" · {self.preview_width[1]} cols"
        parts.append((data, self.attr(None, "dim")))
        if self.installed():
            parts.append(("✓ " + _("installed", "installé"), self.attr("green")))
        else:
            parts.append(("✗ " + _("not installed", "pas installé"), self.attr(None, "dim")))
        return parts

    def draw_header(self, w, sample):
        """✻ ccbar, the tabs (the view's highlighted), then the state on the right, as much of it as fits."""
        tabs_w = sum(text_width(label) + 3 for _n, label, _m, _k in self.VIEWS)
        logo = "✻ ccbar" if 5 + text_width("✻ ccbar") + tabs_w <= w else "✻"  # all the tabs first (French is longer)
        x = 1 + self.put(0, 1, logo, self.attr("claude", "bold")) + (3 if len(logo) > 1 else 2)
        self.tabs = []
        for name, label, _method, _key in self.VIEWS:
            a = self.attr("claude", "bold") | self.c.A_REVERSE if name == self.view else self.attr(None, "dim")
            width = self.put(0, x, f" {label} ", a)
            self.tabs.append((x, x + width, name))
            x += width + 1
        def width(parts):
            return sum(text_width(t) + 2 for t, _a in parts) - 2
        parts = self.header_state(sample)
        if width(parts) > w - 1 - (x + 2):
            parts = self.header_state(sample, short=True)
        while parts and width(parts) > w - 1 - (x + 2):
            parts.pop()  # the least important first
        xr = w - 1 - width(parts)
        for text, a in parts:
            xr += self.put(0, xr, text, a) + 2
        self.put(1, 0, "─" * w, self.attr(None, "dim"))

    def footer_keys(self):
        """(keys, right keys, which stay first: FOOTER_ORDER) of the footer, for the context."""
        context = "moving" if self.context == "normal" and self.moving else self.context
        return self.FOOTER.get(context, ([], [])) + (self.FOOTER_ORDER.get(context),)

    def draw_keys(self, y, w, keys, right, order=None):
        """A line of keys: each key in the accent color, then what it does; `right` against the right edge. Keys
        that do not fit are left out, the least useful first: the last of `order` (keys), and before them the
        keys it does not list, from the end. Without an order: ⏎ and esc stay, then the right side."""
        def width(pairs):
            return sum(text_width(k) + 1 + text_width(label) for k, label in pairs) + 3 * max(0, len(pairs) - 1)
        if order is None:
            order = ("⏎", self.ESC) + tuple(k for k, _l in right)
        rank = {k: i for i, k in enumerate(order)}
        # (shown key, label, on the right, how useful: the lower the more); ⏎ is "Enter" in ASCII mode
        pairs = [(self.keys_text(k), label, side, rank.get(k, len(order) + i))
                 for i, (k, label, side) in enumerate([(k, label, False) for k, label in keys]
                                                      + [(k, label, True) for k, label in right])]

        def fits():
            left, rest = [p[:2] for p in pairs if not p[2]], [p[:2] for p in pairs if p[2]]
            return 1 + width(left) + (3 + width(rest) if rest else 0) <= w - 2  # not the last column of the last row
        while pairs and not fits():
            pairs.remove(max(pairs, key=lambda p: p[3]))
        keys, right = [p[:2] for p in pairs if not p[2]], [p[:2] for p in pairs if p[2]]
        for x, pairs in ((1, keys), (w - 1 - width(right), right)):
            for k, label in pairs:
                x += self.put(y, x, k, self.attr("claude", "bold"))
                x += 1 + self.put(y, x + 1, label, self.attr(None, "dim")) + 3

    def draw_footer(self, h, w):
        """The message line (a tip when there is nothing to say), a rule, the keys of the context."""
        if self.moving and self.context == "normal":
            item = self.sel_item()
            name = MODULES.get(item.get("type"), {}).get("name", item.get("type")) if item else ""
            self.put(h - 3, 1, fit(_("MOVING ", "DÉPLACEMENT ") + name, w - 2), self.attr("claude", "bold"))
        elif self.msg:
            self.put(h - 3, 1, fit(self.keys_text(self.msg), w - 2), self.attr("claude", "bold"))
        elif self.context == "normal":
            self.put(h - 3, 1, fit(_("Tip: ", "Astuce : ") + self.keys_text(self.TIPS[self.tip]), w - 2),
                     self.attr(None, "dim"))
        self.put(h - 2, 0, "─" * w, self.attr(None, "dim"))
        self.draw_keys(h - 1, w, *self.footer_keys())

    def draw(self):
        if self.welcome_view and "rows" in self.welcome_view:
            return self.draw_welcome()
        s = self.scr
        s.erase()
        h, w = s.getmaxyx()
        if h < 16 or w < 60:
            self.put(0, 0, _("Terminal too small for ccbar (min 60×16)", "Terminal trop petit pour ccbar (min 60×16)"))
            s.refresh()
            return
        G = self.GUTTER
        cw = w - G - 2
        self.canvas_w = cw
        dim = self.attr(None, "dim")
        d, raw, sample = self.data()
        ctx = Ctx(d, self.cfg, raw, sample)
        self.draw_header(w, sample)
        if self.page:  # a view of its own: no canvas, no inspector
            self.hits = []
            self.page(h, w)
            self.draw_footer(h, w)
            if self.layer:
                self.layer()
            s.refresh()
            return

        # zone ruler: the selection's zone in the accent color
        active = self.sel[1] if not (self.clean or self.previewing) else None
        for zone, x, label in (("left", G, "◂ " + _("left", "gauche")), ("center", G + cw // 2 - 3, _("center", "centre")),
                               ("right", G + cw - 8, _("right", "droite") + " ▸")):
            self.put(2, x, label, self.attr("claude", "bold") if zone == active else dim)

        # canvas: one row per piece of line (line breaks split lines)
        li_sel, sel_ref = self.sel[0], (self.sel[1], self.sel[2])
        # at a preview width the canvas renders as Claude Code would: no placeholders, shrinking and hiding
        faithful = self.clean or bool(self.preview_width)
        lw = self.preview_width[1] if self.preview_width else cw
        rows = []  # (li, k, placed)
        try:
            caps = layout_all(ctx, self.cfg, lw)[1] if faithful else None
        except Exception:
            caps = None
        for li, line in enumerate(self.lines()):
            try:
                laid = layout_rows(ctx, self.cfg, line, lw, placeholders=not faithful, shrink=faithful, caps=caps)
            except Exception as e:
                laid = [([{"x": 0, "segs": [seg(f"error: {e}", "red")], "ref": None, "ph": False}], False)]
            for k, (placed, cut) in enumerate(laid):
                if placed or (cut if faithful else k == 0):
                    rows.append((li, k, placed))
        self.rowpos = [(li, [(p["ref"], p["x"] + segs_width(p["segs"]) // 2) for p in placed if p["ref"]])
                       for li, _k, placed in rows]
        self.sel_row = next((r for r, (li, refs) in enumerate(self.rowpos)
                             if li == li_sel and any(ref == sel_ref for ref, _x in refs)),
                            next((r for r, (li, _refs) in enumerate(self.rowpos) if li == li_sel), 0))
        max_rows = max(3, h - 3 - 9)
        if self.sel_row < self.ctop:
            self.ctop = self.sel_row
        if self.sel_row >= self.ctop + max_rows:
            self.ctop = self.sel_row - max_rows + 1
        self.ctop = max(0, min(self.ctop, max(0, len(rows) - max_rows)))
        y = 3
        self.hits = []
        edge = min(lw, cw)
        for r in range(self.ctop, min(len(rows), self.ctop + max_rows)):
            li, k, placed = rows[r]
            self.hits.append((y, 0, G, (li, None, None)))
            self.hits += [(y, G + p["x"], G + p["x"] + segs_width(p["segs"]), (li, *p["ref"]))
                          for p in placed if p["ref"]]
            on_line = li == li_sel and not self.clean and not self.previewing
            if k == 0:
                self.put(y, 0, f"{li + 1:>3}", self.attr("claude", "bold") if on_line else dim)
            else:
                self.put(y, 2, "↳", self.attr("claude") if on_line else dim)
            if r == self.sel_row and not self.clean and not self.previewing:
                self.put(y, 3, "▸", self.attr("claude", "bold"))
            if not placed and not self.clean:
                self.put(y, G, _("(empty line · a to add an element)", "(ligne vide · a pour y ajouter un élément)"), dim)
            for p in placed:
                selected = on_line and p["ref"] == sel_ref and not self.adding  # adding: a caret instead
                extra = self.c.A_REVERSE if selected else 0
                if selected and no_color():  # an element with a background is in reverse video already
                    extra |= self.c.A_UNDERLINE
                if selected and self.moving:
                    extra |= self.c.A_BOLD
                self.put_segs(y, G + p["x"], p["segs"], extra, G + edge)
            self.put(y, G + edge + 1, "┊" if lw <= cw else "›", dim)
            y += 1

        # under the canvas: the rows not shown, and its width against its right edge
        label = _(f"{lw} cols", f"{lw} col.")
        self.put(y, G + edge - text_width(label), label, dim)
        if len(rows) > max_rows:
            self.put(y, G, clip(_(f"… {len(rows)} rows (↑↓ to scroll)", f"… {len(rows)} rangées (↑↓ pour défiler)"),
                                max(0, edge - text_width(label) - 2)), dim)
        y += 1

        hidden = self.hidden_at_width(ctx, lw) if self.preview_width else []
        if self.preview_width:
            note = _(f"at {lw} columns, hidden: ", f"à {lw} colonnes, masqués : ") + (
                ", ".join(f"{name} ({_('line', 'ligne')} {li + 1})" for li, name in hidden) if hidden
                else _("nothing", "rien"))
            if lw > cw:
                note += _(" · wider than the editor: the end is cut here", " · plus large que l'éditeur : la fin est coupée ici")
            self.put(y, G, clip(note, w - G - 1), self.attr("claude"))
            y += 1

        self.overlay_top = y
        self.inspector = (y, h - 3)
        self.layout_cols = lw
        self.draw_inspector(ctx, y, h - 3)
        self.draw_footer(h, w)
        if self.layer:  # a view drawn over this screen (presets)
            self.layer()
        s.refresh()

    def draw_inspector(self, ctx, top, bottom):
        """The area between the canvas and the footer, rows [top, bottom): the selected element (its place, its
        description, its main options) and, when there is room, the line's outline and the layout's summary; or
        the element's options while they are open (draw_options)."""
        h, w = self.scr.getmaxyx()
        if self.editing:
            return self.draw_options(top, bottom)
        if self.dialog:  # a dialog covers the area
            self.put(top, 0, "─" * w, self.attr(None, "dim"))
            return
        dim = self.attr(None, "dim")
        rw = max(34, min(40, w - 70))  # the outline and the summary, when the options keep 64 columns
        right = w - rw - 2 >= 64 and bottom - top >= 5
        rx = w - rw
        split = rx - 2 if right else w
        item = self.sel_item()
        li, zone, i = self.sel
        if item:
            mod = MODULES.get(item.get("type"))
            n = len(self.lines()[li][zone])
            self.section(top, 0, split, item_name(item),
                         _(f"· line {li + 1} · {VALUE_LABELS[zone]} zone · {ordinal(i + 1)} of {n}",
                           f"· ligne {li + 1} · zone {VALUE_LABELS[zone]} · {ordinal(i + 1)} sur {n}"))
            x = 4
            if self.preview_width and not any(ref == (zone, i) for _li, refs in self.rowpos if _li == li
                                              for ref, _x in refs):
                x += 2 + self.put(top + 1, x, _("(not shown at this width)", "(pas affiché à cette largeur)"),
                                  self.attr("yellow"))
            self.put(top + 1, x, clip(mod["desc"] if mod else _("unknown element", "élément inconnu"),
                                      max(0, split - x - 2)), dim)
            if mod:
                self.draw_quick_options(item, top + 3, bottom, split)
        else:
            self.section(top, 0, split, _(f"Line {li + 1}", f"Ligne {li + 1}"), _("· empty", "· vide"))
            self.put(top + 1, 4, clip(_("Empty line · a adds an element · D deletes the line",
                                        "Ligne vide · a y ajoute un élément · D supprime la ligne"), split - 6), dim)
        if right:
            self.draw_outline(ctx, top, bottom, rx, w)

    def section(self, y, x0, x1, title, extra=""):
        """A section's title row from x0 to x1: ── Title extra ─────"""
        rule = self.attr(None, "dim")
        x = x0 + self.put(y, x0, "── ", rule)
        x += self.put(y, x, clip(title, max(0, x1 - x - 1)), self.attr(None, "bold"))
        if extra and x1 - x > 4:
            x += 1 + self.put(y, x + 1, fit(extra, x1 - x - 3), rule)
        if x1 - x > 1:
            self.put(y, x + 1, "─" * (x1 - x - 1), rule)

    def value_text(self, key, kind, value, unit=""):
        """An option's value as the inspector and the options panel write it."""
        if key in COLOR_KEYS and value in (None, "default"):
            return _("none", "aucun") if key == "bg" else _("default", "défaut")
        if kind in ("text", "combo") and not value:
            return _("always", "toujours") if key == "when" else _("none", "aucun")
        if key == "when":
            return str(value)
        if kind == "num" and key in ("warn_at", "crit_at", "show_from"):
            if not value:
                return _("always", "toujours") if key == "show_from" else \
                    _("global", "global") if unit == "%" else _("off", "non")
            return fmt_amount(value, unit)
        return fmt_value(key, kind, value)

    def value_segs(self, key, kind, value, unit="", choices=None, focus=False, room=0):
        """[(text, attr)] of a value: colors in their color, thresholds in theirs, defaults dimmed; a short list
        of choices (style) written out, the current one marked. Focused: in the accent color, reversed."""
        dim, rev = self.attr(None, "dim"), self.c.A_REVERSE
        text = self.value_text(key, kind, value, unit)
        if kind == "choice" and key not in COLOR_KEYS and choices and len(choices) <= 3 and room and \
                sum(text_width(self.value_text(key, kind, c, unit)) + 2 for c in choices) <= room:
            out = []
            for c in choices:
                shown = self.value_text(key, kind, c, unit)
                if c == value:
                    out.append((f" {shown} " if focus else shown, self.attr("claude", "bold") | rev if focus
                                else self.attr(None, "bold") | self.c.A_UNDERLINE))
                else:
                    out.append((f" {shown} " if focus else shown, dim))
                out.append(("  " if not focus else "", 0))
            return out[:-1]
        if focus:
            return [(f" {text} ", self.attr("claude", "bold") | rev)]
        if key in COLOR_KEYS and key != "bg" and value == "auto":
            return [("auto  ", 0), ("green", self.attr("green")), (" → ", dim), ("red", self.attr("red"))]
        if key == "bg" and value not in (None, "default"):
            return [(f" {text} ", self.attr(None, "", value))]
        if key in COLOR_KEYS:
            return [(text, self.attr(value) if value not in (None, "default") else dim)]
        if key == "style":
            return [(text, self.attr(None, value))]
        if key in ("warn_at", "crit_at") and value:
            return [(text, self.attr("yellow" if key == "warn_at" else "red"))]
        placeholder = (kind in ("text", "combo") and not value) or (key in ("hide", "show_from", "warn_at", "crit_at")
                                                                    and not value) or (kind == "bool" and not value) \
            or (key == "wrap" and value in (None, "none"))
        return [(text, dim if placeholder else 0)]

    def put_option(self, y, x, lw, maxx, label, segs, focus=False):
        """An option's row: its label in a column lw wide, then its value up to maxx. The value's x."""
        if focus:
            self.put(y, x - 2, "❯", self.attr("claude", "bold"))
        self.put(y, x, clip(label, max(0, min(lw - 1, maxx - x))), self.attr(None, "bold") if focus else
                 self.attr(None, "dim"))
        vx = x + lw + 1
        xx = vx - 1 if focus else vx  # a focused value is drawn as " value ": its text stays in the column
        for text, a in segs:
            if xx >= maxx:
                break
            xx += self.put(y, xx, clip(text, maxx - xx), a)
        return vx

    def draw_quick_options(self, item, top, bottom, split):
        """The element's main options in two columns, then the keys to change them, in rows [top, bottom)."""
        mod = MODULES[item["type"]]
        fields = item_fields(item)
        defaults = {**COMMON_DEFAULTS, **mod["defaults"]}
        unit = METRICS.get(item["type"], (None, ""))[1]

        def cell(key):
            label, kind, choices = fields[key]
            return short_label(key), self.value_segs(key, kind, item.get(key, defaults.get(key)), unit)

        margins = (_("Margins", "Marges"), [(f"{item.get('pad_left', 0)} · {item.get('pad_right', 0)}", 0)])
        left = [cell("color"), cell("bg"), cell("style"), cell("label"), margins]
        right = [cell(k) for k in mod["opts"]]
        tail = [cell("when"), cell("hide")]
        if len(right) + 2 > len(left):  # many own options: the visibility goes under the margins
            left += tail
        else:
            right += tail
        x2 = 4 + min(36, (split - 4) // 2 + 4)
        rows = max(len(left), len(right))
        if rows + 2 > bottom - top:  # short of room: no blank row after the description, then before the keys
            top -= 1
        gap = 1 if rows + 2 <= bottom - top else 0
        room = bottom - top - 1 - gap
        if room < 1:
            return
        if rows > room:  # what does not fit: ⏎ shows it
            more = sum(max(0, len(col) - (room - 1)) for col in (left, right))
            left, right = left[:room - 1], right[:room - 1]
            rows = room
            self.put(top + room - 1, 4, self.keys_text(_(f"… {more} more: ⏎", f"… {more} de plus : ⏎")),
                     self.attr(None, "dim"))
        for col, x, maxx in ((left, 4, x2 - 2), (right, x2, split - 1)):
            lw = min(max([text_width(label) for label, _s in col] + [8]) + 2, 18)
            for r, (label, segs) in enumerate(col):
                self.put_option(top + r, x, lw, maxx, label, segs)
        y = top + rows + gap
        x = 4
        for k, label in (("⏎", _("all options", "toutes les options")), ("c", _("color", "couleur")),
                         ("b", _("background", "fond"))):
            x += self.put(y, x, self.keys_text(k), self.attr("claude", "bold"))
            x += 1 + self.put(y, x + 1, label, self.attr(None, "dim")) + 4

    def render_ms(self, ctx):
        """How long rendering the layout takes, in ms: timed again when the layout or the data change."""
        key = (self.snapshot(), ctx.sample, ctx.raw)
        if self._render_ms[0] != key:
            # time.time(), not perf_counter(): at a frozen instant (tests, screenshots) the editor draws the same
            t0 = time.time()
            try:
                render_text(ctx.d, self.cfg, ctx.raw, ctx.sample)
            except Exception:
                pass
            self._render_ms = (key, (time.time() - t0) * 1000)
        return self._render_ms[1]

    def draw_outline(self, ctx, top, bottom, x0, w):
        """The right of the inspector: the selected line, zone by zone, and the layout in numbers."""
        dim = self.attr(None, "dim")
        li, zone, i = self.sel
        line = self.lines()[li]
        self.section(top, x0, w, _(f"Line {li + 1}", f"Ligne {li + 1}"))
        for r, z in enumerate(ZONES):
            y = top + 2 + r
            if y >= bottom:
                return
            self.put(y, x0 + 2, VALUE_LABELS[z], self.attr("claude", "bold") if z == zone else dim)
            x, maxx = x0 + 10, w - 1
            if not line[z]:
                self.put(y, x, "—", dim)
            names = [item_name(it) for it in line[z]]
            first = 0  # the selected element always shows: those before it go first when the zone is long
            while z == zone and first < i and text_width(" · ".join(names[first:i + 1])) + 2 > maxx - x:
                first += 1
            if first:
                x += self.put(y, x, "… ", dim)
            for j in range(first, len(names)):
                last = j == len(names) - 1
                if x + (3 if j > first else 0) + text_width(names[j]) > maxx - (0 if last else 2):
                    self.put(y, x, " …", dim)
                    break
                if j > first:
                    x += self.put(y, x, " · ", dim)
                x += self.put(y, x, names[j], self.attr(None, "bold") | self.c.A_UNDERLINE
                              if (z, j) == (zone, i) else 0)
        y = top + 6
        if y + 1 >= bottom:  # no room for the summary under its title
            return
        self.section(y, x0, w, _("Layout", "Disposition"))
        lines = self.lines()
        count = sum(len(ln[z]) for ln in lines for z in ZONES)
        cols = _(f"{self.layout_cols} cols", f"{self.layout_cols} col.")
        rows = [[(_(f"{len(lines)} lines · {count} elements · ", f"{len(lines)} lignes · {count} éléments · ") + cols,
                  dim)]]
        theme = self.cfg.get("theme") or "none"
        rows.append([(_("theme  ", "thème  "), dim),
                     (_("none (terminal colors)", "aucun (couleurs du terminal)") if theme == "none" else theme, 0)])
        ms = self.render_ms(ctx)
        rows.append([(_("render ", "rendu  "), dim),
                     ("< 1 ms" if ms < 1 else f"{ms:.0f} ms",
                      self.attr("green" if ms < 100 else "yellow" if ms < SLOW_RENDER * 1000 else "red"))])
        for r, segs in enumerate(rows):
            if y + 1 + r >= bottom:
                return
            x = x0 + 2
            for text, a in segs:
                x += self.put(y + 1 + r, x, clip(text, max(0, w - 1 - x)), a)

    def option_columns(self, groups, n):
        """The groups in order in n columns of about the same height: [[group index]]."""
        sizes = [1 + len(keys) for _t, keys in groups]
        target = (sum(sizes) + len(sizes) - 1) / n
        cols, height = [[]], -1
        for g, size in enumerate(sizes):
            if cols[-1] and height + 1 + size / 2 > target and len(cols) < n:
                cols.append([])
                height = -1
            cols[-1].append(g)
            height += 1 + size
        return cols

    def draw_options(self, top, bottom):
        """The element's options in place of the inspector, rows [top, bottom): the groups in columns (fewer on a
        narrow screen, scrolling when they do not fit), then the colors to pick from and what the focused option
        does. The message line says the focused value."""
        h, w = self.scr.getmaxyx()
        st = self.editing
        if st.get("settings"):
            return self.draw_settings(top, bottom)
        item, groups, fields = st["item"], st["groups"], st["fields"]
        dim = self.attr(None, "dim")
        unit = METRICS.get(item["type"], (None, ""))[1]
        self.opt_hits = []
        n = 3 if w >= 100 else 2 if w >= 66 else 1
        colw = (w - 2) // n
        cols = self.option_columns(groups, n)
        while len(cols) > 1 and not cols[-1]:
            cols.pop()
        # each column as rows: (group title, None) or (None, index of the option); a blank row between groups
        index, start = {}, 0
        for g, (_t, keys) in enumerate(groups):
            index[g] = start
            start += len(keys)
        layout = []
        for col in cols:
            rows = []
            for g in col:
                if rows:
                    rows.append((None, None))
                rows.append((groups[g][0], None))
                rows += [(None, index[g] + j) for j in range(len(groups[g][1]))]
            layout.append(rows)
        need = max(len(rows) for rows in layout)
        room = bottom - top - 1
        foot = 5  # a blank row, then the colors and the help, 4 rows; without room for it, the message line helps
        if room >= need + foot:
            area = need
        else:
            area, foot = room, 0
        # scroll so the focused option (and its group's title when it is the first) shows
        sel = st["sel"]
        frow = next(r for rows in layout for r, (_t, o) in enumerate(rows) if o == sel)
        first = frow > 0 and next(rows for rows in layout if (None, sel) in rows)[frow - 1][0] is not None
        off = st["off"]
        if frow - first < off:
            off = frow - first
        if frow >= off + area:
            off = frow - area + 1
        st["off"] = off = max(0, min(off, need - area))
        extra = _("· options · changes show above as you type", "· options · les changements s'affichent au-dessus")
        if need > area:
            extra += f"  {off + 1}-{min(need, off + area)}/{need}"
        self.section(top, 0, w, item_name(item), extra)
        for c, rows in enumerate(layout):
            x = 4 + c * colw
            maxx = min(w - 1, x + colw - 2)
            labels = [short_label(st["keys"][o]) for _t, o in rows if o is not None]
            lw = min(max([text_width(t) for t in labels] + [8]) + 2, max(8, (colw - 4) // 2 + 3))
            for r, (title, o) in enumerate(rows[off:off + area]):
                y = top + 1 + r
                if title is not None:
                    self.put(y, x, clip(title, maxx - x), self.attr("claude", "bold"))
                if o is None:
                    continue
                key = st["keys"][o]
                label, kind, choices = fields[key]
                value = item.get(key, st["defaults"].get(key))
                segs = self.value_segs(key, kind, value, unit, choices, focus=o == sel, room=maxx - x - lw - 1)
                vx = self.put_option(y, x, lw, maxx, short_label(key), segs, focus=o == sel)
                self.opt_hits.append((y, x - 2, maxx, o, vx))
        key = st["keys"][sel]
        label, kind, choices = fields[key]
        value = item.get(key, st["defaults"].get(key))
        help_text = self.keys_text(option_help(item, key))
        problem = ""
        if key == "when" and value:
            try:
                parse_when(value)
            except ValueError as e:
                problem = "✗ " + str(e)
        if foot:
            y = top + 1 + area + 1
            hx = 4
            if w >= 90:  # the colors on the left, the help on the right
                hx = 4 + min(50, w // 2 - 4)
                self.draw_swatches(y, 4, key, value)
            self.put(y, hx, clip(short_label(key), w - hx - 1), self.attr("claude", "bold"))
            lines = wrap_words(help_text, max(10, w - hx - 2))
            if problem:
                lines = lines[:1] + [problem]
            for r, text in enumerate(lines[:3]):
                self.put(y + 1 + r, hx, clip(text, w - hx - 1), self.attr("red") if text == problem else dim)
        if not self.msg:
            shown = self.value_text(key, kind, value, unit)
            where = _("the canvas shows it with the sample", "le canevas le montre avec l'exemple") if self.data()[2] \
                else _("the canvas shows it with your last session", "le canevas le montre avec ta dernière session")
            note = problem or _(f"{short_label(key)}: ", f"{short_label(key)} : ") + (f"{shown} · {where}" if foot
                                                                                        else help_text)
            self.put(h - 3, 1, fit(note, w - 2), self.attr("red") if problem else dim)

    def draw_swatches(self, y, x, key, value):
        """The colors to pick from, the focused color option's current one marked."""
        dim = self.attr(None, "dim")
        self.put(y, x, _("Color choices", "Couleurs"), dim)
        for j, name in enumerate(SWATCHES):
            yy, xx = y + 1 + j // 4, x + (j % 4) * 12
            self.put(yy, xx, "■", self.attr(name if name != "default" else None))
            on = key in COLOR_KEYS and value == name
            self.put(yy, xx + 2, name, self.attr("claude", "bold") | self.c.A_REVERSE if on else dim)
        more = len(COLOR_NAMES) - len(SWATCHES) - 1
        self.put(y + 3, x, _(f"auto  #hex  … {more} more with ←→", f"auto  #hex  … {more} de plus avec ←→"), dim)

    # -- input
    def key(self):
        if self.pending is not None:
            k, self.pending = self.pending, None
            return k
        try:
            k = self.scr.get_wch()
        except self.c.error:
            return None
        if k == "\x1b":
            return self.escape()
        if k == self.c.KEY_MOUSE:
            self.mouse = self.read_mouse()
            if self.mouse is None:
                return None
        return k

    # Keys as terminals send them, for when curses does not decode them: its terminfo entry for $TERM lists
    # another sequence (End is ESC [ F or ESC [ 4 ~ in many terminals, ESC O F in xterm's entry).
    ESCAPES = {"A": "KEY_UP", "B": "KEY_DOWN", "C": "KEY_RIGHT", "D": "KEY_LEFT", "H": "KEY_HOME", "F": "KEY_END",
               "1~": "KEY_HOME", "7~": "KEY_HOME", "4~": "KEY_END", "8~": "KEY_END", "3~": "KEY_DC",
               "5~": "KEY_PPAGE", "6~": "KEY_NPAGE"}

    def escape(self):
        """The key that starts with esc. curses hands a sequence it does not know as esc, then its characters, all
        already waiting; a lone esc has nothing behind it. So: esc, the key of a sequence (ESCAPES), or None for
        any other sequence, which no screen handles (read as esc, it closed the view or quit the editor)."""
        seq = ""
        self.scr.nodelay(True)
        try:
            while len(seq) < 16:
                try:
                    k = self.scr.get_wch()
                except self.c.error:
                    break
                if k == self.c.KEY_MOUSE:
                    self.mouse = self.read_mouse()
                if not isinstance(k, str) or not seq and k not in ("[", "O"):  # alt+key, or esc then a key: esc,
                    self.pending = k                                           # then that key
                    break
                seq += k
                if len(seq) > 1 and "@" <= k <= "~" and (seq[0] == "[" or len(seq) == 2):  # its last character
                    return getattr(self.c, self.ESCAPES.get(seq[1:], ""), None)
        finally:
            self.scr.nodelay(False)
        return None if seq else "\x1b"

    def read_mouse(self):
        """(x, y, kind) of a mouse event: kind is click, double, up or down (the wheel); None for others."""
        c = self.c
        try:
            _id, x, y, _z, b = c.getmouse()
        except c.error:
            return None
        if b & c.BUTTON4_PRESSED:
            kind = "up"
        elif b & getattr(c, "BUTTON5_PRESSED", 0x200000):
            kind = "down"
        elif b & c.BUTTON1_DOUBLE_CLICKED:
            kind = "double"
        elif b & c.BUTTON1_CLICKED:
            kind = "click"
        elif b & c.BUTTON1_PRESSED:  # held: maybe a drag, which ends with the release
            kind = "press"
        elif b & c.BUTTON1_RELEASED:
            kind = "release"
        else:
            return None
        return x, y, kind

    def mouse_in_list(self, k, sel, box, top, visible, off, count, value_x=None):
        """A mouse event in a list dialog, as (key, selection): the wheel moves, a click picks a row,
        a double-click is ⏎, a click on a value changes it, a click outside the box closes it."""
        if k != self.c.KEY_MOUSE or not self.mouse:
            return k, sel
        x, y, kind = self.mouse
        by, bx, bh, bw = box
        if kind in ("up", "down"):
            return (self.c.KEY_UP if kind == "up" else self.c.KEY_DOWN), sel
        if not (by <= y < by + bh and bx <= x < bx + bw):
            return "\x1b", sel
        row = off + y - top
        if not (0 <= y - top < visible and row < count):
            return None, sel
        if kind == "double":
            return "\n", row
        if value_x is not None and x >= value_x:
            return self.c.KEY_RIGHT, row
        return None, row

    def on_mouse(self):
        """The main screen: click an element to select it, double-click for its options, drag it to move it,
        wheel between lines."""
        x, y, kind = self.mouse
        if kind in ("up", "down"):
            self.nav("U" if kind == "up" else "D")
            return True
        if kind == "release":
            source, self.drag = self.drag, None
            if source:
                self.drop(source, x, y)
            return True
        tab = [name for x0, x1, name in self.tabs if y == 0 and x0 <= x < x1 and kind in ("click", "double")]
        if tab:
            self.open_view(tab[0])
            return True
        row = [h for h in self.hits if h[0] == y]
        if not row:
            return True
        exact = [h for h in row if h[1] <= x < h[2] and h[3][1] is not None]
        if exact:
            target = exact[0][3]
        else:  # the gutter or between elements: the closest element of that row, or the line
            elements = [h for h in row if h[3][1] is not None]
            target = min(elements, key=lambda h: min(abs(x - h[1]), abs(x - h[2] + 1)))[3] if elements and x >= self.GUTTER \
                else (elements[0][3] if elements else (row[0][3][0], None, None))
        self.sel = list(target)
        self.fix_sel()
        if kind == "press":
            exact_hit = bool(exact)
            self.drag = tuple(self.sel) if exact_hit and self.sel_item() else None
        if kind == "double" and self.sel_item():
            return self.handle("\n")
        return True

    def drop(self, source, x, y):
        """The element at `source`, dragged to (x, y): onto another element, it takes its place; onto the empty
        part of a line, it goes to the zone under the pointer (the end of the left and center zones, the start
        of the right one)."""
        row = [h for h in self.hits if h[0] == y]
        exact = [h[3] for h in row if h[1] <= x < h[2] and h[3][1] is not None]
        if exact:
            li, zone, i = exact[0]
            if (li, zone, i) == tuple(source):
                return
        elif row and x >= self.GUTTER:
            li = row[0][3][0]
            third = max(1, self.canvas_w) / 3
            zone = ZONES[min(2, int((x - self.GUTTER) // third))]
            i = None
        else:
            return
        sli, szone, si = source
        lines = self.lines()
        if not (sli < len(lines) and si < len(lines[sli][szone])):
            return
        self.checkpoint()
        item = lines[sli][szone].pop(si)
        dest = lines[li][zone]
        if i is None:
            i = 0 if zone == "right" else len(dest)
        i = min(i, len(dest))
        dest.insert(i, item)
        self.sel = [li, zone, i]
        self.fix_sel()
        name = MODULES.get(item.get("type"), {}).get("name", item.get("type"))
        self.msg = _(f"{name} moved · u to undo", f"{name} déplacé · u pour annuler")

    @staticmethod
    def is_enter(k):
        return k in ("\n", "\r") or k == 343  # KEY_ENTER

    @staticmethod
    def is_backspace(k):
        return k in ("\x7f", "\b") or k == 263  # KEY_BACKSPACE

    def prompt(self, label, initial=""):
        """A value typed on the message line; None for esc."""
        buf = list(str(initial))
        self.c.curs_set(1)
        try:
            with self.in_context("prompt"):
                while True:
                    self.draw()
                    h, w = self.scr.getmaxyx()
                    self.put(h - 3, 0, " " * w)
                    x = 1 + self.put(h - 3, 1, clip(label, w // 2), self.attr("claude", "bold"))
                    x += self.put(h - 3, x, "› ", self.attr("claude"))
                    x += self.put(h - 3, x, "".join(buf))
                    try:
                        self.scr.move(h - 3, min(x, w - 2))
                    except self.c.error:
                        pass
                    k = self.key()
                    if self.is_enter(k):
                        return "".join(buf)
                    if k == "\x1b":
                        return None
                    if self.is_backspace(k):
                        if buf:
                            buf.pop()
                    elif k == "\x15":  # ctrl-u
                        buf = []
                    elif isinstance(k, str) and k.isprintable():
                        buf.append(k)
        finally:
            self.c.curs_set(0)

    def confirm(self, question):
        self.msg = question + _(" (y/n)", " (o/n)")
        with self.in_context("confirm"):
            self.draw()
            k = self.key()
        self.msg = ""
        return k in ("y", "Y", "o", "O")

    # -- dialogs
    # -- the add dialog (a): in the inspector area, so the canvas stays in sight with a caret where it goes
    def insertion(self):
        """Where an added element goes, as (line, zone, index): right after the selected element; on an empty
        line, at the start of its left zone."""
        li, zone, i = self.sel
        return (li, "left", 0) if zone is None else (li, zone, i + 1)

    def insertion_text(self):
        li, zone, _i = self.sel
        where = VALUE_LABELS[zone or "left"]
        if zone is None:
            return _(f"it goes at the start of line {li + 1}, {where} zone",
                     f"il va au début de la ligne {li + 1}, zone {where}")
        name = item_name(self.sel_item())
        return _(f"it goes after {name} on line {li + 1}, {where} zone",
                 f"il va après {name} sur la ligne {li + 1}, zone {where}")

    @staticmethod
    def add_matches(query):
        """[(category index, element)] of every category, for the elements whose key, name or description has
        `query`."""
        q = query.strip().lower()
        return [(c, key) for c, (_name, keys) in enumerate(CATEGORIES) for key in keys
                if q in f"{key} {MODULES[key]['name']} {MODULES[key]['desc']}".lower()]

    def pick_module(self):
        self.dialog = self.adding = True
        try:
            with self.in_context("add"):
                return self._pick_module()
        finally:
            self.dialog = self.adding = False

    def _pick_module(self):
        """The element picked (⏎ or a double-click), or None (esc, or a click outside). Without a search, the list
        shows a category's elements; with one, the matches of every category, in category order."""
        item = self.sel_item()
        cat = next((c for c, (_n, keys) in enumerate(CATEGORIES) if item and item.get("type") in keys), 0)
        query, sel, off, keep = "", 0, 0, None
        d, raw, sample = self.data()
        ctx = Ctx(d, self.cfg, raw, sample)
        while True:
            shown = self.add_matches(query) if query else [(cat, key) for key in CATEGORIES[cat][1]]
            if keep:  # the element focused before a backspace, still there
                sel, keep = next((n for n, (_c, key) in enumerate(shown) if key == keep), 0), None
            sel = max(0, min(sel, len(shown) - 1))
            if shown:
                cat = shown[sel][0]
            self.draw()
            hits, off = self.draw_add(ctx, query, cat, shown, sel, off)
            self.scr.refresh()
            k = self.key()
            if k == self.c.KEY_MOUSE and self.mouse:
                x, y, kind = self.mouse
                k = None
                if kind in ("up", "down"):
                    k = self.c.KEY_UP if kind == "up" else self.c.KEY_DOWN
                elif kind in ("click", "double"):
                    hit = next((t for hy, x0, x1, t in hits if hy == y and x0 <= x < x1), None)
                    top, bottom = self.inspector
                    if hit is None and not top <= y < bottom:
                        return None  # outside the dialog
                    if hit and hit[0] == "key":
                        k = hit[1]
                    elif hit and hit[0] == "category":
                        if query:  # its first match
                            sel = next((n for n, (c, _k) in enumerate(shown) if c == hit[1]), sel)
                        else:
                            cat, sel = hit[1], 0
                    elif hit:
                        sel = hit[1]
                        if kind == "double":
                            return shown[sel][1]
            if k == "\x1b":
                return None
            if self.is_enter(k):
                if shown:
                    return shown[sel][1]
            elif k == self.c.KEY_UP:
                sel = max(0, sel - 1)
            elif k == self.c.KEY_DOWN:
                sel += 1
            elif k in (self.c.KEY_HOME, self.c.KEY_END):  # the first element, the last
                sel = 0 if k == self.c.KEY_HOME else max(0, len(shown) - 1)
            elif k in (self.c.KEY_LEFT, self.c.KEY_RIGHT):
                step = -1 if k == self.c.KEY_LEFT else 1
                if query:  # the first match of the previous or next category that has some
                    ahead = sorted({c for c, _k in shown if (c - cat) * step > 0}, key=lambda c: c * step)
                    if ahead:
                        sel = next(n for n, (c, _k) in enumerate(shown) if c == ahead[0])
                else:
                    cat, sel = (cat + step) % len(CATEGORIES), 0
            elif self.is_backspace(k):
                if query:  # more matches: the focused element stays focused (with no search, in its category)
                    query, sel, keep = query[:-1], 0, shown[sel][1] if shown else None
            elif isinstance(k, str) and k.isprintable():
                query, sel = query + k, 0

    def draw_add(self, ctx, query, cat, shown, sel, off):
        """The add dialog over the inspector area, the caret on the canvas and what it means on the message line.
        Returns ([(y, x0, x1, target)] for the mouse, the list's scroll); a target is ("category", index),
        ("element", index in `shown`) or ("key", a key)."""
        h, w = self.scr.getmaxyx()
        top, bottom = self.inspector
        if h < 16 or w < 60 or bottom - top < 3:
            return [], off
        dim, bold, accent = self.attr(None, "dim"), self.attr(None, "bold"), self.attr("claude", "bold")
        for y in range(top, bottom):
            self.put(y, 0, " " * w)
        self.draw_caret()
        self.put(h - 3, 0, " " * w)
        x = 1 + self.put(h - 3, 1, "▌", accent)
        self.put(h - 3, x + 1, fit(_(f"on line {self.sel[0] + 1} marks where it goes · ⇧←→ moves it after adding",
                                     f"sur la ligne {self.sel[0] + 1} marque où il va · ⇧←→ le déplace après l'ajout"),
                                   max(0, w - x - 3)), dim)

        # the title, then the search
        x = self.put(top, 0, "── ", dim)
        x += self.put(top, x, _("Add an element", "Ajouter un élément"), bold)
        x += 1 + self.put(top, x + 1, fit("· " + self.insertion_text(), max(0, w - x - 4)), dim)
        self.put(top, x + 1, "─" * max(0, w - x - 1), dim)
        x = 4 + self.put(top + 1, 4, _("Search ", "Chercher "), dim)
        x += self.put(top + 1, x, clip(query, max(1, w - x - 30)), bold)
        x += self.put(top + 1, x, "▏", self.attr("claude"))
        if not query:
            hint = _(f"type to search all {len(MODULES)} elements", f"tape pour chercher parmi les {len(MODULES)} éléments")
        elif shown:
            hint = _(f"{len(shown)} match" + ("es" if len(shown) > 1 else ""),
                     f"{len(shown)} résultat" + ("s" if len(shown) > 1 else ""))
        else:
            hint = _("no element matches", "aucun élément ne correspond")
        self.put(top + 1, x + 1, clip(hint, max(0, w - x - 2)), dim)

        y0 = top + 3 if bottom - top >= 9 else top + 2
        if y0 >= bottom:
            return [], off
        counts = [len(keys) for _n, keys in CATEGORIES] if not query else \
            [sum(1 for c, _k in shown if c == n) for n in range(len(CATEGORIES))]
        hits = []
        wide = w >= 100  # three columns; narrower, the category is a line above the list
        if wide:
            lx, ly, dx = 28, y0, 58
            for n, (name, _keys) in enumerate(CATEGORIES[:bottom - y0]):
                on, y = n == cat, y0 + n
                a = accent | self.c.A_REVERSE if on else (0 if query and counts[n] else dim)
                self.put(y, 4, f"{name:<18}", a)
                self.put(y, 23, f"{counts[n]:>2}", a if on else dim)
                hits.append((y, 4, 26, ("category", n)))
        else:
            # the details start after the longest category and its arrows (French names are longer)
            lx, ly = 2, y0 + 1
            dx = max(26, lx + 6 + max(text_width(f"{name} {len(keys)}") for name, keys in CATEGORIES))
            x = lx + self.put(y0, lx, "◂ ", dim)
            hits.append((y0, lx, x, ("key", self.c.KEY_LEFT)))
            x += self.put(y0, x, f"{CATEGORIES[cat][0]} {counts[cat]}", accent | self.c.A_REVERSE)
            self.put(y0, x, " ▸", dim)
            hits.append((y0, x, x + 2, ("key", self.c.KEY_RIGHT)))

        # the elements, scrolled to keep the focused one in sight
        visible, nw = bottom - ly, dx - lx - 4
        if visible > 0:
            if sel < off:
                off = sel
            if sel >= off + visible:
                off = sel - visible + 1
            off = max(0, min(off, max(0, len(shown) - visible)))
            for n, (_c, key) in enumerate(shown[off:off + visible]):
                y, on = ly + n, off + n == sel
                if on:
                    self.put(y, lx, "❯", accent)
                self.put(y, lx + 2, fit(MODULES[key]["name"], nw), bold if on else 0)
                hits.append((y, lx, lx + 2 + nw, ("element", off + n)))
            if off and sel != off:
                self.put(ly, lx, "↑", dim)
            if off + visible < len(shown) and sel != off + visible - 1:
                self.put(ly + visible - 1, lx, "↓", dim)
            if not shown:
                self.put(ly, lx + 2, clip(_("nothing here", "rien ici"), nw), dim)
        if shown:
            self.draw_add_details(ctx, shown[sel][1], dx, y0, bottom, w)
        return hits, off

    def draw_add_details(self, ctx, key, x0, top, bottom, w):
        """The focused element of the add dialog: its name, description, how it looks alone and on its line, its
        options and what it needs."""
        mod = MODULES[key]
        dim, width = self.attr(None, "dim"), w - x0 - 1
        if width < 10:
            return
        li = self.insertion()[0]
        labels = {"looks": _("Looks like", "Aperçu"), "line": _(f"On line {li + 1}", f"Ligne {li + 1}"),
                  "options": _("Options", "Options"), "needs": _("Needs", "Requiert")}
        lw = max(text_width(t) for t in labels.values()) + 2
        vx, vw = x0 + lw, width - lw

        def fit(text, n):
            return text if text_width(text) <= n else clip(text, max(0, n - 1)) + "…"

        desc = []  # the description on two lines at most
        for word in mod["desc"].split():
            if desc and text_width(desc[-1] + " " + word) <= width:
                desc[-1] += " " + word
            else:
                desc.append(word)
        if len(desc) > 2:
            desc = [desc[0], fit(" ".join(desc[1:]), width)]
        rows = [("name", None)] + [("desc", t) for t in desc] + [None, ("looks", None), ("line", None), None,
                                                                   ("options", None)]
        if key in NEEDS:
            rows.append(("needs", None))
        if len(rows) > bottom - top:
            rows = [r for r in rows if r]
        for y, row in zip(range(top, bottom), rows):
            if not row:
                continue
            kind, text = row
            if kind == "name":
                self.put(y, x0, fit(mod["name"], width), self.attr(None, "bold"))
            elif kind == "desc":
                self.put(y, x0, fit(text, width), dim)
            else:
                self.put(y, x0, labels[kind], dim)
            if kind == "looks":
                segs = render_item(ctx, {"type": key})
                if key == "newline":
                    self.put(y, vx, fit("↵ " + _("what follows goes to the next line",
                                                 "la suite passe à la ligne en dessous"), vw), self.attr("claude"))
                elif segs and segs_width(segs):
                    self.put_segs(y, vx, segs, 0, vx + vw)
                else:
                    self.put(y, vx, fit(_("(empty with this data)", "(vide avec ces données)"), vw), dim)
            elif kind == "line":
                for x, segs, new in self.add_preview(ctx, key, vw):
                    self.put_segs(y, vx + x, segs, self.c.A_REVERSE if new else 0, vx + vw)
            elif kind == "options":
                text = ""  # its own options first, then the main common ones, as many as fit
                for k in mod["opts"] + ["color", "style", "label", "when"]:
                    name = OPTS[k][0].split(" (")[0].lower()
                    if text_width(text + name) + 3 > vw:
                        break
                    text += (", " if text else "") + name
                self.put(y, vx, text + "…")
            elif kind == "needs":
                self.put(y, vx, fit(NEEDS[key], vw))

    def add_preview(self, ctx, key, width):
        """The zone the element goes to, with it in place: [(x, segs, whether it is the new element)] from x 0; cut
        on the left (…) when the new element would end past `width`, and on the right (…) when what follows it
        does, at whole elements both ways."""
        li, zone, i = self.insertion()
        line = copy.deepcopy(self.lines()[li])
        for z in ZONES:
            if z != zone:
                line[z] = []
        line[zone].insert(i, {"type": key})
        try:
            rows = layout_rows(ctx, self.cfg, line, width, placeholders=True)
        except Exception:
            return []
        placed = next((p for p, _cut in rows if any(q["ref"] == (zone, i) for q in p)), [])
        if not placed:
            return []
        x_min = min(p["x"] for p in placed)
        out = [(p["x"] - x_min, p["segs"], p["ref"] == (zone, i), p["ref"] is None) for p in placed]
        def end_of(o):
            return o[0] + segs_width(o[1])

        new = next(o for o in out if o[2])
        cut_right = max(map(end_of, out)) > width and any(o[0] > new[0] and not o[3] for o in out)
        room = width - 2 if cut_right else width  # with " …" after it when what follows is cut
        end = end_of(new)
        if end > room:  # start at the first element that leaves room for it, after a …
            need = end - room + 2
            shift = min([x for x, _s, _n, sep in out if not sep and x >= need] or [new[0]]) - 2
            out = [o for o in out if o[0] - shift >= 2]
            out = [(0, [seg("…", None, "dim")], False, True)] + [(x - shift, s, n, sep) for x, s, n, sep in out]
        if max(map(end_of, out)) > width:  # end after the last whole element that fits, with a …
            out = [o for o in out if end_of(o) <= width - 2 or o[2]]
            while out and out[-1][3] and not out[-1][2]:  # not on a separator
                out.pop()
            out.append((max(map(end_of, out), default=0) + 1, [seg("…", None, "dim")], False, True))
        return [(x, s, n) for x, s, n, _sep in out]

    def draw_caret(self):
        """▌ on the canvas where the element goes: right after the selected element; before an empty line."""
        li, zone, i = self.sel
        a = self.attr("claude", "bold")
        if zone is None:
            y = next((hy for hy, _x0, _x1, ref in self.hits if ref[0] == li), None)
            if y is not None:
                self.put(y, self.GUTTER - 1, "▌", a)
            return
        end = next(((hy, x1) for hy, _x0, x1, ref in self.hits if ref == (li, zone, i)), None)
        if end:
            self.put(end[0], min(end[1], self.GUTTER + self.canvas_w), "▌", a)

    # -- views (see VIEWS)
    def open_view(self, name):
        """Show a view until it closes; tab, shift-tab and the views' keys inside it go on to another one."""
        methods = {n: m for n, _label, m, _key in self.VIEWS}
        while name in methods and methods[name]:
            self.view, self.next_view = name, None
            try:
                getattr(self, methods[name])()
            finally:
                self.view = "layout"
            name = self.next_view
        self.next_view = None

    def next_view_name(self, step):
        """The view after (step 1) or before (step -1) the one on screen, as tab and shift-tab go."""
        names = [n for n, _label, _m, _key in self.VIEWS]
        return names[(names.index(self.view) + step) % len(names)]

    def btab(self):
        """Shift-tab's key code (353 where curses lacks the name)."""
        return getattr(self.c, "KEY_BTAB", 353)

    def view_switch(self, k):
        """In a view: tab / shift-tab, or another view's key, ask for that view (self.next_view; None for
        Layout); the view's own key closes it. True when the view must return."""
        if k == "\t" or k == self.btab():
            self.next_view = self.next_view_name(1 if k == "\t" else -1)
        elif k in self.VIEW_KEYS:
            self.next_view = None if self.VIEW_KEYS[k] == self.view else self.VIEW_KEYS[k]
        else:
            return False
        return True

    # -- the settings view (g): like an element's options, in place, under the canvas
    SETTING_GROUPS = (
        (_("Look", "Apparence"), ["theme", "separator", "separator_color", "separator_style", "ascii"]),
        (_("Thresholds", "Seuils"), ["warn", "crit"]),
        (_("Size", "Taille"), ["width", "padding", "refresh"]),
        (_("Budgets", "Budgets"), ["budget_day", "budget_week", "budget_month"]),
        (_("Alerts", "Alertes"), ["alerts", "alert_at"]),
    )
    SETTING_COLUMNS = {3: [[0, 1], [2, 3], [4]], 2: [[0, 1], [2, 3, 4]], 1: [[0, 1, 2, 3, 4]]}  # groups per column
    SETTING_LABELS = {
        "theme": _("Theme", "Thème"), "separator": _("Separator", "Séparateur"),
        "separator_color": _("Separator color", "Couleur sép."), "separator_style": _("Separator style", "Style sép."),
        "ascii": _("ASCII only", "ASCII seul"), "warn": _("Yellow from", "Jaune dès"), "crit": _("Red from", "Rouge dès"),
        "width": _("Total width", "Largeur totale"), "padding": _("Padding", "Marge"),
        "refresh": _("Auto refresh", "Rafraîchir"), "budget_day": _("Day", "Jour"), "budget_week": _("Week", "Semaine"),
        "budget_month": _("Month", "Mois"), "alerts": _("Desktop alerts", "Alertes bureau"),
        "alert_at": _("Alert at", "Alerte à"),
    }
    SETTING_HELP = {  # a sentence on each setting; a line break starts a new row
        "theme": _("Gives the named colors its own shades; hex colors stay as they are. t shows each theme on your "
                   "layout before you pick one.",
                   "Donne ses teintes aux couleurs nommées ; les couleurs hex restent telles quelles. t montre chaque "
                   "thème sur ta disposition avant de choisir."),
        "separator": _("Goes between the elements linked by the separator (an element's Link option). ⏎ types your own.",
                       "Se place entre les éléments liés par le séparateur (l'option Lien d'un élément). ⏎ pour taper "
                       "le tien."),
        "separator_color": _("The separator's color; default is the terminal's text color.",
                             "La couleur du séparateur ; défaut est celle du texte du terminal."),
        "separator_style": _("Normal, dim or bold: dim keeps the separators in the background.",
                             "Normal, atténué ou gras : atténué laisse les séparateurs en retrait."),
        "ascii": _("Draws everything with ASCII stand-ins of the same width, for terminals and fonts without Unicode.",
                   "Dessine tout avec des équivalents ASCII de même largeur, pour les terminaux et polices sans Unicode."),
        "warn": _("Percentages (context, quotas, budgets) turn yellow from here. An element can have its own threshold.",
                  "Les pourcentages (contexte, quotas, budgets) passent en jaune dès ce seuil. Un élément peut avoir le "
                  "sien."),
        "crit": _("Percentages turn red from here. An element can have its own threshold.",
                  "Les pourcentages passent en rouge dès ce seuil. Un élément peut avoir le sien."),
        "width": _("The width the status line fills, in columns; auto follows Claude Code's width.",
                   "La largeur que remplit la status line, en colonnes ; auto suit la largeur de Claude Code."),
        "padding": _("Blank columns Claude Code adds on the left of the status line; ccbar leaves room for them.",
                     "Les colonnes vides que Claude Code ajoute à gauche de la status line ; ccbar leur laisse la place."),
        "refresh": _("Claude Code draws the status line again every so many seconds, so times and quotas stay current; "
                     "off draws it only as the session changes.",
                     "Claude Code redessine la status line toutes les tant de secondes, pour que les heures et les quotas "
                     "restent à jour ; non la redessine seulement quand la session change."),
        "budget_day": _("The spent element and the Usage view compare today's cost with it; 0 means no budget.\n"
                        "Alerts, when on, also warn you once a budget is passed.",
                        "L'élément dépensé et la vue Usage y comparent le coût du jour ; 0 veut dire aucun budget.\n"
                        "Les alertes, si elles sont activées, préviennent aussi quand un budget est dépassé."),
        "budget_week": _("The same for the week, from Monday (the last 7 days use it too); 0 means no budget.",
                         "Pareil pour la semaine, depuis lundi (les 7 derniers jours aussi) ; 0 veut dire aucun budget."),
        "budget_month": _("The same for the calendar month; 0 means no budget.",
                          "Pareil pour le mois civil ; 0 veut dire aucun budget."),
        "alerts": _("A desktop notification when a quota reaches the alert level or a budget is passed, once per "
                    "window, whatever the number of sessions.",
                    "Une notification de bureau quand un quota atteint le seuil d'alerte ou qu'un budget est dépassé, "
                    "une fois par fenêtre, quel que soit le nombre de sessions."),
        "alert_at": _("The quota percentage that sends an alert, when the alerts are on.",
                      "Le pourcentage de quota qui déclenche une alerte, quand les alertes sont activées."),
    }

    def settings(self):
        """The settings view (g): the settings of the whole status line in groups, changed in place like an
        element's options (↑↓ ←→ ⏎ r, tab to the next group) while the canvas above shows each change, with a
        sentence on the focused one and an About block. All of it is one step to undo."""
        self.checkpoint()
        keys = [k for _t, group in self.SETTING_GROUPS for k in group]
        focus, self.settings_focus = self.settings_focus, None
        self.editing = {"item": self.cfg, "settings": True, "groups": self.SETTING_GROUPS, "keys": keys,
                        "fields": dict(settings_fields()), "defaults": GLOBAL_DEFAULTS,
                        "sel": keys.index(focus) if focus in keys else 0, "off": 0, "label": self.setting_label}
        self.previewing, self.layer = True, self.settings_banner
        try:
            with self.in_context("settings"):
                self._edit_item()
        finally:
            self.editing, self.opt_hits, self.previewing, self.layer, self.msg = None, [], False, None, ""

    def setting_label(self, key):
        return self.SETTING_LABELS.get(key, key)

    def setting_text(self, key, value):
        """A setting's value as the Settings view writes it: 50 %, 60 s, $15, auto, off."""
        try:
            if key in ("ascii", "alerts"):
                return _("on", "oui") if value else _("off", "non")
            if key in ("warn", "crit", "alert_at"):
                return f"{fmt_num(value or 0)} %"
            if key == "width":
                return _("auto", "auto") if not value else _(f"{fmt_num(value)} cols", f"{fmt_num(value)} col.")
            if key == "refresh":
                return _("off", "non") if not value else f"{fmt_num(value)} s"
            if key.startswith("budget_"):
                return _("none", "aucun") if not value else "$" + fmt_num(value)
        except (TypeError, ValueError):  # a hand-edited config
            return str(value)
        if key == "separator":
            return f"'{value}'"
        if key == "separator_color" and value in (None, "default"):
            return _("default", "défaut")
        return str(value if value is not None else "none")

    def setting_segs(self, key, value, focus=False):
        """[(text, attr)] of a setting's value: thresholds in their color, the separator's color and style shown,
        what is off dimmed; focused, in the accent color, reversed."""
        text = self.setting_text(key, value)
        if focus:
            return [(f" {text} ", self.attr("claude", "bold") | self.c.A_REVERSE)]
        if key == "separator_color":
            return [(text, self.attr(value) if value not in (None, "default") else 0)]
        if key == "separator_style":
            return [(text, self.attr(None, value if value in STYLES else ""))]
        if key in ("warn", "crit"):
            return [(text, self.attr("yellow" if key == "warn" else "red"))]
        off = (key in ("ascii", "alerts", "refresh") or key.startswith("budget_")) and not value
        return [(text, self.attr(None, "dim") if off else 0)]

    def about_rows(self):
        """The About block: [[(text, attr)]] rows."""
        dim = self.attr(None, "dim")
        installed = [("✓ " + _("installed in Claude Code", "installé dans Claude Code"), self.attr("green"))] \
            if self.installed() else [("✗ " + _("not installed in Claude Code", "pas installé dans Claude Code"), dim)]
        return [[(f"ccbar {__version__}", 0)], installed, [(self.about_path(), dim)],
                [(_("not showing? ", "pas affiché ? "), dim), ("ccbar doctor", 0)]]

    def about_path(self):
        """The config file as About shows it: cut at its start (…) when it is long, to keep its name."""
        return short_home(self.path or CONF_PATH)

    def settings_banner(self):
        """Over the canvas, in place of the zone ruler: what it shows."""
        w = self.scr.getmaxyx()[1]
        self.put(2, 0, " " * w)
        self.put(2, self.GUTTER, fit(_("Your layout — settings apply to every line and show here as you change them",
                                       "Ta disposition — les réglages valent pour chaque ligne et s'affichent ici "
                                       "dès que tu les changes"), max(0, w - 1 - self.GUTTER)), self.attr(None, "dim"))

    def draw_settings(self, top, bottom):
        """The settings in place of the inspector, rows [top, bottom): the groups in three columns (fewer on a
        narrow screen, scrolling when they do not fit), the About block, then what the focused setting does."""
        h, w = self.scr.getmaxyx()
        st = self.editing
        cfg, groups, keys = st["item"], st["groups"], st["keys"]
        dim = self.attr(None, "dim")
        self.opt_hits = []
        n = 3 if w >= 100 else 2 if w >= 66 else 1
        colw = (w - 2) // n
        about = self.about_rows()
        starts = [sum(len(g[1]) for g in groups[:i]) for i in range(len(groups))]
        layout = []  # per column: ("title", text), ("option", index), ("about", row) or ("", None)
        for col in self.SETTING_COLUMNS[n]:
            rows = []
            for g in col:
                rows += [("", None)] if rows else []
                rows += [("title", groups[g][0])] + [("option", starts[g] + j) for j in range(len(groups[g][1]))]
            layout.append(rows)
        if n == 3:
            layout[-1] += [("", None), ("title", _("About", "À propos"))] + [("about", r) for r in range(len(about))]
        need = max(len(rows) for rows in layout)
        room = bottom - top - 1
        # under them a blank row, the focused setting's name and up to three rows of help; without room for one,
        # the message line helps
        foot = min(5, room - need) if room - need >= 3 else 0
        area = need if foot else room
        sel = st["sel"]
        frow, rows = next((r, rows) for rows in layout for r, row in enumerate(rows) if row == ("option", sel))
        first = frow > 0 and rows[frow - 1][0] == "title"  # the group's title shows with its first setting
        off = st["off"]
        if frow - first < off:
            off = frow - first
        if frow >= off + area:
            off = frow - area + 1
        st["off"] = off = max(0, min(off, need - area))
        extra = _("· for the whole status line", "· pour toute la status line")
        if need > area:
            extra += f"  {off + 1}-{min(need, off + area)}/{need}"
        self.section(top, 0, w, _("Settings", "Réglages"), extra)
        labels = [self.setting_label(k) for k in keys]
        lw = min(max(text_width(t) for t in labels) + 1, max(8, (colw - 4) // 2 + 3))
        for c, rows in enumerate(layout):
            x = 4 + c * colw
            maxx = min(w - 1, x + colw - 2)
            for r, (kind, val) in enumerate(rows[off:off + area]):
                y = top + 1 + r
                if kind == "title":
                    self.put(y, x, clip(val, maxx - x), self.attr("claude", "bold"))
                elif kind == "about":
                    xx = x
                    for text, a in about[val]:
                        xx += self.put(y, xx, fit_start(text, maxx - xx) if text == self.about_path() else
                                       clip(text, max(0, maxx - xx)), a)
                elif kind == "option":
                    key = keys[val]
                    segs = self.setting_segs(key, cfg.get(key, st["defaults"].get(key)), focus=val == sel)
                    vx = self.put_option(y, x, lw, maxx, labels[val], segs, focus=val == sel)
                    self.opt_hits.append((y, x - 2, maxx, val, vx))
        key = keys[sel]
        help_text = self.keys_text(self.SETTING_HELP.get(key, ""))
        if foot:
            y = top + 1 + area + 1
            self.put(y, 4, clip(labels[sel], w - 5), self.attr("claude", "bold"))
            lines = [part for para in help_text.split("\n") for part in wrap_words(para, max(10, w - 6))]
            if len(lines) > foot - 2:  # what does not fit ends with …
                lines = lines[:foot - 3] + [fit(" ".join(lines[foot - 3:]), w - 6)]
            for r, text in enumerate(lines):
                self.put(y + 1 + r, 4, clip(text, w - 5), dim)
            if n < 3 and bottom - 1 > y + 1 + min(3, len(lines)):  # room under the help: the About block, in a row
                segs = [seg for row in about for seg in row[:1] + [(" · ", dim)] + row[1:]][:-1]
                x = 4
                for text, a in segs:
                    room = max(0, w - 2 - x)
                    x += self.put(bottom - 1, x, fit_start(text, room) if text == self.about_path() else clip(text, room), a)
        if not self.msg and not foot:  # no room for the help under the settings: it goes on the message line
            self.put(h - 3, 1, fit(f"{labels[sel]}: " + help_text.replace("\n", " "), w - 2), dim)

    # -- the themes view (t): the canvas shows the highlighted theme on your layout
    THEME_GROUPS = (("built-in", _("Built-in", "Fournis")), ("yours", _("Yours", "Les tiens")),
                    ("gallery", _("Gallery", "Galerie")))
    PALETTE = ("claude", "red", "green", "yellow", "blue", "magenta", "cyan", "gray")

    def theme_swatches(self, y, x, theme):
        """A row of the theme's main colors; returns its width."""
        start = x
        for color in ("claude", "red", "green", "yellow", "blue", "magenta", "cyan"):
            x += self.put(y, x, "██", self.attr(color, theme=theme))
        return x - start

    def themes(self):
        """The themes view (t): the built-in themes, yours and the gallery's, each with its colors; the canvas
        shows the highlighted one on your layout and a pane its palette. ⏎ applies it (one step to undo; a
        gallery theme is installed first), n makes a new theme of yours from it, d deletes one of yours, /
        searches, esc keeps yours."""
        own = self.own = self.cfg
        self.dialog = True
        try:
            with self.in_context("themes"):
                picked = self._themes(own)
        finally:
            self.cfg, self.dialog, self.previewing, self.layer, self.own = own, False, False, None, None
        if picked is None:
            return
        if picked == (own.get("theme") or "none"):
            self.msg = _(f"theme {picked}: already yours", f"thème {picked} : déjà le tien")
            return
        self.checkpoint()
        self.cfg["theme"] = picked
        self.msg = "✓ " + _(f"theme {picked} · s to save · u to undo", f"thème {picked} · s pour sauver · u pour annuler")

    def theme_entries(self, query=""):
        """The Themes view's rows, [{kind, name, group, desc, author}]: the built-in themes, yours, then the
        gallery's or a row that downloads it. With a query, the themes that match it (and that row)."""
        out = [dict(kind="built-in", name=n, group="built-in") for n in THEMES]
        out += [dict(kind="yours", name=n, group="yours") for n in custom_themes()]
        if isinstance(self.theme_gallery, list):
            out += [dict(kind="gallery", name=n, group="gallery", desc=d, author=a) for n, d, a in sorted(self.theme_gallery)]
        else:
            out.append(dict(kind="fetch", name="", group="gallery"))
        q = query.strip().lower()
        if q:
            groups = dict(self.THEME_GROUPS)
            out = [e for e in out if e["kind"] == "fetch" or q in " ".join(
                (e["name"], e.get("desc", ""), e.get("author", ""), groups[e["group"]])).lower()]
        return out

    def fetch_theme_gallery(self):
        """The gallery's list of themes, then each theme, for its colors."""
        self.msg = _("downloading the theme gallery…", "téléchargement de la galerie de thèmes…")
        self.draw()
        self.scr.refresh()
        try:
            got = fetch_gallery(timeout=8, url=GALLERY_THEMES, full=True)
            self.theme_gallery = [(e[0], e[1], e[2] if len(e) > 2 else "") for e in got]
            for name, _d, _a in self.theme_gallery:
                self.gallery_theme(name)
        except ValueError as e:
            self.theme_gallery = str(e)
        self.msg = ""

    def gallery_theme(self, name):
        """The JSON of a gallery theme (downloaded once), or None."""
        if name not in self.gallery_themes:
            try:
                data = json.loads(http_get(f"{GALLERY_THEMES}/{name}.json", limit=100_000, timeout=8))
                problems = check_theme(data)[1]
                self.gallery_themes[name] = "; ".join(problems) if problems else data
            except ValueError as e:
                self.gallery_themes[name] = str(e)
        got = self.gallery_themes[name]
        return got if isinstance(got, dict) else None

    def theme_entry_palette(self, entry):
        """(palette, error) of a row: what its theme gives each named color; ({}, None) for none."""
        kind = entry["kind"] if entry else None
        if kind == "built-in":
            return THEMES[entry["name"]], None
        if kind == "yours":
            palette, problems = read_theme(entry["name"])
            return (palette or None), (problems[0] if problems else None)
        if kind == "gallery":
            data = self.gallery_theme(entry["name"])
            return (check_theme(data)[0], None) if data else (None, self.gallery_themes.get(entry["name"]))
        return None, None

    def install_gallery_theme(self, name):
        """A gallery theme becomes one of yours; False if you said no or it cannot be."""
        data = self.gallery_theme(name)
        if data is None:
            self.gallery_themes.pop(name, None)  # ⏎ again tries again
            return False
        try:
            check_theme_name(name, force=True)
        except ValueError as e:
            self.msg = "✗ " + str(e)
            return False
        if name in custom_themes():
            try:
                with open(theme_path(name), encoding="utf-8") as f:
                    same = json.load(f) == {"base": data.get("base", "none"), "colors": data.get("colors", {})}
            except (OSError, ValueError):
                same = False
            if not same and not self.confirm(_(f"Replace your theme '{name}' with the gallery's?",
                                               f"Remplacer ton thème « {name} » par celui de la galerie ?")):
                return False
        write_theme(name, data.get("base", "none"), data.get("colors", {}))
        return True

    def new_theme(self, entry, palette, copy=False):
        """n in the Themes view: a theme of yours, from the highlighted one, as ccbar theme new NAME BASE does.
        copy: e on a theme that is not yours, which asks for a copy to edit. The row of the new theme, or None."""
        base = entry["name"]
        if copy:
            question = _(f"{base} is not yours: edit a copy of it, named:", f"{base} n'est pas à toi : modifier une copie, nommée :")
        else:
            question = _(f"A new theme of yours, from {base}, named:", f"Un nouveau thème à toi, depuis {base}, nommé :")
        name = self.prompt(question, f"my-{base}")
        if not name:
            return None
        try:
            check_theme_name(name, force=True)
        except ValueError as e:
            self.msg = "✗ " + str(e)
            return None
        if name in custom_themes() and not self.confirm(_(f"Replace your theme '{name}'?", f"Remplacer ton thème « {name} » ?")):
            return None
        create_theme(name, base, palette if entry["kind"] == "gallery" else None, force=True)
        self.msg = "✓ " + _(f"theme '{name}' made from {base} · e edits its colors · ⏎ applies it",
                            f"thème « {name} » fait depuis {base} · e modifie ses couleurs · ⏎ l'applique")
        return "yours", name

    def delete_theme(self, entry, current):
        if entry["kind"] != "yours":
            self.msg = _("d deletes your own themes only", "d ne supprime que tes propres thèmes")
            return
        name = entry["name"]
        if not self.confirm(_(f"Delete theme '{name}'?", f"Supprimer le thème « {name} » ?")):
            return
        try:
            os.remove(theme_path(name))
        except OSError as e:
            self.msg = "✗ " + str(e)
            return
        _theme_cache.pop(theme_path(name), None)
        self.msg = "✓ " + _(f"theme '{name}' deleted", f"thème « {name} » supprimé")
        if name == current:
            self.msg += _(" · your layout still names it: the terminal's colors until you pick another",
                          " · ta disposition le nomme encore : couleurs du terminal tant que tu n'en choisis pas un autre")

    def _themes(self, own):
        current = own.get("theme") or "none"
        st = self.tv = {"own": own, "query": "", "searching": False, "off": 0, "hits": [], "current": current}
        want = ("yours" if current in custom_themes() else "built-in", current)  # the row to highlight
        sel = 0
        self.layer = self.draw_themes
        while True:
            entries = self.theme_entries(st["query"])
            keys = [(e["kind"], e["name"]) for e in entries]
            if want in keys:
                sel = keys.index(want)
            sel = max(0, min(sel, len(entries) - 1))
            entry = entries[sel] if entries else None
            want = keys[sel] if entries else None
            kind, name = (entry["kind"], entry["name"]) if entry else (None, None)
            palette, error = self.theme_entry_palette(entry)
            # the canvas shows the theme (a gallery one by its colors: it is not installed), or yours
            shown = name if kind in ("built-in", "yours") else palette if kind == "gallery" and palette else None
            self.cfg, self.previewing = (dict(own, theme=shown) if shown is not None else own), True
            self.context = "themes-search" if st["searching"] else \
                {"gallery": "themes-gallery", "fetch": "themes-fetch", "yours": "themes-yours"}.get(kind, "themes")
            st.update(entries=entries, sel=sel, entry=entry, palette=palette, error=error)
            self.draw()
            k = self.key()
            self.msg = ""
            if k == self.c.KEY_MOUSE:
                k, row = self.view_mouse(st["hits"])
                if row is not None and row != sel:  # preview the clicked row first; a double-click then applies it
                    sel, want, self.pending = row, None, k
                    continue
                if k is None:
                    continue
                if k == self.LEAVE:
                    return None
            if st["searching"]:
                if k == "\t" or k == self.btab():
                    self.view_switch(k)
                    return None
                if k == "\x1b" or self.is_backspace(k) and not st["query"]:  # esc clears the search, then closes it
                    if st["query"]:
                        st["query"] = ""
                    else:
                        st["searching"] = False
                    continue
                if self.is_backspace(k) or k == "\x15":  # ctrl-u clears
                    st["query"] = "" if k == "\x15" else st["query"][:-1]
                    sel, want = 0, None
                    continue
                if isinstance(k, str) and k.isprintable():
                    st["query"] += k
                    sel, want = 0, None
                    continue
            elif k in ("\x1b", "q") or self.view_switch(k):
                return None
            if k == "?" and not st["searching"]:
                self.show_keys()
            elif k == "/":
                st["searching"] = True
            elif k in (self.c.KEY_UP, "k", self.c.KEY_DOWN, "j", self.c.KEY_PPAGE, self.c.KEY_NPAGE):
                step = max(1, self.inspector[1] - self.inspector[0] - 3) \
                    if k in (self.c.KEY_PPAGE, self.c.KEY_NPAGE) else 1
                sel += -step if k in (self.c.KEY_UP, "k", self.c.KEY_PPAGE) else step
                sel, want = max(0, sel), None
            elif k in (self.c.KEY_HOME, self.c.KEY_END):  # the first row, the last
                sel, want = (0 if k == self.c.KEY_HOME else len(entries) - 1), None
            elif not entry:
                continue
            elif self.is_enter(k):
                if kind == "fetch":
                    self.fetch_theme_gallery()
                elif kind == "gallery":
                    if self.install_gallery_theme(name):
                        return name
                elif palette is None:
                    self.msg = "✗ " + str(error or "")
                else:
                    return name
            elif k == "n":
                if kind == "fetch" or palette is None:
                    self.msg = _("n starts from a theme: highlight one first", "n part d'un thème : mets-en un en surbrillance")
                else:
                    want = self.new_theme(entry, palette) or want
            elif k == "e":
                want, leave = self.edit_theme(entry, palette, want)
                if leave:
                    return None
            elif k == "d":
                self.delete_theme(entry, current)

    # -- the color editor (e in the Themes view): one of your themes color by color, in place under the canvas
    THEME_COLOR_GROUPS = (
        (_("Base", "Base"), ["black", "white", "gray", "darkgray"]),
        (_("Colors", "Couleurs"), ["red", "green", "yellow", "blue", "magenta", "cyan"]),
        (_("Accents", "Accents"), ["claude", "orange", "gold", "lime", "teal", "sky", "navy", "purple", "pink"]),
    )
    THEME_COLOR_COLUMNS = {3: [[0], [1], [2]], 2: [[0, 1], [2]], 1: [[0, 1, 2]]}  # groups per column
    LIGHTNESS_STEP = 0.04

    def edit_theme(self, entry, palette, want):
        """e in the Themes view: the colors of one of your themes (of a theme that is not yours: a copy of yours
        first, as n makes it). (the row to highlight then, whether a click on a tab leaves the view)."""
        kind = entry["kind"] if entry else None
        if kind == "fetch" or palette is None and kind != "yours":
            self.msg = _("e edits a theme: highlight one first", "e modifie un thème : mets-en un en surbrillance")
            return want, False
        if kind != "yours":
            made = self.new_theme(entry, palette, copy=True)
            if not made:
                return want, False
            want = made
            self.msg = "✓ " + _(f"{made[1]}: a copy of {entry['name']}, yours to edit", f"{made[1]} : une copie de {entry['name']}, à toi de la modifier")
        name = want[1] if kind != "yours" else entry["name"]
        te = self.theme_editing(name)
        if te is None:
            return ("yours", name), False
        self.te, layer, self.layer = te, self.layer, self.draw_theme_editor
        with self.in_context("theme-edit"):
            leave = self._edit_theme()
        self.te, self.layer = None, layer  # (themes() puts the rest back when something goes wrong)
        return ("yours", name), leave

    def theme_editing(self, name):
        """The color editor's state for one of your themes; None (and a message) when its file cannot be read."""
        path = theme_path(name)
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError) as e:
            self.msg = "✗ " + _(f"cannot read {short_home(path)}: {e}", f"impossible de lire {short_home(path)} : {e}")
            return None
        data = data if isinstance(data, dict) else {}
        base = data.get("base", "none") if data.get("base", "none") in THEMES else "none"
        given = data.get("colors") if isinstance(data.get("colors"), dict) else {}
        colors = {c: norm_hex(given[c]) if isinstance(given.get(c), str) and HEX.match(given[c]) else base_color(base, c)
                  for c in THEMEABLE}
        return {"name": name, "base": base, "colors": colors, "saved": dict(colors), "hls": {}, "sel": 0, "off": 0,
                "keys": [c for _t, group in self.THEME_COLOR_GROUPS for c in group], "hits": []}

    def theme_overrides(self):
        """The colors of the theme being edited that differ from its base: what its file keeps."""
        te = self.te
        return {c: te["colors"][c] for c in THEMEABLE if te["colors"][c] != base_color(te["base"], c)}

    def theme_dirty(self):
        return self.te["colors"] != self.te["saved"]

    def save_theme_colors(self):
        """s in the color editor: the theme's file, its base and the colors that differ from it."""
        te = self.te
        name, own = te["name"], self.theme_overrides()
        try:
            write_theme(name, te["base"], own)
        except OSError as e:
            self.msg = "✗ " + str(e)
            return False
        te["saved"] = dict(te["colors"])
        self.msg = "✓ " + _(f"{name} saved · {len(own)} of 19 colors its own", f"{name} sauvé · {len(own)} couleurs sur 19 à lui")
        if name == (self.own.get("theme") or "none"):
            self.msg += _(" · your status line follows", " · ta status line suit")
        else:
            self.msg += _(" · ⏎ in Themes applies it", " · ⏎ dans Thèmes l'applique")
        return True

    def leave_theme_editor(self):
        """esc in the color editor: True to leave; with unsaved colors, it asks first (save, discard, keep editing)."""
        if not self.theme_dirty():
            return True
        self.msg = _("Unsaved colors: save them?", "Couleurs non sauvées : les sauver ?")
        with self.in_context("theme-unsaved"):
            self.draw()
            k = self.key()
        self.msg = ""
        if k == "s":
            return self.save_theme_colors()
        if k == "d":
            self.msg = _(f"colors of {self.te['name']} left as they were", f"couleurs de {self.te['name']} laissées telles quelles")
            return True
        return False

    def _edit_theme(self):
        """The color editor's loop; True when a click on a tab leaves the view."""
        te, c = self.te, self.c
        own = self.own
        keys = te["keys"]
        starts = [sum(len(g[1]) for g in self.THEME_COLOR_GROUPS[:n]) for n in range(len(self.THEME_COLOR_GROUPS))]
        while True:
            # the canvas shows the theme as it is now: its base's shades, then its own
            self.cfg = dict(own, theme={**THEMES[te["base"]], **self.theme_overrides()})
            self.draw()
            k = self.key()
            self.msg = ""
            if k == c.KEY_MOUSE:
                k, row = self.view_mouse(te["hits"])
                if row is not None:
                    te["sel"] = row
                if k == self.LEAVE:
                    if self.leave_theme_editor():
                        return True
                    self.next_view = None
                    continue
                if k is None:
                    continue
            k = {"h": c.KEY_LEFT, "l": c.KEY_RIGHT, "k": c.KEY_UP, "j": c.KEY_DOWN}.get(k, k)
            name = keys[te["sel"]]
            if k in ("\x1b", "q"):
                if self.leave_theme_editor():
                    return False
            elif k == "?":
                self.show_keys()
            elif k in (c.KEY_UP, c.KEY_DOWN):
                te["sel"] = (te["sel"] + (1 if k == c.KEY_DOWN else -1)) % len(keys)
            elif k in (c.KEY_HOME, c.KEY_END):
                te["sel"] = 0 if k == c.KEY_HOME else len(keys) - 1
            elif k == "\t" or k == self.btab():  # the first color of the next (previous) group
                g = max(n for n, start in enumerate(starts) if start <= te["sel"])
                te["sel"] = starts[(g + (1 if k == "\t" else -1)) % len(starts)]
            elif k in (c.KEY_LEFT, c.KEY_RIGHT):
                now = te["colors"][name]
                last = te["hls"].get(name)
                step = self.LIGHTNESS_STEP * (1 if k == c.KEY_RIGHT else -1)
                new, hls = shift_lightness(now, step, last[1] if last and last[0] == now else None)
                if new == now:
                    self.msg = _("as light as it goes", "on ne peut pas plus clair") if step > 0 else \
                        _("as dark as it goes", "on ne peut pas plus sombre")
                te["colors"][name], te["hls"][name] = new, (new, hls)
            elif self.is_enter(k):
                typed = self.prompt(_(f"{name}: a hex color, #rgb or #rrggbb", f"{name} : une couleur hex, #rvb ou #rrvvbb"),
                                    te["colors"][name])
                if typed is not None and typed.strip():
                    value = norm_hex(typed)
                    if value:
                        te["colors"][name] = value
                    else:
                        self.msg = "✗ " + _(f"not a hex color: {typed.strip()} (#rgb or #rrggbb, e.g. #d97757)",
                                            f"pas une couleur hex : {typed.strip()} (#rvb ou #rrvvbb, par ex. #d97757)")
            elif k == "r":
                te["colors"][name] = base_color(te["base"], name)
                self.msg = _(f"{name}: back to {te['base']}'s {te['colors'][name]}",
                             f"{name} : retour à celui de {te['base']}, {te['colors'][name]}")
            elif k == "s":
                self.save_theme_colors()

    def theme_editor_banner(self):
        """[(text, attr)] over the canvas while a theme is edited."""
        te, dim, bold = self.te, self.attr(None, "dim"), self.attr("claude", "bold")
        out = [(_("Editing ", "Modification de "), dim), (te["name"], bold)]
        if te["name"] == (self.own.get("theme") or "none"):
            return out + [(_(", your current theme — s saves it, and your status line follows",
                             ", ton thème actuel — s le sauve, et ta status line suit"), dim)]
        return out + [(_(" on your layout — s saves it, ⏎ in Themes applies it",
                         " sur ta disposition — s le sauve, ⏎ dans Thèmes l'applique"), dim)]

    def color_swatch(self, y, x, name, theme, width=2):
        """A swatch of a color; with NO_COLOR, where it would not show, brackets."""
        if no_color():
            return self.put(y, x, "[" + " " * (width - 2) + "]")
        return self.put(y, x, "█" * width, self.attr(name, theme=theme))

    def draw_theme_editor(self):
        """The color editor over draw()'s screen: a banner over the canvas, then in the inspector's place the colors
        in groups (three columns, fewer on a narrow screen, scrolling when they do not fit) and, under them, the
        focused color and what the keys do with it."""
        h, w = self.scr.getmaxyx()
        top, bottom = self.inspector
        te = self.te
        theme = self.cfg.get("theme")
        dim, accent = self.attr(None, "dim"), self.attr("claude", "bold")
        self.put(2, 0, " " * w)
        x = self.GUTTER
        for text, a in self.theme_editor_banner():
            x += self.put(2, x, fit(self.keys_text(text), max(0, w - 1 - x)), a)
        for y in range(top, bottom):
            self.put(y, 0, " " * w)
        te["hits"] = []
        groups, keys, sel = self.THEME_COLOR_GROUPS, te["keys"], te["sel"]
        n = 3 if w >= 126 else 2 if w >= 80 else 1
        colw = (w - 2) // n
        starts = [sum(len(g[1]) for g in groups[:i]) for i in range(len(groups))]
        layout = []  # per column: ("title", text), ("color", index) or ("", None)
        for col in self.THEME_COLOR_COLUMNS[n]:
            rows = []
            for g in col:
                rows += [("", None)] if rows else []
                rows += [("title", groups[g][0])] + [("color", starts[g] + j) for j in range(len(groups[g][1]))]
            layout.append(rows)
        need = max(len(rows) for rows in layout)
        room = bottom - top - 1
        foot = min(4, room - need) if room - need >= 3 else 0  # a blank row, the focused color, its help
        area = need if foot else room
        frow, rows = next((r, rows) for rows in layout for r, row in enumerate(rows) if row == ("color", sel))
        first = frow > 0 and rows[frow - 1][0] == "title"
        off = te["off"]
        if frow - first < off:
            off = frow - first
        if frow >= off + area:
            off = frow - area + 1
        te["off"] = off = max(0, min(off, need - area))
        extra = _(f"· from {te['base']}", f"· depuis {te['base']}")
        if self.theme_dirty():
            extra += "  ● " + _("unsaved", "non sauvé")
        if need > area:
            extra += f"  {off + 1}-{min(need, off + area)}/{need}"
        self.section(top, 0, w, _(f"Colors of {te['name']}", f"Couleurs de {te['name']}"), extra)
        base_label = _(f"from {te['base']}", f"de {te['base']}")
        for c, rows in enumerate(layout):
            x = 4 + c * colw
            maxx = min(w - 1, x + colw - 2)
            for r, (kind, val) in enumerate(rows[off:off + area]):
                y = top + 1 + r
                if kind == "title":
                    self.put(y, x, clip(val, maxx - x), accent)
                elif kind == "color":
                    name = keys[val]
                    value, on = te["colors"][name], val == sel
                    if on:
                        self.put(y, x - 2, "❯", accent)
                    self.color_swatch(y, x, name, theme)
                    self.put(y, x + 3, clip(name, max(0, maxx - x - 3)), self.attr(None, "bold") if on else 0)
                    if x + 12 < maxx:
                        if on:
                            self.put(y, x + 11, clip(f" {value} ", maxx - x - 11), accent | self.c.A_REVERSE)
                        else:
                            self.put(y, x + 12, clip(value, maxx - x - 12), dim if value == base_color(te["base"], name) else 0)
                    if value == base_color(te["base"], name) and x + 22 < maxx:
                        self.put(y, x + 21, fit(base_label, maxx - x - 21), dim)
                    te["hits"].append((y, x - 2, maxx, val))
        name = keys[sel]
        value, inherited = te["colors"][name], te["colors"][name] == base_color(te["base"], name)
        if te["base"] == "none" and inherited:
            help_text = _(f"From none: the terminal's own {name}, shown here with its usual shade. ←→ makes it darker or "
                          f"lighter, ⏎ types a hex.",
                          f"De none : le {name} du terminal, montré ici dans sa teinte habituelle. ←→ l'assombrit ou "
                          f"l'éclaircit, ⏎ pour taper un hex.")
        elif inherited:
            help_text = _(f"As in {te['base']}. ←→ makes it darker or lighter keeping its hue, ⏎ types a hex.",
                          f"Comme dans {te['base']}. ←→ l'assombrit ou l'éclaircit en gardant sa teinte, ⏎ pour taper "
                          f"un hex.")
        else:
            help_text = _(f"Yours: {te['base']} has {base_color(te['base'], name)}, r goes back to it.",
                          f"À toi : {te['base']} a {base_color(te['base'], name)}, r y revient.")
        help_text = self.keys_text(help_text)
        if foot:
            y = top + 1 + area + 1
            xx = 4 + self.color_swatch(y, 4, name, theme, 6) + 1
            xx += self.put(y, xx, clip(name, max(0, w - 2 - xx)), accent) + 1
            self.put(y, xx, clip(value, max(0, w - 2 - xx)))
            lines = wrap_words(help_text, max(10, w - 6))
            if len(lines) > foot - 2:
                lines = lines[:foot - 3] + [fit(" ".join(lines[foot - 3:]), w - 6)]
            for r, text in enumerate(lines):
                self.put(y + 1 + r, 4, clip(text, w - 5), dim)
        elif not self.msg:  # no room under the colors: the help goes on the message line
            self.put(h - 3, 0, " " * w)
            self.put(h - 3, 1, fit(f"{name} {value} · " + help_text, w - 2), dim)

    def draw_themes(self):
        """The Themes view over draw()'s screen: a banner over the canvas, then the list and, when the terminal is
        wide enough, the highlighted theme's palette."""
        h, w = self.scr.getmaxyx()
        top, bottom = self.inspector
        self.tv["hits"] = []
        self.put(2, 0, " " * w)
        x = self.GUTTER
        for text, a in self.theme_banner():
            x += self.put(2, x, fit(self.keys_text(text), max(0, w - 1 - x)), a)
        for y in range(top, bottom):
            self.put(y, 0, " " * w)
        split = w >= 76
        lw = min(50, max(42, (w - 2) // 2)) if split else w - 1  # room for a name, its colors and "current"
        self.draw_theme_list(top, bottom, lw, split)
        if split:
            self.draw_theme_details(top, bottom, lw + 2, w - 1)

    def theme_banner(self):
        """[(text, attr)] over the canvas: what it shows."""
        st, dim, bold = self.tv, self.attr(None, "dim"), self.attr("claude", "bold")
        e = st["entry"]
        if e is None:
            return [(_("No theme matches: this is your layout", "Aucun thème ne correspond : voici ta disposition"), dim)]
        if e["kind"] == "fetch":
            if isinstance(self.theme_gallery, str):
                return [("✗ " + _("gallery: ", "galerie : ") + self.theme_gallery, self.attr("red"))]
            return [(_("Your layout", "Ta disposition"), bold),
                    (_(" — ⏎ downloads the gallery: themes made by others",
                       " — ⏎ télécharge la galerie : des thèmes faits par d'autres"), dim)]
        if st["palette"] is None:
            return [("✗ " + str(st["error"] or ""), self.attr("red")), (_(" — this is your layout", " — voici ta disposition"), dim)]
        out = [(_("Previewing ", "Aperçu de "), dim), (e["name"], bold)]
        if e["kind"] != "gallery" and e["name"] == st["current"]:
            return out + [(_(", your current theme", ", ton thème actuel"), dim)]
        return out + [(_(" on your layout — nothing changes until you apply it",
                         " sur ta disposition — rien ne change tant que tu ne l'appliques pas"), dim)]

    def draw_theme_list(self, top, bottom, lw, split):
        st = self.tv
        entries, sel = st["entries"], st["sel"]
        dim = self.attr(None, "dim")
        extra = ("/ " + st["query"] + ("▏" if st["searching"] else "")) if st["searching"] or st["query"] else ""
        self.pane_title(top, 0, lw, _("Themes", "Thèmes"), extra, self.attr("claude", "bold"))
        groups = dict(self.THEME_GROUPS)
        rows, group = [], None  # ("title", label), ("entry", index), ("none", text)
        for i, e in enumerate(entries):
            if e["group"] != group:
                if group == "built-in" and e["group"] != "yours" and not st["query"]:  # none of yours yet: say how
                    rows += [("title", groups["yours"]), ("none", _("none yet: n makes one from a theme",
                                                                     "aucun : n en fait un depuis un thème"))]
                group = e["group"]
                rows.append(("title", groups[group]))
            rows.append(("entry", i))
        if not entries:
            rows.append(("none", _(f"nothing matches '{st['query']}'", f"rien ne correspond à « {st['query']} »")))
        visible = max(1, bottom - top - 1)
        r = rows.index(("entry", sel)) if entries else 0
        off = st["off"]
        if r - 1 < off:  # with its group's title when it is the first of the group
            off = r - 1 if r and rows[r - 1][0] == "title" else r
        if r >= off + visible:
            off = r - visible + 1
        off = st["off"] = max(0, min(off, len(rows) - visible))
        more = off + visible < len(rows)
        namew = min(16, max([11] + [text_width(e["name"]) for e in entries]))
        sx = 7 + namew  # the swatches
        for j, (what, val) in enumerate(rows[off:off + visible]):
            y = top + 1 + j
            room = lw - 2 if more and y == bottom - 1 else lw  # the ↓ on the last row
            if what == "title":
                self.put(y, 2, fit(val, room - 2), self.attr("claude", "bold"))
                continue
            if what == "none":
                self.put(y, 5, fit(val, room - 5), dim)
                continue
            e, on = entries[val], val == sel
            st["hits"].append((y, 0, lw, val))
            if on:
                self.put(y, 2, "❯", self.attr("claude", "bold"))
            if e["kind"] == "fetch":
                label, a = (_("↓ gallery: themes made by others", "↓ galerie : thèmes faits par d'autres"),
                            self.attr("claude")) if not isinstance(self.theme_gallery, str) else \
                    ("✗ " + _("gallery: ", "galerie : ") + self.theme_gallery, self.attr("red"))
                if on:
                    self.put(y, 4, " " + fit(label, room - 7) + " ", a | self.c.A_REVERSE)
                else:
                    self.put(y, 5, fit(label, room - 6), a)
                continue
            mine = e["kind"] != "gallery" and e["name"] == st["current"]
            a = self.attr(None, "bold" if mine else "")
            if on:
                self.put(y, 4, " " + fit(e["name"], min(namew, room - 7)).ljust(namew) + " ", a | self.c.A_REVERSE)
            else:
                self.put(y, 5, fit(e["name"], min(namew, room - 6)), a)
            palette = self.theme_entry_palette(e)[0] if e["kind"] == "gallery" else e["name"]
            x = sx
            if palette is not None and sx + 14 <= room:
                x += self.theme_swatches(y, sx, palette) + 2
            tag = self.theme_tag(e)
            if tag[0] and x < room - 1:
                self.put(y, x, fit(tag[0], room - 1 - x), tag[1])
        if more:
            self.put(bottom - 1, lw - 2, "↓", dim)

    def theme_tag(self, e):
        """(text, attr) after a theme's colors in the list."""
        st, dim = self.tv, self.attr(None, "dim")
        if e["kind"] == "gallery":
            got = self.gallery_themes.get(e["name"])
            if isinstance(got, str):
                return "✗ " + got, self.attr("red")
            return (_("also yours", "aussi à toi"), dim) if e["name"] in custom_themes() else ("", 0)
        if e["name"] == st["current"]:
            return _("current", "actuel"), self.attr("claude")
        if e["kind"] == "yours":
            problems = read_theme(e["name"])[1]
            return ("⚠ " + problems[0], self.attr("yellow")) if problems else ("", 0)
        return "", 0

    def draw_theme_details(self, top, bottom, x0, x1):
        """The highlighted theme: its palette, how many colors it names, what the keys do with it."""
        st = self.tv
        e, palette = st["entry"], st["palette"]
        dim, accent = self.attr(None, "dim"), self.attr("claude", "bold")
        width = x1 - x0 - 2
        rows = []  # (priority: the lowest go first when it does not fit, [(dx, text, attr, key)])

        def text(s, a=dim, prio=4, lines=2):
            parts = wrap_words(s, width)
            shown = parts if len(parts) <= lines else parts[:lines - 1] + [fit(" ".join(parts[lines - 1:]), width)]
            rows.extend((prio if i == 0 else 2, [(0, part, a, None)]) for i, part in enumerate(shown))

        def actions(*lines):
            """A row per key, or per list of keys: ⏎ apply it · / search · d delete."""
            rows.append((1, []))
            for pairs in lines:
                row, dx = [], 0
                for n, (key, label) in enumerate([pairs] if isinstance(pairs[0], str) else pairs):
                    if n:
                        row.append((dx, "·", dim, None))
                        dx += 2
                    row.append((dx, self.keys_text(key), accent, key))
                    dx += text_width(self.keys_text(key)) + 1
                    label = fit(label, max(0, width - dx))
                    row.append((dx, label, dim, key))
                    dx += text_width(label) + 1
                rows.append((5, row))

        if e is None:
            title, extra = _("No match", "Aucun résultat"), ""
            text(_(f"No theme has '{st['query']}' in its name.", f"Aucun thème n'a « {st['query']} » dans son nom."))
            actions((self.ESC, _("clear the search", "effacer la recherche")))
        elif e["kind"] == "fetch":
            title, extra = _("Gallery", "Galerie"), _("· themes made by others", "· thèmes faits par d'autres")
            rows.append((0, []))
            text(_("Themes that people made with ccbar and shared, from the ccbar repository on GitHub.",
                   "Des thèmes faits avec ccbar et partagés, depuis le dépôt de ccbar sur GitHub."), 0, 4, 3)
            if isinstance(self.theme_gallery, str):
                text("✗ " + self.theme_gallery, self.attr("red"))
            actions(("⏎", _("try again", "réessayer") if isinstance(self.theme_gallery, str)
                     else _("download the list", "télécharger la liste")))
        else:
            title = e["name"]
            extra = {"gallery": _("· from the gallery", "· de la galerie"), "built-in": _("· built-in", "· fourni"),
                     "yours": _("· yours", "· à toi")}[e["kind"]]
            if e.get("desc"):
                text(e["desc"], 0, 3, 1)
            if e.get("author"):
                text(_("by ", "par ") + e["author"], dim, 2, 1)
            if palette is None:
                text("✗ " + str(st["error"] or ""), self.attr("red"), 4)
            else:
                rows.append((0, []))
                rows.append((3, [(0, _("Palette", "Palette"), dim, None)]))
                theme = palette if e["kind"] == "gallery" else e["name"]
                colw = 27 if width >= 52 else max(14, width // 2)
                for i in range(4):
                    row = []
                    for j in (0, 1):
                        key = self.PALETTE[i + 4 * j]
                        hexa = (palette.get(key) or xterm_hex(COLORS[key])).lower()
                        dx = j * colw
                        row += [(dx, "■", self.attr(key, theme=theme), None), (dx + 2, key, 0, None)]
                        if colw >= 20:
                            row.append((dx + 11, hexa, dim, None))
                    rows.append((3, row))
                rows.append((0, []))
                if not palette:
                    colors = _("none: your terminal's own colors", "aucune : celles de ton terminal")
                else:
                    colors = _(f"{len(palette)} named colors; your elements keep theirs",
                               f"{len(palette)} couleurs nommées ; tes éléments gardent les leurs")
                rows.append((3, [(0, _("Colors", "Couleurs"), dim, None), (12, fit(colors, width - 12), 0, None)]))
                if e["kind"] == "yours":
                    rows.append((2, [(0, _("File", "Fichier"), dim, None),
                                     (12, fit_start(short_home(theme_path(e["name"])), width - 12), dim, None)]))
                    if st["error"]:
                        text("⚠ " + st["error"], self.attr("yellow"), 3, 1)
            if e["kind"] == "gallery":
                apply = ("⏎", _("install it, then apply it (one step to undo)", "l'installer, puis l'appliquer (un pas à annuler)"))
            elif e["name"] == st["current"]:
                apply = ("⏎", _("keep it (it is your theme)", "le garder (c'est ton thème)"))
            else:
                apply = ("⏎", _("apply it (one step to undo)", "l'appliquer (un pas à annuler)"))
            new = ("n", _("a new theme of yours, starting from this one", "un nouveau thème à toi, à partir de celui-ci"))
            search = ("/", _("search", "chercher"))
            if palette is None:
                if e["kind"] == "gallery":
                    actions(("⏎", _("try again", "réessayer")))
            elif e["kind"] == "yours":
                actions(apply, ("e", _("edit its colors", "modifier ses couleurs")), new,
                        [search, ("d", _("delete it", "le supprimer"))])
            else:
                actions(apply, new, ("e", _("edit its colors in a copy of yours", "modifier ses couleurs dans une copie à toi")),
                        [search, ("d", _("delete (yours only)", "supprimer (les tiens seulement)"))])
        avail = max(0, bottom - top - 1)
        while len(rows) > avail:  # what does not fit goes, the least important first, from the bottom
            low = min(p for p, _parts in rows)
            del rows[max(i for i, (p, _parts) in enumerate(rows) if p == low)]
        self.pane_title(top, x0, x1, clip(title, max(1, width // 2)), extra)
        for i, (_prio, parts) in enumerate(rows):
            y = top + 1 + i
            for dx, s, a, key in parts:
                if dx >= width:
                    continue
                n = self.put(y, x0 + 2 + dx, clip(s, max(0, width - dx)), a)
                if key:
                    self.tv["hits"].append((y, x0 + 2 + dx, x0 + 2 + dx + n, key))

    # -- the list of keys
    def key_columns(self, w):
        """The ? screen's columns as [[(group, keys)]] and their widths: three, or fewer on a narrow screen."""
        def width(col):
            kw = max(text_width(self.keys_text(k)) for _g, keys in col for k, _l in keys)
            return max(max(text_width(g) for g, _k in col), kw + 2 + max(text_width(l) for _g, keys in col for _k, l in keys))
        groups = [g for col in self.KEY_LIST for g in col]
        for n in (3, 2, 1):
            if n == len(self.KEY_LIST):
                cols = [list(col) for col in self.KEY_LIST]
            else:  # the groups in order, about as many rows in each column
                target, cols = sum(len(keys) + 2 for _g, keys in groups) / n, [[]]
                for g in groups:
                    if cols[-1] and sum(len(keys) + 2 for _g, keys in cols[-1]) + len(g[1]) / 2 > target and len(cols) < n:
                        cols.append([])
                    cols[-1].append(g)
            widths = [width(col) for col in cols]
            if sum(widths) + 4 * (n - 1) + 4 <= w or n == 1:
                return cols, widths

    def show_keys(self):
        """?: every key, grouped, over the whole screen. esc, ? or q close it; ↑↓ scroll when it does not fit."""
        off = 0
        while True:
            h, w = self.scr.getmaxyx()
            if h < 16 or w < 60:
                self.draw()
                k = self.key()
                if k in ("\x1b", "?", "q"):
                    return
                continue
            cols, widths = self.key_columns(w)
            lines = []  # per column: (kind, text, text) rows
            for col in cols:
                rows = []
                for title, keys in col:
                    rows.append(("title", title, ""))
                    rows += [("key", self.keys_text(k), label) for k, label in keys]
                    rows.append(("", "", ""))
                lines.append(rows[:-1])
            nx = 3 + text_width(self.NEW_IN[0])
            new_in = wrap_words(self.NEW_IN[1], max(1, w - nx - 2))
            if len(new_in) > 2:
                new_in = [new_in[0], fit(" ".join(new_in[1:]), max(1, w - nx - 2))]
            top, visible = 4, max(1, h - 3 - 5 - (len(new_in) - 1))
            total = max(len(rows) for rows in lines)
            off = max(0, min(off, total - visible))
            self.scr.erase()
            self.draw_header(w, self.data()[2])
            x = 2 + self.put(2, 2, _("All keys", "Toutes les touches"), self.attr(None, "bold"))
            self.put(2, x + 1, fit(_("· the line at the bottom shows the ones for what you are doing",
                                     "· la ligne du bas montre celles de ce que tu fais"), max(0, w - x - 2)),
                     self.attr(None, "dim"))
            gap = max(4, min(10, (w - 4 - sum(widths)) // max(1, len(cols))))
            x = 2
            for rows, cw in zip(lines, widths):
                kw = max(text_width(r[1]) for r in rows if r[0] == "key")
                for i, (kind, a, b) in enumerate(rows[off:off + visible]):
                    y = top + i
                    if kind == "title":
                        self.put(y, x, a, self.attr("claude", "bold"))
                    elif kind == "key":
                        self.put(y, x + kw - text_width(a), a, self.attr("claude", "bold"))
                        self.put(y, x + kw + 2, b)
                x += cw + gap
            if total > visible:
                self.put(top - 1, w - 12, f"{off + 1}-{min(total, off + visible)}/{total}", self.attr(None, "dim"))
            ny = h - 2 - len(new_in)
            self.put(ny, 2, self.NEW_IN[0], self.attr("yellow"))
            for i, part in enumerate(new_in):
                self.put(ny + i, nx, part, self.attr(None, "dim"))
            self.put(h - 2, 0, "─" * w, self.attr(None, "dim"))
            self.draw_keys(h - 1, w, *self.FOOTER["help-scroll" if total > visible else "help"])
            self.scr.refresh()
            k = self.key()
            if k == self.c.KEY_MOUSE and self.mouse:
                k = {"up": self.c.KEY_UP, "down": self.c.KEY_DOWN}.get(self.mouse[2])
            if k in ("\x1b", "?", "q"):
                return
            if k in (self.c.KEY_UP, "k"):
                off -= 1
            elif k in (self.c.KEY_DOWN, "j"):
                off += 1
            elif k == self.c.KEY_PPAGE:
                off -= visible
            elif k == self.c.KEY_NPAGE:
                off += visible
            elif k in (self.c.KEY_HOME, self.c.KEY_END):  # the top, the bottom
                off = 0 if k == self.c.KEY_HOME else total

    def save_as(self):
        name, _modified = self.preset_status()
        name = self.prompt(_("Save the layout as preset:", "Sauver la disposition comme preset :"),
                           name if name and name in saved_presets() else "")
        if not name:
            return
        try:
            check_preset_name(name)
        except ValueError as e:
            self.msg = str(e)
            return
        if name in saved_presets() and name != self.cfg.get("preset") and \
                not self.confirm(_(f"Replace preset '{name}'?", f"Remplacer le preset « {name} » ?")):
            return
        write_preset(name, self.cfg)
        self.cfg["preset"] = name
        self.save()
        self.msg = "✓ " + _("preset saved:", "preset sauvé :") + f" {name}"

    # -- the presets view
    PRESET_GROUPS = (("yours", _("Yours", "Les tiens")), ("built-in", _("Built-in", "Fournis")),
                     ("gallery", _("Gallery", "Galerie")))
    NOT_ELEMENTS = ("sep", "spacer", "newline", "deco", "rule", "text")  # left out of a preset's elements
    LEAVE = "leave the view"  # a key that is no key: a click on another view's tab

    def presets(self):
        """The presets view (o): the canvas previews the highlighted preset with your session, the list is grouped
        (yours, built-in, the gallery), a pane tells what it is. ⏎ loads it (your layout goes to autosave; u
        undoes), s keeps it as one of yours, d deletes one of yours, / searches."""
        own = self.own = self.cfg
        self.dialog = True
        try:
            with self.in_context("presets"):
                choice = self._presets(own)
        finally:
            self.cfg, self.dialog, self.previewing, self.layer, self.own = own, False, False, None, None
        if choice:
            name, layout = choice
            autosave(self.cfg)
            self.checkpoint()
            self.cfg = apply_layout(self.cfg, layout, name)
            self.sel = [0, None, None]
            self.fix_sel()
            self.msg = "✓ " + _(f"preset '{name}' loaded · s to keep it · u to undo",
                                f"preset « {name} » chargé · s pour le garder · u pour annuler")

    def gallery_entries(self):
        if isinstance(self.gallery, list):
            return [(n, "gallery") for n, _d in self.gallery]
        return [("", "gallery-fetch")]

    def fetch_gallery(self):
        self.msg = _("downloading the gallery…", "téléchargement de la galerie…")
        self.draw()
        self.scr.refresh()
        try:
            got = fetch_gallery(timeout=8, full=True)
            self.gallery = [(e[0], e[1]) for e in got]
            self.gallery_authors = {e[0]: e[2] for e in got if len(e) > 2 and e[2]}
            self.msg = ""
        except ValueError as e:
            self.gallery = str(e)
            self.msg = ""

    def gallery_layout(self, name):
        """Layout of a gallery preset (downloaded once), or None."""
        if name not in self.gallery_layouts:
            try:
                self.gallery_layouts[name] = fetch_layout("gallery/" + name, timeout=8)[1]
            except ValueError as e:
                self.gallery_layouts[name] = str(e)
        got = self.gallery_layouts[name]
        return got if isinstance(got, dict) else None

    def take_from_gallery(self, name, layout):
        """Save a gallery preset as one of yours; False if you said no or it cannot be."""
        if layout_commands(layout):
            self.msg = "✗ " + _(f"'{name}' runs commands: ccbar load gallery/{name} shows them first",
                                f"« {name} » lance des commandes : ccbar load gallery/{name} les montre d'abord")
            return False
        try:
            store_download(name, layout)
        except PresetExists:
            if not self.confirm(_(f"Replace your preset '{name}' with the gallery's?",
                                  f"Remplacer ton preset « {name} » par celui de la galerie ?")):
                return False
            store_download(name, layout, force=True)
        return True

    def preset_entries(self, query=""):
        """The Presets view's rows, [{kind, name, group, desc, author}]: yours, a row that saves your layout, the
        built-in ones, then the gallery or a row that downloads it. With a query, the presets that match it (and
        the row that downloads the gallery, whose presets may match)."""
        listed = list_presets()
        out = [dict(kind="saved", name=n, group="yours") for n, k in listed if k == "saved"]
        out.append(dict(kind="save", name="", group="yours"))
        out += [dict(kind="built-in", name=n, group="built-in", desc=PRESET_DESCRIPTIONS.get(n, ""))
                for n, k in listed if k == "built-in"]
        if isinstance(self.gallery, list):
            out += [dict(kind="gallery", name=n, group="gallery", desc=d, author=self.gallery_authors.get(n, ""))
                    for n, d in sorted(self.gallery)]
        else:
            out.append(dict(kind="fetch", name="", group="gallery"))
        q = query.strip().lower()
        if q:
            groups = dict(self.PRESET_GROUPS)
            out = [e for e in out if e["kind"] == "fetch" or e["kind"] != "save" and q in " ".join(
                (e["name"], e.get("desc", ""), e.get("author", ""), groups[e["group"]])).lower()]
        return out

    def preset_preview(self, entry):
        """(layout shown, layout as it is, error) for a row: a gallery preset's commands are not run."""
        kind = entry["kind"] if entry else None
        if kind == "gallery":
            original = self.gallery_layout(entry["name"])
            if original is None:
                return None, None, self.gallery_layouts.get(entry["name"])
            return without_commands(original), original, None
        if kind in ("saved", "built-in"):
            try:
                layout = read_preset(entry["name"])
            except ValueError as e:
                return None, None, str(e)
            return layout, layout, None
        return None, None, None

    def _presets(self, own):
        current = preset_status(own)[0]
        listed = dict((n, k) for n, k in list_presets())
        st = self.pv = {"own": own, "query": "", "searching": False, "off": 0, "hits": []}
        want = (listed[current], current) if current in listed else ("save", "")  # the row to highlight
        sel = 0
        self.layer = self.draw_presets
        while True:
            entries = self.preset_entries(st["query"])
            keys = [(e["kind"], e["name"]) for e in entries]
            if want in keys:
                sel = keys.index(want)
            sel = max(0, min(sel, len(entries) - 1))
            entry = entries[sel] if entries else None
            want = keys[sel] if entries else None
            layout, original, error = self.preset_preview(entry)
            # the canvas shows the preset, or your layout, never with the selection marks
            self.cfg, self.previewing = (apply_layout(own, layout) if layout else own), True
            kind = entry["kind"] if entry else None
            name = entry["name"] if entry else None
            self.context = "presets-search" if st["searching"] else \
                {"gallery": "presets-gallery", "save": "presets-save", "fetch": "presets-fetch"}.get(kind, "presets")
            st.update(entries=entries, sel=sel, entry=entry, layout=layout, original=original, error=error,
                      status=preset_status(own))
            self.draw()
            k = self.key()
            self.msg = ""
            if k == self.c.KEY_MOUSE:
                k, row = self.presets_mouse()
                if row is not None and row != sel:  # preview the clicked row first; a double-click then loads it
                    sel, want, self.pending = row, None, k
                    continue
                if k is None:
                    continue
                if k == self.LEAVE:
                    return None
            if st["searching"]:
                if k == "\t" or k == self.btab():
                    self.view_switch(k)
                    return None
                if k == "\x1b" or self.is_backspace(k) and not st["query"]:
                    if st["query"]:
                        st["query"] = ""
                    else:
                        st["searching"] = False
                    continue
                if self.is_backspace(k) or k == "\x15":  # ctrl-u clears
                    st["query"] = "" if k == "\x15" else st["query"][:-1]
                    sel, want = 0, None
                    continue
                if isinstance(k, str) and k.isprintable():
                    st["query"] += k
                    sel, want = 0, None
                    continue
            elif k in ("\x1b", "q") or self.view_switch(k):
                return None
            if k == "?" and not st["searching"]:
                self.show_keys()
            elif k == "/":
                st["searching"] = True
            elif k in (self.c.KEY_UP, "k", self.c.KEY_DOWN, "j", self.c.KEY_PPAGE, self.c.KEY_NPAGE):
                step = max(1, self.inspector[1] - self.inspector[0] - 3) \
                    if k in (self.c.KEY_PPAGE, self.c.KEY_NPAGE) else 1
                sel += -step if k in (self.c.KEY_UP, "k", self.c.KEY_PPAGE) else step
                sel, want = max(0, sel), None
            elif k in (self.c.KEY_HOME, self.c.KEY_END):  # the first row, the last
                sel, want = (0 if k == self.c.KEY_HOME else len(entries) - 1), None
            elif not entry:
                continue
            elif self.is_enter(k):
                if kind == "save":
                    self.cfg = own
                    self.save_as()
                    want = ("saved", own.get("preset")) if own.get("preset") in saved_presets() else want
                elif kind == "fetch":
                    self.fetch_gallery()
                elif kind == "gallery":
                    if original is None:
                        self.gallery_layouts.pop(name, None)  # ⏎ again tries again
                    elif self.take_from_gallery(name, original):
                        return name, read_preset(name)
                elif layout is not None:
                    return name, layout
            elif k == "s" or k == "S":
                if k == "S" or kind == "save":
                    self.cfg = own
                    self.save_as()
                    want = ("saved", own.get("preset")) if own.get("preset") in saved_presets() else want
                else:
                    want = self.keep_preset(entry, layout, original) or want
            elif k == "d":
                if kind != "saved":
                    self.msg = _("d deletes your own presets only", "d ne supprime que tes propres presets")
                elif self.confirm(_(f"Delete preset '{name}'?", f"Supprimer le preset « {name} » ?")):
                    try:
                        delete_preset(name)
                        self.msg = "✓ " + _(f"preset '{name}' deleted", f"preset « {name} » supprimé")
                    except ValueError as e:
                        self.msg = "✗ " + str(e)

    def keep_preset(self, entry, layout, original):
        """s in the Presets view: a gallery preset or a copy of a built-in one becomes one of yours. The row of the
        new preset, if it is listed apart."""
        kind, name = entry["kind"], entry["name"]
        if kind == "saved":
            self.msg = _(f"'{name}' is one of yours already", f"« {name} » est déjà à toi")
        elif kind == "gallery":
            if original is None:
                self.gallery_layouts.pop(name, None)
            elif self.take_from_gallery(name, original):
                self.msg = "✓ " + _(f"'{name}' is one of your presets now · ⏎ loads it",
                                    f"« {name} » fait partie de tes presets · ⏎ le charge")
        elif kind == "built-in" and layout is not None:
            new = self.prompt(_(f"Keep a copy of '{name}' as:", f"Garder une copie de « {name} » sous :"), f"my-{name}")
            if not new:
                return None
            try:
                check_preset_name(new)
            except ValueError as e:
                self.msg = str(e)
                return None
            if new in saved_presets() and not self.confirm(_(f"Replace preset '{new}'?", f"Remplacer le preset « {new} » ?")):
                return None
            write_preset(new, normalize_config(copy.deepcopy(layout)))
            self.msg = "✓ " + _(f"kept as your preset '{new}' · ⏎ loads it", f"gardé dans ton preset « {new} » · ⏎ le charge")
            return "saved", new
        return None

    def tab_click(self, x, y, kind):
        """LEAVE for a click on another view's tab of the header (self.next_view then says which), else None."""
        if y == 0 and kind in ("click", "double", "press"):
            for x0, x1, name in self.tabs:
                if x0 <= x < x1 and name != self.view:
                    self.next_view = None if name == "layout" else name
                    return self.LEAVE
        return None

    def view_mouse(self, hits):
        """A mouse event in a view, as (key, list row): the wheel moves, a click on a tab opens its view, a click
        on a row picks it, a double-click is ⏎ on it, a click on what `hits` lists does it. hits: (y, x0, x1,
        what), what a row (an int), a key ("⏎", "esc", a letter) or anything else, handed back as the key."""
        if not self.mouse:
            return None, None
        x, y, kind = self.mouse
        if kind in ("up", "down"):
            return (self.c.KEY_UP if kind == "up" else self.c.KEY_DOWN), None
        if kind not in ("click", "double", "press"):
            return None, None
        if self.tab_click(x, y, kind):
            return self.LEAVE, None
        for hy, x0, x1, what in hits:
            if hy == y and x0 <= x < x1:
                if isinstance(what, int):
                    return ("\n" if kind == "double" else None), what
                return {"⏎": "\n", self.ESC: "\x1b"}.get(what, what), None
        return None, None

    def presets_mouse(self):
        """A mouse event in the Presets view (view_mouse): a double-click on a preset loads it."""
        return self.view_mouse(self.pv.get("hits", []))

    def saved_when(self, name):
        """When a saved preset was written, as "saved 2 h ago"."""
        try:
            seconds = time.time() - os.path.getmtime(preset_path(name))
        except OSError:
            return ""
        return _("saved just now", "sauvé à l'instant") if seconds < 60 else _("saved ", "sauvé ") + ago(seconds)

    def preset_elements(self, cfg):
        """The names of a layout's elements, each once, without separators, spacers, rules and text."""
        out = []
        for line in cfg.get("lines", []):
            for zone in ZONES:
                for item in line.get(zone, []):
                    if item.get("type") not in self.NOT_ELEMENTS and item_name(item) not in out:
                        out.append(item_name(item))
        return out

    def pane_title(self, y, x0, x1, title, extra="", extra_attr=None):
        """── Title extra ───── from x0 to x1."""
        dim = self.attr(None, "dim")
        x = x0 + self.put(y, x0, "── ", dim)
        x += self.put(y, x, clip(title, max(0, x1 - x)), self.attr(None, "bold"))
        if extra and x + 2 < x1:
            x += 1 + self.put(y, x + 1, fit(extra, x1 - x - 2), extra_attr or dim)
        if x + 1 < x1:
            self.put(y, x + 1, "─" * (x1 - x - 1), dim)

    def draw_presets(self):
        """The Presets view over draw()'s screen: a banner over the canvas, then the list and, when the terminal is
        wide enough, the highlighted preset's details."""
        h, w = self.scr.getmaxyx()
        top, bottom = self.inspector
        self.pv["hits"] = []
        self.put(2, 0, " " * w)
        x = self.GUTTER
        for text, a in self.preset_banner():
            x += self.put(2, x, fit(self.keys_text(text), max(0, w - 1 - x)), a)
        for y in range(top, bottom):
            self.put(y, 0, " " * w)
        split = w >= 76
        lw = min(50, (w - 2) // 2) if split else w - 1
        self.draw_preset_list(top, bottom, lw, split)
        if split:
            self.draw_preset_details(top, bottom, lw + 2, w - 1)

    def preset_banner(self):
        """[(text, attr)] over the canvas: what it shows."""
        st, dim, bold = self.pv, self.attr(None, "dim"), self.attr("claude", "bold")
        e = st["entry"]
        current, modified = st["status"]
        if e is None:
            return [(_("No preset matches: this is your layout", "Aucun preset ne correspond : voici ta disposition"), dim)]
        if e["kind"] == "save":
            return [(_("Your layout as it is now", "Ta disposition telle qu'elle est"), bold),
                    (_(" — ⏎ saves it as one of your presets", " — ⏎ la garde parmi tes presets"), dim)]
        if e["kind"] == "fetch":
            if isinstance(self.gallery, str):
                return [("✗ " + _("gallery: ", "galerie : ") + self.gallery, self.attr("red"))]
            return [(_("Your layout", "Ta disposition"), bold),
                    (_(" — ⏎ downloads the gallery: presets made by others",
                       " — ⏎ télécharge la galerie : des presets faits par d'autres"), dim)]
        if st["layout"] is None:
            return [("✗ " + str(st["error"] or ""), self.attr("red")),
                    (_(" — this is your layout", " — voici ta disposition"), dim)]
        out = [(_("Previewing ", "Aperçu de "), dim), (e["name"], bold)]
        if e["kind"] != "gallery" and e["name"] == current:
            out.append((_(", your current layout", ", ta disposition actuelle"), dim))
            if modified:
                out.append((_(" — as saved, without your unsaved changes", " — telle que sauvée, sans tes changements"),
                            self.attr("yellow")))
            return out
        return out + [(_(" with your session — nothing changes until you load it",
                         " avec ta session — rien ne change tant que tu ne le charges pas"), dim)]

    def preset_tag(self, e, split):
        """(text, attr) after a row's name."""
        current, modified = self.pv["status"]
        dim = self.attr(None, "dim")
        if e["kind"] == "gallery":
            got = self.gallery_layouts.get(e["name"])
            if isinstance(got, str):
                return "✗ " + got, self.attr("red")
            if e["name"] in saved_presets():
                return _("also yours", "aussi à toi"), dim
            return (e.get("desc", "") if not split else ""), dim
        if e["name"] == current:
            if modified:
                return _("current · unsaved changes", "actuel · changements non sauvés"), self.attr("yellow")
            when = self.saved_when(e["name"]) if e["kind"] == "saved" else ""
            return _("current", "actuel") + (" · " + when if when else ""), self.attr("claude")
        if e["kind"] == "saved":
            return self.saved_when(e["name"]), dim
        return (e.get("desc", "") if not split else ""), dim

    def draw_preset_list(self, top, bottom, lw, split):
        st = self.pv
        entries, sel = st["entries"], st["sel"]
        extra = ("/ " + st["query"] + ("▏" if st["searching"] else "")) if st["searching"] or st["query"] else ""
        self.pane_title(top, 0, lw, _("Presets", "Presets"), extra, self.attr("claude", "bold"))
        groups = dict(self.PRESET_GROUPS)
        rows, group = [], None  # ("title", label) and ("entry", index)
        for i, e in enumerate(entries):
            if e["group"] != group:
                group = e["group"]
                rows.append(("title", groups[group]))
            rows.append(("entry", i))
        if not entries:
            rows.append(("none", _(f"nothing matches '{st['query']}'", f"rien ne correspond à « {st['query']} »")))
        visible = max(1, bottom - top - 1)
        r = rows.index(("entry", sel)) if entries else 0
        off = st["off"]
        if r - 1 < off:  # with its group's title when it is the first of the group
            off = r - 1 if r and rows[r - 1][0] == "title" else r
        if r >= off + visible:
            off = r - visible + 1
        off = st["off"] = max(0, min(off, len(rows) - visible))
        namew = min(20, max([10] + [text_width(e["name"]) for e in entries]))
        more = off + visible < len(rows)
        for j, (what, val) in enumerate(rows[off:off + visible]):
            y = top + 1 + j
            lw_row = lw - 2 if more and y == bottom - 1 else lw  # room for the ↓ on the last row
            if what == "title":
                self.put(y, 2, fit(val, lw_row - 2), self.attr("claude", "bold"))
                continue
            if what == "none":
                self.put(y, 5, fit(val, lw_row - 5), self.attr(None, "dim"))
                continue
            e, on = entries[val], val == sel
            st["hits"].append((y, 0, lw, val))
            if on:
                self.put(y, 2, "❯", self.attr("claude", "bold"))
            tag = ("", 0)
            if e["kind"] == "save":
                label, a = _("+ save the current layout as…", "+ sauver la disposition actuelle sous…"), self.attr("claude")
            elif e["kind"] == "fetch":
                label, a = (_("↓ gallery: presets made by others", "↓ galerie : presets faits par d'autres"),
                            self.attr("claude")) if not isinstance(self.gallery, str) else \
                    ("✗ " + _("gallery: ", "galerie : ") + self.gallery, self.attr("red"))
            else:
                mine = e["kind"] == "saved" or e["name"] == st["status"][0] and e["kind"] != "gallery"
                label, a = clip(e["name"], namew), self.attr(None, "bold" if mine else "")
                tag = self.preset_tag(e, split)
            if on:
                self.put(y, 4, " " + fit(label, lw_row - 7) + " ", a | self.c.A_REVERSE)
            else:
                self.put(y, 5, fit(label, lw_row - 6), a)
            if tag[0] and 7 + namew < lw_row:
                self.put(y, 7 + namew, fit(tag[0], lw_row - 8 - namew), tag[1])
        if more:
            self.put(bottom - 1, lw - 2, "↓", self.attr(None, "dim"))

    def draw_preset_details(self, top, bottom, x0, x1):
        """The highlighted row: what it is, what is in it, what the keys do with it."""
        st = self.pv
        e, own = st["entry"], st["own"]
        dim, width = self.attr(None, "dim"), x1 - x0 - 2
        current, modified = st["status"]
        rows = [(0, [])]  # (priority: the lowest go first when it does not fit, [(dx, text, attr, key)])
        wrapped = []  # ([a text's rows], [its wrapped parts], room): the last row kept ends with … if some go

        def text(s, a, prio, lines=2):
            parts = wrap_words(s.split(" "), width)
            if not parts:
                return
            shown = parts if len(parts) <= lines else parts[:lines - 1] + [fit(" ".join(parts[lines - 1:]), width)]
            mine = [(prio if i == 0 else min(prio, 2), [(0, part, a, None)]) for i, part in enumerate(shown)]
            rows.extend(mine)
            wrapped.append((mine, parts, width))

        def field(label, value, a=0, lines=1, tokens=None, prio=3):
            parts = wrap_words(tokens or value.split(" "), width - 12) or [""]
            shown = parts if len(parts) <= lines else parts[:lines - 1] + [clip(parts[lines - 1] + " …", width - 12)]
            mine = [(prio, [(0, label, dim, None), (12, shown[0], a, None)])] + \
                [(2, [(12, part, a, None)]) for part in shown[1:]]
            rows.extend(mine)
            wrapped.append((mine, parts, width - 12))

        def actions(*pairs):
            rows.append((0, []))
            for key, label in pairs:
                dx = text_width(self.keys_text(key)) + 1
                parts = wrap_words(label.split(" "), width - dx)
                mine = [(5, [(0, self.keys_text(key), self.attr("claude", "bold"), key), (dx, parts[0], dim, key)])] + \
                    [(1, [(dx, part, dim, key)]) for part in parts[1:]]
                rows.extend(mine)
                wrapped.append((mine, parts, width - dx))

        if e is None:
            title, extra = _("No match", "Aucun résultat"), ""
            text(_(f"No preset has '{st['query']}' in its name or description.",
                   f"Aucun preset n'a « {st['query']} » dans son nom ou sa description."), dim, 4)
            actions((self.ESC, _("clear the search", "effacer la recherche")))
        elif e["kind"] == "fetch":
            title, extra = _("Gallery", "Galerie"), _("· presets made by others", "· presets faits par d'autres")
            text(_("Status lines that people made with ccbar and shared, from the ccbar repository on GitHub.",
                   "Des lignes de statut faites avec ccbar et partagées, depuis le dépôt de ccbar sur GitHub."), 0, 4, 3)
            if isinstance(self.gallery, str):
                text("✗ " + self.gallery, self.attr("red"), 4)
            actions(("⏎", _("try again", "réessayer") if isinstance(self.gallery, str)
                     else _("download the list", "télécharger la liste")))
        else:
            if e["kind"] == "save":
                title, extra = _("Your layout", "Ta disposition"), _("· as it is now", "· telle qu'elle est")
                text(_("Keep it as a preset, to come back to it later or to share it.",
                       "Garde-la comme preset, pour y revenir plus tard ou la partager."), 0, 4)
            else:
                title = e["name"]
                extra = {"gallery": _("· from the gallery", "· de la galerie"), "built-in": _("· built-in", "· fourni"),
                         "saved": _("· yours", "· à toi")}[e["kind"]]
                if e["kind"] == "saved":
                    when = self.saved_when(e["name"])
                    if e["name"] == "autosave":
                        when = _("Your layout before the last preset you loaded",
                                 "Ta disposition d'avant le dernier preset chargé") + " · " + when
                    text(when[:1].upper() + when[1:], 0, 4)
                elif e.get("desc"):
                    text(e["desc"], 0, 4)
                if e.get("author"):
                    text(_("by ", "par ") + e["author"], dim, 2, 1)
                if e["kind"] != "gallery" and e["name"] == current:
                    text(_("Your current layout, with unsaved changes", "Ta disposition actuelle, avec des changements non sauvés")
                         if modified else _("Your current layout", "Ta disposition actuelle"),
                         self.attr("yellow" if modified else "claude"), 4, 1)
            shown = own if e["kind"] == "save" else (self.cfg if st["layout"] is not None else None)
            if st["layout"] is None and e["kind"] != "save":
                text("✗ " + str(st["error"] or ""), self.attr("red"), 4)
            if shown is not None:
                rows.append((0, []))
                field(_("Lines", "Lignes"), str(len(shown.get("lines", []))), prio=1)
                names = self.preset_elements(shown)
                field(_("Elements", "Éléments"), "", 0, 3,
                      [n + "," for n in names[:-1]] + names[-1:] if names else [_("none", "aucun")])
                commands = layout_commands(st["original"] if e["kind"] != "save" else own)
                if not commands:
                    field(_("Commands", "Commandes"), _("none", "aucune"), self.attr("green"))
                elif e["kind"] == "gallery":
                    field(_("Commands", "Commandes"), _(f"{len(commands)}, removed until you load it with "
                                                        f"ccbar load gallery/{e['name']}",
                                                        f"{len(commands)}, retirées tant que tu ne le charges pas avec "
                                                        f"ccbar load gallery/{e['name']}"), self.attr("yellow"), 3)
                else:
                    field(_("Commands", "Commandes"), ", ".join(commands), self.attr("yellow"), 2)
                theme = _("keeps yours", "garde le tien") + f" ({own.get('theme') or 'none'})"
                made = (st["original"] or {}).get("theme") if e["kind"] != "save" else None
                if made and made != own.get("theme"):
                    theme += _(f" · made with {made}", f" · fait avec {made}")
                field(_("Theme", "Thème"), theme, prio=1)
            if e["kind"] == "save":
                actions(("⏎", _("save it as one of your presets", "la garder parmi tes presets")))
            elif st["layout"] is None:
                if e["kind"] == "gallery":
                    actions(("⏎", _("try again", "réessayer")))
            elif e["kind"] == "gallery" and layout_commands(st["original"]):
                pass  # ⏎ and s say why not: the commands are to be seen first, with ccbar load
            else:
                load = ("⏎", _("load it (your layout goes to autosave)", "le charger (ta disposition va dans autosave)"))
                if e["kind"] == "saved":
                    actions(load, ("d", _("delete it", "le supprimer")))
                elif e["kind"] == "built-in":
                    actions(load, ("s", _("keep a copy as one of your presets", "en garder une copie dans tes presets")))
                else:
                    actions(load, ("s", _("keep it as one of your presets", "le garder dans tes presets")))
        avail = max(0, bottom - top - 1)
        while len(rows) > avail:  # what does not fit goes, the least important first, from the bottom
            low = min(p for p, _parts in rows)
            del rows[max(i for i, (p, _parts) in enumerate(rows) if p == low)]
        kept = {id(r) for r in rows}
        for mine, parts, room in wrapped:  # a text that lost its last rows ends with … on the last one kept
            last = max((i for i, r in enumerate(mine) if id(r) in kept), default=None)
            if last is not None and last < len(mine) - 1:
                dx, _s, a, key = mine[last][1][-1]
                mine[last][1][-1] = (dx, fit(" ".join(parts[last:]), room), a, key)
        self.pane_title(top, x0, x1, clip(title, max(1, width // 2)), extra)
        for i, (_prio, parts) in enumerate(rows):
            y = top + 1 + i
            for dx, s, a, key in parts:
                n = self.put(y, x0 + 2 + dx, clip(s, max(0, width - dx)), a)
                if key:
                    self.pv["hits"].append((y, x0 + 2, x0 + 2 + dx + n, key))


    # -- the first launch
    WELCOME_STEPS = (("welcome-layout", _("Layout", "Disposition")), ("welcome-colors", _("Colors", "Couleurs")),
                     ("welcome-install", "Claude Code"))

    def welcome(self):
        """No config yet, three steps on one screen: a layout (built-in or from the gallery), colors, then show it
        in Claude Code or not, with the canvas showing the highlighted choice. ← goes back a step, keeping the
        choices; esc skips a step; q skips the rest. The config is written either way, so this shows once."""
        own = self.cfg
        picks = [None, None, None]  # (name, layout), a theme, install: None for a step skipped or not done yet
        step, layout_sel = 0, 0
        self.dialog = True
        try:
            while step < 3:
                cfg = apply_layout(own, picks[0][1], picks[0][0]) if picks[0] else own
                self.welcome_view = {"step": step, "done": self.welcome_done(own, cfg, picks)}
                with self.in_context(self.WELCOME_STEPS[step][0]):
                    if step == 0:
                        action, layout_sel, value = self.welcome_layout(own, layout_sel)
                    elif step == 1:
                        action, value = self.welcome_theme(cfg, picks[1])
                    else:
                        action, value = self.welcome_install(dict(cfg, theme=picks[1]) if picks[1] else cfg)
                if action == "quit":
                    break
                if isinstance(action, int):  # back to a step done
                    step = action
                    continue
                picks[step] = value if action == "choose" else None
                step += 1
        finally:
            self.dialog, self.previewing, self.welcoming, self.welcome_view = False, False, False, None
        cfg = apply_layout(own, picks[0][1], picks[0][0]) if picks[0] else own
        self.cfg = dict(cfg, theme=picks[1]) if picks[1] else cfg
        self.sel = [0, None, None]
        self.fix_sel()
        if picks[2]:
            install(self.cfg)
            self.saved = self.snapshot()
            self._installed = (None, False)
            done = _("installed: Claude Code shows it at its next refresh", "installé : Claude Code l'affiche à son prochain rafraîchissement")
        else:
            self.save()
            done = _("saved · i installs it in Claude Code", "sauvé · i l'installe dans Claude Code")
        self.msg = "✓ " + done + _(" · now change anything: ⏎ options, a add, ? all keys",
                                    " · change ce que tu veux : ⏎ options, a ajout, ? touches")

    @staticmethod
    def welcome_done(own, cfg, picks):
        """What the step bar shows for the steps done: the layout's name, the theme."""
        layout = picks[0][0] if picks[0] else own.get("preset") or _("default", "par défaut")
        return [layout, picks[1] or cfg.get("theme") or "none"]

    def welcome_list(self, rows, preview, sel, section, note, explain=()):
        """One step of the first launch: rows [(name, tag, theme)] (theme: draw its colors), the canvas showing
        preview(index), a config. Returns (action, index): "choose" (⏎), "skip" (esc), "quit" (q), or the number
        of the step to go back to (← or a click on a step done)."""
        step = self.welcome_view["step"]
        while True:
            sel = max(0, min(sel, len(rows) - 1))
            self.cfg, self.previewing = preview(sel), True
            self.welcome_view.update(rows=rows, sel=sel, section=section, note=note, explain=explain)
            self.draw()
            k = self.key()
            h, w = self.scr.getmaxyx()
            top, visible, off = self.welcome_view.get("list", (h, 1, 0))
            if k == self.c.KEY_MOUSE and self.mouse and self.mouse[1] == 2 and self.mouse[2] in ("click", "double"):
                back = [i for x0, x1, i in self.welcome_view.get("hits", ()) if x0 <= self.mouse[0] < x1]
                if back:
                    return back[0], sel
            k, clicked = self.mouse_in_list(k, sel, (0, 0, h, w), top, visible, off, len(rows))
            if clicked != sel:
                sel, self.pending = clicked, ("\n" if self.is_enter(k) else None)
                continue
            if k == "\x1b":
                return "skip", sel
            if k == "q":
                return "quit", sel
            if k in (self.c.KEY_LEFT, "h") and step > 0:
                return step - 1, sel
            if k in (self.c.KEY_UP, "k"):
                sel -= 1
            elif k in (self.c.KEY_DOWN, "j"):
                sel += 1
            elif self.is_enter(k):
                return "choose", sel

    def welcome_layout(self, own, sel):
        """(action, index, (name, layout)): a layout among the built-in presets and the gallery."""
        section = (_("Pick a layout", "Choisis une disposition"),
                   _("· the line above shows the one you are on", "· la ligne au-dessus montre celle où tu es"))
        note = [(_("Built-in layouts, or more from the gallery.",
                   "Celles fournies, ou d'autres de la galerie."), "dim"), ("", None),
                (_("Next", "Ensuite"), "head"), (_("Colors, then Claude Code.", "Les couleurs, puis Claude Code."), "dim"),
                (_("Everything can be changed in the editor.", "Tout se change ensuite dans l'éditeur."), "dim")]
        while True:
            entries = [(n, k) for n, k in list_presets() if k == "built-in"] + self.gallery_entries()
            layouts = {}

            def preview(i):
                name, kind = entries[i]
                if kind == "gallery":
                    layout = self.gallery_layout(name)
                    layout = without_commands(layout) if layout else None
                elif kind == "built-in":
                    layout = read_preset(name)
                else:
                    return own
                layouts[i] = layout
                return apply_layout(own, layout) if layout else own

            rows = []
            for name, kind in entries:
                if kind == "gallery-fetch":
                    rows.append((_("↓ more in the gallery…", "↓ plus dans la galerie…") if self.gallery is None
                                 else "✗ " + _("gallery: ", "galerie : ") + str(self.gallery), "", None))
                elif kind == "gallery":
                    got = self.gallery_layouts.get(name)
                    rows.append((name, "✗ " + got if isinstance(got, str) else _("gallery · ", "galerie · ")
                                 + dict(self.gallery).get(name, ""), None))
                else:
                    rows.append((name, _("built-in", "fourni"), None))
            action, sel = self.welcome_list(rows, preview, sel, section, note)
            if action != "choose":
                return action, sel, None
            name, kind = entries[sel]
            if kind == "gallery-fetch":
                self.cfg = own
                self.fetch_gallery()
                continue
            if kind == "gallery":
                original = self.gallery_layout(name)
                if original is None or not self.take_from_gallery(name, original):
                    self.gallery_layouts.pop(name, None)
                    continue
                return action, sel, (name, read_preset(name))
            if layouts.get(sel):
                return action, sel, (name, layouts[sel])

    def welcome_theme(self, cfg, picked):
        """(action, theme): colors for the layout, starting on the theme picked before, else the layout's."""
        themes = all_themes()
        start = picked or cfg.get("theme")
        rows = [(t, _("your terminal's own colors", "les couleurs du terminal") if t == "none" else
                 "" if t in THEMES else _("yours", "le tien"), t) for t in themes]
        section = (_("Pick colors", "Choisis les couleurs"),
                   _("· the line above follows the one you are on", "· la ligne au-dessus suit celle où tu es"))
        note = [(_("Only the status line changes color:", "Seule la status line change de couleur :"), "dim"),
                (_("your terminal and Claude Code keep theirs.", "le terminal et Claude Code gardent les leurs."), "dim"),
                ("", None), (_("Next", "Ensuite"), "head"),
                (_("Show it in Claude Code now, or later with i.", "L'afficher maintenant, ou plus tard avec i."),
                 "dim"),
                (_("Everything can be changed in the editor.", "Tout se change ensuite dans l'éditeur."), "dim")]
        action, sel = self.welcome_list(rows, lambda i: dict(cfg, theme=themes[i]), themes.index(start)
                                        if start in themes else 0, section, note)
        return action, themes[sel]

    def welcome_install(self, cfg):
        """(action, whether to install): show it in Claude Code now, or not."""
        rows = [(_("Show it in Claude Code now", "L'afficher maintenant"), "ccbar install", None),
                (_("Not now", "Pas maintenant"), _("i installs it later", "i l'installe plus tard"), None)]
        section = (_("Show it in Claude Code", "L'afficher dans Claude Code"),
                   _("· at its next refresh", "· à son prochain rafraîchissement"))
        explain = (_("Install sets the statusLine in ~/.claude/settings.json.",
                     "Install règle le statusLine de ~/.claude/settings.json."),
                   _("The one you had is kept: ccbar uninstall puts it back.",
                     "L'ancien est gardé : ccbar uninstall le remet."))
        note = [(_("Next", "Ensuite"), "head"),
                (_("The editor: ⏎ options, a add, ? all keys.", "L'éditeur : ⏎ options, a ajout, ? touches."), "dim"),
                (_("Everything can be changed there.", "Tout s'y change."), "dim")]
        action, sel = self.welcome_list(rows, lambda i: cfg, 0, section, note, explain)
        return action, sel == 0

    def draw_welcome(self):
        """The first launch's screen: a title, the step bar, the canvas, then the step's list under a section
        header, with a note on the right when there is room."""
        import textwrap
        s, v = self.scr, self.welcome_view
        s.erase()
        h, w = s.getmaxyx()
        if h < 16 or w < 60:
            self.put(0, 0, _("Terminal too small for ccbar (min 60×16)", "Terminal trop petit pour ccbar (min 60×16)"))
            s.refresh()
            return
        dim = self.attr(None, "dim")
        x = 1 + self.put(0, 1, "✻ ccbar", self.attr("claude", "bold"))
        self.put(0, x + 3, fit(_("Welcome — three steps, then the editor", "Bienvenue — trois étapes, puis l'éditeur"),
                               max(0, w - x - 4)), dim)
        self.put(1, 0, "─" * w, dim)
        self.draw_steps(2, w, v["step"], v["done"])

        # the canvas: the highlighted choice, as Claude Code shows it
        G = self.GUTTER
        cw = self.canvas_w = w - 2 * G
        d, raw, sample = self.data()
        ctx = Ctx(d, self.cfg, raw, sample)
        try:
            caps = layout_all(ctx, self.cfg, cw)[1]
        except Exception:
            caps = None
        canvas = []
        for li in self.lines():
            try:
                laid = layout_rows(ctx, self.cfg, li, cw, placeholders=False, shrink=True, caps=caps)
            except Exception as e:
                laid = [([{"x": 0, "segs": [seg(f"error: {e}", "red")]}], False)]
            canvas += [placed for placed, cut in laid if placed or cut]
        rows, sel = v["rows"], v["sel"]
        top = 4 if h >= 26 else 3
        need = len(rows) + (len(v["explain"]) + 1 if v["explain"] else 0)  # the list's rows, then the explanation
        room = max(1, h - 3 - top - 3 - min(need, 6, max(3, h - 3 - top - 3 - 7)))  # the canvas' rows
        shown = canvas if len(canvas) <= room else canvas[:room - 1]
        for i, placed in enumerate(shown):
            for p in placed:
                self.put_segs(top + i, G + p["x"], p["segs"], 0, G + cw)
        if len(shown) < len(canvas):
            self.put(top + len(shown), G, _(f"… {len(canvas) - len(shown)} more rows",
                                             f"… {len(canvas) - len(shown)} rangées de plus"), dim)
        y = top + min(room, max(7, len(canvas)))  # the list stays in place as the canvas changes, mostly

        # the step's list, under its section header
        y += 1
        title, extra = v["section"]
        x = self.put(y, 0, "── ", dim)
        x += self.put(y, x, title, self.attr(None, "bold"))
        x += 1 + self.put(y, x + 1, fit(extra, max(0, w - x - 3)), dim)
        self.put(y, x + 1, "─" * max(0, w - x - 1), dim)
        top = y + 2
        note_x = max(62, w - 46)
        note_w = w - note_x - 1
        if note_w < 30:
            note_x, note_w = w, 0
        left = note_x - 2
        visible = max(1, h - 3 - top)
        off = max(0, sel - visible + 1)
        v["list"] = (top, visible, off)
        name_w = min(30, max([11] + [text_width(n) for n, tag, theme in rows if tag or theme]))
        for i, (name, tag, theme) in enumerate(rows[off:off + visible]):
            y, on = top + i, off + i == sel
            if on:
                self.put(y, 2, "❯", self.attr("claude", "bold"))
            field = " " + clip(name, name_w) + " " * max(0, name_w - text_width(name)) if tag or theme else " " + name
            x = 4 + self.put(y, 4, clip(field, max(0, left - 4)),
                             self.attr("claude", "bold") | self.c.A_REVERSE if on else self.attr(None))
            x = max(x, 4 + name_w + 1) + 2
            if theme and x + 14 <= left:
                x += self.theme_swatches(y, x, theme) + 2
            if tag:
                self.put(y, x, fit(tag, max(0, left - x)), dim)
        y = top + min(len(rows), visible) + 1
        if v["explain"]:
            for text in [part for paragraph in v["explain"]
                         for part in textwrap.wrap(self.keys_text(paragraph), max(20, left - 5))]:
                if y >= h - 3:
                    break
                self.put(y, 5, text, dim)
                y += 1
        y = top
        for text, style in v["note"] if note_w else ():
            for part in textwrap.wrap(self.keys_text(text), note_w) or [""]:
                if y >= h - 3:
                    break
                self.put(y, note_x, part, self.attr("claude", "bold") if style == "head" else dim)
                y += 1
        self.draw_footer(h, w)
        s.refresh()

    def draw_steps(self, y, w, step, done):
        """The step bar: the steps done in green with what was picked, the current one highlighted, the next dim.
        Remembers where the steps done are, for a click to go back to one."""
        for short in (16 if w >= 100 else 8, 0):  # what was picked, when there is room for it (French is longer)
            parts = []
            for i, (_context, name) in enumerate(self.WELCOME_STEPS):
                if i < step:
                    parts.append((i, [("✓ " + name, self.attr("green"))] + (
                        [(" " + fit(str(done[i]), short), self.attr(None, "dim"))] if short else [])))
                elif i == step:
                    parts.append((i, [(f" {i + 1} {name} ", self.attr("claude", "bold") | self.c.A_REVERSE)]))
                else:
                    parts.append((i, [(f"{i + 1} {name}", self.attr(None, "dim"))]))
            total = sum(text_width(t) for _i, p in parts for t, _a in p)
            if 5 + total + 6 * (len(parts) - 1) <= w - 1:
                break
        gap = max(2, min(12, (w - 6 - total) // 2 - 4))
        x, hits = 5, []
        for i, p in parts:
            x0 = x
            for text, a in p:
                x += self.put(y, x, text, a)
            if i < step:
                hits.append((x0, x, i))
            if i < len(parts) - 1:
                self.put(y, x + 2, "─" * gap, self.attr(None, "dim"))
                x += gap + 4
        self.welcome_view["hits"] = hits

    # -- the usage view ($): a screen of its own, no canvas
    USAGE_DAYS = 28

    def usage(self):
        """The usage view ($): today, this week and this month against your budgets, then the last 28 days with a
        bar each (or the projects, or the models: ←→), and the picked row's details (↑↓). g sets the budgets."""
        self.uv = {"tab": 0, "sel": 0, "off": 0, "hits": [], "history": read_history()}
        self.page = self.draw_usage
        try:
            with self.in_context("usage"):
                self._usage()
        finally:
            self.page = None

    def usage_rows(self, now):
        """The rows of the tab: [(key, label, cost)]; a day's key is its date."""
        st = self.uv
        h = st["history"]
        tab = USAGE_TABS[st["tab"]]
        if tab == "days":
            days = usage_days(h, now, self.USAGE_DAYS)
            return [(d, day_label(d), v) for d, v in days] if any(v for _d, v in days) else []
        return [(name, short_home(name) if tab == "projects" else name, v)
                for name, v in usage_totals(h, tab, now, self.USAGE_DAYS)]

    def _usage(self):
        st = self.uv
        c = self.c
        while True:
            now = time.time()
            rows = self.usage_rows(now)
            st["rows"] = rows
            st["sel"] = max(0, min(st["sel"], len(rows) - 1))
            self.context = ("usage", "usage-projects", "usage-models")[st["tab"]]
            self.draw()
            k = self.key()
            self.msg = ""
            if k == c.KEY_MOUSE:
                k, row = self.view_mouse(st["hits"])
                if row is not None:
                    st["sel"] = row
                    continue
                if isinstance(k, tuple):  # a sub-tab
                    st.update(tab=k[1], sel=0, off=0)
                    continue
                if k is None:
                    continue
                if k == self.LEAVE:
                    return
            k = {"h": c.KEY_LEFT, "l": c.KEY_RIGHT, "k": c.KEY_UP, "j": c.KEY_DOWN}.get(k, k)
            if k == "g":  # the settings, on the budgets
                self.settings_focus = "budget_day"
            if k in ("\x1b", "q") or self.view_switch(k):
                return
            if k == "?":
                self.show_keys()
            elif k in (c.KEY_LEFT, c.KEY_RIGHT):
                st.update(tab=(st["tab"] + (1 if k == c.KEY_RIGHT else -1)) % len(USAGE_TABS), sel=0, off=0)
            elif k in (c.KEY_UP, c.KEY_DOWN):
                st["sel"] += 1 if k == c.KEY_DOWN else -1
            elif k in (c.KEY_PPAGE, c.KEY_NPAGE):
                st["sel"] += (st.get("visible") or 1) * (1 if k == c.KEY_NPAGE else -1)
            elif k == c.KEY_HOME:
                st["sel"] = 0
            elif k == c.KEY_END:
                st["sel"] = len(rows) - 1
            st["sel"] = max(0, st["sel"])

    def level_attr(self, pct):
        """Green, yellow or red for a share of a budget, by the thresholds of the settings."""
        try:
            warn, crit = float(self.cfg.get("warn") or 50), float(self.cfg.get("crit") or 80)
        except (TypeError, ValueError):
            warn, crit = 50.0, 80.0
        return self.attr("red" if pct >= crit else "yellow" if pct >= warn else "green")

    def draw_usage(self, h, w):
        """The Usage view, between the header and the footer: the cards, the sub-tabs, the list and the details of
        the picked row (on a narrow terminal, on the message line instead)."""
        st = self.uv
        hist, rows, sel = st["history"], st["rows"], st["sel"]
        dim, bold = self.attr(None, "dim"), self.attr(None, "bold")
        st["hits"] = []
        now = time.time()
        compact = h < 22
        y = 2 if compact else 3
        cw = (w - 2) // 3
        for i, (period, name) in enumerate((("today", _("Today", "Aujourd'hui")), ("week", _("This week", "Cette semaine")),
                                            ("month", _("This month", "Ce mois")))):
            x = 2 + i * cw
            v, budget = spent(hist, period, now), budget_for(self.cfg, period)
            self.put(y, x, clip(name, cw - 2), dim)
            end = x + self.put(y + 1, x, clip(f"${v:.2f}", cw - 2), bold)
            if budget:
                self.put(y + 1, end, clip(_(f" of {fmt_money(budget)}", f" sur {fmt_money(budget)}"), max(0, x + cw - 2 - end)), dim)
                pct = v / budget * 100
                gw = max(4, min(20, cw - 7))
                fill = min(gw, round(min(pct, 100) / 100 * gw))
                a = self.level_attr(pct)
                self.put(y + 2, x, "▰" * fill, a)
                self.put(y + 2, x + fill, "▱" * (gw - fill), dim)
                self.put(y + 2, x + gw + 1, f"{pct:.0f}%", a)
        ty = y + (3 if compact else 4)
        x = 2
        for i, name in enumerate((_("Days", "Jours"), _("Projects", "Projets"), _("Models", "Modèles"))):
            a = self.attr("claude", "bold") | self.c.A_REVERSE if i == st["tab"] else dim
            width = self.put(ty, x, f" {name} ", a)
            st["hits"].append((ty, x, x + width, ("tab", i)))
            x += width + 1
        spent_days = [v for _d, v in usage_days(hist, now, self.USAGE_DAYS)]
        total, working = sum(spent_days), sum(1 for v in spent_days if v > 0)
        right = _(f"last {self.USAGE_DAYS} days · ${total:.2f}", f"{self.USAGE_DAYS} derniers jours · ${total:.2f}")
        if working:
            right += _(f" · ${total / working:.2f} a working day", f" · ${total / working:.2f} par jour travaillé")
        if text_width(right) <= w - 3 - x:
            self.put(ty, w - 2 - text_width(right), right, dim)
        wide = w >= 90 and bool(rows)
        lw = w - 44 if wide else w
        self.put(ty + 1, 0, "─" * lw, dim)
        if wide:
            self.put(ty + 1, lw + 2, "─" * (w - lw - 2), dim)
        top = ty + 2
        visible = max(1, h - 4 - top)  # a row under the list: the scroll mark and the budget's
        st["visible"] = visible
        if not rows:
            empty = _("No spending in the last 28 days.", "Aucune dépense ces 28 derniers jours.") if hist["days"] else \
                _("No usage yet: ccbar notes what your sessions spend each time Claude Code renders the status line.",
                  "Pas encore d'usage : ccbar note ce que tes sessions dépensent à chaque rendu de la status line.")
            for r, part in enumerate(wrap_words(empty, max(10, w - 6))[:visible]):
                self.put(top + r, 2, part, dim)
            return
        self.draw_usage_list(top, visible, lw, rows, sel)
        if wide:
            self.draw_usage_details(top, h - 4, lw + 2, w)
        elif not self.msg:
            self.put(h - 3, 1, fit(self.usage_summary(), w - 2), dim)

    def draw_usage_list(self, top, visible, lw, rows, sel):
        st = self.uv
        dim = self.attr(None, "dim")
        days = st["tab"] == 0
        off = st["off"]
        if sel < off:
            off = sel
        if sel >= off + visible:
            off = sel - visible + 1
        off = st["off"] = max(0, min(off, len(rows) - visible))
        labw = min(max(text_width(label) for _k, label, _v in rows), max(8, lw // 3))
        bx = 2 + labw + (3 if days else 2)
        amount_end = lw - 7  # the amounts end there, right-aligned
        bw = max(1, amount_end - 9 - bx)
        budget = budget_for(self.cfg, "today") if days else 0
        scale = bw / max([v for _k, _l, v in rows] + [budget, 0.01])
        line_x = bx + min(bw, round(budget * scale)) if budget else None
        today = datetime.date.fromtimestamp(time.time())
        for r, (key, label, v) in enumerate(rows[off:off + visible]):
            y, on = top + r, off + r == sel
            st["hits"].append((y, 0, lw, off + r))
            if on:
                self.put(y, 0, "❯", self.attr("claude", "bold"))
            strong = on or (days and key == today)
            self.put(y, 2, fit_start(label, labw) if st["tab"] == 1 else fit(label, labw),
                     self.attr(None, "bold") if strong else dim if days else 0)
            bar = max(1, round(v * scale)) if v > 0 else 0
            if bar:
                self.put(y, bx, "█" * min(bar, bw), self.attr(None, "bold") if on else self.attr("claude"))
            if line_x is not None and bar < line_x - bx + 1:
                self.put(y, line_x, "┆", self.attr("yellow"))
            amount = f"${v:.2f}" if v > 0 else "·"
            self.put(y, amount_end - text_width(amount), amount, self.attr(None, "bold") if on else 0 if v > 0 else dim)
        y = top + min(visible, len(rows) - off)
        if len(rows) > visible:
            mark = _(f"{off + 1}-{off + visible} of {len(rows)}", f"{off + 1}-{off + visible} sur {len(rows)}")
            mark += " ↓" if off + visible < len(rows) else " ↑" if off else ""
            self.put(y, 2, mark, dim)
        if line_x is not None:
            self.put(y, line_x, clip("└ " + _(f"budget {fmt_money(budget)}", f"budget {fmt_money(budget)}"), max(0, lw - line_x)),
                     self.attr("yellow"))

    def usage_detail(self):
        """The picked row's details: (title, [(text, attr)] summary, [(heading, [(name, cost)], bar color, the cost
        of a full bar)])."""
        st = self.uv
        hist = st["history"]
        key, label, v = st["rows"][st["sel"]]
        if st["tab"] == 0:
            day = key.isoformat()
            budget = budget_for(self.cfg, "today")
            summary = [(f"${v:.2f}", self.attr(None, "bold"))]
            if budget and v:
                summary.append((_(f" · {v / budget * 100:.0f}% of the day's budget", f" · {v / budget * 100:.0f} % du budget du jour"),
                                self.attr(None, "dim")))
            return label, summary, [(_("Projects", "Projets"), [(short_home(n), c) for n, c in usage_split(hist, "projects", day)],
                                     "claude", v), (_("Models", "Modèles"), usage_split(hist, "models", day), "blue", v)]
        group = USAGE_TABS[st["tab"]]
        scope = {"project" if group == "projects" else "model": key}
        total = sum(c for _k, _l, c in st["rows"])
        summary = [(f"${v:.2f}", self.attr(None, "bold")),
                   (_(f" over {self.USAGE_DAYS} days · {v / total * 100:.0f}% of all",
                      f" en {self.USAGE_DAYS} jours · {v / total * 100:.0f} % du total"), self.attr(None, "dim"))]
        now = time.time()
        periods = [(_("Today", "Aujourd'hui"), spent(hist, "today", now, **scope)),
                   (_("This week", "Cette semaine"), spent(hist, "week", now, **scope)),
                   (_("This month", "Ce mois"), spent(hist, "month", now, **scope))]
        days = [(day_label(d), c) for d, c in usage_item_days(hist, group, key, now, self.USAGE_DAYS)]
        return label, summary, [("", periods, None, 0), (_("Days", "Jours"), days, "claude", max([c for _d, c in days] + [0]))]

    def usage_summary(self):
        """The picked row's details in one line, for a terminal too narrow for its pane."""
        title, summary, parts = self.usage_detail()
        out = title + " · " + "".join(t for t, _a in summary).lstrip(" ·")
        for heading, items, _color, _full in parts:
            if items:
                out += " · " + ", ".join(f"{name} ${c:.2f}" for name, c in items[:3])
        return out

    def draw_usage_details(self, top, bottom, x0, x1):
        """The pane on the right: the picked day split by project and by model; or the picked project or model,
        its periods and its days. Then the keys."""
        dim = self.attr(None, "dim")
        title, summary, parts = self.usage_detail()
        self.pane_title(top, x0, x1, fit(title, x1 - x0 - 6))
        width = x1 - x0 - 4
        x = x0 + 2
        y = top + 1
        xx = x
        for text, a in summary:
            xx += self.put(y, xx, clip(text, max(0, x + width - xx)), a)
        foot = 3  # a blank row, g, the csv
        y += 2
        if not any(items for _h, items, _c, _f in parts):
            self.put(y, x, fit(_("Nothing spent that day.", "Rien de dépensé ce jour-là.") if summary[0][0] == "$0.00" else
                               _("No split by project or model recorded for that day.",
                                 "Aucune répartition par projet ou modèle notée ce jour-là."), width), dim)
            y += 2
        nw = min(16, max([text_width(n) for _h, items, color, _f in parts if color for n, _c in items] + [8]))
        bw = max(0, min(14, width - nw - 12))
        for heading, items, color, full in parts:
            if not items or y >= bottom - foot:
                continue
            if heading:
                self.put(y, x, heading, self.attr("claude", "bold"))
                y += 1
            room = bottom - 2 - y  # the last rows: a blank one, g and the csv
            shown = items if len(items) <= room else items[:max(0, room - 1)]
            namew = nw if color else min(20, max(text_width(n) for n, _c in items))
            for name, c in shown:
                self.put(y, x, fit_start(name, namew) if "/" in name else fit(name, namew), 0 if color else dim)
                if color and bw:
                    self.put(y, x + nw + 1, "█" * max(1, min(bw, round(c / (full or c) * bw))), self.attr(color))
                amount = f"${c:.2f}"
                self.put(y, x + width - 2 - text_width(amount), amount, dim if color else self.attr(None, "bold"))
                y += 1
            if len(shown) < len(items):
                self.put(y, x, _(f"… {len(items) - len(shown)} more", f"… {len(items) - len(shown)} de plus"), dim)
                y += 1
            y += 1
        y = min(y, bottom - 1)
        if y > top + 1:
            n = self.put(y, x, "g", self.attr("claude", "bold"))
            n += 1 + self.put(y, x + n + 1, clip(_("set the budgets", "régler les budgets"), width - n - 1), dim)
            self.uv["hits"].append((y, x, x + n, "g"))
            n = self.put(y + 1, x, "ccbar usage --csv")
            self.put(y + 1, x + n + 1, clip(_("exports it all", "exporte tout"), max(0, width - n - 1)), dim)

    def change_field(self, k, target, key, field, defaults):
        """One option of `target` changed by a key: ←→ step it, ⏎ types it (toggles a yes/no, steps a list).
        A value back at its default leaves the target. The options and the settings share it."""
        label, kind, choices = field
        current = target.get(key, defaults.get(key))
        step = -1 if k == self.c.KEY_LEFT else 1

        def set_value(v):
            if v == defaults.get(key):
                target.pop(key, None)
            else:
                target[key] = v

        if kind == "bool":
            set_value(not current)
        elif kind == "choice" and key in COLOR_KEYS and self.is_enter(k):
            v = self.prompt(_("Color: a name or #rrggbb", "Couleur : un nom ou #rrvvbb"),
                            current if isinstance(current, str) else "")
            v = (v or "").strip().lower()
            if v and not v.startswith("#") and HEX.match("#" + v):
                v = "#" + v
            if is_color(v) and not (key == "bg" and v == "auto"):
                set_value(v)
            elif v:
                self.msg = "✗ " + _(f"not a color: {v}", f"pas une couleur : {v}")
        elif kind == "choice":
            i = choices.index(current) if current in choices else 0
            set_value(choices[(i + step) % len(choices)])
        elif kind == "int":
            if self.is_enter(k):
                v = self.prompt(label, current)
                if v is not None and v.strip().isdigit():
                    set_value(int(v))
            else:
                set_value(max(0, int(current or 0) + step))
        elif kind == "num":
            if self.is_enter(k):
                v = self.prompt(label, fmt_num(current or 0))
                try:
                    n = float((v or "").strip().replace(",", "."))
                except ValueError:
                    n = None
                if n is not None and n >= 0:
                    set_value(int(n) if n == int(n) else n)
            else:
                set_value(max(0, int(float(current or 0)) + step))
        elif kind == "combo":
            if self.is_enter(k):
                v = self.prompt(label.split(" (")[0], current or "")
                if v is not None:
                    set_value(v)
            else:
                i = choices.index(current) if current in choices else -1
                set_value(choices[(i + step) % len(choices)])
        elif kind == "text" and (self.is_enter(k) or k == " "):
            v = self.prompt(label, current or "")
            if v is not None:
                set_value(v)

    def edit_item(self, item):
        """The element's options, in place of the inspector: the canvas above shows each change as it is made.
        ↑↓ pick an option, ←→ change it, ⏎ types it, r resets it, tab goes to the next group, esc back."""
        groups = option_groups(item)
        self.editing = {"item": item, "groups": groups, "keys": [k for _t, keys in groups for k in keys],
                        "fields": item_fields(item), "defaults": {**COMMON_DEFAULTS, **MODULES[item["type"]]["defaults"]},
                        "sel": 0, "off": 0}
        try:
            with self.in_context("options"):
                self._edit_item()
        finally:
            self.editing, self.opt_hits, self.msg = None, [], ""

    def _edit_item(self):
        """The loop of the options in place, and of the settings (a view: the other views' keys go there)."""
        st = self.editing
        item, keys = st["item"], st["keys"]
        view = bool(st.get("settings"))
        label = st.get("label", short_label)
        starts = [sum(len(g[1]) for g in st["groups"][:n]) for n in range(len(st["groups"]))]
        c = self.c
        while True:
            self.draw()
            k = self.key()
            self.msg = ""
            if k == c.KEY_MOUSE:
                k = self.options_mouse() if self.mouse else None
            if k is None:
                continue
            if k == self.LEAVE:
                return
            k = {"h": c.KEY_LEFT, "l": c.KEY_RIGHT, "k": c.KEY_UP, "j": c.KEY_DOWN}.get(k, k)
            key = keys[st["sel"]]
            if k in ("\x1b", "q"):
                return
            if view and k != "\t" and k != self.btab() and self.view_switch(k):  # tab is the next group here
                return
            if k == "?":
                self.show_keys()
            elif k == c.KEY_UP:
                st["sel"] = (st["sel"] - 1) % len(keys)
            elif k == c.KEY_DOWN:
                st["sel"] = (st["sel"] + 1) % len(keys)
            elif k in (c.KEY_HOME, c.KEY_END):  # the first option, the last
                st["sel"] = 0 if k == c.KEY_HOME else len(keys) - 1
            elif k == "\t" or k == self.btab():  # the first option of the next (previous) group
                g = max(n for n, s in enumerate(starts) if s <= st["sel"])
                st["sel"] = starts[(g + (1 if k == "\t" else -1)) % len(starts)]
            elif k == "r":
                item.pop(key, None)
                self.msg = _(f"{label(key)}: back to its default", f"{label(key)} : retour au défaut")
            elif k in (c.KEY_LEFT, c.KEY_RIGHT) or self.is_enter(k) or k == " ":
                self.change_field(k, item, key, st["fields"][key], st["defaults"])
                if key == "when" and item.get("when"):
                    try:
                        parse_when(item["when"])
                    except ValueError as e:
                        self.msg = "✗ " + str(e)

    def options_mouse(self):
        """A mouse event while the options are open, as a key: a click focuses an option (on its value, changes
        it), a double-click is ⏎, the wheel moves; a click on the canvas or the header goes back to the line and
        is handled there."""
        x, y, kind = self.mouse
        if kind in ("up", "down"):
            return self.c.KEY_UP if kind == "up" else self.c.KEY_DOWN
        if kind == "release":
            return None
        if y < self.inspector[0]:
            if self.editing.get("settings"):  # a view: a click on another tab goes there, the canvas is to look at
                return self.tab_click(x, y, kind)
            self.pending = self.c.KEY_MOUSE  # self.mouse stays: the main loop gets this event
            return "\x1b"
        hit = [hh for hh in self.opt_hits if hh[0] == y and hh[1] <= x < hh[2]]
        if not hit:
            return None
        self.editing["sel"] = hit[0][3]
        if kind == "double":
            return "\n"
        return self.c.KEY_RIGHT if x >= hit[0][4] else None

    # -- actions
    def nav(self, d):
        li, zone, i = self.sel
        if d in ("L", "R"):
            items = self.flat(li)
            if not items:
                return
            pos = items.index((zone, i)) if (zone, i) in items else 0
            pos = max(0, min(len(items) - 1, pos + (-1 if d == "L" else 1)))
            self.sel = [li, *items[pos]]
            return
        r = self.sel_row
        t = r + (-1 if d == "U" else 1)
        if not 0 <= t < len(self.rowpos):
            return
        cx = next((x for ref, x in self.rowpos[r][1] if ref == (zone, i)), 0)
        target_li, candidates = self.rowpos[t]
        if candidates:
            ref = min(candidates, key=lambda c: abs(c[1] - cx))[0]
            self.sel = [target_li, *ref]
        else:
            self.sel = [target_li, None, None]

    def move(self, d):
        li, zone, i = self.sel
        if zone is None:
            return
        self.checkpoint()
        lines = self.lines()
        line = lines[li]
        if d == "L":
            if i > 0:
                line[zone][i - 1], line[zone][i] = line[zone][i], line[zone][i - 1]
                self.sel = [li, zone, i - 1]
            elif zone != "left":
                prev = ZONES[ZONES.index(zone) - 1]
                line[prev].append(line[zone].pop(i))
                self.sel = [li, prev, len(line[prev]) - 1]
        elif d == "R":
            if i < len(line[zone]) - 1:
                line[zone][i + 1], line[zone][i] = line[zone][i], line[zone][i + 1]
                self.sel = [li, zone, i + 1]
            elif zone != "right":
                nxt = ZONES[ZONES.index(zone) + 1]
                line[nxt].insert(0, line[zone].pop(i))
                self.sel = [li, nxt, 0]
        else:
            t = li + (-1 if d == "U" else 1)
            item = line[zone].pop(i)
            if t < 0:
                lines.insert(0, make_line())
                t = 0
            elif t >= len(lines):
                lines.append(make_line())
            dest = lines[t][zone]
            j = min(i, len(dest))
            dest.insert(j, item)
            self.sel = [t, zone, j]

    def add(self):
        t = self.pick_module()
        if not t:
            return
        self.checkpoint()
        li, zone, i = self.insertion()
        self.lines()[li][zone].insert(i, {"type": t})
        self.sel = [li, zone, i]
        self.msg = MODULES[t]["name"] + _(" added · ⇧+arrows to place it · ⏎ for its options",
                                          " ajouté · ⇧+flèches pour le placer · ⏎ pour ses options")

    def duplicate(self):
        item = self.sel_item()
        if not item:
            return
        self.checkpoint()
        li, zone, i = self.sel
        self.lines()[li][zone].insert(i + 1, copy.deepcopy(item))
        self.sel = [li, zone, i + 1]
        self.msg = _("duplicated · pick which parts each copy shows (⏎) and place them anywhere",
                     "dupliqué · règle les morceaux affichés de chaque copie (⏎) et place-les où tu veux")

    def delete(self):
        li, zone, i = self.sel
        if zone is None:
            return self.delete_line()
        self.checkpoint()
        line = self.lines()[li]
        line[zone].pop(i)
        if i < len(line[zone]):
            self.sel = [li, zone, i]
        elif i > 0:
            self.sel = [li, zone, i - 1]
        else:
            items = self.flat(li)
            self.sel = [li, *(items[-1] if items else (None, None))]

    def delete_line(self):
        li = self.sel[0]
        n = len(self.flat(li))
        if n and not self.confirm(_(f"Delete line {li + 1} and its {n} elements?",
                                    f"Supprimer la ligne {li + 1} et ses {n} éléments ?")):
            return
        self.checkpoint()
        self.lines().pop(li)
        self.sel = [min(li, len(self.lines()) - 1), None, None]
        self.fix_sel()

    def cycle(self, key, names):
        item = self.sel_item()
        if not item:
            return
        self.checkpoint()
        defaults = {**COMMON_DEFAULTS, **MODULES.get(item["type"], {"defaults": {}})["defaults"]}
        current = item.get(key, defaults[key])
        nxt = names[(names.index(current) + 1) % len(names)] if current in names else names[0]
        if nxt == defaults[key]:
            item.pop(key, None)
        else:
            item[key] = nxt
        self.msg = f"{OPTS[key][0].lower()}: {nxt}"

    def save(self):
        if self.path:
            write_layout_file(self.path, self.cfg)
            self.saved = self.snapshot()
            self.msg = "✓ " + _("saved to", "sauvegardé dans") + f" {self.path}"
            return
        write_json(CONF_PATH, pruned(self.cfg))
        self.saved = self.snapshot()
        sync_if_installed(self.cfg)
        self.msg = "✓ " + _("saved to", "sauvegardé dans") + f" {CONF_PATH}"

    def handle(self, k):
        c = self.c
        self.msg = ""
        arrows = {c.KEY_LEFT: "L", c.KEY_RIGHT: "R", c.KEY_UP: "U", c.KEY_DOWN: "D",
                  "h": "L", "l": "R", "k": "U", "j": "D"}
        shifted = {c.KEY_SLEFT: "L", c.KEY_SRIGHT: "R", c.KEY_SR: "U", c.KEY_SF: "D",
                   "H": "L", "L": "R", "K": "U", "J": "D"}
        if k == c.KEY_MOUSE:
            return True if self.moving or self.previewing or not self.mouse else self.on_mouse()
        if self.moving:
            if k in arrows or k in shifted:
                self.move(arrows.get(k) or shifted.get(k))
            elif k in ("m", "\x1b") or self.is_enter(k):
                self.moving = False
                self.fix_sel()
            return True
        if k in shifted:
            self.move(shifted[k])
        elif k in arrows:
            self.nav(arrows[k])
        elif k == "m":
            self.moving = bool(self.sel_item())
        elif k == "a":
            self.add()
        elif k == "y":
            self.duplicate()
        elif k in ("d", "x", c.KEY_DC):
            self.delete()
        elif k == "D":
            self.delete_line()
        elif k == "n":
            self.checkpoint()
            li = self.sel[0] + 1
            self.lines().insert(li, make_line())
            self.sel = [li, None, None]
        elif self.is_enter(k) or k == "e":
            item = self.sel_item()
            if item and item.get("type") in MODULES:
                self.checkpoint()
                self.edit_item(item)
            elif not item:
                self.add()
        elif k == "c":
            self.cycle("color", COLOR_NAMES)
        elif k == "b":
            self.cycle("bg", BG_NAMES)
        elif k == "u":
            self.undo()
        elif k == "U":
            self.redo()
        elif k in self.VIEW_KEYS:  # t o $ g
            self.open_view(self.VIEW_KEYS[k])
        elif k == "\t" or k == self.btab():
            self.open_view(self.next_view_name(1 if k == "\t" else -1))
        elif k == "?":
            self.show_keys()
        elif k == "v":
            self.clean = not self.clean
        elif k == "w":
            self.cycle_width()
        elif k == "p":
            self.real = not self.real
            if self.real and not os.path.exists(LAST_INPUT):
                self.real = False
                self.msg = _("no real data yet: install (i), then send a message in Claude Code",
                             "pas encore de données réelles : installe (i) puis envoie un message dans Claude Code")
        elif k == "s":
            self.save()
        elif k == "S":
            self.save_as()
        elif k == "i":
            install(self.cfg)
            self.saved = self.snapshot()
            self._installed = (None, False)
            self.msg = "✓ " + _("installed in settings.json · shows up at Claude Code's next refresh",
                                "installé dans settings.json · visible au prochain rafraîchissement de Claude Code")
        elif k == "R" and self.confirm(_("Reset to the default layout?", "Revenir à la configuration par défaut ?")):
            self.checkpoint()
            previous = self.cfg.get("previous_statusline")
            self.cfg = copy.deepcopy(DEFAULT_CONFIG)
            if previous:
                self.cfg["previous_statusline"] = previous
            self.sel = [0, None, None]
            self.fix_sel()
        elif k in ("q", "\x1b"):
            if not self.dirty():
                return False
            self.msg = _("Unsaved changes: save them before quitting?",
                         "Modifications non sauvées : les sauver avant de quitter ?")
            with self.in_context("quit"):
                self.draw()
                k2 = self.key()
            self.msg = ""
            if k2 == "s":
                self.save()
                return False
            if k2 == "q":
                return False
        return True

    def run(self):
        if self.welcoming:
            self.welcome()
        while True:
            self.draw()
            k = self.key()
            if k is not None and not self.handle(k):
                return


def editable_config(path):
    """The config the editor shows for a layout file: yours with the file applied, or yours if it is new."""
    if not os.path.exists(path):
        return load_config()
    cfg, commands, trusted = project_config(load_config(), path)
    if not trusted:
        raise ValueError(_(f"{path} runs commands you have not trusted: check them with ccbar project, then ccbar trust",
                           f"{path} lance des commandes non approuvées : vérifie-les avec ccbar project, puis ccbar trust"))
    return cfg


def write_layout_file(path, cfg):
    """Write a layout file from the editor: the full layout, the theme only when it differs from yours."""
    layout = layout_of(cfg)
    if cfg.get("theme") != load_config().get("theme"):
        layout["theme"] = cfg["theme"]
    path = os.path.abspath(path)
    write_json(path, layout)
    if layout_commands(layout):
        trust(path)  # you just wrote it


def cmd_editor(path=None):
    try:
        import curses
    except ImportError:
        print(_("The editor needs curses, which Windows' Python lacks: pip install windows-curses (pipx and pip\n"
                "installs of ccbar-statusline bring it). ccbar preview, load and the other commands work without it.",
                "L'éditeur a besoin de curses, absent du Python de Windows : pip install windows-curses (les installations\n"
                "pipx et pip de ccbar-statusline l'apportent). ccbar preview, load et les autres commandes marchent sans."),
              file=sys.stderr)
        sys.exit(1)
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print(__doc__)
        return
    if path:
        editable_config(path)  # refuse before the screen opens
    locale.setlocale(locale.LC_ALL, "")
    os.environ.setdefault("ESCDELAY", "25")
    first = not path and not os.path.exists(CONF_PATH)
    curses.wrapper(lambda scr: Editor(scr, path, welcome=first).run())


# --------------------------------------------------------------------------- doctor


def ago(seconds):
    seconds = max(0, int(seconds))
    if seconds < 90:
        return _(f"{seconds} s ago", f"il y a {seconds} s")
    if seconds < 5400:
        return _(f"{seconds // 60} min ago", f"il y a {seconds // 60} min")
    if seconds < 172800:
        return _(f"{seconds // 3600} h ago", f"il y a {seconds // 3600} h")
    return _(f"{seconds // 86400} days ago", f"il y a {seconds // 86400} jours")


class kept_files:
    """Put files back as they were (content and dates) after running something that may write them."""

    def __init__(self, *paths):
        self.paths = paths

    def __enter__(self):
        self.saved = {}
        for path in self.paths:
            try:
                with open(path, "rb") as f:
                    self.saved[path] = (f.read(), os.stat(path))
            except OSError:
                self.saved[path] = None

    def __exit__(self, *exc):
        for path, kept in self.saved.items():
            try:
                if kept is None:
                    if os.path.exists(path):
                        os.remove(path)
                    continue
                with open(path, "wb") as f:
                    f.write(kept[0])
                os.utime(path, ns=(kept[1].st_atime_ns, kept[1].st_mtime_ns))
            except OSError:
                pass


def project_settings_overrides(folder):
    """Claude Code settings files of a project (folder or its parents) that set their own statusLine."""
    out, d = [], os.path.abspath(folder)
    home = os.path.realpath(HOME)
    while True:
        for name in ("settings.json", "settings.local.json"):
            path = os.path.join(d, ".claude", name)
            if os.path.realpath(path) == os.path.realpath(SETTINGS):
                continue
            try:
                with open(path, encoding="utf-8") as f:
                    if "statusLine" in json.load(f):
                        out.append(path)
            except (OSError, ValueError, TypeError):
                pass
        parent = os.path.dirname(d)
        if parent == d or os.path.realpath(d) == home:
            return out
        d = parent


SLOW_RENDER = 0.5  # seconds: past this the doctor says the render is slow
SLOW_ELEMENT = 0.3  # and names an element that takes this long on its own


def render_costs(data, cfg, raw="", sample=False):
    """(seconds for the whole render, [(seconds, item)] slowest first). Each is timed from cold caches, as in
    the fresh process Claude Code starts at each refresh; an element's time includes what it reads or runs."""
    def cold():
        _git_cache.clear()
        _status_cache.clear()
    cold()
    t0 = time.perf_counter()
    try:
        render_text(data, cfg, raw, sample)
    except Exception:
        pass  # the doctor reports a failing render elsewhere
    whole = time.perf_counter() - t0
    costs = []
    for line in cfg["lines"]:
        for z in ZONES:
            for it in line[z]:
                cold()
                t0 = time.perf_counter()
                try:
                    render_item(Ctx(data, cfg, raw, sample), it, None)
                except Exception:
                    pass
                costs.append((time.perf_counter() - t0, it))
    cold()
    costs.sort(key=lambda c: -c[0])
    return whole, costs


def doctor_checks(folder=None):
    """[(level, title, hint)] with level in ok / warn / fail / info."""
    folder = folder or os.getcwd()
    out = []

    def add(level, title, hint=""):
        out.append((level, title, hint))

    add("info", f"ccbar {__version__} · {SELF}", f"Python {sys.version.split()[0]} · {sys.executable}")

    # Claude Code settings
    try:
        settings = read_settings()
    except (OSError, ValueError) as e:
        settings = None
        add("fail", _(f"{SETTINGS} is not valid JSON", f"{SETTINGS} n'est pas du JSON valide"),
            _(f"Claude Code ignores it: fix it ({e})", f"Claude Code l'ignore : corrige-le ({e})"))
    entry = (settings or {}).get("statusLine")
    if settings is not None and not entry:
        add("fail", _("ccbar is not installed in Claude Code", "ccbar n'est pas installé dans Claude Code"),
            _(f"no statusLine in {SETTINGS}: run ccbar install", f"pas de statusLine dans {SETTINGS} : lance ccbar install"))
    elif entry and not is_ours(entry):
        add("fail", _("Claude Code runs another status line", "Claude Code lance une autre status line"),
            f"{entry.get('command') if isinstance(entry, dict) else entry}  →  ccbar install")
    elif entry:
        command = str(entry.get("command", ""))
        try:
            # Windows paths: backslashes are separators there, not escapes
            words = shlex.split(command.replace("\\", "/") if WINDOWS else command)
        except ValueError:
            words = command.split()
        scripts = [w for w in words if w.endswith(".py") or os.path.basename(w) in ("ccbar", "ccbar.exe")]
        missing = [w for w in scripts if not os.path.exists(os.path.expanduser(w))]
        if missing:
            add("fail", _(f"the status line command points at a missing file: {missing[0]}",
                          f"la commande de la status line vise un fichier absent : {missing[0]}"),
                _("run ccbar install again from the copy you use", "relance ccbar install depuis la copie que tu utilises"))
        else:
            add("ok", _("installed in ", "installé dans ") + SETTINGS, command)
            ours = (SELF, os.path.join(os.path.dirname(SELF), LAUNCHER))
            other = [w for w in scripts if w.endswith(".py") and not any(same_file(w, p) for p in ours)]
            if other:
                add("warn", _(f"Claude Code runs another copy of ccbar: {other[0]}",
                              f"Claude Code lance une autre copie de ccbar : {other[0]}"),
                    _(f"this one is {SELF}; ccbar install makes Claude Code use it",
                      f"celle-ci est {SELF} ; ccbar install la fait utiliser par Claude Code"))
        if not managed_by() and any(same_file(w, SELF) for w in scripts):
            add("warn", _("Claude Code runs ccbar.py directly: Python compiles it at every render",
                          "Claude Code lance ccbar.py directement : Python le compile à chaque rendu"),
                _("ccbar install makes each render about 70 ms faster", "ccbar install rend chaque rendu environ 70 ms plus rapide"))
        if settings.get("disableAllHooks"):
            add("fail", _("disableAllHooks is on: Claude Code shows no custom status line",
                          "disableAllHooks est activé : Claude Code n'affiche aucune status line perso"),
                _(f"remove it from {SETTINGS}", f"retire-le de {SETTINGS}"))
        for path in project_settings_overrides(folder):
            add("warn", _(f"this project sets its own status line: {path}", f"ce projet définit sa propre status line : {path}"),
                _("it replaces yours here: remove its statusLine to see ccbar", "elle remplace la tienne ici : retire son statusLine pour voir ccbar"))
        # the exact command, as Claude Code runs it
        sample = sample_data()
        sample["workspace"]["current_dir"] = sample["cwd"] = folder
        try:
            with kept_files(LAST_INPUT, LAST_COLUMNS, HISTORY):  # Claude Code's last input is not ours to replace
                t0 = time.time()
                r = subprocess.run(command, shell=True, input=json.dumps(sample), capture_output=True, text=True,
                                   timeout=10, env=dict(os.environ, COLUMNS="104", CCBAR_DOCTOR="1"))
                took = time.time() - t0
            lines = [ln for ln in r.stdout.splitlines() if ln.strip()]
            first = re.sub(r"\x1b\[[0-9;]*m|\x1b\]8;;[^\x07]*\x07", "", lines[0]).strip() if lines else ""
            if r.returncode != 0:
                add("fail", _(f"the status line command fails (exit {r.returncode})", f"la commande de la status line échoue (code {r.returncode})"),
                    (r.stderr or r.stdout).strip().splitlines()[-1] if (r.stderr or r.stdout).strip() else command)
            elif not lines:
                add("fail", _("the status line command prints nothing", "la commande de la status line n'affiche rien"),
                    _("check your layout: ccbar preview -s", "vérifie ta disposition : ccbar preview -s"))
            elif first.startswith("ccbar:"):
                add("fail", _("ccbar fails while rendering", "ccbar échoue pendant le rendu"), first)
            else:
                add("ok", _(f"the command works: {len(lines)} lines in {took * 1000:.0f} ms",
                            f"la commande marche : {len(lines)} lignes en {took * 1000:.0f} ms"), first[:100])
                if took > 1:
                    add("warn", _("the status line is slow", "la status line est lente"),
                        _("Claude Code waits for it at each update: see the slow elements below",
                          "Claude Code l'attend à chaque mise à jour : vois les éléments lents plus bas"))
        except subprocess.TimeoutExpired:
            add("fail", _("the status line command takes more than 10 s", "la commande de la status line prend plus de 10 s"),
                _("a cmd element probably hangs", "un élément cmd bloque sans doute"))
        except OSError as e:
            add("fail", _("the status line command cannot start", "la commande de la status line ne démarre pas"), str(e))

    # config
    if os.path.exists(CONF_PATH):
        try:
            with open(CONF_PATH, encoding="utf-8") as f:
                json.load(f)
        except (OSError, ValueError) as e:
            add("fail", _(f"{CONF_PATH} is not valid JSON: the default layout is shown",
                          f"{CONF_PATH} n'est pas du JSON valide : la disposition par défaut s'affiche"), str(e))
    else:
        add("info", _("no config yet: the default layout is shown (ccbar opens the editor)",
                      "pas encore de config : la disposition par défaut s'affiche (ccbar ouvre l'éditeur)"))
    cfg, project = effective_config(folder)
    if project:
        try:
            _cfg, commands, trusted = project_config(load_config(), project)
            add("info", _("project config: ", "config du projet : ") + project)
            if not trusted:
                add("warn", _("its commands are not trusted, so they are not run", "ses commandes ne sont pas approuvées, donc pas lancées"),
                    _("ccbar project to read them, ccbar trust to allow them", "ccbar project pour les lire, ccbar trust pour les autoriser"))
        except (ValueError, OSError) as e:
            add("warn", _(f"{project} is ignored: {e}", f"{project} est ignoré : {e}"))
    unknown = sorted({it.get("type") for line in cfg["lines"] for z in ZONES for it in line[z]
                      if isinstance(it, dict) and it.get("type") not in MODULES})
    if unknown:
        add("warn", _("unknown elements are skipped: ", "éléments inconnus ignorés : ") + ", ".join(map(str, unknown)),
            _("written by a newer ccbar? ccbar update", "écrits par un ccbar plus récent ? ccbar update"))
    theme = str(cfg.get("theme") or "none")
    if theme not in THEMES:
        if not PRESET_NAME.match(theme) or not os.path.exists(theme_path(theme)):
            add("warn", _(f"no theme named '{theme}': your terminal's colors are used",
                          f"aucun thème nommé « {theme} » : les couleurs du terminal sont utilisées"),
                _("ccbar themes lists them", "ccbar themes les liste"))
        elif read_theme(theme)[1]:
            add("warn", _(f"theme '{theme}': ", f"thème « {theme} » : ") + "; ".join(read_theme(theme)[1]),
                theme_path(theme))
    for it in (it for line in cfg["lines"] for z in ZONES for it in line[z] if it.get("when")):
        try:
            parse_when(it["when"])
        except ValueError as e:
            add("warn", _(f"{item_name(it)}: its condition '{it['when']}' is ignored",
                          f"{item_name(it)} : sa condition « {it['when']} » est ignorée"), str(e))
    if not any(line[z] for line in cfg["lines"] for z in ZONES):
        add("fail", _("the layout is empty", "la disposition est vide"), _("ccbar to add elements", "ccbar pour ajouter des éléments"))

    # the render time, with what Claude Code last sent: it waits for the status line at each refresh
    data, raw = load_last_input()
    sample = data is None
    whole, costs = render_costs(sample_data() if sample else data, cfg, raw, sample)
    ms = f"{whole * 1000:.0f} ms"
    with_what = _("with sample data (no call from Claude Code yet)", "avec les données d'exemple (pas encore d'appel de Claude Code)") \
        if sample else _("with Claude Code's last input", "avec la dernière entrée de Claude Code")
    heaviest = " · ".join(f"{item_name(it)} {took * 1000:.0f} ms" for took, it in costs[:3] if took >= 0.001)
    if whole > SLOW_RENDER:
        add("warn", _(f"the render takes {ms} {with_what}", f"le rendu prend {ms} {with_what}"),
            _("Claude Code waits for it at each refresh; the heaviest: ", "Claude Code l'attend à chaque rafraîchissement ; les plus lourds : ")
            + heaviest)
    else:
        add("ok", _(f"render: {ms} {with_what}", f"rendu : {ms} {with_what}"),
            _("the heaviest: ", "les plus lourds : ") + heaviest if heaviest else "")
    for took, it in costs:
        if took > SLOW_ELEMENT:
            add("warn", _(f"slow element: {item_name(it)} ({took * 1000:.0f} ms)",
                          f"élément lent : {item_name(it)} ({took * 1000:.0f} ms)"),
                it.get("command", "") if it.get("type") == "cmd" else "")

    # what Claude Code last sent
    try:
        when = os.path.getmtime(LAST_INPUT)
        last = load_last_input()[0] or {}
        cols = load_last_columns()
        extra = " · ".join(x for x in (f"Claude Code {last['version']}" if last.get("version") else "",
                                       _(f"{cols} columns", f"{cols} colonnes") if cols else "") if x)
        add("ok", _("last call from Claude Code ", "dernier appel de Claude Code ") + ago(time.time() - when), extra)
    except OSError:
        add("warn", _("Claude Code has not run ccbar yet", "Claude Code n'a pas encore lancé ccbar"),
            _("restart Claude Code: it reads the status line setting when it starts",
              "redémarre Claude Code : il lit le réglage de la status line au démarrage"))

    # terminal
    enc = (locale.getpreferredencoding(False) or "").lower().replace("-", "")
    if no_color():
        add("info", _("NO_COLOR is set: no colors (a background shows as reverse video)",
                      "NO_COLOR est défini : pas de couleurs (un fond s'affiche en vidéo inverse)"),
            _("unset NO_COLOR to see them", "retire NO_COLOR pour les voir"))
    if ascii_mode(cfg):
        add("info", _("ASCII mode is on: no Unicode in the status line", "mode ASCII activé : pas d'Unicode dans la status line"),
            _("settings (g) or CCBAR_ASCII=0 to turn it off", "réglages (g) ou CCBAR_ASCII=0 pour l'enlever"))
    elif enc != "utf8":
        add("warn", _(f"the locale is not UTF-8 ({enc or '?'}): bars and symbols may show as '?'",
                      f"la locale n'est pas en UTF-8 ({enc or '?'}) : barres et symboles peuvent s'afficher en « ? »"),
            _("export LANG=en_US.UTF-8, or turn on ASCII mode in the settings (g)",
              "export LANG=fr_FR.UTF-8, ou active le mode ASCII dans les réglages (g)"))
    colors = [it.get(k) for line in cfg["lines"] for z in ZONES for it in line[z] for k in COLOR_KEYS]
    if (cfg.get("theme", "none") != "none" or any(hex_rgb(c) for c in colors)) and \
            os.environ.get("COLORTERM", "").lower() not in ("truecolor", "24bit"):
        add("warn", _("hex colors or a theme are used, but this terminal does not say it shows 24-bit color",
                      "des couleurs hex ou un thème sont utilisés, mais ce terminal n'annonce pas les couleurs 24 bits"),
            _("if colors look wrong, use theme none and named colors", "si les couleurs sont fausses, prends le thème none et des couleurs nommées"))
    return out


def cmd_doctor(args):
    checks = doctor_checks()
    marks = {"ok": ("✓", "green"), "warn": ("⚠", "yellow"), "fail": ("✗", "red"), "info": ("·", None)}
    for level, title, hint in checks:
        mark, color = marks[level]
        print(f"{ansi_code(color, 30)}{mark}\033[0m {title}")
        if hint:
            print(f"  \033[2m{hint}\033[0m")
    fails = sum(1 for c in checks if c[0] == "fail")
    warns = sum(1 for c in checks if c[0] == "warn")
    print()
    if fails:
        print(_(f"{fails} problem(s) to fix", f"{fails} problème(s) à corriger"))
        sys.exit(1)
    print(_("everything looks fine", "tout a l'air bon") + (_(f" ({warns} warning(s))", f" ({warns} avertissement(s))") if warns else ""))


def cmd_edit(args):
    path = args[0] if args else find_project(os.getcwd())
    if not path:
        raise ValueError(_(f"usage: ccbar edit FILE (no {PROJECT_FILE} here or in a parent folder)",
                           f"usage : ccbar edit FICHIER (aucun {PROJECT_FILE} ici ni plus haut)"))
    cmd_editor(path)


def main():
    if WINDOWS:  # the console and pipes default to the ANSI code page there: █, ✻ and ● need UTF-8
        for stream in (sys.stdout, sys.stderr):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except (AttributeError, ValueError):
                pass
    if no_color():
        sys.stdout = Uncolored(sys.stdout)
    args = sys.argv[1:]
    cmd = args[0] if args else ""
    if cmd == "render":
        try:
            cmd_render()
        except Exception as e:  # never break the status line
            print(f"ccbar: {e}")
        if __name__ == "__main__":  # run as a script, not through the launcher or a package's command
            sys.stdout.flush()
            move_to_launcher()
    elif cmd in ("preview", "presets", "save", "load", "delete", "export", "update", "gallery", "project", "trust",
                 "edit", "doctor", "usage", "share", "theme", "themes", "backup", "restore", "check-update",
                 "complete", "completion"):
        commands = {"preview": cmd_preview, "save": cmd_save, "load": cmd_load, "delete": cmd_delete,
                    "export": cmd_export, "update": cmd_update, "presets": lambda _args: cmd_presets(),
                    "gallery": lambda _args: cmd_gallery(), "project": cmd_project, "trust": cmd_trust,
                    "edit": cmd_edit, "doctor": cmd_doctor, "usage": cmd_usage,
                    "share": cmd_share, "theme": cmd_theme, "themes": cmd_themes, "backup": cmd_backup,
                    "restore": cmd_restore, "check-update": cmd_check_update, "complete": cmd_complete,
                    "completion": cmd_completion}
        try:
            commands[cmd](args[1:])
        except ValueError as e:
            print(f"ccbar: {e}", file=sys.stderr)
            sys.exit(1)
    elif cmd == "install":
        cmd_install()
    elif cmd == "uninstall":
        cmd_uninstall()
    elif cmd == "modules":
        cmd_modules()
    elif cmd == "path":
        print(CONF_PATH)
    elif cmd in ("-V", "--version", "version"):
        print(f"ccbar {__version__}")
    elif cmd in ("-h", "--help", "help"):
        print(__doc__)
    elif cmd == "":
        cmd_editor()
    else:
        print(f"ccbar: unknown command '{cmd}'\n{__doc__}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
