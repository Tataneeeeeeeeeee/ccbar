"""The header (the views' tabs) and the footer (the keys of what you are doing); switching views."""

import os

from ..elements import MODULES
from ..helpers import clip, fit, text_width
from ..i18n import _
from ..paths import SETTINGS
from ..settings import is_ours, read_settings


class FooterContext:
    """What ChromeMixin.in_context() returns (a class, not contextlib.contextmanager: the status line, which loads
    this file, does not need contextlib)."""

    def __init__(self, editor, name):
        self.editor, self.name = editor, name

    def __enter__(self):
        self.before, self.editor.context = self.editor.context, self.name

    def __exit__(self, *exc):
        self.editor.context = self.before


class ChromeMixin:
    # The views, the tabs of the header: (name, label, method, key). A view is a method that runs until the view
    # closes, with its own loop (self.draw(), then what it shows over it, then a key). open_view() sets self.view
    # to its name meanwhile, so the header highlights its tab and draw() can tell what is on screen. Inside a view,
    # self.view_switch(k) handles tab / shift-tab and the other views' keys: it returns True when the view must
    # return, with self.next_view telling open_view() which view comes next (None: back to Layout). To make a
    # view a screen of its own instead of a dialog over the layout, give it a method that draws it: draw_header()
    # and draw_footer() frame any screen, and self.context picks the footer's keys (FOOTER).
    VIEWS = (
        ("layout", _("Layout"), None, None),
        ("themes", _("Themes"), "themes", "t"),
        ("presets", _("Presets"), "presets", "o"),
        ("usage", _("Usage"), "usage", "$"),
        ("settings", _("Settings"), "settings", "g"),
    )
    VIEW_KEYS = {key: name for name, _label, _method, key in VIEWS if key}

    # The footer: the keys of what you are doing, per context (self.context), as (left, right) lists of
    # (key, label). Register a context with Editor.FOOTER["name"] = (keys, right), then draw with
    # `with self.in_context("name"):` around the loop of a dialog or view.
    ESC = _("esc")
    ALL_KEYS = ("?", _("all keys"))
    QUIT = ("q", _("quit"))
    TAB = ("tab", _("views"))
    ESC_CLOSE = (ESC, _("close"))
    TYPE = _("type")
    FOOTER = {
        "normal": ([("←→↑↓", _("select")), ("⇧←→", _("move")), ("⏎", _("options")),
                    ("a", _("add")), ("d", _("delete", context="short")), ("u", _("undo")),
                    ("s", _("save")), TAB], [ALL_KEYS, QUIT]),
        "moving": ([("←→", _("along the line and across zones")),
                    ("↑↓", _("to another line")), ("⏎", _("done"))], []),
        "add": ([(TYPE, _("to search")), ("↑↓", _("pick")),
                 ("←→", _("category")), ("⏎", _("add here")),
                 (ESC, _("cancel"))], []),
        "options": ([("↑↓", _("option")), ("←→", _("change")),
                     ("⏎", _("type a value")), ("r", _("reset")),
                     ("tab", _("next group")), (ESC, _("back to the line"))],
                    [ALL_KEYS]),
        "settings": ([("↑↓", _("setting")), ("←→", _("change")),
                      ("⏎", _("type a value")), ("r", _("reset")),
                      ("tab", _("next group")), ("w", _("what's new")),
                      (ESC, _("back"))], [ALL_KEYS]),
        "presets": ([("↑↓", _("preview")), ("⏎", _("load")), ("s", _("keep")),
                     ("/", _("search")), ("d", _("delete yours")),
                     (ESC, _("back"))], [TAB, ALL_KEYS]),
        "presets-yours": ([("↑↓", _("preview")), ("⏎", _("load")), ("P", _("share")),
                           ("/", _("search")), ("d", _("delete")), (ESC, _("back"))],
                          [TAB, ALL_KEYS]),
        "presets-gallery": ([("↑↓", _("preview")), ("⏎", _("load")), ("s", _("keep")),
                             ("/", _("search")), (ESC, _("back"))], [TAB, ALL_KEYS]),
        "presets-save": ([("↑↓", _("preview")), ("⏎", _("save your layout as…")),
                          ("P", _("share")), ("/", _("search")), (ESC, _("back"))], [TAB, ALL_KEYS]),
        "presets-fetch": ([("↑↓", _("preview")), ("⏎", _("download the gallery")),
                           ("/", _("search")), (ESC, _("back"))], [TAB, ALL_KEYS]),
        "presets-search": ([(TYPE, _("to filter")), ("↑↓", _("preview")),
                            ("⏎", _("load")), (ESC, _("clear · close"))], [TAB]),
        "usage": ([("←→", _("days · projects · models")), ("↑↓", _("pick a day")),
                   ("g", _("budgets")), (ESC, _("back"))], [TAB, ALL_KEYS]),
        "usage-projects": ([("←→", _("days · projects · models")),
                            ("↑↓", _("pick a project")), ("g", _("budgets")),
                            (ESC, _("back"))], [TAB, ALL_KEYS]),
        "usage-models": ([("←→", _("days · projects · models")),
                          ("↑↓", _("pick a model")), ("g", _("budgets")),
                          (ESC, _("back"))], [TAB, ALL_KEYS]),
        "themes": ([("↑↓", _("preview")), ("⏎", _("apply")), ("n", _("new from this")),
                    ("e", _("edit")), ("/", _("search")), ("i", _("import")),
                    (ESC, _("back"))], [TAB, ALL_KEYS]),
        "themes-yours": ([("↑↓", _("preview")), ("⏎", _("apply")),
                          ("e", _("edit")), ("n", _("new from this")),
                          ("P", _("share")), ("/", _("search")), ("d", _("delete")),
                          (ESC, _("back"))], [ALL_KEYS]),  # tab: the header's tabs say it
        "themes-gallery": ([("↑↓", _("preview")), ("⏎", _("install and apply")),
                            ("n", _("new from this")), ("e", _("edit")),
                            ("/", _("search")), (ESC, _("back"))], [TAB, ALL_KEYS]),
        "theme-edit": ([("↑↓", _("color")), ("←→", _("darker · lighter")),
                        ("⏎", _("type a hex")), ("r", _("reset")), ("s", _("save")),
                        ("tab", _("next group")), (ESC, _("back"))], [ALL_KEYS]),
        "theme-unsaved": ([("s", _("save")), ("d", _("discard")),
                           (ESC, _("keep editing"))], []),
        "themes-fetch": ([("↑↓", _("preview")), ("⏎", _("download the gallery")),
                          ("/", _("search")), (ESC, _("back"))], [TAB, ALL_KEYS]),
        "themes-search": ([(TYPE, _("to filter")), ("↑↓", _("preview")),
                           ("⏎", _("apply")), (ESC, _("clear · close"))], [TAB]),
        "help": ([("w", _("what's new")), ESC_CLOSE], []),
        "help-scroll": ([("↑↓", _("scroll")), ("w", _("what's new")), ESC_CLOSE], []),
        "whats-new": ([("⏎/" + ESC, _("continue"))], []),
        "whats-new-scroll": ([("⏎/" + ESC, _("continue")), ("↑↓", _("scroll"))], []),
        "welcome-layout": ([("↑↓", _("look")), ("⏎", _("choose")),
                            (ESC, _("skip this step"))], [("q", _("skip all"))]),
        "welcome-colors": ([("↑↓", _("look")), ("⏎", _("choose")),
                            ("←", _("back to layouts")),
                            (ESC, _("skip this step"))], [("q", _("skip all"))]),
        "welcome-install": ([("↑↓", _("pick")), ("⏎", _("choose", context="install")),
                             ("←", _("back to colors")),
                             (ESC, _("not now"))], [("q", _("skip all"))]),
        "share-name": ([("⏎", _("next")), ("↑↓", _("field")), (ESC, _("cancel")),
                        ("ctrl-u", _("clear"))], []),
        "share-description": ([("⏎", _("share")), ("↑↓", _("field")), (ESC, _("cancel")),
                               ("ctrl-u", _("clear"))], []),
        "share-problems": ([ESC_CLOSE], []),
        "share-done": ([("⏎", _("close"))], []),
        "prompt": ([("⏎", _("confirm")), (ESC, _("cancel")), ("ctrl-u", _("clear"))],
                   []),
        "confirm": ([(_("y"), _("yes")), ("n", _("no"))], []),
        "quit": ([("s", _("save and quit")), ("q", _("quit without saving")),
                  (ESC, _("cancel"))], []),
    }
    # Which keys of a context's footer stay when they do not all fit (60 columns, or French), the most useful
    # first: the main action and the way back, then the keys of what the context is for. The keys not listed go
    # first, from the end. A context without an order keeps ⏎ and esc, then its right side. ? works without its hint.
    FOOTER_ORDER = {
        "normal": ("⏎", "a", "←→↑↓", "q", "?", "⇧←→", "d", "u", "s", "tab"),
        "add": ("⏎", ESC, TYPE, "↑↓", "←→"),
        "options": ("⏎", ESC, "←→", "↑↓", "?", "r", "tab"),
        "settings": ("⏎", ESC, "←→", "↑↓", "?", "r", "w", "tab"),
        "presets": ("⏎", ESC, "↑↓", "s", "/", "?", "d", "tab"),
        "presets-yours": ("⏎", ESC, "↑↓", "P", "/", "?", "d", "tab"),
        "presets-gallery": ("⏎", ESC, "↑↓", "s", "/", "?", "tab"),
        "presets-save": ("⏎", ESC, "↑↓", "P", "/", "?", "tab"),
        "presets-fetch": ("⏎", ESC, "↑↓", "/", "?", "tab"),
        "presets-search": (TYPE, "⏎", ESC, "↑↓", "tab"),
        "usage": ("←→", ESC, "↑↓", "g", "?", "tab"),
        "usage-projects": ("←→", ESC, "↑↓", "g", "?", "tab"),
        "usage-models": ("←→", ESC, "↑↓", "g", "?", "tab"),
        "themes": ("⏎", ESC, "↑↓", "n", "e", "/", "?", "tab"),
        "themes-yours": ("⏎", ESC, "↑↓", "e", "n", "P", "d", "/", "?"),
        "themes-gallery": ("⏎", ESC, "↑↓", "n", "e", "/", "?", "tab"),
        "theme-edit": ("⏎", ESC, "←→", "s", "↑↓", "r", "?", "tab"),
        "themes-fetch": ("⏎", ESC, "↑↓", "/", "?", "tab"),
        "themes-search": (TYPE, "⏎", ESC, "↑↓", "tab"),
        "whats-new": ("⏎/" + ESC,),
        "whats-new-scroll": ("⏎/" + ESC, "↑↓"),
        "share-name": ("⏎", ESC, "↑↓", "ctrl-u"),
        "share-description": ("⏎", ESC, "↑↓", "ctrl-u"),
        "welcome-layout": ("⏎", ESC, "↑↓", "q"),
        "welcome-colors": ("⏎", ESC, "↑↓", "q", "←"),
        "welcome-install": ("⏎", ESC, "↑↓", "q", "←"),
    }
    TIPS = (
        _("drag an element with the mouse to move it; double-click opens its options."),
        _("y duplicates an element: show its bar on one copy and its reset time on the other."),
        _("w previews the line at Claude Code's width, and lists what it hides."),
        _("p shows your last real Claude Code session instead of the sample."),
        _("t tries the themes on your layout; ⏎ keeps one, u undoes it."),
    )

    def in_context(self, name):
        """with self.in_context(name): the footer shows the keys of `name` (FOOTER) until the block ends."""
        return FooterContext(self, name)

    def installed(self):
        """Whether Claude Code runs ccbar as its status line; settings.json is read again when it changes."""
        try:
            st = os.stat(SETTINGS)
            stamp = (st.st_mtime_ns, st.st_size)
        except OSError:
            return False
        if self._installed[0] != stamp:
            try:
                ours = is_ours(read_settings().get("statusLine"))
            except (OSError, ValueError, AttributeError):
                ours = False
            self._installed = (stamp, ours)
        return self._installed[1]

    def header_state(self, sample, short=False):
        """The right of the header, [(text, attr)] by importance: the preset (or layout file: this folder's own, by
        the folder's name; "global" when the folder has one but this is yours), unsaved changes,
        the preview's data, whether Claude Code shows it. Short: without the preset's "(modified)". While a view
        previews a preset or a theme, the preset and unsaved changes are your layout's, not the previewed one's."""
        parts = []
        cfg = self.yours()
        name, modified = self.preset_status(cfg)
        folder, own = self.folder_layout()
        if self.editing_folder():  # this folder's own layout, not yours: which folder
            name = os.path.basename(folder) or folder
            parts.append(("◆ " + (clip(name, 20) if short else _("folder {name}", name=clip(name, 30))),
                          self.attr("claude")))
        elif self.path:
            parts.append(("◆ " + clip(os.path.basename(self.path), 30), self.attr("claude")))
        elif own:  # the folder has a layout of its own, but this is yours: say so
            label = _("global", context="layout") + (f" · {name}" if name and not short else "")
            parts.append(("◆ " + label, self.attr("claude")))
        elif name:
            parts.append((f"◆ {name}" + (_(" (modified)") if modified and not short else ""),
                          self.attr("claude")))
        if self.dirty(cfg):
            parts.append(("● " + _("unsaved"), self.attr("yellow")))
        data = "◉ " + (_("sample") if sample else _("real"))
        if self.clean:
            data += _(" · raw")
        if self.preview_width:
            data += f" · {self.preview_width[1]} cols"
        parts.append((data, self.attr(None, "dim")))
        if self.installed():
            parts.append(("✓ " + _("installed"), self.attr("green")))
        else:
            parts.append(("✗ " + _("not installed"), self.attr(None, "dim")))
        return parts

    def draw_header(self, w, sample):
        """✻ ccbar, the tabs (the view's highlighted), then the state on the right, as much of it as fits."""
        tabs_w = sum(text_width(label) + 3 for _n, label, _m, _k in self.VIEWS)
        logo = "✻ ccbar" if 5 + text_width("✻ ccbar") + tabs_w <= w else "✻"  # all the tabs first (French is longer)
        x = 1 + self.put(0, 1, logo, self.attr("claude", "bold")) + (3 if len(logo) > 1 else 2)
        self.tabs = []
        for name, label, _method, _key in self.VIEWS:
            a = self.attr("claude", "bold") | self.c.A_REVERSE if name == self.view else self.attr(None, "dim")
            width = self.put(0, x, f" {label} ", a)
            self.tabs.append((x, x + width, name))
            x += width + 1
        def width(parts):
            return sum(text_width(t) + 2 for t, _a in parts) - 2
        parts = self.header_state(sample)
        if width(parts) > w - 1 - (x + 2):
            parts = self.header_state(sample, short=True)
        while parts and width(parts) > w - 1 - (x + 2):
            parts.pop()  # the least important first
        xr = w - 1 - width(parts)
        for text, a in parts:
            xr += self.put(0, xr, text, a) + 2
        self.put(1, 0, "─" * w, self.attr(None, "dim"))

    def footer_keys(self):
        """(keys, right keys, which stay first: FOOTER_ORDER) of the footer, for the context."""
        context = "moving" if self.context == "normal" and self.moving else self.context
        return self.FOOTER.get(context, ([], [])) + (self.FOOTER_ORDER.get(context),)

    def draw_keys(self, y, w, keys, right, order=None):
        """A line of keys: each key in the accent color, then what it does; `right` against the right edge. Keys
        that do not fit are left out, the least useful first: the last of `order` (keys), and before them the
        keys it does not list, from the end. Without an order: ⏎ and esc stay, then the right side."""
        def width(pairs):
            return sum(text_width(k) + 1 + text_width(label) for k, label in pairs) + 3 * max(0, len(pairs) - 1)
        if order is None:
            order = ("⏎", self.ESC) + tuple(k for k, _l in right)
        rank = {k: i for i, k in enumerate(order)}
        # (shown key, label, on the right, how useful: the lower the more); ⏎ is "Enter" in ASCII mode
        pairs = [(self.keys_text(k), label, side, rank.get(k, len(order) + i))
                 for i, (k, label, side) in enumerate([(k, label, False) for k, label in keys]
                                                      + [(k, label, True) for k, label in right])]

        def fits():
            left, rest = [p[:2] for p in pairs if not p[2]], [p[:2] for p in pairs if p[2]]
            return 1 + width(left) + (3 + width(rest) if rest else 0) <= w - 2  # not the last column of the last row
        while pairs and not fits():
            pairs.remove(max(pairs, key=lambda p: p[3]))
        keys, right = [p[:2] for p in pairs if not p[2]], [p[:2] for p in pairs if p[2]]
        for x, pairs in ((1, keys), (w - 1 - width(right), right)):
            for k, label in pairs:
                x += self.put(y, x, k, self.attr("claude", "bold"))
                x += 1 + self.put(y, x + 1, label, self.attr(None, "dim")) + 3

    def draw_footer(self, h, w):
        """The message line (a tip when there is nothing to say), a rule, the keys of the context."""
        if self.moving and self.context == "normal":
            item = self.sel_item()
            name = MODULES.get(item.get("type"), {}).get("name", item.get("type")) if item else ""
            self.put(h - 3, 1, fit(_("MOVING ") + name, w - 2), self.attr("claude", "bold"))
        elif self.msg:
            self.put(h - 3, 1, fit(self.keys_text(self.msg), w - 2), self.attr("claude", "bold"))
        elif self.context == "normal":
            self.put(h - 3, 1, fit(_("Tip: ") + self.keys_text(self.TIPS[self.tip]), w - 2),
                     self.attr(None, "dim"))
        self.put(h - 2, 0, "─" * w, self.attr(None, "dim"))
        self.draw_keys(h - 1, w, *self.footer_keys())

    # -- views (see VIEWS)
    def open_view(self, name):
        """Show a view until it closes; tab, shift-tab and the views' keys inside it go on to another one."""
        methods = {n: m for n, _label, m, _key in self.VIEWS}
        while name in methods and methods[name]:
            self.view, self.next_view = name, None
            try:
                getattr(self, methods[name])()
            finally:
                self.view = "layout"
            name = self.next_view
        self.next_view = None

    def next_view_name(self, step):
        """The view after (step 1) or before (step -1) the one on screen, as tab and shift-tab go."""
        names = [n for n, _label, _m, _key in self.VIEWS]
        return names[(names.index(self.view) + step) % len(names)]

    def btab(self):
        """Shift-tab's key code (353 where curses lacks the name)."""
        return getattr(self.c, "KEY_BTAB", 353)

    def view_switch(self, k):
        """In a view: tab / shift-tab, or another view's key, ask for that view (self.next_view; None for
        Layout); the view's own key closes it. True when the view must return."""
        if k == "\t" or k == self.btab():
            self.next_view = self.next_view_name(1 if k == "\t" else -1)
        elif k in self.VIEW_KEYS:
            self.next_view = None if self.VIEW_KEYS[k] == self.view else self.VIEW_KEYS[k]
        else:
            return False
        return True

    def tab_click(self, x, y, kind):
        """LEAVE for a click on another view's tab of the header (self.next_view then says which), else None."""
        if y == 0 and kind in ("click", "double", "press"):
            for x0, x1, name in self.tabs:
                if x0 <= x < x1 and name != self.view:
                    self.next_view = None if name == "layout" else name
                    return self.LEAVE
        return None

    def view_mouse(self, hits):
        """A mouse event in a view, as (key, list row): the wheel moves, a click on a tab opens its view, a click
        on a row picks it, a double-click is ⏎ on it, a click on what `hits` lists does it. hits: (y, x0, x1,
        what), what a row (an int), a key ("⏎", "esc", a letter) or anything else, handed back as the key."""
        if not self.mouse:
            return None, None
        x, y, kind = self.mouse
        if kind in ("up", "down"):
            return (self.c.KEY_UP if kind == "up" else self.c.KEY_DOWN), None
        if kind not in ("click", "double", "press"):
            return None, None
        if self.tab_click(x, y, kind):
            return self.LEAVE, None
        for hy, x0, x1, what in hits:
            if hy == y and x0 <= x < x1:
                if isinstance(what, int):
                    return ("\n" if kind == "double" else None), what
                return {"⏎": "\n", self.ESC: "\x1b"}.get(what, what), None
        return None, None

    def pane_title(self, y, x0, x1, title, extra="", extra_attr=None):
        """── Title extra ───── from x0 to x1."""
        dim = self.attr(None, "dim")
        x = x0 + self.put(y, x0, "── ", dim)
        x += self.put(y, x, clip(title, max(0, x1 - x)), self.attr(None, "bold"))
        if extra and x + 2 < x1:
            x += 1 + self.put(y, x + 1, fit(extra, x1 - x - 2), extra_attr or dim)
        if x + 1 < x1:
            self.put(y, x + 1, "─" * (x1 - x - 1), dim)
