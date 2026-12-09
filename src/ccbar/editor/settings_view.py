"""The Settings view: the global settings, this folder's layout, and about ccbar."""

import os

from .. import __version__
from ..config import GLOBAL_DEFAULTS, load_config, make_line, settings_fields
from ..elements import MODULES, fmt_num
from ..helpers import clip, fit, text_width
from ..i18n import _, language_name
from ..paths import CONF_PATH, PROJECT_FILE
from ..project import folder_layout
from ..settings import same_file
from ..style import STYLES, color_label, style_label, theme_label
from ..usage import fit_start, short_home
from .options import wrap_words


class SettingsMixin:
    # -- the settings view (g): like an element's options, in place, under the canvas
    SETTING_GROUPS = (
        (_("Look"), ["theme", "separator", "separator_color", "separator_style", "ascii", "language"]),
        (_("Thresholds"), ["warn", "crit"]),
        (_("Size"), ["width", "padding", "refresh"]),
        (_("Budgets"), ["budget_day", "budget_week", "budget_month"]),
        (_("Alerts"), ["alerts", "alert_at", "alert_ahead"]),
        (_("This folder"), ["folder"]),  # not a setting: an action (folder_action), with two rows under it
    )
    SETTING_COLUMNS = {3: [[0, 1], [2, 3, 4], [5]], 2: [[0, 1, 5], [2, 3, 4]], 1: [[0, 1, 2, 3, 4, 5]]}  # per column
    FOLDER_GROUP = 5
    SETTING_LABELS = {
        "theme": _("Theme"), "separator": _("Separator"),
        "separator_color": _("Separator color", context="short"),
        "separator_style": _("Separator style", context="short"),
        "ascii": _("ASCII only"), "language": _("Language"),
        "warn": _("Yellow from", context="short"), "crit": _("Red from", context="short"),
        "width": _("Total width"), "padding": _("Padding"),
        "refresh": _("Auto refresh"), "budget_day": _("Day"), "budget_week": _("Week"),
        "budget_month": _("Month"), "alerts": _("Desktop alerts"),
        "alert_at": _("Alert at"), "alert_ahead": _("Warn ahead"),
        "folder": _("Layout"),
    }
    SETTING_HELP = {  # a sentence on each setting; a line break starts a new row
        "theme": _("Gives the named colors its own shades; hex colors stay as they are. t shows each theme on your "
                   "layout before you pick one."),
        "separator": _("Goes between the elements linked by the separator (an element's Link option). ⏎ types your own."),
        "separator_color": _("The separator's color; default is the terminal's text color."),
        "separator_style": _("Normal, dim or bold: dim keeps the separators in the background."),
        "ascii": _("Draws everything with ASCII stand-ins of the same width, for terminals and fonts without Unicode."),
        "language": _("The language of ccbar's texts; auto follows your system's (LANG), and CCBAR_LANG comes before "
                      "both. It applies the next time ccbar starts: the status line at its next refresh, the editor "
                      "when you open it again."),
        "warn": _("Percentages (context, quotas, budgets) turn yellow from here. An element can have its own threshold."),
        "crit": _("Percentages turn red from here. An element can have its own threshold."),
        "width": _("The width the status line fills, in columns; auto follows Claude Code's width."),
        "padding": _("Blank columns Claude Code adds on the left of the status line; ccbar leaves room for them."),
        "refresh": _("Claude Code draws the status line again every so many seconds, so times and quotas stay current; "
                     "off draws it only as the session changes."),
        "budget_day": _("The {spent} element and the Usage view compare today's cost with it; 0 means no budget.\n"
                        "Alerts, when on, also warn you once a budget is passed.", spent=MODULES["spent"]["name"]),
        "budget_week": _("The same for the week, from Monday (the last 7 days use it too); 0 means no budget."),
        "budget_month": _("The same for the calendar month; 0 means no budget."),
        "alerts": _("A desktop notification when a quota reaches the alert level or a budget is passed, once per "
                    "window, whatever the number of sessions."),
        "alert_at": _("The quota percentage that sends an alert, when the alerts are on."),
        "alert_ahead": _("An alert when a quota or the context will be full within so many minutes at the current "
                         "pace, once per window, when the alerts are on; off sends none."),
    }

    def settings(self):
        """The settings view (g): the settings of the whole status line in groups, changed in place like an
        element's options (↑↓ ←→ ⏎ r, tab to the next group) while the canvas above shows each change, with a
        sentence on the focused one and an About block. All of it is one step to undo."""
        self.checkpoint()
        keys = [k for _t, group in self.SETTING_GROUPS for k in group]
        focus, self.settings_focus = self.settings_focus, None
        self.editing = {"item": self.cfg, "settings": True, "groups": self.SETTING_GROUPS, "keys": keys,
                        "fields": dict(settings_fields()), "defaults": GLOBAL_DEFAULTS,
                        "sel": keys.index(focus) if focus in keys else 0, "off": 0, "label": self.setting_label,
                        "actions": {"folder": self.folder_action}}
        self.previewing, self.layer = True, self.settings_banner
        try:
            with self.in_context("settings"):
                self._edit_item()
        finally:
            self.editing, self.opt_hits, self.previewing, self.layer, self.msg = None, [], False, None, ""

    def setting_label(self, key):
        return self.SETTING_LABELS.get(key, key)

    # -- This folder: which layout Claude Code shows in the folder the editor runs in, as ccbar project tells
    def folder_layout(self):
        """(the folder, its .ccbar.json or None): the file of the editor's folder or its closest parent. (None,
        None) when that folder is gone."""
        return folder_layout(self.here) if self.here else (None, None)

    @staticmethod
    def short_file(path):
        """A folder's .ccbar.json in a message: with its folder's name (my-app/.ccbar.json), so the message fits;
        This folder shows the whole path."""
        return os.path.join(os.path.basename(os.path.dirname(path)), os.path.basename(path))

    def editing_folder(self):
        """Whether the editor edits the layout of its folder (its .ccbar.json), not your config."""
        own = self.folder_layout()[1]
        return bool(self.path and own) and same_file(self.path, own)

    def folder_note(self):
        """The message as the editor opens in a folder that has its own layout: which one it edits."""
        _folder, own = self.folder_layout()
        if not own:
            return ""
        if self.editing_folder():
            return _("this folder has its own layout: you edit {path}", path=self.short_file(own))
        if self.path:
            return ""
        return _("{path} applies here, but has commands not trusted or an error: you edit the global layout",
                 path=self.short_file(own))

    def folder_help(self):
        folder, own = self.folder_layout()
        if not folder:
            return ""
        if not own:
            return _("Claude Code shows your global layout in {folder}. f gives this folder its own: this layout, in "
                     "a .ccbar.json there (as ccbar project init), which the editor then edits and saves.",
                     folder=short_home(folder))
        if self.editing_folder():
            return _("Claude Code shows this folder's own layout in {folder}, from its .ccbar.json: the editor edits "
                     "and saves it. f removes the file, after asking: back to the global layout.",
                     folder=short_home(folder))
        return _("{folder} has its own layout, which the editor does not edit (ccbar project tells why). f removes "
                 "its .ccbar.json, after asking: back to the global layout.", folder=short_home(folder))

    def folder_rows(self):
        """The rows under the Layout of This folder: [[(text, attr, the key a click on it presses or None)]]."""
        folder, own = self.folder_layout()
        dim = self.attr(None, "dim")
        if not folder:
            return [[("—", dim, None)]]
        what = _("back to the global layout") if own else _("use this layout here")
        return [[(short_home(own or folder), dim, None)],
                [("f", self.attr("claude", "bold"), "f"), (" " + what, dim, "f")]]

    def folder_action(self):
        """f (or ⏎ on Layout): this folder gets the layout being edited as its own, in its .ccbar.json, as ccbar
        project init does, and the editor goes on with that file; or, after asking, its .ccbar.json goes, and the
        editor goes back to your config if it was editing it."""
        from .editor import write_layout_file  # here, not at the top: editor.py builds Editor from this mixin
        folder, own = self.folder_layout()
        if not folder:
            return
        if not own:
            path = os.path.join(folder, PROJECT_FILE)
            try:
                write_layout_file(path, self.cfg)
            except OSError as e:
                self.msg = "✗ " + str(e)
                return
            self.path, self.saved = path, self.snapshot()
            self.msg = "✓ " + _("this folder has its own layout now: {path}", path=self.short_file(path))
            return
        if not self.confirm(_("Back to the global layout? It removes {path}", path=self.short_file(own))):
            return
        try:
            os.remove(own)
        except OSError as e:
            self.msg = "✗ " + str(e)
            return
        if self.path and same_file(self.path, own):
            cfg = load_config()
            if not cfg["lines"]:
                cfg["lines"].append(make_line())
            self.cfg.clear()  # the same dict: the settings being edited are its
            self.cfg.update(cfg)
            self.path, self.saved, self.history, self.future = None, self.snapshot(), [], []
            self.sel = [0, None, None]
            self.fix_sel()
        self.msg = "✓ " + _("removed {path}: back to the global layout", path=self.short_file(own))

    def setting_text(self, key, value):
        """A setting's value as the Settings view writes it: 50 %, 60 s, $15, auto, off."""
        try:
            if key in ("ascii", "alerts"):
                return _("on") if value else _("off")
            if key in ("warn", "crit", "alert_at"):
                return f"{fmt_num(value or 0)} %"
            if key == "width":
                return _("auto") if not value else _("{value} cols", value=fmt_num(value))
            if key == "refresh":
                return _("off") if not value else f"{fmt_num(value)} s"
            if key == "alert_ahead":
                return _("off") if not value else f"{fmt_num(value)} min"
            if key.startswith("budget_"):
                return _("none") if not value else "$" + fmt_num(value)
        except (TypeError, ValueError):  # a hand-edited config
            return str(value)
        if key == "folder":
            return _("its own", context="layout") if self.folder_layout()[1] else _("global", context="layout")
        if key == "separator":
            return f"'{value}'"
        if key == "language":
            return language_name(value)
        if key == "separator_color":
            return color_label(value or "default")
        if key == "separator_style":
            return style_label(value)
        if key == "theme":
            return theme_label(value)
        return str(value if value is not None else "none")

    def setting_segs(self, key, value, focus=False):
        """[(text, attr)] of a setting's value: thresholds in their color, the separator's color and style shown,
        what is off dimmed; focused, in the accent color, reversed."""
        text = self.setting_text(key, value)
        if focus:
            return [(f" {text} ", self.attr("claude", "bold") | self.c.A_REVERSE)]
        if key == "separator_color":
            return [(text, self.attr(value) if value not in (None, "default") else 0)]
        if key == "separator_style":
            return [(text, self.attr(None, value if value in STYLES else ""))]
        if key in ("warn", "crit"):
            return [(text, self.attr("yellow" if key == "warn" else "red"))]
        if key == "folder":
            return [(text, self.attr("claude") if self.folder_layout()[1] else self.attr(None, "dim"))]
        off = (key in ("ascii", "alerts", "refresh", "alert_ahead") or key.startswith("budget_")) and not value \
            or key == "language" and value == "auto"
        return [(text, self.attr(None, "dim") if off else 0)]

    def about_rows(self):
        """The About block: [[(text, attr, the key a click on it presses or None)]] rows. Its one action is w
        (what's new); ccbar doctor is a command to run in a terminal, not a key."""
        dim = self.attr(None, "dim")
        installed = [("✓ " + _("installed in Claude Code"), self.attr("green"), None)] \
            if self.installed() else [("✗ " + _("not installed in Claude Code"), dim, None)]
        return [[(f"ccbar {__version__}", 0, None), ("  ", 0, None), ("w", self.attr("claude", "bold"), "w"),
                 (" " + _("what's new"), dim, "w")],
                installed, [(self.about_path(), dim, None)],
                [(_("not showing? "), dim, None), ("ccbar doctor", 0, None)]]

    def put_about(self, y, x, segs, maxx, paths=(), cut=clip):
        """A row of the About block (or of This folder) from x, up to maxx; what a click there does goes into the
        view's hits. A path (the config file, `paths`) is cut at its start, the rest at its end (by `cut`)."""
        for text, a, key in segs:
            room = max(0, maxx - x)
            n = self.put(y, x, fit_start(text, room) if text == self.about_path() or text in paths else cut(text, room), a)
            if key and n:
                self.editing["about_hits"].append((y, x, x + n, key))
            x += n
        return x

    def about_path(self):
        """The config file as About shows it: cut at its start (…) when it is long, to keep its name."""
        return short_home(self.path or CONF_PATH)

    def settings_banner(self):
        """Over the canvas, in place of the zone ruler: what it shows."""
        w = self.scr.getmaxyx()[1]
        self.put(2, 0, " " * w)
        self.put(2, self.GUTTER, fit(_("Your layout — settings apply to every line and show here as you change them"), max(0, w - 1 - self.GUTTER)), self.attr(None, "dim"))

    def draw_settings(self, top, bottom):
        """The settings in place of the inspector, rows [top, bottom): the groups in three columns (fewer on a
        narrow screen, scrolling when they do not fit), the About block, then what the focused setting does."""
        h, w = self.scr.getmaxyx()
        st = self.editing
        cfg, groups, keys = st["item"], st["groups"], st["keys"]
        dim = self.attr(None, "dim")
        self.opt_hits, st["about_hits"] = [], []
        n = 3 if w >= 100 else 2 if w >= 66 else 1
        colw = (w - 2) // n
        about, folder = self.about_rows(), self.folder_rows()
        starts = [sum(len(g[1]) for g in groups[:i]) for i in range(len(groups))]
        layout = []  # per column: ("title", text), ("option", index), ("about", row), ("folder", row) or ("", None)
        for col in self.SETTING_COLUMNS[n]:
            rows = []
            for g in col:
                rows += [("", None)] if rows else []
                rows += [("title", groups[g][0])] + [("option", starts[g] + j) for j in range(len(groups[g][1]))]
                if g == self.FOLDER_GROUP:
                    rows += [("folder", r) for r in range(len(folder))]
            layout.append(rows)
        if n == 3:
            layout[-1] += [("", None), ("title", _("About"))] + [("about", r) for r in range(len(about))]
        need = max(len(rows) for rows in layout)
        room = bottom - top - 1
        # under them a blank row, the focused setting's name and up to three rows of help; without room for one,
        # the message line helps
        foot = min(5, room - need) if room - need >= 3 else 0
        area = need if foot else room
        sel = st["sel"]
        frow, rows = next((r, rows) for rows in layout for r, row in enumerate(rows) if row == ("option", sel))
        first = frow > 0 and rows[frow - 1][0] == "title"  # the group's title shows with its first setting
        off = st["off"]
        if frow - first < off:
            off = frow - first
        last = frow + (len(folder) if keys[sel] == "folder" else 0)  # This folder's rows show with its Layout
        if last >= off + area:
            off = min(frow - first, last - area + 1)
        st["off"] = off = max(0, min(off, need - area))
        extra = _("· for the whole status line")
        if need > area:
            extra += f"  {off + 1}-{min(need, off + area)}/{need}"
        self.section(top, 0, w, _("Settings"), extra)
        labels = [self.setting_label(k) for k in keys]
        lw = min(max(text_width(t) for t in labels) + 1, max(8, (colw - 4) // 2 + 3))
        for c, rows in enumerate(layout):
            x = 4 + c * colw
            maxx = min(w - 1, x + colw - 2)
            for r, (kind, val) in enumerate(rows[off:off + area]):
                y = top + 1 + r
                if kind == "title":
                    self.put(y, x, clip(val, maxx - x), self.attr("claude", "bold"))
                elif kind == "about":
                    self.put_about(y, x, about[val], maxx)
                elif kind == "folder":
                    self.put_about(y, x + 1, folder[val], maxx, paths=[folder[0][0][0]], cut=fit)
                elif kind == "option":
                    key = keys[val]
                    segs = self.setting_segs(key, cfg.get(key, st["defaults"].get(key)), focus=val == sel)
                    vx = self.put_option(y, x, lw, maxx, labels[val], segs, focus=val == sel)
                    self.opt_hits.append((y, x - 2, maxx, val, vx))
        key = keys[sel]
        help_text = self.keys_text(self.folder_help() if key == "folder" else self.SETTING_HELP.get(key, ""))
        if foot:
            y = top + 1 + area + 1
            self.put(y, 4, clip(labels[sel], w - 5), self.attr("claude", "bold"))
            lines = [part for para in help_text.split("\n") for part in wrap_words(para, max(10, w - 6))]
            if len(lines) > foot - 2:  # what does not fit ends with …
                lines = lines[:foot - 3] + [fit(" ".join(lines[foot - 3:]), w - 6)]
            for r, text in enumerate(lines):
                self.put(y + 1 + r, 4, clip(text, w - 5), dim)
            if n < 3 and bottom - 1 > y + 1 + min(3, len(lines)):  # room under the help: the About block, in a row
                self.put_about(bottom - 1, 4, [seg for row in about for seg in row + [(" · ", dim, None)]][:-1], w - 2)
        if not self.msg and not foot:  # no room for the help under the settings: it goes on the message line
            self.put(h - 3, 1, fit(f"{labels[sel]}: " + help_text.replace("\n", " "), w - 2), dim)
