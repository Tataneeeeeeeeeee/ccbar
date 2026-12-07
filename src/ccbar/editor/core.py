"""The editor's state, undo, drawing helpers, the layout screen and its keys."""

import copy
import json
import os
import time

from ..commands import load_last_columns
from ..config import COMMON_DEFAULTS, DEFAULT_CONFIG, OPTS, load_config, make_line, pruned, write_json
from ..elements import MODULES
from ..helpers import Ctx, clip, segs_width, text_width
from ..i18n import _
from ..paths import CONF_PATH, LAST_INPUT
from ..presets import item_name, preset_status
from ..render import layout_all, layout_rows, load_last_input, no_color, output_width, sample_data
from ..settings import install, sync_if_installed
from ..style import (BG_NAMES, COLOR_FALLBACK, COLOR_NAMES, ZONES, ascii_mode, ascii_text, resolve_color, rgb_to_256,
    rgb_to_8, seg)


class CoreMixin:
    GUTTER = 5

    def __init__(self, scr, path=None, welcome=False, news=None):
        from .editor import editable_config  # here, not at the top: editor.py builds Editor from this mixin
        import curses
        self.welcoming = welcome  # the first launch: pick a layout and a theme before the editor
        self.welcome_view = None  # during the first launch: what its screen shows (draw_welcome)
        self.news = news or []  # the versions you have not seen the news of, shown as the editor opens (whats_new)
        self.c = curses
        self.scr = scr
        self.path = path  # a layout file (e.g. a project's .ccbar.json) instead of your config
        self.cfg = editable_config(path) if path else load_config()
        if not self.cfg["lines"]:
            self.cfg["lines"].append(make_line())
        self.saved = self.snapshot()
        self.sel = [0, None, None]  # [line, zone, index]
        self.fix_sel()
        self.history = []
        self.future = []  # what u undid, for U, as long as nothing changed since
        self.redo_from = None
        self.drag = None  # the element under the mouse button, while it is held
        self.canvas_w = 0
        self.moving = False
        self.clean = False
        self.real = os.path.exists(LAST_INPUT)
        self.msg = ""
        self.pairs = {}
        self.rowpos = []
        self.sel_row = 0
        self.ctop = 0
        self.overlay_top = 2
        self.dialog = False  # a dialog covers the selection panel
        self.adding = False  # the add dialog is open: the canvas shows a caret, not the selection
        self.previewing = False  # the canvas shows a preset, not the layout being edited
        self.own = None  # while a view previews another layout or theme (previewing): yours, for the header
        self.te = None  # while the Themes view edits a theme's colors (e): their state
        self.sh = None  # while the share dialog is open (P in Presets and Themes): its state
        self.preview_width = None  # None: the editor's width; else render like Claude Code at that width
        self._preset_cache = (None, (None, False))
        self.mouse = None  # (x, y, kind) of the last mouse event
        self.pending = None  # a key to hand out before reading the terminal
        self.hits = []  # canvas areas as drawn: (y, x0, x1, (line, zone, index))
        self.view = "layout"  # the view on screen (VIEWS), its tab highlighted
        self.next_view = None  # set by view_switch(): the view to open when the current one returns
        self.context = "normal"  # which keys the footer shows (FOOTER)
        self.tabs = []  # the header's tabs as drawn: (x0, x1, view name)
        self.inspector = (0, 0)  # rows [top, bottom) between the canvas and the footer, all columns
        self.layer = None  # what a view draws over the screen at the end of draw(), so prompts keep it
        self.page = None  # a view drawn instead of the canvas and the inspector (usage): page(h, w)
        self.settings_focus = None  # the setting the Settings view opens on (g in Usage: the budgets)
        self.editing = None  # the options in place (edit_item): the element, its groups, the focused option
        self.opt_hits = []  # the options as drawn: (y, x0, x1, index, x of the value)
        self.layout_cols = 0  # the canvas's width, as its label says
        self._render_ms = (None, 0.0)  # (what was rendered, how long it took)
        self._installed = (None, False)  # (settings.json's stat, whether ccbar is its statusLine)
        self.tip = int(time.time() // 86400) % len(self.TIPS)  # one tip a day
        if os.environ.get("CCBAR_MOUSE", "1") != "0":
            try:  # the wheel down is BUTTON5_PRESSED (0x200000 in ncurses 6; older Pythons lack the name)
                curses.mousemask(curses.BUTTON1_CLICKED | curses.BUTTON1_DOUBLE_CLICKED | curses.BUTTON1_PRESSED
                                 | curses.BUTTON1_RELEASED | curses.BUTTON4_PRESSED
                                 | getattr(curses, "BUTTON5_PRESSED", 0x200000))
                curses.mouseinterval(250)
            except curses.error:
                pass
        self.gallery = None  # None: not downloaded yet; [(name, description)]; or an error message
        self.gallery_layouts = {}  # name -> layout or error message
        self.gallery_authors = {}  # name -> who made it
        self.theme_gallery = None  # the same for the themes: None, [(name, description, author)] or an error
        self.gallery_themes = {}  # name -> the theme's JSON (a dict) or an error message
        curses.curs_set(0)
        if curses.has_colors():
            curses.start_color()
            curses.use_default_colors()
        scr.keypad(True)

    # -- state
    def lines(self):
        return self.cfg["lines"]

    def snapshot(self, cfg=None):
        return json.dumps(pruned(self.cfg if cfg is None else cfg), sort_keys=True)

    def dirty(self, cfg=None):
        return self.snapshot(cfg) != self.saved

    def yours(self):
        """Your layout: the one being edited, also while a view previews another one on the canvas."""
        return self.own if self.previewing and self.own is not None else self.cfg

    def checkpoint(self):
        self.history.append((copy.deepcopy(self.cfg), list(self.sel)))
        del self.history[:-100]

    def undo(self):
        now = self.snapshot()
        while self.history and json.dumps(pruned(self.history[-1][0]), sort_keys=True) == now:
            self.history.pop()  # a step that changed nothing (options opened and closed)
        if not self.history:
            self.msg = _("nothing to undo", "rien à annuler")
            return
        self.future.append((copy.deepcopy(self.cfg), list(self.sel)))
        self.cfg, self.sel = self.history.pop()
        self.redo_from = self.snapshot()
        self.fix_sel()
        self.msg = "↶ " + _("undone · U to redo", "annulé · U pour rétablir")

    def redo(self):
        if not self.future or self.snapshot() != self.redo_from:  # changed since: what was undone is gone
            self.future = []
            self.msg = _("nothing to redo", "rien à rétablir")
            return
        self.history.append((copy.deepcopy(self.cfg), list(self.sel)))
        self.cfg, self.sel = self.future.pop()
        self.redo_from = self.snapshot()
        self.fix_sel()
        self.msg = "↷ " + _("redone", "rétabli")

    def preset_status(self, cfg=None):
        cfg = self.cfg if cfg is None else cfg
        key = (self.snapshot(cfg), cfg.get("preset"))
        if self._preset_cache[0] != key:
            self._preset_cache = (key, preset_status(cfg))
        return self._preset_cache[1]

    def flat(self, li):
        line = self.lines()[li]
        return [(z, i) for z in ZONES for i in range(len(line[z]))]

    def fix_sel(self):
        if not self.lines():
            self.lines().append(make_line())
        li, zone, i = self.sel
        li = max(0, min(li, len(self.lines()) - 1))
        line = self.lines()[li]
        if zone not in ZONES or not line[zone] or i is None:
            items = self.flat(li)
            zone, i = items[0] if items else (None, None)
        else:
            i = max(0, min(i, len(line[zone]) - 1))
        self.sel = [li, zone, i]

    def sel_item(self):
        li, zone, i = self.sel
        return self.lines()[li][zone][i] if zone else None

    def data(self):
        if self.real:
            d, raw = load_last_input()
            if d is not None:
                return d, raw, False
        d = sample_data()
        return d, json.dumps(d), True

    # -- drawing
    def attr(self, color=None, style="", bg=None, theme=None):
        """A curses attribute: a color (and background) of the config's theme, or of `theme`."""
        c = self.c
        if theme is None and isinstance(getattr(self, "cfg", None), dict):
            theme = self.cfg.get("theme")

        def index(name):
            n = resolve_color(name, theme)
            if isinstance(n, tuple):
                return rgb_to_256(n) if c.COLORS >= 256 else rgb_to_8(n)
            if not isinstance(n, int):
                return -1
            return COLOR_FALLBACK.get(n, 7) if n >= c.COLORS else n

        a = 0
        key = (index(color), index(bg))
        if no_color():  # a background shows as reverse video, as in the status line
            key, a = (-1, -1), (c.A_REVERSE if key[1] != -1 else 0)
        if key != (-1, -1) and c.has_colors():
            if key not in self.pairs and len(self.pairs) + 1 < c.COLOR_PAIRS:
                c.init_pair(len(self.pairs) + 1, *key)
                self.pairs[key] = len(self.pairs) + 1
            if key in self.pairs:
                a |= c.color_pair(self.pairs[key])
        if style == "dim":
            a |= c.A_DIM
        elif style == "bold":
            a |= c.A_BOLD
        return a

    def put(self, y, x, s, a=0):
        """Everything the editor draws goes through here: in ASCII mode, each character gets its stand-in, as
        wide as it, so nothing moves."""
        h, w = self.scr.getmaxyx()
        if y < 0 or y >= h or x >= w or x < 0:
            return 0
        if not s.isascii() and ascii_mode(self.cfg):
            s = ascii_text(s)
        s = clip(s, w - x - (1 if y == h - 1 else 0))
        try:
            self.scr.addstr(y, x, s, a)
        except self.c.error:
            pass
        return text_width(s)

    def keys_text(self, s):
        """A text naming keys, as the editor shows it: in ASCII mode ⏎ is "Enter", since its one-character stand-in
        "<" reads as half of "<>" (←→). Wider than ⏎: measure the text after this."""
        return s.replace("⏎", "Enter") if "⏎" in s and ascii_mode(self.cfg) else s

    def put_segs(self, y, x, segs, extra=0, maxx=None):
        for text, color, style, _link, bg in segs:
            if maxx is not None:
                text = clip(text, max(0, maxx - x))
            x += self.put(y, x, text, self.attr(color, style, bg) | extra)
        return x

    def box(self, y, x, h, w, title):
        b = self.attr("claude")
        for i in range(h):
            self.put(y + i, x, " " * w)
        self.put(y, x, "╭" + "─" * (w - 2) + "╮", b)
        for i in range(1, h - 1):
            self.put(y + i, x, "│", b)
            self.put(y + i, x + w - 1, "│", b)
        self.put(y + h - 1, x, "╰" + "─" * (w - 2) + "╯", b)
        self.put(y, x + 2, f" {title} ", self.attr("claude", "bold"))

    def overlay_geom(self, want_h, want_w=80):
        """Place dialogs under the canvas so the live preview stays visible."""
        h, w = self.scr.getmaxyx()
        bw = min(want_w, w - 4)
        by = self.overlay_top
        if h - 3 - by < min(want_h, 8):
            by = 2
        bh = max(5, min(want_h, h - 3 - by))
        return by, (w - bw) // 2, bh, bw

    WIDTHS = (40, 60, 80, 100, 120)

    def width_steps(self):
        """None (editor width), Claude Code's last width when known, then fixed widths."""
        steps = [None]
        cols = load_last_columns()
        if cols:
            steps.append(("claude", output_width(self.cfg, cols)))
        return steps + [("fixed", w) for w in self.WIDTHS]

    def cycle_width(self):
        steps = self.width_steps()
        i = steps.index(self.preview_width) if self.preview_width in steps else 0
        self.preview_width = steps[(i + 1) % len(steps)]
        if self.preview_width is None:
            self.msg = _("preview at the editor's width", "aperçu à la largeur de l'éditeur")
        else:
            self.msg = _("preview at", "aperçu à") + " " + self.width_label() + " · " + _(
                "elements are shrunk and hidden as in Claude Code", "éléments réduits et masqués comme dans Claude Code")

    def width_label(self):
        kind, w = self.preview_width
        cols = _(f"{w} columns", f"{w} colonnes")
        return _(f"Claude Code's width ({cols})", f"la largeur de Claude Code ({cols})") if kind == "claude" else cols

    def hidden_at_width(self, ctx, width):
        """[(line index, element name)] shown at full width but hidden at `width`."""
        out = []
        caps = layout_all(ctx, self.cfg, width)[1]
        for li, line in enumerate(self.lines()):
            def refs(w, shrink):
                return {p["ref"] for placed, _cut in layout_rows(ctx, self.cfg, line, w, shrink=shrink,
                                                                 caps=caps if shrink else None)
                        for p in placed if p["ref"]}
            gone = refs(1000, False) - refs(width, True)
            out += [(li, item_name(line[z][i])) for z, i in sorted(gone, key=lambda r: (ZONES.index(r[0]), r[1]))]
        return out

    def draw(self):
        if self.welcome_view and "rows" in self.welcome_view:
            return self.draw_welcome()
        s = self.scr
        s.erase()
        h, w = s.getmaxyx()
        if h < 16 or w < 60:
            self.put(0, 0, _("Terminal too small for ccbar (min 60×16)", "Terminal trop petit pour ccbar (min 60×16)"))
            s.refresh()
            return
        G = self.GUTTER
        cw = w - G - 2
        self.canvas_w = cw
        dim = self.attr(None, "dim")
        d, raw, sample = self.data()
        ctx = Ctx(d, self.cfg, raw, sample)
        self.draw_header(w, sample)
        if self.page:  # a view of its own: no canvas, no inspector
            self.hits = []
            self.page(h, w)
            self.draw_footer(h, w)
            if self.layer:
                self.layer()
            s.refresh()
            return

        # zone ruler: the selection's zone in the accent color
        active = self.sel[1] if not (self.clean or self.previewing) else None
        for zone, x, label in (("left", G, "◂ " + _("left", "gauche")), ("center", G + cw // 2 - 3, _("center", "centre")),
                               ("right", G + cw - 8, _("right", "droite") + " ▸")):
            self.put(2, x, label, self.attr("claude", "bold") if zone == active else dim)

        # canvas: one row per piece of line (line breaks split lines)
        li_sel, sel_ref = self.sel[0], (self.sel[1], self.sel[2])
        # at a preview width the canvas renders as Claude Code would: no placeholders, shrinking and hiding
        faithful = self.clean or bool(self.preview_width)
        lw = self.preview_width[1] if self.preview_width else cw
        rows = []  # (li, k, placed)
        try:
            caps = layout_all(ctx, self.cfg, lw)[1] if faithful else None
        except Exception:
            caps = None
        for li, line in enumerate(self.lines()):
            try:
                laid = layout_rows(ctx, self.cfg, line, lw, placeholders=not faithful, shrink=faithful, caps=caps)
            except Exception as e:
                laid = [([{"x": 0, "segs": [seg(f"error: {e}", "red")], "ref": None, "ph": False}], False)]
            for k, (placed, cut) in enumerate(laid):
                if placed or (cut if faithful else k == 0):
                    rows.append((li, k, placed))
        self.rowpos = [(li, [(p["ref"], p["x"] + segs_width(p["segs"]) // 2) for p in placed if p["ref"]])
                       for li, _k, placed in rows]
        self.sel_row = next((r for r, (li, refs) in enumerate(self.rowpos)
                             if li == li_sel and any(ref == sel_ref for ref, _x in refs)),
                            next((r for r, (li, _refs) in enumerate(self.rowpos) if li == li_sel), 0))
        max_rows = max(3, h - 3 - 9)
        if self.sel_row < self.ctop:
            self.ctop = self.sel_row
        if self.sel_row >= self.ctop + max_rows:
            self.ctop = self.sel_row - max_rows + 1
        self.ctop = max(0, min(self.ctop, max(0, len(rows) - max_rows)))
        y = 3
        self.hits = []
        edge = min(lw, cw)
        for r in range(self.ctop, min(len(rows), self.ctop + max_rows)):
            li, k, placed = rows[r]
            self.hits.append((y, 0, G, (li, None, None)))
            self.hits += [(y, G + p["x"], G + p["x"] + segs_width(p["segs"]), (li, *p["ref"]))
                          for p in placed if p["ref"]]
            on_line = li == li_sel and not self.clean and not self.previewing
            if k == 0:
                self.put(y, 0, f"{li + 1:>3}", self.attr("claude", "bold") if on_line else dim)
            else:
                self.put(y, 2, "↳", self.attr("claude") if on_line else dim)
            if r == self.sel_row and not self.clean and not self.previewing:
                self.put(y, 3, "▸", self.attr("claude", "bold"))
            if not placed and not self.clean:
                self.put(y, G, _("(empty line · a to add an element)", "(ligne vide · a pour y ajouter un élément)"), dim)
            for p in placed:
                selected = on_line and p["ref"] == sel_ref and not self.adding  # adding: a caret instead
                extra = self.c.A_REVERSE if selected else 0
                if selected and no_color():  # an element with a background is in reverse video already
                    extra |= self.c.A_UNDERLINE
                if selected and self.moving:
                    extra |= self.c.A_BOLD
                self.put_segs(y, G + p["x"], p["segs"], extra, G + edge)
            self.put(y, G + edge + 1, "┊" if lw <= cw else "›", dim)
            y += 1

        # under the canvas: the rows not shown, and its width against its right edge
        label = _(f"{lw} cols", f"{lw} col.")
        self.put(y, G + edge - text_width(label), label, dim)
        if len(rows) > max_rows:
            self.put(y, G, clip(_(f"… {len(rows)} rows (↑↓ to scroll)", f"… {len(rows)} rangées (↑↓ pour défiler)"),
                                max(0, edge - text_width(label) - 2)), dim)
        y += 1

        hidden = self.hidden_at_width(ctx, lw) if self.preview_width else []
        if self.preview_width:
            note = _(f"at {lw} columns, hidden: ", f"à {lw} colonnes, masqués : ") + (
                ", ".join(f"{name} ({_('line', 'ligne')} {li + 1})" for li, name in hidden) if hidden
                else _("nothing", "rien"))
            if lw > cw:
                note += _(" · wider than the editor: the end is cut here", " · plus large que l'éditeur : la fin est coupée ici")
            self.put(y, G, clip(note, w - G - 1), self.attr("claude"))
            y += 1

        self.overlay_top = y
        self.inspector = (y, h - 3)
        self.layout_cols = lw
        self.draw_inspector(ctx, y, h - 3)
        self.draw_footer(h, w)
        if self.layer:  # a view drawn over this screen (presets)
            self.layer()
        s.refresh()

    # -- actions
    def nav(self, d):
        li, zone, i = self.sel
        if d in ("L", "R"):
            items = self.flat(li)
            if not items:
                return
            pos = items.index((zone, i)) if (zone, i) in items else 0
            pos = max(0, min(len(items) - 1, pos + (-1 if d == "L" else 1)))
            self.sel = [li, *items[pos]]
            return
        r = self.sel_row
        t = r + (-1 if d == "U" else 1)
        if not 0 <= t < len(self.rowpos):
            return
        cx = next((x for ref, x in self.rowpos[r][1] if ref == (zone, i)), 0)
        target_li, candidates = self.rowpos[t]
        if candidates:
            ref = min(candidates, key=lambda c: abs(c[1] - cx))[0]
            self.sel = [target_li, *ref]
        else:
            self.sel = [target_li, None, None]

    def move(self, d):
        li, zone, i = self.sel
        if zone is None:
            return
        self.checkpoint()
        lines = self.lines()
        line = lines[li]
        if d == "L":
            if i > 0:
                line[zone][i - 1], line[zone][i] = line[zone][i], line[zone][i - 1]
                self.sel = [li, zone, i - 1]
            elif zone != "left":
                prev = ZONES[ZONES.index(zone) - 1]
                line[prev].append(line[zone].pop(i))
                self.sel = [li, prev, len(line[prev]) - 1]
        elif d == "R":
            if i < len(line[zone]) - 1:
                line[zone][i + 1], line[zone][i] = line[zone][i], line[zone][i + 1]
                self.sel = [li, zone, i + 1]
            elif zone != "right":
                nxt = ZONES[ZONES.index(zone) + 1]
                line[nxt].insert(0, line[zone].pop(i))
                self.sel = [li, nxt, 0]
        else:
            t = li + (-1 if d == "U" else 1)
            item = line[zone].pop(i)
            if t < 0:
                lines.insert(0, make_line())
                t = 0
            elif t >= len(lines):
                lines.append(make_line())
            dest = lines[t][zone]
            j = min(i, len(dest))
            dest.insert(j, item)
            self.sel = [t, zone, j]

    def add(self):
        t = self.pick_module()
        if not t:
            return
        self.checkpoint()
        li, zone, i = self.insertion()
        self.lines()[li][zone].insert(i, {"type": t})
        self.sel = [li, zone, i]
        self.msg = MODULES[t]["name"] + _(" added · ⇧+arrows to place it · ⏎ for its options",
                                          " ajouté · ⇧+flèches pour le placer · ⏎ pour ses options")

    def duplicate(self):
        item = self.sel_item()
        if not item:
            return
        self.checkpoint()
        li, zone, i = self.sel
        self.lines()[li][zone].insert(i + 1, copy.deepcopy(item))
        self.sel = [li, zone, i + 1]
        self.msg = _("duplicated · pick which parts each copy shows (⏎) and place them anywhere",
                     "dupliqué · règle les morceaux affichés de chaque copie (⏎) et place-les où tu veux")

    def delete(self):
        li, zone, i = self.sel
        if zone is None:
            return self.delete_line()
        self.checkpoint()
        line = self.lines()[li]
        line[zone].pop(i)
        if i < len(line[zone]):
            self.sel = [li, zone, i]
        elif i > 0:
            self.sel = [li, zone, i - 1]
        else:
            items = self.flat(li)
            self.sel = [li, *(items[-1] if items else (None, None))]

    def delete_line(self):
        li = self.sel[0]
        n = len(self.flat(li))
        if n and not self.confirm(_(f"Delete line {li + 1} and its {n} elements?",
                                    f"Supprimer la ligne {li + 1} et ses {n} éléments ?")):
            return
        self.checkpoint()
        self.lines().pop(li)
        self.sel = [min(li, len(self.lines()) - 1), None, None]
        self.fix_sel()

    def cycle(self, key, names):
        item = self.sel_item()
        if not item:
            return
        self.checkpoint()
        defaults = {**COMMON_DEFAULTS, **MODULES.get(item["type"], {"defaults": {}})["defaults"]}
        current = item.get(key, defaults[key])
        nxt = names[(names.index(current) + 1) % len(names)] if current in names else names[0]
        if nxt == defaults[key]:
            item.pop(key, None)
        else:
            item[key] = nxt
        self.msg = f"{OPTS[key][0].lower()}: {nxt}"

    def save(self):
        from .editor import write_layout_file  # here, not at the top: editor.py builds Editor from this mixin
        if self.path:
            write_layout_file(self.path, self.cfg)
            self.saved = self.snapshot()
            self.msg = "✓ " + _("saved to", "sauvegardé dans") + f" {self.path}"
            return
        write_json(CONF_PATH, pruned(self.cfg))
        self.saved = self.snapshot()
        sync_if_installed(self.cfg)
        self.msg = "✓ " + _("saved to", "sauvegardé dans") + f" {CONF_PATH}"

    def handle(self, k):
        c = self.c
        self.msg = ""
        arrows = {c.KEY_LEFT: "L", c.KEY_RIGHT: "R", c.KEY_UP: "U", c.KEY_DOWN: "D",
                  "h": "L", "l": "R", "k": "U", "j": "D"}
        shifted = {c.KEY_SLEFT: "L", c.KEY_SRIGHT: "R", c.KEY_SR: "U", c.KEY_SF: "D",
                   "H": "L", "L": "R", "K": "U", "J": "D"}
        if k == c.KEY_MOUSE:
            return True if self.moving or self.previewing or not self.mouse else self.on_mouse()
        if self.moving:
            if k in arrows or k in shifted:
                self.move(arrows.get(k) or shifted.get(k))
            elif k in ("m", "\x1b") or self.is_enter(k):
                self.moving = False
                self.fix_sel()
            return True
        if k in shifted:
            self.move(shifted[k])
        elif k in arrows:
            self.nav(arrows[k])
        elif k == "m":
            self.moving = bool(self.sel_item())
        elif k == "a":
            self.add()
        elif k == "y":
            self.duplicate()
        elif k in ("d", "x", c.KEY_DC):
            self.delete()
        elif k == "D":
            self.delete_line()
        elif k == "n":
            self.checkpoint()
            li = self.sel[0] + 1
            self.lines().insert(li, make_line())
            self.sel = [li, None, None]
        elif self.is_enter(k) or k == "e":
            item = self.sel_item()
            if item and item.get("type") in MODULES:
                self.checkpoint()
                self.edit_item(item)
            elif not item:
                self.add()
        elif k == "c":
            self.cycle("color", COLOR_NAMES)
        elif k == "b":
            self.cycle("bg", BG_NAMES)
        elif k == "u":
            self.undo()
        elif k == "U":
            self.redo()
        elif k in self.VIEW_KEYS:  # t o $ g
            self.open_view(self.VIEW_KEYS[k])
        elif k == "\t" or k == self.btab():
            self.open_view(self.next_view_name(1 if k == "\t" else -1))
        elif k == "?":
            self.show_keys()
        elif k == "v":
            self.clean = not self.clean
        elif k == "w":
            self.cycle_width()
        elif k == "p":
            self.real = not self.real
            if self.real and not os.path.exists(LAST_INPUT):
                self.real = False
                self.msg = _("no real data yet: install (i), then send a message in Claude Code",
                             "pas encore de données réelles : installe (i) puis envoie un message dans Claude Code")
        elif k == "s":
            self.save()
        elif k == "S":
            self.save_as()
        elif k == "i":
            install(self.cfg)
            self.saved = self.snapshot()
            self._installed = (None, False)
            self.msg = "✓ " + _("installed in settings.json · shows up at Claude Code's next refresh",
                                "installé dans settings.json · visible au prochain rafraîchissement de Claude Code")
        elif k == "R" and self.confirm(_("Reset to the default layout?", "Revenir à la configuration par défaut ?")):
            self.checkpoint()
            previous = self.cfg.get("previous_statusline")
            self.cfg = copy.deepcopy(DEFAULT_CONFIG)
            if previous:
                self.cfg["previous_statusline"] = previous
            self.sel = [0, None, None]
            self.fix_sel()
        elif k in ("q", "\x1b"):
            if not self.dirty():
                return False
            self.msg = _("Unsaved changes: save them before quitting?",
                         "Modifications non sauvées : les sauver avant de quitter ?")
            with self.in_context("quit"):
                self.draw()
                k2 = self.key()
            self.msg = ""
            if k2 == "s":
                self.save()
                return False
            if k2 == "q":
                return False
        return True

    def run(self):
        if self.welcoming:
            self.welcome()
        elif self.news:
            self.whats_new(self.news, launch=True)
        while True:
            self.draw()
            k = self.key()
            if k is not None and not self.handle(k):
                return
