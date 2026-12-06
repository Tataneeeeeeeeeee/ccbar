"""The options of the elements, the global settings, and reading and normalizing the config."""

import copy
import json
import os

from .i18n import _
from .paths import CONF_PATH
from .style import (BARS, BG_NAMES, COLOR_NAMES, DECO_CHARS, JOINS, RULE_CHARS, SEPARATORS, STYLES, THEMES, WRAPS,
    ZONES, all_themes)
from .usage import PERIODS, SCOPES, TREND_METRICS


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
