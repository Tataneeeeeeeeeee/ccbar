"""The options of the elements, the global settings, and reading and normalizing the config."""

import json
import os

from .i18n import _, language_name
from .locales import LANGUAGES
from .paths import CONF_PATH
from .style import (BARS, BG_NAMES, COLOR_NAMES, DECO_CHARS, JOINS, RULE_CHARS, SEPARATORS, STYLES, THEMES, WRAPS,
    ZONES, all_themes, color_label, style_label, theme_label)
from .usage import PACES, PERIODS, SCOPES, TREND_METRICS


# key -> (label, kind, choices); kinds: choice, combo (choice or free text), bool, int, text
OPTS = {
    "color": (_("Color"), "choice", COLOR_NAMES),
    "bg": (_("Background"), "choice", BG_NAMES),
    "style": (_("Style"), "choice", STYLES),
    "label": (_("Prefix"), "text", None),
    "wrap": (_("Frame"), "choice", ["none"] + list(WRAPS)),
    "join": (_("Link to previous element"), "choice", JOINS),
    "pad_left": (_("Left margin (spaces)"), "int", None),
    "pad_right": (_("Right margin (spaces)"), "int", None),
    "hide": (_("Hide order if too narrow"),
             "int", None),
    "width": (_("Width (0 = none / full line)"), "int", None),
    "bar": (_("Bar style"), "choice", list(BARS)),
    "pct": (_("Show %"), "bool", None),
    "show_tokens": (_("Show tokens"), "bool", None),
    "reset": (_("Reset time"), "bool", None),
    "remaining": (_("Time left"), "bool", None),
    "forecast": (_("Forecast at the current pace"), "bool", None),
    "pace": (_("Pace of the forecast"), "choice", PACES),
    "period": (_("Period"), "choice", PERIODS),
    "scope": (_("Sessions"), "choice", SCOPES),
    "metric": (_("Value"), "choice", TREND_METRICS),
    "points": (_("Points (characters)"), "int", None),
    "show_name": (_("Show the name"), "bool", None),
    "show_value": (_("Show the current value"), "bool", None),
    "how": (_("Show the command (ccbar update)"), "bool", None),
    "period_name": (_("Show the period"), "bool", None),
    "show_from": (_("Show from (0 = always)"), "num", None),
    "when": (_("Show only if (branch=main, model=*opus*…)"),
             "text", None),
    "warn_at": (_("Yellow from"), "num", None),
    "crit_at": (_("Red from"), "num", None),
    "changes": (_("Changed files ●"), "bool", None),
    "sync": (_("Ahead ↑ / behind ↓"), "bool", None),
    "stash": (_("Stash ⚑"), "bool", None),
    "full": (_("Full path"), "bool", None),
    "from_project": (_("Path from the project folder"), "bool", None),
    "names": (_("Folder names"), "bool", None),
    "linked": (_("Any git worktree"), "bool", None),
    "misses": (_("Cache misses"), "bool", None),
    "amount": (_("Amount in dollars"), "bool", None),
    "current": (_("Task in progress"), "bool", None),
    "done": (_("Keep when all done"), "bool", None),
    "target": (_("What it works on"), "bool", None),
    "calls": (_("Number of calls"), "bool", None),
    "descriptions": (_("What each one does"), "bool", None),
    "since": (_("Time since the last one"), "bool", None),
    "checks": (_("CI checks (gh)"), "bool", None),
    "charging": (_("↑ when charging"), "bool", None),
    "unplugged": (_("Only on battery"), "bool", None),
    "format": (_("Date format (strftime, empty = auto)"), "text", None),
    "text": (_("Text"), "text", None),
    "command": (_("Shell command"), "text", None),
    "every": (_("Run again after (s, 0 = each refresh)"), "num", None),
    "plugin": (_("Plugin (a file of ~/.config/ccbar/elements)"), "text", None),
    "arg": (_("Argument"), "text", None),
    "char": (_("Rule pattern"), "choice", list(RULE_CHARS)),
    "title": (_("Title in the rule"), "text", None),
    "title_pos": (_("Title position"), "choice", ZONES),
    "title_color": (_("Title color"), "choice", COLOR_NAMES),
    "symbol": (_("Symbol (←→ pick · ⏎ type)"), "combo", DECO_CHARS),
    "count": (_("Repeat"), "int", None),
    "spaces": (_("Spaces around"), "bool", None),
}
COMMON = ["color", "bg", "style", "label", "wrap", "join", "pad_left", "pad_right", "hide", "when"]
COMMON_DEFAULTS = {"color": "default", "bg": "default", "style": "normal", "label": "", "wrap": "none",
                   "join": "sep", "pad_left": 0, "pad_right": 0, "hide": 0, "when": ""}

VALUE_LABELS = {
    "today": _("today"), "week": _("this week (from Monday)"),
    "7d": _("last 7 days"), "month": _("this month"),
    "all": _("all"), "project": _("this project"), "model": _("this model"),
    "context": _("context"), "burn": _("cost rate"), "quota_5h": _("5h quota", context="metric"),
    "quota_7d": _("weekly quota"),
    "window": _("whole window"), "recent": _("recent"), "sooner": _("sooner of the two"),
    "sep": _("separator"), "space": _("space"), "none": _("none"),
    "left": _("left"), "center": _("center"), "right": _("right"),
    "thin": _("thin"), "thick": _("thick"), "double": "double", "dotted": _("dotted"),
    "dashed": _("dashed"), "dots": _("dots"), "bullets": _("bullets"),
    "hyphen": _("hyphen"), "equals": _("equals"), "wave": _("wave"),
    "block": _("block"), "shade": _("shade"),
}

