import contextlib
import os
import re
import shutil
import sys
import tempfile
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import ccbar  # noqa: E402

SCRIPT = os.path.join(ROOT, "ccbar.py")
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
    such as the French one of tests/test_french.py)."""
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
        "UPDATE_CHECK": os.path.join(conf, "update-check.json"),
        "STATE_PATH": os.path.join(conf, "state.json"),
        "SETTINGS": os.path.join(tmp, "claude", "settings.json"),
    }
    try:
        # no launcher written next to the ccbar.py under test (tests/test_speed.py covers it), no update check
        with mock.patch.multiple(module, **paths), mock.patch.object(module, "launcher", return_value=None), \
                mock.patch.object(module, "check_in_background"), \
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
