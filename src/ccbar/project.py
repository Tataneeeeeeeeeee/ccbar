"""Per-project config (.ccbar.json), its trust, and the commands project, project init and trust."""

import copy
import json
import os

from .config import GLOBAL_DEFAULTS, load_config, normalize_config, write_json
from .helpers import get
from .i18n import _
from .paths import CONF_PATH, PROJECT_FILE, TRUST_PATH
from .presets import apply_layout, check_preset_name, layout_commands, layout_of, read_preset
from .share import without_commands


def find_project(start):
    """The .ccbar.json that applies in folder `start`: in it or in the closest parent. None if there is none."""
    if not isinstance(start, str) or not start:
        return None
    d = os.path.abspath(os.path.expanduser(start))
    while True:
        path = os.path.join(d, PROJECT_FILE)
        if os.path.isfile(path):
            return path
        parent = os.path.dirname(d)
        if parent == d:
            return None
        d = parent


def file_hash(path):
    with open(path, "rb") as f:
        import hashlib
        return hashlib.sha256(f.read()).hexdigest()


def read_trust():
    try:
        with open(TRUST_PATH, encoding="utf-8") as f:
            trusted = json.load(f)
        return trusted if isinstance(trusted, dict) else {}
    except (OSError, ValueError):
        return {}


def is_trusted(path):
    try:
        return read_trust().get(os.path.realpath(path)) == file_hash(path)
    except OSError:
        return False


def trust(path):
    trusted = read_trust()
    trusted[os.path.realpath(path)] = file_hash(path)
    write_json(TRUST_PATH, trusted)


def read_project(path):
    try:
        with open(path, encoding="utf-8") as f:
            proj = json.load(f)
    except (OSError, ValueError) as e:
        raise ValueError(_(f"cannot read {path}: {e}", f"impossible de lire {path} : {e}"))
    if not isinstance(proj, dict):
        raise ValueError(_(f"{path} is not a JSON object", f"{path} n'est pas un objet JSON"))
    if "lines" in proj and not isinstance(proj["lines"], list):
        raise ValueError(_(f"{path}: \"lines\" must be a list", f"{path} : « lines » doit être une liste"))
    return proj


def project_config(cfg, path):
    """(config, commands, trusted): the global config with the project file applied over it.

    "preset" starts from one of your presets (by name only), "lines" replaces the layout, and display
    settings replace yours. Commands of an untrusted file are shown as text, never run."""
    proj = read_project(path)
    new = copy.deepcopy(cfg)
    if proj.get("preset"):
        name = str(proj["preset"])
        check_preset_name(name)
        new = apply_layout(cfg, read_preset(name), name)
    if "lines" in proj:
        new["lines"] = copy.deepcopy(proj["lines"])
        new.pop("preset", None)
    for key, value in proj.items():
        if key in GLOBAL_DEFAULTS:
            new[key] = value
    new = normalize_config(new)
    commands = layout_commands({"lines": proj.get("lines", [])})
    trusted = not commands or is_trusted(path)
    if not trusted:
        new = without_commands(new, _("‹cmd: ccbar trust›", "‹cmd : ccbar trust›"))
    return new, commands, trusted


def effective_config(folder):
    """(config, project file or None) for a session running in `folder`. A broken project file is ignored."""
    cfg = load_config()
    path = find_project(folder)
    if path:
        try:
            return project_config(cfg, path)[0], path
        except (ValueError, OSError):
            pass
    return cfg, None


def session_folder(data):
    return get(data, "workspace.current_dir") or get(data, "cwd") or get(data, "workspace.project_dir")


def cmd_project(args):
    if args[:1] == ["init"]:
        return cmd_project_init(args[1:])
    path = find_project(os.getcwd())
    if not path:
        print(_(f"No {PROJECT_FILE} here or in a parent folder: your config applies ({CONF_PATH}).",
                f"Aucun {PROJECT_FILE} ici ni plus haut : ta config s'applique ({CONF_PATH})."))
        print("\033[2m  " + _("ccbar project init [PRESET] creates one", "ccbar project init [PRESET] en crée un")
              + "\033[0m")
        return
    proj = read_project(path)
    print(_("Project config: ", "Config du projet : ") + path)
    if proj.get("preset"):
        print("  " + _("starts from preset ", "part du preset ") + str(proj["preset"]))
    if "lines" in proj:
        n = len(proj["lines"])
        print("  " + _(f"its own layout ({n} line{'s' * (n != 1)})", f"sa propre disposition ({n} ligne{'s' * (n > 1)})"))
    settings = [k for k in proj if k in GLOBAL_DEFAULTS]
    if settings:
        print("  " + _("settings: ", "réglages : ") + ", ".join(f"{k}={proj[k]}" for k in settings))
    _cfg, commands, trusted = project_config(load_config(), path)
    if commands:
        state = _("trusted: they run", "approuvées : elles tournent") if trusted else \
            _("not trusted: shown as text (ccbar trust)", "non approuvées : affichées en texte (ccbar trust)")
        print("  " + _(f"commands ({state}):", f"commandes ({state}) :"))
        for c in commands:
            print(f"    $ {c}")


def cmd_project_init(args):
    names = [a for a in args if not a.startswith("--")]
    path = os.path.abspath(PROJECT_FILE)
    if os.path.exists(path) and "--force" not in args:
        raise ValueError(_(f"{path} already exists (--force to replace it)", f"{path} existe déjà (--force pour le remplacer)"))
    if names:
        check_preset_name(names[0])
        read_preset(names[0])  # must exist
        proj = {"preset": names[0]}
    else:
        proj = layout_of(load_config())
    write_json(path, proj)
    if layout_commands(proj):
        trust(path)  # you wrote it
    print("✓ " + _("created", "créé") + f" {path}")
    print("\033[2m  " + _("ccbar edit .ccbar.json to change it; commit it to share it",
                           "ccbar edit .ccbar.json pour le modifier ; commite-le pour le partager") + "\033[0m")


def cmd_trust(args):
    path = os.path.abspath(args[0]) if args else find_project(os.getcwd())
    if not path or not os.path.isfile(path):
        raise ValueError(_(f"no {PROJECT_FILE} here or in a parent folder", f"aucun {PROJECT_FILE} ici ni plus haut"))
    commands = layout_commands({"lines": read_project(path).get("lines", [])})
    trust(path)
    print("✓ " + _("trusted", "approuvé") + f" {path}")
    for c in commands:
        print(f"    $ {c}")
    print("\033[2m  " + _("a change to the file withdraws the trust", "une modification du fichier retire l'approbation")
          + "\033[0m")