GLOBAL_FIELDS = [
    ("separator", (_("Separator (←→ pick · ⏎ type)"), "combo", SEPARATORS)),
    ("separator_color", (_("Separator color"), "choice", COLOR_NAMES)),
    ("separator_style", (_("Separator style"), "choice", STYLES)),
    ("theme", (_("Color theme"), "choice", list(THEMES))),
    ("warn", (_("Yellow threshold (%)"), "int", None)),
    ("crit", (_("Red threshold (%)"), "int", None)),
    ("width", (_("Total width (0 = auto)"), "int", None)),
    ("refresh", (_("Auto refresh (s, 0 = off)"), "int", None)),
    ("padding", (_("Claude Code padding"), "int", None)),
    ("budget_day", (_("Daily budget ($, 0 = none)"), "num", None)),
    ("budget_week", (_("Weekly budget ($, 0 = none)"), "num", None)),
    ("budget_month", (_("Monthly budget ($, 0 = none)"), "num", None)),
    ("alerts", (_("Desktop alerts (quotas, budgets)"), "bool", None)),
    ("alert_at", (_("Alert when a quota reaches (%)"), "int", None)),
    ("alert_ahead", (_("Warn ahead of time (min, 0 = off)"), "int", None)),
    ("alert_pace", (_("Pace for warning ahead"), "choice", PACES)),
    ("alert_reset", (_("Alert when a quota is back after (%, 0 = off)"), "int", None)),
    ("ascii", (_("ASCII only (terminals without Unicode)"), "bool", None)),
    ("language", (_("Language (auto: the system's)"), "choice", ["auto", *LANGUAGES])),
]


# The settings' short names and their values as the Settings view (g) shows them; ccbar restore shows a change so
SETTING_NAMES = {
    "theme": _("Theme"), "separator": _("Separator"),
    "separator_color": _("Separator color", context="short"),
    "separator_style": _("Separator style", context="short"),
    "ascii": _("ASCII only"), "language": _("Language"),
    "warn": _("Yellow from", context="short"), "crit": _("Red from", context="short"),
    "width": _("Total width"), "padding": _("Padding"),
    "refresh": _("Auto refresh"), "budget_day": _("Day"), "budget_week": _("Week"),
    "budget_month": _("Month"), "alerts": _("Desktop alerts"),
    "alert_at": _("Alert at"), "alert_ahead": _("Warn ahead"), "alert_pace": _("Pace"),
    "alert_reset": _("Back after"),
}


def setting_value(key, value):
    """A setting's value as the Settings view writes it: 50 %, 60 s, $15, auto, off."""
    from .elements import fmt_num  # here, not at the top: elements imports settings, which imports config
    try:
        if key in ("ascii", "alerts"):
            return _("on") if value else _("off")
        if key == "alert_reset":
            return _("off") if not value else f"{fmt_num(value)} %"
        if key in ("warn", "crit", "alert_at"):
            return f"{fmt_num(value or 0)} %"
        if key == "width":
            return _("auto") if not value else _("{value} cols", value=fmt_num(value))
        if key == "refresh":
            return _("off") if not value else f"{fmt_num(value)} s"
        if key == "alert_ahead":
            return _("off") if not value else f"{fmt_num(value)} min"
        if key.startswith("budget_"):
            return _("none") if not value else "$" + fmt_num(value)
    except (TypeError, ValueError):  # a hand-edited config
        return str(value)
    if key == "separator":
        return f"'{value}'"
    if key == "alert_pace":
        return VALUE_LABELS.get(value, str(value))
    if key == "language":
        return language_name(value)
    if key == "separator_color":
        return color_label(value or "default")
    if key == "separator_style":
        return style_label(value)
    if key == "theme":
        return theme_label(value)
    return str(value if value is not None else "none")


def settings_fields():
    """The settings, with your own themes among the theme choices."""
    return [(key, (f[0], f[1], all_themes()) if key == "theme" else f) for key, f in GLOBAL_FIELDS]


def make_line(left=(), center=(), right=()):
    return {"left": list(left), "center": list(center), "right": list(right)}


DEFAULT_CONFIG = {
    "separator": " | ", "separator_color": "default", "separator_style": "dim",
    "warn": 50, "crit": 80, "width": 0, "refresh": 60, "padding": 0, "theme": "none",
    "budget_day": 0, "budget_week": 0, "budget_month": 0, "alerts": False, "alert_at": 90, "alert_ahead": 30,
    "alert_pace": "sooner", "alert_reset": 90, "ascii": False, "language": "auto",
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
        import copy
        cfg = copy.deepcopy(DEFAULT_CONFIG)
    return normalize_config(cfg)


def normalize_config(cfg):
    if not isinstance(cfg, dict):
        cfg = {}
    for key, value in GLOBAL_DEFAULTS.items():
        cfg.setdefault(key, value)
    if not isinstance(cfg.get("lines"), list):
        import copy
        cfg["lines"] = copy.deepcopy(DEFAULT_CONFIG["lines"])
    cfg["lines"] = [normalize_line(line) for line in cfg["lines"]]
    return cfg


def pruned(cfg):
    """Copy of the config without empty lines: what gets written to disk."""
    import copy
    c = copy.deepcopy(cfg)
    c["lines"] = [line for line in c["lines"] if any(line[z] for z in ZONES)]
    return c


def write_text(path, text):
    """Write a file whole, or not at all (a temporary file renamed)."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = f"{path}.tmp{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.tmp{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)
