"""Desktop notifications when a quota reaches the alert level, a budget is passed, a quota or the context will run
out soon at the current pace, or a quota that was nearly used up is available again."""

import datetime
import json
import os
import sys
import time

from .config import load_config, write_json
from .helpers import get
from .i18n import _, fmt_date, set_time_locale
from .paths import HISTORY, SELF, WINDOWS
from .project import effective_config, session_folder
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


def quota_names():
    return (("quota_5h", _("5h quota")), ("quota_7d", _("Weekly quota")))


def due_alerts(data, cfg, h, now):
    """[(key, window, message)] of the alerts that apply now, sent or not."""
    out = []
    level, ahead = setting_num(cfg, "alert_at"), setting_num(cfg, "alert_ahead")
    pace = cfg.get("alert_pace") or "sooner"
    points = history_points(h, data.get("session_id"), _point(data, now)) if ahead > 0 and pace != "window" else []
    for key, name in quota_names():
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
    sent, wait = [], False
    with locked(HISTORY + ".lock"):
        h = read_history()
        state = h.get("alerts") if isinstance(h.get("alerts"), dict) else {}
        for key, window, message in due_alerts(data, cfg, h, now):
            if state.get(key) != window:
                state[key] = window
                sent.append(message)
        changed = bool(sent)
        if reset_level(cfg) > 0:
            before = reset_notes(state)
            sent += due_resets(state, now, lambda _folder: True)
            note_resets(data, cfg, state, now)
            wait = should_wait(state, now)
            changed = changed or wait or reset_notes(state) != before
        if changed:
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
    if wait:
        try:
            wait_in_background()
        except OSError:
            pass  # the next render after the reset sends it
    return sent


# The reset alert ("5h quota available again"), when a quota's window that reached the alert_reset level resets.
# ccbar only runs as Claude Code draws the status line, and nothing may draw it at the reset. So a render that sees
# a quota at that level before its reset notes the reset in the alerts' state ("reset:quota_5h": {"at": resets_at,
# "folder": the session's}) and starts, when none runs, a ccbar that waits for it in the background
# (`ccbar reset-wait`, detached: a process of its own, no console, no pipe; it holds reset_lock() while it lives, so
# there is never more than one). It sends the alert at the reset. A render after the reset sends it too, when
# nothing did (the computer slept or restarted, the waiting ccbar was killed): whichever comes first takes the note
# out of the state, under the history's lock, so it is sent once whatever the number of sessions. More than LATE
# after the reset it is dropped: you are back by then, and the status line says it. Nothing runs anything from the
# config: the waiting ccbar is this ccbar, with no argument but its command.
LATE = 15 * 60
TICK = 60  # the waiting ccbar looks at the clock (and the state) this often: a sleep that counts no suspend
RESPAWN = 10 * 60  # a waiting ccbar is started at most this often (one that cannot start is not retried each render)
MAX_WAIT = 8 * 86400  # and it never lives longer, whatever the state says


def reset_level(cfg):
    """The quota level from which a window's reset sends an alert; 0 when that alert is off."""
    return setting_num(cfg, "alert_reset") if cfg.get("alerts") else 0


def reset_lock():
    return os.path.join(os.path.dirname(HISTORY), "reset-wait.lock")


def reset_notes(state):
    return {k: v for k, v in state.items() if k.startswith("reset:")}


