"""Sharing to the gallery (ccbar share), and taking a layout from a file or a URL."""

import json
import os
import re
import sys

from .config import COMMON, DEFAULT_CONFIG, GLOBAL_DEFAULTS, load_config, normalize_config, pruned, write_json
from .elements import MODULES
from .gallery import GALLERY, GALLERY_THEMES, fetch_gallery, http_get
from .i18n import _
from .paths import CONF_DIR, REPO
from .presets import (check_layout, check_preset_name, item_name, layout_commands, layout_of, preset_path, read_preset,
    saved_presets)
from .render import render_text, sample_data
from .style import THEMES, ZONES, check_theme, custom_themes, theme_path


# ccbar share opens a prefilled issue (.github/ISSUE_TEMPLATE/preset.yml); a workflow checks it with
# gallery_problems and, once a maintainer accepts it, adds it to presets/ (.github/gallery_submission.py).

SHARED_SETTINGS = ("separator", "separator_color", "separator_style", "warn", "crit")
SHARE_MAX = 16_000  # bytes of JSON
SHARE_URL_MAX = 7_500  # GitHub refuses longer links


def share_layout(layout):
    """What a shared layout holds: its lines and the look settings that differ from the defaults."""
    import copy
    cfg = normalize_config(copy.deepcopy(layout) if isinstance(layout, dict) else {})
    out = {k: cfg[k] for k in SHARED_SETTINGS if k in cfg and cfg[k] != GLOBAL_DEFAULTS.get(k)}
    out["lines"] = pruned(cfg)["lines"]
    return out


