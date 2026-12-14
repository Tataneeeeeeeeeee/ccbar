"""ccbar stats: the last days of the usage history in a terminal: cost per day, quota peaks, busiest hours."""

import datetime
import json
import re
import sys
import time

from .config import load_config
from .elements import level_color
from .helpers import text_width
from .i18n import _, _n, fmt_date, lowercase, set_time_locale
from .render import SGR
from .style import ascii_mode, ascii_text
from .usage import STATS_KEEP, _count, cost_of, fmt_minutes, read_history, stats_of


# The cost of each day comes from the history's days (kept 400 days, since ccbar 2.0); the rest (quota peaks,
# 5-hour limits reached, sessions, active minutes per hour) from its stats part, which record_usage() fills as it
# notes the spending (note_stats()), kept STATS_KEEP days.

STATS_DAYS = 7  # the days ccbar stats shows without --days
EIGHTHS = "▏▎▍▌▋▊▉█"  # a bar's last cell, by eighths
HEAT = "·░▒▓█"  # an hour's share of the busiest one: none, then by quarters
HEAT_ASCII = ".-=+#"
STATS_SGR = {"bold": "1", "dim": "2", "red": "31", "green": "32", "yellow": "33"}


def _peak(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1000 else None


def _same_window(a, b):
    return abs(a - b) < 3600  # the reset of one 5-hour window, as two renders saw it


def is_day(key):
    try:
        return datetime.date.fromisoformat(key).isoformat() == key
    except (TypeError, ValueError):
        return False


def stats_data(h, now, days=STATS_DAYS):
    """What ccbar stats shows (and --json prints) for the last `days` days to `now`, the oldest first."""
    today = datetime.date.fromtimestamp(now)
    dates = [today - datetime.timedelta(days=k) for k in range(days - 1, -1, -1)]
    recorded = stats_of(h)["days"]
    rows, hours, windows = [], [0] * 24, []
    for d in dates:
        key = d.isoformat()
        rec = recorded.get(key) if isinstance(recorded.get(key), dict) else {}
        per_hour = [0] * 24
        if isinstance(rec.get("hours"), dict):
            for hour, minutes in rec["hours"].items():
                if str(hour).isdigit() and int(hour) < 24:
                    per_hour[int(hour)] += _count(minutes)
        hits = [w for w in rec.get("hits") if isinstance(w, int)] if isinstance(rec.get("hits"), list) else []
        windows += [w for w in hits if not any(_same_window(w, x) for x in windows)]
        rows.append({"date": key, "cost": round(cost_of(h["days"].get(key)), 4),
                     "quota_5h_peak": _peak(rec.get("q5")), "quota_7d_peak": _peak(rec.get("q7")),
                     "limit_5h_reached": len(hits), "sessions": _count(rec.get("sessions")),
                     "active_minutes": sum(per_hour), "hours": per_hour})
        hours = [a + b for a, b in zip(hours, per_hour)]

    def peak(key):
        found = [(r[key], r["date"]) for r in rows if r[key] is not None]
        if not found:
            return None, None
        top = max(v for v, _d in found)
        return top, next(d for v, d in found if v == top)  # the first day it was reached
    cost = sum(r["cost"] for r in rows)
    active = [r for r in rows if r["cost"] > 0]
    q5, q5_day = peak("quota_5h_peak")
    q7, q7_day = peak("quota_7d_peak")
    valid = [d for d in recorded if isinstance(recorded[d], dict) and is_day(d)]
    return {
        "from": dates[0].isoformat(), "to": today.isoformat(), "days": rows, "hours": hours,
        "recording_since": min(valid) if valid else None,  # the first day of the stats part
        "total": {
            "cost": round(cost, 2), "average": round(cost / days, 2), "active_days": len(active),
            "average_active_day": round(cost / len(active), 2) if active else 0.0,
            "quota_5h_peak": q5, "quota_5h_peak_day": q5_day, "quota_7d_peak": q7, "quota_7d_peak_day": q7_day,
            "limit_5h_reached": len(windows), "sessions": sum(r["sessions"] for r in rows),
            "active_minutes": sum(hours), "busiest_hour": hours.index(max(hours)) if any(hours) else None,
        },
    }


def paint(text, *styles):
    codes = ";".join(STATS_SGR[s] for s in styles if s)
    return f"\033[{codes}m{text}\033[0m" if codes and text else text


def cost_bar(value, top, width, ascii):
    """A bar of `width` cells at most, for value out of top: by eighths of a cell (whole cells in ASCII). A cost
    above zero shows at least a sliver."""
    if value <= 0 or top <= 0:
        return ""
    if ascii:
        return "#" * max(1, round(value / top * width))
    eighths = max(1, round(value / top * width * 8))
    return "█" * (eighths // 8) + (EIGHTHS[eighths % 8 - 1] if eighths % 8 else "")


def heat_row(hours, ascii, cell):
    """The 24 hours of the day, each `cell` characters, shaded by its share of the busiest hour."""
    shades = HEAT_ASCII if ascii else HEAT
    top = max(hours) or 1
    return "".join(shades[0 if not v else min(4, 1 + int(v * 4 / (top + 1e-9)))] * cell for v in hours)


def stats_lines(s, ascii=False, color=True, columns=80, warn=50, crit=80):
    """The report of stats_data() as lines of at most `columns` characters (ANSI colors unless color=False)."""
    rows, total = s["days"], s["total"]
    date = datetime.date.fromisoformat
    pad = "  "
    labels = [fmt_date(date(r["date"]), "%a %d/%m") for r in rows]
    title = _n("last {n} day", "last {n} days", len(rows))
    out = [pad + paint(f"ccbar stats · {title} · {labels[0]} – {labels[-1]}", "bold"), ""]

    def money(v):
        return f"${v:.2f}"

    def active(m):
        return fmt_minutes(m) if m else "·"

    def quota(v, hit):
        if v is None:
            return "·", "dim"
        return f"{v:.0f}%", "red" if hit else level_color(v, warn, crit)
    dash = "·"
    head = {"cost": _("cost"), "q5": "5h", "q7": _("7d"), "active": _("active")}
    dw = max(text_width(x) for x in labels)
    cw = max([len(money(r["cost"])) for r in rows] + [5])
    qw = max(4, text_width(head["q5"]), text_width(head["q7"]))
    aw = max([len(active(r["active_minutes"])) for r in rows] + [text_width(head["active"])])
    width = max(6, min(36, columns - (len(pad) + dw + 2 + 1 + cw + 2 + qw + 2 + qw + 2 + aw)))
    top = max(r["cost"] for r in rows)

    def cell(text, w, right=True):
        gap = " " * max(0, w - text_width(text))
        return gap + text if right else text + gap
    out.append(pad + " " * dw + "  " + paint(cell(head["cost"], width + 1 + cw, right=False) + "  "
                                              + cell(head["q5"], qw) + "  " + cell(head["q7"], qw) + "  "
                                              + cell(head["active"], aw), "dim"))
    for label, r in zip(labels, rows):
        today = r is rows[-1]
        bar = cost_bar(r["cost"], top, width, ascii)
        q5, c5 = quota(r["quota_5h_peak"], r["limit_5h_reached"])
        q7, c7 = quota(r["quota_7d_peak"], False)
        out.append(pad + paint(cell(label, dw, right=False), "bold" if today else "") + "  "
                   + paint(cell(bar, width, right=False), "yellow") + " "
                   + (paint(cell(money(r["cost"]), cw), "yellow") if r["cost"] else
                      paint(cell(dash, cw), "dim")) + "  "
                   + paint(cell(q5, qw), c5, "bold" if r["limit_5h_reached"] else "") + "  "
                   + paint(cell(q7, qw), c7) + "  "
                   + paint(cell(active(r["active_minutes"]), aw), "dim"))
    out.append("")

    # the summary: a label, then what it says, in parts that go on the next row where the row is full
    names = {"total": _("total"), "q5": lowercase(_("5h quota")), "q7": lowercase(_("Weekly quota")),
             "activity": _("activity"), "hours": _("hours")}
    lw = max(text_width(v) for v in names.values())
    indent = pad + " " * lw + "  "
    sep = " · "

    def line(key, *parts):
        row, used = pad + paint(cell(names[key], lw, right=False), "dim") + "  ", 0
        for k, (text, *styles) in enumerate(p for p in parts if p):
            plain = SGR.sub("", text)
            if k and len(indent) + used + len(sep) + text_width(plain) > columns:
                out.append(row)
                row, used = indent, 0
            elif k:
                row, used = row + paint(sep, "dim"), used + len(sep)
            row, used = row + paint(text, *styles), used + text_width(plain)
        out.append(row)
    line("total", (money(total["cost"]), "yellow", "bold"), (_("{amount} a day", amount=money(total["average"])),),
         (_n("{n} active day", "{n} active days", total["active_days"]),),
         (_("{amount} an active day", amount=money(total["average_active_day"])),) if total["active_days"] else None)
    if total["quota_5h_peak"] is None and total["quota_7d_peak"] is None:
        line("q5", (_("none recorded (quotas come with a claude.ai subscription)"), "dim"))
    else:
        for key, field in (("q5", "quota_5h_peak"), ("q7", "quota_7d_peak")):
            v, day = total[field], total[field + "_day"]
            if v is None:
                line(key, (dash, "dim"))
                continue
            peak = (_("peak {pct} on {day}", pct=paint(f"{v:.0f}%", level_color(v, warn, crit)),
                      day=fmt_date(date(day), "%a %d/%m")),)
            n = total["limit_5h_reached"]
            hits = (_n("limit reached {n} time", "limit reached {n} times", n), "red") if n else \
                (_("limit never reached"),)
            line(key, peak, hits if key == "q5" else None)
    if total["sessions"] or total["active_minutes"]:
        line("activity", (_n("{n} session", "{n} sessions", total["sessions"]),),
             (_("{time} active", time=active(total["active_minutes"])),))
    else:
        line("activity", (dash, "dim"))
    if total["busiest_hour"] is None:
        line("hours", (dash, "dim"))
    else:
        cell_w = 2 if columns >= len(indent) + 48 else 1
        ticks = "".join(cell(str(h), 3 * cell_w, right=False) for h in range(0, 24, 3))
        line("hours", (ticks.rstrip(), "dim"))
        out.append(indent + paint(heat_row(s["hours"], ascii, cell_w), "yellow"))
        h = total["busiest_hour"]
        out.append(indent + paint(_("busiest: {start}–{end}", start=f"{h:02d}:00", end=f"{(h + 1) % 24:02d}:00"), "dim"))
    since = s["recording_since"]
    if since is None or since > s["from"]:
        note = (_("Quotas, sessions and hours are recorded from now on.")
                if since is None else
                _("Quotas, sessions and hours are only recorded since {day}.",
                  day=fmt_date(date(since), "%a %d/%m")))
        import textwrap
        out += [""] + [pad + paint(row, "dim") for row in textwrap.wrap(note, columns - len(pad))]
    text = "\n".join(out)
    text = ascii_text(text) if ascii else text
    return (text if color else SGR.sub("", text)).split("\n")


def stats_args(args):
    """(days, --json, colors) from ccbar stats' arguments; ValueError for a wrong one."""
    days, as_json, color = STATS_DAYS, False, True
    it = iter(args)
    for a in it:
        if a == "--json":
            as_json = True
        elif a == "--no-color":
            color = False
        elif a == "--days" or a.startswith("--days="):
            value = a.split("=", 1)[1] if "=" in a else next(it, "")
            if not (value.isdigit() and 1 <= int(value) <= STATS_KEEP):
                raise ValueError(_("--days takes a number of days, from 1 to {most}", most=STATS_KEEP))
            days = int(value)
        else:
            raise ValueError(_("usage: ccbar stats [--days N] [--json] [--no-color]"))
    return days, as_json, color


def cmd_stats(args, now=None):
    import shutil
    days, as_json, color = stats_args(args)
    now = time.time() if now is None else now
    h = read_history()
    s = stats_data(h, now, days)
    if as_json:  # the lists of numbers (the hours) on one row each
        print(re.sub(r"\[[\d\s,]+\]", lambda m: "[" + ", ".join(v.strip() for v in m.group()[1:-1].split(",")) + "]",
                     json.dumps(s, indent=2)))
        return
    set_time_locale()
    if not h["days"] and s["recording_since"] is None:
        print(_("No usage recorded yet: ccbar records it from now on, each time Claude Code renders the status line. "
                "Come back after a few sessions."))
        return
    cfg = load_config()
    try:
        warn, crit = float(cfg.get("warn", 50)), float(cfg.get("crit", 80))
    except (TypeError, ValueError):
        warn, crit = 50.0, 80.0
    columns = max(40, min(80, shutil.get_terminal_size((80, 24)).columns))
    sys.stdout.write("\n".join(stats_lines(s, ascii_mode(cfg), color, columns, warn, crit)) + "\n")
