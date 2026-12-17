"""ccbar doctor: why the status line does not show, or is slow."""

import json
import locale
import os
import re
import sys
import time

from . import __version__
from .commands import load_last_columns
from .config import load_config
from .elements import MODULES, parse_when
from .helpers import Ctx, _git_cache, _status_cache, text_width
from .i18n import _, _n
from .paths import CONF_PATH, HISTORY, HOME, LAST_COLUMNS, LAST_INPUT, SELF, SETTINGS, WINDOWS
from .plugins import load_plugin
from .presets import PRESET_NAME, item_name
from .project import effective_config, project_config
from .render import ansi_code, load_last_input, no_color, render_item, render_text, sample_data
from .settings import LAUNCHER, is_ours, managed_by, read_settings, same_file
from .style import COLOR_KEYS, THEMES, ZONES, ascii_mode, hex_rgb, read_theme, theme_path


def ago(seconds):
    seconds = max(0, int(seconds))
    if seconds < 90:
        return _("{seconds} s ago", seconds=seconds)
    if seconds < 5400:
        return _("{minutes} min ago", minutes=seconds // 60)
    if seconds < 172800:
        return _("{hours} h ago", hours=seconds // 3600)
    return _("{days} days ago", days=seconds // 86400)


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
SLOW_ELEMENT = 0.1  # and names an element that takes this long on its own (a whole render takes a few ms)


def slow_hint(item):
    """What to do about an element that slows the status line down."""
    kind = item.get("type")
    if kind == "cmd":
        if item.get("every"):
            return _("{command}: it takes long each time it runs; make it faster", command=item.get("command", ""))
        return _("{command}: it runs at each refresh; give it a delay (Run again after, every) or make it faster",
                 command=item.get("command", ""))
    if kind == "git_status":
        return _("git status is slow in this repository: git config core.untrackedCache true and "
                 "core.fsmonitor true speed it up, or show the branch alone")
    if kind == "branch":
        return _("git is slow in this repository")
    return ""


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
    import shlex
    import subprocess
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
        add("fail", _("{settings} is not valid JSON", settings=SETTINGS),
            _("Claude Code ignores it: fix it ({error})", error=e))
    entry = (settings or {}).get("statusLine")
    if settings is not None and not entry:
        add("fail", _("ccbar is not installed in Claude Code"),
            _("no statusLine in {settings}: run ccbar install", settings=SETTINGS))
    elif entry and not is_ours(entry):
        add("fail", _("Claude Code runs another status line"),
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
            add("fail", _("the status line command points at a missing file: {missing}", missing=missing[0]),
                _("run ccbar install again from the copy you use"))
        else:
            add("ok", _("installed in ") + SETTINGS, command)
            ours = (SELF, os.path.join(os.path.dirname(SELF), LAUNCHER))
            other = [w for w in scripts if w.endswith(".py") and not any(same_file(w, p) for p in ours)]
            if other:
                add("warn", _("Claude Code runs another copy of ccbar: {other}", other=other[0]),
                    _("this one is {file}; ccbar install makes Claude Code use it", file=SELF))
        if not managed_by() and any(same_file(w, SELF) for w in scripts):
            add("warn", _("Claude Code runs ccbar.py directly: Python compiles it at every render"),
                _("ccbar install makes each render about 70 ms faster"))
        if settings.get("disableAllHooks"):
            add("fail", _("disableAllHooks is on: Claude Code shows no custom status line"),
                _("remove it from {settings}", settings=SETTINGS))
        for path in project_settings_overrides(folder):
            add("warn", _("this project sets its own status line: {path}", path=path),
                _("it replaces yours here: remove its statusLine to see ccbar"))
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
                add("fail", _("the status line command fails (exit {code})", code=r.returncode),
                    (r.stderr or r.stdout).strip().splitlines()[-1] if (r.stderr or r.stdout).strip() else command)
            elif not lines:
                add("fail", _("the status line command prints nothing"),
                    _("check your layout: ccbar preview -s"))
            elif first.startswith("ccbar:"):
                add("fail", _("ccbar fails while rendering"), first)
            else:
                add("ok", _n("the command works: {n} line in {ms} ms", "the command works: {n} lines in {ms} ms",
                             len(lines), ms=format(took * 1000, ".0f")), first[:100])
                if took > 1:
                    add("warn", _("the status line is slow"),
                        _("Claude Code waits for it at each update: see the slow elements below"))
        except subprocess.TimeoutExpired:
            add("fail", _("the status line command takes more than 10 s"),
                _("a cmd element probably hangs"))
        except OSError as e:
            add("fail", _("the status line command cannot start"), str(e))

    # config
    if os.path.exists(CONF_PATH):
        try:
            with open(CONF_PATH, encoding="utf-8") as f:
                json.load(f)
        except (OSError, ValueError) as e:
            add("fail", _("{config} is not valid JSON: the default layout is shown", config=CONF_PATH), str(e))
    else:
        add("info", _("no config yet: the default layout is shown (ccbar opens the editor)"))
    cfg, project = effective_config(folder)
    if project:
        try:
            _cfg, commands, trusted = project_config(load_config(), project)
            add("info", _("project config: ") + project)
            if not trusted:
                add("warn", _("its commands are not trusted, so they are not run"),
                    _("ccbar project to read them, ccbar trust to allow them"))
        except (ValueError, OSError) as e:
            add("warn", _("{project} is ignored: {error}", project=project, error=e))
    unknown = sorted({it.get("type") for line in cfg["lines"] for z in ZONES for it in line[z]
                      if isinstance(it, dict) and it.get("type") not in MODULES})
    if unknown:
        add("warn", _("unknown elements are skipped: ") + ", ".join(map(str, unknown)),
            _("written by a newer ccbar? ccbar update"))
    theme = str(cfg.get("theme") or "none")
    if theme not in THEMES:
        if not PRESET_NAME.match(theme) or not os.path.exists(theme_path(theme)):
            add("warn", _("no theme named '{theme}': your terminal's colors are used", theme=theme),
                _("ccbar themes lists them"))
        elif read_theme(theme)[1]:
            add("warn", _("theme '{theme}': ", theme=theme) + "; ".join(read_theme(theme)[1]),
                theme_path(theme))
    for it in (it for line in cfg["lines"] for z in ZONES for it in line[z] if it.get("when")):
        try:
            parse_when(it["when"])
        except ValueError as e:
            add("warn", _("{element}: its condition '{condition}' is ignored",
                          element=item_name(it), condition=it["when"]), str(e))
    for it in (it for line in cfg["lines"] for z in ZONES for it in line[z] if it.get("type") == "py"):
        try:
            load_plugin(it.get("plugin"))
        except ValueError as e:
            add("warn", _("{element} '{plugin}': it shows nothing", element=item_name(it),
                          plugin=it.get("plugin") or ""), str(e))
    if not any(line[z] for line in cfg["lines"] for z in ZONES):
        add("fail", _("the layout is empty"), _("ccbar to add elements"))

    # the render time, with what Claude Code last sent: it waits for the status line at each refresh
    data, raw = load_last_input()
    sample = data is None
    whole, costs = render_costs(sample_data() if sample else data, cfg, raw, sample)
    ms = f"{whole * 1000:.0f} ms"
    with_what = _("with sample data (no call from Claude Code yet)") \
        if sample else _("with Claude Code's last input")
    heaviest = " · ".join(f"{item_name(it)} {took * 1000:.0f} ms" for took, it in costs[:3] if took >= 0.001)
    if whole > SLOW_RENDER:
        add("warn", _("the render takes {ms} {with_what}", ms=ms, with_what=with_what),
            _("Claude Code waits for it at each refresh; the heaviest: ")
            + heaviest)
    else:
        add("ok", _("render: {ms} {with_what}", ms=ms, with_what=with_what),
            _("the heaviest: ") + heaviest if heaviest else "")
    for took, it in costs:
        if took > SLOW_ELEMENT:
            add("warn", _("slow element: {element} ({ms} ms)", element=item_name(it), ms=format(took * 1000, ".0f")),
                slow_hint(it))

    # what Claude Code last sent
    try:
        when = os.path.getmtime(LAST_INPUT)
        last = load_last_input()[0] or {}
        cols = load_last_columns()
        extra = " · ".join(x for x in (f"Claude Code {last['version']}" if last.get("version") else "",
                                       _("{cols} columns", cols=cols) if cols else "") if x)
        add("ok", _("last call from Claude Code ") + ago(time.time() - when), extra)
    except OSError:
        add("warn", _("Claude Code has not run ccbar yet"),
            _("restart Claude Code: it reads the status line setting when it starts"))

    # terminal
    enc = (locale.getpreferredencoding(False) or "").lower().replace("-", "")
    if no_color():
        add("info", _("NO_COLOR is set: no colors (a background shows as reverse video)"),
            _("unset NO_COLOR to see them"))
    if ascii_mode(cfg):
        add("info", _("ASCII mode is on: no Unicode in the status line"),
            _("settings (g) or CCBAR_ASCII=0 to turn it off"))
    elif enc != "utf8":
        add("warn", _("the locale is not UTF-8 ({encoding}): bars and symbols may show as '?'", encoding=enc or "?"),
            _("export LANG=en_US.UTF-8, or turn on ASCII mode in the settings (g)"))
    colors = [it.get(k) for line in cfg["lines"] for z in ZONES for it in line[z] for k in COLOR_KEYS]
    if (cfg.get("theme", "none") != "none" or any(hex_rgb(c) for c in colors)) and \
            os.environ.get("COLORTERM", "").lower() not in ("truecolor", "24bit"):
        add("warn", _("hex colors or a theme are used, but this terminal does not say it shows 24-bit color"),
            _("if colors look wrong, use theme none and named colors"))
    return out


def median_time(run, n):
    times = []
    for _i in range(n):
        t0 = time.perf_counter()
        run()
        times.append(time.perf_counter() - t0)
    return sorted(times)[n // 2]


def time_report(folder=None, runs=5):
    """ccbar doctor --time: [(label, seconds, note)], the status line command Claude Code runs (median of `runs`),
    what it is made of, then each element of the layout, slowest first; [] when ccbar is not installed."""
    import subprocess
    folder = folder or os.getcwd()
    entry = (read_settings() or {}).get("statusLine")
    if not is_ours(entry):
        return []
    sample = sample_data()
    sample["workspace"]["current_dir"] = sample["cwd"] = folder
    raw = json.dumps(sample)
    env = dict(os.environ, COLUMNS="104", CCBAR_DOCTOR="1")
    where = os.path.dirname(SELF)

    def run(*args, **kw):
        subprocess.run(*args, capture_output=True, text=True, timeout=10, env=env, **kw)
    with kept_files(LAST_INPUT, LAST_COLUMNS, HISTORY):
        run(entry["command"], shell=True, input=raw)  # once first: compiled code, caches
        command = median_time(lambda: run(entry["command"], shell=True, input=raw), runs)
    start = median_time(lambda: run([sys.executable, "-c", "pass"]), runs)
    load = median_time(lambda: run([sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv[1]); import ccbar",
                                    where]), runs) - start
    cfg = effective_config(folder)[0]
    whole, costs = render_costs(sample, cfg, raw)
    out = [(_("the status line command"), command, _("median of {n} runs", n=runs)),
           ("  " + _("Python starts"), start, ""),
           ("  " + _("ccbar loads"), max(0.0, load), ""),
           ("  " + _("the render"), max(0.0, command - start - load), _("the rest: files, elements, git")),
           (_("the render, in this process"), whole, _("each element as in a new process"))]
    shown = [(took, it) for took, it in costs if took >= 0.0001]
    out += [("  " + item_name(it), took, slow_hint(it) if took > SLOW_ELEMENT else "") for took, it in shown]
    rest = [took for took, _it in costs if took < 0.0001]
    if rest:  # under 0.1 ms each: together
        out.append(("  " + _n("{n} other element", "{n} other elements", len(rest)), sum(rest), ""))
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
    if "--time" in args:
        report = time_report()
        print()
        if not report:
            print(_("ccbar is not installed in Claude Code"))
        width = max(text_width(label) for label, _t, _n in report) if report else 0
        for label, took, note in report:
            print(f"{label}{' ' * (width - text_width(label))}  {took * 1000:6.1f} ms"
                  + (f"  \033[2m{note}\033[0m" if note else ""))
    print()
    if fails:
        print(_("{fails} problem(s) to fix", fails=fails))
        sys.exit(1)
    print(_("everything looks fine") + (_(" ({warns} warning(s))", warns=warns) if warns else ""))
