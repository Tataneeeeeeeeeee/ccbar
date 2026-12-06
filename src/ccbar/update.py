"""ccbar update, and the check for a new version."""

import json
import os
import re
import shlex
import subprocess
import sys
import time

from . import __version__
from .config import load_config, write_json
from .gallery import fetch_source, http_get
from .i18n import _
from .paths import REPO, SELF, UPDATE_CHECK, WINDOWS
from .settings import UPGRADE, is_ours, launcher, managed_by, read_settings, same_file, sync_if_installed


def parse_version(v):
    return tuple(int(x) for x in re.findall(r"\d+", v.split("-")[0])[:3])


def is_git_checkout(path):
    return os.path.exists(os.path.join(os.path.dirname(path), ".git"))


DAY = 86400


def latest_release(timeout=10):
    """The version of ccbar's latest release, from GitHub."""
    data = json.loads(http_get(f"https://api.github.com/repos/{REPO}/releases/latest", limit=500_000, timeout=timeout))
    version = str(data.get("tag_name") or "").lstrip("v") if isinstance(data, dict) else ""
    if not re.fullmatch(r"\d+\.\d+(\.\d+)?", version):
        raise ValueError(_("no version in the latest release", "pas de version dans la dernière release"))
    return version


def update_available(now):
    """The newer version the last check found, or None. When that check is a day old (or never ran), another
    runs in the background: a render never waits for the network. A failed check waits a day too."""
    try:
        with open(UPDATE_CHECK, encoding="utf-8") as f:
            state = json.load(f)
        if not isinstance(state, dict):
            state = {}
    except (OSError, ValueError):
        state = {}
    checked = state.get("checked")
    if not isinstance(checked, (int, float)) or not 0 <= now - checked < DAY:
        try:
            write_json(UPDATE_CHECK, dict(state, checked=now))  # first, so that the next renders do not start one
            check_in_background()
        except OSError:
            pass
    latest = state.get("latest")
    if isinstance(latest, str) and parse_version(latest) > parse_version(__version__):
        return latest
    return None


def check_in_background():
    kw = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if WINDOWS:
        kw["creationflags"] = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    else:
        kw["start_new_session"] = True
    subprocess.Popen([sys.executable, SELF, "check-update"], **kw)


def cmd_check_update(_args):
    """The update element's check: writes what it found for the next renders."""
    try:
        latest = latest_release()
    except ValueError:
        return
    write_json(UPDATE_CHECK, {"checked": time.time(), "latest": latest})


def cmd_update(args):
    check, force, ref = "--check" in args, "--force" in args, None
    for i, a in enumerate(args):
        if a.startswith("--ref="):
            ref = a.split("=", 1)[1]
        elif a == "--ref" and i + 1 < len(args):
            ref = args[i + 1]
    manager = managed_by()
    if manager and not force:
        raise ValueError(_(f"this ccbar was installed with {manager}: update it with {UPGRADE[manager]}",
                           f"ce ccbar a été installé avec {manager} : mets-le à jour avec {UPGRADE[manager]}"))
    if is_git_checkout(SELF) and not force:
        raise ValueError(_(f"{os.path.dirname(SELF)} is a git checkout: update it with git pull",
                           f"{os.path.dirname(SELF)} est un dépôt git : mets-le à jour avec git pull"))
    src = fetch_source(ref or "main")
    m = re.search(r'^__version__ = "([^"]+)"', src, re.M)
    if not m:
        raise ValueError(_("the downloaded file is not ccbar", "le fichier téléchargé n'est pas ccbar"))
    try:
        compile(src, "ccbar.py", "exec")
    except SyntaxError as e:
        raise ValueError(_(f"the downloaded file does not compile: {e}", f"le fichier téléchargé ne compile pas : {e}"))
    new, old = m.group(1), __version__
    newer = parse_version(new) > parse_version(old)
    if not force and (new == old or (not ref and not newer)):
        print("✓ " + _(f"ccbar {old} is up to date", f"ccbar {old} est à jour"))
        return
    if check:
        print(_(f"update available: {old} → {new}   (ccbar update)", f"mise à jour disponible : {old} → {new}   (ccbar update)"))
        return
    tmp = f"{SELF}.download"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(src)
        os.chmod(tmp, os.stat(SELF).st_mode)
        os.replace(tmp, SELF)
    except OSError as e:
        raise ValueError(_(f"cannot write {SELF}: {e}", f"impossible d'écrire {SELF} : {e}"))
    print("✓ " + _(f"ccbar {old} → {new}", f"ccbar {old} → {new}"))
    for version, lines in news_of_new_copy(old):
        print("  " + _(f"What's new in {version}:", f"Nouveautés de la {version} :"))
        for line in lines:
            print("    • " + line)
    print("  " + _("Run ccbar to see what's new", "Lance ccbar pour voir les nouveautés") + f" · https://github.com/{REPO}/releases")
    refresh_command()


def news_of_new_copy(old):
    """[(version, [lines])] that the copy just installed tells about the versions after `old`, in your language: it
    knows them, this one does not. Nothing when it cannot (an older copy, one without the command)."""
    try:
        out = subprocess.run([sys.executable, SELF, "whats-new", old, "--json"], capture_output=True, timeout=30,
                             stdin=subprocess.DEVNULL)
        news = json.loads(out.stdout.decode("utf-8")) if out.returncode == 0 else []
        return [(str(v), [_(str(en), str(fr)) for en, fr in lines]) for v, lines in news[:10]]
    except Exception:  # not JSON, not that shape, did not run: no news then
        return []


def move_to_launcher():
    """An install from before the launcher: Claude Code runs this ccbar.py itself, which Python compiles at every
    render. Point its command at the launcher, once. The copy that ran `ccbar update` was the old one, which could
    not do it. Package installs and commands that run some other script are left alone."""
    try:
        line = read_settings().get("statusLine")
        if managed_by() or not is_ours(line):
            return
        command = line["command"]
        words = shlex.split(command.replace("\\", "/") if WINDOWS else command)
        if any(w.endswith(".py") and same_file(w, SELF) for w in words) and launcher():
            sync_if_installed(load_config())
    except Exception:
        pass


def refresh_command():
    """After an update, the new copy writes Claude Code's command: it may run differently (a launcher…)."""
    try:
        if is_ours(read_settings().get("statusLine")):
            code = "import sys; sys.path.insert(0, sys.argv[1]); import ccbar; ccbar.sync_if_installed(ccbar.load_config())"
            subprocess.run([sys.executable, "-c", code, os.path.dirname(SELF)], capture_output=True, timeout=30)
    except Exception:
        pass
