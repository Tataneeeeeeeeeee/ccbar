"""The ? screen: every key, and what is new."""

from ..helpers import fit, text_width
from ..i18n import _
from .options import wrap_words


class KeysMixin:
    # The ? screen: columns of (group, [(key, what it does)])
    KEY_LIST = (
        ((_("Select & move", "Choisir et bouger"), [
            ("←→↑↓", _("select an element", "choisir un élément")), ("hjkl", _("the same", "pareil")),
            (_("⇧+arrows", "⇧+flèches"), _("move it", "le déplacer")), ("m", _("move mode", "mode déplacement")),
            (_("click", "clic"), _("select", "choisir")), (_("drag", "glisser"), _("move with the mouse", "déplacer à la souris")),
            (_("double-click", "double-clic"), _("its options", "ses options")),
            (_("wheel", "molette"), _("line to line", "de ligne en ligne"))]),
         (_("In the views", "Dans les vues"), [("n", _("Themes: new from it", "Thèmes : nouveau depuis")),
                                               ("e", _("Themes: edit colors", "Thèmes : modif. couleurs")),
                                               ("d", _("Themes: delete yours", "Thèmes : suppr. les tiens")),
                                               ("P", _("share to the gallery", "partager à la galerie")),
                                               ("g", _("Usage: budgets", "Usage : budgets")),
                                               (_("Home End", "Début Fin"), _("first, last row", "1re, dernière ligne"))])),
        ((_("Edit", "Modifier"), [
            ("a", _("add an element", "ajouter un élément")), ("y", _("duplicate", "dupliquer")),
            ("d", _("delete", "supprimer")), ("⏎", _("options", "options")), ("c", _("color", "couleur")),
            ("b", _("background", "fond")), ("u", _("undo", "annuler")), ("U", _("redo", "rétablir"))]),
         (_("Lines", "Lignes"), [("n", _("new line below", "nouvelle ligne dessous")),
                                 ("D", _("delete the line", "supprimer la ligne"))]),
         (_("Preview", "Aperçu"), [("p", _("real session / sample", "vraie session / exemple")),
                                   ("w", _("width", "largeur")),
                                   ("v", _("raw, as Claude Code shows it", "brut, comme Claude Code"))])),
        ((_("Views", "Vues"), [
            ("tab", _("next view", "vue suivante")), ("⇧tab", _("previous view", "vue précédente")),
            ("o", _("presets", "presets")), ("t", _("themes", "thèmes")), ("$", _("usage", "usage")),
            ("g", _("settings", "réglages")), ("/", _("search a list", "chercher dans une liste")),
            ("?", _("this list", "cette liste"))]),
         (_("Layout", "Disposition"), [
            ("s", _("save", "sauver")), ("S", _("save as a preset", "sauver comme preset")),
            ("i", _("show it in Claude Code", "l'afficher dans Claude Code")),
            ("R", _("back to the default", "revenir au défaut")), ("q", _("quit", "quitter"))])),
    )
    NEW_IN = (_("New in 2.3:", "Nouveau en 2.3 :"),
              _("P shares a preset or theme to the gallery; w shows what's new.",
                "P partage un preset ou un thème dans la galerie ; w montre les nouveautés."))

    # -- the list of keys
    def key_columns(self, w):
        """The ? screen's columns as [[(group, keys)]] and their widths: three, or fewer on a narrow screen."""
        def width(col):
            kw = max(text_width(self.keys_text(k)) for _g, keys in col for k, _l in keys)
            return max(max(text_width(g) for g, _k in col), kw + 2 + max(text_width(l) for _g, keys in col for _k, l in keys))
        groups = [g for col in self.KEY_LIST for g in col]
        for n in (3, 2, 1):
            if n == len(self.KEY_LIST):
                cols = [list(col) for col in self.KEY_LIST]
            else:  # the groups in order, about as many rows in each column
                target, cols = sum(len(keys) + 2 for _g, keys in groups) / n, [[]]
                for g in groups:
                    if cols[-1] and sum(len(keys) + 2 for _g, keys in cols[-1]) + len(g[1]) / 2 > target and len(cols) < n:
                        cols.append([])
                    cols[-1].append(g)
            widths = [width(col) for col in cols]
            if sum(widths) + 4 * (n - 1) + 4 <= w or n == 1:
                return cols, widths

    def show_keys(self):
        """?: every key, grouped, over the whole screen. esc, ? or q close it; ↑↓ scroll when it does not fit."""
        off = 0
        while True:
            h, w = self.scr.getmaxyx()
            if h < 16 or w < 60:
                self.draw()
                k = self.key()
                if k in ("\x1b", "?", "q"):
                    return
                continue
            cols, widths = self.key_columns(w)
            lines = []  # per column: (kind, text, text) rows
            for col in cols:
                rows = []
                for title, keys in col:
                    rows.append(("title", title, ""))
                    rows += [("key", self.keys_text(k), label) for k, label in keys]
                    rows.append(("", "", ""))
                lines.append(rows[:-1])
            nx = 3 + text_width(self.NEW_IN[0])
            new_in = wrap_words(self.NEW_IN[1], max(1, w - nx - 2))
            if len(new_in) > 2:
                new_in = [new_in[0], fit(" ".join(new_in[1:]), max(1, w - nx - 2))]
            top, visible = 4, max(1, h - 3 - 5 - (len(new_in) - 1))
            total = max(len(rows) for rows in lines)
            off = max(0, min(off, total - visible))
            self.scr.erase()
            self.draw_header(w, self.data()[2])
            x = 2 + self.put(2, 2, _("All keys", "Toutes les touches"), self.attr(None, "bold"))
            self.put(2, x + 1, fit(_("· the line at the bottom shows the ones for what you are doing",
                                     "· la ligne du bas montre celles de ce que tu fais"), max(0, w - x - 2)),
                     self.attr(None, "dim"))
            gap = max(4, min(10, (w - 4 - sum(widths)) // max(1, len(cols))))
            x = 2
            for rows, cw in zip(lines, widths):
                kw = max(text_width(r[1]) for r in rows if r[0] == "key")
                for i, (kind, a, b) in enumerate(rows[off:off + visible]):
                    y = top + i
                    if kind == "title":
                        self.put(y, x, a, self.attr("claude", "bold"))
                    elif kind == "key":
                        self.put(y, x + kw - text_width(a), a, self.attr("claude", "bold"))
                        self.put(y, x + kw + 2, b)
                x += cw + gap
            if total > visible:
                self.put(top - 1, w - 12, f"{off + 1}-{min(total, off + visible)}/{total}", self.attr(None, "dim"))
            ny = h - 2 - len(new_in)
            self.put(ny, 2, self.NEW_IN[0], self.attr("yellow"))
            for i, part in enumerate(new_in):
                self.put(ny + i, nx, part, self.attr(None, "dim"))
            self.put(h - 2, 0, "─" * w, self.attr(None, "dim"))
            self.draw_keys(h - 1, w, *self.FOOTER["help-scroll" if total > visible else "help"])
            self.scr.refresh()
            k = self.key()
            if k == self.c.KEY_MOUSE and self.mouse:
                k = {"up": self.c.KEY_UP, "down": self.c.KEY_DOWN}.get(self.mouse[2])
            if k in ("\x1b", "?", "q"):
                return
            if k == "w":
                self.whats_new()
            elif k in (self.c.KEY_UP, "k"):
                off -= 1
            elif k in (self.c.KEY_DOWN, "j"):
                off += 1
            elif k == self.c.KEY_PPAGE:
                off -= visible
            elif k == self.c.KEY_NPAGE:
                off += visible
            elif k in (self.c.KEY_HOME, self.c.KEY_END):  # the top, the bottom
                off = 0 if k == self.c.KEY_HOME else total
