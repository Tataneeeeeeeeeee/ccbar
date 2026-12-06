"""The built-in presets, and saving, loading and listing presets."""

import copy
import json
import os
import re

from .config import COMMON_DEFAULTS, DEFAULT_CONFIG, make_line, normalize_config, pruned, write_json
from .elements import MODULES
from .i18n import _
from .paths import PRESETS_DIR
from .style import ZONES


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
