"""The inspector of the layout screen and the options in place (shared with Settings)."""

import time

from ..config import COMMON_DEFAULTS, VALUE_LABELS
from ..doctor import SLOW_RENDER
from ..elements import METRICS, MODULES, fmt_num, parse_when
from ..helpers import clip, fit, text_width
from ..i18n import _
from ..presets import item_name
from ..render import render_text
from ..style import COLOR_KEYS, COLOR_NAMES, HEX, ZONES, is_color
from .options import (SWATCHES, fmt_amount, fmt_value, item_fields, option_groups, option_help, ordinal, short_label,
    wrap_words)


class InspectorMixin:
    def draw_inspector(self, ctx, top, bottom):
        """The area between the canvas and the footer, rows [top, bottom): the selected element (its place, its
        description, its main options) and, when there is room, the line's outline and the layout's summary; or
        the element's options while they are open (draw_options)."""
        h, w = self.scr.getmaxyx()
        if self.editing:
            return self.draw_options(top, bottom)
        if self.dialog:  # a dialog covers the area
            self.put(top, 0, "─" * w, self.attr(None, "dim"))
            return
        dim = self.attr(None, "dim")
        rw = max(34, min(40, w - 70))  # the outline and the summary, when the options keep 64 columns
        right = w - rw - 2 >= 64 and bottom - top >= 5
        rx = w - rw
        split = rx - 2 if right else w
        item = self.sel_item()
        li, zone, i = self.sel
        if item:
            mod = MODULES.get(item.get("type"))
            n = len(self.lines()[li][zone])
            self.section(top, 0, split, item_name(item),
                         _(f"· line {li + 1} · {VALUE_LABELS[zone]} zone · {ordinal(i + 1)} of {n}",
                           f"· ligne {li + 1} · zone {VALUE_LABELS[zone]} · {ordinal(i + 1)} sur {n}"))
            x = 4
            if self.preview_width and not any(ref == (zone, i) for _li, refs in self.rowpos if _li == li
                                              for ref, _x in refs):
                x += 2 + self.put(top + 1, x, _("(not shown at this width)", "(pas affiché à cette largeur)"),
                                  self.attr("yellow"))
            self.put(top + 1, x, clip(mod["desc"] if mod else _("unknown element", "élément inconnu"),
                                      max(0, split - x - 2)), dim)
            if mod:
                self.draw_quick_options(item, top + 3, bottom, split)
        else:
            self.section(top, 0, split, _(f"Line {li + 1}", f"Ligne {li + 1}"), _("· empty", "· vide"))
            self.put(top + 1, 4, clip(_("Empty line · a adds an element · D deletes the line",
                                        "Ligne vide · a y ajoute un élément · D supprime la ligne"), split - 6), dim)
        if right:
            self.draw_outline(ctx, top, bottom, rx, w)

    def section(self, y, x0, x1, title, extra=""):
        """A section's title row from x0 to x1: ── Title extra ─────"""
        rule = self.attr(None, "dim")
        x = x0 + self.put(y, x0, "── ", rule)
        x += self.put(y, x, clip(title, max(0, x1 - x - 1)), self.attr(None, "bold"))
        if extra and x1 - x > 4:
            x += 1 + self.put(y, x + 1, fit(extra, x1 - x - 3), rule)
        if x1 - x > 1:
            self.put(y, x + 1, "─" * (x1 - x - 1), rule)

    def value_text(self, key, kind, value, unit=""):
        """An option's value as the inspector and the options panel write it."""
        if key in COLOR_KEYS and value in (None, "default"):
            return _("none", "aucun") if key == "bg" else _("default", "défaut")
        if kind in ("text", "combo") and not value:
            return _("always", "toujours") if key == "when" else _("none", "aucun")
        if key == "when":
            return str(value)
        if kind == "num" and key in ("warn_at", "crit_at", "show_from"):
            if not value:
                return _("always", "toujours") if key == "show_from" else \
                    _("global", "global") if unit == "%" else _("off", "non")
            return fmt_amount(value, unit)
        return fmt_value(key, kind, value)

    def value_segs(self, key, kind, value, unit="", choices=None, focus=False, room=0):
        """[(text, attr)] of a value: colors in their color, thresholds in theirs, defaults dimmed; a short list
        of choices (style) written out, the current one marked. Focused: in the accent color, reversed."""
        dim, rev = self.attr(None, "dim"), self.c.A_REVERSE
        text = self.value_text(key, kind, value, unit)
        if kind == "choice" and key not in COLOR_KEYS and choices and len(choices) <= 3 and room and \
                sum(text_width(self.value_text(key, kind, c, unit)) + 2 for c in choices) <= room:
            out = []
            for c in choices:
                shown = self.value_text(key, kind, c, unit)
                if c == value:
                    out.append((f" {shown} " if focus else shown, self.attr("claude", "bold") | rev if focus
                                else self.attr(None, "bold") | self.c.A_UNDERLINE))
                else:
                    out.append((f" {shown} " if focus else shown, dim))
                out.append(("  " if not focus else "", 0))
            return out[:-1]
        if focus:
            return [(f" {text} ", self.attr("claude", "bold") | rev)]
        if key in COLOR_KEYS and key != "bg" and value == "auto":
            return [("auto  ", 0), ("green", self.attr("green")), (" → ", dim), ("red", self.attr("red"))]
        if key == "bg" and value not in (None, "default"):
            return [(f" {text} ", self.attr(None, "", value))]
        if key in COLOR_KEYS:
            return [(text, self.attr(value) if value not in (None, "default") else dim)]
        if key == "style":
            return [(text, self.attr(None, value))]
        if key in ("warn_at", "crit_at") and value:
            return [(text, self.attr("yellow" if key == "warn_at" else "red"))]
        placeholder = (kind in ("text", "combo") and not value) or (key in ("hide", "show_from", "warn_at", "crit_at")
                                                                    and not value) or (kind == "bool" and not value) \
            or (key == "wrap" and value in (None, "none"))
        return [(text, dim if placeholder else 0)]

    def put_option(self, y, x, lw, maxx, label, segs, focus=False):
        """An option's row: its label in a column lw wide, then its value up to maxx. The value's x."""
        if focus:
            self.put(y, x - 2, "❯", self.attr("claude", "bold"))
        self.put(y, x, clip(label, max(0, min(lw - 1, maxx - x))), self.attr(None, "bold") if focus else
                 self.attr(None, "dim"))
        vx = x + lw + 1
        xx = vx - 1 if focus else vx  # a focused value is drawn as " value ": its text stays in the column
        for text, a in segs:
            if xx >= maxx:
                break
            xx += self.put(y, xx, clip(text, maxx - xx), a)
        return vx

    def draw_quick_options(self, item, top, bottom, split):
        """The element's main options in two columns, then the keys to change them, in rows [top, bottom)."""
        mod = MODULES[item["type"]]
        fields = item_fields(item)
        defaults = {**COMMON_DEFAULTS, **mod["defaults"]}
        unit = METRICS.get(item["type"], (None, ""))[1]

        def cell(key):
            label, kind, choices = fields[key]
            return short_label(key), self.value_segs(key, kind, item.get(key, defaults.get(key)), unit)

        margins = (_("Margins", "Marges"), [(f"{item.get('pad_left', 0)} · {item.get('pad_right', 0)}", 0)])
        left = [cell("color"), cell("bg"), cell("style"), cell("label"), margins]
        right = [cell(k) for k in mod["opts"]]
        tail = [cell("when"), cell("hide")]
        if len(right) + 2 > len(left):  # many own options: the visibility goes under the margins
            left += tail
        else:
            right += tail
        x2 = 4 + min(36, (split - 4) // 2 + 4)
        rows = max(len(left), len(right))
        if rows + 2 > bottom - top:  # short of room: no blank row after the description, then before the keys
            top -= 1
        gap = 1 if rows + 2 <= bottom - top else 0
        room = bottom - top - 1 - gap
        if room < 1:
            return
        if rows > room:  # what does not fit: ⏎ shows it
            more = sum(max(0, len(col) - (room - 1)) for col in (left, right))
            left, right = left[:room - 1], right[:room - 1]
            rows = room
            self.put(top + room - 1, 4, self.keys_text(_(f"… {more} more: ⏎", f"… {more} de plus : ⏎")),
                     self.attr(None, "dim"))
        for col, x, maxx in ((left, 4, x2 - 2), (right, x2, split - 1)):
            lw = min(max([text_width(label) for label, _s in col] + [8]) + 2, 18)
            for r, (label, segs) in enumerate(col):
                self.put_option(top + r, x, lw, maxx, label, segs)
        y = top + rows + gap
        x = 4
        for k, label in (("⏎", _("all options", "toutes les options")), ("c", _("color", "couleur")),
                         ("b", _("background", "fond"))):
            x += self.put(y, x, self.keys_text(k), self.attr("claude", "bold"))
            x += 1 + self.put(y, x + 1, label, self.attr(None, "dim")) + 4

    def render_ms(self, ctx):
        """How long rendering the layout takes, in ms: timed again when the layout or the data change."""
        key = (self.snapshot(), ctx.sample, ctx.raw)
        if self._render_ms[0] != key:
            # time.time(), not perf_counter(): at a frozen instant (tests, screenshots) the editor draws the same
            t0 = time.time()
            try:
                render_text(ctx.d, self.cfg, ctx.raw, ctx.sample)
            except Exception:
                pass
            self._render_ms = (key, (time.time() - t0) * 1000)
        return self._render_ms[1]

    def draw_outline(self, ctx, top, bottom, x0, w):
        """The right of the inspector: the selected line, zone by zone, and the layout in numbers."""
        dim = self.attr(None, "dim")
        li, zone, i = self.sel
        line = self.lines()[li]
        self.section(top, x0, w, _(f"Line {li + 1}", f"Ligne {li + 1}"))
        for r, z in enumerate(ZONES):
            y = top + 2 + r
            if y >= bottom:
                return
            self.put(y, x0 + 2, VALUE_LABELS[z], self.attr("claude", "bold") if z == zone else dim)
            x, maxx = x0 + 10, w - 1
            if not line[z]:
                self.put(y, x, "—", dim)
            names = [item_name(it) for it in line[z]]
            first = 0  # the selected element always shows: those before it go first when the zone is long
            while z == zone and first < i and text_width(" · ".join(names[first:i + 1])) + 2 > maxx - x:
                first += 1
            if first:
                x += self.put(y, x, "… ", dim)
            for j in range(first, len(names)):
                last = j == len(names) - 1
                if x + (3 if j > first else 0) + text_width(names[j]) > maxx - (0 if last else 2):
                    self.put(y, x, " …", dim)
                    break
                if j > first:
                    x += self.put(y, x, " · ", dim)
                x += self.put(y, x, names[j], self.attr(None, "bold") | self.c.A_UNDERLINE
                              if (z, j) == (zone, i) else 0)
        y = top + 6
        if y + 1 >= bottom:  # no room for the summary under its title
            return
        self.section(y, x0, w, _("Layout", "Disposition"))
        lines = self.lines()
        count = sum(len(ln[z]) for ln in lines for z in ZONES)
        cols = _(f"{self.layout_cols} cols", f"{self.layout_cols} col.")
        rows = [[(_(f"{len(lines)} lines · {count} elements · ", f"{len(lines)} lignes · {count} éléments · ") + cols,
                  dim)]]
        theme = self.cfg.get("theme") or "none"
        rows.append([(_("theme  ", "thème  "), dim),
                     (_("none (terminal colors)", "aucun (couleurs du terminal)") if theme == "none" else theme, 0)])
        ms = self.render_ms(ctx)
        rows.append([(_("render ", "rendu  "), dim),
                     ("< 1 ms" if ms < 1 else f"{ms:.0f} ms",
                      self.attr("green" if ms < 100 else "yellow" if ms < SLOW_RENDER * 1000 else "red"))])
        for r, segs in enumerate(rows):
            if y + 1 + r >= bottom:
                return
            x = x0 + 2
            for text, a in segs:
                x += self.put(y + 1 + r, x, clip(text, max(0, w - 1 - x)), a)

    def option_columns(self, groups, n):
        """The groups in order in n columns of about the same height: [[group index]]."""
        sizes = [1 + len(keys) for _t, keys in groups]
        target = (sum(sizes) + len(sizes) - 1) / n
        cols, height = [[]], -1
        for g, size in enumerate(sizes):
            if cols[-1] and height + 1 + size / 2 > target and len(cols) < n:
                cols.append([])
                height = -1
            cols[-1].append(g)
            height += 1 + size
        return cols

    def draw_options(self, top, bottom):
        """The element's options in place of the inspector, rows [top, bottom): the groups in columns (fewer on a
        narrow screen, scrolling when they do not fit), then the colors to pick from and what the focused option
        does. The message line says the focused value."""
        h, w = self.scr.getmaxyx()
        st = self.editing
        if st.get("settings"):
            return self.draw_settings(top, bottom)
        item, groups, fields = st["item"], st["groups"], st["fields"]
        dim = self.attr(None, "dim")
        unit = METRICS.get(item["type"], (None, ""))[1]
        self.opt_hits = []
        n = 3 if w >= 100 else 2 if w >= 66 else 1
        colw = (w - 2) // n
        cols = self.option_columns(groups, n)
        while len(cols) > 1 and not cols[-1]:
            cols.pop()
        # each column as rows: (group title, None) or (None, index of the option); a blank row between groups
        index, start = {}, 0
        for g, (_t, keys) in enumerate(groups):
            index[g] = start
            start += len(keys)
        layout = []
        for col in cols:
            rows = []
            for g in col:
                if rows:
                    rows.append((None, None))
                rows.append((groups[g][0], None))
                rows += [(None, index[g] + j) for j in range(len(groups[g][1]))]
            layout.append(rows)
        need = max(len(rows) for rows in layout)
        room = bottom - top - 1
        foot = 5  # a blank row, then the colors and the help, 4 rows; without room for it, the message line helps
        if room >= need + foot:
            area = need
        else:
            area, foot = room, 0
        # scroll so the focused option (and its group's title when it is the first) shows
        sel = st["sel"]
        frow = next(r for rows in layout for r, (_t, o) in enumerate(rows) if o == sel)
        first = frow > 0 and next(rows for rows in layout if (None, sel) in rows)[frow - 1][0] is not None
        off = st["off"]
        if frow - first < off:
            off = frow - first
        if frow >= off + area:
            off = frow - area + 1
        st["off"] = off = max(0, min(off, need - area))
        extra = _("· options · changes show above as you type", "· options · les changements s'affichent au-dessus")
        if need > area:
            extra += f"  {off + 1}-{min(need, off + area)}/{need}"
        self.section(top, 0, w, item_name(item), extra)
        for c, rows in enumerate(layout):
            x = 4 + c * colw
            maxx = min(w - 1, x + colw - 2)
            labels = [short_label(st["keys"][o]) for _t, o in rows if o is not None]
            lw = min(max([text_width(t) for t in labels] + [8]) + 2, max(8, (colw - 4) // 2 + 3))
            for r, (title, o) in enumerate(rows[off:off + area]):
                y = top + 1 + r
                if title is not None:
                    self.put(y, x, clip(title, maxx - x), self.attr("claude", "bold"))
                if o is None:
                    continue
                key = st["keys"][o]
                label, kind, choices = fields[key]
                value = item.get(key, st["defaults"].get(key))
                segs = self.value_segs(key, kind, value, unit, choices, focus=o == sel, room=maxx - x - lw - 1)
                vx = self.put_option(y, x, lw, maxx, short_label(key), segs, focus=o == sel)
                self.opt_hits.append((y, x - 2, maxx, o, vx))
        key = st["keys"][sel]
        label, kind, choices = fields[key]
        value = item.get(key, st["defaults"].get(key))
        help_text = self.keys_text(option_help(item, key))
        problem = ""
        if key == "when" and value:
            try:
                parse_when(value)
            except ValueError as e:
                problem = "✗ " + str(e)
        if foot:
            y = top + 1 + area + 1
            hx = 4
            if w >= 90:  # the colors on the left, the help on the right
                hx = 4 + min(50, w // 2 - 4)
                self.draw_swatches(y, 4, key, value)
            self.put(y, hx, clip(short_label(key), w - hx - 1), self.attr("claude", "bold"))
            lines = wrap_words(help_text, max(10, w - hx - 2))
            if problem:
                lines = lines[:1] + [problem]
            for r, text in enumerate(lines[:3]):
                self.put(y + 1 + r, hx, clip(text, w - hx - 1), self.attr("red") if text == problem else dim)
        if not self.msg:
            shown = self.value_text(key, kind, value, unit)
            where = _("the canvas shows it with the sample", "le canevas le montre avec l'exemple") if self.data()[2] \
                else _("the canvas shows it with your last session", "le canevas le montre avec ta dernière session")
            note = problem or _(f"{short_label(key)}: ", f"{short_label(key)} : ") + (f"{shown} · {where}" if foot
                                                                                        else help_text)
            self.put(h - 3, 1, fit(note, w - 2), self.attr("red") if problem else dim)

    def draw_swatches(self, y, x, key, value):
        """The colors to pick from, the focused color option's current one marked."""
        dim = self.attr(None, "dim")
        self.put(y, x, _("Color choices", "Couleurs"), dim)
        for j, name in enumerate(SWATCHES):
            yy, xx = y + 1 + j // 4, x + (j % 4) * 12
            self.put(yy, xx, "■", self.attr(name if name != "default" else None))
            on = key in COLOR_KEYS and value == name
            self.put(yy, xx + 2, name, self.attr("claude", "bold") | self.c.A_REVERSE if on else dim)
        more = len(COLOR_NAMES) - len(SWATCHES) - 1
        self.put(y + 3, x, _(f"auto  #hex  … {more} more with ←→", f"auto  #hex  … {more} de plus avec ←→"), dim)

    def change_field(self, k, target, key, field, defaults):
        """One option of `target` changed by a key: ←→ step it, ⏎ types it (toggles a yes/no, steps a list).
        A value back at its default leaves the target. The options and the settings share it."""
        label, kind, choices = field
        current = target.get(key, defaults.get(key))
        step = -1 if k == self.c.KEY_LEFT else 1

        def set_value(v):
            if v == defaults.get(key):
                target.pop(key, None)
            else:
                target[key] = v

        if kind == "bool":
            set_value(not current)
        elif kind == "choice" and key in COLOR_KEYS and self.is_enter(k):
            v = self.prompt(_("Color: a name or #rrggbb", "Couleur : un nom ou #rrvvbb"),
                            current if isinstance(current, str) else "")
            v = (v or "").strip().lower()
            if v and not v.startswith("#") and HEX.match("#" + v):
                v = "#" + v
            if is_color(v) and not (key == "bg" and v == "auto"):
                set_value(v)
            elif v:
                self.msg = "✗ " + _(f"not a color: {v}", f"pas une couleur : {v}")
        elif kind == "choice":
            i = choices.index(current) if current in choices else 0
            set_value(choices[(i + step) % len(choices)])
        elif kind == "int":
            if self.is_enter(k):
                v = self.prompt(label, current)
                if v is not None and v.strip().isdigit():
                    set_value(int(v))
            else:
                set_value(max(0, int(current or 0) + step))
        elif kind == "num":
            if self.is_enter(k):
                v = self.prompt(label, fmt_num(current or 0))
                try:
                    n = float((v or "").strip().replace(",", "."))
                except ValueError:
                    n = None
                if n is not None and n >= 0:
                    set_value(int(n) if n == int(n) else n)
            else:
                set_value(max(0, int(float(current or 0)) + step))
        elif kind == "combo":
            if self.is_enter(k):
                v = self.prompt(label.split(" (")[0], current or "")
                if v is not None:
                    set_value(v)
            else:
                i = choices.index(current) if current in choices else -1
                set_value(choices[(i + step) % len(choices)])
        elif kind == "text" and (self.is_enter(k) or k == " "):
            v = self.prompt(label, current or "")
            if v is not None:
                set_value(v)

    def edit_item(self, item):
        """The element's options, in place of the inspector: the canvas above shows each change as it is made.
        ↑↓ pick an option, ←→ change it, ⏎ types it, r resets it, tab goes to the next group, esc back."""
        groups = option_groups(item)
        self.editing = {"item": item, "groups": groups, "keys": [k for _t, keys in groups for k in keys],
                        "fields": item_fields(item), "defaults": {**COMMON_DEFAULTS, **MODULES[item["type"]]["defaults"]},
                        "sel": 0, "off": 0}
        try:
            with self.in_context("options"):
                self._edit_item()
        finally:
            self.editing, self.opt_hits, self.msg = None, [], ""

    def _edit_item(self):
        """The loop of the options in place, and of the settings (a view: the other views' keys go there)."""
        st = self.editing
        item, keys = st["item"], st["keys"]
        view = bool(st.get("settings"))
        label = st.get("label", short_label)
        starts = [sum(len(g[1]) for g in st["groups"][:n]) for n in range(len(st["groups"]))]
        c = self.c
        while True:
            self.draw()
            k = self.key()
            self.msg = ""
            if k == c.KEY_MOUSE:
                k = self.options_mouse() if self.mouse else None
            if k is None:
                continue
            if k == self.LEAVE:
                return
            k = {"h": c.KEY_LEFT, "l": c.KEY_RIGHT, "k": c.KEY_UP, "j": c.KEY_DOWN}.get(k, k)
            key = keys[st["sel"]]
            if k in ("\x1b", "q"):
                return
            if view and k != "\t" and k != self.btab() and self.view_switch(k):  # tab is the next group here
                return
            if k == "?":
                self.show_keys()
            elif k == "w" and view:  # Settings: what's new (About)
                self.whats_new()
            elif k == c.KEY_UP:
                st["sel"] = (st["sel"] - 1) % len(keys)
            elif k == c.KEY_DOWN:
                st["sel"] = (st["sel"] + 1) % len(keys)
            elif k in (c.KEY_HOME, c.KEY_END):  # the first option, the last
                st["sel"] = 0 if k == c.KEY_HOME else len(keys) - 1
            elif k == "\t" or k == self.btab():  # the first option of the next (previous) group
                g = max(n for n, s in enumerate(starts) if s <= st["sel"])
                st["sel"] = starts[(g + (1 if k == "\t" else -1)) % len(starts)]
            elif k == "r":
                item.pop(key, None)
                self.msg = _(f"{label(key)}: back to its default", f"{label(key)} : retour au défaut")
            elif k in (c.KEY_LEFT, c.KEY_RIGHT) or self.is_enter(k) or k == " ":
                self.change_field(k, item, key, st["fields"][key], st["defaults"])
                if key == "when" and item.get("when"):
                    try:
                        parse_when(item["when"])
                    except ValueError as e:
                        self.msg = "✗ " + str(e)

    def options_mouse(self):
        """A mouse event while the options are open, as a key: a click focuses an option (on its value, changes
        it), a double-click is ⏎, the wheel moves, a click on an action of Settings' About block presses its key;
        a click on the canvas or the header goes back to the line and is handled there."""
        x, y, kind = self.mouse
        if kind in ("up", "down"):
            return self.c.KEY_UP if kind == "up" else self.c.KEY_DOWN
        if kind == "release":
            return None
        if y < self.inspector[0]:
            if self.editing.get("settings"):  # a view: a click on another tab goes there, the canvas is to look at
                return self.tab_click(x, y, kind)
            self.pending = self.c.KEY_MOUSE  # self.mouse stays: the main loop gets this event
            return "\x1b"
        about = [key for hy, x0, x1, key in self.editing.get("about_hits", ()) if hy == y and x0 <= x < x1]
        if about:  # Settings: an action of the About block (w, what's new)
            return about[0]
        hit = [hh for hh in self.opt_hits if hh[0] == y and hh[1] <= x < hh[2]]
        if not hit:
            return None
        self.editing["sel"] = hit[0][3]
        if kind == "double":
            return "\n"
        return self.c.KEY_RIGHT if x >= hit[0][4] else None
