"""Desktop notifications when a quota reaches the alert level, a budget is passed, or a quota or the context
will run out soon at the current pace."""

import datetime
import json
import os
import sys
import time

from .config import write_json
from .helpers import get
from .i18n import _, fmt_date
from .paths import HISTORY, WINDOWS
from .usage import (QUOTA_WINDOWS, _point, budget_for, context_forecast, context_since_compaction, day_key, fmt_minutes,
                    fmt_money, fmt_span, history_points, locked, period_bounds, quota_forecast, read_history, spent)


# One desktop notification when a quota reaches the alert level or a budget is passed, or when a quota or the
# context will be full within alert_ahead minutes at the current pace (a quota's: the alert_pace setting, computed as
# its element's pace option): once per quota window, budget period or context (a session, until it is compacted),
# whatever the number of sessions (the state is in the history, under its lock). There is no custom command on
# purpose: settings can come from a project's .ccbar.json, which never runs anything.

# A Windows toast from Windows PowerShell (on every Windows 10 and 11). The message comes from CCBAR_MESSAGE,
# never from the script's text, and the toast is sent as PowerShell, an app Windows already knows.
TOAST = r"""$ErrorActionPreference = 'Stop'
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
$xml = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02)
$texts = $xml.GetElementsByTagName('text')
$texts.Item(0).AppendChild($xml.CreateTextNode('ccbar')) | Out-Null
$texts.Item(1).AppendChild($xml.CreateTextNode($env:CCBAR_MESSAGE)) | Out-Null
$app = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($app).Show([Windows.UI.Notifications.ToastNotification]::new($xml))
"""


def notifier(message):
    """The command that shows a desktop notification here, or None. The message is also in CCBAR_MESSAGE."""
    import shutil
    if WINDOWS:
        powershell = shutil.which("powershell")  # Windows PowerShell: pwsh cannot load the toast classes
        if not powershell:
            return None
        import base64
        encoded = base64.b64encode(TOAST.encode("utf-16-le")).decode()
        return [powershell, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-EncodedCommand", encoded]
    if sys.platform == "darwin" and shutil.which("osascript"):
        text = json.dumps(message, ensure_ascii=False)  # an AppleScript string: same quotes and escapes
        return ["osascript", "-e", f'display notification {text} with title "ccbar"']
    if shutil.which("notify-send"):
        return ["notify-send", "-a", "ccbar", "ccbar", message]
    return None


def notify(message):
    import subprocess
    cmd = notifier(message)
    if cmd:
        # detached, without a console window on Windows: the status line never waits for it
        extra = {"creationflags": 0x08000000} if WINDOWS else {"start_new_session": True}  # CREATE_NO_WINDOW
        try:
            subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             env=dict(os.environ, CCBAR_MESSAGE=message), **extra)
        except OSError:
            pass


def setting_num(cfg, key):
    """A number setting, 0 when it is missing or not a number (a hand-edited config)."""
    try:
        return float(cfg.get(key) or 0)
    except (TypeError, ValueError):
        return 0


def due_alerts(data, cfg, h, now):
    """[(key, window, message)] of the alerts that apply now, sent or not."""
    out = []
    level, ahead = setting_num(cfg, "alert_at"), setting_num(cfg, "alert_ahead")
    pace = cfg.get("alert_pace") or "sooner"
    points = history_points(h, data.get("session_id"), _point(data, now)) if ahead > 0 and pace != "window" else []
    for key, name in (("quota_5h", _("5h quota")), ("quota_7d", _("Weekly quota"))):
        path, span = QUOTA_WINDOWS[key][0], QUOTA_WINDOWS[key][3]
        try:
            pct = float(get(data, path + ".used_percentage"))
        except (TypeError, ValueError):
            continue
        resets = get(data, path + ".resets_at")
        try:
            window, when = int(float(resets) // 60), datetime.datetime.fromtimestamp(float(resets))
        except (TypeError, ValueError, OverflowError, OSError):
            window, when = day_key(now), None
        if level <= 0 or pct < level:  # under the alert level (which says more): maybe full soon at this pace
            f = quota_forecast(key, pct, resets, now, points, pace) if ahead > 0 and when else None
            minutes = full_in(f, now)
            if minutes is not None and minutes <= ahead:
                values = {"name": name, "time": fmt_minutes(minutes), "pct": format(pct, ".0f")}
                if f[2] == "window":
                    message = _("{name} full in ~{time} at this pace ({pct}% now)", **values)
                else:
                    message = _("{name} full in ~{time} at the pace of the last {span} ({pct}% now)",
                                span=fmt_span(span), **values)
                out.append(("ahead_" + key, window, message))
            continue
        fmt = "%H:%M" if key == "quota_5h" else "%a %H:%M"
        message = _("{name} at {pct}%", name=name, pct=format(pct, ".0f"))
        if when:
            message += _(", resets {when}", when=fmt_date(when, fmt))
        out.append((key, window, message))
    for period, name in (("today", _("Today's budget")),
                         ("week", _("This week's budget")),
                         ("month", _("This month's budget"))):
        budget = budget_for(cfg, period)
        value = spent(h, period, now) if budget else 0
        if budget and value >= budget:
            window = day_key(period_bounds(period, now)[0])
            out.append(("budget_" + period, window,
                        _("{name} passed: ${value} of {budget}",
                          name=name, value=format(value, ".2f"), budget=fmt_money(budget))))
    if ahead > 0:
        out += context_alert(data, h, now, ahead)
    return out


def full_in(f, now):
    """Minutes until a quota's forecast (usage.quota_forecast) says it is full, or None when it is not before the
    reset."""
    return (f[1] - now) / 60 if f and f[0] == "full" else None


def context_alert(data, h, now, ahead):
    """The context's alert, when it will be full within `ahead` minutes at the pace of its forecast: one per
    session and compaction (its window is the time of the last compaction the session's points show; once that
    leaves the points, the one noted before)."""
    sid = data.get("session_id")
    if not isinstance(sid, str):
        return []
    live = _point(data, now)
    if live[1] is None:
        return []
    points = history_points(h, sid, live)
    minutes = context_forecast(points, now)
    if minutes is None or minutes > ahead:
        return []
    key = "ahead_context:" + sid
    compacted = context_since_compaction(points)[1]
    state = h.get("alerts") if isinstance(h.get("alerts"), dict) else {}
    window = int(compacted) if compacted is not None else state.get(key, 0)
    return [(key, window, _("Context full in ~{time} at this pace ({pct}% now)",
                            time=fmt_minutes(minutes), pct=format(live[1], ".0f")))]


def check_alerts(data, cfg, now=None):
    """Send the alerts that are due and not sent yet in their window; returns their messages."""
    sid = data.get("session_id") if isinstance(data, dict) else None
    if not cfg.get("alerts") or not isinstance(sid, str) or not sid or sid == "sample":
        return []
    now = time.time() if now is None else now
    sent = []
    with locked(HISTORY + ".lock"):
        h = read_history()
        state = h.get("alerts") if isinstance(h.get("alerts"), dict) else {}
        for key, window, message in due_alerts(data, cfg, h, now):
            if state.get(key) != window:
                state[key] = window
                sent.append(message)
        if sent:
            for key in [k for k in state if k.startswith("ahead_context:")]:
                if key.split(":", 1)[1] not in h["sessions"]:  # a session the history forgot
                    del state[key]
            h["alerts"] = state
            try:
                write_json(HISTORY, h)
            except OSError:
                return []  # could not note them: better silent than sent at every render
    for message in sent:
        notify(message)
    return sent
