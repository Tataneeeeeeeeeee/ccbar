"""Packages (pipx / pip, AUR, Homebrew): how ccbar recognizes them, and the packaging files."""
import os
import re
import unittest
from unittest import mock

from .helpers import ROOT, ccbar, isolated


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

    def test_status_line_command(self):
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
        self.assertIn('ln -s "/usr/lib/$pkgname/ccbar.py" "$pkgdir/usr/bin/ccbar"', read("packaging", "aur", "PKGBUILD"))
        self.assertIn('bin.install_symlink libexec/"ccbar.py" => "ccbar"', read("packaging", "homebrew", "ccbar.rb"))
        self.assertEqual(ccbar.managed_by("/usr/lib/ccbar/ccbar.py"), "pacman")


if __name__ == "__main__":
    unittest.main()
