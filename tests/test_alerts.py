"""Desktop alerts: a quota reaching the alert level, a budget passed, a quota or the context full soon at this pace;
once per window."""
import base64
import json
import os
import subprocess
import sys
import unittest
from unittest import mock

from .helpers import NOW, RUN, ccbar, isolated, load
from .test_context_forecast import climb
from .test_usage import session

ON = {"alerts": True, "alert_at": 90}
AHEAD = {"alerts": True, "alert_at": 90, "alert_ahead": 30}
H = 3600


def quota_data(sid="a", cost=1.0, q5=50, q7=20, resets5=NOW + 3600, resets7=NOW + 3 * 86400):
    d = session(sid, cost)
    d["rate_limits"] = {"five_hour": {"used_percentage": q5, "resets_at": resets5},
                        "seven_day": {"used_percentage": q7, "resets_at": resets7}}
    return d


class Alerts(unittest.TestCase):
    def setUp(self):
        cm = isolated()
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)
        p = mock.patch.object(ccbar, "notify")
        self.notify = p.start()
        self.addCleanup(p.stop)

    def check(self, data, cfg=ON, now=NOW):
        ccbar.record_usage(data, now)
        return ccbar.check_alerts(data, cfg, now)

    def test_quota_once_per_window(self):
        self.assertEqual(self.check(quota_data(q5=89)), [])
        self.assertEqual(self.check(quota_data(q5=91)), ["5h quota at 91%, resets 15:00"])
        self.assertEqual(self.check(quota_data(q5=97)), [])  # same window
        self.assertEqual(self.check(quota_data(sid="b", q5=97)), [])  # another session, same window
        later = quota_data(q5=92, resets5=NOW + 6 * 3600)
        self.assertEqual(self.check(later, now=NOW + 5 * 3600), ["5h quota at 92%, resets 20:00"])  # new window
        self.notify.assert_has_calls([mock.call("5h quota at 91%, resets 15:00"),
                                      mock.call("5h quota at 92%, resets 20:00")])

    def test_weekly_quota_and_level(self):
        msgs = self.check(quota_data(q7=75), dict(ON, alert_at=70))
        self.assertEqual(msgs, ["Weekly quota at 75%, resets Sat 14:00"])

    def test_budgets(self):
        cfg = dict(ON, budget_day=2, budget_week=100)
        self.assertEqual(self.check(quota_data(cost=1.5), cfg), [])
        self.assertEqual(self.check(quota_data(cost=2.25), cfg), ["Today's budget passed: $2.25 of $2"])
        self.assertEqual(self.check(quota_data(cost=3), cfg), [])
        tomorrow = quota_data(sid="b", cost=2.5)
        self.assertEqual(self.check(tomorrow, cfg, now=NOW + 86400), ["Today's budget passed: $2.50 of $2"])

    def test_off(self):
        for cfg in ({"alerts": False, "alert_at": 90}, {}, {"alerts": True, "alert_at": 0}):
            self.assertEqual(self.check(quota_data(q5=99), cfg), [])
        self.assertEqual(self.check(quota_data(sid="sample", q5=99)), [])
        self.notify.assert_not_called()

    def test_missing_or_odd_values(self):
        self.assertEqual(self.check(session("a", 1)), [])
        self.assertEqual(self.check(quota_data(q5="x")), [])
        self.assertEqual(self.check(quota_data(q5=95, resets5=None)), ["5h quota at 95%"])


