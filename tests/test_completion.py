"""Tab completion: what `ccbar complete` offers, and the scripts in the real shells when they are there."""
import base64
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
        self.assertEqual(self.c("completion"), ["bash", "zsh", "fish", "powershell"])
        self.assertEqual(self.c("completion", "powershell"), [])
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
        for args in (["tcsh"], [], ["bash", "zsh"]):
            with self.assertRaises(ValueError):
                ccbar.cmd_completion(args)

    def test_scripts(self):
        for shell in ("bash", "zsh", "fish", "powershell", "pwsh"):
            with redirect_stdout(io.StringIO()) as out:
                ccbar.cmd_completion([shell])
            self.assertIn("ccbar complete", out.getvalue())
        with redirect_stdout(io.StringIO()) as out:
            ccbar.cmd_completion(["pwsh"])
        self.assertEqual(out.getvalue(), ccbar.COMPLETION_SCRIPTS["powershell"])
        self.assertIn("Register-ArgumentCompleter -Native -CommandName ccbar", out.getvalue())


UNIX = os.name != "nt"


class Shells(unittest.TestCase):
    """The scripts in the real shells, with a ccbar that runs this checkout."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        bin_dir = os.path.join(self.tmp, "bin")
        os.makedirs(bin_dir)
        if UNIX:
            with open(os.path.join(bin_dir, "ccbar"), "w") as f:
                f.write(f'#!/bin/sh\nexec "{sys.executable}" "{SCRIPT}" "$@"\n')
            os.chmod(os.path.join(bin_dir, "ccbar"), 0o755)
        else:
            with open(os.path.join(bin_dir, "ccbar.cmd"), "w") as f:
                f.write(f'@"{sys.executable}" "{SCRIPT}" %*\n')
        self.work = os.path.join(self.tmp, "work")
        os.makedirs(os.path.join(self.work, "sub dir"))
        for name in ("my-layout.json", "space it.json"):
            open(os.path.join(self.work, name), "w").close()
        self.env = dict(os.environ, PATH=bin_dir + os.pathsep + os.environ["PATH"], CCBAR_HOME=os.path.join(self.tmp, "c"),
                        CLAUDE_CONFIG_DIR=os.path.join(self.tmp, "cl"))

    def shell(self, *argv):
        r = subprocess.run(list(argv), capture_output=True, text=True, cwd=self.work, env=self.env, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        return dict(line.split("=", 1) for line in r.stdout.splitlines() if "=" in line)

    @unittest.skipUnless(UNIX and shutil.which("bash"), "no bash")
    def test_bash(self):  # eval, not source <(...): macOS's bash 3.2 reads nothing from the latter
        out = self.shell("bash", "-c", 'eval "$(ccbar completion bash)"; t(){ COMP_WORDS=("$@"); COMP_CWORD=$(($#-1)); '
                         '_ccbar; echo "$*=${COMPREPLY[*]}"; }; t ccbar pr; t ccbar load fr; t ccbar load my; '
                         't ccbar preview --theme no')
        self.assertEqual(out, {"ccbar pr": "presets preview project", "ccbar load fr": "framed",
                               "ccbar load my": "my-layout.json", "ccbar preview --theme no": "none nord"})

    @unittest.skipUnless(UNIX and shutil.which("zsh"), "no zsh")
    def test_zsh(self):
        out = self.shell("zsh", "-fc", 'compdef(){ :; }; eval "$(ccbar completion zsh)"; '
                         'compadd(){ while [[ $1 != -- ]]; do shift; done; shift; print -rn -- "$* "; }; '
                         '_files(){ print -rn -- "<files> "; }; '
                         't(){ words=("$@"); CURRENT=$#; print -rn -- "$*="; _ccbar; print; }; '
                         't ccbar theme ""; t ccbar load ""')
        self.assertEqual(out["ccbar theme "].split(), ["--force", "new", "add", "use", "delete"])
        self.assertTrue(out["ccbar load "].startswith("<files> gallery/ "))
        self.assertIn("framed", out["ccbar load "].split())

    @unittest.skipUnless(UNIX and shutil.which("fish"), "no fish")
    def test_fish(self):
        out = self.shell("fish", "--no-config", "-c", 'source (ccbar completion fish | psub); '
                         'for l in "ccbar pr" "ccbar load my" "ccbar completion "; '
                         'echo "$l="(complete -C "$l" | string join " "); end')
        self.assertEqual(out, {"ccbar pr": "presets preview project", "ccbar load my": "my-layout.json",
                               "ccbar completion ": "bash fish powershell zsh"})

    POWERSHELLS = [p for p in ("pwsh", "powershell" if not UNIX else "") if p and shutil.which(p)]

    @unittest.skipUnless(POWERSHELLS, "no PowerShell")
    def test_powershell(self):  # PowerShell 7 (pwsh), and Windows PowerShell 5.1 on Windows
        lines = ["ccbar pr", "ccbar load fr", "ccbar load my", "ccbar preview --theme no", "ccbar load gal",
                 "ccbar completion ", "ccbar theme ", "ccbar restore sp", "ccbar restore su", "ccbar load 'my"]
        script = ("ccbar completion powershell | Out-String | Invoke-Expression\n"
                  "foreach ($l in @(" + ", ".join("'" + l.replace("'", "''") + "'" for l in lines) + ")) {\n"
                  "  $r = TabExpansion2 -inputScript $l -cursorColumn $l.Length\n"
                  "  $m = @($r.CompletionMatches | ForEach-Object { $_.CompletionText + '|' + $_.ResultType })\n"
                  "  Write-Output ($l + '=' + ($m -join ' '))\n"
                  "}\n")
        encoded = base64.b64encode(script.encode("utf-16-le")).decode()
        sep = os.sep
        for exe in self.POWERSHELLS:
            with self.subTest(exe):
                out = self.shell(exe, "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded)
                self.assertEqual(out["ccbar pr"], "presets|ParameterValue preview|ParameterValue project|ParameterValue")
                self.assertEqual(out["ccbar load fr"], "framed|ParameterValue")
                self.assertEqual(out["ccbar load my"], "my-layout.json|ProviderItem")
                self.assertEqual(out["ccbar preview --theme no"], "none|ParameterValue nord|ParameterValue")
                self.assertEqual(out["ccbar load gal"], "gallery/|ProviderContainer")  # no space after it
                self.assertEqual(out["ccbar completion "],
                                 " ".join(s + "|ParameterValue" for s in ("bash", "zsh", "fish", "powershell")))
                self.assertEqual(out["ccbar theme "], "--force|ParameterName new|ParameterValue add|ParameterValue "
                                                      "use|ParameterValue delete|ParameterValue")
                self.assertEqual(out["ccbar restore sp"], "'space it.json'|ProviderItem")
                self.assertEqual(out["ccbar restore su"], f"'sub dir{sep}'|ProviderContainer")
                self.assertEqual(out["ccbar load 'my"], "my-layout.json|ProviderItem")


if __name__ == "__main__":
    unittest.main()
