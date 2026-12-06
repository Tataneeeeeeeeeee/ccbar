"""ccbar doctor: why the status line does not show, or is slow."""

import json
import locale
import os
import re
import shlex
import subprocess
import sys
import time

from . import __version__
from .commands import load_last_columns
from .config import load_config
from .elements import MODULES, parse_when
from .helpers import Ctx, _git_cache, _status_cache
from .i18n import _
from .paths import CONF_PATH, HISTORY, HOME, LAST_COLUMNS, LAST_INPUT, SELF, SETTINGS, WINDOWS
from .presets import PRESET_NAME, item_name
from .project import effective_config, project_config
from .render import ansi_code, load_last_input, no_color, render_item, render_text, sample_data
from .settings import LAUNCHER, is_ours, managed_by, read_settings, same_file
from .style import COLOR_KEYS, THEMES, ZONES, ascii_mode, hex_rgb, read_theme, theme_path


def ago(seconds):
    seconds = max(0, int(seconds))
    if seconds < 90:
        return _(f"{seconds} s ago", f"il y a {seconds} s")
    if seconds < 5400:
        return _(f"{seconds // 60} min ago", f"il y a {seconds // 60} min")
    if seconds < 172800:
        return _(f"{seconds // 3600} h ago", f"il y a {seconds // 3600} h")
    return _(f"{seconds // 86400} days ago", f"il y a {seconds // 86400} jours")


class kept_files:
    """Put files back as they were (content and dates) after running something that may write them."""

    def __init__(self, *paths):
        self.paths = paths

    def __enter__(self):
        self.saved = {}
        for path in self.paths:
            try:
                with open(path, "rb") as f:
                    self.saved[path] = (f.read(), os.stat(path))
            except OSError:
                self.saved[path] = None

    def __exit__(self, *exc):
        for path, kept in self.saved.items():
            try:
                if kept is None:
                    if os.path.exists(path):
                        os.remove(path)
                    continue
                with open(path, "wb") as f:
                    f.write(kept[0])
                os.utime(path, ns=(kept[1].st_atime_ns, kept[1].st_mtime_ns))
            except OSError:
                pass


def project_settings_overrides(folder):
    """Claude Code settings files of a project (folder or its parents) that set their own statusLine."""
    out, d = [], os.path.abspath(folder)
    home = os.path.realpath(HOME)
    while True:
        for name in ("settings.json", "settings.local.json"):
            path = os.path.join(d, ".claude", name)
            if os.path.realpath(path) == os.path.realpath(SETTINGS):
                continue
            try:
                with open(path, encoding="utf-8") as f:
                    if "statusLine" in json.load(f):
                        out.append(path)
            except (OSError, ValueError, TypeError):
                pass
        parent = os.path.dirname(d)
        if parent == d or os.path.realpath(d) == home:
            return out
        d = parent


SLOW_RENDER = 0.5  # seconds: past this the doctor says the render is slow
SLOW_ELEMENT = 0.3  # and names an element that takes this long on its own


def render_costs(data, cfg, raw="", sample=False):
    """(seconds for the whole render, [(seconds, item)] slowest first). Each is timed from cold caches, as in
    the fresh process Claude Code starts at each refresh; an element's time includes what it reads or runs."""
    def cold():
        _git_cache.clear()
        _status_cache.clear()
    cold()
    t0 = time.perf_counter()
    try:
        render_text(data, cfg, raw, sample)
    except Exception:
        pass  # the doctor reports a failing render elsewhere
    whole = time.perf_counter() - t0
    costs = []
    for line in cfg["lines"]:
        for z in ZONES:
            for it in line[z]:
                cold()
                t0 = time.perf_counter()
                try:
                    render_item(Ctx(data, cfg, raw, sample), it, None)
                except Exception:
                    pass
                costs.append((time.perf_counter() - t0, it))
    cold()
    costs.sort(key=lambda c: -c[0])
    return whole, costs


