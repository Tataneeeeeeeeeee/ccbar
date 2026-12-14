"""Per-project config (.ccbar.json), its trust, and the commands project, project init and trust."""

import json
import os

from .config import GLOBAL_DEFAULTS, load_config, normalize_config, write_json
from .helpers import get
from .i18n import _, _n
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


def current_folder():
    """The shell's folder; None when it is gone (removed under the shell)."""
    try:
        return os.getcwd()
    except OSError:
        return None


def folder_layout(folder):
    """(the folder, the .ccbar.json that gives it its own layout or None), as the status line and ccbar project
    find it: the file in `folder` or its closest parent, whose folder it is then. Without one, `folder` itself,
    where ccbar project init writes one."""
    path = find_project(folder)
    return (os.path.dirname(path) if path else os.path.abspath(folder)), path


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
        raise ValueError(_("cannot read {path}: {error}", path=path, error=e))
    if not isinstance(proj, dict):
        raise ValueError(_("{path} is not a JSON object", path=path))
    if "lines" in proj and not isinstance(proj["lines"], list):
        raise ValueError(_('{path}: "lines" must be a list', path=path))
    return proj


def project_config(cfg, path):
    """(config, commands, trusted): the global config with the project file applied over it.

    "preset" starts from one of your presets (by name only), "lines" replaces the layout, and display
    settings replace yours. Commands of an untrusted file are shown as text, never run."""
    import copy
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
        new = without_commands(new, _("‹cmd: ccbar trust›"))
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
        print(_("No {project_file} here or in a parent folder: your config applies ({config}).",
                project_file=PROJECT_FILE, config=CONF_PATH))
        print("\033[2m  " + _("ccbar project init [PRESET] creates one")
              + "\033[0m")
        return
    proj = read_project(path)
    print(_("Project config: ") + path)
    if proj.get("preset"):
        print("  " + _("starts from preset ") + str(proj["preset"]))
    if "lines" in proj:
        n = len(proj["lines"])
        print("  " + _n("its own layout ({n} line)", "its own layout ({n} lines)", n))
    settings = [k for k in proj if k in GLOBAL_DEFAULTS]
    if settings:
        print("  " + _("settings: ") + ", ".join(f"{k}={proj[k]}" for k in settings))
    _cfg, commands, trusted = project_config(load_config(), path)
    if commands:
        state = _("trusted: they run") if trusted else \
            _("not trusted: shown as text (ccbar trust)")
        print("  " + _("commands ({state}):", state=state))
        for c in commands:
            print(f"    $ {c}")


def cmd_project_init(args):
    names = [a for a in args if not a.startswith("--")]
    path = os.path.abspath(PROJECT_FILE)
    if os.path.exists(path) and "--force" not in args:
        raise ValueError(_("{path} already exists (--force to replace it)", path=path))
    if names:
        check_preset_name(names[0])
        read_preset(names[0])  # must exist
        proj = {"preset": names[0]}
    else:
        proj = layout_of(load_config())
    write_json(path, proj)
    if layout_commands(proj):
        trust(path)  # you wrote it
    print("✓ " + _("created") + f" {path}")
    print("\033[2m  " + _("ccbar edit .ccbar.json to change it; commit it to share it") + "\033[0m")


def cmd_trust(args):
    path = os.path.abspath(args[0]) if args else find_project(os.getcwd())
    if not path or not os.path.isfile(path):
        raise ValueError(_("no {project_file} here or in a parent folder", project_file=PROJECT_FILE))
    commands = layout_commands({"lines": read_project(path).get("lines", [])})
    trust(path)
    print("✓ " + _("trusted") + f" {path}")
    for c in commands:
        print(f"    $ {c}")
    print("\033[2m  " + _("a change to the file withdraws the trust")
          + "\033[0m")
