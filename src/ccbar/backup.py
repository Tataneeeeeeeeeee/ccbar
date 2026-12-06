"""Backup and restore: your config, presets, themes and usage in one file."""

import copy
import datetime
import json
import os
import shutil
import sys

from . import __version__
from .config import load_config, normalize_config, pruned, write_json
from .i18n import _
from .paths import CONF_PATH, HISTORY
from .presets import PRESET_NAME, autosave, layout_commands, preset_path, read_preset, saved_presets
from .settings import sync_if_installed
from .style import THEMES, _theme_cache, check_theme, custom_themes, theme_path
from .usage import locked, read_history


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
