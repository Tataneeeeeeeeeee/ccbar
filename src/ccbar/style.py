"""Colors, themes, styles and glyphs, and the ASCII mode."""

import json
import os
import re
import unicodedata

from .i18n import _
from .paths import THEMES_DIR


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
# What the built-in themes look like, for ccbar demo
THEME_DESCRIPTIONS = {
    "none": _("Your terminal's own colors"),
    "catppuccin": _("Soft pastels on a dark background (Catppuccin Mocha)"),
    "nord": _("Cool, muted arctic blues"),
    "dracula": _("Bright, vivid colors on a dark background"),
    "gruvbox": _("Warm, earthy retro colors"),
    "light": _("For light terminals: dark text, light backgrounds"),
}
BASIC_RGB = [(0, 0, 0), (205, 49, 49), (13, 188, 121), (229, 229, 16), (36, 114, 200), (188, 63, 188),
             (17, 168, 205), (229, 229, 229)]


def hex_rgb(value):
    m = HEX.match(value) if isinstance(value, str) else None
    if not m:
        return None
    h = m.group(1) if len(m.group(1)) == 6 else "".join(c * 2 for c in m.group(1))
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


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
    from .presets import PRESET_NAME  # here, not at the top: presets imports style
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
        return {}, [_("a theme is a JSON object")]
    problems = []
    base = data.get("base", "none")
    if base not in THEMES:
        problems.append(_("unknown base '{base}' (bases: {themes})", base=base, themes=", ".join(THEMES)))
        base = "none"
    palette = dict(THEMES[base])
    colors = data.get("colors", {})
    if not isinstance(colors, dict):
        return palette, problems + [_("\"colors\" is not an object")]
    for key, value in colors.items():
        if key not in THEMEABLE:
            problems.append(_("unknown color name '{key}'", key=key))
        elif not isinstance(value, str) or not HEX.match(value):
            problems.append(_("{key}: '{value}' is not a #rrggbb color", key=key, value=value))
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
        return {}, [_("no theme named '{name}'", name=name)]
    hit = _theme_cache.get(path)
    if hit and hit[0] == mtime:
        return hit[1]
    try:
        with open(path, encoding="utf-8") as f:
            result = check_theme(json.load(f))
    except (OSError, ValueError) as e:
        result = ({}, [_("cannot read {path}: {error}", path=path, error=e)])
    _theme_cache[path] = (mtime, result)
    return result


def theme_palette(theme):
    from .presets import PRESET_NAME  # here, not at the top: presets imports style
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

# What the editor shows for a color, a style or the theme none, in the UI's language. Configs, presets and themes
# keep the English names (they are what ccbar reads): only these labels change. claude is a name, auto a word of
# every language, a #hex color stays as it is.
COLOR_LABELS = {
    "default": _("default", context="color"), "black": _("black", context="color"),
    "red": _("red", context="color"), "green": _("green", context="color"),
    "yellow": _("yellow", context="color"), "blue": _("blue", context="color"),
    "magenta": _("magenta", context="color"), "cyan": _("cyan", context="color"),
    "white": _("white", context="color"), "gray": _("gray", context="color"),
    "darkgray": _("darkgray", context="color"), "orange": _("orange", context="color"),
    "gold": _("gold", context="color"), "lime": _("lime", context="color"), "teal": _("teal", context="color"),
    "sky": _("sky", context="color"), "navy": _("navy", context="color"), "purple": _("purple", context="color"),
    "pink": _("pink", context="color"),
}
STYLE_LABELS = {"normal": _("normal", context="style"), "dim": _("dim", context="style"),
                "bold": _("bold", context="style")}


def color_label(name):
    """A color as the editor shows it: its name in the UI's language (jaune for yellow); claude, auto, a hex
    color or a name ccbar does not know as it is."""
    return COLOR_LABELS.get(name, str(name))


def style_label(name):
    return STYLE_LABELS.get(name, str(name))


def theme_label(name):
    """A theme as the editor shows it: none (the terminal's colors) in the UI's language, the others by their
    name."""
    return _("none", context="theme") if name in (None, "none") else str(name)


# What you type for a color or a theme (the editor's color prompt, ccbar theme use, --theme): its English name, or
# the name the UI shows in your language (rouge or red for red, aucun or none), whatever the case, with or without
# accents (defaut for défaut) or spaces (gris fonce). ccbar stores the English name. A shown name that is another
# value's English name (none so far: tests/test_languages.py lists them) names that value: English wins. A style is
# never typed (←→ and ⏎ step through them), but typed_name() would read one as well.

def folded(text):
    """A typed name, to compare: in lower case, without accents, spaces or dashes (Gris foncé → grisfonce)."""
    text = unicodedata.normalize("NFKD", str(text).casefold())
    return "".join(c for c in text if c.isalnum() and not unicodedata.combining(c))


def typed_name(text, labels):
    """The English name in `labels` ({English name: shown name}) that a typed text names, or None."""
    key = folded(text)
    if not key:
        return None
    for name in labels:  # English first
        if folded(name) == key:
            return name
    return next((name for name, shown in labels.items() if folded(shown) == key), None)


def typed_color(text):
    """The color a typed text names, as configs keep it: a name (red for rouge), or #rrggbb / #rgb (the # may be
    left out when it is not a name); None if it is not one."""
    v = str(text or "").strip()
    name = None if v.startswith("#") else typed_name(v, {name: color_label(name) for name in COLOR_NAMES})
    if name is None and hex_rgb(v if v.startswith("#") else "#" + v):
        return (v if v.startswith("#") else "#" + v).lower()
    return name


def typed_theme(text):
    """The theme a typed name names: one of the themes by its name (exactly, else in any case), or none by its name
    in your language (aucun); else the text as it is, which the caller refuses."""
    text, themes = str(text), all_themes()
    if text in themes:
        return text
    return typed_name(text, {name: theme_label(name) for name in themes}) or text


def theme_names():
    """The themes, as a list in a message: none in your language (aucun, catppuccin…)."""
    return ", ".join(theme_label(name) for name in all_themes())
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
    "✻": "*", "❖": "*", "⟡": "*", "∙": ".", "·": ".", "•": "*", "⋮": ":", "⋯": ".", "…": ".", "—": "-", "–": "-",
    "│": "|", "┃": "|", "┆": "|", "┊": "|", "║": "|", "╱": "/", "╲": "\\",
    "╭": "+", "╮": "+", "╯": "+", "╰": "+", "├": "+", "┤": "+",
    "⟨": "<", "⟩": ">", "‹": "<", "›": ">", "«": "<", "»": ">", "⌈": "[", "⌋": "]",
    "❯": ">", "▸": ">", "▶": ">", "➜": ">", "→": ">", "←": "<", "↑": "^", "↓": "v", "↻": "@", "⟲": "@", "↵": "<",
    "⚑": "s", "⚠": "!", "✓": "v", "✗": "x", "≥": ">", "⎇": "&", "⏎": "<",
}
_ascii_cache = {}


def ascii_char(ch):
    """The ASCII stand-in of a character, as wide as it."""
    from .helpers import char_width  # here, not at the top: helpers imports style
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
