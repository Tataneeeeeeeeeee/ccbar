"""The commands: render, preview, install, uninstall, presets, save, load, delete, export, modules."""

import json
import os
import shutil
import sys
import time

from .alerts import check_alerts
from .completion import uninstall_powershell_completion
from .config import load_config, pruned, write_json
from .elements import MODULES
from .gallery import is_remote
from .i18n import _, set_time_locale
from .paths import CONF_DIR, CONF_PATH, LAST_COLUMNS, LAST_INPUT, PRESETS_DIR, SETTINGS, THEMES_DIR
from .presets import (apply_layout, autosave, check_preset_name, delete_preset, layout_commands, layout_of,
    list_presets, preset_path, preset_status, read_preset, write_preset)
from .project import effective_config, find_project, session_folder
from .render import load_last_input, render_text, sample_data
from .settings import install, is_ours, read_settings, sync_if_installed
from .share import confirm_commands, fetch_layout, store_download, without_commands
from .style import all_themes
from .usage import record_usage


def cmd_render():
    set_time_locale()
    stdin = getattr(sys.stdin, "buffer", None)  # Claude Code sends UTF-8, whatever the platform's encoding
    raw = stdin.read().decode("utf-8", "replace") if stdin else sys.stdin.read()
    try:
        data = json.loads(raw) if raw.strip() else {}
    except Exception:
        data = {}
    if data and not os.environ.get("CCBAR_DOCTOR"):  # keep the last real input so the editor can preview with it
        try:
            os.makedirs(CONF_DIR, exist_ok=True)
            tmp = f"{LAST_INPUT}.tmp{os.getpid()}"
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(raw)
            os.replace(tmp, LAST_INPUT)
            cols = os.environ.get("COLUMNS", "")
            if cols.isdigit() and cols != load_last_columns(raw=True):
                with open(LAST_COLUMNS, "w", encoding="utf-8") as f:
                    f.write(cols)
        except Exception:
            pass
    cfg = effective_config(session_folder(data))[0]
    if data and not os.environ.get("CCBAR_DOCTOR"):
        try:
            record_usage(data)
            check_alerts(data, cfg)
        except Exception:
            pass  # never break the status line
    sys.stdout.write(render_text(data, cfg, raw))


def load_last_columns(raw=False):
    """Terminal width Claude Code gave the last render (None if unknown)."""
    try:
        with open(LAST_COLUMNS, encoding="utf-8") as f:
            text = f.read().strip()
    except OSError:
        return None
    if raw:
        return text
    return int(text) if text.isdigit() else None


def theme_arg(args):
    """(--theme value or None, the other arguments)."""
    rest, theme, it = [], None, iter(args)
    for a in it:
        if a == "--theme":
            theme = next(it, "")
        elif a.startswith("--theme="):
            theme = a.split("=", 1)[1]
        else:
            rest.append(a)
    if theme is not None and theme not in all_themes():
        raise ValueError(_(f"no theme named '{theme}' (themes: {', '.join(all_themes())})",
                           f"aucun thème nommé « {theme} » (thèmes : {', '.join(all_themes())})"))
    return theme, rest


def preview_text(args, fetched=None):
    """What ccbar preview prints. fetched: a layout downloaded once (the watch does not download it again)."""
    theme, args = theme_arg(args)
    names = [a for a in args if not a.startswith("-")]
    notes = []
    if names and is_remote(names[0]):
        layout = fetched if fetched is not None else fetch_layout(names[0])[1]
        if layout_commands(layout):
            notes.append(_("(commands are not run in a preview)", "(les commandes ne sont pas lancées en aperçu)"))
        cfg = apply_layout(load_config(), without_commands(layout))
    else:
        cfg = apply_layout(load_config(), read_preset(names[0])) if names else None
    if cfg is None:
        cfg, project = effective_config(os.getcwd())
        if project:
            notes.append(_("(project config: ", "(config du projet : ") + project + ")")
    if theme is not None:
        cfg["theme"] = theme
    data, raw = (None, "") if ("-s" in args or "--sample" in args) else load_last_input()
    sample = data is None
    if sample:
        data = sample_data()
        raw = json.dumps(data)
    text = "".join(f"\033[2m{n}\033[0m\n" for n in notes) + render_text(data, cfg, raw, sample)
    if sample:
        text += "\033[2m" + _("(sample data)", "(données d'exemple)") + "\033[0m\n"
    return text


def watched_files():
    """The files a preview depends on: the config, the project's .ccbar.json, presets, themes, the last input."""
    paths = [CONF_PATH, LAST_INPUT, find_project(os.getcwd())]
    for folder in (PRESETS_DIR, THEMES_DIR):
        try:
            paths += [os.path.join(folder, f) for f in sorted(os.listdir(folder)) if f.endswith(".json")]
        except OSError:
            pass
    return [p for p in paths if p]


def watch_state():
    state = []
    for path in watched_files():
        try:
            st = os.stat(path)
            state.append((path, st.st_mtime_ns, st.st_size))
        except OSError:
            state.append((path, None, None))
    return state, tuple(shutil.get_terminal_size((100, 24)))


