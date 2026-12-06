"""Desktop notifications when a quota reaches the alert level or a budget is passed."""

import datetime
import json
import os
import shutil
import subprocess
import sys
import time

from .config import write_json
from .helpers import get
from .i18n import _, fmt_date
from .paths import HISTORY, WINDOWS
from .usage import budget_for, day_key, fmt_money, locked, period_bounds, read_history, spent


# One desktop notification when a quota reaches the alert level or a budget is passed: once per quota window
# or budget period, whatever the number of sessions (the state is in the history, under its lock). There is
# no custom command on purpose: settings can come from a project's .ccbar.json, which never runs anything.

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
    cmd = notifier(message)
    if cmd:
        # detached, without a console window on Windows: the status line never waits for it
        extra = {"creationflags": 0x08000000} if WINDOWS else {"start_new_session": True}  # CREATE_NO_WINDOW
        try:
            subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             env=dict(os.environ, CCBAR_MESSAGE=message), **extra)
        except OSError:
            pass


def due_alerts(data, cfg, h, now):
    """[(key, window, message)] of the alerts that apply now, sent or not."""
    out = []
    try:
        level = float(cfg.get("alert_at") or 0)
    except (TypeError, ValueError):
        level = 0
    for key, path, name in (("quota_5h", "rate_limits.five_hour", _("5h quota", "Quota 5h")),
                            ("quota_7d", "rate_limits.seven_day", _("Weekly quota", "Quota semaine"))):
        try:
            pct = float(get(data, path + ".used_percentage"))
        except (TypeError, ValueError):
            continue
        if level <= 0 or pct < level:
            continue
        resets = get(data, path + ".resets_at")
        try:
            window, when = int(float(resets) // 60), datetime.datetime.fromtimestamp(float(resets))
        except (TypeError, ValueError, OverflowError, OSError):
            window, when = day_key(now), None
        fmt = "%H:%M" if key == "quota_5h" else "%a %H:%M"
        message = _(f"{name} at {pct:.0f}%", f"{name} à {pct:.0f} %")
        if when:
            message += _(f", resets {fmt_date(when, fmt)}", f", reset {fmt_date(when, fmt)}")
        out.append((key, window, message))
    for period, name in (("today", _("Today's budget", "Budget du jour")),
                         ("week", _("This week's budget", "Budget de la semaine")),
                         ("month", _("This month's budget", "Budget du mois"))):
        budget = budget_for(cfg, period)
        value = spent(h, period, now) if budget else 0
        if budget and value >= budget:
            window = day_key(period_bounds(period, now)[0])
            out.append(("budget_" + period, window,
                        _(f"{name} passed: ${value:.2f} of {fmt_money(budget)}",
                          f"{name} dépassé : ${value:.2f} sur {fmt_money(budget)}")))
    return out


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
            h["alerts"] = state
            try:
                write_json(HISTORY, h)
            except OSError:
                return []  # could not note them: better silent than sent at every render
    for message in sent:
        notify(message)
    return sent