def note_resets(data, cfg, state, now):
    """Note in `state` the reset of each quota at the alert_reset level, while it is to come. A note stays as it is
    while its reset is the same (to the minute)."""
    level = reset_level(cfg)
    for key in QUOTA_WINDOWS:
        path, span = QUOTA_WINDOWS[key][0], QUOTA_WINDOWS[key][1]
        try:
            pct, resets = float(get(data, path + ".used_percentage")), float(get(data, path + ".resets_at"))
        except (TypeError, ValueError):
            continue
        if level <= 0 or pct < level or not now < resets <= now + span + 3600:  # passed, or not a reset time
            continue
        note = state.get("reset:" + key)
        if isinstance(note, dict) and note_time(note) is not None and int(note_time(note) // 60) == int(resets // 60):
            continue
        folder = session_folder(data)
        state["reset:" + key] = {"at": resets, "folder": folder if isinstance(folder, str) else None}


def note_time(note):
    try:
        at = float(note.get("at"))
    except (AttributeError, TypeError, ValueError):
        return None
    return at if at == at else None  # not NaN


def due_resets(state, now, enabled):
    """The messages of the noted resets that came, taken out of `state`: sent when the alert is on for the folder
    the note came from (`enabled(folder)`) and the reset is at most LATE ago."""
    out = []
    for key, name in quota_names():
        note = state.get("reset:" + key)
        if note is None:
            continue
        at = note_time(note)
        if at is not None and now < at:
            continue
        del state["reset:" + key]
        if at is None or now - at > LATE or not enabled(note.get("folder")):
            continue
        try:
            when = fmt_date(datetime.datetime.fromtimestamp(at), "%H:%M" if key == "quota_5h" else "%a %H:%M")
        except (OverflowError, OSError, ValueError):
            continue
        out.append(_("{name} available again: it reset at {when}", name=name, when=when))
    return out


def should_wait(state, now):
    """Whether to start a ccbar that waits for the noted resets: one is to come, none waits, and none was started
    in the last RESPAWN seconds. Notes the start in `state`."""
    if not any(note_time(v) for v in reset_notes(state).values()) or not can_wait():
        return False
    started = state.get("reset_wait")
    if isinstance(started, (int, float)) and 0 <= now - started < RESPAWN:
        return False
    lock = try_lock(reset_lock())
    if lock is None:  # one waits
        return False
    release(lock)
    state["reset_wait"] = now
    return True


def can_wait():
    """Whether ccbar can start a copy of itself to wait in the background: the Python that runs it and its file."""
    return bool(sys.executable) and os.path.exists(SELF)


def wait_in_background():
    """Start `ccbar reset-wait`, detached: it outlives the render and Claude Code, with no console window and no
    pipe that Claude Code would wait on."""
    import subprocess
    kw = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if WINDOWS:
        kw["creationflags"] = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    else:
        kw["start_new_session"] = True  # out of Claude Code's process group and terminal
    subprocess.Popen([sys.executable, SELF, "reset-wait"], **kw)


def try_lock(path, wait=0.0, sleep=None):
    """An exclusive lock on `path`, tried for `wait` seconds: the open file, or None when another process holds it
    (or the platform has no lock)."""
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        f = open(path, "a+")
    except OSError:
        return None
    for i in range(max(1, int(wait * 10) + 1)):
        try:
            if WINDOWS:
                import msvcrt
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return f
        except ImportError:
            break
        except OSError:
            if i * 0.1 < wait:
                (sleep or time.sleep)(0.1)
    f.close()
    return None


def release(f):
    if f.closed:  # already released (Windows cannot seek a closed file)
        return
    if WINDOWS:
        import msvcrt
        try:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        except OSError:
            pass
    f.close()  # closing releases the lock


def cmd_reset_wait(_args):
    """`ccbar reset-wait`, which a render starts (wait_in_background): wait for the noted resets and send their
    alerts. Leaves at once when another one waits."""
    set_time_locale()
    lock = try_lock(reset_lock(), wait=2)  # the render that started it may still be testing the lock
    if lock is None:
        return
    try:
        wait_for_resets()
    finally:
        release(lock)


def wait_for_resets(clock=None, sleep=None):
    """Send each noted reset's alert as it comes; return once none is left to come (the alert turned off takes
    them out), the history is gone, or after MAX_WAIT. The clock is read again every TICK seconds, so a computer
    that slept sends it as it wakes up."""
    clock, sleep = clock or time.time, sleep or time.sleep
    start = clock()
    while clock() - start < MAX_WAIT:
        now = clock()
        with locked(HISTORY + ".lock"):
            if not os.path.isfile(HISTORY):
                return
            h = read_history()
            state = h.get("alerts") if isinstance(h.get("alerts"), dict) else {}
            notes = reset_notes(state)
            levels = {}

            def enabled(folder):
                if folder not in levels:
                    try:
                        cfg = effective_config(folder)[0] if folder else load_config()
                    except Exception:
                        cfg = {}
                    levels[folder] = reset_level(cfg) > 0
                return levels[folder]
            sent = due_resets(state, now, enabled)
            for key, note in list(state.items()):
                if key.startswith("reset:") and not enabled(note.get("folder") if isinstance(note, dict) else None):
                    del state[key]  # the alert was turned off: never sent
            pending = [note_time(v) for v in reset_notes(state).values()]
            if notes != reset_notes(state):
                h["alerts"] = state
                try:
                    write_json(HISTORY, h)
                except OSError:
                    return
        for message in sent:
            notify(message)
        if not pending:
            return
        sleep(max(1, min(min(pending) - now, TICK)))
