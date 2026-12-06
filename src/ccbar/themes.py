"""Your own themes: ccbar themes and ccbar theme new|add|use|delete."""

import json
import os
import re

from .config import load_config, pruned, write_json
from .gallery import GALLERY_THEMES, http_get
from .i18n import _
from .paths import CONF_PATH
from .presets import PRESET_NAME, check_preset_name
from .render import ansi_code
from .style import (COLORS, THEMEABLE, THEMES, _theme_cache, all_themes, check_theme, hex_rgb, read_theme,
    theme_palette, theme_path, xterm_hex)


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
