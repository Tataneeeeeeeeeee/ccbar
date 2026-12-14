"""Terminal color schemes, for ccbar theme import: read one (Alacritty, Kitty, iTerm2, base16, Windows Terminal,
Xresources, Ghostty) and turn its palette into the 19 colors of a ccbar theme, readable on its background.

A scheme is read as a dict: "background", "foreground", "color0" to "color15" (#rrggbb), and what some formats add:
"orange" and "surface" (base16's base09 and base01). Nothing here runs when the status line renders: the parsers
import what they need (plistlib, tomllib) when they are called."""

import json
import os
import re

from .i18n import _
from .style import THEMEABLE, hex_rgb


FORMATS = {  # --format NAME: what it reads
    "alacritty": "Alacritty", "kitty": "Kitty", "iterm": "iTerm2", "base16": "base16",
    "windows-terminal": "Windows Terminal", "xresources": "Xresources", "ghostty": "Ghostty",
}
ANSI = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]
SCHEME_KEYS = ["background", "foreground"] + [f"color{i}" for i in range(16)]
NEEDED = ["background", "foreground"] + [f"color{i}" for i in range(1, 7)]  # the rest can be made from these


class SchemeError(ValueError):
    """A file that cannot be read as the scheme it should be: the caller says which file."""


# Colors as the formats write them

def scheme_color(value):
    """A color as a scheme writes it (#rrggbb, #rgb, 0xrrggbb, rrggbb, rgb:rr/gg/bb) as #rrggbb; None if not one."""
    if not isinstance(value, str):
        return None
    v = value.strip().strip("'\"").strip().lower()
    m = re.fullmatch(r"rgb:([0-9a-f]{1,4})/([0-9a-f]{1,4})/([0-9a-f]{1,4})", v)
    if m:
        return "#" + "".join("%02x" % round(int(p, 16) * 255 / (16 ** len(p) - 1)) for p in m.groups())
    if v.startswith("0x"):
        v = v[2:]
    elif v.startswith("#"):
        v = v[1:]
    if len(v) == 8 and re.fullmatch(r"[0-9a-f]{8}", v):  # #rrggbbaa: the alpha goes
        v = v[:6]
    rgb = hex_rgb("#" + v) if re.fullmatch(r"[0-9a-f]{6}|[0-9a-f]{3}", v) else None
    return "#%02x%02x%02x" % rgb if rgb else None


