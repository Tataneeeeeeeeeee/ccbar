"""The real script, run as Claude Code runs it."""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

from .helpers import SCRIPT, ccbar, isolated, plain


def ccbar_run(*args, stdin="", columns="100"):
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, CCBAR_HOME=os.path.join(tmp, "ccbar"), CLAUDE_CONFIG_DIR=os.path.join(tmp, "claude"),
                   COLUMNS=columns, PYTHONUTF8="1")
        return subprocess.run([sys.executable, SCRIPT, *args], input=stdin, capture_output=True, text=True,
                              encoding="utf-8", env=env, timeout=30)


class Cli(unittest.TestCase):
    def test_render_with_real_input(self):
        data = json.dumps(ccbar.sample_data())
        r = ccbar_run("render", stdin=data)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Opus 5.5", plain(r.stdout))
        for row in r.stdout.splitlines():
            self.assertLessEqual(ccbar.text_width(plain(row)), 96)  # COLUMNS - 4

    def test_render_remembers_claude_codes_width(self):
        with isolated(), mock.patch.dict(os.environ, {"COLUMNS": "123"}), \
                mock.patch("sys.stdin", io.StringIO(json.dumps(ccbar.sample_data()))), \
                redirect_stdout(io.StringIO()):
            ccbar.cmd_render()
            self.assertEqual(ccbar.load_last_columns(), 123)

    def test_render_never_fails(self):
        for stdin in ("", "not json", "[]", "null", '{"model": 3, "rate_limits": "x"}'):
            with self.subTest(stdin=stdin):
                r = ccbar_run("render", stdin=stdin)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(r.stderr, "")

    def test_commands(self):
        self.assertEqual(ccbar_run("--version").stdout.strip(), f"ccbar {ccbar.__version__}")
        self.assertIn("ccbar presets", ccbar_run("help").stdout)
        self.assertIn("quota_5h", ccbar_run("modules").stdout)
        self.assertIn("(sample data)", ccbar_run("preview", "-s").stdout)
        self.assertIn("╭─", ccbar_run("preview", "framed", "-s").stdout)

    def test_unknown_command_fails(self):
        r = ccbar_run("frobnicate")
        self.assertEqual(r.returncode, 1)
        self.assertIn("unknown command", r.stderr)
        r = ccbar_run("load", "no-such-preset")
        self.assertEqual(r.returncode, 1)
        self.assertIn("no preset", r.stderr)

    def test_editor_without_a_terminal_prints_help(self):
        r = ccbar_run()
        self.assertEqual(r.returncode, 0)
        self.assertIn("Usage:", r.stdout)


if __name__ == "__main__":
    unittest.main()