def gallery_problems(layout):
    """Why a layout cannot go into the gallery ([] when it can)."""
    import copy
    if not isinstance(layout, dict) or not isinstance(layout.get("lines"), list):
        return [_("it is not a ccbar layout (no \"lines\")")]
    out = []
    cfg = normalize_config(copy.deepcopy(layout))
    items = [it for line in cfg["lines"] for z in ZONES for it in line[z]]
    if not items:
        out.append(_("it is empty"))
    if layout_commands(cfg):
        out.append(_("it has Command elements: they run shell commands, which the gallery does not take"))
    for it in items:
        mod = MODULES.get(it.get("type"))
        if not mod:
            out.append(_("unknown element: {type}", type=it.get("type")))
            continue
        unknown = sorted(set(it) - {"type"} - set(COMMON) - set(mod["opts"]))
        if unknown:
            out.append(_("{element}: unknown options {unknown}", element=item_name(it), unknown=", ".join(unknown)))
    if len(json.dumps(layout, ensure_ascii=False).encode()) > SHARE_MAX:
        out.append(_("it is too big (over {max_kb} KB)", max_kb=SHARE_MAX // 1000))
    if not out:
        try:
            shown = re.sub(r"\x1b\[[0-9;]*m|\x1b\]8;;[^\x07]*\x07", "", share_preview(layout)).strip()
        except Exception as e:
            shown, out = "", [_("it does not render: {error}", error=e)]
        if not shown and not out:
            out.append(_("it shows nothing with sample data"))
    return out


def share_preview(layout, width=90):
    import copy
    cfg = normalize_config(copy.deepcopy(layout))
    cfg["width"] = width
    return render_text(sample_data(), cfg, "", True)


def theme_preview(theme, width=90):
    """The default layout with sample data in a theme (a palette, or the JSON of a theme file)."""
    import copy
    palette = check_theme(theme)[0] if isinstance(theme, dict) and "colors" in theme else theme
    cfg = normalize_config({"lines": copy.deepcopy(DEFAULT_CONFIG["lines"])})
    cfg["width"], cfg["theme"] = width, palette
    return render_text(sample_data(), cfg, "", True)


def share_url(name, description, layout, kind="preset", limit=SHARE_URL_MAX):
    """The prefilled gallery issue; the layout (or theme) is left out when it would make the link longer than
    `limit`."""
    import urllib.parse
    base = f"https://github.com/{REPO}/issues/new?"
    q = {"template": f"{kind}.yml", "title": f"{kind.title()}: {name}", "name": name, "description": description}
    for indent in (2, None):
        text = json.dumps(layout, ensure_ascii=False, indent=indent, separators=None if indent else (",", ":"))
        url = base + urllib.parse.urlencode(dict(q, **{"layout" if kind == "preset" else "theme": text}),
                                            quote_via=urllib.parse.quote)
        if len(url) <= limit:
            return url, True
    return base + urllib.parse.urlencode(q, quote_via=urllib.parse.quote), False


# The steps of sharing, for ccbar share and the editor's share dialog (P in Presets and Themes)
def share_theme(name):
    """What the gallery takes of one of your themes: its base and its colors."""
    if name in THEMES or name not in custom_themes():
        raise ValueError(_("you have no theme named '{name}' (ccbar themes)", name=name))
    with open(theme_path(name), encoding="utf-8") as f:
        data = json.load(f)
    return {"base": data.get("base", "none"), "colors": data.get("colors", {})}


def share_problems(layout, kind="preset"):
    """Why a layout (or a theme) cannot go into the gallery ([] when it can), before its name is checked."""
    return check_theme(layout)[1] if kind == "theme" else gallery_problems(layout)


def gallery_names(kind="preset", timeout=10):
    """The names the gallery has for its presets (or themes): network, ValueError when it cannot tell."""
    try:
        return [n for n, _d in fetch_gallery(timeout=timeout, url=GALLERY_THEMES if kind == "theme" else None)]
    except ValueError as e:
        if kind == "theme" and "404" in str(e):  # no theme index yet: no name is taken
            return []
        raise


def name_taken(name, kind="preset"):
    if kind == "theme":
        return _("the gallery already has a theme named '{name}': pick another name", name=name)
    return _("the gallery already has a preset named '{name}': pick another name", name=name)


def names_unchecked(error):
    return _("could not check the gallery's names: {error}", error=error)


DESCRIPTION_RULE = _("the description takes one line of at most 100 characters, without < > ` [ ]")
SHARE_OPENED = _("Opened in your browser: check it and press Submit. The link, in case:")
SHARE_PUBLIC = _("Everything you shared is public once you submit the issue. A maintainer then adds it to the gallery.")


def check_description(description):
    """The description on one line, its spaces squeezed; ValueError when the gallery would not take it."""
    description = " ".join(str(description).split())
    if not description or len(description) > 100 or re.search(r"[<>`\[\]]", description):
        raise ValueError(DESCRIPTION_RULE)
    return description


def share_link(name, description, layout, kind="preset", limit=SHARE_URL_MAX):
    """(the link of the prefilled issue, None) or, when the layout makes it longer than `limit`, (the link without
    it, the file written with the layout, to paste into the issue)."""
    url, complete = share_url(name, description, layout, kind, limit)
    if complete:
        return url, None
    path = os.path.join(CONF_DIR, f"share-{name}.json")
    write_json(path, layout)
    return url, path


def save_link(name, url):
    """The link written next to share-NAME.json (share-NAME.url), for a window too small to show all of it; its
    path."""
    path = os.path.join(CONF_DIR, f"share-{name}.url")
    os.makedirs(CONF_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(url + "\n")
    return path


def paste_file(path, kind="preset"):
    """What to do with the file share_link() wrote; the field keeps its name, the issue's form's."""
    if kind == "theme":
        return _("It is too long for a link: paste the content of {path} into the issue's Theme field.", path=path)
    return _("It is too long for a link: paste the content of {path} into the issue's Layout field.", path=path)


def cmd_share(args):
    """ccbar share NAME [PRESET|FILE] [-d DESCRIPTION] [--print] · ccbar share --theme NAME [-d …]"""
    import shutil
    args, description, open_it = list(args), None, True
    kind = "theme" if "--theme" in args else "preset"
    args = [a for a in args if a != "--theme"]
    if "-d" in args:
        i = args.index("-d")
        if i + 1 >= len(args):
            raise ValueError(_("-d needs a description"))
        description = args.pop(i + 1)
        args.pop(i)
    if "--print" in args:
        args.remove("--print")
        open_it = False
    if not args or len(args) > (1 if kind == "theme" else 2):
        raise ValueError(_("usage: ccbar share NAME [PRESET|FILE] [-d DESCRIPTION] [--print] · ccbar share --theme NAME"))
    name = args[0]
    check_preset_name(name)
    width = min(shutil.get_terminal_size((90, 24)).columns, 100)
    if kind == "theme":
        layout = share_theme(name)
        preview = theme_preview(layout, width)
    else:
        layout = share_layout(read_preset(args[1]) if len(args) > 1 else load_config())
        preview = None
    problems = share_problems(layout, kind)
    try:
        if name in gallery_names(kind):
            problems.append(name_taken(name, kind))
    except ValueError as e:
        print("(" + names_unchecked(e) + ")")
    if problems:
        what = _("this theme") if kind == "theme" else _("this layout")
        raise ValueError(_("{what} cannot go into the gallery:", what=what)
                         + "".join("\n  ✗ " + p for p in problems))
    print((preview or share_preview(layout, width)).rstrip("\n"))
    print("\033[2m" + _("(sample data: this is how the gallery will show it)") + "\033[0m")
    if description is None:
        if not sys.stdin.isatty():
            raise ValueError(_("add a description: -d \"…\""))
        description = input(_("One-line description: "))
    description = check_description(description)
    url, path = share_link(name, description, layout, kind)
    if path:
        print(paste_file(path, kind))
    print(SHARE_PUBLIC)
    if open_it and sys.stdout.isatty():
        import webbrowser
        if webbrowser.open(url):
            print(SHARE_OPENED)
    print(url)


class PresetExists(ValueError):
    pass


def store_download(name, layout, force=False):
    """Save a downloaded layout as preset `name`; PresetExists if you have a different one by that name."""
    import copy
    layout = layout_of(normalize_config(copy.deepcopy(layout)))
    if name in saved_presets() and not force and layout_of(normalize_config(read_preset(name))) != layout:
        raise PresetExists(_("you already have a different preset named '{name}': add --force to replace it", name=name))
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
            raise ValueError(_("{url} is not JSON", url=url))
        raise
    return name, check_layout(layout, url)


def without_commands(layout, label="‹cmd›"):
    """Copy of a layout whose cmd and py elements are shown as text instead of being run, in a line of the old format
    (a plain list, its left zone) too."""
    import copy
    layout = copy.deepcopy(layout)
    lines = layout.get("lines")
    for line in lines if isinstance(lines, list) else []:
        zones = {"left": line} if isinstance(line, list) else line if isinstance(line, dict) else {}
        for zone in ZONES:
            items = zones.get(zone)
            for k, item in enumerate(items if isinstance(items, list) else []):
                if isinstance(item, dict) and item.get("type") in ("cmd", "py"):
                    shown = label.replace("cmd", "py") if item["type"] == "py" else label
                    items[k] = {"type": "text", "text": shown, "style": "dim"}
    return layout


def confirm_commands(commands, allowed):
    if not commands or allowed:
        return
    listing = "\n".join(f"    $ {c}" for c in commands)
    warning = _("this preset runs shell commands at every render:\n{listing}", listing=listing)
    if not sys.stdin.isatty():
        raise ValueError(warning + "\n" + _("load it with --allow-commands if you trust them"))
    print("⚠ " + warning)
    if input(_("Load it anyway? [y/N] ")).strip().lower() not in ("y", "yes", "o", "oui", "j", "ja", "s", "si", "sí"):
        raise ValueError(_("cancelled"))
