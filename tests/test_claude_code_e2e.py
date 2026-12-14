"""tools/claude_code_e2e.py's checks, on made-up screens: they find what differs from ccbar's own rendering."""
import importlib.util
import json
import os
import shutil
import tempfile
import unittest

from .helpers import ROOT, ccbar

spec = importlib.util.spec_from_file_location("ccbar_e2e", os.path.join(ROOT, "tools", "claude_code_e2e.py"))
e2e = importlib.util.module_from_spec(spec)
spec.loader.exec_module(e2e)


class Checks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="ccbar-e2e-test-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        _env, _work, self.ccbar = e2e.setup(self.tmp)
        with open(os.path.join(self.ccbar, "last-columns"), "w") as f:
            f.write(str(e2e.COLS))
        self.raw = json.dumps(self.data())

    @staticmethod
    def data():
        data = dict(ccbar.sample_data(), transcript_path="/tmp/session.jsonl")
        data["workspace"] = dict(data["workspace"], git_worktree="e2e")
        return data

    def screen(self, rows=None, indent=e2e.INDENT):
        rows = e2e.ccbar_rows(self.raw, self.ccbar, e2e.COLS) if rows is None else rows
        return ["", "─" * e2e.COLS, "❯", "─" * e2e.COLS] + [" " * indent + r for r in rows] + ["  ⏵⏵ auto mode on"]

    def test_as_ccbar_renders_it(self):
        self.assertEqual(e2e.check(self.screen(), self.raw, self.ccbar), [])

    def test_a_trimmed_row(self):
        rows = e2e.ccbar_rows(self.raw, self.ccbar, e2e.COLS)
        found = e2e.check(self.screen([rows[0], rows[1].lstrip(" ⠀")]), self.raw, self.ccbar)
        self.assertTrue(any(p.startswith("row 2 of the status line") for p in found), found)
        self.assertTrue(any("the centered row moved" in p for p in found), found)

    def test_another_indent(self):
        found = e2e.check(self.screen(indent=0), self.raw, self.ccbar)
        self.assertTrue(any(p.startswith("row 1 of the status line") for p in found), found)

    def test_missing_fields(self):
        data = self.data()
        del data["model"]["display_name"], data["cost"]
        found = e2e.check(self.screen(), json.dumps(data), self.ccbar)
        self.assertIn("Claude Code's JSON lacks model.display_name, cost.total_cost_usd, cost.total_duration_ms, "
                      "cost.total_lines_added, cost.total_lines_removed, cost.total_api_duration_ms", found)

    def test_the_fields_of_a_worktree(self):
        data = self.data()
        del data["workspace"]["git_worktree"], data["workspace"]["added_dirs"]
        found = e2e.check(self.screen(), json.dumps(data), self.ccbar)
        missing = "Claude Code's JSON lacks workspace.added_dirs"
        work = os.path.join(self.tmp, "work")
        self.assertIn(missing + (", workspace.git_worktree" if os.path.exists(os.path.join(work, ".git")) else ""),
                      found)

    def test_the_width(self):
        with open(os.path.join(self.ccbar, "last-columns"), "w") as f:
            f.write("80")
        self.assertIn(f"Claude Code passed COLUMNS=80, its terminal has {e2e.COLS}",
                      e2e.check(self.screen(), self.raw, self.ccbar))

    def test_no_status_line(self):
        self.assertEqual(e2e.check(["", "❯", ""], self.raw, self.ccbar), ["ccbar's status line is not on the screen"])

    def test_key_tree_leaves_the_values_out(self):
        data = {"cwd": "/home/someone", "cost": {"total_cost_usd": 1.5}, "workspace": {"added_dirs": ["/x"]},
                "fast_mode": False, "context_window": {"current_usage": None}, "effort": {}}
        self.assertEqual(e2e.key_tree(data), ["context_window.current_usage: null", "cost.total_cost_usd: number",
                                              "cwd: string", "effort: {}", "fast_mode: bool",
                                              "workspace.added_dirs: list of 1"])

    def test_claude_code_starts_clean(self):
        env, work, _ccbar = e2e.setup(os.path.join(self.tmp, "again"))
        self.assertEqual(env["ANTHROPIC_BASE_URL"], "http://127.0.0.1:9")  # nothing leaves the machine
        self.assertFalse([k for k in env if k.startswith("CLAUDE_CODE_") and k not in
                          ("CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC",)])
        with open(os.path.join(env["CLAUDE_CONFIG_DIR"], ".claude.json")) as f:
            self.assertTrue(json.load(f)["projects"][work]["hasTrustDialogAccepted"])


if __name__ == "__main__":
    unittest.main()
