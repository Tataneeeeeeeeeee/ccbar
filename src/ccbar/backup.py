"""Backup and restore: your config, presets, themes and usage in one file, to move them to another machine; and
the backup each restore makes first, to take it back."""

import datetime
import json
import os
import sys

from . import __version__
from .config import SETTING_NAMES, load_config, normalize_config, pruned, setting_value, write_json
from .helpers import text_width
from .i18n import _, _n
from .paths import BACKUPS_DIR, CONF_PATH, HISTORY
from .presets import (LAYOUT_ONLY, PRESET_NAME, autosave, layout_commands, preset_path, read_preset,
    saved_presets)
from .settings import sync_if_installed
from .style import THEMES, _theme_cache, check_theme, custom_themes, theme_path
from .usage import locked, read_history


# One file with what makes your status line yours, to move it to another machine: the config (layout, settings,
# budgets, alerts), your presets and your themes; your usage history only when asked. What belongs to this machine
# stays out: the status line ccbar replaced, the projects you trusted, the last input, the editor's state.
# Before a restore writes anything, it makes a backup of how things are, in BACKUPS_DIR, with what the restore
# adds: restoring that one (ccbar restore --undo) takes the restore back.

BACKUP_KIND = "ccbar backup"
HISTORY_KEYS = ("days", "projects", "models")
CONFIG_KINDS = ("layout", "settings", "budgets", "alerts")  # the parts of the config a restore shows apart
KEEP_BACKUPS = 10  # the newest backups made before a restore stay, the older ones go
UNDO_PREFIX = "before-restore-"


def make_backup(history=False, skipped=None):
    """The backup of this machine's setup. A preset or theme that a restore would refuse (a file broken by hand)
    is left out, so the rest can be restored: its name goes into `skipped`."""
    skipped = [] if skipped is None else skipped
    data = {"kind": BACKUP_KIND, "version": __version__,
            "created": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
            "config": None, "presets": {}, "themes": {}}
    if os.path.exists(CONF_PATH):
        cfg = pruned(load_config())
        cfg.pop("previous_statusline", None)
        data["config"] = cfg
    for name in saved_presets():
        try:
            if not PRESET_NAME.match(name):
                raise ValueError(name)
            data["presets"][name] = read_preset(preset_path(name))
        except ValueError:
            skipped.append(_("preset '{name}'", name=name))
    for name in custom_themes():
        theme = _current_json(theme_path(name))
        if theme is None or check_theme(theme)[1]:
            skipped.append(_("theme '{name}'", name=name))
        else:
            data["themes"][name] = theme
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
        raise ValueError(_("cannot read {path}: {error}", path=path, error=e))
    if not isinstance(data, dict) or data.get("kind") != BACKUP_KIND:
        raise ValueError(_("{path} is not a ccbar backup (ccbar backup makes one)", path=path))
    problems = []
    if data.get("config") is not None and not (isinstance(data["config"], dict) and isinstance(data["config"].get("lines"), list)):
        problems.append(_("config: not a ccbar config"))
    for group in ("presets", "themes"):
        if not isinstance(data.get(group, {}), dict):
            problems.append(f"{group}: " + _("not an object"))
            data[group] = {}
    for name, layout in (data.get("presets") or {}).items():
        if not PRESET_NAME.match(str(name)):
            problems.append(_("preset '{name}': not a preset name", name=name))
        elif not (isinstance(layout, dict) and isinstance(layout.get("lines"), list)):
            problems.append(_("preset '{name}': not a layout", name=name))
    for name, theme in (data.get("themes") or {}).items():
        if not PRESET_NAME.match(str(name)) or name in THEMES:
            problems.append(_("theme '{name}': not a name for your own theme", name=name))
        else:
            problems += [_("theme '{name}': ", name=name) + p for p in check_theme(theme)[1]]
    hist = data.get("history")
    if hist is not None and not (isinstance(hist, dict) and all(isinstance(hist.get(k, {}), dict) for k in HISTORY_KEYS)):
        problems.append(_("history: not a usage history"))
    if data.get("undo") is not None and not good_undo(data["undo"]):
        problems.append(_("undo: not what a restore added"))
    if problems:
        raise ValueError(_("{path} cannot be restored:", path=path)
                         + "".join("\n  ✗ " + p for p in problems))
    return data


