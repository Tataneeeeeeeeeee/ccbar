"""The update element: ⇡ ccbar X when a newer release exists, from a check in the background once a day."""
import json
import os
import sys
import unittest
from unittest import mock

from .helpers import NOW, ccbar, isolated, plain, render

DAY = 86400


def element(**opts):
    return {"lines": [ccbar.make_line([dict({"type": "update"}, **opts)])]}


class Update(unittest.TestCase):
    def setUp(self):
        cm = isolated()
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)
        self.spawn = ccbar.check_in_background  # the mock isolated() put there
        for name, value in (("managed_by", None), ("is_git_checkout", False)):
            p = mock.patch.object(ccbar, name, return_value=value)
            p.start()
            self.addCleanup(p.stop)

    def state(self, **state):
        ccbar.write_json(ccbar.UPDATE_CHECK, state)

    def shown(self, **opts):
        return plain(render(element(**opts), 80, data=ccbar.sample_data())).strip()

    def test_sample(self):
        major, minor = ccbar.parse_version(ccbar.__version__)[:2]
        self.assertEqual(plain(render(element(), 80)).strip(), f"⇡ ccbar {major}.{minor + 1}.0")

    def test_a_newer_release(self):
        self.state(checked=NOW - 3600, latest="99.1.0")
        self.assertEqual(self.shown(), "⇡ ccbar 99.1.0")
        self.assertEqual(self.shown(how=True), "⇡ ccbar 99.1.0 ccbar update")
        out = render(element(), 80, data=ccbar.sample_data())
        self.assertIn("releases/tag/v99.1.0", out)  # a link to what is new
        self.spawn.assert_not_called()  # checked an hour ago

    def test_up_to_date(self):
        for latest in (ccbar.__version__, "1.0.0", None, 3):
            with self.subTest(latest=latest):
                self.state(checked=NOW - 3600, latest=latest)
                self.assertEqual(self.shown(), "")

    def test_first_render_starts_a_check_once(self):
        self.assertEqual(self.shown(), "")
        self.assertEqual(self.spawn.call_count, 1)
        with open(ccbar.UPDATE_CHECK) as f:
            self.assertEqual(json.load(f)["checked"], NOW)
        self.shown()
        self.shown()
        self.assertEqual(self.spawn.call_count, 1)  # the renders that follow do not start another

    def test_a_day_later_it_checks_again(self):
        for checked in (NOW - DAY - 1, NOW + 3 * DAY, "yesterday"):  # old, in the future (clock change), broken
            with self.subTest(checked=checked):
                self.spawn.reset_mock()
                self.state(checked=checked, latest="99.1.0")
                self.assertEqual(self.shown(), "⇡ ccbar 99.1.0")  # what it knows, meanwhile
                self.assertEqual(self.spawn.call_count, 1)
        with open(ccbar.UPDATE_CHECK, "w") as f:
            f.write("{ broken")
        self.assertEqual(self.shown(), "")

    def test_updated_by_someone_else(self):
        self.state(checked=NOW, latest="99.1.0")
        with mock.patch.object(ccbar, "managed_by", return_value="pipx"):
            self.assertEqual(self.shown(), "")
        with mock.patch.object(ccbar, "is_git_checkout", return_value=True):
            self.assertEqual(self.shown(), "")
        self.spawn.assert_not_called()


class Check(unittest.TestCase):
    def setUp(self):
        cm = isolated()
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)

    def test_writes_what_it_finds(self):
        with mock.patch.object(ccbar, "http_get", return_value=json.dumps({"tag_name": "v1.20.3"})) as get:
            ccbar.cmd_check_update([])
        self.assertEqual(get.call_args[0][0], f"https://api.github.com/repos/{ccbar.REPO}/releases/latest")
        with open(ccbar.UPDATE_CHECK) as f:
            self.assertEqual(json.load(f)["latest"], "1.20.3")

    def test_nothing_on_failure(self):
        for answer in (ValueError("offline"), json.dumps({"tag_name": "nightly"}), json.dumps([])):
            with self.subTest(answer=answer):
                effect = {"side_effect": answer} if isinstance(answer, Exception) else {"return_value": answer}
                with mock.patch.object(ccbar, "http_get", **effect):
                    ccbar.cmd_check_update([])
                self.assertFalse(os.path.exists(ccbar.UPDATE_CHECK))


class Background(unittest.TestCase):
    """The real check_in_background (isolated() replaces it)."""

    def test_detached(self):
        with mock.patch.object(ccbar.subprocess, "Popen") as popen, mock.patch.object(ccbar, "WINDOWS", False):
            ccbar.check_in_background()
        args, kw = popen.call_args
        self.assertEqual(args[0], [sys.executable, ccbar.SELF, "check-update"])
        self.assertTrue(kw["start_new_session"])
        self.assertEqual(kw["stdout"], ccbar.subprocess.DEVNULL)
        with mock.patch.object(ccbar.subprocess, "Popen") as popen, mock.patch.object(ccbar, "WINDOWS", True):
            ccbar.check_in_background()
        self.assertEqual(popen.call_args[1]["creationflags"], 0x208)


if __name__ == "__main__":
    unittest.main()