def watch_preview(args, out=None, sleep=time.sleep, interval=0.5):
    """ccbar preview --watch: draw the preview again whenever a file it reads changes, or the terminal's size.
    Ctrl-C stops it. A file saved half-way (a JSON error…) shows its error until it is fixed."""
    out = out or sys.stdout
    names = [a for a in args if not a.startswith("-")]
    fetched = fetch_layout(names[0])[1] if names and is_remote(names[0]) else None
    last = None
    out.write("\033[?25l")  # hide the cursor
    try:
        while True:
            state = watch_state()
            if state != last:
                last = state
                columns = state[1][0]
                os.environ["COLUMNS"] = str(columns)
                try:
                    body = preview_text(args, fetched)
                except Exception as e:  # keep watching: the next save may fix it
                    body = f"\033[31m✗ {e}\033[0m\n"
                stamp = time.strftime("%H:%M:%S")
                footer = _(f"watching · updated {stamp} · Ctrl-C to stop", f"surveillance · mis à jour à {stamp} · Ctrl-C pour arrêter")
                out.write("\033[H\033[2J" + body + f"\033[2m{footer}\033[0m\n")
                out.flush()
            sleep(interval)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\033[?25h")
        out.flush()


def cmd_preview(args):
    set_time_locale()
    if "--watch" in args or "-w" in args:
        return watch_preview([a for a in args if a not in ("--watch", "-w")])
    sys.stdout.write(preview_text(args))


def cmd_install():
    cfg = install(load_config())
    print("✓ " + _("ccbar installed in", "ccbar installé dans") + f" {SETTINGS}")
    if cfg.get("previous_statusline"):
        print("  " + _("previous status line saved (ccbar uninstall restores it)",
                       "ancienne status line sauvegardée (ccbar uninstall pour la restaurer)"))
    print("\033[2m  " + _("Tab completion in your shell: ccbar completion bash|zsh|fish|powershell (see docs/commands.md)",
                           "complétion avec Tab dans ton shell : ccbar completion bash|zsh|fish|powershell "
                           "(voir docs/commands.md)")
          + "\033[0m")


def cmd_uninstall():
    cfg = load_config()
    settings = read_settings()
    if not is_ours(settings.get("statusLine")):
        print(_("ccbar is not installed.", "ccbar n'est pas installé."))
    else:
        if cfg.get("previous_statusline"):
            settings["statusLine"] = cfg["previous_statusline"]
            print("✓ " + _("previous status line restored", "ancienne status line restaurée"))
        else:
            settings.pop("statusLine", None)
            print("✓ " + _("status line removed", "status line retirée"))
        write_json(SETTINGS, settings)
    try:  # the block `ccbar completion powershell --install` wrote, if any
        uninstall_powershell_completion(quiet=True)
    except ValueError as e:
        print(f"ccbar: {e}", file=sys.stderr)


def cmd_presets():
    current, modified = preset_status(load_config())
    for name, kind in list_presets():
        mark = ("◐" if modified else "●") if name == current else " "
        label = _("saved", "sauvé") if kind == "saved" else _("built-in", "fourni")
        print(f"  {mark} \033[1m{name:<20}\033[0m \033[2m{label}\033[0m")
    if modified:
        print("\033[2m  ◐ " + _("loaded, then modified", "chargé puis modifié") + "\033[0m")
    print("\033[2m  " + _(f"saved presets live in {PRESETS_DIR}", f"les presets sauvés sont dans {PRESETS_DIR}")
          + "\033[0m")


def cmd_save(args):
    if not args:
        raise ValueError(_("usage: ccbar save NAME", "usage : ccbar save NOM"))
    name = args[0]
    existed = os.path.exists(preset_path(check_preset_name(name)))
    cfg = load_config()
    write_preset(name, cfg)
    cfg["preset"] = name
    write_json(CONF_PATH, pruned(cfg))
    print("✓ " + (_("preset updated:", "preset mis à jour :") if existed else _("preset saved:", "preset sauvé :"))
          + f" {name}  \033[2m{preset_path(name)}\033[0m")


def cmd_load(args):
    refs = [a for a in args if not a.startswith("--")]
    if not refs:
        raise ValueError(_("usage: ccbar load NAME|FILE|URL", "usage : ccbar load NOM|FICHIER|URL"))
    ref = refs[0]
    if is_remote(ref):
        # a download becomes a saved preset, then loads like one
        name, layout = fetch_layout(ref)
        confirm_commands(layout_commands(layout), "--allow-commands" in args)
        store_download(name, layout, "--force" in args)
        print("✓ " + _("downloaded as preset", "téléchargé dans le preset") + f" {name}")
        ref = name
    layout = read_preset(ref)
    cfg = load_config()
    backup = autosave(cfg)
    name = None if (os.sep in ref or ref.endswith(".json")) else ref
    new = apply_layout(cfg, layout, name)
    write_json(CONF_PATH, pruned(new))
    sync_if_installed(new)
    print("✓ " + _("loaded", "chargé") + f" {ref}")
    if backup:
        print("  " + _("the previous layout was kept as preset 'autosave' (ccbar load autosave)",
                       "l'ancienne disposition est gardée dans le preset « autosave » (ccbar load autosave)"))


def cmd_delete(args):
    if not args:
        raise ValueError(_("usage: ccbar delete NAME", "usage : ccbar delete NOM"))
    delete_preset(args[0])
    print("✓ " + _("deleted", "supprimé") + f" {args[0]}")


def cmd_export(args):
    if not args:
        raise ValueError(_("usage: ccbar export FILE", "usage : ccbar export FICHIER"))
    path = os.path.abspath(os.path.expanduser(args[0]))
    write_json(path, layout_of(load_config()))
    print("✓ " + _("exported to", "exporté dans") + f" {path}")


def cmd_modules():
    for key, m in MODULES.items():
        print(f"  \033[1m{key:<13}\033[0m {m['name']:<16} \033[2m{m['desc']}\033[0m")
