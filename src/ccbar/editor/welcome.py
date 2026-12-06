"""The welcome screen of the first run: a layout, colors, install."""

from ..helpers import Ctx, clip, fit, text_width
from ..i18n import _
from ..presets import apply_layout, list_presets, read_preset
from ..render import layout_all, layout_rows
from ..settings import install
from ..share import without_commands
from ..style import THEMES, all_themes, seg


class WelcomeMixin:
    # -- the first launch
    WELCOME_STEPS = (("welcome-layout", _("Layout", "Disposition")), ("welcome-colors", _("Colors", "Couleurs")),
                     ("welcome-install", "Claude Code"))

    def welcome(self):
        """No config yet, three steps on one screen: a layout (built-in or from the gallery), colors, then show it
        in Claude Code or not, with the canvas showing the highlighted choice. ← goes back a step, keeping the
        choices; esc skips a step; q skips the rest. The config is written either way, so this shows once."""
        own = self.cfg
        picks = [None, None, None]  # (name, layout), a theme, install: None for a step skipped or not done yet
        step, layout_sel = 0, 0
        self.dialog = True
        try:
            while step < 3:
                cfg = apply_layout(own, picks[0][1], picks[0][0]) if picks[0] else own
                self.welcome_view = {"step": step, "done": self.welcome_done(own, cfg, picks)}
                with self.in_context(self.WELCOME_STEPS[step][0]):
                    if step == 0:
                        action, layout_sel, value = self.welcome_layout(own, layout_sel)
                    elif step == 1:
                        action, value = self.welcome_theme(cfg, picks[1])
                    else:
                        action, value = self.welcome_install(dict(cfg, theme=picks[1]) if picks[1] else cfg)
                if action == "quit":
                    break
                if isinstance(action, int):  # back to a step done
                    step = action
                    continue
                picks[step] = value if action == "choose" else None
                step += 1
        finally:
            self.dialog, self.previewing, self.welcoming, self.welcome_view = False, False, False, None
        cfg = apply_layout(own, picks[0][1], picks[0][0]) if picks[0] else own
        self.cfg = dict(cfg, theme=picks[1]) if picks[1] else cfg
        self.sel = [0, None, None]
        self.fix_sel()
        if picks[2]:
            install(self.cfg)
            self.saved = self.snapshot()
            self._installed = (None, False)
            done = _("installed: Claude Code shows it at its next refresh", "installé : Claude Code l'affiche à son prochain rafraîchissement")
        else:
            self.save()
            done = _("saved · i installs it in Claude Code", "sauvé · i l'installe dans Claude Code")
        self.msg = "✓ " + done + _(" · now change anything: ⏎ options, a add, ? all keys",
                                    " · change ce que tu veux : ⏎ options, a ajout, ? touches")

    @staticmethod
    def welcome_done(own, cfg, picks):
        """What the step bar shows for the steps done: the layout's name, the theme."""
        layout = picks[0][0] if picks[0] else own.get("preset") or _("default", "par défaut")
        return [layout, picks[1] or cfg.get("theme") or "none"]

    def welcome_list(self, rows, preview, sel, section, note, explain=()):
        """One step of the first launch: rows [(name, tag, theme)] (theme: draw its colors), the canvas showing
        preview(index), a config. Returns (action, index): "choose" (⏎), "skip" (esc), "quit" (q), or the number
        of the step to go back to (← or a click on a step done)."""
        step = self.welcome_view["step"]
        while True:
            sel = max(0, min(sel, len(rows) - 1))
            self.cfg, self.previewing = preview(sel), True
            self.welcome_view.update(rows=rows, sel=sel, section=section, note=note, explain=explain)
            self.draw()
            k = self.key()
            h, w = self.scr.getmaxyx()
            top, visible, off = self.welcome_view.get("list", (h, 1, 0))
            if k == self.c.KEY_MOUSE and self.mouse and self.mouse[1] == 2 and self.mouse[2] in ("click", "double"):
                back = [i for x0, x1, i in self.welcome_view.get("hits", ()) if x0 <= self.mouse[0] < x1]
                if back:
                    return back[0], sel
            k, clicked = self.mouse_in_list(k, sel, (0, 0, h, w), top, visible, off, len(rows))
            if clicked != sel:
                sel, self.pending = clicked, ("\n" if self.is_enter(k) else None)
                continue
            if k == "\x1b":
                return "skip", sel
            if k == "q":
                return "quit", sel
            if k in (self.c.KEY_LEFT, "h") and step > 0:
                return step - 1, sel
            if k in (self.c.KEY_UP, "k"):
                sel -= 1
            elif k in (self.c.KEY_DOWN, "j"):
                sel += 1
            elif self.is_enter(k):
                return "choose", sel

    def welcome_layout(self, own, sel):
        """(action, index, (name, layout)): a layout among the built-in presets and the gallery."""
        section = (_("Pick a layout", "Choisis une disposition"),
                   _("· the line above shows the one you are on", "· la ligne au-dessus montre celle où tu es"))
        note = [(_("Built-in layouts, or more from the gallery.",
                   "Celles fournies, ou d'autres de la galerie."), "dim"), ("", None),
                (_("Next", "Ensuite"), "head"), (_("Colors, then Claude Code.", "Les couleurs, puis Claude Code."), "dim"),
                (_("Everything can be changed in the editor.", "Tout se change ensuite dans l'éditeur."), "dim")]
        while True:
            entries = [(n, k) for n, k in list_presets() if k == "built-in"] + self.gallery_entries()
            layouts = {}

            def preview(i):
                name, kind = entries[i]
                if kind == "gallery":
                    layout = self.gallery_layout(name)
                    layout = without_commands(layout) if layout else None
                elif kind == "built-in":
                    layout = read_preset(name)
                else:
                    return own
                layouts[i] = layout
                return apply_layout(own, layout) if layout else own

            rows = []
            for name, kind in entries:
                if kind == "gallery-fetch":
                    rows.append((_("↓ more in the gallery…", "↓ plus dans la galerie…") if self.gallery is None
                                 else "✗ " + _("gallery: ", "galerie : ") + str(self.gallery), "", None))
                elif kind == "gallery":
                    got = self.gallery_layouts.get(name)
                    rows.append((name, "✗ " + got if isinstance(got, str) else _("gallery · ", "galerie · ")
                                 + dict(self.gallery).get(name, ""), None))
                else:
                    rows.append((name, _("built-in", "fourni"), None))
            action, sel = self.welcome_list(rows, preview, sel, section, note)
            if action != "choose":
                return action, sel, None
            name, kind = entries[sel]
            if kind == "gallery-fetch":
                self.cfg = own
                self.fetch_gallery()
                continue
            if kind == "gallery":
                original = self.gallery_layout(name)
                if original is None or not self.take_from_gallery(name, original):
                    self.gallery_layouts.pop(name, None)
                    continue
                return action, sel, (name, read_preset(name))
            if layouts.get(sel):
                return action, sel, (name, layouts[sel])

    def welcome_theme(self, cfg, picked):
        """(action, theme): colors for the layout, starting on the theme picked before, else the layout's."""
        themes = all_themes()
        start = picked or cfg.get("theme")
        rows = [(t, _("your terminal's own colors", "les couleurs du terminal") if t == "none" else
                 "" if t in THEMES else _("yours", "le tien"), t) for t in themes]
        section = (_("Pick colors", "Choisis les couleurs"),
                   _("· the line above follows the one you are on", "· la ligne au-dessus suit celle où tu es"))
        note = [(_("Only the status line changes color:", "Seule la status line change de couleur :"), "dim"),
                (_("your terminal and Claude Code keep theirs.", "le terminal et Claude Code gardent les leurs."), "dim"),
                ("", None), (_("Next", "Ensuite"), "head"),
                (_("Show it in Claude Code now, or later with i.", "L'afficher maintenant, ou plus tard avec i."),
                 "dim"),
                (_("Everything can be changed in the editor.", "Tout se change ensuite dans l'éditeur."), "dim")]
        action, sel = self.welcome_list(rows, lambda i: dict(cfg, theme=themes[i]), themes.index(start)
                                        if start in themes else 0, section, note)
        return action, themes[sel]

    def welcome_install(self, cfg):
        """(action, whether to install): show it in Claude Code now, or not."""
        rows = [(_("Show it in Claude Code now", "L'afficher maintenant"), "ccbar install", None),
                (_("Not now", "Pas maintenant"), _("i installs it later", "i l'installe plus tard"), None)]
        section = (_("Show it in Claude Code", "L'afficher dans Claude Code"),
                   _("· at its next refresh", "· à son prochain rafraîchissement"))
        explain = (_("Install sets the statusLine in ~/.claude/settings.json.",
                     "Install règle le statusLine de ~/.claude/settings.json."),
                   _("The one you had is kept: ccbar uninstall puts it back.",
                     "L'ancien est gardé : ccbar uninstall le remet."))
        note = [(_("Next", "Ensuite"), "head"),
                (_("The editor: ⏎ options, a add, ? all keys.", "L'éditeur : ⏎ options, a ajout, ? touches."), "dim"),
                (_("Everything can be changed there.", "Tout s'y change."), "dim")]
        action, sel = self.welcome_list(rows, lambda i: cfg, 0, section, note, explain)
        return action, sel == 0

    def draw_welcome(self):
        """The first launch's screen: a title, the step bar, the canvas, then the step's list under a section
        header, with a note on the right when there is room."""
        import textwrap
        s, v = self.scr, self.welcome_view
        s.erase()
        h, w = s.getmaxyx()
        if h < 16 or w < 60:
            self.put(0, 0, _("Terminal too small for ccbar (min 60×16)", "Terminal trop petit pour ccbar (min 60×16)"))
            s.refresh()
            return
        dim = self.attr(None, "dim")
        x = 1 + self.put(0, 1, "✻ ccbar", self.attr("claude", "bold"))
        self.put(0, x + 3, fit(_("Welcome — three steps, then the editor", "Bienvenue — trois étapes, puis l'éditeur"),
                               max(0, w - x - 4)), dim)
        self.put(1, 0, "─" * w, dim)
        self.draw_steps(2, w, v["step"], v["done"])

        # the canvas: the highlighted choice, as Claude Code shows it
        G = self.GUTTER
        cw = self.canvas_w = w - 2 * G
        d, raw, sample = self.data()
        ctx = Ctx(d, self.cfg, raw, sample)
        try:
            caps = layout_all(ctx, self.cfg, cw)[1]
        except Exception:
            caps = None
        canvas = []
        for li in self.lines():
            try:
                laid = layout_rows(ctx, self.cfg, li, cw, placeholders=False, shrink=True, caps=caps)
            except Exception as e:
                laid = [([{"x": 0, "segs": [seg(f"error: {e}", "red")]}], False)]
            canvas += [placed for placed, cut in laid if placed or cut]
        rows, sel = v["rows"], v["sel"]
        top = 4 if h >= 26 else 3
        need = len(rows) + (len(v["explain"]) + 1 if v["explain"] else 0)  # the list's rows, then the explanation
        room = max(1, h - 3 - top - 3 - min(need, 6, max(3, h - 3 - top - 3 - 7)))  # the canvas' rows
        shown = canvas if len(canvas) <= room else canvas[:room - 1]
        for i, placed in enumerate(shown):
            for p in placed:
                self.put_segs(top + i, G + p["x"], p["segs"], 0, G + cw)
        if len(shown) < len(canvas):
            self.put(top + len(shown), G, _(f"… {len(canvas) - len(shown)} more rows",
                                             f"… {len(canvas) - len(shown)} rangées de plus"), dim)
        y = top + min(room, max(7, len(canvas)))  # the list stays in place as the canvas changes, mostly

        # the step's list, under its section header
        y += 1
        title, extra = v["section"]
        x = self.put(y, 0, "── ", dim)
        x += self.put(y, x, title, self.attr(None, "bold"))
        x += 1 + self.put(y, x + 1, fit(extra, max(0, w - x - 3)), dim)
        self.put(y, x + 1, "─" * max(0, w - x - 1), dim)
        top = y + 2
        note_x = max(62, w - 46)
        note_w = w - note_x - 1
        if note_w < 30:
            note_x, note_w = w, 0
        left = note_x - 2
        visible = max(1, h - 3 - top)
        off = max(0, sel - visible + 1)
        v["list"] = (top, visible, off)
        name_w = min(30, max([11] + [text_width(n) for n, tag, theme in rows if tag or theme]))
        for i, (name, tag, theme) in enumerate(rows[off:off + visible]):
            y, on = top + i, off + i == sel
            if on:
                self.put(y, 2, "❯", self.attr("claude", "bold"))
            field = " " + clip(name, name_w) + " " * max(0, name_w - text_width(name)) if tag or theme else " " + name
            x = 4 + self.put(y, 4, clip(field, max(0, left - 4)),
                             self.attr("claude", "bold") | self.c.A_REVERSE if on else self.attr(None))
            x = max(x, 4 + name_w + 1) + 2
            if theme and x + 14 <= left:
                x += self.theme_swatches(y, x, theme) + 2
            if tag:
                self.put(y, x, fit(tag, max(0, left - x)), dim)
        y = top + min(len(rows), visible) + 1
        if v["explain"]:
            for text in [part for paragraph in v["explain"]
                         for part in textwrap.wrap(self.keys_text(paragraph), max(20, left - 5))]:
                if y >= h - 3:
                    break
                self.put(y, 5, text, dim)
                y += 1
        y = top
        for text, style in v["note"] if note_w else ():
            for part in textwrap.wrap(self.keys_text(text), note_w) or [""]:
                if y >= h - 3:
                    break
                self.put(y, note_x, part, self.attr("claude", "bold") if style == "head" else dim)
                y += 1
        self.draw_footer(h, w)
        s.refresh()

    def draw_steps(self, y, w, step, done):
        """The step bar: the steps done in green with what was picked, the current one highlighted, the next dim.
        Remembers where the steps done are, for a click to go back to one."""
        for short in (16 if w >= 100 else 8, 0):  # what was picked, when there is room for it (French is longer)
            parts = []
            for i, (_context, name) in enumerate(self.WELCOME_STEPS):
                if i < step:
                    parts.append((i, [("✓ " + name, self.attr("green"))] + (
                        [(" " + fit(str(done[i]), short), self.attr(None, "dim"))] if short else [])))
                elif i == step:
                    parts.append((i, [(f" {i + 1} {name} ", self.attr("claude", "bold") | self.c.A_REVERSE)]))
                else:
                    parts.append((i, [(f"{i + 1} {name}", self.attr(None, "dim"))]))
            total = sum(text_width(t) for _i, p in parts for t, _a in p)
            if 5 + total + 6 * (len(parts) - 1) <= w - 1:
                break
        gap = max(2, min(12, (w - 6 - total) // 2 - 4))
        x, hits = 5, []
        for i, p in parts:
            x0 = x
            for text, a in p:
                x += self.put(y, x, text, a)
            if i < step:
                hits.append((x0, x, i))
            if i < len(parts) - 1:
                self.put(y, x + 2, "─" * gap, self.attr(None, "dim"))
                x += gap + 4
        self.welcome_view["hits"] = hits
