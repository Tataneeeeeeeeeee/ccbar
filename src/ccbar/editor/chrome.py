"""The header (the views' tabs) and the footer (the keys of what you are doing); switching views."""

import contextlib
import os

from ..elements import MODULES
from ..helpers import clip, fit, text_width
from ..i18n import _
from ..paths import SETTINGS
from ..settings import is_ours, read_settings


class ChromeMixin:
    # The views, the tabs of the header: (name, label, method, key). A view is a method that runs until the view
    # closes, with its own loop (self.draw(), then what it shows over it, then a key). open_view() sets self.view
    # to its name meanwhile, so the header highlights its tab and draw() can tell what is on screen. Inside a view,
    # self.view_switch(k) handles tab / shift-tab and the other views' keys: it returns True when the view must
    # return, with self.next_view telling open_view() which view comes next (None: back to Layout). To make a
    # view a screen of its own instead of a dialog over the layout, give it a method that draws it: draw_header()
    # and draw_footer() frame any screen, and self.context picks the footer's keys (FOOTER).
    VIEWS = (
        ("layout", _("Layout", "Disposition"), None, None),
        ("themes", _("Themes", "Thèmes"), "themes", "t"),
        ("presets", _("Presets", "Presets"), "presets", "o"),
        ("usage", _("Usage", "Usage"), "usage", "$"),
        ("settings", _("Settings", "Réglages"), "settings", "g"),
    )
    VIEW_KEYS = {key: name for name, _label, _method, key in VIEWS if key}

    # The footer: the keys of what you are doing, per context (self.context), as (left, right) lists of
    # (key, label). Register a context with Editor.FOOTER["name"] = (keys, right), then draw with
    # `with self.in_context("name"):` around the loop of a dialog or view.
    ESC = _("esc", "échap")
    ALL_KEYS = ("?", _("all keys", "touches"))
    QUIT = ("q", _("quit", "quitter"))
    TAB = ("tab", _("views", "vues"))
    ESC_CLOSE = (ESC, _("close", "fermer"))
    TYPE = _("type", "tape")
    FOOTER = {
        "normal": ([("←→↑↓", _("select", "choisir")), ("⇧←→", _("move", "bouger")), ("⏎", _("options", "options")),
                    ("a", _("add", "ajouter")), ("d", _("delete", "suppr.")), ("u", _("undo", "annuler")),
                    ("s", _("save", "sauver")), TAB], [ALL_KEYS, QUIT]),
        "moving": ([("←→", _("along the line and across zones", "dans la ligne et entre zones")),
                    ("↑↓", _("to another line", "vers une autre ligne")), ("⏎", _("done", "terminé"))], []),
        "add": ([(TYPE, _("to search", "pour chercher")), ("↑↓", _("pick", "choisir")),
                 ("←→", _("category", "catégorie")), ("⏎", _("add here", "ajouter ici")),
                 (ESC, _("cancel", "annuler"))], []),
        "options": ([("↑↓", _("option", "option")), ("←→", _("change", "changer")),
                     ("⏎", _("type a value", "taper une valeur")), ("r", _("reset", "défaut")),
                     ("tab", _("next group", "groupe suivant")), (ESC, _("back to the line", "retour à la ligne"))],
                    [ALL_KEYS]),
        "settings": ([("↑↓", _("setting", "réglage")), ("←→", _("change", "changer")),
                      ("⏎", _("type a value", "taper une valeur")), ("r", _("reset", "défaut")),
                      ("tab", _("next group", "groupe suivant")), ("w", _("what's new", "nouveautés")),
                      (ESC, _("back", "retour"))], [ALL_KEYS]),
        "presets": ([("↑↓", _("preview", "aperçu")), ("⏎", _("load", "charger")), ("s", _("keep", "garder")),
                     ("/", _("search", "chercher")), ("d", _("delete yours", "suppr. les tiens")),
                     (ESC, _("back", "retour"))], [TAB, ALL_KEYS]),
        "presets-yours": ([("↑↓", _("preview", "aperçu")), ("⏎", _("load", "charger")), ("P", _("share", "partager")),
                           ("/", _("search", "chercher")), ("d", _("delete", "supprimer")), (ESC, _("back", "retour"))],
                          [TAB, ALL_KEYS]),
        "presets-gallery": ([("↑↓", _("preview", "aperçu")), ("⏎", _("load", "charger")), ("s", _("keep", "garder")),
                             ("/", _("search", "chercher")), (ESC, _("back", "retour"))], [TAB, ALL_KEYS]),
        "presets-save": ([("↑↓", _("preview", "aperçu")), ("⏎", _("save your layout as…", "sauver sous…")),
                          ("P", _("share", "partager")), ("/", _("search", "chercher")), (ESC, _("back", "retour"))], [TAB, ALL_KEYS]),
        "presets-fetch": ([("↑↓", _("preview", "aperçu")), ("⏎", _("download the gallery", "télécharger la galerie")),
                           ("/", _("search", "chercher")), (ESC, _("back", "retour"))], [TAB, ALL_KEYS]),
        "presets-search": ([(TYPE, _("to filter", "pour filtrer")), ("↑↓", _("preview", "aperçu")),
                            ("⏎", _("load", "charger")), (ESC, _("clear · close", "effacer · fermer"))], [TAB]),
        "usage": ([("←→", _("days · projects · models", "jours · projets · modèles")), ("↑↓", _("pick a day", "choisir un jour")),
                   ("g", _("budgets", "budgets")), (ESC, _("back", "retour"))], [TAB, ALL_KEYS]),
        "usage-projects": ([("←→", _("days · projects · models", "jours · projets · modèles")),
                            ("↑↓", _("pick a project", "choisir un projet")), ("g", _("budgets", "budgets")),
                            (ESC, _("back", "retour"))], [TAB, ALL_KEYS]),
        "usage-models": ([("←→", _("days · projects · models", "jours · projets · modèles")),
                          ("↑↓", _("pick a model", "choisir un modèle")), ("g", _("budgets", "budgets")),
                          (ESC, _("back", "retour"))], [TAB, ALL_KEYS]),
        "themes": ([("↑↓", _("preview", "aperçu")), ("⏎", _("apply", "appliquer")), ("n", _("new from this", "nouveau depuis")),
                    ("e", _("edit", "modifier")), ("/", _("search", "chercher")),
                    (ESC, _("back", "retour"))], [TAB, ALL_KEYS]),
        "themes-yours": ([("↑↓", _("preview", "aperçu")), ("⏎", _("apply", "appliquer")),
                          ("e", _("edit", "modifier")), ("n", _("new from this", "nouveau depuis")),
                          ("P", _("share", "partager")), ("/", _("search", "chercher")), ("d", _("delete", "supprimer")),
                          (ESC, _("back", "retour"))], [ALL_KEYS]),  # tab: the header's tabs say it
        "themes-gallery": ([("↑↓", _("preview", "aperçu")), ("⏎", _("install and apply", "installer et appliquer")),
                            ("n", _("new from this", "nouveau depuis")), ("e", _("edit", "modifier")),
                            ("/", _("search", "chercher")), (ESC, _("back", "retour"))], [TAB, ALL_KEYS]),
        "theme-edit": ([("↑↓", _("color", "couleur")), ("←→", _("darker · lighter", "plus sombre · plus clair")),
                        ("⏎", _("type a hex", "taper un hex")), ("r", _("reset", "défaut")), ("s", _("save", "sauver")),
                        ("tab", _("next group", "groupe suivant")), (ESC, _("back", "retour"))], [ALL_KEYS]),
        "theme-unsaved": ([("s", _("save", "sauver")), ("d", _("discard", "abandonner")),
                           (ESC, _("keep editing", "continuer"))], []),
        "themes-fetch": ([("↑↓", _("preview", "aperçu")), ("⏎", _("download the gallery", "télécharger la galerie")),
                          ("/", _("search", "chercher")), (ESC, _("back", "retour"))], [TAB, ALL_KEYS]),
        "themes-search": ([(TYPE, _("to filter", "pour filtrer")), ("↑↓", _("preview", "aperçu")),
                           ("⏎", _("apply", "appliquer")), (ESC, _("clear · close", "effacer · fermer"))], [TAB]),
        "help": ([("w", _("what's new", "nouveautés")), ESC_CLOSE], []),
        "help-scroll": ([("↑↓", _("scroll", "défiler")), ("w", _("what's new", "nouveautés")), ESC_CLOSE], []),
        "whats-new": ([("⏎/" + ESC, _("continue", "continuer"))], []),
        "whats-new-scroll": ([("⏎/" + ESC, _("continue", "continuer")), ("↑↓", _("scroll", "défiler"))], []),
        "welcome-layout": ([("↑↓", _("look", "regarder")), ("⏎", _("choose", "choisir")),
                            (ESC, _("skip this step", "passer cette étape"))], [("q", _("skip all", "tout passer"))]),
        "welcome-colors": ([("↑↓", _("look", "regarder")), ("⏎", _("choose", "choisir")),
                            ("←", _("back to layouts", "retour aux dispositions")),
                            (ESC, _("skip this step", "passer cette étape"))], [("q", _("skip all", "tout passer"))]),
        "welcome-install": ([("↑↓", _("pick", "choisir")), ("⏎", _("choose", "valider")),
                             ("←", _("back to colors", "retour aux couleurs")),
                             (ESC, _("not now", "pas maintenant"))], [("q", _("skip all", "tout passer"))]),
        "share-name": ([("⏎", _("next", "suivant")), ("↑↓", _("field", "champ")), (ESC, _("cancel", "annuler")),
                        ("ctrl-u", _("clear", "effacer"))], []),
        "share-description": ([("⏎", _("share", "partager")), ("↑↓", _("field", "champ")), (ESC, _("cancel", "annuler")),
                               ("ctrl-u", _("clear", "effacer"))], []),
        "share-problems": ([ESC_CLOSE], []),
        "share-done": ([("⏎", _("close", "fermer"))], []),
        "prompt": ([("⏎", _("confirm", "valider")), (ESC, _("cancel", "annuler")), ("ctrl-u", _("clear", "effacer"))],
                   []),
        "confirm": ([(_("y", "o"), _("yes", "oui")), ("n", _("no", "non"))], []),
        "quit": ([("s", _("save and quit", "sauver et quitter")), ("q", _("quit without saving", "ne pas sauver")),
                  (ESC, _("cancel", "annuler"))], []),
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
        _("drag an element with the mouse to move it; double-click opens its options.",
          "glisse un élément à la souris pour le déplacer ; un double-clic ouvre ses options."),
        _("y duplicates an element: show its bar on one copy and its reset time on the other.",
          "y duplique un élément : sa barre sur une copie, son heure de reset sur l'autre."),
        _("w previews the line at Claude Code's width, and lists what it hides.",
          "w montre la ligne à la largeur de Claude Code, et liste ce qu'elle masque."),
        _("p shows your last real Claude Code session instead of the sample.",
          "p montre ta dernière vraie session Claude Code au lieu de l'exemple."),
        _("t tries the themes on your layout; ⏎ keeps one, u undoes it.",
          "t essaie les thèmes sur ta disposition ; ⏎ en garde un, u l'annule."),
    )

    @contextlib.contextmanager
    def in_context(self, name):
        """The footer shows the keys of `name` (FOOTER) until the block ends."""
        before, self.context = self.context, name
        try:
            yield
        finally:
            self.context = before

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
        """The right of the header, [(text, attr)] by importance: the preset (or layout file), unsaved changes,
        the preview's data, whether Claude Code shows it. Short: without the preset's "(modified)". While a view
        previews a preset or a theme, the preset and unsaved changes are your layout's, not the previewed one's."""
        parts = []
        cfg = self.yours()
        name, modified = self.preset_status(cfg)
        if self.path:
            parts.append(("◆ " + clip(os.path.basename(self.path), 30), self.attr("claude")))
        elif name:
            parts.append((f"◆ {name}" + (_(" (modified)", " (modifié)") if modified and not short else ""),
                          self.attr("claude")))
        if self.dirty(cfg):
            parts.append(("● " + _("unsaved", "non sauvé"), self.attr("yellow")))
        data = "◉ " + (_("sample", "exemple") if sample else _("real", "réel"))
        if self.clean:
            data += _(" · raw", " · brut")
        if self.preview_width:
            data += f" · {self.preview_width[1]} cols"
        parts.append((data, self.attr(None, "dim")))
        if self.installed():
            parts.append(("✓ " + _("installed", "installé"), self.attr("green")))
        else:
            parts.append(("✗ " + _("not installed", "pas installé"), self.attr(None, "dim")))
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
            self.put(h - 3, 1, fit(_("MOVING ", "DÉPLACEMENT ") + name, w - 2), self.attr("claude", "bold"))
        elif self.msg:
            self.put(h - 3, 1, fit(self.keys_text(self.msg), w - 2), self.attr("claude", "bold"))
        elif self.context == "normal":
            self.put(h - 3, 1, fit(_("Tip: ", "Astuce : ") + self.keys_text(self.TIPS[self.tip]), w - 2),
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