def doctor_checks(folder=None):
    """[(level, title, hint)] with level in ok / warn / fail / info."""
    folder = folder or os.getcwd()
    out = []

    def add(level, title, hint=""):
        out.append((level, title, hint))

    add("info", f"ccbar {__version__} · {SELF}", f"Python {sys.version.split()[0]} · {sys.executable}")

    # Claude Code settings
    try:
        settings = read_settings()
    except (OSError, ValueError) as e:
        settings = None
        add("fail", _(f"{SETTINGS} is not valid JSON", f"{SETTINGS} n'est pas du JSON valide"),
            _(f"Claude Code ignores it: fix it ({e})", f"Claude Code l'ignore : corrige-le ({e})"))
    entry = (settings or {}).get("statusLine")
    if settings is not None and not entry:
        add("fail", _("ccbar is not installed in Claude Code", "ccbar n'est pas installé dans Claude Code"),
            _(f"no statusLine in {SETTINGS}: run ccbar install", f"pas de statusLine dans {SETTINGS} : lance ccbar install"))
    elif entry and not is_ours(entry):
        add("fail", _("Claude Code runs another status line", "Claude Code lance une autre status line"),
            f"{entry.get('command') if isinstance(entry, dict) else entry}  →  ccbar install")
    elif entry:
        command = str(entry.get("command", ""))
        try:
            # Windows paths: backslashes are separators there, not escapes
            words = shlex.split(command.replace("\\", "/") if WINDOWS else command)
        except ValueError:
            words = command.split()
        scripts = [w for w in words if w.endswith(".py") or os.path.basename(w) in ("ccbar", "ccbar.exe")]
        missing = [w for w in scripts if not os.path.exists(os.path.expanduser(w))]
        if missing:
            add("fail", _(f"the status line command points at a missing file: {missing[0]}",
                          f"la commande de la status line vise un fichier absent : {missing[0]}"),
                _("run ccbar install again from the copy you use", "relance ccbar install depuis la copie que tu utilises"))
        else:
            add("ok", _("installed in ", "installé dans ") + SETTINGS, command)
            ours = (SELF, os.path.join(os.path.dirname(SELF), LAUNCHER))
            other = [w for w in scripts if w.endswith(".py") and not any(same_file(w, p) for p in ours)]
            if other:
                add("warn", _(f"Claude Code runs another copy of ccbar: {other[0]}",
                              f"Claude Code lance une autre copie de ccbar : {other[0]}"),
                    _(f"this one is {SELF}; ccbar install makes Claude Code use it",
                      f"celle-ci est {SELF} ; ccbar install la fait utiliser par Claude Code"))
        if not managed_by() and any(same_file(w, SELF) for w in scripts):
            add("warn", _("Claude Code runs ccbar.py directly: Python compiles it at every render",
                          "Claude Code lance ccbar.py directement : Python le compile à chaque rendu"),
                _("ccbar install makes each render about 70 ms faster", "ccbar install rend chaque rendu environ 70 ms plus rapide"))
        if settings.get("disableAllHooks"):
            add("fail", _("disableAllHooks is on: Claude Code shows no custom status line",
                          "disableAllHooks est activé : Claude Code n'affiche aucune status line perso"),
                _(f"remove it from {SETTINGS}", f"retire-le de {SETTINGS}"))
        for path in project_settings_overrides(folder):
            add("warn", _(f"this project sets its own status line: {path}", f"ce projet définit sa propre status line : {path}"),
                _("it replaces yours here: remove its statusLine to see ccbar", "elle remplace la tienne ici : retire son statusLine pour voir ccbar"))
        # the exact command, as Claude Code runs it
        sample = sample_data()
        sample["workspace"]["current_dir"] = sample["cwd"] = folder
        try:
            with kept_files(LAST_INPUT, LAST_COLUMNS, HISTORY):  # Claude Code's last input is not ours to replace
                t0 = time.time()
                r = subprocess.run(command, shell=True, input=json.dumps(sample), capture_output=True, text=True,
                                   timeout=10, env=dict(os.environ, COLUMNS="104", CCBAR_DOCTOR="1"))
                took = time.time() - t0
            lines = [ln for ln in r.stdout.splitlines() if ln.strip()]
            first = re.sub(r"\x1b\[[0-9;]*m|\x1b\]8;;[^\x07]*\x07", "", lines[0]).strip() if lines else ""
            if r.returncode != 0:
                add("fail", _(f"the status line command fails (exit {r.returncode})", f"la commande de la status line échoue (code {r.returncode})"),
                    (r.stderr or r.stdout).strip().splitlines()[-1] if (r.stderr or r.stdout).strip() else command)
            elif not lines:
                add("fail", _("the status line command prints nothing", "la commande de la status line n'affiche rien"),
                    _("check your layout: ccbar preview -s", "vérifie ta disposition : ccbar preview -s"))
            elif first.startswith("ccbar:"):
                add("fail", _("ccbar fails while rendering", "ccbar échoue pendant le rendu"), first)
            else:
                add("ok", _(f"the command works: {len(lines)} lines in {took * 1000:.0f} ms",
                            f"la commande marche : {len(lines)} lignes en {took * 1000:.0f} ms"), first[:100])
                if took > 1:
                    add("warn", _("the status line is slow", "la status line est lente"),
                        _("Claude Code waits for it at each update: see the slow elements below",
                          "Claude Code l'attend à chaque mise à jour : vois les éléments lents plus bas"))
        except subprocess.TimeoutExpired:
            add("fail", _("the status line command takes more than 10 s", "la commande de la status line prend plus de 10 s"),
                _("a cmd element probably hangs", "un élément cmd bloque sans doute"))
        except OSError as e:
            add("fail", _("the status line command cannot start", "la commande de la status line ne démarre pas"), str(e))

    # config
    if os.path.exists(CONF_PATH):
        try:
            with open(CONF_PATH, encoding="utf-8") as f:
                json.load(f)
        except (OSError, ValueError) as e:
            add("fail", _(f"{CONF_PATH} is not valid JSON: the default layout is shown",
                          f"{CONF_PATH} n'est pas du JSON valide : la disposition par défaut s'affiche"), str(e))
    else:
        add("info", _("no config yet: the default layout is shown (ccbar opens the editor)",
                      "pas encore de config : la disposition par défaut s'affiche (ccbar ouvre l'éditeur)"))
    cfg, project = effective_config(folder)
    if project:
        try:
            _cfg, commands, trusted = project_config(load_config(), project)
            add("info", _("project config: ", "config du projet : ") + project)
            if not trusted:
                add("warn", _("its commands are not trusted, so they are not run", "ses commandes ne sont pas approuvées, donc pas lancées"),
                    _("ccbar project to read them, ccbar trust to allow them", "ccbar project pour les lire, ccbar trust pour les autoriser"))
        except (ValueError, OSError) as e:
            add("warn", _(f"{project} is ignored: {e}", f"{project} est ignoré : {e}"))
    unknown = sorted({it.get("type") for line in cfg["lines"] for z in ZONES for it in line[z]
                      if isinstance(it, dict) and it.get("type") not in MODULES})
    if unknown:
        add("warn", _("unknown elements are skipped: ", "éléments inconnus ignorés : ") + ", ".join(map(str, unknown)),
            _("written by a newer ccbar? ccbar update", "écrits par un ccbar plus récent ? ccbar update"))
    theme = str(cfg.get("theme") or "none")
    if theme not in THEMES:
        if not PRESET_NAME.match(theme) or not os.path.exists(theme_path(theme)):
            add("warn", _(f"no theme named '{theme}': your terminal's colors are used",
                          f"aucun thème nommé « {theme} » : les couleurs du terminal sont utilisées"),
                _("ccbar themes lists them", "ccbar themes les liste"))
        elif read_theme(theme)[1]:
            add("warn", _(f"theme '{theme}': ", f"thème « {theme} » : ") + "; ".join(read_theme(theme)[1]),
                theme_path(theme))
    for it in (it for line in cfg["lines"] for z in ZONES for it in line[z] if it.get("when")):
        try:
            parse_when(it["when"])
        except ValueError as e:
            add("warn", _(f"{item_name(it)}: its condition '{it['when']}' is ignored",
                          f"{item_name(it)} : sa condition « {it['when']} » est ignorée"), str(e))
    if not any(line[z] for line in cfg["lines"] for z in ZONES):
        add("fail", _("the layout is empty", "la disposition est vide"), _("ccbar to add elements", "ccbar pour ajouter des éléments"))

    # the render time, with what Claude Code last sent: it waits for the status line at each refresh
    data, raw = load_last_input()
    sample = data is None
    whole, costs = render_costs(sample_data() if sample else data, cfg, raw, sample)
    ms = f"{whole * 1000:.0f} ms"
    with_what = _("with sample data (no call from Claude Code yet)", "avec les données d'exemple (pas encore d'appel de Claude Code)") \
        if sample else _("with Claude Code's last input", "avec la dernière entrée de Claude Code")
    heaviest = " · ".join(f"{item_name(it)} {took * 1000:.0f} ms" for took, it in costs[:3] if took >= 0.001)
    if whole > SLOW_RENDER:
        add("warn", _(f"the render takes {ms} {with_what}", f"le rendu prend {ms} {with_what}"),
            _("Claude Code waits for it at each refresh; the heaviest: ", "Claude Code l'attend à chaque rafraîchissement ; les plus lourds : ")
            + heaviest)
    else:
        add("ok", _(f"render: {ms} {with_what}", f"rendu : {ms} {with_what}"),
            _("the heaviest: ", "les plus lourds : ") + heaviest if heaviest else "")
    for took, it in costs:
        if took > SLOW_ELEMENT:
            add("warn", _(f"slow element: {item_name(it)} ({took * 1000:.0f} ms)",
                          f"élément lent : {item_name(it)} ({took * 1000:.0f} ms)"),
                it.get("command", "") if it.get("type") == "cmd" else "")

    # what Claude Code last sent
    try:
        when = os.path.getmtime(LAST_INPUT)
        last = load_last_input()[0] or {}
        cols = load_last_columns()
        extra = " · ".join(x for x in (f"Claude Code {last['version']}" if last.get("version") else "",
                                       _(f"{cols} columns", f"{cols} colonnes") if cols else "") if x)
        add("ok", _("last call from Claude Code ", "dernier appel de Claude Code ") + ago(time.time() - when), extra)
    except OSError:
        add("warn", _("Claude Code has not run ccbar yet", "Claude Code n'a pas encore lancé ccbar"),
            _("restart Claude Code: it reads the status line setting when it starts",
              "redémarre Claude Code : il lit le réglage de la status line au démarrage"))

    # terminal
    enc = (locale.getpreferredencoding(False) or "").lower().replace("-", "")
    if no_color():
        add("info", _("NO_COLOR is set: no colors (a background shows as reverse video)",
                      "NO_COLOR est défini : pas de couleurs (un fond s'affiche en vidéo inverse)"),
            _("unset NO_COLOR to see them", "retire NO_COLOR pour les voir"))
    if ascii_mode(cfg):
        add("info", _("ASCII mode is on: no Unicode in the status line", "mode ASCII activé : pas d'Unicode dans la status line"),
            _("settings (g) or CCBAR_ASCII=0 to turn it off", "réglages (g) ou CCBAR_ASCII=0 pour l'enlever"))
    elif enc != "utf8":
        add("warn", _(f"the locale is not UTF-8 ({enc or '?'}): bars and symbols may show as '?'",
                      f"la locale n'est pas en UTF-8 ({enc or '?'}) : barres et symboles peuvent s'afficher en « ? »"),
            _("export LANG=en_US.UTF-8, or turn on ASCII mode in the settings (g)",
              "export LANG=fr_FR.UTF-8, ou active le mode ASCII dans les réglages (g)"))
    colors = [it.get(k) for line in cfg["lines"] for z in ZONES for it in line[z] for k in COLOR_KEYS]
    if (cfg.get("theme", "none") != "none" or any(hex_rgb(c) for c in colors)) and \
            os.environ.get("COLORTERM", "").lower() not in ("truecolor", "24bit"):
        add("warn", _("hex colors or a theme are used, but this terminal does not say it shows 24-bit color",
                      "des couleurs hex ou un thème sont utilisés, mais ce terminal n'annonce pas les couleurs 24 bits"),
            _("if colors look wrong, use theme none and named colors", "si les couleurs sont fausses, prends le thème none et des couleurs nommées"))
    return out


def cmd_doctor(args):
    checks = doctor_checks()
    marks = {"ok": ("✓", "green"), "warn": ("⚠", "yellow"), "fail": ("✗", "red"), "info": ("·", None)}
    for level, title, hint in checks:
        mark, color = marks[level]
        print(f"{ansi_code(color, 30)}{mark}\033[0m {title}")
        if hint:
            print(f"  \033[2m{hint}\033[0m")
    fails = sum(1 for c in checks if c[0] == "fail")
    warns = sum(1 for c in checks if c[0] == "warn")
    print()
    if fails:
        print(_(f"{fails} problem(s) to fix", f"{fails} problème(s) à corriger"))
        sys.exit(1)
    print(_("everything looks fine", "tout a l'air bon") + (_(f" ({warns} warning(s))", f" ({warns} avertissement(s))") if warns else ""))