class Ahead(unittest.TestCase):
    """alert_ahead: a quota or the context full within so many minutes at the current pace."""
    def setUp(self):
        cm = isolated()
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)
        p = mock.patch.object(ccbar, "notify")
        self.notify = p.start()
        self.addCleanup(p.stop)

    def check(self, data, cfg=AHEAD, now=NOW):
        ccbar.record_usage(data, now)
        return ccbar.check_alerts(data, cfg, now)

    def test_5h_quota_once_per_window(self):
        # 4h into the window, reset in 1h: 88% is 22%/h, full in 33 min; 89% is full in 30 min
        self.assertEqual(self.check(quota_data(q5=88)), [])
        self.assertEqual(self.check(quota_data(q5=89)), ["5h quota full in ~30 min at this pace (89% now)"])
        self.assertEqual(self.check(quota_data(q5=89.5)), [])  # same window
        self.assertEqual(self.check(quota_data(sid="b", q5=89.5)), [])  # another session, same window
        self.assertEqual(self.check(quota_data(q5=91)), ["5h quota at 91%, resets 15:00"])  # the level's, once
        later = quota_data(q5=89, resets5=NOW + 6 * H)  # the next window, at the same pace
        self.assertEqual(self.check(later, now=NOW + 5 * H), ["5h quota full in ~30 min at this pace (89% now)"])

    def test_weekly_quota_and_lead_time(self):
        # 6 days into the week, reset in a day: 99% is full in 1h27
        data = quota_data(q7=99, resets7=NOW + 86400)
        self.assertEqual(self.check(data, dict(AHEAD, alert_at=0)), [])
        self.assertEqual(self.check(data, dict(AHEAD, alert_at=0, alert_ahead=90)),
                         ["Weekly quota full in ~1h27 at this pace (99% now)"])

    def test_the_level_alert_comes_first(self):
        # full in 5 min, but at 98% the level's alert says it
        self.assertEqual(self.check(quota_data(q5=98), dict(AHEAD, alert_ahead=60)), ["5h quota at 98%, resets 15:00"])

    def test_nothing_without_a_known_pace(self):
        cases = {
            "off": (quota_data(q5=89), dict(AHEAD, alert_ahead=0)),
            "alerts off": (quota_data(q5=89), dict(AHEAD, alerts=False)),
            "not a number": (quota_data(q5=89), dict(AHEAD, alert_ahead="x")),
            "window just started": (quota_data(q5=60, resets5=NOW + 5 * H - 600), AHEAD),
            "nothing used, no pace": (quota_data(q5=0, resets5=NOW + 60), AHEAD),
            "full after the reset": (quota_data(q5=50), AHEAD),
            "no reset time": (quota_data(q5=89, resets5=None), AHEAD),
            "reset passed": (quota_data(q5=89, resets5=NOW - 60), AHEAD),
            "already full": (quota_data(q5=100), dict(AHEAD, alert_at=0)),
            "odd value": (quota_data(q5="x"), AHEAD),
            "no quotas": (session("a", 1), AHEAD),
        }
        for name, (data, cfg) in cases.items():
            with self.subTest(name):
                self.assertEqual(self.check(data, cfg), [])
        self.notify.assert_not_called()

    def context(self, sid, points, pct, now=NOW):
        h = ccbar.read_history()
        h["sessions"][sid] = {"cost": 1, "seen": now, "points": points}
        ccbar.write_json(ccbar.HISTORY, h)
        data = {"session_id": sid, "context_window": {"used_percentage": pct}}
        return ccbar.check_alerts(data, AHEAD, now)

    def test_context(self):
        # 2% a minute, 80% now: full in 10 min
        self.assertEqual(self.context("a", climb(60, 2, 10), 80), ["Context full in ~10 min at this pace (80% now)"])
        self.assertEqual(self.context("a", climb(62, 2, 10), 82), [])  # once
        self.assertEqual(self.context("b", climb(60, 2, 10), 80), ["Context full in ~10 min at this pace (80% now)"])
        # compacted 20 minutes ago, then climbing again: a new window
        points = climb(70, 2, 10, end=NOW - 20 * 60) + climb(30, 2.5, 20)
        self.assertEqual(self.context("a", points, 80), ["Context full in ~8 min at this pace (80% now)"])
        # hours later, the compaction has left the points: still the same window
        self.assertEqual(self.context("a", climb(60, 2, 10, end=NOW + 4 * H), 80, now=NOW + 4 * H), [])

    def test_context_too_little_data(self):
        cases = {
            "no history": [],
            "under 3 minutes": climb(70, 2, 2),
            "flat": climb(70, 0, 10),
            "full in more than 30 min": climb(40, 1, 10),
        }
        for name, points in cases.items():
            with self.subTest(name):
                live = points[-1][1] + 2 if points else 70
                self.assertEqual(self.context("a", points, live), [])
        self.assertEqual(self.context("a", climb(60, 2, 10), None), [])  # no live value

    def test_forgotten_sessions_leave_the_state(self):
        self.context("a", climb(60, 2, 10), 80)
        h = ccbar.read_history()
        del h["sessions"]["a"]
        ccbar.write_json(ccbar.HISTORY, h)
        self.context("b", climb(60, 2, 10), 80)
        self.assertEqual(sorted(ccbar.read_history()["alerts"]), ["ahead_context:b"])

    def test_in_french(self):
        fr = load("ccbar_alerts_fr", {"CCBAR_LANG": "fr"})
        with isolated(fr), mock.patch.object(fr, "notify"):
            data = quota_data(q5=89)
            fr.record_usage(data, NOW)
            self.assertEqual(fr.check_alerts(data, AHEAD, NOW),
                             ["Quota 5h plein dans ~30 min à ce rythme (89 % maintenant)"])
            sessions = {"a": {"cost": 1, "seen": NOW, "points": climb(60, 2, 10)}}
            fr.write_json(fr.HISTORY, {"days": {}, "sessions": sessions})
            data = {"session_id": "a", "context_window": {"used_percentage": 80}}
            self.assertEqual(fr.check_alerts(data, AHEAD, NOW),
                             ["Contexte plein dans ~10 min à ce rythme (80 % maintenant)"])

    def test_a_setting(self):
        self.assertEqual(ccbar.DEFAULT_CONFIG["alert_ahead"], 30)
        self.assertIn("alert_ahead", [k for k, _f in ccbar.GLOBAL_FIELDS])
        self.assertIn("alert_ahead", ccbar.PERSONAL)  # yours, whatever the layout


