"""Packages (pipx / pip, AUR, Homebrew): how ccbar recognizes them, and the packaging files."""
import os
import re
import sys
import unittest
from unittest import mock

from .helpers import ROOT, bundle_only, ccbar, isolated


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


class Managed(unittest.TestCase):
    def test_who_installed_this_copy(self):
        cases = {
            "/home/u/.local/share/pipx/venvs/ccbar-statusline/lib/python3.13/site-packages/ccbar.py": "pipx",
            "/opt/homebrew/Cellar/ccbar/1.6.0/libexec/ccbar.py": "brew",
            "/usr/lib/ccbar/ccbar.py": "pacman",
            "/usr/lib/python3/dist-packages/ccbar.py": "pip",
            "/home/u/.local/lib/python3.12/site-packages/ccbar.py": "pip",
            "/home/u/.local/share/ccbar/ccbar.py": None,  # the curl installer
            "/home/u/src/ccbar/ccbar.py": None,  # a clone
        }
        for path, manager in cases.items():
            with self.subTest(path=path):
                self.assertEqual(ccbar.managed_by(path), manager)

    def test_a_pipx_venv_anywhere(self):
        with isolated() as tmp:
            open(os.path.join(tmp, "pipx_metadata.json"), "w").close()
            path = os.path.join(tmp, "lib", "site-packages", "ccbar.py")
            with mock.patch.object(ccbar.sys, "prefix", tmp):
                self.assertEqual(ccbar.managed_by(path), "pipx")

    @mock.patch.object(ccbar, "WINDOWS", False)
    @mock.patch.object(ccbar, "launcher", return_value=None)
    def test_status_line_command(self, _launcher):
        with mock.patch.object(ccbar, "SELF", "/home/u/.local/share/ccbar/ccbar.py"):
            self.assertEqual(ccbar.statusline_command(), "python3 /home/u/.local/share/ccbar/ccbar.py render")
        with mock.patch.object(ccbar, "SELF", "/opt/homebrew/Cellar/ccbar/1.6.0/libexec/ccbar.py"), \
                mock.patch("shutil.which", return_value="/opt/homebrew/bin/ccbar"):
            self.assertEqual(ccbar.statusline_command(), "/opt/homebrew/bin/ccbar render")
        with mock.patch.object(ccbar, "SELF", "/usr/lib/ccbar/ccbar.py"), mock.patch("shutil.which", return_value=None):
            self.assertEqual(ccbar.statusline_command(), "python3 /usr/lib/ccbar/ccbar.py render")

    def test_update_points_at_the_package_manager(self):
        for path, hint in (("/opt/homebrew/Cellar/ccbar/1.6.0/libexec/ccbar.py", "brew upgrade ccbar"),
                           ("/usr/lib/ccbar/ccbar.py", "yay -Syu ccbar")):
            with self.subTest(path=path), mock.patch.object(ccbar, "SELF", path), \
                    mock.patch.object(ccbar, "fetch_source", side_effect=AssertionError("downloaded")):
                with self.assertRaises(ValueError) as e:
                    ccbar.cmd_update([])
                self.assertIn(hint, str(e.exception))

    @mock.patch.object(ccbar, "WINDOWS", True)
    @mock.patch.object(ccbar, "launcher", return_value=None)
    def test_status_line_command_on_windows(self, _launcher):
        with mock.patch.object(ccbar, "SELF", "C:\\Users\\me\\.local\\share\\ccbar\\ccbar.py"), \
                mock.patch.object(sys, "executable", "C:\\Program Files\\Python313\\python.exe"):
            self.assertEqual(ccbar.statusline_command(),
                             '"C:/Program Files/Python313/python.exe" "C:/Users/me/.local/share/ccbar/ccbar.py" render')
        pipx = "C:\\Users\\me\\pipx\\venvs\\ccbar-statusline\\Lib\\site-packages\\ccbar.py"
        with mock.patch.object(ccbar, "SELF", pipx), \
                mock.patch("shutil.which", return_value="C:\\Users\\me\\.local\\bin\\ccbar.exe"):
            self.assertEqual(ccbar.managed_by(), "pipx")
            self.assertEqual(ccbar.statusline_command(), '"C:/Users/me/.local/bin/ccbar.exe" render')
        self.assertEqual(ccbar.managed_by("C:\\Python\\Lib\\site-packages\\ccbar.py"), "pip")

    @mock.patch.object(ccbar, "WINDOWS", True)
    def test_doctor_reads_windows_paths(self):
        with isolated():
            ccbar.write_json(ccbar.SETTINGS, {"statusLine": {"type": "command",
                                                             "command": '"C:\\nope\\ccbar.py" render'}})
            fails = [t for level, t, _h in ccbar.doctor_checks(os.getcwd()) if level == "fail"]
        self.assertIn("the status line command points at a missing file: C:/nope/ccbar.py", fails)

    @bundle_only
    @unittest.skipIf(os.name == "nt", "a script run by its shebang")
    def test_doctor_accepts_a_launcher(self):
        with isolated():
            ccbar.write_json(ccbar.SETTINGS, {"statusLine": {"type": "command", "command": f"{ccbar.SELF} render"}})
            checks = ccbar.doctor_checks(os.getcwd())
        self.assertFalse(any("another copy" in t for _l, t, _h in checks))
        self.assertFalse(any(level == "fail" for level, _t, _h in checks), checks)


class Files(unittest.TestCase):
    def test_pyproject(self):
        text = read("pyproject.toml")
        self.assertIn('name = "ccbar-statusline"', text)
        self.assertIn('ccbar = "ccbar:main"', text)
        self.assertIn('version = { attr = "ccbar.__version__" }', text)
        self.assertIn('py-modules = ["ccbar"]', text)

    def test_packages_follow_the_version(self):
        pkgbuild = read("packaging", "aur", "PKGBUILD")
        self.assertEqual(re.search(r"^pkgver=(.+)$", pkgbuild, re.M).group(1), ccbar.__version__)
        self.assertIn(f'/v{ccbar.__version__}.tar.gz"', read("packaging", "homebrew", "ccbar.rb"))

    def test_packages_install_the_same_command(self):
        # a launcher that imports ccbar, not a link to ccbar.py: a script is compiled at every run, a module once
        aur, brew = read("packaging", "aur", "PKGBUILD"), read("packaging", "homebrew", "ccbar.rb")
        self.assertIn(""""sys.path.insert(0, '/usr/lib/$pkgname')" 'import ccbar' 'ccbar.main()'""", aur)
        self.assertIn('python -m compileall -q -d "/usr/lib/$pkgname" "$pkgdir/usr/lib/$pkgname"', aur)
        self.assertIn('sys.path.insert(0, "#{libexec}")\n      import ccbar\n      ccbar.main()', brew)
        self.assertIn('system python, "-m", "compileall", "-q", libexec', brew)
        self.assertNotIn("ln -s", aur)
        self.assertNotIn("install_symlink", brew)
        self.assertEqual(ccbar.managed_by("/usr/lib/ccbar/ccbar.py"), "pacman")


if __name__ == "__main__":
    unittest.main()
