"""Tab completion: what `ccbar complete` offers, and the scripts in the real shells when they are there."""
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

from .helpers import SCRIPT, ccbar, isolated


class Completions(unittest.TestCase):
    def setUp(self):
        cm = isolated()
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)
        ccbar.write_json(ccbar.preset_path("work"), {"lines": [ccbar.make_line([{"type": "model"}])]})
        ccbar.write_json(ccbar.theme_path("dusk"), {"base": "nord", "colors": {}})

    def c(self, *words):
        return ccbar.completions(list(words))

    def test_commands(self):
        self.assertEqual(self.c()[:3], ["backup", "completion", "delete"])
        documented = set(re.findall(r"^  ccbar (\w[\w-]*)", ccbar.__doc__, re.M))
        self.assertEqual(documented, set(ccbar.COMPLETE))  # every command, and only those

    def test_names(self):
        self.assertIn("work", self.c("load"))
        self.assertIn("framed", self.c("load"))
        self.assertIn("gallery/", self.c("load"))
        self.assertIn(ccbar.FILES, self.c("load"))
        self.assertEqual(self.c("delete"), ["work"])  # only yours can be deleted
        self.assertEqual(self.c("save"), ["work"])
        self.assertIn("dusk", self.c("preview", "--theme"))
        self.assertIn("nord", self.c("share", "x", "--theme"))
        self.assertEqual(self.c("theme"), ["--force", "new", "add", "use", "delete"])
        self.assertIn("dusk", self.c("theme", "use"))
        self.assertEqual(self.c("theme", "delete"), ["--force", "dusk"])
        self.assertEqual(self.c("theme", "add"), ["--force", ccbar.FILES, "gallery/"])
        self.assertEqual(self.c("theme", "use", "dusk"), ["--force"])
        self.assertEqual(self.c("project"), ["init"])
        self.assertIn("work", self.c("project", "init"))
        self.assertEqual(self.c("completion"), ["bash", "zsh", "fish"])
        self.assertEqual(self.c("restore"), ["--yes", "--allow-commands", ccbar.FILES])

    def test_options_and_ends(self):
        self.assertEqual(self.c("usage"), ["--projects", "--models", "--csv"])
        self.assertEqual(self.c("update", "--ref"), [])
        self.assertEqual(self.c("save", "x"), [])  # one name only
        self.assertEqual(self.c("nope"), [])
        self.assertEqual(self.c("doctor"), [])

    def test_never_an_error(self):
        with mock.patch.object(ccbar, "completions", side_effect=OSError("boom")), \
                redirect_stdout(io.StringIO()) as out:
            ccbar.cmd_complete(["load"])
        self.assertEqual(out.getvalue(), "")
        with self.assertRaises(ValueError):
            ccbar.cmd_completion(["tcsh"])


@unittest.skipIf(os.name == "nt", "the shells' scripts")
class Shells(unittest.TestCase):
    """The scripts in the real shells, with a ccbar that runs this checkout."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        bin_dir = os.path.join(self.tmp, "bin")
        os.makedirs(bin_dir)
        with open(os.path.join(bin_dir, "ccbar"), "w") as f:
            f.write(f'#!/bin/sh\nexec "{sys.executable}" "{SCRIPT}" "$@"\n')
        os.chmod(os.path.join(bin_dir, "ccbar"), 0o755)
        self.work = os.path.join(self.tmp, "work")
        os.makedirs(self.work)
        open(os.path.join(self.work, "my-layout.json"), "w").close()
        self.env = dict(os.environ, PATH=bin_dir + os.pathsep + os.environ["PATH"], CCBAR_HOME=os.path.join(self.tmp, "c"),
                        CLAUDE_CONFIG_DIR=os.path.join(self.tmp, "cl"))

    def shell(self, *argv):
        r = subprocess.run(list(argv), capture_output=True, text=True, cwd=self.work, env=self.env, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return dict(line.split("=", 1) for line in r.stdout.splitlines() if "=" in line)

    @unittest.skipUnless(shutil.which("bash"), "no bash")
    def test_bash(self):  # eval, not source <(...): macOS's bash 3.2 reads nothing from the latter
        out = self.shell("bash", "-c", 'eval "$(ccbar completion bash)"; t(){ COMP_WORDS=("$@"); COMP_CWORD=$(($#-1)); '
                         '_ccbar; echo "$*=${COMPREPLY[*]}"; }; t ccbar pr; t ccbar load fr; t ccbar load my; '
                         't ccbar preview --theme no')
        self.assertEqual(out, {"ccbar pr": "presets preview project", "ccbar load fr": "framed",
                               "ccbar load my": "my-layout.json", "ccbar preview --theme no": "none nord"})

    @unittest.skipUnless(shutil.which("zsh"), "no zsh")
    def test_zsh(self):
        out = self.shell("zsh", "-fc", 'compdef(){ :; }; eval "$(ccbar completion zsh)"; '
                         'compadd(){ while [[ $1 != -- ]]; do shift; done; shift; print -rn -- "$* "; }; '
                         '_files(){ print -rn -- "<files> "; }; '
                         't(){ words=("$@"); CURRENT=$#; print -rn -- "$*="; _ccbar; print; }; '
                         't ccbar theme ""; t ccbar load ""')
        self.assertEqual(out["ccbar theme "].split(), ["--force", "new", "add", "use", "delete"])
        self.assertTrue(out["ccbar load "].startswith("<files> gallery/ "))
        self.assertIn("framed", out["ccbar load "].split())

    @unittest.skipUnless(shutil.which("fish"), "no fish")
    def test_fish(self):
        out = self.shell("fish", "--no-config", "-c", 'source (ccbar completion fish | psub); '
                         'for l in "ccbar pr" "ccbar load my" "ccbar completion "; '
                         'echo "$l="(complete -C "$l" | string join " "); end')
        self.assertEqual(out, {"ccbar pr": "presets preview project", "ccbar load my": "my-layout.json",
                               "ccbar completion ": "bash fish zsh"})


if __name__ == "__main__":
    unittest.main()
