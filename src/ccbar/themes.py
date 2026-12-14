"""Your own themes: ccbar themes and ccbar theme new|add|import|use|delete."""

import json
import os
import re
import sys

from .commands import preview_text
from .config import load_config, pruned, write_json
from .gallery import GALLERY_THEMES, http_get
from .i18n import _
from .paths import CONF_PATH
from .presets import PRESET_NAME, check_preset_name
from .render import ansi_code
from .schemes import FORMATS, SchemeError, read_scheme, scheme_theme, theme_slug
from .style import (COLORS, THEMEABLE, THEMES, _theme_cache, all_themes, check_theme, color_label, hex_rgb,
    read_theme, theme_label, theme_names, theme_palette, theme_path, typed_theme, xterm_hex)


SWATCH = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white", "gray", "claude", "orange",
          "gold", "lime", "teal", "sky", "navy", "purple", "pink"]


def swatch(theme):
    return "".join(ansi_code(c, 30, theme) + "■\033[0m" for c in SWATCH)


def cmd_themes(args=()):
    current = load_config().get("theme", "none")
    for name in all_themes():
        mark = "●" if name == current else " "
        kind = "" if name in THEMES else "\033[2m" + _("yours") + "\033[0m"
        problems = [] if name in THEMES else read_theme(name)[1]
        warn = f" \033[33m⚠ {problems[0]}\033[0m" if problems else ""
        print(f"  {mark} {theme_label(name):<16} {swatch(name)}  {kind}{warn}")
    print("\033[2m  " + _("ccbar theme use NAME · ccbar theme new NAME [BASE] · ccbar theme add FILE|URL [NAME]")
          + "\033[0m")


def check_theme_name(name, force=False):
    check_preset_name(name)
    if name in THEMES:
        raise ValueError(_("'{name}' is a built-in theme: pick another name", name=name))
    if os.path.exists(theme_path(name)) and not force:
        raise ValueError(_("you already have a theme named '{name}': add --force to replace it", name=name))


def write_theme(name, base, colors):
    write_json(theme_path(name), {"base": base, "colors": colors})
    _theme_cache.pop(theme_path(name), None)


def create_theme(name, base, palette=None, force=False):
    """ccbar theme new NAME BASE: a theme of yours with each of the named colors written out, the base's shades or
    the terminal's usual ones. `palette`: the base's colors when it is not installed (a theme of the gallery)."""
    check_theme_name(name, force)
    if palette is None:
        if base not in all_themes():
            raise ValueError(_("no theme named '{base}'", base=base))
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


def import_usage():
    return _("usage: ccbar theme import FILE [--name NAME] [--format FORMAT] [--scheme NAME] [--use] [--exact] "
             "[--force]")


def import_options(args):
    """(options, the file) of ccbar theme import."""
    opts, files, it = {"name": None, "format": None, "scheme": None, "use": False, "exact": False}, [], iter(args)
    for a in it:
        key, eq, value = a.partition("=")
        if key in ("--name", "--format", "--scheme"):
            value = value if eq else next(it, None)
            if not value:
                raise ValueError(import_usage())
            opts[key[2:]] = value
        elif a in ("--use", "--exact"):
            opts[a[2:]] = True
        elif a.startswith("-") and a != "-":
            raise ValueError(_("unknown option '{option}'", option=a) + "\n" + import_usage())
        else:
            files.append(a)
    if len(files) != 1:
        raise ValueError(import_usage())
    return opts, files[0]


def import_name(opts, scheme_name, path):
    """The name of an imported theme: --name, else the scheme's (--scheme, or the one its file gives), else its
    file's; my-NAME when that is a built-in theme's (dracula)."""
    if opts["name"] is not None:
        return opts["name"]
    name = theme_slug(opts["scheme"] or scheme_name or os.path.splitext(os.path.basename(path or ""))[0])
    if not name:
        raise ValueError(_("name the theme: --name NAME"))
    return "my-" + name if name in THEMES else name


def tenths(ratio):
    """A contrast ratio as shown: cut, not rounded, so that 2.96 is not 3.0, short of 3."""
    return format(int(ratio * 10) / 10, ".1f")


