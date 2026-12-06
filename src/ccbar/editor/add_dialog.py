"""The add dialog: pick an element to add, with its description and a preview."""

import copy

from ..config import OPTS, VALUE_LABELS
from ..elements import CATEGORIES, MODULES, NEEDS
from ..helpers import Ctx, clip, fit, segs_width, text_width
from ..i18n import _
from ..presets import item_name
from ..render import layout_rows, render_item
from ..style import ZONES, seg


class AddMixin:
    # -- dialogs
    # -- the add dialog (a): in the inspector area, so the canvas stays in sight with a caret where it goes
    def insertion(self):
        """Where an added element goes, as (line, zone, index): right after the selected element; on an empty
        line, at the start of its left zone."""
        li, zone, i = self.sel
        return (li, "left", 0) if zone is None else (li, zone, i + 1)

    def insertion_text(self):
        li, zone, _i = self.sel
        where = VALUE_LABELS[zone or "left"]
        if zone is None:
            return _(f"it goes at the start of line {li + 1}, {where} zone",
                     f"il va au début de la ligne {li + 1}, zone {where}")
        name = item_name(self.sel_item())
        return _(f"it goes after {name} on line {li + 1}, {where} zone",
                 f"il va après {name} sur la ligne {li + 1}, zone {where}")

    @staticmethod
    def add_matches(query):
        """[(category index, element)] of every category, for the elements whose key, name or description has
        `query`."""
        q = query.strip().lower()
        return [(c, key) for c, (_name, keys) in enumerate(CATEGORIES) for key in keys
                if q in f"{key} {MODULES[key]['name']} {MODULES[key]['desc']}".lower()]

    def pick_module(self):
        self.dialog = self.adding = True
        try:
            with self.in_context("add"):
                return self._pick_module()
        finally:
            self.dialog = self.adding = False

    def _pick_module(self):
        """The element picked (⏎ or a double-click), or None (esc, or a click outside). Without a search, the list
        shows a category's elements; with one, the matches of every category, in category order."""
        item = self.sel_item()
        cat = next((c for c, (_n, keys) in enumerate(CATEGORIES) if item and item.get("type") in keys), 0)
        query, sel, off, keep = "", 0, 0, None
        d, raw, sample = self.data()
        ctx = Ctx(d, self.cfg, raw, sample)
        while True:
            shown = self.add_matches(query) if query else [(cat, key) for key in CATEGORIES[cat][1]]
            if keep:  # the element focused before a backspace, still there
                sel, keep = next((n for n, (_c, key) in enumerate(shown) if key == keep), 0), None
            sel = max(0, min(sel, len(shown) - 1))
            if shown:
                cat = shown[sel][0]
            self.draw()
            hits, off = self.draw_add(ctx, query, cat, shown, sel, off)
            self.scr.refresh()
            k = self.key()
            if k == self.c.KEY_MOUSE and self.mouse:
                x, y, kind = self.mouse
                k = None
                if kind in ("up", "down"):
                    k = self.c.KEY_UP if kind == "up" else self.c.KEY_DOWN
                elif kind in ("click", "double"):
                    hit = next((t for hy, x0, x1, t in hits if hy == y and x0 <= x < x1), None)
                    top, bottom = self.inspector
                    if hit is None and not top <= y < bottom:
                        return None  # outside the dialog
                    if hit and hit[0] == "key":
                        k = hit[1]
                    elif hit and hit[0] == "category":
                        if query:  # its first match
                            sel = next((n for n, (c, _k) in enumerate(shown) if c == hit[1]), sel)
                        else:
                            cat, sel = hit[1], 0
                    elif hit:
                        sel = hit[1]
                        if kind == "double":
                            return shown[sel][1]
            if k == "\x1b":
                return None
            if self.is_enter(k):
                if shown:
                    return shown[sel][1]
            elif k == self.c.KEY_UP:
                sel = max(0, sel - 1)
            elif k == self.c.KEY_DOWN:
                sel += 1
            elif k in (self.c.KEY_HOME, self.c.KEY_END):  # the first element, the last
                sel = 0 if k == self.c.KEY_HOME else max(0, len(shown) - 1)
            elif k in (self.c.KEY_LEFT, self.c.KEY_RIGHT):
                step = -1 if k == self.c.KEY_LEFT else 1
                if query:  # the first match of the previous or next category that has some
                    ahead = sorted({c for c, _k in shown if (c - cat) * step > 0}, key=lambda c: c * step)
                    if ahead:
                        sel = next(n for n, (c, _k) in enumerate(shown) if c == ahead[0])
                else:
                    cat, sel = (cat + step) % len(CATEGORIES), 0
            elif self.is_backspace(k):
                if query:  # more matches: the focused element stays focused (with no search, in its category)
                    query, sel, keep = query[:-1], 0, shown[sel][1] if shown else None
            elif isinstance(k, str) and k.isprintable():
                query, sel = query + k, 0

    def draw_add(self, ctx, query, cat, shown, sel, off):
        """The add dialog over the inspector area, the caret on the canvas and what it means on the message line.
        Returns ([(y, x0, x1, target)] for the mouse, the list's scroll); a target is ("category", index),
        ("element", index in `shown`) or ("key", a key)."""
        h, w = self.scr.getmaxyx()
        top, bottom = self.inspector
        if h < 16 or w < 60 or bottom - top < 3:
            return [], off
        dim, bold, accent = self.attr(None, "dim"), self.attr(None, "bold"), self.attr("claude", "bold")
        for y in range(top, bottom):
            self.put(y, 0, " " * w)
        self.draw_caret()
        self.put(h - 3, 0, " " * w)
        x = 1 + self.put(h - 3, 1, "▌", accent)
        self.put(h - 3, x + 1, fit(_(f"on line {self.sel[0] + 1} marks where it goes · ⇧←→ moves it after adding",
                                     f"sur la ligne {self.sel[0] + 1} marque où il va · ⇧←→ le déplace après l'ajout"),
                                   max(0, w - x - 3)), dim)

        # the title, then the search
        x = self.put(top, 0, "── ", dim)
        x += self.put(top, x, _("Add an element", "Ajouter un élément"), bold)
        x += 1 + self.put(top, x + 1, fit("· " + self.insertion_text(), max(0, w - x - 4)), dim)
        self.put(top, x + 1, "─" * max(0, w - x - 1), dim)
        x = 4 + self.put(top + 1, 4, _("Search ", "Chercher "), dim)
        x += self.put(top + 1, x, clip(query, max(1, w - x - 30)), bold)
        x += self.put(top + 1, x, "▏", self.attr("claude"))
        if not query:
            hint = _(f"type to search all {len(MODULES)} elements", f"tape pour chercher parmi les {len(MODULES)} éléments")
        elif shown:
            hint = _(f"{len(shown)} match" + ("es" if len(shown) > 1 else ""),
                     f"{len(shown)} résultat" + ("s" if len(shown) > 1 else ""))
        else:
            hint = _("no element matches", "aucun élément ne correspond")
        self.put(top + 1, x + 1, clip(hint, max(0, w - x - 2)), dim)

        y0 = top + 3 if bottom - top >= 9 else top + 2
        if y0 >= bottom:
            return [], off
        counts = [len(keys) for _n, keys in CATEGORIES] if not query else \
            [sum(1 for c, _k in shown if c == n) for n in range(len(CATEGORIES))]
        hits = []
        wide = w >= 100  # three columns; narrower, the category is a line above the list
        if wide:
            lx, ly, dx = 28, y0, 58
            for n, (name, _keys) in enumerate(CATEGORIES[:bottom - y0]):
                on, y = n == cat, y0 + n
                a = accent | self.c.A_REVERSE if on else (0 if query and counts[n] else dim)
                self.put(y, 4, f"{name:<18}", a)
                self.put(y, 23, f"{counts[n]:>2}", a if on else dim)
                hits.append((y, 4, 26, ("category", n)))
        else:
            # the details start after the longest category and its arrows (French names are longer)
            lx, ly = 2, y0 + 1
            dx = max(26, lx + 6 + max(text_width(f"{name} {len(keys)}") for name, keys in CATEGORIES))
            x = lx + self.put(y0, lx, "◂ ", dim)
            hits.append((y0, lx, x, ("key", self.c.KEY_LEFT)))
            x += self.put(y0, x, f"{CATEGORIES[cat][0]} {counts[cat]}", accent | self.c.A_REVERSE)
            self.put(y0, x, " ▸", dim)
            hits.append((y0, x, x + 2, ("key", self.c.KEY_RIGHT)))

        # the elements, scrolled to keep the focused one in sight
        visible, nw = bottom - ly, dx - lx - 4
        if visible > 0:
            if sel < off:
                off = sel
            if sel >= off + visible:
                off = sel - visible + 1
            off = max(0, min(off, max(0, len(shown) - visible)))
            for n, (_c, key) in enumerate(shown[off:off + visible]):
                y, on = ly + n, off + n == sel
                if on:
                    self.put(y, lx, "❯", accent)
                self.put(y, lx + 2, fit(MODULES[key]["name"], nw), bold if on else 0)
                hits.append((y, lx, lx + 2 + nw, ("element", off + n)))
            if off and sel != off:
                self.put(ly, lx, "↑", dim)
            if off + visible < len(shown) and sel != off + visible - 1:
                self.put(ly + visible - 1, lx, "↓", dim)
            if not shown:
                self.put(ly, lx + 2, clip(_("nothing here", "rien ici"), nw), dim)
        if shown:
            self.draw_add_details(ctx, shown[sel][1], dx, y0, bottom, w)
        return hits, off

    def draw_add_details(self, ctx, key, x0, top, bottom, w):
        """The focused element of the add dialog: its name, description, how it looks alone and on its line, its
        options and what it needs."""
        mod = MODULES[key]
        dim, width = self.attr(None, "dim"), w - x0 - 1
        if width < 10:
            return
        li = self.insertion()[0]
        labels = {"looks": _("Looks like", "Aperçu"), "line": _(f"On line {li + 1}", f"Ligne {li + 1}"),
                  "options": _("Options", "Options"), "needs": _("Needs", "Requiert")}
        lw = max(text_width(t) for t in labels.values()) + 2
        vx, vw = x0 + lw, width - lw

        def fit(text, n):
            return text if text_width(text) <= n else clip(text, max(0, n - 1)) + "…"

        desc = []  # the description on two lines at most
        for word in mod["desc"].split():
            if desc and text_width(desc[-1] + " " + word) <= width:
                desc[-1] += " " + word
            else:
                desc.append(word)
        if len(desc) > 2:
            desc = [desc[0], fit(" ".join(desc[1:]), width)]
        rows = [("name", None)] + [("desc", t) for t in desc] + [None, ("looks", None), ("line", None), None,
                                                                   ("options", None)]
        if key in NEEDS:
            rows.append(("needs", None))
        if len(rows) > bottom - top:
            rows = [r for r in rows if r]
        for y, row in zip(range(top, bottom), rows):
            if not row:
                continue
            kind, text = row
            if kind == "name":
                self.put(y, x0, fit(mod["name"], width), self.attr(None, "bold"))
            elif kind == "desc":
                self.put(y, x0, fit(text, width), dim)
            else:
                self.put(y, x0, labels[kind], dim)
            if kind == "looks":
                segs = render_item(ctx, {"type": key})
                if key == "newline":
                    self.put(y, vx, fit("↵ " + _("what follows goes to the next line",
                                                 "la suite passe à la ligne en dessous"), vw), self.attr("claude"))
                elif segs and segs_width(segs):
                    self.put_segs(y, vx, segs, 0, vx + vw)
                else:
                    self.put(y, vx, fit(_("(empty with this data)", "(vide avec ces données)"), vw), dim)
            elif kind == "line":
                for x, segs, new in self.add_preview(ctx, key, vw):
                    self.put_segs(y, vx + x, segs, self.c.A_REVERSE if new else 0, vx + vw)
            elif kind == "options":
                text = ""  # its own options first, then the main common ones, as many as fit
                for k in mod["opts"] + ["color", "style", "label", "when"]:
                    name = OPTS[k][0].split(" (")[0].lower()
                    if text_width(text + name) + 3 > vw:
                        break
                    text += (", " if text else "") + name
                self.put(y, vx, text + "…")
            elif kind == "needs":
                self.put(y, vx, fit(NEEDS[key], vw))

    def add_preview(self, ctx, key, width):
        """The zone the element goes to, with it in place: [(x, segs, whether it is the new element)] from x 0; cut
        on the left (…) when the new element would end past `width`, and on the right (…) when what follows it
        does, at whole elements both ways."""
        li, zone, i = self.insertion()
        line = copy.deepcopy(self.lines()[li])
        for z in ZONES:
            if z != zone:
                line[z] = []
        line[zone].insert(i, {"type": key})
        try:
            rows = layout_rows(ctx, self.cfg, line, width, placeholders=True)
        except Exception:
            return []
        placed = next((p for p, _cut in rows if any(q["ref"] == (zone, i) for q in p)), [])
        if not placed:
            return []
        x_min = min(p["x"] for p in placed)
        out = [(p["x"] - x_min, p["segs"], p["ref"] == (zone, i), p["ref"] is None) for p in placed]
        def end_of(o):
            return o[0] + segs_width(o[1])

        new = next(o for o in out if o[2])
        cut_right = max(map(end_of, out)) > width and any(o[0] > new[0] and not o[3] for o in out)
        room = width - 2 if cut_right else width  # with " …" after it when what follows is cut
        end = end_of(new)
        if end > room:  # start at the first element that leaves room for it, after a …
            need = end - room + 2
            shift = min([x for x, _s, _n, sep in out if not sep and x >= need] or [new[0]]) - 2
            out = [o for o in out if o[0] - shift >= 2]
            out = [(0, [seg("…", None, "dim")], False, True)] + [(x - shift, s, n, sep) for x, s, n, sep in out]
        if max(map(end_of, out)) > width:  # end after the last whole element that fits, with a …
            out = [o for o in out if end_of(o) <= width - 2 or o[2]]
            while out and out[-1][3] and not out[-1][2]:  # not on a separator
                out.pop()
            out.append((max(map(end_of, out), default=0) + 1, [seg("…", None, "dim")], False, True))
        return [(x, s, n) for x, s, n, _sep in out]

    def draw_caret(self):
        """▌ on the canvas where the element goes: right after the selected element; before an empty line."""
        li, zone, i = self.sel
        a = self.attr("claude", "bold")
        if zone is None:
            y = next((hy for hy, _x0, _x1, ref in self.hits if ref[0] == li), None)
            if y is not None:
                self.put(y, self.GUTTER - 1, "▌", a)
            return
        end = next(((hy, x1) for hy, _x0, x1, ref in self.hits if ref == (li, zone, i)), None)
        if end:
            self.put(end[0], min(end[1], self.GUTTER + self.canvas_w), "▌", a)
