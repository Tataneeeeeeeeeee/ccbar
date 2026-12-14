"""The reset alert: "5h quota available again" when a quota's window that reached the alert_reset level resets. A
render notes the reset and starts one ccbar that waits for it in the background; whichever of it and a render after
the reset comes first sends it, once."""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

from .helpers import NOW, RUN, ccbar, isolated, load
from .test_alerts import quota_data

ON = {"alerts": True, "alert_at": 90, "alert_reset": 90}
H = 3600
RESET = NOW + H  # quota_data's 5h reset: 15:00
BACK = "5h quota available again: it reset at 15:00"


class Clock:
    """A fake clock, moved by its fake sleep."""

    def __init__(self, now=NOW, jumps=()):
        self.now, self.sleeps, self.jumps = now, [], list(jumps)

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += self.jumps.pop(0) if self.jumps else seconds


class Base(unittest.TestCase):
    def setUp(self):
        cm = isolated()
        self.tmp = cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)
        self.notify = self.patch("notify")
        self.spawn = self.patch("wait_in_background")

    def patch(self, name, **kw):
        p = mock.patch.object(ccbar, name, **kw)
        self.addCleanup(p.stop)
        return p.start()

    def check(self, data, cfg=ON, now=NOW):
        ccbar.record_usage(data, now)
        return ccbar.check_alerts(data, cfg, now)

    def state(self):
        return ccbar.read_history().get("alerts", {})

    def notes(self):
        return {k: v for k, v in self.state().items() if k.startswith("reset:")}


class Render(Base):
    """What the renders do: note the reset, start the waiting ccbar, send the alert after the reset if it did not."""

    def test_noted_at_the_level_then_sent_once_after_the_reset(self):
        self.assertEqual(self.check(quota_data(q5=89)), [])
        self.assertEqual(self.notes(), {})
        self.assertEqual(self.check(quota_data(q5=95)), ["5h quota at 95%, resets 15:00"])
        self.assertEqual(self.notes(), {"reset:quota_5h": {"at": RESET, "folder": None}})
        self.spawn.assert_called_once_with()
        self.assertEqual(self.check(quota_data(q5=100), now=RESET - 60), [])  # limited: still the same reset
        # Claude Code's next refresh, with the same (stale) data: the reset has passed
        self.assertEqual(self.check(quota_data(q5=100), now=RESET + 30), [BACK])
        self.assertEqual(self.notes(), {})
        for sid in ("a", "b"):  # never again, whatever the session
            self.assertEqual(self.check(quota_data(sid=sid, q5=100), now=RESET + 90), [])
        fresh = quota_data(q5=3, resets5=RESET + 5 * H)  # the new window
        self.assertEqual(self.check(fresh, now=RESET + 120), [])
        self.assertEqual(self.notes(), {})
        self.notify.assert_has_calls([mock.call("5h quota at 95%, resets 15:00"), mock.call(BACK)])
        self.assertEqual(self.notify.call_count, 2)

    def test_the_weekly_quota(self):
        data = quota_data(q7=100, resets7=NOW + 3 * 86400)
        self.assertEqual(self.check(data, dict(ON, alert_at=0)), [])
        self.assertEqual(self.check(data, dict(ON, alert_at=0), now=NOW + 3 * 86400 + 60),
                         ["Weekly quota available again: it reset at Sat 14:00"])

    def test_its_own_level(self):
        """alert_reset is its own level: the limit only, or lower than the alert level."""
        self.check(quota_data(q5=95), dict(ON, alert_reset=100))
        self.assertEqual(self.notes(), {})
        self.check(quota_data(q5=100), dict(ON, alert_reset=100))
        self.assertIn("reset:quota_5h", self.notes())
        self.check(quota_data(q7=60), dict(ON, alert_at=0, alert_reset=50))
        self.assertIn("reset:quota_7d", self.notes())

    def test_off(self):
        for cfg in (dict(ON, alert_reset=0), dict(ON, alerts=False), dict(ON, alert_reset="x"), {"alerts": True}):
            with self.subTest(cfg):
                self.check(quota_data(q5=100), cfg)
                self.assertEqual(self.notes(), {})
        self.spawn.assert_not_called()
        self.check(quota_data(q5=100))
        self.assertEqual(self.check(quota_data(q5=100), dict(ON, alert_reset=0), now=RESET + 30), [])  # turned off
        self.assertEqual(self.check(quota_data(sid="sample", q5=100), now=RESET + 30), [])  # the sample data

    def test_the_window_rolled_while_nothing_ran(self):
        """Hours after the reset, you are back and the status line says it: no alert, and the note goes."""
        self.check(quota_data(q5=100))
        self.assertEqual(self.check(quota_data(q5=100), now=RESET + ccbar.LATE + 1), [])
        self.assertEqual(self.notes(), {})
        self.assertEqual(self.check(quota_data(q5=100), now=RESET + ccbar.LATE - 1), [])  # nothing left to send
        later = quota_data(q5=97, resets5=RESET + 10 * H)
        self.check(later, now=RESET + 6 * H)  # a later window at the level: noted again
        self.assertEqual(self.notes()["reset:quota_5h"]["at"], RESET + 10 * H)
        self.assertEqual(self.check(later, now=RESET + 10 * H + 5), [BACK.replace("15:00", "01:00")])

    def test_only_resets_to_come(self):
        cases = {
            "passed": quota_data(q5=100, resets5=NOW - 60),
            "no reset time": quota_data(q5=100, resets5=None),
            "not a time": quota_data(q5=100, resets5="soon"),
            "too far for a 5h window": quota_data(q5=100, resets5=NOW + 30 * 86400),
            "not a number": quota_data(q5="x"),
        }
        for name, data in cases.items():
            with self.subTest(name):
                self.check(data)
                self.assertEqual(self.notes(), {})
        self.spawn.assert_not_called()

    def test_the_same_reset_to_the_minute(self):
        self.check(quota_data(q5=100, resets5=RESET + 10))
        self.check(quota_data(q5=100, resets5=RESET + 40))  # Claude Code's time moved by seconds: the same reset
        self.assertEqual(self.notes()["reset:quota_5h"]["at"], RESET + 10)

    def test_odd_notes(self):
        h = ccbar.read_history()
        h["alerts"] = {"reset:quota_5h": "x", "reset:quota_7d": {"at": "nan"}}
        ccbar.write_json(ccbar.HISTORY, h)
        self.assertEqual(self.check(quota_data(q5=10)), [])
        self.assertEqual(self.notes(), {})

    def test_in_french(self):
        fr = load("ccbar_reset_fr", {"CCBAR_LANG": "fr"})
        with isolated(fr), mock.patch.object(fr, "notify"):
            data = quota_data(q5=100)
            fr.check_alerts(data, ON, NOW)
            self.assertEqual(fr.check_alerts(data, ON, RESET + 30), ["Quota 5h de nouveau disponible : reset à 15:00"])

    def test_a_setting(self):
        self.assertEqual(ccbar.DEFAULT_CONFIG["alert_reset"], 90)
        self.assertIn("alert_reset", [k for k, _f in ccbar.GLOBAL_FIELDS])
        self.assertIn("alert_reset", ccbar.PERSONAL)  # yours, whatever the layout
        self.assertEqual(ccbar.setting_value("alert_reset", 0), "off")
        self.assertEqual(ccbar.setting_value("alert_reset", 100), "100 %")