def import_theme(args, force=False):
    """ccbar theme import FILE: a theme of yours made of a terminal's color scheme (schemes.py), its colors made
    readable on its background unless --exact. Prints its colors, a preview and what was changed. The theme's name,
    or None."""
    opts, src = import_options(args)
    path = "" if src == "-" else os.path.expanduser(src)
    try:
        if src == "-":
            data = sys.stdin.buffer.read() if hasattr(sys.stdin, "buffer") else sys.stdin.read()
        else:
            with open(path, "rb") as f:
                data = f.read()
    except OSError as e:
        raise ValueError(_("cannot read {path}: {error}", path=src, error=e.strerror or e))
    try:
        colors, scheme_name, fmt = read_scheme(data, path, opts["format"], opts["scheme"])
    except SchemeError as e:
        raise ValueError(f"{src}: {e}")
    name = import_name(opts, scheme_name, path)
    check_theme_name(name, force)
    base, theme, changes = scheme_theme(colors, exact=opts["exact"])
    write_theme(name, base, theme)
    kind = _("a light scheme") if base == "light" else _("a dark scheme")
    print("✓ " + _("theme '{name}' imported: {format}, {kind}", name=name, format=FORMATS[fmt], kind=kind)
          + f"  {swatch(name)}")
    print()
    print(preview_text(["-s", "--theme", name]), end="")
    if changes:
        bg = colors["background"]
        print()
        if opts["exact"]:
            print("\033[33m⚠ " + _("hard to read on its background ({color}), kept as they are:", color=bg) + "\033[0m")
        else:
            print("\033[33m⚠ " + _("made easier to read on its background ({color}):", color=bg) + "\033[0m")
        labels = [", ".join(color_label(c) for c in change[0]) for change in changes]
        width = max(len(label) for label in labels)
        for label, (_names, before, after, was, now, wanted) in zip(labels, changes):
            label = label.ljust(width)
            if opts["exact"]:
                print(f"    {ansi_code(before, 30, name)}■\033[0m {label}  {before}  "
                      + _("contrast {was}, {wanted} wanted", was=tenths(was), wanted=tenths(wanted)))
            else:
                print(f"    {ansi_code(after, 30, name)}■\033[0m {label}  {before} → {after}  "
                      + _("contrast {was} → {now}", was=tenths(was), now=tenths(now)))
        if not opts["exact"]:
            print("\033[2m  " + _("--exact keeps the scheme's colors as they are") + "\033[0m")
    print()
    if opts["use"]:
        use_theme(name)
    else:
        print(_("use it: ccbar theme use {name}", name=name))
    return name


def use_theme(name):
    cfg = load_config()
    cfg["theme"] = name
    write_json(CONF_PATH, pruned(cfg))
    print("✓ " + _("theme: {name}", name=theme_label(name)) + f"  {swatch(name)}")


def cmd_theme(args):
    args = list(args)
    force = "--force" in args
    args = [a for a in args if a != "--force"]
    sub, rest = (args[0], args[1:]) if args else ("list", [])
    if sub == "list":
        return cmd_themes()
    if sub == "new" and 1 <= len(rest) <= 2:
        name, base = rest[0], typed_theme(rest[1]) if len(rest) > 1 else "none"  # none or aucun
        create_theme(name, base, force=force)
        print("✓ " + _("theme '{name}' created: edit {path}, then ccbar theme use {name}",
                       name=name, path=theme_path(name)))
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
            raise ValueError(_("{src} is not JSON: {error}", src=src, error=e))
        _palette, problems = check_theme(data)
        if problems:
            raise ValueError(_("{src} is not a ccbar theme:", src=src)
                             + "".join("\n  ✗ " + p for p in problems))
        write_theme(name, data.get("base", "none"), data.get("colors", {}))
        print("✓ " + _("theme '{name}' added: ccbar theme use {name}", name=name))
        print(f"  {swatch(name)}")
        return
    if sub == "import":
        import_theme(rest, force)
        return
    if sub == "use" and len(rest) == 1:
        name = typed_theme(rest[0])  # none or aucun
        if name not in all_themes():
            raise ValueError(_("no theme named '{name}' (themes: {themes})", name=name, themes=theme_names()))
        use_theme(name)
        return
    if sub == "delete" and len(rest) == 1:
        name = rest[0]
        if name in THEMES or not PRESET_NAME.match(name) or not os.path.exists(theme_path(name)):
            raise ValueError(_("you have no theme named '{name}'", name=name))
        os.remove(theme_path(name))
        print("✓ " + _("theme '{name}' deleted", name=name))
        if load_config().get("theme") == name:
            print(_("  your config still names it: its colors are your terminal's until you pick another"))
        return
    raise ValueError(_("usage: ccbar theme [list | new NAME [BASE] | add FILE|URL|gallery/NAME [NAME] | import FILE | "
                       "use NAME | delete NAME]"))
