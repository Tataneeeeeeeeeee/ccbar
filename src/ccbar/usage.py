"""The usage history: what the sessions spent per day, project and model; budgets, forecasts, trends; ccbar usage."""

import datetime
import json
import os
import sys
import time

from .helpers import bar, get, join_spaced, model_forms, text_width
from .i18n import _, fmt_date, set_time_locale
from .paths import HISTORY, HOME, WINDOWS
from .style import seg


# ccbar render adds what each session spent since its previous render to the day it happened, so totals
# cover every session, including the ones running side by side.

HISTORY_STEP = 60  # seconds between two trend points of a session
HISTORY_POINTS = 240  # points kept per session (4 hours)
SESSION_KEEP = 14 * 86400  # a session not seen for that long is forgotten (its spending stays in the days)
POINTS_KEEP = 2 * 86400  # ...and its trend points sooner
DAYS_KEEP = 400
STATS_KEEP = 90  # days of ccbar stats (quota peaks, active hours, sessions) kept in the history


def read_history():
    try:
        with open(HISTORY, encoding="utf-8") as f:
            h = json.load(f)
    except (OSError, ValueError):
        h = {}
    if not isinstance(h, dict):
        h = {}
    for key in ("days", "sessions", "projects", "models"):
        if not isinstance(h.get(key), dict):
            h[key] = {}
    return h


class locked:
    """An exclusive lock on a file next to the history, where the platform has one (no-op otherwise)."""

    def __init__(self, path):
        self.path, self.f = path, None

    def __enter__(self):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            self.f = open(self.path, "a+")
            if WINDOWS:
                import msvcrt
                self.f.seek(0)
                msvcrt.locking(self.f.fileno(), msvcrt.LK_LOCK, 1)  # retries for 10 s, then OSError
            else:
                import fcntl
                fcntl.flock(self.f, fcntl.LOCK_EX)
        except (ImportError, OSError):
            if self.f:
                self.f.close()
            self.f = None
        return self

    def __exit__(self, *exc):
        if self.f:
            if WINDOWS:
                import msvcrt
                try:
                    self.f.seek(0)
                    msvcrt.locking(self.f.fileno(), msvcrt.LK_UNLCK, 1)
                except OSError:
                    pass
            self.f.close()  # closing releases the lock


def day_key(t):
    return time.strftime("%Y-%m-%d", time.localtime(t))


def _point(data, now):
    def num(path):
        v = get(data, path)
        try:
            return None if v is None else round(float(v), 4)
        except (TypeError, ValueError):
            return None
    return [int(now), num("context_window.used_percentage"), num("cost.total_cost_usd"),
            num("rate_limits.five_hour.used_percentage"), num("rate_limits.seven_day.used_percentage")]


def project_key(data):
    """The project a session belongs to: the folder Claude Code was started in."""
    from .project import session_folder  # here, not at the top: project imports usage, through config
    folder = get(data, "workspace.project_dir") or session_folder(data)
    return folder.rstrip("/") or "/" if isinstance(folder, str) and folder else None


def model_key(data):
    """The model a session runs, as Claude Code names it (Opus 5.5…)."""
    model = get(data, "model.display_name") or get(data, "model.id")
    return str(model).strip() or None if model else None


def _add_to(group, key, day, delta):
    days = group.get(key)
    days = days if isinstance(days, dict) else {}
    days[day] = round(float(days.get(day) or 0) + delta, 6)
    group[key] = days