class OneWaits(Base):
    """Never more than one ccbar waiting: renders start one only when none holds the lock, at most every RESPAWN."""

    def test_many_renders_and_sessions_start_one(self):
        for i in range(30):
            self.check(quota_data(sid="abc"[i % 3], q5=95 + i % 5), now=NOW + i * 10)
        self.spawn.assert_called_once_with()

    def test_none_while_one_waits(self):
        self.check(quota_data(q5=100))
        lock = ccbar.try_lock(ccbar.reset_lock())  # as the waiting ccbar holds it
        self.addCleanup(ccbar.release, lock)
        self.check(quota_data(q5=100), now=NOW + ccbar.RESPAWN + 1)
        self.assertEqual(self.spawn.call_count, 1)
        ccbar.release(lock)  # it died (the computer restarted): the next render starts another
        self.check(quota_data(q5=100), now=NOW + ccbar.RESPAWN + 2)
        self.assertEqual(self.spawn.call_count, 2)

    def test_one_that_cannot_start_is_not_retried_at_each_render(self):
        self.spawn.side_effect = OSError("no python")
        for i in range(5):
            self.check(quota_data(q5=100), now=NOW + i * 60)
        self.assertEqual(self.spawn.call_count, 1)
        self.assertEqual(self.check(quota_data(q5=100), now=RESET + 1), [BACK])  # the render sends it

    def test_where_ccbar_cannot_start_itself(self):
        with mock.patch.object(ccbar, "can_wait", return_value=False):
            self.check(quota_data(q5=100))
            self.spawn.assert_not_called()
            self.assertEqual(self.check(quota_data(q5=100), now=RESET + 1), [BACK])

    def test_the_lock(self):
        path = ccbar.reset_lock()
        first = ccbar.try_lock(path)
        self.assertIsNotNone(first)
        sleeps = []
        self.assertIsNone(ccbar.try_lock(path, wait=0.3, sleep=sleeps.append))  # tried for 0.3 s
        self.assertEqual(len(sleeps), 3)
        ccbar.release(first)
        again = ccbar.try_lock(path)
        self.assertIsNotNone(again)
        ccbar.release(again)

    def test_a_second_waiting_ccbar_leaves(self):
        lock = ccbar.try_lock(ccbar.reset_lock())
        self.addCleanup(ccbar.release, lock)
        with mock.patch.object(ccbar, "wait_for_resets") as wait, mock.patch.object(ccbar.time, "sleep"):
            ccbar.cmd_reset_wait([])
        wait.assert_not_called()
        ccbar.release(lock)
        with mock.patch.object(ccbar, "wait_for_resets") as wait:
            ccbar.cmd_reset_wait([])
        wait.assert_called_once_with()
        again = ccbar.try_lock(ccbar.reset_lock())  # it let it go
        self.assertIsNotNone(again)
        ccbar.release(again)