def luminance(hexa):
    """The relative luminance of a color (WCAG 2): 0 for black, 1 for white."""
    def channel(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = hex_rgb(hexa)
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast(a, b):
    """The WCAG contrast ratio of two colors: 1 (the same) to 21 (black on white)."""
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def mix(a, b, t):
    """a moved a fraction t of the way to b, in RGB."""
    return "#" + "".join("%02x" % round(x + (y - x) * t) for x, y in zip(hex_rgb(a), hex_rgb(b)))


# Small readers for the text formats: only what color files use

def unquote(text):
    text = text.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "'\"":
        return text[1:-1]
    return text


def read_yaml(text):
    """The mappings of a YAML file, as nested dicts of strings: the subset color schemes use (key: value, nested by
    indentation, quoted or plain values, comments). Lists, anchors and the rest are skipped."""
    root = {}
    stack = [(-1, root)]
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith(("#", "-", "---", "...", "%")):
            continue
        m = re.match(r"(\s*)(\"[^\"]*\"|'[^']*'|[^\s:#][^:]*?)\s*:(?:\s+(.*))?$", line.rstrip())
        if not m:
            continue
        indent, key, rest = len(m.group(1).expandtabs()), unquote(m.group(2)), (m.group(3) or "").strip()
        if rest[:1] in ("'", '"'):
            end = rest.find(rest[0], 1)
            value = rest[1:end] if end > 0 else rest[1:]
        elif re.match(r"#[0-9a-fA-F]{3,8}(\s|$)", rest):  # an unquoted #rrggbb: a comment for YAML, a color here
            value = rest.split()[0]
        else:
            value = re.split(r"(?:^|\s)#", rest, maxsplit=1)[0].strip()
        while stack[-1][0] >= indent:
            stack.pop()
        parent = stack[-1][1]
        if value:
            parent[key] = value
        else:
            parent[key] = {}
            stack.append((indent, parent[key]))
    return root


def toml_split(text, sep):
    """text split at each sep outside quotes, brackets and braces."""
    parts, depth, quote, start = [], 0, None, 0
    i = 0
    while i < len(text):
        c = text[i]
        if quote:
            if c == "\\" and quote == '"':
                i += 1
            elif c == quote:
                quote = None
        elif c in "'\"":
            quote = c
        elif c in "[{":
            depth += 1
        elif c in "]}":
            depth -= 1
        elif c == sep and depth == 0:
            parts.append(text[start:i])
            start = i + 1
        i += 1
    parts.append(text[start:])
    return parts


def toml_value(text, n):
    text = text.strip()
    if text.startswith("{"):
        if not text.endswith("}"):
            raise SchemeError(_("line {n}: an inline table ends on its line", n=n))
        table = {}
        for part in toml_split(text[1:-1], ","):
            if part.strip():
                toml_set(table, part, n)
        return table
    if text[:1] in ("'", '"'):
        end = text.find(text[0], 1)
        while text[0] == '"' and end > 0 and text[end - 1] == "\\":
            end = text.find('"', end + 1)
        if end < 0 or text[end + 1:].strip():
            raise SchemeError(_("line {n}: a string is not closed", n=n))
        return text[1:end]
    return text  # a number, a date, a boolean, an array: kept as text, a color file has no use for them


def toml_key(text, n):
    keys = [unquote(k) for k in toml_split(text.strip(), ".")]
    if not all(keys):
        raise SchemeError(_("line {n}: empty key", n=n))
    return keys


def toml_table(root, keys, n):
    table = root
    for key in keys:
        table = table.setdefault(key, {})
        if not isinstance(table, dict):
            raise SchemeError(_("line {n}: '{key}' is not a table", n=n, key=key))
    return table


def toml_set(table, line, n):
    parts = toml_split(line, "=")
    if len(parts) < 2:
        raise SchemeError(_("line {n}: expected key = value", n=n))
    *path, key = toml_key(parts[0], n)
    toml_table(table, path, n)[key] = toml_value("=".join(parts[1:]), n)


def toml_comment(line):
    """line without its comment (a # outside quotes)."""
    quote = None
    for i, c in enumerate(line):
        if quote:
            if c == quote:
                quote = None
        elif c in "'\"":
            quote = c
        elif c == "#":
            return line[:i]
    return line


def read_toml(text):
    """A TOML file as nested dicts: tomllib where Python has it (3.11 and later), else a small reader of what color
    files use (tables, dotted keys, strings, inline tables; arrays and multi-line values are skipped)."""
    try:
        import tomllib
    except ImportError:
        return read_toml_subset(text)
    try:
        return tomllib.loads(text)
    except tomllib.TOMLDecodeError as e:
        raise SchemeError(str(e))


def read_toml_subset(text):
    root, table, skip = {}, None, None
    table = root
    for n, raw in enumerate(text.splitlines(), 1):
        line = toml_comment(raw).strip() if skip is None else raw
        if skip is not None:  # inside a multi-line string or array: skipped
            if skip in line:
                skip = None
            continue
        if not line:
            continue
        if line.startswith("[["):  # an array of tables (indexed colors…): not a color of the palette
            table = {}
        elif line.startswith("["):
            if not line.endswith("]"):
                raise SchemeError(_("line {n}: a table header ends with ]", n=n))
            table = toml_table(root, toml_key(line[1:-1], n), n)
        else:
            value = line.split("=", 1)[1].strip() if "=" in line else ""
            if value.startswith(('"""', "'''")) and value.count(value[:3]) < 2:
                skip = value[:3]
                continue
            if value.startswith("[") and value.count("[") > value.count("]"):
                skip = "]"
                continue
            toml_set(table, line, n)
    return root


def strip_jsonc(text):
    """JSON with comments (// and /* */) and trailing commas, as Windows Terminal's settings allow, as JSON."""
    out, i, quote = [], 0, False
    while i < len(text):
        c = text[i]
        if quote:
            out.append(c)
            if c == "\\":
                out.append(text[i + 1:i + 2])
                i += 1
            elif c == '"':
                quote = False
        elif c == '"':
            quote = True
            out.append(c)
        elif text.startswith("//", i):
            i = text.find("\n", i)
            if i < 0:
                break
            continue
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            i = len(text) if end < 0 else end + 2
            continue
        else:
            out.append(c)
        i += 1
    return re.sub(r",(\s*[}\]])", r"\1", "".join(out))


# One reader per format: (the scheme's colors as written, its name or None)

def keyed(table, names, prefix=""):
    """{prefix + i: table[name]} for the names found, in order (color0 for black…)."""
    if not isinstance(table, dict):
        return {}
    return {f"{prefix}{i}": table[n] for i, n in enumerate(names) if isinstance(table.get(n), str)}


def from_alacritty(text):
    data = read_yaml(text) if re.search(r"^colors\s*:", text, re.M) else read_toml(text)
    colors = data.get("colors") if isinstance(data, dict) else None
    if not isinstance(colors, dict):
        return {}, None
    primary = colors.get("primary") if isinstance(colors.get("primary"), dict) else {}
    found = {k: primary[k] for k in ("background", "foreground") if isinstance(primary.get(k), str)}
    found.update(keyed(colors.get("normal"), ANSI, "color"))
    bright = keyed(colors.get("bright"), ANSI, "color")
    found.update({f"color{int(k[5:]) + 8}": v for k, v in bright.items()})
    return found, None


def from_kitty(text):
    found = {}
    for line in text.splitlines():
        parts = line.split(None, 1)
        if len(parts) == 2 and parts[0] in SCHEME_KEYS:
            found[parts[0]] = parts[1].strip()
    m = re.search(r"^##\s*name\s*:\s*(.+?)\s*$", text, re.M | re.I)
    return found, m.group(1) if m else None


def from_ghostty(text):
    found = {}
    for line in text.splitlines():
        key, sep, value = line.partition("=")
        key, value = key.strip(), value.strip()
        if not sep or key.startswith("#"):
            continue
        if key == "palette":
            index, sep, value = value.partition("=")
            if sep and index.strip().isdigit() and int(index) < 16:
                found[f"color{int(index)}"] = value.strip()
        elif key in ("background", "foreground"):
            found[key] = value
    return found, None


def from_xresources(text):
    found, defines = {}, {}
    for line in text.splitlines():
        line = line.strip()
        m = re.match(r"#define\s+(\w+)\s+(\S+)", line)
        if m:
            defines[m.group(1)] = m.group(2)
            continue
        if line.startswith(("!", "#")) or ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = re.split(r"[.*]", key.strip())[-1]
        if key in SCHEME_KEYS:
            value = value.strip()
            found[key] = defines.get(value, value)
    return found, None


def from_iterm(data):
    import plistlib
    try:
        plist = plistlib.loads(data if isinstance(data, bytes) else data.encode("utf-8"))
    except Exception as e:  # plistlib raises several kinds (expat's, ValueError, InvalidFileException…)
        raise SchemeError(str(e) or type(e).__name__)
    if not isinstance(plist, dict):
        return {}, None
    names = {"background": "Background Color", "foreground": "Foreground Color"}
    names.update({f"color{i}": f"Ansi {i} Color" for i in range(16)})
    found = {}
    for key, name in names.items():
        color = plist.get(name, plist.get(name + " (Dark)"))
        if isinstance(color, dict):
            try:
                rgb = [float(color[f"{c} Component"]) for c in ("Red", "Green", "Blue")]
            except (KeyError, TypeError, ValueError):
                continue
            found[key] = "#" + "".join("%02x" % round(max(0.0, min(1.0, v)) * 255) for v in rgb)
    return found, None


WT_NAMES = ["black", "red", "green", "yellow", "blue", "purple", "cyan", "white"]


def from_windows_terminal(text, scheme=None):
    try:
        data = json.loads(strip_jsonc(text))
    except ValueError as e:
        raise SchemeError(str(e))
    schemes = data.get("schemes") if isinstance(data, dict) and "schemes" in data else data
    if isinstance(schemes, dict):
        schemes = [schemes]
    schemes = [s for s in schemes if isinstance(s, dict)] if isinstance(schemes, list) else []
    if scheme is not None:
        picked = [s for s in schemes if str(s.get("name", "")).casefold() == scheme.casefold()]
        if not picked:
            raise SchemeError(_("no scheme named '{name}' (schemes: {names})", name=scheme,
                                names=", ".join(str(s.get("name", "?")) for s in schemes) or "-"))
        schemes = picked[:1]
    elif len(schemes) > 1:
        raise SchemeError(_("{n} schemes: pick one with --scheme NAME ({names})", n=len(schemes),
                            names=", ".join(str(s.get("name", "?")) for s in schemes)))
    if not schemes:
        return {}, None
    s = schemes[0]
    found = {k: s[k] for k in ("background", "foreground") if isinstance(s.get(k), str)}
    found.update(keyed(s, WT_NAMES, "color"))
    bright = keyed(s, ["bright" + n[0].upper() + n[1:] for n in WT_NAMES], "color")
    found.update({f"color{int(k[5:]) + 8}": v for k, v in bright.items()})
    name = s.get("name")
    return found, name if isinstance(name, str) else None


BASE16_ANSI = {  # the usual base16-shell mapping; base24's own bright colors when it has them
    "background": "00", "foreground": "05", "color0": "00", "color1": "08", "color2": "0b", "color3": "0a",
    "color4": "0d", "color5": "0e", "color6": "0c", "color7": "05", "color8": "03", "color9": "08", "color10": "0b",
    "color11": "0a", "color12": "0d", "color13": "0e", "color14": "0c", "color15": "07", "orange": "09",
    "surface": "01",
}
BASE24_BRIGHT = {"color9": "12", "color10": "14", "color11": "13", "color12": "16", "color13": "17", "color14": "15"}


def from_base16(text):
    data = read_yaml(text)
    palette = data.get("palette") if isinstance(data.get("palette"), dict) else data  # tinted-theming's newer files
    bases = {k.lower()[4:]: v for k, v in palette.items() if re.fullmatch(r"base[0-9a-fA-F]{2}", k)
             and isinstance(v, str)}
    mapping = dict(BASE16_ANSI)
    if all(b in bases for b in BASE24_BRIGHT.values()):
        mapping.update(BASE24_BRIGHT)
    found = {k: bases[b] for k, b in mapping.items() if b in bases}
    name = data.get("scheme", data.get("name"))
    return found, name if isinstance(name, str) else None


READERS = {"alacritty": from_alacritty, "kitty": from_kitty, "iterm": from_iterm, "base16": from_base16,
           "windows-terminal": from_windows_terminal, "xresources": from_xresources, "ghostty": from_ghostty}


def detect_format(text, filename=""):
    """The format of a scheme, from its file's extension, else its content; None when it cannot tell."""
    base = os.path.basename(filename.lower())
    ext = os.path.splitext(base)[1]
    head = text.lstrip()
    if ext == ".itermcolors" or head.startswith(("<?xml", "<!DOCTYPE plist", "<plist", "bplist")):
        return "iterm"
    if ext == ".json" or re.match(r"(?:\s|//[^\n]*\n|/\*.*?\*/)*(?:\{|\[\s*\{)", text, re.S):  # comments: WT's
        return "windows-terminal"
    if ext in (".xresources", ".xdefaults") or base in (".xresources", ".xdefaults", "xresources", "xdefaults"):
        return "xresources"
    if ext == ".toml":
        return "alacritty"
    if re.search(r"^\s*base0[0-9a-fA-F]\s*:", text, re.M):
        return "base16"
    if ext in (".yml", ".yaml") or re.search(r"^colors\s*:|^\s*\[colors[.\]]|^\s*colors\.\w+", text, re.M):
        return "alacritty"
    if re.search(r"^\s*palette\s*=", text, re.M):
        return "ghostty"
    if re.search(r"^\s*#define\s|^[\w.*-]*[.*](color\d+|background|foreground)\s*:", text, re.M):
        return "xresources"
    if re.search(r"^\s*(color\d+|background|foreground)\s+[^=\s]", text, re.M):
        return "kitty"
    if re.search(r"^\s*(background|foreground)\s*=", text, re.M):
        return "ghostty"
    return None


def read_scheme(data, filename="", fmt=None, scheme=None):
    """(the scheme as a dict of #rrggbb, its name or None, its format) of a file's bytes. fmt forces the format.
    Raises SchemeError when it cannot be read, or lacks what a theme needs."""
    if fmt is not None and fmt not in FORMATS:
        raise SchemeError(_("unknown format '{format}' (formats: {formats})", format=fmt, formats=", ".join(FORMATS)))
    try:
        text = data.decode("utf-8-sig") if isinstance(data, bytes) else data
    except UnicodeDecodeError:
        text = None
    if text is None and (fmt not in (None, "iterm") or data[:6] != b"bplist"):  # a binary plist, else text
        raise SchemeError(_("it is not text (UTF-8)"))
    if fmt is None:
        fmt = "iterm" if text is None else detect_format(text, filename)
        if fmt is None:
            raise SchemeError(_("cannot tell which terminal it is for: add --format ({formats})",
                                formats=", ".join(FORMATS)))
    if fmt == "iterm":
        found, name = from_iterm(data)
    elif fmt == "windows-terminal":
        found, name = from_windows_terminal(text, scheme)
    else:
        found, name = READERS[fmt](text)
    colors, bad = {}, []
    for key, value in found.items():
        color = scheme_color(value)
        if color:
            colors[key] = color
        else:
            bad.append(f"{key} ({value})")
    if bad:
        raise SchemeError(_("not a color: {colors}", colors=", ".join(bad)))
    missing = [k for k in NEEDED if k not in colors]
    if missing:
        raise SchemeError(_("not a {format} color scheme: it has no {names}", format=FORMATS[fmt],
                            names=", ".join(missing)))
    return colors, name, fmt


# From a scheme to a theme

TEXT_CONTRAST = 4.5  # the text (white) on the background: WCAG AA for text
COLOR_CONTRAST = 3.0  # each color on the background: WCAG AA for large text and the parts of an interface
SURFACE_CONTRAST = 1.15  # darkgray (a bar's track, a rule) apart from the background
SURFACE_KEEP = 0.75  # text on darkgray and navy keeps this much of its contrast on the background (or 4.5)
GRAY_CHROMA = 0.12  # a bright color this close to a gray (Solarized's) gives way to its normal one

# The colors the scheme gives: (ccbar's color, the scheme's key). orange is base16's base09, else ANSI 1 and 3
# mixed; pink is ANSI 5 and 9 mixed. darkgray, navy and black follow from these (scheme_theme()).
SOURCES = [
    ("gray", "color8"), ("red", "color1"), ("green", "color2"), ("yellow", "color3"), ("blue", "color4"),
    ("magenta", "color5"), ("cyan", "color6"), ("lime", "color10"), ("gold", "color11"), ("sky", "color12"),
    ("purple", "color13"), ("teal", "color14"), ("orange", "orange"), ("claude", "orange"), ("pink", "pink"),
]


def is_light(scheme):
    return luminance(scheme["background"]) > luminance(scheme["foreground"])


def chroma(hexa):
    rgb = hex_rgb(hexa)
    return (max(rgb) - min(rgb)) / 255


def full_scheme(colors):
    """The scheme with every key: the colors it lacks made from the others (a bright color from its normal one…),
    and orange and pink."""
    s = dict(colors)
    bg, fg = s["background"], s["foreground"]
    s.setdefault("color0", mix(bg, fg, 0.12))
    s.setdefault("color7", fg)
    s.setdefault("color8", mix(bg, fg, 0.45))
    s.setdefault("color15", fg)
    for i in range(1, 7):
        bright = s.get(f"color{i + 8}")
        if bright is None or chroma(bright) < GRAY_CHROMA <= chroma(s[f"color{i}"]):
            s[f"color{i + 8}"] = s[f"color{i}"]
    if contrast(s["color8"], bg) > contrast(fg, bg):  # gray is dim text: not more than the text (Solarized light)
        s["color8"] = next((mix(fg, bg, t / 100) for t in range(40, 0, -5)
                            if contrast(mix(fg, bg, t / 100), bg) >= COLOR_CONTRAST), fg)
    s.setdefault("orange", mix(s["color1"], s["color3"], 0.5))
    s["pink"] = mix(s["color5"], s["color9"], 0.35)
    return s


def readable(hexa, bg, ratio):
    """hexa made lighter or darker (its hue kept), a step at a time, until it has `ratio` against bg, or as far as
    it can go: toward white on a dark background, toward black on a light one."""
    import colorsys
    step = 0.01 if contrast("#ffffff", bg) >= contrast("#000000", bg) else -0.01
    h, light, sat = colorsys.rgb_to_hls(*(v / 255 for v in hex_rgb(hexa)))
    best = hexa
    for _i in range(100):
        if contrast(best, bg) >= ratio:
            break
        light = max(0.0, min(1.0, light + step))
        best = "#" + "".join("%02x" % round(v * 255) for v in colorsys.hls_to_rgb(h, light, sat))
    return best


def scheme_theme(colors, exact=False):
    """(base, the 19 colors, the changes made for contrast) of a scheme read by read_scheme(). Each change is
    ([colors], from, to, contrast before, contrast after, contrast wanted), against the background. exact: keep the
    scheme's colors, only list the changes it would take to read them."""
    s = full_scheme(colors)
    bg, light = s["background"], is_light(s)
    theme, changes = {}, []

    def text_color(name, value, ratio):
        if contrast(value, bg) >= ratio:
            return value
        after = readable(value, bg, ratio)
        same = [c for c in changes if c[1:3] == (value, after)]  # green and lime from one color: one line
        if same:
            same[0][0].append(name)
        else:
            changes.append(([name], value, after, contrast(value, bg), contrast(after, bg), ratio))
        return value if exact else after

    theme["white"] = text_color("white", s["foreground"], TEXT_CONTRAST)
    for name, key in SOURCES:
        theme[name] = text_color(name, s[key], COLOR_CONTRAST)
    text = theme["white"]
    keep = min(TEXT_CONTRAST, SURFACE_KEEP * contrast(text, bg))

    def surface(candidates, distinct):
        """The first color the text reads well on that stands apart from the background."""
        good = [c for c in candidates if contrast(text, c) >= keep and contrast(c, bg) >= distinct]
        return (good or candidates)[0]

    # darkgray: base16's base01, else the background moved 15% toward the text (less or more when needed)
    steps = list(range(15, 4, -1)) + list(range(16, 41))
    theme["darkgray"] = surface(([s["surface"]] if "surface" in s else []) + [mix(bg, text, t / 100) for t in steps],
                                SURFACE_CONTRAST)
    # navy: the background with 25% of the blue (less when the text needs it)
    theme["navy"] = surface([mix(bg, s["color4"], t / 100) for t in range(25, 4, -1)], 1.0)
    # black: the palette's color on the background's side, ANSI 0 on a dark scheme, ANSI 7 on a light one (as
    # ccbar's light theme has it: text on the colors), else darkgray
    side = s["color7"] if light else s["color0"]
    near = contrast(side, bg) < contrast(side, text) and contrast(side, bg) >= 1.05
    theme["black"] = side if near else theme["darkgray"]
    return ("light" if light else "none"), {c: theme[c] for c in THEMEABLE}, changes


def theme_slug(text):
    """A theme's name made of a scheme's or a file's name: Tokyo Night Storm → tokyo-night-storm."""
    slug = re.sub(r"[^\w.-]+", "-", str(text).strip().lower())
    return re.sub(r"^[.-]+|[.-]+$", "", slug)[:64].rstrip(".-")
