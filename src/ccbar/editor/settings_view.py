"""The Settings view: the global settings, and about ccbar."""

from .. import __version__
from ..config import GLOBAL_DEFAULTS, settings_fields
from ..elements import fmt_num
from ..helpers import clip, fit, text_width
from ..i18n import _
from ..paths import CONF_PATH
from ..style import STYLES
from ..usage import fit_start, short_home
from .options import wrap_words


class SettingsMixin:
    # -- the settings view (g): like an element's options, in place, under the canvas
    SETTING_GROUPS = (
        (_("Look", "Apparence"), ["theme", "separator", "separator_color", "separator_style", "ascii"]),
        (_("Thresholds", "Seuils"), ["warn", "crit"]),
        (_("Size", "Taille"), ["width", "padding", "refresh"]),
        (_("Budgets", "Budgets"), ["budget_day", "budget_week", "budget_month"]),
        (_("Alerts", "Alertes"), ["alerts", "alert_at"]),
    )
    SETTING_COLUMNS = {3: [[0, 1], [2, 3], [4]], 2: [[0, 1], [2, 3, 4]], 1: [[0, 1, 2, 3, 4]]}  # groups per column
    SETTING_LABELS = {
        "theme": _("Theme", "Thème"), "separator": _("Separator", "Séparateur"),
        "separator_color": _("Separator color", "Couleur sép."), "separator_style": _("Separator style", "Style sép."),
        "ascii": _("ASCII only", "ASCII seul"), "warn": _("Yellow from", "Jaune dès"), "crit": _("Red from", "Rouge dès"),
        "width": _("Total width", "Largeur totale"), "padding": _("Padding", "Marge"),
        "refresh": _("Auto refresh", "Rafraîchir"), "budget_day": _("Day", "Jour"), "budget_week": _("Week", "Semaine"),
        "budget_month": _("Month", "Mois"), "alerts": _("Desktop alerts", "Alertes bureau"),
        "alert_at": _("Alert at", "Alerte à"),
    }
    SETTING_HELP = {  # a sentence on each setting; a line break starts a new row
        "theme": _("Gives the named colors its own shades; hex colors stay as they are. t shows each theme on your "
                   "layout before you pick one.",
                   "Donne ses teintes aux couleurs nommées ; les couleurs hex restent telles quelles. t montre chaque "
                   "thème sur ta disposition avant de choisir."),
        "separator": _("Goes between the elements linked by the separator (an element's Link option). ⏎ types your own.",
                       "Se place entre les éléments liés par le séparateur (l'option Lien d'un élément). ⏎ pour taper "
                       "le tien."),
        "separator_color": _("The separator's color; default is the terminal's text color.",
                             "La couleur du séparateur ; défaut est celle du texte du terminal."),
        "separator_style": _("Normal, dim or bold: dim keeps the separators in the background.",
                             "Normal, atténué ou gras : atténué laisse les séparateurs en retrait."),
        "ascii": _("Draws everything with ASCII stand-ins of the same width, for terminals and fonts without Unicode.",
                   "Dessine tout avec des équivalents ASCII de même largeur, pour les terminaux et polices sans Unicode."),
        "warn": _("Percentages (context, quotas, budgets) turn yellow from here. An element can have its own threshold.",
                  "Les pourcentages (contexte, quotas, budgets) passent en jaune dès ce seuil. Un élément peut avoir le "
                  "sien."),
        "crit": _("Percentages turn red from here. An element can have its own threshold.",
                  "Les pourcentages passent en rouge dès ce seuil. Un élément peut avoir le sien."),
        "width": _("The width the status line fills, in columns; auto follows Claude Code's width.",
                   "La largeur que remplit la status line, en colonnes ; auto suit la largeur de Claude Code."),
        "padding": _("Blank columns Claude Code adds on the left of the status line; ccbar leaves room for them.",
                     "Les colonnes vides que Claude Code ajoute à gauche de la status line ; ccbar leur laisse la place."),
        "refresh": _("Claude Code draws the status line again every so many seconds, so times and quotas stay current; "
                     "off draws it only as the session changes.",
                     "Claude Code redessine la status line toutes les tant de secondes, pour que les heures et les quotas "
                     "restent à jour ; non la redessine seulement quand la session change."),
        "budget_day": _("The spent element and the Usage view compare today's cost with it; 0 means no budget.\n"
                        "Alerts, when on, also warn you once a budget is passed.",
                        "L'élément dépensé et la vue Usage y comparent le coût du jour ; 0 veut dire aucun budget.\n"
                        "Les alertes, si elles sont activées, préviennent aussi quand un budget est dépassé."),
        "budget_week": _("The same for the week, from Monday (the last 7 days use it too); 0 means no budget.",
                         "Pareil pour la semaine, depuis lundi (les 7 derniers jours aussi) ; 0 veut dire aucun budget."),
        "budget_month": _("The same for the calendar month; 0 means no budget.",
                          "Pareil pour le mois civil ; 0 veut dire aucun budget."),
        "alerts": _("A desktop notification when a quota reaches the alert level or a budget is passed, once per "
                    "window, whatever the number of sessions.",
                    "Une notification de bureau quand un quota atteint le seuil d'alerte ou qu'un budget est dépassé, "
                    "une fois par fenêtre, quel que soit le nombre de sessions."),
        "alert_at": _("The quota percentage that sends an alert, when the alerts are on.",
                      "Le pourcentage de quota qui déclenche une alerte, quand les alertes sont activées."),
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
                        "sel": keys.index(focus) if focus in keys else 0, "off": 0, "label": self.setting_label}
        self.previewing, self.layer = True, self.settings_banner
        try:
            with self.in_context("settings"):
                self._edit_item()
        finally:
            self.editing, self.opt_hits, self.previewing, self.layer, self.msg = None, [], False, None, ""

    def setting_label(self, key):
        return self.SETTING_LABELS.get(key, key)

    def setting_text(self, key, value):
        """A setting's value as the Settings view writes it: 50 %, 60 s, $15, auto, off."""
        try:
            if key in ("ascii", "alerts"):
                return _("on", "oui") if value else _("off", "non")
            if key in ("warn", "crit", "alert_at"):
                return f"{fmt_num(value or 0)} %"
            if key == "width":
                return _("auto", "auto") if not value else _(f"{fmt_num(value)} cols", f"{fmt_num(value)} col.")
            if key == "refresh":
                return _("off", "non") if not value else f"{fmt_num(value)} s"
            if key.startswith("budget_"):
                return _("none", "aucun") if not value else "$" + fmt_num(value)
        except (TypeError, ValueError):  # a hand-edited config
            return str(value)
        if key == "separator":
            return f"'{value}'"
        if key == "separator_color" and value in (None, "default"):
            return _("default", "défaut")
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
        off = (key in ("ascii", "alerts", "refresh") or key.startswith("budget_")) and not value
        return [(text, self.attr(None, "dim") if off else 0)]

    def about_rows(self):
        """The About block: [[(text, attr, the key a click on it presses or None)]] rows. Its one action is w
        (what's new); ccbar doctor is a command to run in a terminal, not a key."""
        dim = self.attr(None, "dim")
        installed = [("✓ " + _("installed in Claude Code", "installé dans Claude Code"), self.attr("green"), None)] \
            if self.installed() else [("✗ " + _("not installed in Claude Code", "pas installé dans Claude Code"), dim, None)]
        return [[(f"ccbar {__version__}", 0, None), ("  ", 0, None), ("w", self.attr("claude", "bold"), "w"),
                 (" " + _("what's new", "nouveautés"), dim, "w")],
                installed, [(self.about_path(), dim, None)],
                [(_("not showing? ", "pas affiché ? "), dim, None), ("ccbar doctor", 0, None)]]

    def put_about(self, y, x, segs, maxx):
        """A row of the About block from x, up to maxx; what a click there does goes into the view's hits. The
        config file is cut at its start, the rest at its end."""
        for text, a, key in segs:
            room = max(0, maxx - x)
            n = self.put(y, x, fit_start(text, room) if text == self.about_path() else clip(text, room), a)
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
        self.put(2, self.GUTTER, fit(_("Your layout — settings apply to every line and show here as you change them",
                                       "Ta disposition — les réglages valent pour chaque ligne et s'affichent ici "
                                       "dès que tu les changes"), max(0, w - 1 - self.GUTTER)), self.attr(None, "dim"))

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
        about = self.about_rows()
        starts = [sum(len(g[1]) for g in groups[:i]) for i in range(len(groups))]
        layout = []  # per column: ("title", text), ("option", index), ("about", row) or ("", None)
        for col in self.SETTING_COLUMNS[n]:
            rows = []
            for g in col:
                rows += [("", None)] if rows else []
                rows += [("title", groups[g][0])] + [("option", starts[g] + j) for j in range(len(groups[g][1]))]
            layout.append(rows)
        if n == 3:
            layout[-1] += [("", None), ("title", _("About", "À propos"))] + [("about", r) for r in range(len(about))]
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
        if frow >= off + area:
            off = frow - area + 1
        st["off"] = off = max(0, min(off, need - area))
        extra = _("· for the whole status line", "· pour toute la status line")
        if need > area:
            extra += f"  {off + 1}-{min(need, off + area)}/{need}"
        self.section(top, 0, w, _("Settings", "Réglages"), extra)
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
                elif kind == "option":
                    key = keys[val]
                    segs = self.setting_segs(key, cfg.get(key, st["defaults"].get(key)), focus=val == sel)
                    vx = self.put_option(y, x, lw, maxx, labels[val], segs, focus=val == sel)
                    self.opt_hits.append((y, x - 2, maxx, val, vx))
        key = keys[sel]
        help_text = self.keys_text(self.SETTING_HELP.get(key, ""))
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
