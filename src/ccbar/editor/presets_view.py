"""The Presets view: built-in, saved and gallery presets; save as, search, load."""

import copy
import os
import time

from ..config import normalize_config
from ..doctor import ago
from ..gallery import fetch_gallery
from ..helpers import clip, fit, text_width
from ..i18n import _
from ..presets import (PRESET_DESCRIPTIONS, apply_layout, autosave, check_preset_name, delete_preset, item_name,
    layout_commands, list_presets, preset_path, preset_status, read_preset, saved_presets, write_preset)
from ..share import PresetExists, fetch_layout, store_download, without_commands
from ..style import ZONES
from .options import wrap_words


class PresetsMixin:
    def save_as(self):
        name, _modified = self.preset_status()
        name = self.prompt(_("Save the layout as preset:", "Sauver la disposition comme preset :"),
                           name if name and name in saved_presets() else "")
        if not name:
            return
        try:
            check_preset_name(name)
        except ValueError as e:
            self.msg = str(e)
            return
        if name in saved_presets() and name != self.cfg.get("preset") and \
                not self.confirm(_(f"Replace preset '{name}'?", f"Remplacer le preset « {name} » ?")):
            return
        write_preset(name, self.cfg)
        self.cfg["preset"] = name
        self.save()
        self.msg = "✓ " + _("preset saved:", "preset sauvé :") + f" {name}"

    # -- the presets view
    PRESET_GROUPS = (("yours", _("Yours", "Les tiens")), ("built-in", _("Built-in", "Fournis")),
                     ("gallery", _("Gallery", "Galerie")))
    NOT_ELEMENTS = ("sep", "spacer", "newline", "deco", "rule", "text")  # left out of a preset's elements
    LEAVE = "leave the view"  # a key that is no key: a click on another view's tab

    def presets(self):
        """The presets view (o): the canvas previews the highlighted preset with your session, the list is grouped
        (yours, built-in, the gallery), a pane tells what it is. ⏎ loads it (your layout goes to autosave; u
        undoes), s keeps it as one of yours, d deletes one of yours, / searches."""
        own = self.own = self.cfg
        self.dialog = True
        try:
            with self.in_context("presets"):
                choice = self._presets(own)
        finally:
            self.cfg, self.dialog, self.previewing, self.layer, self.own = own, False, False, None, None
        if choice:
            name, layout = choice
            autosave(self.cfg)
            self.checkpoint()
            self.cfg = apply_layout(self.cfg, layout, name)
            self.sel = [0, None, None]
            self.fix_sel()
            self.msg = "✓ " + _(f"preset '{name}' loaded · s to keep it · u to undo",
                                f"preset « {name} » chargé · s pour le garder · u pour annuler")

    def gallery_entries(self):
        if isinstance(self.gallery, list):
            return [(n, "gallery") for n, _d in self.gallery]
        return [("", "gallery-fetch")]

    def fetch_gallery(self):
        self.msg = _("downloading the gallery…", "téléchargement de la galerie…")
        self.draw()
        self.scr.refresh()
        try:
            got = fetch_gallery(timeout=8, full=True)
            self.gallery = [(e[0], e[1]) for e in got]
            self.gallery_authors = {e[0]: e[2] for e in got if len(e) > 2 and e[2]}
            self.msg = ""
        except ValueError as e:
            self.gallery = str(e)
            self.msg = ""

    def gallery_layout(self, name):
        """Layout of a gallery preset (downloaded once), or None."""
        if name not in self.gallery_layouts:
            try:
                self.gallery_layouts[name] = fetch_layout("gallery/" + name, timeout=8)[1]
            except ValueError as e:
                self.gallery_layouts[name] = str(e)
        got = self.gallery_layouts[name]
        return got if isinstance(got, dict) else None

    def take_from_gallery(self, name, layout):
        """Save a gallery preset as one of yours; False if you said no or it cannot be."""
        if layout_commands(layout):
            self.msg = "✗ " + _(f"'{name}' runs commands: ccbar load gallery/{name} shows them first",
                                f"« {name} » lance des commandes : ccbar load gallery/{name} les montre d'abord")
            return False
        try:
            store_download(name, layout)
        except PresetExists:
            if not self.confirm(_(f"Replace your preset '{name}' with the gallery's?",
                                  f"Remplacer ton preset « {name} » par celui de la galerie ?")):
                return False
            store_download(name, layout, force=True)
        return True

    def preset_entries(self, query=""):
        """The Presets view's rows, [{kind, name, group, desc, author}]: yours, a row that saves your layout, the
        built-in ones, then the gallery or a row that downloads it. With a query, the presets that match it (and
        the row that downloads the gallery, whose presets may match)."""
        listed = list_presets()
        out = [dict(kind="saved", name=n, group="yours") for n, k in listed if k == "saved"]
        out.append(dict(kind="save", name="", group="yours"))
        out += [dict(kind="built-in", name=n, group="built-in", desc=PRESET_DESCRIPTIONS.get(n, ""))
                for n, k in listed if k == "built-in"]
        if isinstance(self.gallery, list):
            out += [dict(kind="gallery", name=n, group="gallery", desc=d, author=self.gallery_authors.get(n, ""))
                    for n, d in sorted(self.gallery)]
        else:
            out.append(dict(kind="fetch", name="", group="gallery"))
        q = query.strip().lower()
        if q:
            groups = dict(self.PRESET_GROUPS)
            out = [e for e in out if e["kind"] == "fetch" or e["kind"] != "save" and q in " ".join(
                (e["name"], e.get("desc", ""), e.get("author", ""), groups[e["group"]])).lower()]
        return out

    def preset_preview(self, entry):
        """(layout shown, layout as it is, error) for a row: a gallery preset's commands are not run."""
        kind = entry["kind"] if entry else None
        if kind == "gallery":
            original = self.gallery_layout(entry["name"])
            if original is None:
                return None, None, self.gallery_layouts.get(entry["name"])
            return without_commands(original), original, None
        if kind in ("saved", "built-in"):
            try:
                layout = read_preset(entry["name"])
            except ValueError as e:
                return None, None, str(e)
            return layout, layout, None
        return None, None, None

    def _presets(self, own):
        current = preset_status(own)[0]
        listed = dict((n, k) for n, k in list_presets())
        st = self.pv = {"own": own, "query": "", "searching": False, "off": 0, "hits": []}
        want = (listed[current], current) if current in listed else ("save", "")  # the row to highlight
        sel = 0
        self.layer = self.draw_presets
        while True:
            entries = self.preset_entries(st["query"])
            keys = [(e["kind"], e["name"]) for e in entries]
            if want in keys:
                sel = keys.index(want)
            sel = max(0, min(sel, len(entries) - 1))
            entry = entries[sel] if entries else None
            want = keys[sel] if entries else None
            layout, original, error = self.preset_preview(entry)
            # the canvas shows the preset, or your layout, never with the selection marks
            self.cfg, self.previewing = (apply_layout(own, layout) if layout else own), True
            kind = entry["kind"] if entry else None
            name = entry["name"] if entry else None
            self.context = "presets-search" if st["searching"] else \
                {"gallery": "presets-gallery", "save": "presets-save", "fetch": "presets-fetch",
                 "saved": "presets-yours"}.get(kind, "presets")
            st.update(entries=entries, sel=sel, entry=entry, layout=layout, original=original, error=error,
                      status=preset_status(own))
            self.draw()
            k = self.key()
            self.msg = ""
            if k == self.c.KEY_MOUSE:
                k, row = self.presets_mouse()
                if row is not None and row != sel:  # preview the clicked row first; a double-click then loads it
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
                if k == "\x1b" or self.is_backspace(k) and not st["query"]:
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
                if kind == "save":
                    self.cfg = own
                    self.save_as()
                    want = ("saved", own.get("preset")) if own.get("preset") in saved_presets() else want
                elif kind == "fetch":
                    self.fetch_gallery()
                elif kind == "gallery":
                    if original is None:
                        self.gallery_layouts.pop(name, None)  # ⏎ again tries again
                    elif self.take_from_gallery(name, original):
                        return name, read_preset(name)
                elif layout is not None:
                    return name, layout
            elif k == "s" or k == "S":
                if k == "S" or kind == "save":
                    self.cfg = own
                    self.save_as()
                    want = ("saved", own.get("preset")) if own.get("preset") in saved_presets() else want
                else:
                    want = self.keep_preset(entry, layout, original) or want
            elif k == "P":
                self.share_from_presets(entry, own)
            elif k == "d":
                if kind != "saved":
                    self.msg = _("d deletes your own presets only", "d ne supprime que tes propres presets")
                elif self.confirm(_(f"Delete preset '{name}'?", f"Supprimer le preset « {name} » ?")):
                    try:
                        delete_preset(name)
                        self.msg = "✓ " + _(f"preset '{name}' deleted", f"preset « {name} » supprimé")
                    except ValueError as e:
                        self.msg = "✗ " + str(e)

    def keep_preset(self, entry, layout, original):
        """s in the Presets view: a gallery preset or a copy of a built-in one becomes one of yours. The row of the
        new preset, if it is listed apart."""
        kind, name = entry["kind"], entry["name"]
        if kind == "saved":
            self.msg = _(f"'{name}' is one of yours already", f"« {name} » est déjà à toi")
        elif kind == "gallery":
            if original is None:
                self.gallery_layouts.pop(name, None)
            elif self.take_from_gallery(name, original):
                self.msg = "✓ " + _(f"'{name}' is one of your presets now · ⏎ loads it",
                                    f"« {name} » fait partie de tes presets · ⏎ le charge")
        elif kind == "built-in" and layout is not None:
            new = self.prompt(_(f"Keep a copy of '{name}' as:", f"Garder une copie de « {name} » sous :"), f"my-{name}")
            if not new:
                return None
            try:
                check_preset_name(new)
            except ValueError as e:
                self.msg = str(e)
                return None
            if new in saved_presets() and not self.confirm(_(f"Replace preset '{new}'?", f"Remplacer le preset « {new} » ?")):
                return None
            write_preset(new, normalize_config(copy.deepcopy(layout)))
            self.msg = "✓ " + _(f"kept as your preset '{new}' · ⏎ loads it", f"gardé dans ton preset « {new} » · ⏎ le charge")
            return "saved", new
        return None

    def presets_mouse(self):
        """A mouse event in the Presets view (view_mouse): a double-click on a preset loads it."""
        return self.view_mouse(self.pv.get("hits", []))

    def saved_when(self, name):
        """When a saved preset was written, as "saved 2 h ago"."""
        try:
            seconds = time.time() - os.path.getmtime(preset_path(name))
        except OSError:
            return ""
        return _("saved just now", "sauvé à l'instant") if seconds < 60 else _("saved ", "sauvé ") + ago(seconds)

    def preset_elements(self, cfg):
        """The names of a layout's elements, each once, without separators, spacers, rules and text."""
        out = []
        for line in cfg.get("lines", []):
            for zone in ZONES:
                for item in line.get(zone, []):
                    if item.get("type") not in self.NOT_ELEMENTS and item_name(item) not in out:
                        out.append(item_name(item))
        return out

    def draw_presets(self):
        """The Presets view over draw()'s screen: a banner over the canvas, then the list and, when the terminal is
        wide enough, the highlighted preset's details."""
        h, w = self.scr.getmaxyx()
        top, bottom = self.inspector
        self.pv["hits"] = []
        self.put(2, 0, " " * w)
        x = self.GUTTER
        for text, a in self.preset_banner():
            x += self.put(2, x, fit(self.keys_text(text), max(0, w - 1 - x)), a)
        for y in range(top, bottom):
            self.put(y, 0, " " * w)
        split = w >= 76
        lw = min(50, (w - 2) // 2) if split else w - 1
        self.draw_preset_list(top, bottom, lw, split)
        if split:
            self.draw_preset_details(top, bottom, lw + 2, w - 1)

    def preset_banner(self):
        """[(text, attr)] over the canvas: what it shows."""
        st, dim, bold = self.pv, self.attr(None, "dim"), self.attr("claude", "bold")
        e = st["entry"]
        current, modified = st["status"]
        if e is None:
            return [(_("No preset matches: this is your layout", "Aucun preset ne correspond : voici ta disposition"), dim)]
        if e["kind"] == "save":
            return [(_("Your layout as it is now", "Ta disposition telle qu'elle est"), bold),
                    (_(" — ⏎ saves it as one of your presets", " — ⏎ la garde parmi tes presets"), dim)]
        if e["kind"] == "fetch":
            if isinstance(self.gallery, str):
                return [("✗ " + _("gallery: ", "galerie : ") + self.gallery, self.attr("red"))]
            return [(_("Your layout", "Ta disposition"), bold),
                    (_(" — ⏎ downloads the gallery: presets made by others",
                       " — ⏎ télécharge la galerie : des presets faits par d'autres"), dim)]
        if st["layout"] is None:
            return [("✗ " + str(st["error"] or ""), self.attr("red")),
                    (_(" — this is your layout", " — voici ta disposition"), dim)]
        out = [(_("Previewing ", "Aperçu de "), dim), (e["name"], bold)]
        if e["kind"] != "gallery" and e["name"] == current:
            out.append((_(", your current layout", ", ta disposition actuelle"), dim))
            if modified:
                out.append((_(" — as saved, without your unsaved changes", " — telle que sauvée, sans tes changements"),
                            self.attr("yellow")))
            return out
        return out + [(_(" with your session — nothing changes until you load it",
                         " avec ta session — rien ne change tant que tu ne le charges pas"), dim)]

    def preset_tag(self, e, split):
        """(text, attr) after a row's name."""
        current, modified = self.pv["status"]
        dim = self.attr(None, "dim")
        if e["kind"] == "gallery":
            got = self.gallery_layouts.get(e["name"])
            if isinstance(got, str):
                return "✗ " + got, self.attr("red")
            if e["name"] in saved_presets():
                return _("also yours", "aussi à toi"), dim
            return (e.get("desc", "") if not split else ""), dim
        if e["name"] == current:
            if modified:
                return _("current · unsaved changes", "actuel · changements non sauvés"), self.attr("yellow")
            when = self.saved_when(e["name"]) if e["kind"] == "saved" else ""
            return _("current", "actuel") + (" · " + when if when else ""), self.attr("claude")
        if e["kind"] == "saved":
            return self.saved_when(e["name"]), dim
        return (e.get("desc", "") if not split else ""), dim

    def draw_preset_list(self, top, bottom, lw, split):
        st = self.pv
        entries, sel = st["entries"], st["sel"]
        extra = ("/ " + st["query"] + ("▏" if st["searching"] else "")) if st["searching"] or st["query"] else ""
        self.pane_title(top, 0, lw, _("Presets", "Presets"), extra, self.attr("claude", "bold"))
        groups = dict(self.PRESET_GROUPS)
        rows, group = [], None  # ("title", label) and ("entry", index)
        for i, e in enumerate(entries):
            if e["group"] != group:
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
        namew = min(20, max([10] + [text_width(e["name"]) for e in entries]))
        more = off + visible < len(rows)
        for j, (what, val) in enumerate(rows[off:off + visible]):
            y = top + 1 + j
            lw_row = lw - 2 if more and y == bottom - 1 else lw  # room for the ↓ on the last row
            if what == "title":
                self.put(y, 2, fit(val, lw_row - 2), self.attr("claude", "bold"))
                continue
            if what == "none":
                self.put(y, 5, fit(val, lw_row - 5), self.attr(None, "dim"))
                continue
            e, on = entries[val], val == sel
            st["hits"].append((y, 0, lw, val))
            if on:
                self.put(y, 2, "❯", self.attr("claude", "bold"))
            tag = ("", 0)
            if e["kind"] == "save":
                label, a = _("+ save the current layout as…", "+ sauver la disposition actuelle sous…"), self.attr("claude")
            elif e["kind"] == "fetch":
                label, a = (_("↓ gallery: presets made by others", "↓ galerie : presets faits par d'autres"),
                            self.attr("claude")) if not isinstance(self.gallery, str) else \
                    ("✗ " + _("gallery: ", "galerie : ") + self.gallery, self.attr("red"))
            else:
                mine = e["kind"] == "saved" or e["name"] == st["status"][0] and e["kind"] != "gallery"
                label, a = clip(e["name"], namew), self.attr(None, "bold" if mine else "")
                tag = self.preset_tag(e, split)
            if on:
                self.put(y, 4, " " + fit(label, lw_row - 7) + " ", a | self.c.A_REVERSE)
            else:
                self.put(y, 5, fit(label, lw_row - 6), a)
            if tag[0] and 7 + namew < lw_row:
                self.put(y, 7 + namew, fit(tag[0], lw_row - 8 - namew), tag[1])
        if more:
            self.put(bottom - 1, lw - 2, "↓", self.attr(None, "dim"))

    def draw_preset_details(self, top, bottom, x0, x1):
        """The highlighted row: what it is, what is in it, what the keys do with it."""
        st = self.pv
        e, own = st["entry"], st["own"]
        dim, width = self.attr(None, "dim"), x1 - x0 - 2
        current, modified = st["status"]
        rows = [(0, [])]  # (priority: the lowest go first when it does not fit, [(dx, text, attr, key)])
        wrapped = []  # ([a text's rows], [its wrapped parts], room): the last row kept ends with … if some go

        def text(s, a, prio, lines=2):
            parts = wrap_words(s.split(" "), width)
            if not parts:
                return
            shown = parts if len(parts) <= lines else parts[:lines - 1] + [fit(" ".join(parts[lines - 1:]), width)]
            mine = [(prio if i == 0 else min(prio, 2), [(0, part, a, None)]) for i, part in enumerate(shown)]
            rows.extend(mine)
            wrapped.append((mine, parts, width))

        def field(label, value, a=0, lines=1, tokens=None, prio=3):
            parts = wrap_words(tokens or value.split(" "), width - 12) or [""]
            shown = parts if len(parts) <= lines else parts[:lines - 1] + [clip(parts[lines - 1] + " …", width - 12)]
            mine = [(prio, [(0, label, dim, None), (12, shown[0], a, None)])] + \
                [(2, [(12, part, a, None)]) for part in shown[1:]]
            rows.extend(mine)
            wrapped.append((mine, parts, width - 12))

        def actions(*pairs):
            rows.append((0, []))
            for key, label in pairs:
                dx = text_width(self.keys_text(key)) + 1
                parts = wrap_words(label.split(" "), width - dx)
                mine = [(5, [(0, self.keys_text(key), self.attr("claude", "bold"), key), (dx, parts[0], dim, key)])] + \
                    [(1, [(dx, part, dim, key)]) for part in parts[1:]]
                rows.extend(mine)
                wrapped.append((mine, parts, width - dx))

        if e is None:
            title, extra = _("No match", "Aucun résultat"), ""
            text(_(f"No preset has '{st['query']}' in its name or description.",
                   f"Aucun preset n'a « {st['query']} » dans son nom ou sa description."), dim, 4)
            actions((self.ESC, _("clear the search", "effacer la recherche")))
        elif e["kind"] == "fetch":
            title, extra = _("Gallery", "Galerie"), _("· presets made by others", "· presets faits par d'autres")
            text(_("Status lines that people made with ccbar and shared, from the ccbar repository on GitHub.",
                   "Des lignes de statut faites avec ccbar et partagées, depuis le dépôt de ccbar sur GitHub."), 0, 4, 3)
            if isinstance(self.gallery, str):
                text("✗ " + self.gallery, self.attr("red"), 4)
            actions(("⏎", _("try again", "réessayer") if isinstance(self.gallery, str)
                     else _("download the list", "télécharger la liste")))
        else:
            if e["kind"] == "save":
                title, extra = _("Your layout", "Ta disposition"), _("· as it is now", "· telle qu'elle est")
                text(_("Keep it as a preset, to come back to it later or to share it.",
                       "Garde-la comme preset, pour y revenir plus tard ou la partager."), 0, 4)
            else:
                title = e["name"]
                extra = {"gallery": _("· from the gallery", "· de la galerie"), "built-in": _("· built-in", "· fourni"),
                         "saved": _("· yours", "· à toi")}[e["kind"]]
                if e["kind"] == "saved":
                    when = self.saved_when(e["name"])
                    if e["name"] == "autosave":
                        when = _("Your layout before the last preset you loaded",
                                 "Ta disposition d'avant le dernier preset chargé") + " · " + when
                    text(when[:1].upper() + when[1:], 0, 4)
                elif e.get("desc"):
                    text(e["desc"], 0, 4)
                if e.get("author"):
                    text(_("by ", "par ") + e["author"], dim, 2, 1)
                if e["kind"] != "gallery" and e["name"] == current:
                    text(_("Your current layout, with unsaved changes", "Ta disposition actuelle, avec des changements non sauvés")
                         if modified else _("Your current layout", "Ta disposition actuelle"),
                         self.attr("yellow" if modified else "claude"), 4, 1)
            shown = own if e["kind"] == "save" else (self.cfg if st["layout"] is not None else None)
            if st["layout"] is None and e["kind"] != "save":
                text("✗ " + str(st["error"] or ""), self.attr("red"), 4)
            if shown is not None:
                rows.append((0, []))
                field(_("Lines", "Lignes"), str(len(shown.get("lines", []))), prio=1)
                names = self.preset_elements(shown)
                field(_("Elements", "Éléments"), "", 0, 3,
                      [n + "," for n in names[:-1]] + names[-1:] if names else [_("none", "aucun")])
                commands = layout_commands(st["original"] if e["kind"] != "save" else own)
                if not commands:
                    field(_("Commands", "Commandes"), _("none", "aucune"), self.attr("green"))
                elif e["kind"] == "gallery":
                    field(_("Commands", "Commandes"), _(f"{len(commands)}, removed until you load it with "
                                                        f"ccbar load gallery/{e['name']}",
                                                        f"{len(commands)}, retirées tant que tu ne le charges pas avec "
                                                        f"ccbar load gallery/{e['name']}"), self.attr("yellow"), 3)
                else:
                    field(_("Commands", "Commandes"), ", ".join(commands), self.attr("yellow"), 2)
                theme = _("keeps yours", "garde le tien") + f" ({own.get('theme') or 'none'})"
                made = (st["original"] or {}).get("theme") if e["kind"] != "save" else None
                if made and made != own.get("theme"):
                    theme += _(f" · made with {made}", f" · fait avec {made}")
                field(_("Theme", "Thème"), theme, prio=1)
            if e["kind"] == "save":
                actions(("⏎", _("save it as one of your presets", "la garder parmi tes presets")),
                        ("P", _("share it to the gallery", "la proposer à la galerie")))
            elif st["layout"] is None:
                if e["kind"] == "gallery":
                    actions(("⏎", _("try again", "réessayer")))
            elif e["kind"] == "gallery" and layout_commands(st["original"]):
                pass  # ⏎ and s say why not: the commands are to be seen first, with ccbar load
            else:
                load = ("⏎", _("load it (your layout goes to autosave)", "le charger (ta disposition va dans autosave)"))
                if e["kind"] == "saved":
                    actions(load, ("P", _("share it to the gallery", "le proposer à la galerie")),
                            ("d", _("delete it", "le supprimer")))
                elif e["kind"] == "built-in":
                    actions(load, ("s", _("keep a copy as one of your presets", "en garder une copie dans tes presets")))
                else:
                    actions(load, ("s", _("keep it as one of your presets", "le garder dans tes presets")))
        avail = max(0, bottom - top - 1)
        while len(rows) > avail:  # what does not fit goes, the least important first, from the bottom
            low = min(p for p, _parts in rows)
            del rows[max(i for i, (p, _parts) in enumerate(rows) if p == low)]
        kept = {id(r) for r in rows}
        for mine, parts, room in wrapped:  # a text that lost its last rows ends with … on the last one kept
            last = max((i for i, r in enumerate(mine) if id(r) in kept), default=None)
            if last is not None and last < len(mine) - 1:
                dx, _s, a, key = mine[last][1][-1]
                mine[last][1][-1] = (dx, fit(" ".join(parts[last:]), room), a, key)
        self.pane_title(top, x0, x1, clip(title, max(1, width // 2)), extra)
        for i, (_prio, parts) in enumerate(rows):
            y = top + 1 + i
            for dx, s, a, key in parts:
                n = self.put(y, x0 + 2 + dx, clip(s, max(0, width - dx)), a)
                if key:
                    self.pv["hits"].append((y, x0 + 2, x0 + 2 + dx + n, key))
