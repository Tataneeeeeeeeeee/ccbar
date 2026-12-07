"""src/ccbar/ is a package that imports and runs on its own, as ccbar.py does (whichever CCBAR_TEST_TARGET runs)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from .helpers import FROM_SRC, PACKAGE, ROOT, ccbar, isolated

SRC = os.path.dirname(PACKAGE)


def module_names():
    """ccbar, ccbar.paths, ccbar.editor, ccbar.editor.core..."""
    out = []
    for folder, dirs, files in os.walk(PACKAGE):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for f in files:
            if f.endswith(".py") and f != "__main__.py":
                parts = os.path.relpath(os.path.join(folder, f), PACKAGE)[:-3].split(os.sep)
                out.append(".".join(["ccbar"] + (parts[:-1] if parts[-1] == "__init__" else parts)))
    return sorted(out)


def run(args, cwd=None, env=None, **kw):
    env = dict({k: v for k, v in os.environ.items() if k != "PYTHONPATH"}, **(env or {}))
    return subprocess.run([sys.executable, *args], cwd=cwd or tempfile.gettempdir(), env=env, capture_output=True,
                          text=True, encoding="utf-8", **kw)


class Imports(unittest.TestCase):
    def test_every_module_first(self):
        """No cycle at import time, whichever module is imported first."""
        code = ("import sys\nsys.path.insert(0, sys.argv[1])\nfor name in sys.argv[2:]:\n"
                "    for m in [m for m in sys.modules if m == 'ccbar' or m.startswith('ccbar.')]:\n"
                "        del sys.modules[m]\n"
                "    try:\n        __import__(name)\n    except Exception as e:\n        print(name, repr(e))\n")
        modules = module_names()
        self.assertGreater(len(modules), 30)
        r = run(["-c", code, SRC, *modules])
        self.assertEqual((r.returncode, r.stdout), (0, ""), r.stderr)

    def test_import_ccbar(self):
        r = run(["-c", "import ccbar; print(ccbar.__file__, ccbar.__version__, ccbar.main.__module__)"],
                env={"PYTHONPATH": SRC})
        self.assertEqual(r.returncode, 0, r.stderr)
        path, version, module = r.stdout.split()
        self.assertEqual(os.path.realpath(path), os.path.realpath(os.path.join(PACKAGE, "__init__.py")))
        self.assertEqual((version, module), (ccbar.__version__, "ccbar.cli"))


class Runs(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="ccbar-package-")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.env = {"CCBAR_HOME": os.path.join(self.dir, "home"), "CLAUDE_CONFIG_DIR": os.path.join(self.dir, "claude"),
                    "CCBAR_LANG": "en", "COLUMNS": "100", "NO_COLOR": "1"}

    def test_python_m_ccbar(self):
        r = run(["-m", "ccbar", "--version"], env=dict(self.env, PYTHONPATH=SRC))
        self.assertEqual((r.returncode, r.stdout.strip()), (0, f"ccbar {ccbar.__version__}"), r.stderr)
        r = run(["-m", "ccbar", "preview", "-s"], env=dict(self.env, PYTHONPATH=SRC))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Opus 5.5", r.stdout)

    def test_the_folder_as_a_script(self):
        r = run([PACKAGE, "preview", "minimal", "-s"], env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Opus 5.5", r.stdout)

    def test_install_from_the_package(self):
        """Its copy is the folder: the launcher goes next to it and imports the package, so Claude Code's command
        works (tried on a copy of src/: the launcher is written next to the package)."""
        src = os.path.join(self.dir, "src")
        shutil.copytree(PACKAGE, os.path.join(src, "ccbar"), ignore=shutil.ignore_patterns("__pycache__"))
        r = run([os.path.join(src, "ccbar"), "install"], env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(os.path.join(self.dir, "claude", "settings.json"), encoding="utf-8") as f:
            command = json.load(f)["statusLine"]["command"]
        launcher = os.path.join(os.path.realpath(src), "ccbar_run.py")
        self.assertIn(launcher.replace(os.sep, "/"), command.replace('"', "").replace(os.sep, "/"))
        r = run([launcher, "render"], env=self.env, input=json.dumps({"model": {"display_name": "Opus 5.5"}}))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Opus 5.5", r.stdout)


@unittest.skipUnless(FROM_SRC, "the package's tests (CCBAR_TEST_TARGET=src)")
class Patching(unittest.TestCase):
    """ccbar in the tests is every module of the package in one: a name patched on it is patched in each module
    that holds it."""

    def test_reaches_every_module(self):
        holders = [m for name, m in sys.modules.items() if name.startswith("ccbar.") and "CONF_PATH" in vars(m)]
        self.assertGreater(len(holders), 5)
        with isolated() as tmp:
            for m in holders:
                self.assertTrue(m.CONF_PATH.startswith(tmp), m.__name__)
            ccbar.write_json(ccbar.CONF_PATH, {"lines": []})
            self.assertEqual(ccbar.load_config()["lines"], [])  # config.py reads the patched path
        for m in holders:
            self.assertEqual(m.CONF_PATH, ccbar.CONF_PATH)
            self.assertFalse(m.CONF_PATH.startswith(tmp))

    def test_the_package_itself(self):
        self.assertTrue(os.path.isdir(ccbar.SELF))
        self.assertEqual(os.path.realpath(ccbar.SELF), os.path.realpath(PACKAGE))
        self.assertTrue(ccbar.__doc__.startswith("ccbar - build your own Claude Code status line."))
        self.assertIs(sys.modules["ccbar"], ccbar)  # what import ccbar gives (tools/docs.py)
        self.assertNotEqual(os.path.realpath(ccbar.__file__), os.path.realpath(os.path.join(ROOT, "ccbar.py")))


if __name__ == "__main__":
    unittest.main()
