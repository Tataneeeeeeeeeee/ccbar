"""The theme editor: a theme's colors, edited live on your layout."""

import json

from ..helpers import clip, fit, text_width
from ..i18n import _
from ..render import no_color
from ..style import HEX, THEMEABLE, THEMES, color_label, theme_path
from ..themes import base_color, norm_hex, shift_lightness, write_theme
from ..usage import short_home
from .options import wrap_words


class ThemeEditorMixin:
    # -- the color editor (e in the Themes view): one of your themes color by color, in place under the canvas
    THEME_COLOR_GROUPS = (
        (_("Base"), ["black", "white", "gray", "darkgray"]),
        (_("Colors"), ["red", "green", "yellow", "blue", "magenta", "cyan"]),
        (_("Accents"), ["claude", "orange", "gold", "lime", "teal", "sky", "navy", "purple", "pink"]),
    )
    THEME_COLOR_COLUMNS = {3: [[0], [1], [2]], 2: [[0, 1], [2]], 1: [[0, 1, 2]]}  # groups per column
    LIGHTNESS_STEP = 0.04

    def edit_theme(self, entry, palette, want):
        """e in the Themes view: the colors of one of your themes (of a theme that is not yours: a copy of yours
        first, as n makes it). (the row to highlight then, whether a click on a tab leaves the view)."""
        kind = entry["kind"] if entry else None
        if kind == "fetch" or palette is None and kind != "yours":
            self.msg = _("e edits a theme: highlight one first")
            return want, False
        if kind != "yours":
            made = self.new_theme(entry, palette, copy=True)
            if not made:
                return want, False
            want = made
            self.msg = "✓ " + _("{made}: a copy of {name}, yours to edit", made=made[1], name=entry["name"])
        name = want[1] if kind != "yours" else entry["name"]
        te = self.theme_editing(name)
        if te is None:
            return ("yours", name), False
        self.te, layer, self.layer = te, self.layer, self.draw_theme_editor
        with self.in_context("theme-edit"):
            leave = self._edit_theme()
        self.te, self.layer = None, layer  # (themes() puts the rest back when something goes wrong)
        return ("yours", name), leave

    def theme_editing(self, name):
        """The color editor's state for one of your themes; None (and a message) when its file cannot be read."""
        path = theme_path(name)
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError) as e:
            self.msg = "✗ " + _("cannot read {path}: {error}", path=short_home(path), error=e)
            return None
        data = data if isinstance(data, dict) else {}
        base = data.get("base", "none") if data.get("base", "none") in THEMES else "none"
        given = data.get("colors") if isinstance(data.get("colors"), dict) else {}
        colors = {c: norm_hex(given[c]) if isinstance(given.get(c), str) and HEX.match(given[c]) else base_color(base, c)
                  for c in THEMEABLE}
        return {"name": name, "base": base, "colors": colors, "saved": dict(colors), "hls": {}, "sel": 0, "off": 0,
                "keys": [c for _t, group in self.THEME_COLOR_GROUPS for c in group], "hits": []}

    def theme_overrides(self):
        """The colors of the theme being edited that differ from its base: what its file keeps."""
        te = self.te
        return {c: te["colors"][c] for c in THEMEABLE if te["colors"][c] != base_color(te["base"], c)}

    def theme_dirty(self):
        return self.te["colors"] != self.te["saved"]

    def save_theme_colors(self):
        """s in the color editor: the theme's file, its base and the colors that differ from it."""
        te = self.te
        name, own = te["name"], self.theme_overrides()
        try:
            write_theme(name, te["base"], own)
        except OSError as e:
            self.msg = "✗ " + str(e)
            return False
        te["saved"] = dict(te["colors"])
        self.msg = "✓ " + _("{name} saved · {n} of 19 colors its own", name=name, n=len(own))
        if name == (self.own.get("theme") or "none"):
            self.msg += _(" · your status line follows")
        else:
            self.msg += _(" · ⏎ in Themes applies it")
        return True

    def leave_theme_editor(self):
        """esc in the color editor: True to leave; with unsaved colors, it asks first (save, discard, keep editing)."""
        if not self.theme_dirty():
            return True
        self.msg = _("Unsaved colors: save them?")
        with self.in_context("theme-unsaved"):
            self.draw()
            k = self.key()
        self.msg = ""
        if k == "s":
            return self.save_theme_colors()
        if k == "d":
            self.msg = _("colors of {theme} left as they were", theme=self.te["name"])
            return True
        return False

    def _edit_theme(self):
        """The color editor's loop; True when a click on a tab leaves the view."""
        te, c = self.te, self.c
        own = self.own
        keys = te["keys"]
        starts = [sum(len(g[1]) for g in self.THEME_COLOR_GROUPS[:n]) for n in range(len(self.THEME_COLOR_GROUPS))]
        while True:
            # the canvas shows the theme as it is now: its base's shades, then its own
            self.cfg = dict(own, theme={**THEMES[te["base"]], **self.theme_overrides()})
            self.draw()
            k = self.key()
            self.msg = ""
            if k == c.KEY_MOUSE:
                k, row = self.view_mouse(te["hits"])
                if row is not None:
                    te["sel"] = row
                if k == self.LEAVE:
                    if self.leave_theme_editor():
                        return True
                    self.next_view = None
                    continue
                if k is None:
                    continue
            k = {"h": c.KEY_LEFT, "l": c.KEY_RIGHT, "k": c.KEY_UP, "j": c.KEY_DOWN}.get(k, k)
            name = keys[te["sel"]]
            if k in ("\x1b", "q"):
                if self.leave_theme_editor():
                    return False
            elif k == "?":
                self.show_keys()
            elif k in (c.KEY_UP, c.KEY_DOWN):
                te["sel"] = (te["sel"] + (1 if k == c.KEY_DOWN else -1)) % len(keys)
            elif k in (c.KEY_HOME, c.KEY_END):
                te["sel"] = 0 if k == c.KEY_HOME else len(keys) - 1
            elif k == "\t" or k == self.btab():  # the first color of the next (previous) group
                g = max(n for n, start in enumerate(starts) if start <= te["sel"])
                te["sel"] = starts[(g + (1 if k == "\t" else -1)) % len(starts)]
            elif k in (c.KEY_LEFT, c.KEY_RIGHT):
                now = te["colors"][name]
                last = te["hls"].get(name)
                step = self.LIGHTNESS_STEP * (1 if k == c.KEY_RIGHT else -1)
                new, hls = shift_lightness(now, step, last[1] if last and last[0] == now else None)
                if new == now:
                    self.msg = _("as light as it goes") if step > 0 else \
                        _("as dark as it goes")
                te["colors"][name], te["hls"][name] = new, (new, hls)
            elif self.is_enter(k):
                typed = self.prompt(_("{name}: a hex color, #rgb or #rrggbb", name=color_label(name)),
                                    te["colors"][name])
                if typed is not None and typed.strip():
                    value = norm_hex(typed)
                    if value:
                        te["colors"][name] = value
                    else:
                        self.msg = "✗ " + _("not a hex color: {typed} (#rgb or #rrggbb, e.g. #d97757)",
                                            typed=typed.strip())
            elif k == "r":
                color = te["colors"][name] = base_color(te["base"], name)
                self.msg = _("{name}: back to the terminal's {color}", name=color_label(name), color=color) \
                    if te["base"] == "none" else \
                    _("{name}: back to {base}'s {color}", name=color_label(name), base=te["base"], color=color)
            elif k == "s":
                self.save_theme_colors()

    def theme_editor_banner(self):
        """[(text, attr)] over the canvas while a theme is edited."""
        te, dim, bold = self.te, self.attr(None, "dim"), self.attr("claude", "bold")
        out = [(_("Editing "), dim), (te["name"], bold)]
        if te["name"] == (self.own.get("theme") or "none"):
            return out + [(_(", your current theme — s saves it, and your status line follows"), dim)]
        return out + [(_(" on your layout — s saves it, ⏎ in Themes applies it"), dim)]

    def color_swatch(self, y, x, name, theme, width=2):
        """A swatch of a color; with NO_COLOR, where it would not show, brackets."""
        if no_color():
            return self.put(y, x, "[" + " " * (width - 2) + "]")
        return self.put(y, x, "█" * width, self.attr(name, theme=theme))

    def draw_theme_editor(self):
        """The color editor over draw()'s screen: a banner over the canvas, then in the inspector's place the colors
        in groups (three columns, fewer on a narrow screen, scrolling when they do not fit) and, under them, the
        focused color and what the keys do with it."""
        h, w = self.scr.getmaxyx()
        top, bottom = self.inspector
        te = self.te
        theme = self.cfg.get("theme")
        dim, accent = self.attr(None, "dim"), self.attr("claude", "bold")
        self.put(2, 0, " " * w)
        x = self.GUTTER
        for text, a in self.theme_editor_banner():
            x += self.put(2, x, fit(self.keys_text(text), max(0, w - 1 - x)), a)
        for y in range(top, bottom):
            self.put(y, 0, " " * w)
        te["hits"] = []
        groups, keys, sel = self.THEME_COLOR_GROUPS, te["keys"], te["sel"]
        n = 3 if w >= 126 else 2 if w >= 80 else 1
        colw = (w - 2) // n
        starts = [sum(len(g[1]) for g in groups[:i]) for i in range(len(groups))]
        layout = []  # per column: ("title", text), ("color", index) or ("", None)
        for col in self.THEME_COLOR_COLUMNS[n]:
            rows = []
            for g in col:
                rows += [("", None)] if rows else []
                rows += [("title", groups[g][0])] + [("color", starts[g] + j) for j in range(len(groups[g][1]))]
            layout.append(rows)
        need = max(len(rows) for rows in layout)
        room = bottom - top - 1
        foot = min(4, room - need) if room - need >= 3 else 0  # a blank row, the focused color, its help
        area = need if foot else room
        frow, rows = next((r, rows) for rows in layout for r, row in enumerate(rows) if row == ("color", sel))
        first = frow > 0 and rows[frow - 1][0] == "title"
        off = te["off"]
        if frow - first < off:
            off = frow - first
        if frow >= off + area:
            off = frow - area + 1
        te["off"] = off = max(0, min(off, need - area))
        none = te["base"] == "none"  # its own texts: "from none" says what the terminal shows
        extra = _("· from none") if none else _("· from {base}", base=te["base"])
        if self.theme_dirty():
            extra += "  ● " + _("unsaved")
        if need > area:
            extra += f"  {off + 1}-{min(need, off + area)}/{need}"
        self.section(top, 0, w, _("Colors of {theme}", theme=te["name"]), extra)
        base_label = _("from none") if none else _("from {base}", base=te["base"])
        nw = max([8] + [text_width(color_label(c)) for c in keys])  # the names' column: 8, or the longest name
        for c, rows in enumerate(layout):
            x = 4 + c * colw
            maxx = min(w - 1, x + colw - 2)
            for r, (kind, val) in enumerate(rows[off:off + area]):
                y = top + 1 + r
                if kind == "title":
                    self.put(y, x, clip(val, maxx - x), accent)
                elif kind == "color":
                    name = keys[val]
                    value, on = te["colors"][name], val == sel
                    if on:
                        self.put(y, x - 2, "❯", accent)
                    self.color_swatch(y, x, name, theme)
                    self.put(y, x + 3, clip(color_label(name), max(0, maxx - x - 3)),
                             self.attr(None, "bold") if on else 0)
                    vx = x + 4 + nw  # the value, then where it comes from
                    if vx < maxx:
                        if on:
                            self.put(y, vx - 1, clip(f" {value} ", maxx - vx + 1), accent | self.c.A_REVERSE)
                        else:
                            self.put(y, vx, clip(value, maxx - vx), dim if value == base_color(te["base"], name) else 0)
                    if value == base_color(te["base"], name) and vx + 10 < maxx:
                        self.put(y, vx + 9, fit(base_label, maxx - vx - 9), dim)
                    te["hits"].append((y, x - 2, maxx, val))
        name = keys[sel]
        value, inherited = te["colors"][name], te["colors"][name] == base_color(te["base"], name)
        if te["base"] == "none" and inherited:
            help_text = _("From none: the terminal's own {name}, shown here with its usual shade. ←→ makes it darker "
                          "or lighter, ⏎ types a hex.", name=color_label(name))
        elif inherited:
            help_text = _("As in {base}. ←→ makes it darker or lighter keeping its hue, ⏎ types a hex.",
                          base=te["base"])
        else:
            help_text = _("Yours: the terminal has {color}, r goes back to it.", color=base_color("none", name)) \
                if te["base"] == "none" else _("Yours: {base} has {color}, r goes back to it.",
                                               base=te["base"], color=base_color(te["base"], name))
        help_text = self.keys_text(help_text)
        if foot:
            y = top + 1 + area + 1
            xx = 4 + self.color_swatch(y, 4, name, theme, 6) + 1
            xx += self.put(y, xx, clip(color_label(name), max(0, w - 2 - xx)), accent) + 1
            self.put(y, xx, clip(value, max(0, w - 2 - xx)))
            lines = wrap_words(help_text, max(10, w - 6))
            if len(lines) > foot - 2:
                lines = lines[:foot - 3] + [fit(" ".join(lines[foot - 3:]), w - 6)]
            for r, text in enumerate(lines):
                self.put(y + 1 + r, 4, clip(text, w - 5), dim)
        elif not self.msg:  # no room under the colors: the help goes on the message line
            self.put(h - 3, 0, " " * w)
            self.put(h - 3, 1, fit(f"{color_label(name)} {value} · " + help_text, w - 2), dim)