def record_usage(data, now=None):
    """Note a render of a real session: its new spending and, once a minute, a trend point."""
    from .config import write_json  # here, not at the top: config imports usage
    sid = data.get("session_id") if isinstance(data, dict) else None
    try:
        cost = float(get(data, "cost.total_cost_usd"))
    except (TypeError, ValueError):
        return
    if not isinstance(sid, str) or not sid or sid == "sample":
        return
    now = time.time() if now is None else now
    with locked(HISTORY + ".lock"):
        h = read_history()
        s = h["sessions"].get(sid)
        s = s if isinstance(s, dict) else {}
        last = s.get("cost")
        # a lower cost than last time: the session started again from zero (resumed), all of it is new
        delta = cost - last if isinstance(last, (int, float)) and cost >= last else cost
        points = s.get("points") if isinstance(s.get("points"), list) else []
        new_point = not points or now - points[-1][0] >= HISTORY_STEP
        if delta <= 0 and not new_point and s:
            return  # nothing to write
        if delta > 0:
            today = day_key(now)
            h["days"][today] = round(float(h["days"].get(today) or 0) + delta, 6)
            for group, key in (("projects", project_key(data)), ("models", model_key(data))):
                if key:
                    _add_to(h[group], key, today, delta)
        if new_point:
            points = (points + [_point(data, now)])[-HISTORY_POINTS:]
        h["sessions"][sid] = {"cost": cost, "seen": int(now), "points": points}
        note_stats(h, data, sid, delta > 0, now)
        # forget what is old
        oldest_day = day_key(now - DAYS_KEEP * 86400)
        h["days"] = {d: v for d, v in h["days"].items() if d >= oldest_day}
        for group in ("projects", "models"):
            for key, days in list(h[group].items()):
                days = {d: v for d, v in days.items() if d >= oldest_day} if isinstance(days, dict) else {}
                if days:
                    h[group][key] = days
                else:
                    del h[group][key]
        for key, sess in list(h["sessions"].items()):
            seen = sess.get("seen", 0) if isinstance(sess, dict) else 0
            if now - seen > SESSION_KEEP:
                del h["sessions"][key]
            elif now - seen > POINTS_KEEP and sess.get("points"):
                sess["points"] = []
        try:
            write_json(HISTORY, h)
        except OSError:
            pass


def _pct(data, path):
    try:
        v = float(get(data, path + ".used_percentage"))
    except (TypeError, ValueError):
        return None
    return v if 0 <= v <= 1000 else None


def _count(v):
    return v if isinstance(v, int) and not isinstance(v, bool) and v > 0 else 0


def stats_of(h):
    """The history's stats part, made sound whatever a hand edit or an older ccbar left: {"days": {day: record},
    "minute": the last minute counted active, "today": [day, [the sessions counted active that day]]}."""
    st = h.get("stats")
    st = st if isinstance(st, dict) else {}
    if not isinstance(st.get("days"), dict):
        st["days"] = {}
    h["stats"] = st
    return st


