"""ccbar watch: a dashboard that fills the terminal and follows your sessions, for a second screen.

Its sections are layouts like any other, drawn by the elements (the quotas with their forecasts, what you spent,
what Claude is doing, the machine), with your theme, thresholds, budgets and ASCII mode; under them, the cost of
the last days as ccbar stats draws it. The data is the last input Claude Code sent, so it follows the session that
refreshed last; it is drawn again every few seconds, and at once when Claude Code sends something new."""

import json
import os
import sys
import time

from .config import load_config
from .helpers import fit, text_width
from .i18n import _, _n, set_time_locale
from .paths import HISTORY, LAST_INPUT
from .project import effective_config, session_folder
from .render import load_last_input, render_text, sample_data
from .stats import stats_data, stats_lines
from .style import ascii_mode, ascii_text
from .usage import read_history


WATCH_INTERVAL = 5.0  # seconds between two drawings, unless Claude Code sends something sooner
ACTIVE = 600  # seconds: a session seen this recently counts as active


def section(title):
    return {"left": [{"type": "rule", "title": title, "color": "gray", "title_color": "default"}],
            "center": [], "right": []}


def row(*items):
    return {"left": list(items), "center": [], "right": []}


def dashboard_lines():
    """The sections of the dashboard, as a layout's lines."""
    names = {"quota_5h": "5h", "quota_7d": _("7d"), "context": _("context"), "spend": _("spend")}
    pad = max(text_width(n) for n in names.values()) + 1  # the bars start in the same column, in any language
    bar = {"width": 24, "bar": "blocks"}

    def gauge(kind, **more):
        return row(dict(bar, type=kind, label=names[kind] + " " * (pad - text_width(names[kind]) - 1), **more))
    return [
        section(_("Limits")),
        gauge("quota_5h", forecast=True, pace="sooner"),
        gauge("quota_7d", forecast=True, pace="sooner"),
        gauge("context", forecast=True),
        gauge("spend", amount=True),
        section(_("Spent")),
        row({"type": "spent", "period": "today", "width": 0, "forecast": True},
            {"type": "spent", "period": "week", "width": 0, "forecast": True},
            {"type": "spent", "period": "month", "width": 0}),
        section(_("Claude at work")),
        row({"type": "model"}, {"type": "effort", "join": "space"}, {"type": "dir"}, {"type": "branch"},
            {"type": "cost"}, {"type": "burn"}, {"type": "duration"}),
        row({"type": "tasks"}, {"type": "activity", "calls": True}, {"type": "subagents"},
            {"type": "compacts", "since": True}),
        section(_("This machine")),
        row({"type": "battery"}, {"type": "cpu"}, {"type": "memory"}, {"type": "clock", "format": "%H:%M:%S"}),
    ]


def active_sessions(h, now):
    sessions = h.get("sessions") if isinstance(h.get("sessions"), dict) else {}
    return sum(1 for s in sessions.values()
               if isinstance(s, dict) and isinstance(s.get("seen"), (int, float)) and now - s["seen"] < ACTIVE)


