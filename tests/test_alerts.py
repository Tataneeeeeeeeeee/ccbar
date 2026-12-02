"""Desktop alerts: a quota reaching the alert level, a budget passed; once per window."""
import base64
import json
import os
import subprocess
import sys
import unittest
from unittest import mock

from .helpers import NOW, SCRIPT, ccbar, isolated
from .test_usage import session

ON = {"alerts": True, "alert_at": 90}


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
                subprocess.run([sys.executable, SCRIPT, "render"], input=payload, text=True,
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
