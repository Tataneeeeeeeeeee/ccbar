"""The CI checks of the pull request (the pr element's checks option): read by gh in the background, never by a
render."""
import json
import subprocess
import unittest
from unittest import mock

from .helpers import NOW, ccbar, isolated, plain, render

URL = "https://github.com/acme/my-app/pull/42"


def data(**pr):
    return {"session_id": "s", "pr": dict({"number": 42, "url": URL}, **pr)}


class Checks(unittest.TestCase):
    def setUp(self):
        cm = isolated()
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)
        self.spawn = ccbar.check_in_background  # the mock isolated() put there

    def known(self, **entry):
        ccbar.write_checks({URL: entry})

    def shown(self, d=None, width=80, **opts):
        cfg = {"lines": [ccbar.make_line([dict({"type": "pr", "checks": True}, **opts)])]}
        return plain(render(cfg, width, d or data())).strip()

    def test_count(self):
        rollup = [{"__typename": "CheckRun", "status": "COMPLETED", "conclusion": "SUCCESS"},
                  {"__typename": "CheckRun", "status": "COMPLETED", "conclusion": "SKIPPED"},
                  {"__typename": "CheckRun", "status": "IN_PROGRESS", "conclusion": ""},
                  {"__typename": "CheckRun", "status": "QUEUED"},
                  {"__typename": "CheckRun", "status": "COMPLETED", "conclusion": "FAILURE"},
                  {"__typename": "StatusContext", "state": "SUCCESS"},
                  {"__typename": "StatusContext", "state": "PENDING"},
                  {"__typename": "StatusContext", "state": "ERROR"}, "junk"]
        self.assertEqual(ccbar.count_checks(rollup), {"passed": 3, "failed": 2, "pending": 3})
        self.assertEqual(ccbar.count_checks(None), {"passed": 0, "failed": 0, "pending": 0})

    def test_shown(self):
        self.known(started=NOW - 5, checks={"passed": 9, "failed": 0, "pending": 0})
        self.assertEqual(self.shown(), "PR #42 CI ✓")
        self.known(started=NOW - 5, checks={"passed": 6, "failed": 0, "pending": 3})
        self.assertEqual(self.shown(), "PR #42 CI ● 3")
        self.known(started=NOW - 5, checks={"passed": 6, "failed": 2, "pending": 1})
        self.assertEqual(self.shown(), "PR #42 CI ✗ 2")
        self.assertEqual(self.shown(width=8), "#42 CI✗2")  # its compact form
        self.known(started=NOW - 5, checks={"passed": 0, "failed": 0, "pending": 0})  # no CI
        self.assertEqual(self.shown(), "PR #42")
        self.spawn.assert_not_called()  # all fresh

    def test_off_by_default(self):
        self.known(started=NOW - 5, checks={"passed": 9, "failed": 0, "pending": 0})
        self.assertEqual(plain(render({"lines": [ccbar.make_line([{"type": "pr"}])]}, 80, data())).strip(), "PR #42")
        self.spawn.assert_not_called()

    def test_a_check_in_the_background_when_old(self):
        self.assertEqual(self.shown(), "PR #42")  # nothing known yet: nothing shown, a check starts
        self.spawn.assert_called_once_with("check-pr", URL)
        self.shown()  # the next render does not start another
        self.assertEqual(self.spawn.call_count, 1)
        # running checks are asked again sooner than finished ones
        self.known(started=NOW - 30, checks={"passed": 1, "failed": 0, "pending": 2})
        self.shown()
        self.assertEqual(self.spawn.call_count, 2)
        self.known(started=NOW - 30, checks={"passed": 3, "failed": 0, "pending": 0})
        self.shown()
        self.assertEqual(self.spawn.call_count, 2)
        self.known(started=NOW - 30, checks=None)  # gh could not answer: not again for a while
        self.shown()
        self.assertEqual(self.spawn.call_count, 2)

    def test_only_a_github_pull_request(self):
        self.assertEqual(self.shown(data(kind="mr", url="https://gitlab.com/a/b/-/merge_requests/4")), "PR !42")
        self.assertEqual(self.shown(data(url="file:///etc/passwd")), "PR #42")
        self.spawn.assert_not_called()

    def test_sample(self):
        cfg = {"lines": [ccbar.make_line([{"type": "pr", "checks": True}])]}
        self.assertEqual(plain(render(cfg, 80)).strip(), "PR #42 ✓ CI ● 2")

    def test_the_check(self):
        rollup = {"statusCheckRollup": [{"status": "COMPLETED", "conclusion": "SUCCESS"}]}
        done = subprocess.CompletedProcess([], 0, json.dumps(rollup), "")
        with mock.patch("subprocess.run", return_value=done) as run:
            ccbar.cmd_check_pr([URL])
        self.assertEqual(run.call_args[0][0][:4], ["gh", "pr", "view", URL])
        self.assertEqual(ccbar.read_checks()[URL]["checks"], {"passed": 1, "failed": 0, "pending": 0})
        with mock.patch("subprocess.run", side_effect=FileNotFoundError):  # no gh
            ccbar.cmd_check_pr([URL])
        self.assertIsNone(ccbar.read_checks()[URL]["checks"])
        with mock.patch("subprocess.run") as run:
            ccbar.cmd_check_pr(["--help; rm -rf /"])  # not a pull request's address: nothing runs
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