@mock.patch.object(ccbar, "WINDOWS", False)
class Notifier(unittest.TestCase):
    def test_linux(self):
        with mock.patch.object(sys, "platform", "linux"), mock.patch("shutil.which", lambda c: "/usr/bin/" + c):
            self.assertEqual(ccbar.notifier("hi"), ["notify-send", "-a", "ccbar", "ccbar", "hi"])

    def test_macos(self):
        with mock.patch.object(sys, "platform", "darwin"), mock.patch("shutil.which", lambda c: "/usr/bin/" + c):
            cmd = ccbar.notifier('Budget "du jour" dépassé')
        self.assertEqual(cmd[:2], ["osascript", "-e"])
        self.assertEqual(cmd[2], 'display notification "Budget \\"du jour\\" dépassé" with title "ccbar"')

    def test_nothing_available(self):
        with mock.patch.object(sys, "platform", "linux"), mock.patch("shutil.which", lambda c: None):
            self.assertIsNone(ccbar.notifier("hi"))
            ccbar.notify("hi")  # no error

    @unittest.skipIf(os.name == "nt", "the fake notifiers are shell scripts")
    def test_render_sends_it(self):
        """ccbar render runs notify-send (a fake one here) once, the doctor's run never."""
        with isolated():
            bindir = os.path.join(ccbar.CONF_DIR, "bin")
            os.makedirs(bindir)
            log = os.path.join(ccbar.CONF_DIR, "notified")
            for name, arg in (("notify-send", "$4"), ("osascript", "$2")):  # Linux, macOS
                with open(os.path.join(bindir, name), "w") as f:
                    f.write(f'#!/bin/sh\necho "{arg}" >> {log}\n')
                os.chmod(os.path.join(bindir, name), 0o755)
            ccbar.write_json(ccbar.CONF_PATH, dict(ccbar.DEFAULT_CONFIG, alerts=True))
            env = dict(os.environ, CCBAR_HOME=ccbar.CONF_DIR, PATH=bindir + os.pathsep + os.environ["PATH"])
            payload = json.dumps(quota_data(q5=93))
            for extra in ({"CCBAR_DOCTOR": "1"}, {}, {}):
                subprocess.run([*RUN, "render"], input=payload, text=True,
                               env=dict(env, **extra), capture_output=True, timeout=30)
            for _ in range(50):
                if os.path.exists(log):
                    break
                subprocess.run(["sleep", "0.1"])
            with open(log) as f:
                lines = f.read().splitlines()
        self.assertEqual(len(lines), 1)
        self.assertIn("5h quota at 93%, resets 15:00", lines[0])


@mock.patch.object(ccbar, "WINDOWS", True)
class WindowsToast(unittest.TestCase):
    def test_command(self):
        with mock.patch("shutil.which", lambda c: "C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe"
                        if c == "powershell" else None):
            cmd = ccbar.notifier('5h quota at 91% "; Remove-Item C:\\ -Recurse #')
        self.assertTrue(cmd[0].endswith("powershell.exe"))
        self.assertEqual(cmd[1:6], ["-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-EncodedCommand"])
        script = base64.b64decode(cmd[6]).decode("utf-16-le")
        self.assertEqual(script, ccbar.TOAST)
        self.assertIn("$env:CCBAR_MESSAGE", script)
        self.assertNotIn("Remove-Item", " ".join(cmd))  # the message is never part of the command

    def test_no_powershell(self):
        with mock.patch("shutil.which", lambda c: None):
            self.assertIsNone(ccbar.notifier("hi"))

    def test_notify(self):
        with mock.patch.object(ccbar, "notifier", return_value=["powershell"]), \
                mock.patch("subprocess.Popen") as popen:
            ccbar.notify("Today's budget passed: $21.30 of $20")
        kw = popen.call_args.kwargs
        self.assertEqual(kw["env"]["CCBAR_MESSAGE"], "Today's budget passed: $21.30 of $20")
        self.assertEqual(kw["creationflags"], 0x08000000)  # no console window
        self.assertNotIn("start_new_session", kw)


if __name__ == "__main__":
    unittest.main()
