"""What Claude Code sends that ccbar 2.8 shows: the folder from the project, the added folders, any git worktree,
the cache's misses, the spend limit in dollars and the repository's link."""
import copy
import os
import unittest

from .helpers import ccbar, frozen_time, plain, render


def data(**changes):
    with frozen_time():  # the sample's times, as render() sees them
        d = copy.deepcopy(ccbar.sample_data())
    for path, value in changes.items():
        *parents, key = path.split("__")
        node = d
        for p in parents:
            node = node.setdefault(p, {})
        if value is None:
            node.pop(key, None)
        else:
            node[key] = value
    return d


def row(item, d=None, width=200):
    return plain(render({"lines": [ccbar.make_line([item])]}, width, d)).strip("\n").strip(ccbar.BLANK)


class FromProject(unittest.TestCase):
    PROJECT = os.path.join(os.sep, "work", "my-app")

    def test_inside_the_project(self):
        self.assertEqual(ccbar.from_project(os.path.join(self.PROJECT, "src", "api"), self.PROJECT),
                         os.path.join("my-app", "src", "api"))
        self.assertEqual(ccbar.from_project(self.PROJECT, self.PROJECT), "my-app")
        self.assertEqual(ccbar.from_project(self.PROJECT + os.sep, self.PROJECT), "my-app")

    def test_outside_the_project(self):
        self.assertIsNone(ccbar.from_project(os.path.join(os.sep, "work", "other"), self.PROJECT))
        self.assertIsNone(ccbar.from_project(os.path.join(os.sep, "work", "my-app2"), self.PROJECT))
        self.assertIsNone(ccbar.from_project(self.PROJECT, None))

    def test_the_element(self):
        sub = os.path.join(self.PROJECT, "src")
        d = data(cwd=sub, workspace__current_dir=sub, workspace__project_dir=self.PROJECT)
        self.assertEqual(row({"type": "dir", "from_project": True}, d), os.path.join("my-app", "src"))
        self.assertEqual(row({"type": "dir"}, d), "src")  # off by default
        self.assertEqual(row({"type": "dir", "from_project": True}, d, width=5), "src")  # its compact form
        # outside the project: as without the option (the full path, if asked)
        out = os.path.join(os.sep, "elsewhere", "lib")
        d = data(cwd=out, workspace__current_dir=out, workspace__project_dir=self.PROJECT)
        self.assertEqual(row({"type": "dir", "from_project": True}, d), "lib")
        self.assertEqual(row({"type": "dir", "from_project": True, "full": True}, d), out)


class AddedFolders(unittest.TestCase):
    def test_count_and_names(self):
        d = data(workspace__added_dirs=["/a/shared-lib", "/b/docs/"])
        self.assertEqual(row({"type": "added_dirs"}, d), "+2 folders")
        self.assertEqual(row({"type": "added_dirs", "names": True}, d), "+shared-lib +docs")
        self.assertEqual(row({"type": "added_dirs", "names": True}, d, width=10), "+2")
        self.assertEqual(row({"type": "added_dirs"}, data(workspace__added_dirs=["/a"])), "+1 folder")

    def test_hidden_without_any(self):
        for dirs in ([], None, "not a list", [None, ""]):
            with self.subTest(dirs=dirs):
                self.assertEqual(row({"type": "added_dirs"}, data(workspace__added_dirs=dirs)), "")


class Worktree(unittest.TestCase):
    def test_a_session_worktree_first(self):
        d = data(workspace__git_worktree="other")
        self.assertEqual(row({"type": "worktree"}, d), "⎇ feature-auth")

    def test_a_linked_worktree(self):
        d = data(worktree=None, workspace__git_worktree="hotfix")
        self.assertEqual(row({"type": "worktree"}, d), "⎇ hotfix")
        self.assertEqual(row({"type": "worktree", "linked": False}, d), "")
        self.assertEqual(row({"type": "worktree"}, data(worktree=None)), "")


class CacheMisses(unittest.TestCase):
    def test_misses(self):
        self.assertEqual(row({"type": "cache"}), "cache warm 91% (40m)")  # off by default
        self.assertEqual(row({"type": "cache", "misses": True}), "cache warm 91% (40m) 2 misses")
        self.assertEqual(row({"type": "cache", "misses": True}, data(prompt_cache__misses=1)),
                         "cache warm 91% (40m) 1 miss")
        self.assertEqual(row({"type": "cache", "misses": True}, width=15), "warm 91% ✗2")

    def test_no_misses(self):
        for misses in (0, None, "2"):
            with self.subTest(misses=misses):
                self.assertEqual(row({"type": "cache", "misses": True}, data(prompt_cache__misses=misses)),
                                 "cache warm 91% (40m)")


class SpendAmount(unittest.TestCase):
    ITEM = {"type": "spend", "amount": True, "width": 0, "reset": False}

    def test_amount(self):
        self.assertEqual(row(dict(self.ITEM, amount=False)), "spend 12%")  # off by default
        self.assertEqual(row(self.ITEM), "spend 12% $60/$500")
        self.assertEqual(row(self.ITEM, data(rate_limits__spend_limit__limit_usd=None)), "spend 12% $60")

    def test_cents_under_ten_dollars(self):
        d = data(rate_limits__spend_limit__used_usd=4.2, rate_limits__spend_limit__limit_usd=25.5)
        self.assertEqual(row(self.ITEM, d), "spend 12% $4.20/$26")

    def test_not_yet_sent(self):
        # the dollars come about every five minutes, after the percentage: until then, the percentage alone
        d = data(rate_limits__spend_limit__used_usd=None, rate_limits__spend_limit__limit_usd=None)
        self.assertEqual(row(self.ITEM, d), "spend 12%")

    def test_narrow(self):
        self.assertEqual(row(dict(self.ITEM, reset=True), width=30), "spend 12% $60/$500 ↻ 19/12")
        self.assertEqual(row(dict(self.ITEM, reset=True), width=15), "spend 12%")
        self.assertEqual(row(dict(self.ITEM, pct=False), width=12), "spend $60")


class RepoLink(unittest.TestCase):
    def link(self, d=None):
        out = render({"lines": [ccbar.make_line([{"type": "repo"}])]}, 100, d)
        return "\x1b]8;;https://github.com/acme/my-app\x07" in out

    def test_a_link_to_its_page(self):
        self.assertTrue(self.link())
        self.assertFalse(self.link(data(workspace__repo__host="evil host/x")))
        self.assertFalse(self.link(data(workspace__repo__host=None)))
        self.assertEqual(row({"type": "repo"}, data(workspace__repo__host=None)), "acme/my-app")


if __name__ == "__main__":
    unittest.main()
