"""Elements of your own, written in Python: the py element runs ~/.config/ccbar/elements/NAME.py.

Such a file defines a function, render(session, options), that returns what the element shows:

    def render(session, options):
        # session: the JSON Claude Code sent (a dict); options: {"arg": the element's Argument option,
        # "compact": 0, then 1 when the row is too narrow, "sample": True in a preview with sample data,
        # "now": the time of the render, in seconds}
        return "text"                                # or a list of parts: [("text", "green"), (" x", None, "dim")]

Its code runs in ccbar's own process, at each render: no shell to start, so it costs less than a cmd element, but
it must be quick, and it is yours, as a command is: a layout from elsewhere (a project's .ccbar.json not trusted,
the gallery, a preview) never runs it. A file that is missing, cannot be compiled or fails shows nothing; ccbar
doctor says why."""

import os
import re

from .i18n import _
from .paths import PLUGINS_DIR


PLUGIN_NAME = re.compile(r"[A-Za-z0-9_-]{1,64}")
_plugins = {}  # path -> (mtime, size, render function or the error), in this process
PLUGIN_TEXT = re.compile(r"[\x00-\x1f\x7f-\x9f]")


def plugin_path(name):
    return os.path.join(PLUGINS_DIR, f"{name}.py")


def load_plugin(name):
    """The render function of plugin `name`. Raises ValueError with what is wrong."""
    if not isinstance(name, str) or not PLUGIN_NAME.fullmatch(name):
        raise ValueError(_("'{name}' is not a plugin name (letters, digits, - and _)", name=name))
    path = plugin_path(name)
    try:
        st = os.stat(path)
    except OSError:
        raise ValueError(_("no file {path}", path=path))
    hit = _plugins.get(path)
    if hit and hit[:2] == (st.st_mtime_ns, st.st_size):
        if isinstance(hit[2], ValueError):
            raise hit[2]
        return hit[2]
    try:
        with open(path, encoding="utf-8") as f:
            code = compile(f.read(), path, "exec")
        space = {"__name__": f"ccbar_element_{name}", "__file__": path}
        exec(code, space)
        fn = space.get("render")
        if not callable(fn):
            raise ValueError(_("{path} has no function render(session, options)", path=path))
    except ValueError as e:
        _plugins[path] = (st.st_mtime_ns, st.st_size, e)
        raise
    except Exception as e:  # a syntax error, an import that fails...
        err = ValueError(f"{path}: {type(e).__name__}: {e}")
        _plugins[path] = (st.st_mtime_ns, st.st_size, err)
        raise err
    _plugins[path] = (st.st_mtime_ns, st.st_size, fn)
    return fn


def plugin_parts(value):
    """[(text, color, style)] of what a plugin returned: a text, or a list of (text[, color[, style]]); None for
    anything else. Control characters are dropped: a part is text, not a way to move the cursor."""
    if value is None or value == "":
        return None
    if isinstance(value, str):
        value = [(value,)]
    if not isinstance(value, (list, tuple)):
        return None
    out = []
    for part in value:
        if isinstance(part, str):
            part = (part,)
        if not isinstance(part, (list, tuple)) or not part or not isinstance(part[0], str):
            return None
        text = PLUGIN_TEXT.sub("", part[0])
        color = part[1] if len(part) > 1 and isinstance(part[1], str) else None
        style = part[2] if len(part) > 2 and part[2] in ("bold", "dim") else ""
        if text:
            out.append((text, color, style))
    return out or None


def list_plugins():
    try:
        return sorted(f[:-3] for f in os.listdir(PLUGINS_DIR) if f.endswith(".py") and PLUGIN_NAME.fullmatch(f[:-3]))
    except OSError:
        return []
