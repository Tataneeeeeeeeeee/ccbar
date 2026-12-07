"""class Editor, the mixins put together, and how the editor starts (ccbar, ccbar edit)."""

import locale
import os
import sys

from .. import USAGE
from ..config import load_config, write_json
from ..i18n import _
from ..paths import CONF_PATH, PROJECT_FILE
from ..presets import layout_commands, layout_of
from ..project import find_project, project_config, trust
from ..whats_new import news_at_start
from .add_dialog import AddMixin
from .chrome import ChromeMixin
from .core import CoreMixin
from .input import InputMixin
from .inspector import InspectorMixin
from .key_list import KeysMixin
from .news_view import NewsMixin
from .presets_view import PresetsMixin
from .settings_view import SettingsMixin
from .share_dialog import ShareMixin
from .theme_editor import ThemeEditorMixin
from .themes_view import ThemesMixin
from .usage_view import UsageMixin
from .welcome import WelcomeMixin


class Editor(CoreMixin, InputMixin, ChromeMixin, InspectorMixin, AddMixin, ThemesMixin, ThemeEditorMixin,
             PresetsMixin, ShareMixin, UsageMixin, SettingsMixin, WelcomeMixin, KeysMixin, NewsMixin):
    # The editor is split by concern into the mixins of this folder; a method keeps its name whichever holds it.
    # How the views work (VIEWS, open_view(), view_switch()) is explained at the top of ChromeMixin (chrome.py).
    pass


def editable_config(path):
    """The config the editor shows for a layout file: yours with the file applied, or yours if it is new."""
    if not os.path.exists(path):
        return load_config()
    cfg, commands, trusted = project_config(load_config(), path)
    if not trusted:
        raise ValueError(_(f"{path} runs commands you have not trusted: check them with ccbar project, then ccbar trust",
                           f"{path} lance des commandes non approuvées : vérifie-les avec ccbar project, puis ccbar trust"))
    return cfg


def write_layout_file(path, cfg):
    """Write a layout file from the editor: the full layout, the theme only when it differs from yours."""
    layout = layout_of(cfg)
    if cfg.get("theme") != load_config().get("theme"):
        layout["theme"] = cfg["theme"]
    path = os.path.abspath(path)
    write_json(path, layout)
    if layout_commands(layout):
        trust(path)  # you just wrote it


def cmd_editor(path=None):
    try:
        import curses
    except ImportError:
        print(_("The editor needs curses, which Windows' Python lacks: pip install windows-curses (pipx and pip\n"
                "installs of ccbar-statusline bring it). ccbar preview, load and the other commands work without it.",
                "L'éditeur a besoin de curses, absent du Python de Windows : pip install windows-curses (les installations\n"
                "pipx et pip de ccbar-statusline l'apportent). ccbar preview, load et les autres commandes marchent sans."),
              file=sys.stderr)
        sys.exit(1)
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print(USAGE)
        return
    if path:
        editable_config(path)  # refuse before the screen opens
    locale.setlocale(locale.LC_ALL, "")
    os.environ.setdefault("ESCDELAY", "25")
    first = not path and not os.path.exists(CONF_PATH)
    news = news_at_start(not os.path.exists(CONF_PATH))  # the first launch counts this version as seen
    curses.wrapper(lambda scr: Editor(scr, path, welcome=first, news=news).run())


def cmd_edit(args):
    path = args[0] if args else find_project(os.getcwd())
    if not path:
        raise ValueError(_(f"usage: ccbar edit FILE (no {PROJECT_FILE} here or in a parent folder)",
                           f"usage : ccbar edit FICHIER (aucun {PROJECT_FILE} ici ni plus haut)"))
    cmd_editor(path)