def note_stats(h, data, sid, active, now):
    """Note what ccbar stats shows, in the history `h` that record_usage() is about to write (no write of its own):
    for the day, the peaks of the 5-hour and weekly quotas, the 5-hour windows that reached 100%, and when the
    session spent something (active): the minute, once whatever the number of sessions, in its hour of the day,
    and the session, once a day. Days older than STATS_KEEP go."""
    st = stats_of(h)
    today = day_key(now)
    rec = st["days"].get(today)
    rec = rec if isinstance(rec, dict) else {}
    for key, path in (("q5", "rate_limits.five_hour"), ("q7", "rate_limits.seven_day")):
        v = _pct(data, path)
        old = rec.get(key)
        if v is not None and not (isinstance(old, (int, float)) and old >= v):
            rec[key] = round(v, 1)
    q5 = _pct(data, "rate_limits.five_hour")
    if q5 is not None and q5 >= 100:
        try:
            window = int(float(get(data, "rate_limits.five_hour.resets_at")))
        except (TypeError, ValueError):
            window = 0
        hits = rec.get("hits")
        hits = [w for w in hits if isinstance(w, int)] if isinstance(hits, list) else []
        if not any(abs(w - window) < 3600 for w in hits):  # one 5-hour window, whatever the jitter of its reset
            rec["hits"] = (hits + [window])[-8:]
    if active:
        minute = int(now // 60)
        last = st.get("minute")
        # once a minute, however many sessions are active in it (and again after the clock went back a day)
        if not isinstance(last, int) or minute > last or minute < last - 1440:
            st["minute"] = minute
            hours = rec.get("hours") if isinstance(rec.get("hours"), dict) else {}
            hour = str(time.localtime(now).tm_hour)
            hours[hour] = _count(hours.get(hour)) + 1
            rec["hours"] = hours
        seen = st.get("today") if isinstance(st.get("today"), list) and len(st["today"]) == 2 else [today, []]
        ids = seen[1] if seen[0] == today and isinstance(seen[1], list) else []
        if sid[:12] not in ids:  # a session counts once a day; the start of its id is enough to tell it apart
            ids = (ids + [sid[:12]])[-200:]
            rec["sessions"] = _count(rec.get("sessions")) + 1
        st["today"] = [today, ids]
    if rec:
        st["days"][today] = rec
    oldest = day_key(now - STATS_KEEP * 86400)
    if any(d < oldest for d in st["days"]):
        st["days"] = {d: r for d, r in st["days"].items() if d >= oldest}


PERIODS = ["today", "week", "7d", "month"]


def spent(history, period, now, project=None, model=None):
    """What all sessions (or those of a project, or a model) spent in the period: today, this week (from
    Monday), the last 7 days, this month."""
    today = datetime.date.fromtimestamp(now)
    if period == "week":
        first = today - datetime.timedelta(days=today.weekday())
    elif period == "7d":
        first = today - datetime.timedelta(days=6)
    elif period == "month":
        first = today.replace(day=1)
    else:
        first = today
    lo, hi = first.isoformat(), today.isoformat()
    if project is not None:
        days = history["projects"].get(project)
    elif model is not None:
        days = history["models"].get(model)
    else:
        days = history["days"]
    return sum(float(v or 0) for d, v in (days if isinstance(days, dict) else {}).items() if lo <= d <= hi)


SAMPLE_SPENT = {"today": 12.40, "week": 58.10, "7d": 61.35, "month": 214.80}
SAMPLE_PROJECT_SPENT = {"today": 3.20, "week": 17.45, "7d": 18.90, "month": 64.30}
SAMPLE_MODEL_SPENT = {"today": 8.20, "week": 41.75, "7d": 44.10, "month": 158.60}
SCOPES = ["all", "project", "model"]


def spent_value(c, o):
    o = o or {}
    period = o.get("period", "today")
    scope = o.get("scope")
    if c.sample:
        return {"project": SAMPLE_PROJECT_SPENT, "model": SAMPLE_MODEL_SPENT}.get(scope, SAMPLE_SPENT).get(period, 12.40)
    if scope == "project":
        key = project_key(c.d)
        return None if key is None else spent(c.history(), period, c.now, project=key)
    if scope == "model":
        key = model_key(c.d)
        return None if key is None else spent(c.history(), period, c.now, model=key)
    return spent(c.history(), period, c.now)


BUDGET_KEYS = {"today": "budget_day", "week": "budget_week", "7d": "budget_week", "month": "budget_month"}


def budget_for(cfg, period):
    """The budget of a period from the settings, or 0 (the last 7 days use the weekly one)."""
    try:
        return max(0.0, float(cfg.get(BUDGET_KEYS.get(period, "budget_day")) or 0))
    except (TypeError, ValueError):
        return 0.0


def period_bounds(period, now):
    """(start, end) timestamps of the calendar period holding `now`; None for the rolling 7 days."""
    today = datetime.date.fromtimestamp(now)
    if period == "week":
        first = today - datetime.timedelta(days=today.weekday())
        last = first + datetime.timedelta(days=7)
    elif period == "month":
        first = today.replace(day=1)
        last = (first + datetime.timedelta(days=32)).replace(day=1)
    elif period == "today":
        first, last = today, today + datetime.timedelta(days=1)
    else:
        return None
    return time.mktime(first.timetuple()), time.mktime(last.timetuple())


def spend_forecast(value, period, now, budget):
    """Like the quotas: ("full", when) if the pace passes the budget before the period ends, else ("end", amount).

    None in the first 10% of the period, with nothing spent, or with the budget already passed."""
    bounds = period_bounds(period, now)
    if not bounds or value <= 0 or (budget and value >= budget):
        return None
    start, end = bounds
    elapsed = now - start
    if elapsed < (end - start) * 0.1:
        return None
    rate = value / elapsed
    if budget and now + (budget - value) / rate < end:
        return "full", now + (budget - value) / rate
    return "end", value + rate * (end - now)


def fmt_money(v):
    return f"${v:.0f}" if float(v).is_integer() else f"${v:.2f}"


def m_spent(c, o):
    v = spent_value(c, o)
    if v is None:
        return None
    period = o.get("period") if o.get("period") in PERIODS else "today"
    scope = o.get("scope") if o.get("scope") in SCOPES else "all"
    budget = budget_for(c.cfg, period) if scope == "all" else 0.0  # the budgets are for all sessions
    pct = v * 100 / budget if budget else None
    color = c.color(o["color"], pct)
    if o["color"] == "auto" and pct is None:
        color = "yellow"
    parts = []
    if o.get("period_name", True):
        model = model_key(c.d) or ("Opus 5.5" if c.sample else "")
        if o.get("_compact"):  # week, not this week; O5.5, not Opus 5.5
            word = {"today": _("today", context="short"), "week": _("week"), "7d": _("7d"), "month": _("month")}[period]
            forms = model_forms(model)
            model = forms[min(2, len(forms)) - 1] if forms else model
        else:
            word = {"today": _("today"), "week": _("this week"), "7d": _("7 days"), "month": _("this month")}[period]
        prefix = {"project": _("project"), "model": model}
        parts.append([seg(f"{prefix[scope]} {word}" if scope in prefix else word, None, "dim")])
    amount = [seg(f"${v:.2f}", color, o["style"])]
    if budget:
        amount.append(seg("/" + fmt_money(budget), None, "dim"))
    parts.append(amount)
    if budget and int(o.get("width") or 0) > 0:
        parts.append([seg(bar(pct, o["width"], o["bar"]), color)])
    if budget and o.get("pct"):
        parts.append([seg(f"{pct:.0f}%", color, o["style"])])
    f = spend_forecast(v, period, c.now, budget) if o.get("forecast") else None
    if f and f[0] == "full":
        when = fmt_date(datetime.datetime.fromtimestamp(f[1]), {"today": "%H:%M", "week": "%a %Hh"}.get(period, "%d/%m"))
        parts.append([seg(f"⚠ {_('budget')} {when}", "red")])
    elif f:
        parts.append([seg(f"→ {fmt_money(round(f[1]))}", None, "dim")])
    return join_spaced(parts)


TREND_METRICS = ["context", "burn", "quota_5h", "quota_7d"]
SPARK = "▁▂▃▄▅▆▇█"
SAMPLE_TRENDS = {
    "context": [8, 10, 14, 15, 19, 23, 26, 30, 33, 35, 38, 42],
    "burn": [2.1, 3.4, 5.0, 4.2, 3.8, 6.1, 5.5, 4.4, 4.0, 4.6, 4.3, 4.36],
    "quota_5h": [20, 24, 29, 33, 38, 41, 46, 50, 54, 57, 60, 63],
    "quota_7d": [21, 21, 22, 23, 23, 24, 25, 25, 26, 26, 27, 27],
}


def trend_values(points, metric):
    """The values of a metric along a session's points; the cost rate is computed between two points."""
    if metric == "burn":
        return [max(0.0, (b[2] - a[2]) * 3600 / (b[0] - a[0])) for a, b in zip(points, points[1:])
                if a[2] is not None and b[2] is not None and b[0] > a[0]]
    i = {"context": 1, "quota_5h": 3, "quota_7d": 4}[metric]
    return [float(p[i]) for p in points if len(p) > i and p[i] is not None]


def downsample(values, n):
    """At most n values: the mean of each of n equal slices."""
    if n <= 0 or len(values) <= n:
        return list(values)
    out = []
    for k in range(n):
        chunk = values[k * len(values) // n:(k + 1) * len(values) // n] or [values[-1]]
        out.append(sum(chunk) / len(chunk))
    return out


def sparkline(values, top=None):
    """▁▂▃▅▇: 0 at the bottom, `top` (default: the highest value) at the top."""
    top = top or max(values) or 1
    return "".join(SPARK[max(0, min(len(SPARK) - 1, int(v / top * len(SPARK))))] for v in values)


def history_points(h, sid, live):
    """A session's trend points from the history `h`, with the live values (a point) as the last one."""
    sess = h["sessions"].get(sid) if isinstance(sid, str) else None
    points = list(sess.get("points") or []) if isinstance(sess, dict) else []
    last = points[-1] if points else None
    if not (isinstance(last, list) and last and isinstance(last[0], (int, float))) or live[0] > last[0]:
        points.append(live)
    return points


def session_points(c, live=None):
    """The session's trend points from the history, with the live values as the last one."""
    return history_points(c.history(), c.d.get("session_id"), live or _point(c.d, c.now))


def forecast(pct, resets, now, window):
    """Where the current pace leads: ("full", when) if it hits 100% before the reset, else ("end", pct at reset).
    The pace is the window's: the usage so far over the time elapsed since the window started.

    None when it means little: start of the window (under 10% elapsed), nothing used yet, already full.
    """
    pct, resets = float(pct), float(resets)
    elapsed = now - (resets - window)
    if elapsed < window * 0.1 or pct <= 0:
        return None
    return pace_forecast(pct, resets, now, pct / elapsed)


def pace_forecast(pct, resets, now, rate):
    """forecast()'s answer at a given pace (% per second); None when it is not growing, already full or reset."""
    pct, resets = float(pct), float(resets)
    if not rate or rate <= 0 or pct >= 100 or resets <= now:
        return None
    full_at = now + (100 - pct) / rate
    if full_at < resets:
        return "full", full_at
    return "end", min(100.0, pct + rate * (resets - now))


# The quotas that have a forecast: their path in the session JSON, their window, where a trend point (_point) keeps
# their value, and their recent pace: over how long, and how much history it needs at least. A minute a point, a
# session keeps 4 hours of them.
QUOTA_WINDOWS = {
    "quota_5h": ("rate_limits.five_hour", 5 * 3600, 3, 30 * 60, 10 * 60),
    "quota_7d": ("rate_limits.seven_day", 7 * 86400, 4, 3 * 3600, 3600),
}
PACES = ["window", "recent", "sooner"]  # a quota forecast's pace: the window's, the recent one, the sooner full
SAMPLE_PACE = {"quota_5h": 0.6 / 60, "quota_7d": 0.4 / 3600}  # % per second, for the sample data: a burst on the 5h


def recent_pace(points, key, resets, now):
    """The recent pace of a quota (% per second): the least-squares slope of its values in the session's points
    over the last QUOTA_WINDOWS span, from the start of its window on and since it last went down (a reset).

    None without enough history (3 points over the span's minimum) or when it is not growing."""
    _path, window, i, span, least = QUOTA_WINDOWS[key]
    start = max(now - span, float(resets) - window)
    pts = [(float(p[0]), float(p[i])) for p in points
           if isinstance(p, list) and len(p) > i and isinstance(p[0], (int, float)) and isinstance(p[i], (int, float))
           and start <= p[0] <= now]
    for k in range(len(pts) - 1, 0, -1):
        if pts[k][1] < pts[k - 1][1] - 1:  # went down: the window started again, the pace with it
            pts = pts[k:]
            break
    if len(pts) < 3 or pts[-1][0] - pts[0][0] < least:
        return None
    mt = sum(t for t, _v in pts) / len(pts)
    mv = sum(v for _t, v in pts) / len(pts)
    slope = sum((t - mt) * (v - mv) for t, v in pts) / sum((t - mt) ** 2 for t, _v in pts)
    return slope if slope > 0 else None


def fmt_span(seconds):
    """How long a recent pace looks back: 30 min, 3 h."""
    return f"{seconds // 60} min" if seconds < 3600 else f"{seconds // 3600} h"


def quota_forecast(key, pct, resets, now, points, pace="window", sample=False):
    """A quota's forecast at a pace: since its window started (window, forecast()), its recent pace (recent,
    recent_pace()), or the sooner of the two (sooner: the earlier full, else the higher at the reset). One function
    for the element and the alert, so they agree. ("full", when, pace) or ("end", pct at the reset, pace), with the
    pace that gave it; None when no pace says anything. Any other pace is the window's."""
    try:
        pct, resets = float(pct), float(resets)
    except (TypeError, ValueError):
        return None
    found = []
    if pace != "recent":
        f = forecast(pct, resets, now, QUOTA_WINDOWS[key][1])
        found += [f + ("window",)] if f else []
    if pace in ("recent", "sooner"):
        rate = SAMPLE_PACE[key] if sample else recent_pace(points, key, resets, now)
        f = pace_forecast(pct, resets, now, rate)
        found += [f + ("recent",)] if f else []
    full = [f for f in found if f[0] == "full"]
    if full:
        return min(full, key=lambda f: f[1])
    return max(found, key=lambda f: f[1]) if found else None


def context_since_compaction(points):
    """[(time, context %)] of a session's points since its last compaction, and the time of that compaction
    (None when the points show none)."""
    pts = [(float(p[0]), float(p[1])) for p in points if len(p) > 1 and p[1] is not None]
    start = 0
    for i in range(1, len(pts)):
        if pts[i][1] < pts[i - 1][1] - 5:  # compacted (or cleared): the pace starts again
            start = i
    return pts[start:], (pts[start][0] if start else None)


def context_forecast(points, now):
    """Minutes until the context window is full at the pace of the last 30 minutes since the last compaction.

    None without enough history (3 points over 3 minutes), when it is not growing, or beyond 4 hours."""
    pts = [p for p in context_since_compaction(points)[0] if now - p[0] <= 1800]
    if len(pts) < 3 or pts[-1][0] - pts[0][0] < 180:
        return None
    mt = sum(t for t, _v in pts) / len(pts)
    mv = sum(v for _t, v in pts) / len(pts)
    slope = sum((t - mt) * (v - mv) for t, v in pts) / sum((t - mt) ** 2 for t, _v in pts)  # % per second
    left = 100 - pts[-1][1]
    if slope <= 0 or left <= 0:
        return None
    minutes = left / slope / 60
    return minutes if minutes <= 240 else None


def fmt_minutes(m):
    m = max(1, round(m))
    return f"{m} min" if m < 60 else f"{m // 60}h{m % 60:02d}"


def m_trend(c, o):
    metric = o.get("metric") if o.get("metric") in TREND_METRICS else "context"
    if c.sample:
        values = list(SAMPLE_TRENDS[metric])
    else:
        values = trend_values(session_points(c), metric)
    if len(values) < 2:
        return None
    pct = metric != "burn"
    last = values[-1]
    try:
        n = max(2, int(o.get("points") or 12))
    except (TypeError, ValueError):
        n = 12
    line = sparkline(downsample(values, n), 100 if pct else None)
    color = o["color"]
    if color == "auto":
        color = c.color("auto", last) if pct else "yellow"
    out = []
    if o.get("show_name", True):
        name = {"context": "ctx", "burn": "$/h", "quota_5h": "5h", "quota_7d": _("7d")}[metric]
        out.append(seg(name + " ", None, "dim"))
    out.append(seg(line, color, o["style"]))
    if o.get("show_value"):
        out.append(seg(" " + (f"{last:.0f}%" if pct else f"${last:.2f}/h"), color, o["style"]))
    return out


def usage_csv(h, out):
    """Every day of the history as date,scope,name,cost rows: the day's total, then per project and model."""
    import csv
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["date", "scope", "name", "cost"])
    rows = [(d, 0, "all", "", v) for d, v in h["days"].items()]
    for order, (group, scope) in enumerate((("projects", "project"), ("models", "model")), 1):
        for name, days in h[group].items():
            rows += [(d, order, scope, name, v) for d, v in (days if isinstance(days, dict) else {}).items()]
    for d, _order, scope, name, v in sorted(rows, key=lambda r: (r[0], r[1], r[3])):
        try:
            w.writerow([d, scope, name, f"{float(v):.4f}"])
        except (TypeError, ValueError):
            continue


def cmd_usage(args):
    """Daily totals of the last weeks, with a bar each."""
    h = read_history()
    if "--csv" in args:
        return usage_csv(h, sys.stdout)
    set_time_locale()
    now = time.time()
    if not h["days"]:
        print(_("No usage yet: ccbar notes what your sessions spend each time Claude Code renders the status line."))
        return
    if any(a in ("--projects", "-p") for a in args):
        return usage_by_project(h, now)
    if any(a in ("--models", "-m") for a in args):
        return usage_table(h, now, "models", _("model"))
    weeks = 4
    for a in args:
        if a.isdigit():
            weeks = max(1, int(a))
    today = datetime.date.fromtimestamp(now)
    days = [today - datetime.timedelta(days=k) for k in range(weeks * 7 - 1, -1, -1)]
    values = [float(h["days"].get(d.isoformat()) or 0) for d in days]
    top = max(values) or 1
    for d, v in zip(days, values):
        bar = "█" * round(v / top * 30)
        mark = "\033[1m" if d == today else ""
        print(f"  {mark}{fmt_date(d, '%a %d/%m')}\033[0m  \033[33m{bar:<30}\033[0m {'$%.2f' % v if v else '·'}")
    print()
    for period, label in (("today", _("today")), ("week", _("this week")),
                          ("month", _("this month"))):
        print(f"  {label:<14} \033[33m${spent(h, period, now):.2f}\033[0m")


USAGE_TABS = ["days", "projects", "models"]


def short_home(path):
    """~ for the home folder, whichever separator the path uses (Claude Code on Windows may send either)."""
    return "~" + path[len(HOME):] if path == HOME or path.startswith((HOME + "/", HOME + os.sep)) else path


def cost_of(v):
    """A cost of the history as a number: 0 for what a hand edit broke."""
    try:
        return max(0.0, float(v or 0))
    except (TypeError, ValueError):
        return 0.0


def usage_days(h, now, days=28):
    """[(date, cost)] of the last days, today first."""
    today = datetime.date.fromtimestamp(now)
    return [(d, cost_of(h["days"].get(d.isoformat()))) for d in (today - datetime.timedelta(days=k) for k in range(days))]


def usage_totals(h, group, now, days=28):
    """[(name, cost)] of the projects or models ("projects", "models") over the last days, the most first."""
    today = datetime.date.fromtimestamp(now)
    lo, hi = (today - datetime.timedelta(days=days - 1)).isoformat(), today.isoformat()
    out = []
    for name, per_day in (h.get(group) or {}).items():
        if isinstance(per_day, dict):
            v = sum(cost_of(c) for d, c in per_day.items() if lo <= d <= hi)
            if v > 0:
                out.append((name, v))
    return sorted(out, key=lambda r: (-r[1], r[0]))


def usage_split(h, group, day):
    """[(name, cost)] of a day (YYYY-MM-DD) per project or model, the most first."""
    out = [(name, cost_of(per_day.get(day))) for name, per_day in (h.get(group) or {}).items()
           if isinstance(per_day, dict)]
    return sorted((r for r in out if r[1] > 0), key=lambda r: (-r[1], r[0]))


def usage_item_days(h, group, name, now, days=28):
    """[(date, cost)] of the days a project or model spent something, among the last days, the latest first."""
    per_day = (h.get(group) or {}).get(name)
    per_day = per_day if isinstance(per_day, dict) else {}
    return [(d, v) for d, v in ((d, cost_of(per_day.get(d.isoformat()))) for d, _v in usage_days(h, now, days)) if v > 0]


def day_label(d):
    """A day as the Usage view lists it: Wed 02/12 (mer. 02/12 in French)."""
    return fmt_date(d, "%a %d/%m")


def fit_start(s, width):
    """s in `width` columns, its start cut with … when it is longer: a path keeps its last folders."""
    s = str(s)
    if text_width(s) <= width:
        return s
    if width <= 1:
        return "…"[:max(0, width)]
    while s and text_width(s) > width - 1:
        s = s[1:]
    return "…" + s


def usage_by_project(h, now, top=20):
    """Today / this week / this month per project, the most expensive this month first."""
    usage_table(h, now, "projects", _("project"), top)


def usage_table(h, now, group, heading, top=20):
    """Today / this week / this month per project or model, the most expensive this month first."""
    key = "project" if group == "projects" else "model"
    rows = [(k, [spent(h, period, now, **{key: k}) for period in ("today", "week", "month")]) for k in h[group]]
    rows = sorted((r for r in rows if r[1][2] > 0), key=lambda r: -r[1][2])
    if not rows:
        print(_("No spending this month."))
        return
    names = [short_home(p) if group == "projects" else p for p, _v in rows[:top]]
    w = min(50, max(text_width(n) for n in names + [heading]))
    heads = [_("today"), _("week"), _("month")]
    print(f"  {heading:<{w}}  " + "  ".join(f"{t:>11}" for t in heads))
    for name, (_p, values) in zip(names, rows[:top]):
        name = name if text_width(name) <= w else "…" + name[-(w - 1):]
        print(f"  {name:<{w}}  " + "  ".join(f"\033[33m{'$%.2f' % v:>11}\033[0m" if v else f"{'·':>11}"
                                             for v in values))
    if len(rows) > top:
        print(_("  … and {below} more", below=len(rows) - top))
