"""What the tests share: ccbar, the code under test, and how to run it in isolation.

The tests run on ccbar.py, the single file that ships (the default), or on the package it is made from, src/ccbar/,
with CCBAR_TEST_TARGET=src. Either way `ccbar` is one module with every name of ccbar: in the package's case, a
view of all its modules (Package). Patch names on it as on ccbar.py (mock.patch.object(ccbar, "CONF_PATH", ...)):
the view sets them in every module that holds them, so the code that imported them by name sees the new value.
"""
import contextlib
import importlib.util
import os
import re
import shutil
import sys
import tempfile
import types
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "ccbar.py")
PACKAGE = os.path.join(ROOT, "src", "ccbar")
TARGET = os.environ.get("CCBAR_TEST_TARGET") or "bundle"
if TARGET not in ("bundle", "src"):
    raise SystemExit(f"CCBAR_TEST_TARGET: bundle (ccbar.py, the default) or src (src/ccbar/), not {TARGET!r}")
FROM_SRC = TARGET == "src"
# about ccbar.py itself (its text, how it is made, a copy of it run alone): not run on the package
bundle_only = unittest.skipIf(FROM_SRC, "about the single file ccbar.py")


class Package(types.ModuleType):
    """The package src/ccbar/ as one module, like ccbar.py: the names of all its modules (each is defined in one,
    tools/bundle.py makes sure of it, and imported by name into the others). Setting or deleting a name does it
    in every module that has it: mock.patch.object(ccbar, "CONF_PATH", path) reaches the functions of config.py,
    settings.py... that read CONF_PATH, as it does in ccbar.py."""

    def __init__(self, package):
        super().__init__(package.__name__, package.__doc__)
        prefix = package.__name__ + "."
        modules = [m for name, m in sorted(sys.modules.items()) if name == package.__name__ or name.startswith(prefix)]
        self.__dict__["_modules"] = modules
        for m in modules:
            for name, value in vars(m).items():
                # not the attributes the package gets for its modules (ccbar.config...): the names of the code only
                if not (name.startswith("__") and name.endswith("__")) and value not in modules:
                    self.__dict__.setdefault(name, value)
        for name in ("__file__", "__path__", "__version__"):
            self.__dict__[name] = getattr(package, name)

    def __setattr__(self, name, value):
        for m in self._modules:
            if name in vars(m):
                setattr(m, name, value)
        super().__setattr__(name, value)

    def __delattr__(self, name):
        for m in self._modules:
            if name in vars(m):
                delattr(m, name)
        super().__delattr__(name)


def load(name="ccbar", env=None):
    """A copy of ccbar (the file or the package) imported under `name`, with `env` set while it loads (it reads
    the language then, for instance)."""
    if FROM_SRC:
        spec = importlib.util.spec_from_file_location(name, os.path.join(PACKAGE, "__init__.py"),
                                                      submodule_search_locations=[PACKAGE])
    else:
        spec = importlib.util.spec_from_file_location(name, SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # the package's modules import from it
    try:
        with mock.patch.dict(os.environ, env or {}):
            spec.loader.exec_module(module)
    except BaseException:
        del sys.modules[name]
        raise
    if FROM_SRC:  # what `import ccbar` gives then (tools/docs.py...): the whole of it, as ccbar.py would
        module = sys.modules[name] = Package(module)
    return module


# RUN: ccbar in a process (python3 src/ccbar runs its __main__.py); IMPORT_DIR: where `import ccbar` finds it
if FROM_SRC:
    ccbar = load()
    RUN, IMPORT_DIR = [sys.executable, PACKAGE], os.path.dirname(PACKAGE)
else:
    sys.path.insert(0, ROOT)
    import ccbar  # noqa: E402
    RUN, IMPORT_DIR = [sys.executable, SCRIPT], ROOT
NOW = 1_796_220_000  # Wed 2026-12-02 14:00 UTC: every test renders at this instant
ANSI = re.compile(r"\x1b\[[0-9;]*m|\x1b\]8;;[^\x07]*\x07")


def plain(text):
    return ANSI.sub("", text)


@contextlib.contextmanager
def frozen_time():
    with mock.patch("time.time", return_value=float(NOW)):
        yield


@contextlib.contextmanager
def isolated(module=None):
    """Point ccbar's config and Claude Code settings at a fresh temporary folder (in `module`: a copy of ccbar,
    such as one in another language, in tests/test_languages.py)."""
    module = module or ccbar
    tmp = tempfile.mkdtemp(prefix="ccbar-test-")
    conf = os.path.join(tmp, "ccbar")
    paths = {
        "CONF_DIR": conf, "CONF_PATH": os.path.join(conf, "config.json"),
        "LAST_INPUT": os.path.join(conf, "last-input.json"), "LAST_COLUMNS": os.path.join(conf, "last-columns"),
        "PRESETS_DIR": os.path.join(conf, "presets"),
        "TRUST_PATH": os.path.join(conf, "trusted.json"),
        "HISTORY": os.path.join(conf, "history.json"),
        "THEMES_DIR": os.path.join(conf, "themes"),
        "PLUGINS_DIR": os.path.join(conf, "elements"),
        "UPDATE_CHECK": os.path.join(conf, "update-check.json"),
        "GIT_BRANCHES": os.path.join(conf, "git-branches.json"),
        "TRANSCRIPTS": os.path.join(conf, "transcripts.json"),
        "PR_CHECKS": os.path.join(conf, "pr-checks.json"),
        "SYSTEM_CACHE": os.path.join(conf, "system.json"),
        "CMD_CACHE": os.path.join(conf, "commands.json"),
        "STATE_PATH": os.path.join(conf, "state.json"),
        "BACKUPS_DIR": os.path.join(conf, "backups"),
        "SETTINGS": os.path.join(tmp, "claude", "settings.json"),
    }
    try:
        # no launcher written next to the ccbar.py under test (tests/test_speed.py covers it), no update check,
        # no ccbar left waiting for a quota's reset
        with mock.patch.multiple(module, **paths), mock.patch.object(module, "launcher", return_value=None), \
                mock.patch.object(module, "check_in_background"), \
                mock.patch.object(module, "wait_in_background"), \
                mock.patch.object(module, "powershell_profiles", return_value=[]):  # never the real profile
            yield tmp
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def render(cfg, width, data=None):
    """Render a config at a fixed width with the sample data, at the frozen instant."""
    cfg = ccbar.normalize_config(dict(cfg, width=width))
    with frozen_time():
        sample = data is None
        return ccbar.render_text(ccbar.sample_data() if sample else data, cfg, "", sample=sample)


def preset(name):
    return ccbar.normalize_config(ccbar.read_preset(name))