class Waiting(Base):
    """wait_for_resets, the waiting ccbar's loop, on a fake clock."""

    def note(self, at=RESET, folder=None, **notes):
        h = ccbar.read_history()
        h.setdefault("alerts", {})["reset:quota_5h"] = {"at": at, "folder": folder}
        for key, value in notes.items():
            h["alerts"]["reset:" + key] = value
        ccbar.write_json(ccbar.HISTORY, h)
        ccbar.write_json(ccbar.CONF_PATH, dict(ccbar.DEFAULT_CONFIG, alerts=True))

    def test_sends_it_at_the_reset_then_leaves(self):
        self.note()
        clock = Clock(NOW)
        ccbar.wait_for_resets(clock, clock.sleep)
        self.notify.assert_called_once_with(BACK)
        self.assertTrue(all(0 < s <= ccbar.TICK for s in clock.sleeps))  # never sleeps long
        self.assertTrue(RESET <= clock.now < RESET + ccbar.TICK)
        self.assertEqual(self.notes(), {})

    def test_both_quotas_in_one(self):
        self.note(quota_7d={"at": RESET + 2 * H, "folder": None})
        clock = Clock(NOW)
        ccbar.wait_for_resets(clock, clock.sleep)
        self.assertEqual(self.notify.call_args_list,
                         [mock.call(BACK), mock.call("Weekly quota available again: it reset at Wed 17:00")])

    def test_a_render_sent_it_first(self):
        self.note()
        self.assertEqual(self.check(quota_data(q5=100), dict(ON, alert_at=0), now=RESET + 1), [BACK])
        clock = Clock(RESET + 2)
        ccbar.wait_for_resets(clock, clock.sleep)
        self.notify.assert_called_once_with(BACK)  # the render's, never twice
        self.assertEqual(clock.sleeps, [])

    def test_the_computer_slept(self):
        """The clock is read again at each tick: a computer that sleeps past the reset sends it as it wakes up,
        unless that is more than LATE after it."""
        self.note()
        clock = Clock(NOW, jumps=[H + 5 * 60])  # asleep for an hour, 5 minutes past the reset
        ccbar.wait_for_resets(clock, clock.sleep)
        self.notify.assert_called_once_with(BACK)
        self.notify.reset_mock()
        self.note()
        clock = Clock(NOW, jumps=[3 * H])  # asleep until long after it
        ccbar.wait_for_resets(clock, clock.sleep)
        self.notify.assert_not_called()
        self.assertEqual(self.notes(), {})

    def test_turned_off_while_it_waits(self):
        self.note()
        ccbar.write_json(ccbar.CONF_PATH, dict(ccbar.DEFAULT_CONFIG, alerts=True, alert_reset=0))
        clock = Clock(NOW)
        ccbar.wait_for_resets(clock, clock.sleep)
        self.notify.assert_not_called()
        self.assertEqual(clock.sleeps, [])  # left at once
        self.assertEqual(self.notes(), {})

    def test_a_folder_with_its_own_settings(self):
        folder = os.path.join(self.tmp, "proj")
        os.makedirs(folder)
        ccbar.write_json(os.path.join(folder, ".ccbar.json"), {"alerts": False})
        self.note(folder=folder)
        clock = Clock(NOW)
        ccbar.wait_for_resets(clock, clock.sleep)
        self.notify.assert_not_called()

    def test_the_history_is_gone(self):
        self.note()
        clock = Clock(NOW)

        def sleep(seconds):
            os.remove(ccbar.HISTORY)
            clock.sleep(seconds)
        ccbar.wait_for_resets(clock, sleep)
        self.notify.assert_not_called()

    def test_never_forever(self):
        self.note(at=NOW + 30 * 86400)  # not something a render notes, but a hand-edited history could have it
        clock = Clock(NOW)
        with mock.patch.object(ccbar, "MAX_WAIT", 10 * ccbar.TICK):
            ccbar.wait_for_resets(clock, clock.sleep)
        self.assertEqual(len(clock.sleeps), 10)
        self.notify.assert_not_called()


