"""Tab completion: what `ccbar complete` offers, and the scripts in the real shells when they are there."""
import base64
import io
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

from .helpers import RUN, ccbar, isolated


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
        self.assertEqual(self.c("theme"), ["--force", "new", "add", "import", "use", "delete"])
        self.assertIn("dusk", self.c("theme", "use"))
        self.assertEqual(self.c("theme", "delete"), ["--force", "dusk"])
        self.assertEqual(self.c("theme", "add"), ["--force", ccbar.FILES, "gallery/"])
        self.assertEqual(self.c("theme", "use", "dusk"), ["--force"])
        self.assertEqual(self.c("project"), ["init"])
        self.assertIn("work", self.c("project", "init"))
        self.assertEqual(self.c("completion"), ["bash", "zsh", "fish", "powershell"])
        self.assertEqual(self.c("completion", "powershell"), ["--install", "--uninstall"])
        self.assertEqual(self.c("completion", "pwsh"), ["--install", "--uninstall"])
        self.assertEqual(self.c("completion", "powershell", "--install"), [])
        self.assertEqual(self.c("completion", "bash"), [])
        self.assertEqual(self.c("restore"), ["--yes", "--allow-commands", "--undo", ccbar.FILES])

    def test_options_and_ends(self):
        self.assertEqual(self.c("usage"), ["--projects", "--models", "--csv"])
        self.assertEqual(self.c("stats"), ["--days", "--json", "--no-color"])
        self.assertEqual(self.c("stats", "--days"), [])  # a number
        self.assertEqual(self.c("update", "--ref"), [])
        self.assertEqual(self.c("save", "x"), [])  # one name only
        self.assertEqual(self.c("nope"), [])
        self.assertEqual(self.c("doctor"), ["--time"])
        self.assertEqual(self.c("modules"), [])

    def test_never_an_error(self):
        with mock.patch.object(ccbar, "completions", side_effect=OSError("boom")), \
                redirect_stdout(io.StringIO()) as out:
            ccbar.cmd_complete(["load"])
        self.assertEqual(out.getvalue(), "")
        for args in (["tcsh"], [], ["bash", "zsh"], ["bash", "--install"], ["powershell", "--nope"],
                     ["powershell", "--install", "--uninstall"], ["--install"]):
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


BLOCK = "\n".join(ccbar.PROFILE_BLOCK) + "\n"