def watch_screen(columns, rows, sample=False, now=None, interval=WATCH_INTERVAL):
    """The dashboard, as the lines of a screen of `columns` × `rows`."""
    now = time.time() if now is None else now
    if sample:
        data = sample_data()
        raw = json.dumps(data)
    else:
        data, raw = load_last_input()
        if not isinstance(data, dict):
            data, raw = {}, ""
    base = load_config()
    mine = effective_config(session_folder(data))[0] if data else base
    width = max(20, columns - 2)
    head = "✻ ccbar watch · " + time.strftime("%H:%M:%S", time.localtime(now)) + " · " + \
        _("every {n} s · Ctrl-C to stop", n=f"{interval:g}")
    if sample:
        head += " · " + _("sample data")
    out = [" " + "\033[1m" + fit(head, columns - 2) + "\033[0m", ""]
    if not data:
        out.append(" \033[2m" + _("Claude Code has not shown ccbar yet: the dashboard fills in from its next "
                                  "refresh (ccbar install, then start a session).") + "\033[0m")
        out.append("")
    status = render_text(data, dict(mine, width=width), raw, sample).rstrip("\n")
    if status.strip():
        out += [" " + line for line in status.split("\n")] + [""]
    dash = dict(base, lines=dashboard_lines(), width=width)
    out += [" " + line for line in render_text(data, dash, raw, sample).rstrip("\n").split("\n")]
    h = read_history()
    n = 2 if sample else active_sessions(h, now)
    out += ["", " \033[2m" + _n("{n} session active in the last 10 minutes",
                                 "{n} sessions active in the last 10 minutes", n) + "\033[0m"]
    days = stats_data(h, now, days=7)
    if days["total"]["cost"] > 0:  # the cost of each day, as ccbar stats draws it, without its title and summary
        report = stats_lines(days, ascii=ascii_mode(base), columns=columns - 1,
                             warn=float(base.get("warn") or 50), crit=float(base.get("crit") or 80))
        out += [""] + report[2:report.index("", 2)]
    if ascii_mode(base):
        out = [ascii_text(line) for line in out]
    return out[:rows - 1]


def watch_options(args):
    opts = {"interval": WATCH_INTERVAL, "sample": False, "once": False}
    it = iter(args)
    for a in it:
        if a in ("-s", "--sample"):
            opts["sample"] = True
        elif a == "--once":
            opts["once"] = True
        elif a == "--interval" or a.startswith("--interval="):
            value = a.split("=", 1)[1] if "=" in a else next(it, "")
            try:
                opts["interval"] = float(value)
            except ValueError:
                opts["interval"] = -1.0
            if not 0.5 <= opts["interval"] <= 3600:  # nan too
                raise ValueError(_("--interval takes a number of seconds, from 0.5"))
        else:
            raise ValueError(_("usage: ccbar watch [--interval SECONDS] [--sample] [--once]"))
    return opts


def input_stamp():
    """What tells that Claude Code sent something new: the last input's and the history's dates."""
    out = []
    for path in (LAST_INPUT, HISTORY):
        try:
            out.append(os.stat(path).st_mtime_ns)
        except OSError:
            out.append(None)
    return out


def run_watch(opts, out=None, sleep=time.sleep, clock=time.monotonic, tty=None):
    """In a terminal: the dashboard on the terminal's other screen, drawn again every interval and when Claude
    Code sends something; Ctrl-C gives the screen back. Elsewhere (a pipe), or with --once: drawn once."""
    import shutil
    out = out or sys.stdout
    tty = out.isatty() if tty is None else tty
    if not tty or opts["once"]:
        size = shutil.get_terminal_size((100, 40))
        out.write("\n".join(watch_screen(size.columns, 1000, opts["sample"], interval=opts["interval"])) + "\n")
        return
    out.write("\033[?1049h\033[?25l")
    out.flush()
    try:
        drawn, seen, size = None, None, None
        while True:
            now_size = tuple(shutil.get_terminal_size((100, 40)))
            stamp = input_stamp()
            if drawn is None or clock() - drawn >= opts["interval"] or stamp != seen or now_size != size:
                seen, size, drawn = stamp, now_size, clock()
                lines = watch_screen(size[0], size[1], opts["sample"], interval=opts["interval"])
                lines = [line if text_width(line) <= size[0] or "\033" in line else fit(line, size[0])
                         for line in lines]
                out.write("\033[H\033[2J" + "\n".join(lines))
                out.flush()
            sleep(min(0.5, opts["interval"]))
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\033[?25h\033[?1049l")
        out.flush()


def cmd_watch(args):
    opts = watch_options(args)
    set_time_locale()
    try:
        run_watch(opts)
    except BrokenPipeError:  # ccbar watch | head
        try:
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        except (OSError, ValueError, AttributeError):
            pass