class Spawn(unittest.TestCase):
    """The real wait_in_background (isolated() replaces it)."""

    def test_detached(self):
        with mock.patch.object(subprocess, "Popen") as popen, mock.patch.object(ccbar, "WINDOWS", False):
            ccbar.wait_in_background()
        args, kw = popen.call_args
        self.assertEqual(args[0], [sys.executable, ccbar.SELF, "reset-wait"])  # nothing from the config
        self.assertTrue(kw["start_new_session"])
        for stream in ("stdin", "stdout", "stderr"):  # no pipe Claude Code would wait on
            self.assertEqual(kw[stream], subprocess.DEVNULL)
        with mock.patch.object(subprocess, "Popen") as popen, mock.patch.object(ccbar, "WINDOWS", True):
            ccbar.wait_in_background()
        self.assertEqual(popen.call_args[1]["creationflags"], 0x208)  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
        self.assertNotIn("start_new_session", popen.call_args[1])

    def test_can_wait(self):
        self.assertTrue(ccbar.can_wait())
        with mock.patch.object(ccbar, "SELF", "/nowhere/ccbar.py"):
            self.assertFalse(ccbar.can_wait())


class EndToEnd(unittest.TestCase):
    """ccbar render, run as Claude Code runs it, starts a real ccbar that waits for the reset (3 seconds away) and
    sends the alert with the platform's notifier (a fake one here), once, then leaves."""

    def test_render_then_the_waiting_ccbar(self):
        with tempfile.TemporaryDirectory(prefix="ccbar-test-") as tmp:
            home, bindir, log = os.path.join(tmp, "ccbar"), os.path.join(tmp, "bin"), os.path.join(tmp, "notified")
            os.makedirs(home)
            os.makedirs(bindir)
            if os.name == "nt":  # the toast's PowerShell: the message is in CCBAR_MESSAGE
                with open(os.path.join(bindir, "powershell.cmd"), "w") as f:
                    f.write(f'@echo %CCBAR_MESSAGE%>>"{log}"\r\n')
            else:
                for name in ("notify-send", "osascript"):  # Linux, macOS
                    with open(os.path.join(bindir, name), "w") as f:
                        f.write(f'#!/bin/sh\necho "$CCBAR_MESSAGE" >> "{log}"\n')
                    os.chmod(os.path.join(bindir, name), 0o755)
            with open(os.path.join(home, "config.json"), "w") as f:
                json.dump(dict(ccbar.DEFAULT_CONFIG, alerts=True, alert_at=0), f)
            env = dict(os.environ, CCBAR_HOME=home, CCBAR_LANG="en", PATH=bindir + os.pathsep + os.environ["PATH"])
            resets = time.time() + 3
            for sid in ("a", "b", "a"):
                data = quota_data(sid=sid, q5=100, resets5=resets)
                subprocess.run([*RUN, "render"], input=json.dumps(data), text=True, env=env, capture_output=True,
                               timeout=30)
            lines = []
            for _ in range(200):  # 20 s at most
                time.sleep(0.1)
                if os.path.exists(log):
                    with open(log) as f:
                        lines = f.read().split("\n")
                    if any("available again" in line for line in lines):
                        break
            lock = None
            for _ in range(50):  # it leaves, letting its lock go
                lock = ccbar.try_lock(os.path.join(home, "reset-wait.lock"))
                if lock:
                    ccbar.release(lock)
                    break
                time.sleep(0.1)
            time.sleep(0.5)
            with open(log) as f:
                lines = [line.strip() for line in f.read().split("\n") if line.strip()]
        self.assertEqual([line for line in lines if "available again" in line],
                         ["5h quota available again: it reset at " + time.strftime("%H:%M", time.localtime(resets))])
        self.assertIsNotNone(lock)


if __name__ == "__main__":
    unittest.main()