def good_undo(undo):
    """Whether a backup's undo part (what the restore it was made for added) has the shape undo_backup() writes."""
    if not isinstance(undo, dict) or not isinstance(undo.get("config", ""), str):
        return False
    if not isinstance(undo.get("history", {}), dict):
        return False
    for group in ("presets", "themes"):
        part = undo.get(group, {})
        if not isinstance(part, dict):
            return False
        if not all(PRESET_NAME.match(str(n)) and isinstance(v, str) for n, v in part.items()):
            return False
    return True


def _current_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def digest(value):
    """A short fingerprint of some JSON, to tell later whether a file is still what a restore wrote."""
    import hashlib  # here, not at the top: a render must not load it (tests/test_speed.py)
    text = json.dumps(value, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def config_kind(key):
    """The part of the config a key belongs to: layout (what a preset holds, and which preset it is), settings,
    budgets or alerts; None for this machine's (the status line ccbar replaced)."""
    if key == "previous_statusline":
        return None
    if key.startswith("budget"):
        return "budgets"
    if key.startswith("alert"):
        return "alerts"
    return "settings" if key in LAYOUT_ONLY and key != "preset" else "layout"


def config_part(cfg, kind):
    return {k: v for k, v in cfg.items() if config_kind(k) == kind}


def setting_change(key, mine, theirs):
    return _("{setting}: {yours} → {theirs}", setting=SETTING_NAMES.get(key, key), yours=setting_value(key, mine),
             theirs=setting_value(key, theirs))


def config_plan(theirs_raw):
    """[(kind, "", action, details)] for each part of the config: the layout as a whole (a backup's layout is
    complete), the other parts setting by setting; a setting the backup does not have (from an older ccbar) stays
    yours. details: the settings that change, as the Settings view shows them."""
    import copy
    exists = os.path.exists(CONF_PATH)
    mine = pruned(load_config())
    theirs = pruned(normalize_config(copy.deepcopy(theirs_raw)))
    plan = []
    for kind in CONFIG_KINDS:
        a, b = config_part(mine, kind), config_part(theirs, kind)
        if kind == "layout":
            a.pop("preset", None)
            b.pop("preset", None)
            details = []
            changed = a != b
        else:
            details = [setting_change(k, a.get(k), b[k]) for k in b if k in theirs_raw and a.get(k) != b[k]]
            changed = bool(details)
        plan.append((kind, "", "same" if not changed else "replace" if exists else "new", details))
    return plan


def planned_config(data, plan):
    """The config a restore writes, or None when it keeps yours: your settings, with the parts that change taken
    from the backup. The status line ccbar replaced stays this machine's."""
    import copy
    changed = {what for what, _name, action, _d in plan if what in CONFIG_KINDS and action != "same"}
    if not changed:
        return None
    new = load_config()
    theirs_raw = data["config"]
    theirs = normalize_config(copy.deepcopy(theirs_raw))
    if "layout" in changed:
        for key in [k for k in new if config_kind(k) == "layout"]:
            del new[key]
        new.update(config_part(theirs, "layout"))
    for kind in changed - {"layout"}:
        new.update({k: v for k, v in config_part(theirs, kind).items() if k in theirs_raw})
    return normalize_config(new)


def history_changes(old, new):
    """What changed between two histories, day by day: {days: {day: [before, after]}, projects: {name: {...}},
    models: {...}}, None for a day that is not there."""
    out = {}
    for key in HISTORY_KEYS:
        if key == "days":
            groups = [(None, old["days"], new["days"])]
        else:
            groups = [(name, old[key].get(name) or {}, new[key].get(name) or {}) for name in {*old[key], *new[key]}]
        for name, before, after in groups:
            diff = {day: [before.get(day), after.get(day)] for day in sorted({*before, *after})
                    if before.get(day) != after.get(day)}
            if diff and name is None:
                out["days"] = diff
            elif diff:
                out.setdefault(key, {})[name] = diff
    return out


def _amount(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def unmerged_history(h, changes):
    """The history with changes (history_changes()) taken back: each day goes back to what it was, unless it has
    changed again since (a session counted after the restore stays)."""
    import copy
    h = copy.deepcopy(h)
    for key in HISTORY_KEYS:
        part = changes.get(key) if isinstance(changes, dict) else None
        if not isinstance(part, dict):
            continue
        groups = [(h["days"], part)] if key == "days" else \
            [(h[key].setdefault(name, {}), days) for name, days in part.items() if isinstance(days, dict)]
        for mine, days in groups:
            if not isinstance(mine, dict):
                continue
            for day, pair in days.items():
                if not (isinstance(pair, list) and len(pair) == 2):
                    continue
                before, after = pair
                if _amount(mine.get(day)) != _amount(after):  # changed since, or not an amount
                    continue
                if before is None:
                    mine.pop(day, None)
                else:
                    mine[day] = before
        if key != "days":
            for name in [n for n, days in h[key].items() if days == {} and n in part]:
                del h[key][name]
    return h


def restore_plan(data):
    """[(what, name, action, details)]. action: new, replace or same; for the usage history, merge; for what a
    restore added, when its backup is restored (undo): remove, kept (changed since) or unmerge."""
    plan = []
    if data.get("config") is not None:
        plan += config_plan(data["config"])
    for group, path in (("presets", preset_path), ("themes", theme_path)):
        for name, value in sorted((data.get(group) or {}).items()):
            current = _current_json(path(name))
            plan.append((group[:-1], name, "new" if current is None else "same" if current == value else "replace", []))
    h = read_history()
    if data.get("history"):
        plan.append(("history", "", "same" if merged_history(h, data["history"]) == h else "merge", []))
    undo = data.get("undo") or {}
    if undo.get("config") and os.path.exists(CONF_PATH):
        current = _current_json(CONF_PATH)
        same = current is not None and digest(current) == undo["config"]
        plan.append(("config", "", "remove" if same else "kept", []))
    for group, path in (("presets", preset_path), ("themes", theme_path)):
        for name, fingerprint in sorted((undo.get(group) or {}).items()):
            current = _current_json(path(name))
            if current is not None:
                plan.append((group[:-1], name, "remove" if digest(current) == fingerprint else "kept", []))
    if undo.get("history") and unmerged_history(h, undo["history"]) != h:
        plan.append(("history", "", "unmerge", []))
    return plan


def _keep(path):
    import shutil
    if os.path.exists(path):
        shutil.copyfile(path, path + ".bak")


def merged_history(h, theirs):
    """The history with a backup's merged in: each day keeps the larger of the two amounts, so restoring the
    same backup twice counts nothing twice."""
    import copy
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


def restored_history(h, data, plan):
    """The history once a restore is done: the backup's merged in, what an undone restore added taken out."""
    actions = {action for what, _name, action, _d in plan if what == "history"}
    if "merge" in actions:
        h = merged_history(h, data["history"])
    if "unmerge" in actions:
        h = unmerged_history(h, data["undo"]["history"])
    return h


def undo_backup(data, plan):
    """Before a restore writes anything: a backup of how things are, plus what the restore adds (presets, themes,
    the config when you had none, the days of usage it changes), which restoring this backup takes out again
    when it is still as the restore left it. Returns its path; the oldest go once there are KEEP_BACKUPS."""
    snapshot = make_backup()
    undo = {}
    for what, name, action, _d in plan:
        if what in ("preset", "theme") and action == "new":
            undo.setdefault(what + "s", {})[name] = digest(data[what + "s"][name])
    new = planned_config(data, plan) if data.get("config") is not None else None
    if new is not None and snapshot["config"] is None:
        undo["config"] = digest(pruned(new))
    if any(what == "history" and action != "same" for what, _name, action, _d in plan):
        h = read_history()
        undo["history"] = history_changes(h, restored_history(h, data, plan))
    snapshot["undo"] = undo
    os.makedirs(BACKUPS_DIR, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y-%m-%d-%H%M%S")
    same_second = [backup_order(os.path.basename(p))[1] for p in undo_backups()
                   if backup_order(os.path.basename(p))[0] == stamp]
    n = max(same_second) + 1 if same_second else 1
    path = os.path.join(BACKUPS_DIR, f"{UNDO_PREFIX}{stamp}" + (f"-{n}" if n > 1 else "") + ".json")
    write_json(path, snapshot)
    for old in undo_backups()[:-KEEP_BACKUPS]:
        try:
            os.remove(old)
        except OSError:
            pass
    return path


def undo_backups():
    """The backups restore made before it wrote, oldest first."""
    try:
        names = [f for f in os.listdir(BACKUPS_DIR) if f.startswith(UNDO_PREFIX) and f.endswith(".json")]
    except OSError:
        return []
    return [os.path.join(BACKUPS_DIR, f) for f in sorted(names, key=backup_order)]


def backup_order(name):
    """(its time, its number) of a before-restore-DATE-TIME[-N].json: a second can see two restores."""
    parts = name[len(UNDO_PREFIX):-len(".json")].split("-")
    n = parts[4] if len(parts) > 4 else ""
    return "-".join(parts[:4]), int(n) if n.isdigit() else 1


def apply_backup(data, plan):
    new = planned_config(data, plan) if data.get("config") is not None else None
    if new is not None:
        current = load_config() if os.path.exists(CONF_PATH) else None
        if current is not None:
            if any(what == "layout" and action != "same" for what, _name, action, _d in plan):
                autosave(current)
            _keep(CONF_PATH)
        write_json(CONF_PATH, pruned(new))
        sync_if_installed(new)
    history = False
    for what, name, action, _d in plan:
        if action in ("same", "kept"):
            continue
        if what == "history":
            history = True
        elif what == "config" and action == "remove":
            _keep(CONF_PATH)
            os.remove(CONF_PATH)
            sync_if_installed(load_config())
        elif what == "preset":
            _keep(preset_path(name))
            if action == "remove":
                os.remove(preset_path(name))
            else:
                write_json(preset_path(name), data["presets"][name])
        elif what == "theme":
            _keep(theme_path(name))
            if action == "remove":
                os.remove(theme_path(name))
            else:
                write_json(theme_path(name), data["themes"][name])
            _theme_cache.pop(theme_path(name), None)
    if history:
        with locked(HISTORY + ".lock"):
            write_json(HISTORY, restored_history(read_history(), data, plan))


def shell_commands(data):
    """The shell commands of the layouts in a backup (its config's and its presets'), each once."""
    layouts = ([data["config"]] if data.get("config") is not None else []) + list((data.get("presets") or {}).values())
    return sorted({c for layout in layouts for c in layout_commands(layout)})


def cmd_backup(args):
    """ccbar backup [FILE] [--history] [--force]"""
    args = list(args)
    history, force = "--history" in args, "--force" in args
    rest = [a for a in args if a not in ("--history", "--force")]
    if len(rest) > 1:
        raise ValueError(_("usage: ccbar backup [FILE] [--history] [--force]"))
    path = rest[0] if rest else f"ccbar-backup-{datetime.date.today().isoformat()}.json"
    skipped = []
    data = make_backup(history, skipped)
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    commands = shell_commands(data)
    if path == "-":
        sys.stdout.write(text)
        warn_backup(commands, skipped, sys.stderr)
        return
    path = os.path.expanduser(path)
    if os.path.exists(path) and not force:
        raise ValueError(_("{path} already exists: add --force to replace it", path=path))
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    parts = [_("config")] if data["config"] else []
    parts.append(_("{presets} presets", presets=len(data["presets"])))
    parts.append(_("{themes} themes", themes=len(data["themes"])))
    if history:
        parts.append(_("usage of {days} days", days=len(data["history"]["days"])))
    print("✓ " + ", ".join(parts) + f" → {path}")
    warn_backup(commands, skipped, sys.stdout)
    print("  " + _("on the other machine: ccbar restore {file}", file=os.path.basename(path)))


def warn_backup(commands, skipped, out):
    """What a backup left out (broken files), and the shell commands it holds as they are: one may hold a secret
    or a path."""
    if skipped:
        print("⚠ " + _("left out, since a restore would refuse it: {names}",
                       names=", ".join(skipped)), file=out)
    if commands:
        print("⚠ " + _("it holds the shell commands of your layouts: check that none has a password, a token or a "
                       "path of this machine before you send it"), file=out)
        for c in commands:
            print(f"    $ {c}", file=out)


def plan_rows(data, plan):
    """The rows that show a restore's plan: one per part of the config, preset, theme and the history, with the
    settings that change under their part; the presets (themes) that are already the same, on one row."""
    labels = {"new": _("new"), "replace": _("replaces yours (kept as .bak)"),
              "same": _("already the same"), "merge": _("merged with yours"),
              "remove": _("added by the restore: removed (kept as .bak)"),
              "kept": _("added by the restore, changed since: kept"),
              "unmerge": _("the days the restore added are taken out")}
    kinds = {"config": _("Config"), "preset": _("Preset"), "theme": _("Theme"), "history": _("Usage"),
             "layout": _("Layout"), "settings": _("Settings"), "budgets": _("Budgets"), "alerts": _("Alerts")}
    same = {what: sum(1 for w, _name, action, _d in plan if w == what and action == "same")
            for what in ("preset", "theme")}
    shown = []
    for what, name, action, details in plan:
        if what in same and action == "same":
            if same[what]:
                shown.append((what, "", _n("{n} is already the same", "{n} are already the same", same.pop(what)), []))
            continue
        label = labels[action]
        if what == "layout" and action == "replace":
            label = _("replaces yours (kept as the autosave preset unless it is one of your presets)")
        elif what in CONFIG_KINDS and action == "replace":
            label = _("replaces yours")
        if what == "history" and action == "merge":
            label += f" ({len((data['history'].get('days') or {}))} " + _("days") + ")"
        shown.append((what, name, label, details))
    width = max([text_width(kinds[what]) for what, *_rest in shown] or [0])
    names = max([text_width(name) for _what, name, *_rest in shown] or [0])
    rows = []
    for what, name, label, details in shown:
        name = name + " " * (names - text_width(name) + 1) if names else ""
        rows.append(f"  {kinds[what]}{' ' * (width - text_width(kinds[what]))} {name}{label}")
        rows += [" " * (2 + width + 1 + (names + 1 if names else 0) + 2) + detail for detail in details]
    return rows


def cmd_restore(args):
    """ccbar restore FILE [--yes] [--allow-commands] · ccbar restore --undo"""
    args = list(args)
    yes, allow, undo = "--yes" in args or "-y" in args, "--allow-commands" in args, "--undo" in args
    rest = [a for a in args if a not in ("--yes", "-y", "--allow-commands", "--undo")]
    if len(rest) != (0 if undo else 1):
        raise ValueError(_("usage: ccbar restore FILE [--yes] [--allow-commands] · ccbar restore --undo"))
    if undo:
        backups = undo_backups()
        if not backups:
            raise ValueError(_("no restore to take back: each restore keeps how things were in {folder}",
                               folder=BACKUPS_DIR))
        rest = [backups[-1]]
    data = read_backup(rest[0])
    plan = restore_plan(data)
    if undo:
        print(_("Back to how things were before the restore of {created}:", created=data.get("created", "?")))
    else:
        print(_("Backup of ccbar {version}, {created}:", version=data.get("version", "?"),
                created=data.get("created", "?")))
    for row in plan_rows(data, plan):
        print(row)
    changes = [p for p in plan if p[2] not in ("same", "kept")]
    if not changes:
        print(_("Nothing to change."))
        return
    yours = set(shell_commands(make_backup()))  # those already run here need no consent again
    commands = [c for c in shell_commands(data) if c not in yours]
    if commands:
        print("⚠ " + _("these layouts run shell commands at every render:"))
        for c in commands:
            print(f"    $ {c}")
    if not yes:
        if not sys.stdin.isatty():
            raise ValueError(_("add --yes to restore it"))
        if input(_("Restore? [y/N] ")).strip().lower() not in ("y", "yes", "o", "oui", "j", "ja", "s", "si", "sí"):
            raise ValueError(_("cancelled"))
    elif commands and not allow:  # as for a downloaded layout: --yes is not consent to run commands
        if not sys.stdin.isatty():
            raise ValueError(_("add --allow-commands if you trust these commands"))
        if input(_("Restore? [y/N] ")).strip().lower() not in ("y", "yes", "o", "oui", "j", "ja", "s", "si", "sí"):
            raise ValueError(_("cancelled"))
    kept = undo_backup(data, changes)
    apply_backup(data, changes)
    print("✓ " + _("restored: {n} changes", n=len(changes)))
    print("  " + _("to take it back: ccbar restore --undo (how things were is in {path})", path=kept))
