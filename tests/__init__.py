"""ccbar test suite: python3 -m unittest -v   (UPDATE_GOLDEN=1 rewrites the snapshots)

The environment is fixed before ccbar is imported: English, UTC, C locale, and config / Claude
folders in a temporary directory so the tests never touch the real ones.
"""
import os
import tempfile
import time

_TMP = tempfile.mkdtemp(prefix="ccbar-tests-")
os.environ.update({
    "CCBAR_LANG": "en", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TZ": "UTC",
    "CCBAR_HOME": os.path.join(_TMP, "ccbar"), "CLAUDE_CONFIG_DIR": os.path.join(_TMP, "claude"),
})
os.environ.pop("COLUMNS", None)
if hasattr(time, "tzset"):  # not on Windows, whose CI runners are on UTC anyway
    time.tzset()
