"""The git status element, against real temporary repositories."""
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

from .helpers import ccbar, isolated, plain, render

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
        return self.line_in(self.repo, *kinds)

    def line_in(self, folder, *kinds):
        """The line, rendered as a new process would (no cache in memory), and the git commands it ran."""
        ccbar._status_cache.clear()
        ccbar._git_cache.clear()
        cfg = {"lines": [ccbar.make_line([{"type": k} for k in kinds])]}
        with mock.patch.object(subprocess, "run", wraps=subprocess.run) as run:
            text = plain(render(cfg, 60, data={"workspace": {"current_dir": folder}})).strip()
        return text, [c.args[0][3] for c in run.call_args_list]

    def setUp(self):
        super().setUp()
        patcher = isolated()  # a GIT_BRANCHES of its own
        patcher.__enter__()
        self.addCleanup(patcher.__exit__, None, None, None)

    def test_one_status_for_both(self):
        write(os.path.join(self.repo, "new.txt"), "x\n")
        text, calls = self.line("branch", "git_status")
        self.assertEqual(text, "main ●1")
        self.assertEqual(calls, ["status"])  # the stash counted in it (--show-stash)

    def old_git(self, version):
        """subprocess.run as a git before 2.15 (no --show-stash) or before 2.35 (no stash count in porcelain v2)."""
        real = subprocess.run

        def run(args, **kw):
            if "--show-stash" in args and version < (2, 15):
                return subprocess.CompletedProcess(args, 129, "", "error: unknown option `show-stash'")
            r = real(args, **kw)
            if "--show-stash" in args:
                r.stdout = "".join(line for line in r.stdout.splitlines(True) if not line.startswith("# stash "))
            return r
        self.addCleanup(ccbar._show_stash.__setitem__, 0, True)
        return mock.patch.object(subprocess, "run", side_effect=run)

    def test_stash_counted_apart_by_an_old_git(self):
        """git 2.15 to 2.34 knows --show-stash but does not count the stash in porcelain v2: a second command
        counts it, when the stash's log is there (in the main .git for a worktree)."""
        wt = os.path.join(self.tmp, "wt")
        git(self.repo, "worktree", "add", "-q", "-b", "other", wt)
        with self.old_git((2, 34)):
            self.assertEqual(self.line("git_status"), ("", ["status"]))  # no stash: one command
            self.assertEqual(self.line_in(wt, "git_status"), ("", ["status"]))
            write(os.path.join(self.repo, "a.txt"), "2\n")
            git(self.repo, "stash", "-q")
            self.assertEqual(self.line("git_status"), ("⚑1", ["status", "rev-list"]))
            self.assertEqual(self.line_in(wt, "git_status"), ("⚑1", ["status", "rev-list"]))
        self.assertEqual(self.line_in(wt, "git_status"), ("⚑1", ["status"]))  # git 2.35+: counted in it

    def test_git_older_than_2_15(self):
        """A git that does not know --show-stash (exit 129): status again without it, and not tried again."""
        write(os.path.join(self.repo, "a.txt"), "2\n")
        git(self.repo, "stash", "-q")
        with self.old_git((2, 14)):
            self.assertEqual(self.line("branch", "git_status"), ("main ⚑1", ["status", "status", "rev-list"]))
            self.assertEqual(self.line("git_status"), ("⚑1", ["status", "rev-list"]))

    def test_branch_alone(self):
        self.assertEqual(self.line("branch"), ("main", ["symbolic-ref"]))

    def test_branch_kept_until_head_changes(self):
        """Each render is a new process: the branch git gave is kept in GIT_BRANCHES with the date of HEAD."""
        self.assertEqual(self.line("branch"), ("main", ["symbolic-ref"]))
        self.assertEqual(self.line("branch"), ("main", []))  # git not started
        git(self.repo, "checkout", "-q", "-b", "feature")
        self.assertEqual(self.line("branch"), ("feature", ["symbolic-ref"]))
        self.assertEqual(self.line("branch"), ("feature", []))
        sub = os.path.join(self.repo, "sub")
        os.mkdir(sub)
        self.assertEqual(self.line_in(sub, "branch"), ("feature", ["symbolic-ref"]))  # one entry per folder
        self.assertEqual(self.line_in(sub, "branch"), ("feature", []))
        git(self.repo, "checkout", "-q", "--detach")
        self.assertEqual(self.line("branch")[1], ["symbolic-ref", "rev-parse"])
        self.assertEqual(self.line("branch")[1], ["symbolic-ref", "rev-parse"])  # a commit is asked each time

    def test_worktree(self):
        """A worktree has a .git file naming its own HEAD."""
        wt = os.path.join(self.tmp, "wt")
        git(self.repo, "worktree", "add", "-q", "-b", "other", wt)
        self.assertEqual(self.line_in(wt, "branch"), ("other", ["symbolic-ref"]))
        self.assertEqual(self.line_in(wt, "branch"), ("other", []))
        self.assertEqual(self.line("branch"), ("main", ["symbolic-ref"]))
        git(wt, "checkout", "-q", "-b", "third")
        self.assertEqual(self.line_in(wt, "branch"), ("third", ["symbolic-ref"]))

    def test_not_a_repository(self):
        """Outside a repository, git is not started: ccbar looks for a .git up the folders as git does."""
        plain_dir = os.path.join(self.tmp, "plain", "deeper")
        os.makedirs(plain_dir)
        self.assertEqual(self.line_in(plain_dir, "branch", "git_status"), ("", []))
        self.assertEqual(self.line_in(plain_dir, "branch"), ("", []))
        with mock.patch.dict(os.environ, {"GIT_DIR": os.path.join(self.repo, ".git")}):  # git decides then
            self.assertEqual(self.line_in(plain_dir, "branch"), ("main", ["symbolic-ref"]))

    def test_bare_repository(self):
        bare = os.path.join(self.tmp, "bare.git")
        git(self.tmp, "clone", "-q", "--bare", self.origin, bare)
        self.assertEqual(self.line_in(bare, "branch"), ("main", ["symbolic-ref"]))
        self.assertEqual(ccbar.git_head(os.path.join(bare, "refs")), os.path.join(bare, "HEAD"))

    def test_unreadable_cache(self):
        os.makedirs(os.path.dirname(ccbar.GIT_BRANCHES), exist_ok=True)
        for text in ("not json", "[1, 2]", '{"%s": [1]}' % self.repo.replace("\\", "\\\\")):
            with self.subTest(text):
                write(ccbar.GIT_BRANCHES, text)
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
