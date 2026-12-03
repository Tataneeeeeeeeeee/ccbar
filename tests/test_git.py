"""The git status element, against real temporary repositories."""
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

from .helpers import ccbar, plain, render

GIT = shutil.which("git")
ENV = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="t",
           GIT_AUTHOR_EMAIL="t@example.com", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")


def git(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, env=ENV, check=True, capture_output=True)


def write(path, text):
    with open(path, "w") as f:
        f.write(text)


@unittest.skipUnless(GIT, "git is not installed")
class Repo(unittest.TestCase):
    """A clone of a one-commit repository."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="ccbar-git-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        ccbar._status_cache.clear()
        self.origin = os.path.join(self.tmp, "origin")
        os.mkdir(self.origin)
        git(self.origin, "init", "-q")
        git(self.origin, "checkout", "-q", "-b", "main")
        write(os.path.join(self.origin, "a.txt"), "1\n")
        git(self.origin, "add", "a.txt")
        git(self.origin, "commit", "-q", "-m", "one")
        self.repo = os.path.join(self.tmp, "repo")
        git(self.tmp, "clone", "-q", self.origin, self.repo)


class GitStatus(Repo):
    def status(self):
        ccbar._status_cache.clear()
        return ccbar.git_status(self.repo)

    def element(self, **opts):
        ccbar._status_cache.clear()
        cfg = {"lines": [ccbar.make_line([dict({"type": "git_status"}, **opts)])]}
        return plain(render(cfg, 60, data={"workspace": {"current_dir": self.repo}})).strip()

    def test_clean_and_in_sync_shows_nothing(self):
        self.assertEqual(self.status(), {"changed": 0, "ahead": 0, "behind": 0, "stash": 0, "branch": "main"})
        self.assertEqual(self.element(), "")

    def test_changes_ahead_behind_and_stash(self):
        # one commit ahead
        write(os.path.join(self.repo, "b.txt"), "b\n")
        git(self.repo, "add", "b.txt")
        git(self.repo, "commit", "-q", "-m", "local")
        # one commit behind
        write(os.path.join(self.origin, "c.txt"), "c\n")
        git(self.origin, "add", "c.txt")
        git(self.origin, "commit", "-q", "-m", "remote")
        git(self.repo, "fetch", "-q")
        # one stash entry, then a modified file and an untracked one
        write(os.path.join(self.repo, "a.txt"), "2\n")
        git(self.repo, "stash", "-q")
        write(os.path.join(self.repo, "a.txt"), "3\n")
        write(os.path.join(self.repo, "new.txt"), "x\n")
        self.assertEqual(self.status(), {"changed": 2, "ahead": 1, "behind": 1, "stash": 1, "branch": "main"})
        self.assertEqual(self.element(), "●2 ↑1 ↓1 ⚑1")
        self.assertEqual(self.element(sync=False, stash=False), "●2")
        self.assertEqual(self.element(changes=False), "↑1 ↓1 ⚑1")

    def test_not_a_repository(self):
        plain_dir = os.path.join(self.tmp, "plain")
        os.mkdir(plain_dir)
        self.assertIsNone(ccbar.git_status(plain_dir))

    def test_cached(self):
        self.assertEqual(self.status()["changed"], 0)
        write(os.path.join(self.repo, "new.txt"), "x\n")
        self.assertEqual(ccbar.git_status(self.repo)["changed"], 0)  # within 2 s: cached
        self.assertEqual(self.status()["changed"], 1)


class SharedCall(Repo):
    """With the git status element shown, the branch comes from the same git status command."""

    def line(self, *kinds):
        ccbar._status_cache.clear()
        ccbar._git_cache.clear()
        cfg = {"lines": [ccbar.make_line([{"type": k} for k in kinds])]}
        with mock.patch.object(ccbar.subprocess, "run", wraps=ccbar.subprocess.run) as run:
            text = plain(render(cfg, 60, data={"workspace": {"current_dir": self.repo}})).strip()
        return text, [c.args[0][3] for c in run.call_args_list]

    def test_one_status_for_both(self):
        write(os.path.join(self.repo, "new.txt"), "x\n")
        text, calls = self.line("branch", "git_status")
        self.assertEqual(text, "main ●1")
        self.assertEqual(calls, ["status", "rev-list"])

    def test_branch_alone(self):
        self.assertEqual(self.line("branch"), ("main", ["symbolic-ref"]))

    def test_detached(self):
        git(self.repo, "checkout", "-q", "--detach")
        head = subprocess.run(["git", "-C", self.repo, "rev-parse", "--short=7", "HEAD"],
                              capture_output=True, text=True).stdout.strip()
        self.assertEqual(self.line("branch", "git_status")[0], head)
        self.assertEqual(self.line("branch")[0][:7], head)


class Sample(unittest.TestCase):
    def test_sample_data(self):
        cfg = {"lines": [ccbar.make_line([{"type": "branch"}, {"type": "git_status"}])]}
        self.assertEqual(plain(render(cfg, 40)).strip(), "main ●3 ↑1 ⚑1")


if __name__ == "__main__":
    unittest.main()