class PowerShellProfile(unittest.TestCase):
    """ccbar completion powershell --install|--uninstall, on a profile in a temporary folder."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.path = os.path.join(self.tmp, "Documents", "PowerShell", "profile.ps1")
        self.profiles = [ccbar.Profile(self.path, "PowerShell")]
        patch = mock.patch.object(ccbar, "powershell_profiles", side_effect=lambda: self.profiles)
        patch.start()
        self.addCleanup(patch.stop)

    def run_cmd(self, *args, cmd=ccbar.cmd_completion):
        with redirect_stdout(io.StringIO()) as out:
            cmd(list(args)) if args else cmd()
        return out.getvalue()

    def write(self, data):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "wb") as f:
            f.write(data)

    def read(self):
        with open(self.path, "rb") as f:
            return f.read()

    def test_adds_the_block_once_and_creates_the_folders(self):
        out = self.run_cmd("powershell", "--install")
        self.assertIn("PowerShell completion added to " + self.path, out)
        self.assertIn("new PowerShell session", out)
        self.assertNotIn("Set-ExecutionPolicy", out)
        newline = "\r\n" if os.name == "nt" else "\n"
        self.assertEqual(self.read(), BLOCK.replace("\n", newline).encode())
        out = self.run_cmd("pwsh", "--install")  # twice: nothing more
        self.assertIn("already in", out)
        self.assertNotIn("new PowerShell session", out)
        self.assertEqual(self.read().count(ccbar.PROFILE_BEGIN.encode()), 1)

    def test_keeps_the_content_and_its_encoding(self):
        for start, codec in ((b"\xef\xbb\xbf", "utf-8"), (b"\xff\xfe", "utf-16-le"), (b"", "cp1252")):
            with self.subTest(codec):
                mine = "Set-Alias g git\r\n# café\r\nWrite-Host 'hé'"  # no line break at the end
                self.write(start + mine.encode(codec))
                self.run_cmd("powershell", "--install")
                data = self.read()
                self.assertEqual(data, start + (mine + "\r\n" + BLOCK.replace("\n", "\r\n")).encode(codec))
                self.run_cmd("powershell", "--uninstall")
                self.assertEqual(self.read(), start + (mine + "\r\n").encode(codec))

    def test_uninstall_takes_out_only_the_block(self):
        before, after = "Import-Module posh-git\n", "Set-Alias g git\n"
        self.write((before + BLOCK + after).encode())
        out = self.run_cmd("powershell", "--uninstall")
        self.assertIn("PowerShell completion removed from " + self.path, out)
        self.assertEqual(self.read(), (before + after).encode())
        self.assertIn("not in your profile", self.run_cmd("powershell", "--uninstall"))

    def test_an_old_block_is_updated_in_place(self):
        self.write(("a\n" + ccbar.PROFILE_BEGIN + "\nold line\n" + ccbar.PROFILE_END + "\nb\n").encode())
        self.assertIn("updated in", self.run_cmd("powershell", "--install"))
        self.assertEqual(self.read(), ("a\n" + BLOCK + "b\n").encode())

    def test_a_line_of_your_own_is_enough(self):
        mine = b"ccbar completion powershell | Out-String | Invoke-Expression\n"
        self.write(mine)
        self.assertIn("a line of yours", self.run_cmd("powershell", "--install"))
        self.assertEqual(self.read(), mine)
        self.write(b"# ccbar completion powershell | Out-String | Invoke-Expression\n")  # commented out: not enough
        self.run_cmd("powershell", "--install")
        self.assertIn(ccbar.PROFILE_BEGIN.encode(), self.read())

    def test_both_powershells_and_the_execution_policy(self):
        other = os.path.join(self.tmp, "Documents", "WindowsPowerShell", "profile.ps1")
        self.profiles = [ccbar.Profile(self.path, "PowerShell", "RemoteSigned"),
                         ccbar.Profile(other, "Windows PowerShell", "Restricted")]
        out = self.run_cmd("powershell", "--install")
        self.assertIn(self.path + " (PowerShell)", out)
        self.assertIn(other + " (Windows PowerShell)", out)
        self.assertIn("Set-ExecutionPolicy -Scope CurrentUser RemoteSigned", out)
        with open(other, "rb") as f:
            self.assertIn(ccbar.PROFILE_BEGIN.encode(), f.read())

    def test_ccbar_uninstall_takes_it_out(self):
        self.write(("x\n" + BLOCK).encode())
        with isolated(), mock.patch.object(ccbar, "powershell_profiles", return_value=self.profiles):
            out = self.run_cmd(cmd=ccbar.cmd_uninstall)
        self.assertIn("PowerShell completion removed", out)
        self.assertEqual(self.read(), b"x\n")

    def test_no_powershell(self):
        self.profiles = []
        for option in ("--install", "--uninstall"):
            with self.assertRaises(ValueError) as e:
                self.run_cmd("powershell", option)
            self.assertIn("no PowerShell found", str(e.exception))
        with isolated():  # ccbar uninstall says nothing about it
            self.assertNotIn("PowerShell", self.run_cmd(cmd=ccbar.cmd_uninstall))


class PowerShellLookup(unittest.TestCase):
    """Where the profiles are: what each PowerShell answers, or the usual folder of one that is gone."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        env = {k: v for k, v in os.environ.items() if k not in ("CCBAR_TEST_POWERSHELL_PROFILES", "XDG_CONFIG_HOME")}
        for patch in (mock.patch.dict(os.environ, env, clear=True), mock.patch.object(ccbar, "HOME", self.tmp)):
            patch.start()
            self.addCleanup(patch.stop)

    def lookup(self, windows, shells, answers=None):
        with mock.patch.object(ccbar, "WINDOWS", windows), \
                mock.patch.object(shutil, "which", side_effect=lambda exe: exe if exe in shells else None), \
                mock.patch.object(ccbar, "ask_powershell", side_effect=lambda exe: (answers or {}).get(exe)):
            return [(p.path, p.shell, p.policy) for p in ccbar.powershell_profiles()]

    def test_none(self):
        self.assertEqual(self.lookup(False, []), [])
        self.assertEqual(self.lookup(True, []), [])
        self.assertEqual(self.lookup(True, ["pwsh", "powershell"]), [])  # here, but no answer and no folder

    def test_asks_each_powershell(self):
        moved = os.path.join(self.tmp, "OneDrive", "Documents")  # OneDrive moved Documents: PowerShell knows
        answers = {"pwsh": (os.path.join(moved, "PowerShell", "profile.ps1"), "RemoteSigned"),
                   "powershell": (os.path.join(moved, "WindowsPowerShell", "profile.ps1"), "Restricted")}
        self.assertEqual(self.lookup(True, ["pwsh", "powershell"], answers),
                         [(answers["pwsh"][0], "PowerShell", "RemoteSigned"),
                          (answers["powershell"][0], "Windows PowerShell", "Restricted")])
        self.assertEqual(self.lookup(False, ["pwsh", "powershell"], answers),  # no Windows PowerShell elsewhere
                         [(answers["pwsh"][0], "PowerShell", "RemoteSigned")])

    def test_a_gone_powershell_with_its_folder(self):
        moved = os.path.join(self.tmp, "OneDrive", "Documents")
        os.makedirs(os.path.join(moved, "PowerShell"))  # PowerShell 7 was here, in the Documents 5.1 names
        answers = {"powershell": (os.path.join(moved, "WindowsPowerShell", "profile.ps1"), "RemoteSigned")}
        self.assertEqual(self.lookup(True, ["powershell"], answers),
                         [(answers["powershell"][0], "Windows PowerShell", "RemoteSigned"),
                          (os.path.join(moved, "PowerShell", "profile.ps1"), "PowerShell", "")])
        os.makedirs(os.path.join(self.tmp, "Documents", "WindowsPowerShell"))
        self.assertEqual(self.lookup(True, []),
                         [(os.path.join(self.tmp, "Documents", "WindowsPowerShell", "profile.ps1"),
                           "Windows PowerShell", "")])
        os.makedirs(os.path.join(self.tmp, ".config", "powershell"))
        self.assertEqual(self.lookup(False, []),
                         [(os.path.join(self.tmp, ".config", "powershell", "profile.ps1"), "PowerShell", "")])
        os.environ["XDG_CONFIG_HOME"] = os.path.join(self.tmp, "xdg")
        self.assertEqual(self.lookup(False, []), [])

    def test_the_answer(self):
        path = os.path.join(self.tmp, "Dökümanlar", "PowerShell", "profile.ps1")  # any name, whatever the code page
        out = base64.b64encode(path.encode()).decode() + "\r\nRestricted\r\n"
        done = subprocess.CompletedProcess([], 0, out, "")
        with mock.patch.object(subprocess, "run", return_value=done) as run:
            self.assertEqual(ccbar.ask_powershell("pwsh"), (path, "Restricted"))
        self.assertEqual(run.call_args[0][0][:3], ["pwsh", "-NoProfile", "-NonInteractive"])
        with mock.patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 1, out[:-12], "")):
            self.assertEqual(ccbar.ask_powershell("powershell"), (path, ""))  # no policy: the path is enough
        for result in (subprocess.CompletedProcess([], 0, "", ""),
                       subprocess.CompletedProcess([], 0, "not base64!", ""), OSError("gone"),
                       subprocess.TimeoutExpired("pwsh", 60)):
            with self.subTest(result), mock.patch.object(subprocess, "run", **(
                    {"side_effect": result} if isinstance(result, Exception) else {"return_value": result})):
                self.assertIsNone(ccbar.ask_powershell("pwsh"))

    def test_the_tests_never_touch_the_real_profile(self):
        os.environ["CCBAR_TEST_POWERSHELL_PROFILES"] = os.pathsep.join(["a.ps1", "b.ps1"])
        with mock.patch.object(ccbar, "ask_powershell") as ask:
            self.assertEqual([p.path for p in ccbar.powershell_profiles()], ["a.ps1", "b.ps1"])
        ask.assert_not_called()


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
                f.write(f'#!/bin/sh\nexec "{RUN[0]}" "{RUN[1]}" "$@"\n')
            os.chmod(os.path.join(bin_dir, "ccbar"), 0o755)
        else:
            with open(os.path.join(bin_dir, "ccbar.cmd"), "w") as f:
                f.write(f'@"{RUN[0]}" "{RUN[1]}" %*\n')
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
        self.assertEqual(out["ccbar theme "].split(), ["--force", "new", "add", "import", "use", "delete"])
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
                 "ccbar completion ", "ccbar completion pwsh ", "ccbar theme ", "ccbar restore sp", "ccbar restore su", "ccbar load 'my"]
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
                self.assertEqual(out["ccbar completion pwsh "], "--install|ParameterName --uninstall|ParameterName")
                self.assertEqual(out["ccbar theme "], "--force|ParameterName new|ParameterValue add|ParameterValue "
                                                      "import|ParameterValue use|ParameterValue delete|ParameterValue")
                self.assertEqual(out["ccbar restore sp"], "'space it.json'|ProviderItem")
                self.assertEqual(out["ccbar restore su"], f"'sub dir{sep}'|ProviderContainer")
                self.assertEqual(out["ccbar load 'my"], "my-layout.json|ProviderItem")

    @staticmethod
    def tab_script(lines, before=""):
        """A PowerShell script that prints, for each line, what Tab offers at its end."""
        return (before + "foreach ($l in @(" + ", ".join("'" + l.replace("'", "''") + "'" for l in lines) + ")) {\n"
                "  $r = TabExpansion2 -inputScript $l -cursorColumn $l.Length\n"
                "  Write-Output ($l + '=' + (@($r.CompletionMatches | ForEach-Object { $_.CompletionText }) -join ' '))\n"
                "}\n")

    @unittest.skipUnless(POWERSHELLS, "no PowerShell")
    def test_powershell_install(self):
        """--install into a profile in a temporary folder, then a new session gets the completion from it. On Linux
        and macOS, pwsh finds its profile under HOME: a temporary HOME, and the session runs its profile as usual. On
        Windows the profile is in Documents, which no variable moves: --install writes where
        CCBAR_TEST_POWERSHELL_PROFILES says, and the session runs that file itself."""
        quiet = {"POWERSHELL_TELEMETRY_OPTOUT": "1", "POWERSHELL_UPDATECHECK": "Off"}
        lines = ["ccbar load fr", "ccbar completion pwsh "]
        expected = {"ccbar load fr": "framed", "ccbar completion pwsh ": "--install --uninstall"}
        base = self.env
        for exe in self.POWERSHELLS:
            with self.subTest(exe):
                home = tempfile.mkdtemp(dir=self.tmp)
                env = self.env = dict(base, **quiet)
                if UNIX:
                    env.update(HOME=home, XDG_CONFIG_HOME=os.path.join(home, ".config"))
                    profile = self.shell(exe, "-NoProfile", "-NonInteractive", "-Command",
                                         "Write-Output ('p=' + $PROFILE.CurrentUserAllHosts)")["p"]
                    self.assertTrue(profile.startswith(home + os.sep), profile)  # never the real one
                    session = [exe, "-NonInteractive"]  # no -NoProfile: the profile runs
                    before = ""
                else:
                    profile = os.path.join(home, "Documents", "PowerShell", "profile.ps1")
                    env["CCBAR_TEST_POWERSHELL_PROFILES"] = profile
                    session = [exe, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass"]
                    before = ". '" + profile.replace("'", "''") + "'\n"
                r = subprocess.run([*RUN, "completion", "powershell", "--install"], env=env,
                                   capture_output=True, text=True, timeout=120)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn(profile, r.stdout)
                with open(profile) as f:
                    self.assertEqual(f.read().count(ccbar.PROFILE_BEGIN), 1)
                encoded = base64.b64encode(self.tab_script(lines, before).encode("utf-16-le")).decode()
                self.assertEqual(self.shell(*session, "-EncodedCommand", encoded), expected)
                r = subprocess.run([*RUN, "completion", "pwsh", "--uninstall"], env=env,
                                   capture_output=True, text=True, timeout=120)
                self.assertEqual(r.returncode, 0, r.stderr)
                with open(profile) as f:
                    self.assertNotIn(ccbar.PROFILE_BEGIN, f.read())

    @unittest.skipUnless(POWERSHELLS, "no PowerShell")
    def test_powershell_lookup(self):  # only reads: where this PowerShell keeps its profile
        for exe in self.POWERSHELLS:
            with self.subTest(exe):
                with mock.patch.object(subprocess, "run", wraps=subprocess.run) as run:
                    answer = ccbar.ask_powershell(exe)
                policies = ("Unrestricted", "RemoteSigned", "AllSigned", "Restricted", "Bypass", "Undefined")
                if not answer or answer[1] not in policies:  # what it said, to see why
                    self.fail(repr(subprocess.run(*run.call_args[0], **run.call_args[1])))
                path = answer[0]
                self.assertEqual(os.path.basename(path).lower(), "profile.ps1")
                self.assertEqual(os.path.basename(os.path.dirname(path)).lower(),
                                 {"pwsh": "powershell", "powershell": "windowspowershell"}[exe])


if __name__ == "__main__":
    unittest.main()
