"""The Themes view: built-in themes, yours and the gallery's; new and delete."""

import json
import os

from ..gallery import GALLERY_THEMES, fetch_gallery, http_get
from ..helpers import clip, fit, text_width
from ..i18n import _
from ..style import COLORS, THEMES, _theme_cache, check_theme, custom_themes, read_theme, theme_path, xterm_hex
from ..themes import check_theme_name, create_theme, write_theme
from ..usage import fit_start, short_home
from .options import wrap_words


class ThemesMixin:
    # -- the themes view (t): the canvas shows the highlighted theme on your layout
    THEME_GROUPS = (("built-in", _("Built-in", "Fournis")), ("yours", _("Yours", "Les tiens")),
                    ("gallery", _("Gallery", "Galerie")))
    PALETTE = ("claude", "red", "green", "yellow", "blue", "magenta", "cyan", "gray")

    def theme_swatches(self, y, x, theme):
        """A row of the theme's main colors; returns its width."""
        start = x
        for color in ("claude", "red", "green", "yellow", "blue", "magenta", "cyan"):
            x += self.put(y, x, "██", self.attr(color, theme=theme))
        return x - start

    def themes(self):
        """The themes view (t): the built-in themes, yours and the gallery's, each with its colors; the canvas
        shows the highlighted one on your layout and a pane its palette. ⏎ applies it (one step to undo; a
        gallery theme is installed first), n makes a new theme of yours from it, d deletes one of yours, /
        searches, esc keeps yours."""
        own = self.own = self.cfg
        self.dialog = True
        try:
            with self.in_context("themes"):
                picked = self._themes(own)
        finally:
            self.cfg, self.dialog, self.previewing, self.layer, self.own = own, False, False, None, None
        if picked is None:
            return
        if picked == (own.get("theme") or "none"):
            self.msg = _(f"theme {picked}: already yours", f"thème {picked} : déjà le tien")
            return
        self.checkpoint()
        self.cfg["theme"] = picked
        self.msg = "✓ " + _(f"theme {picked} · s to save · u to undo", f"thème {picked} · s pour sauver · u pour annuler")

    def theme_entries(self, query=""):
        """The Themes view's rows, [{kind, name, group, desc, author}]: the built-in themes, yours, then the
        gallery's or a row that downloads it. With a query, the themes that match it (and that row)."""
        out = [dict(kind="built-in", name=n, group="built-in") for n in THEMES]
        out += [dict(kind="yours", name=n, group="yours") for n in custom_themes()]
        if isinstance(self.theme_gallery, list):
            out += [dict(kind="gallery", name=n, group="gallery", desc=d, author=a) for n, d, a in sorted(self.theme_gallery)]
        else:
            out.append(dict(kind="fetch", name="", group="gallery"))
        q = query.strip().lower()
        if q:
            groups = dict(self.THEME_GROUPS)
            out = [e for e in out if e["kind"] == "fetch" or q in " ".join(
                (e["name"], e.get("desc", ""), e.get("author", ""), groups[e["group"]])).lower()]
        return out

    def fetch_theme_gallery(self):
        """The gallery's list of themes, then each theme, for its colors."""
        self.msg = _("downloading the theme gallery…", "téléchargement de la galerie de thèmes…")
        self.draw()
        self.scr.refresh()
        try:
            got = fetch_gallery(timeout=8, url=GALLERY_THEMES, full=True)
            self.theme_gallery = [(e[0], e[1], e[2] if len(e) > 2 else "") for e in got]
            for name, _d, _a in self.theme_gallery:
                self.gallery_theme(name)
        except ValueError as e:
            self.theme_gallery = str(e)
        self.msg = ""

    def gallery_theme(self, name):
        """The JSON of a gallery theme (downloaded once), or None."""
        if name not in self.gallery_themes:
            try:
                data = json.loads(http_get(f"{GALLERY_THEMES}/{name}.json", limit=100_000, timeout=8))
                problems = check_theme(data)[1]
                self.gallery_themes[name] = "; ".join(problems) if problems else data
            except ValueError as e:
                self.gallery_themes[name] = str(e)
        got = self.gallery_themes[name]
        return got if isinstance(got, dict) else None

    def theme_entry_palette(self, entry):
        """(palette, error) of a row: what its theme gives each named color; ({}, None) for none."""
        kind = entry["kind"] if entry else None
        if kind == "built-in":
            return THEMES[entry["name"]], None
        if kind == "yours":
            palette, problems = read_theme(entry["name"])
            return (palette or None), (problems[0] if problems else None)
        if kind == "gallery":
            data = self.gallery_theme(entry["name"])
            return (check_theme(data)[0], None) if data else (None, self.gallery_themes.get(entry["name"]))
        return None, None

    def install_gallery_theme(self, name):
        """A gallery theme becomes one of yours; False if you said no or it cannot be."""
        data = self.gallery_theme(name)
        if data is None:
            self.gallery_themes.pop(name, None)  # ⏎ again tries again
            return False
        try:
            check_theme_name(name, force=True)
        except ValueError as e:
            self.msg = "✗ " + str(e)
            return False
        if name in custom_themes():
            try:
                with open(theme_path(name), encoding="utf-8") as f:
                    same = json.load(f) == {"base": data.get("base", "none"), "colors": data.get("colors", {})}
            except (OSError, ValueError):
                same = False
            if not same and not self.confirm(_(f"Replace your theme '{name}' with the gallery's?",
                                               f"Remplacer ton thème « {name} » par celui de la galerie ?")):
                return False
        write_theme(name, data.get("base", "none"), data.get("colors", {}))
        return True

    def new_theme(self, entry, palette, copy=False):
        """n in the Themes view: a theme of yours, from the highlighted one, as ccbar theme new NAME BASE does.
        copy: e on a theme that is not yours, which asks for a copy to edit. The row of the new theme, or None."""
        base = entry["name"]
        if copy:
            question = _(f"{base} is not yours: edit a copy of it, named:", f"{base} n'est pas à toi : modifier une copie, nommée :")
        else:
            question = _(f"A new theme of yours, from {base}, named:", f"Un nouveau thème à toi, depuis {base}, nommé :")
        name = self.prompt(question, f"my-{base}")
        if not name:
            return None
        try:
            check_theme_name(name, force=True)
        except ValueError as e:
            self.msg = "✗ " + str(e)
            return None
        if name in custom_themes() and not self.confirm(_(f"Replace your theme '{name}'?", f"Remplacer ton thème « {name} » ?")):
            return None
        create_theme(name, base, palette if entry["kind"] == "gallery" else None, force=True)
        self.msg = "✓ " + _(f"theme '{name}' made from {base} · e edits its colors · ⏎ applies it",
                            f"thème « {name} » fait depuis {base} · e modifie ses couleurs · ⏎ l'applique")
        return "yours", name

    def delete_theme(self, entry, current):
        if entry["kind"] != "yours":
            self.msg = _("d deletes your own themes only", "d ne supprime que tes propres thèmes")
            return
        name = entry["name"]
        if not self.confirm(_(f"Delete theme '{name}'?", f"Supprimer le thème « {name} » ?")):
            return
        try:
            os.remove(theme_path(name))
        except OSError as e:
            self.msg = "✗ " + str(e)
            return
        _theme_cache.pop(theme_path(name), None)
        self.msg = "✓ " + _(f"theme '{name}' deleted", f"thème « {name} » supprimé")
        if name == current:
            self.msg += _(" · your layout still names it: the terminal's colors until you pick another",
                          " · ta disposition le nomme encore : couleurs du terminal tant que tu n'en choisis pas un autre")

    def _themes(self, own):
        current = own.get("theme") or "none"
        st = self.tv = {"own": own, "query": "", "searching": False, "off": 0, "hits": [], "current": current}
        want = ("yours" if current in custom_themes() else "built-in", current)  # the row to highlight
        sel = 0
        self.layer = self.draw_themes
        while True:
            entries = self.theme_entries(st["query"])
            keys = [(e["kind"], e["name"]) for e in entries]
            if want in keys:
                sel = keys.index(want)
            sel = max(0, min(sel, len(entries) - 1))
            entry = entries[sel] if entries else None
            want = keys[sel] if entries else None
            kind, name = (entry["kind"], entry["name"]) if entry else (None, None)
            palette, error = self.theme_entry_palette(entry)
            # the canvas shows the theme (a gallery one by its colors: it is not installed), or yours
            shown = name if kind in ("built-in", "yours") else palette if kind == "gallery" and palette else None
            self.cfg, self.previewing = (dict(own, theme=shown) if shown is not None else own), True
            self.context = "themes-search" if st["searching"] else \
                {"gallery": "themes-gallery", "fetch": "themes-fetch", "yours": "themes-yours"}.get(kind, "themes")
            st.update(entries=entries, sel=sel, entry=entry, palette=palette, error=error)
            self.draw()
            k = self.key()
            self.msg = ""
            if k == self.c.KEY_MOUSE:
                k, row = self.view_mouse(st["hits"])
                if row is not None and row != sel:  # preview the clicked row first; a double-click then applies it
                    sel, want, self.pending = row, None, k
                    continue
                if k is None:
                    continue
                if k == self.LEAVE:
                    return None
            if st["searching"]:
                if k == "\t" or k == self.btab():
                    self.view_switch(k)
                    return None
                if k == "\x1b" or self.is_backspace(k) and not st["query"]:  # esc clears the search, then closes it
                    if st["query"]:
                        st["query"] = ""
                    else:
                        st["searching"] = False
                    continue
                if self.is_backspace(k) or k == "\x15":  # ctrl-u clears
                    st["query"] = "" if k == "\x15" else st["query"][:-1]
                    sel, want = 0, None
                    continue
                if isinstance(k, str) and k.isprintable():
                    st["query"] += k
                    sel, want = 0, None
                    continue
            elif k in ("\x1b", "q") or self.view_switch(k):
                return None
            if k == "?" and not st["searching"]:
                self.show_keys()
            elif k == "/":
                st["searching"] = True
            elif k in (self.c.KEY_UP, "k", self.c.KEY_DOWN, "j", self.c.KEY_PPAGE, self.c.KEY_NPAGE):
                step = max(1, self.inspector[1] - self.inspector[0] - 3) \
                    if k in (self.c.KEY_PPAGE, self.c.KEY_NPAGE) else 1
                sel += -step if k in (self.c.KEY_UP, "k", self.c.KEY_PPAGE) else step
                sel, want = max(0, sel), None
            elif k in (self.c.KEY_HOME, self.c.KEY_END):  # the first row, the last
                sel, want = (0 if k == self.c.KEY_HOME else len(entries) - 1), None
            elif not entry:
                continue
            elif self.is_enter(k):
                if kind == "fetch":
                    self.fetch_theme_gallery()
                elif kind == "gallery":
                    if self.install_gallery_theme(name):
                        return name
                elif palette is None:
                    self.msg = "✗ " + str(error or "")
                else:
                    return name
            elif k == "n":
                if kind == "fetch" or palette is None:
                    self.msg = _("n starts from a theme: highlight one first", "n part d'un thème : mets-en un en surbrillance")
                else:
                    want = self.new_theme(entry, palette) or want
            elif k == "e":
                want, leave = self.edit_theme(entry, palette, want)
                if leave:
                    return None
            elif k == "d":
                self.delete_theme(entry, current)
            elif k == "P":
                self.share_from_themes(entry)

    def draw_themes(self):
        """The Themes view over draw()'s screen: a banner over the canvas, then the list and, when the terminal is
        wide enough, the highlighted theme's palette."""
        h, w = self.scr.getmaxyx()
        top, bottom = self.inspector
        self.tv["hits"] = []
        self.put(2, 0, " " * w)
        x = self.GUTTER
        for text, a in self.theme_banner():
            x += self.put(2, x, fit(self.keys_text(text), max(0, w - 1 - x)), a)
        for y in range(top, bottom):
            self.put(y, 0, " " * w)
        split = w >= 76
        lw = min(50, max(42, (w - 2) // 2)) if split else w - 1  # room for a name, its colors and "current"
        self.draw_theme_list(top, bottom, lw, split)
        if split:
            self.draw_theme_details(top, bottom, lw + 2, w - 1)

    def theme_banner(self):
        """[(text, attr)] over the canvas: what it shows."""
        st, dim, bold = self.tv, self.attr(None, "dim"), self.attr("claude", "bold")
        e = st["entry"]
        if e is None:
            return [(_("No theme matches: this is your layout", "Aucun thème ne correspond : voici ta disposition"), dim)]
        if e["kind"] == "fetch":
            if isinstance(self.theme_gallery, str):
                return [("✗ " + _("gallery: ", "galerie : ") + self.theme_gallery, self.attr("red"))]
            return [(_("Your layout", "Ta disposition"), bold),
                    (_(" — ⏎ downloads the gallery: themes made by others",
                       " — ⏎ télécharge la galerie : des thèmes faits par d'autres"), dim)]
        if st["palette"] is None:
            return [("✗ " + str(st["error"] or ""), self.attr("red")), (_(" — this is your layout", " — voici ta disposition"), dim)]
        out = [(_("Previewing ", "Aperçu de "), dim), (e["name"], bold)]
        if e["kind"] != "gallery" and e["name"] == st["current"]:
            return out + [(_(", your current theme", ", ton thème actuel"), dim)]
        return out + [(_(" on your layout — nothing changes until you apply it",
                         " sur ta disposition — rien ne change tant que tu ne l'appliques pas"), dim)]

    def draw_theme_list(self, top, bottom, lw, split):
        st = self.tv
        entries, sel = st["entries"], st["sel"]
        dim = self.attr(None, "dim")
        extra = ("/ " + st["query"] + ("▏" if st["searching"] else "")) if st["searching"] or st["query"] else ""
        self.pane_title(top, 0, lw, _("Themes", "Thèmes"), extra, self.attr("claude", "bold"))
        groups = dict(self.THEME_GROUPS)
        rows, group = [], None  # ("title", label), ("entry", index), ("none", text)
        for i, e in enumerate(entries):
            if e["group"] != group:
                if group == "built-in" and e["group"] != "yours" and not st["query"]:  # none of yours yet: say how
                    rows += [("title", groups["yours"]), ("none", _("none yet: n makes one from a theme",
                                                                     "aucun : n en fait un depuis un thème"))]
                group = e["group"]
                rows.append(("title", groups[group]))
            rows.append(("entry", i))
        if not entries:
            rows.append(("none", _(f"nothing matches '{st['query']}'", f"rien ne correspond à « {st['query']} »")))
        visible = max(1, bottom - top - 1)
        r = rows.index(("entry", sel)) if entries else 0
        off = st["off"]
        if r - 1 < off:  # with its group's title when it is the first of the group
            off = r - 1 if r and rows[r - 1][0] == "title" else r
        if r >= off + visible:
            off = r - visible + 1
        off = st["off"] = max(0, min(off, len(rows) - visible))
        more = off + visible < len(rows)
        namew = min(16, max([11] + [text_width(e["name"]) for e in entries]))
        sx = 7 + namew  # the swatches
        for j, (what, val) in enumerate(rows[off:off + visible]):
            y = top + 1 + j
            room = lw - 2 if more and y == bottom - 1 else lw  # the ↓ on the last row
            if what == "title":
                self.put(y, 2, fit(val, room - 2), self.attr("claude", "bold"))
                continue
            if what == "none":
                self.put(y, 5, fit(val, room - 5), dim)
                continue
            e, on = entries[val], val == sel
            st["hits"].append((y, 0, lw, val))
            if on:
                self.put(y, 2, "❯", self.attr("claude", "bold"))
            if e["kind"] == "fetch":
                label, a = (_("↓ gallery: themes made by others", "↓ galerie : thèmes faits par d'autres"),
                            self.attr("claude")) if not isinstance(self.theme_gallery, str) else \
                    ("✗ " + _("gallery: ", "galerie : ") + self.theme_gallery, self.attr("red"))
                if on:
                    self.put(y, 4, " " + fit(label, room - 7) + " ", a | self.c.A_REVERSE)
                else:
                    self.put(y, 5, fit(label, room - 6), a)
                continue
            mine = e["kind"] != "gallery" and e["name"] == st["current"]
            a = self.attr(None, "bold" if mine else "")
            if on:
                self.put(y, 4, " " + fit(e["name"], min(namew, room - 7)).ljust(namew) + " ", a | self.c.A_REVERSE)
            else:
                self.put(y, 5, fit(e["name"], min(namew, room - 6)), a)
            palette = self.theme_entry_palette(e)[0] if e["kind"] == "gallery" else e["name"]
            x = sx
            if palette is not None and sx + 14 <= room:
                x += self.theme_swatches(y, sx, palette) + 2
            tag = self.theme_tag(e)
            if tag[0] and x < room - 1:
                self.put(y, x, fit(tag[0], room - 1 - x), tag[1])
        if more:
            self.put(bottom - 1, lw - 2, "↓", dim)

    def theme_tag(self, e):
        """(text, attr) after a theme's colors in the list."""
        st, dim = self.tv, self.attr(None, "dim")
        if e["kind"] == "gallery":
            got = self.gallery_themes.get(e["name"])
            if isinstance(got, str):
                return "✗ " + got, self.attr("red")
            return (_("also yours", "aussi à toi"), dim) if e["name"] in custom_themes() else ("", 0)
        if e["name"] == st["current"]:
            return _("current", "actuel"), self.attr("claude")
        if e["kind"] == "yours":
            problems = read_theme(e["name"])[1]
            return ("⚠ " + problems[0], self.attr("yellow")) if problems else ("", 0)
        return "", 0

    def draw_theme_details(self, top, bottom, x0, x1):
        """The highlighted theme: its palette, how many colors it names, what the keys do with it."""
        st = self.tv
        e, palette = st["entry"], st["palette"]
        dim, accent = self.attr(None, "dim"), self.attr("claude", "bold")
        width = x1 - x0 - 2
        rows = []  # (priority: the lowest go first when it does not fit, [(dx, text, attr, key)])

        def text(s, a=dim, prio=4, lines=2):
            parts = wrap_words(s, width)
            shown = parts if len(parts) <= lines else parts[:lines - 1] + [fit(" ".join(parts[lines - 1:]), width)]
            rows.extend((prio if i == 0 else 2, [(0, part, a, None)]) for i, part in enumerate(shown))

        def actions(*lines):
            """A row per key, or per list of keys: ⏎ apply it · / search · d delete."""
            rows.append((1, []))
            for pairs in lines:
                row, dx = [], 0
                for n, (key, label) in enumerate([pairs] if isinstance(pairs[0], str) else pairs):
                    if n:
                        row.append((dx, "·", dim, None))
                        dx += 2
                    row.append((dx, self.keys_text(key), accent, key))
                    dx += text_width(self.keys_text(key)) + 1
                    label = fit(label, max(0, width - dx))
                    row.append((dx, label, dim, key))
                    dx += text_width(label) + 1
                rows.append((5, row))

        if e is None:
            title, extra = _("No match", "Aucun résultat"), ""
            text(_(f"No theme has '{st['query']}' in its name.", f"Aucun thème n'a « {st['query']} » dans son nom."))
            actions((self.ESC, _("clear the search", "effacer la recherche")))
        elif e["kind"] == "fetch":
            title, extra = _("Gallery", "Galerie"), _("· themes made by others", "· thèmes faits par d'autres")
            rows.append((0, []))
            text(_("Themes that people made with ccbar and shared, from the ccbar repository on GitHub.",
                   "Des thèmes faits avec ccbar et partagés, depuis le dépôt de ccbar sur GitHub."), 0, 4, 3)
            if isinstance(self.theme_gallery, str):
                text("✗ " + self.theme_gallery, self.attr("red"))
            actions(("⏎", _("try again", "réessayer") if isinstance(self.theme_gallery, str)
                     else _("download the list", "télécharger la liste")))
        else:
            title = e["name"]
            extra = {"gallery": _("· from the gallery", "· de la galerie"), "built-in": _("· built-in", "· fourni"),
                     "yours": _("· yours", "· à toi")}[e["kind"]]
            if e.get("desc"):
                text(e["desc"], 0, 3, 1)
            if e.get("author"):
                text(_("by ", "par ") + e["author"], dim, 2, 1)
            if palette is None:
                text("✗ " + str(st["error"] or ""), self.attr("red"), 4)
            else:
                rows.append((0, []))
                rows.append((3, [(0, _("Palette", "Palette"), dim, None)]))
                theme = palette if e["kind"] == "gallery" else e["name"]
                colw = 27 if width >= 52 else max(14, width // 2)
                for i in range(4):
                    row = []
                    for j in (0, 1):
                        key = self.PALETTE[i + 4 * j]
                        hexa = (palette.get(key) or xterm_hex(COLORS[key])).lower()
                        dx = j * colw
                        row += [(dx, "■", self.attr(key, theme=theme), None), (dx + 2, key, 0, None)]
                        if colw >= 20:
                            row.append((dx + 11, hexa, dim, None))
                    rows.append((3, row))
                rows.append((0, []))
                if not palette:
                    colors = _("none: your terminal's own colors", "aucune : celles de ton terminal")
                else:
                    colors = _(f"{len(palette)} named colors; your elements keep theirs",
                               f"{len(palette)} couleurs nommées ; tes éléments gardent les leurs")
                rows.append((3, [(0, _("Colors", "Couleurs"), dim, None), (12, fit(colors, width - 12), 0, None)]))
                if e["kind"] == "yours":
                    rows.append((2, [(0, _("File", "Fichier"), dim, None),
                                     (12, fit_start(short_home(theme_path(e["name"])), width - 12), dim, None)]))
                    if st["error"]:
                        text("⚠ " + st["error"], self.attr("yellow"), 3, 1)
            if e["kind"] == "gallery":
                apply = ("⏎", _("install it, then apply it (one step to undo)", "l'installer, puis l'appliquer (un pas à annuler)"))
            elif e["name"] == st["current"]:
                apply = ("⏎", _("keep it (it is your theme)", "le garder (c'est ton thème)"))
            else:
                apply = ("⏎", _("apply it (one step to undo)", "l'appliquer (un pas à annuler)"))
            new = ("n", _("a new theme of yours, starting from this one", "un nouveau thème à toi, à partir de celui-ci"))
            search = ("/", _("search", "chercher"))
            if palette is None:
                if e["kind"] == "gallery":
                    actions(("⏎", _("try again", "réessayer")))
            elif e["kind"] == "yours":
                actions(apply, ("e", _("edit its colors", "modifier ses couleurs")), new,
                        ("P", _("share it to the gallery", "le proposer à la galerie")),
                        [search, ("d", _("delete it", "le supprimer"))])
            else:
                actions(apply, new, ("e", _("edit its colors in a copy of yours", "modifier ses couleurs dans une copie à toi")),
                        [search, ("d", _("delete (yours only)", "supprimer (les tiens seulement)"))])
        avail = max(0, bottom - top - 1)
        while len(rows) > avail:  # what does not fit goes, the least important first, from the bottom
            low = min(p for p, _parts in rows)
            del rows[max(i for i, (p, _parts) in enumerate(rows) if p == low)]
        self.pane_title(top, x0, x1, clip(title, max(1, width // 2)), extra)
        for i, (_prio, parts) in enumerate(rows):
            y = top + 1 + i
            for dx, s, a, key in parts:
                if dx >= width:
                    continue
                n = self.put(y, x0 + 2 + dx, clip(s, max(0, width - dx)), a)
                if key:
                    self.tv["hits"].append((y, x0 + 2 + dx, x0 + 2 + dx + n, key))
