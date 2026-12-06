"""Claude Code's settings.json: installing ccbar's status line, the launcher, who installed ccbar."""

import json
import os
import shlex
import shutil
import sys

from .config import pruned, write_json
from .i18n import _
from .paths import CONF_PATH, SELF, SETTINGS, WINDOWS


def read_settings():
    try:
        with open(SETTINGS, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def is_ours(status_line):
    return isinstance(status_line, dict) and "ccbar" in str(status_line.get("command", ""))


def managed_by(path=None):
    """The package manager that installed this copy of ccbar (None for the curl installer or a clone)."""
    path = path or SELF
    if path.startswith(sys.prefix + os.sep) and os.path.exists(os.path.join(sys.prefix, "pipx_metadata.json")):
        return "pipx"
    path = path.replace("\\", "/")
    if "/pipx/venvs/" in path:
        return "pipx"
    if "/Cellar/" in path:
        return "brew"
    if path.startswith("/usr/lib/ccbar/"):
        return "pacman"
    if "/site-packages/" in path or "/dist-packages/" in path:
        return "pip"
    return None


UPGRADE = {"pipx": "pipx upgrade ccbar-statusline", "brew": "brew upgrade ccbar",
           "pacman": _("your AUR helper, e.g. yay -Syu ccbar", "ton assistant AUR, par ex. yay -Syu ccbar"),
           "pip": "pip install -U ccbar-statusline"}


LAUNCHER = "ccbar_run.py"
LAUNCHER_CODE = """# Written by ccbar install. Python never keeps the compiled code of a script it runs directly, so
# running ccbar.py would compile its thousands of lines at every render; imported, it is compiled once.
import ccbar

ccbar.main()
"""


def same_file(a, b):
    """Whether two paths name the same file (links, case on Windows, ~)."""
    def norm(p):
        return os.path.normcase(os.path.realpath(os.path.expanduser(p)))
    return norm(a) == norm(b)


def launcher():
    """The launcher next to this copy, written if needed; None where it cannot be."""
    path = os.path.join(os.path.dirname(SELF), LAUNCHER)
    try:
        with open(path, encoding="utf-8") as f:
            if f.read() == LAUNCHER_CODE:
                return path
    except OSError:
        pass
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(LAUNCHER_CODE)
        return path
    except OSError:
        return None


def statusline_command():
    """What Claude Code runs. A package's own files move when it is upgraded (or Python is): its ccbar
    command on the PATH does not. Other copies run through the launcher, which imports ccbar."""
    if managed_by():
        found = shutil.which("ccbar")
        if found:
            return f"{quote_path(found)} render"
    target = launcher() or SELF
    if WINDOWS:
        return f"{quote_path(sys.executable)} {quote_path(target)} render"
    return f"python3 {shlex.quote(target)} render"


def quote_path(path):
    """A path for a command line: shell quoting, or on Windows double quotes and forward slashes, which both
    cmd.exe and the bash Claude Code uses there understand."""
    if WINDOWS:
        return '"' + path.replace("\\", "/") + '"'
    return shlex.quote(path)


def statusline_entry(cfg):
    entry = {"type": "command", "command": statusline_command()}
    if int(cfg.get("refresh") or 0) > 0:
        entry["refreshInterval"] = int(cfg["refresh"])
    if int(cfg.get("padding") or 0) > 0:
        entry["padding"] = int(cfg["padding"])
    return entry


def install(cfg):
    cfg = pruned(cfg)
    settings = read_settings()
    previous = settings.get("statusLine")
    if previous and not is_ours(previous):
        cfg["previous_statusline"] = previous
        with open(SETTINGS + ".bak-ccbar", "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2, ensure_ascii=False)
    write_json(CONF_PATH, cfg)
    settings["statusLine"] = statusline_entry(cfg)
    write_json(SETTINGS, settings)
    return cfg


def sync_if_installed(cfg):
    """After a save: carry refresh / padding over to settings.json when ccbar is installed."""
    try:
        settings = read_settings()
        if is_ours(settings.get("statusLine")) and settings["statusLine"] != statusline_entry(cfg):
            settings["statusLine"] = statusline_entry(cfg)
            write_json(SETTINGS, settings)
    except Exception:
        pass
