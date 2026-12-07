"""The share dialog (P in Presets and Themes): propose one of your presets, your layout or one of your themes to
the gallery, as ccbar share does."""

import threading

from ..helpers import clip, fit, text_width
from ..i18n import _
from ..presets import check_preset_name, read_preset, saved_presets
from ..share import (SHARE_OPENED, check_description, gallery_names, name_taken, names_unchecked,
    paste_file, save_link, share_layout, share_link, share_problems, share_theme, share_url)
from ..usage import short_home
from .options import wrap_words


class ShareMixin:
    # How long the dialog waits for the gallery's names before it shows (the check goes on in the background), and
    # at most when you confirm before they came
    SHARE_WAIT = (0.5, 10)

    def share_from_presets(self, entry, own):
        """P in the Presets view: one of your presets, or your layout as it is now (the row that saves it)."""
        kind = entry["kind"] if entry else None
        if kind == "saved":
            try:
                layout = share_layout(read_preset(entry["name"]))
            except ValueError as e:
                self.msg = "✗ " + str(e)
                return
            self.share_dialog("preset", entry["name"], layout, _(f"your preset {entry['name']}", f"ton preset {entry['name']}"))
        elif kind == "save":
            current = own.get("preset")
            name = current if current in saved_presets() else f"my-{current}" if current else "my-layout"
            self.share_dialog("preset", name, share_layout(own), _("your layout as it is now", "ta disposition telle qu'elle est"))
        elif kind == "built-in":
            self.msg = _(f"'{entry['name']}' comes with ccbar: s keeps a copy of yours, which P then shares",
                         f"« {entry['name']} » est fourni avec ccbar : s en garde une copie à toi, que P partage ensuite")
        elif kind == "gallery":
            self.msg = _(f"'{entry['name']}' is in the gallery already", f"« {entry['name']} » est déjà dans la galerie")
        else:
            self.msg = _("P shares one of your presets, or your layout (its row is under yours)",
                         "P partage un de tes presets, ou ta disposition (sa ligne est sous les tiens)")

    def share_from_themes(self, entry):
        """P in the Themes view: one of your themes."""
        kind = entry["kind"] if entry else None
        if kind == "yours":
            try:
                theme = share_theme(entry["name"])
            except (OSError, ValueError) as e:
                self.msg = "✗ " + str(e)
                return
            self.share_dialog("theme", entry["name"], theme, _(f"your theme {entry['name']}", f"ton thème {entry['name']}"))
        elif kind == "built-in":
            self.msg = _(f"'{entry['name']}' comes with ccbar: n makes a theme of yours from it, which P then shares",
                         f"« {entry['name']} » est fourni avec ccbar : n en fait un thème à toi, que P partage ensuite")
        elif kind == "gallery":
            self.msg = _(f"'{entry['name']}' is in the gallery already", f"« {entry['name']} » est déjà dans la galerie")
        else:
            self.msg = _("P shares one of your themes: highlight one", "P partage un de tes thèmes : mets-en un en surbrillance")

    def gallery_check(self, kind):
        """The gallery's names, read in the background: {"names": [...] or None, "error": text or None}. The lists
        the views downloaded already serve."""
        known = self.theme_gallery if kind == "theme" else self.gallery
        state = {"names": None, "error": None, "thread": None}
        if isinstance(known, list):
            state["names"] = [e[0] for e in known]
            return state

        def run():
            try:
                state["names"] = gallery_names(kind)
            except Exception as e:  # ValueError for the network; anything else must not kill the editor either
                state["error"] = str(e) or type(e).__name__
        state["thread"] = threading.Thread(target=run, daemon=True)
        state["thread"].start()
        state["thread"].join(self.SHARE_WAIT[0])
        return state

    @staticmethod
    def checked(state):
        return state["names"] is not None or state["error"] is not None

    def share_dialog(self, kind, name, layout, what):
        """Under the canvas: the name and a description to type, what stops it (the layout's problems, a name the
        gallery has), then ⏎ opens the prefilled issue in the browser and shows its link."""
        st = self.sh = {"kind": kind, "what": what, "layout": layout, "fields": [list(name), []], "field": 0,
                        "problems": share_problems(layout, kind), "error": "", "done": None, "hits": []}
        st["check"] = self.gallery_check(kind) if not st["problems"] else None
        if name and not st["problems"]:
            st["field"] = 1  # a name already: the description is what is left to type
        try:
            self._share_dialog(st)
        finally:
            self.sh = None
            self.scr.timeout(-1)

    def share_name(self):
        return "".join(self.sh["fields"][0]).strip()

    def share_description(self):
        return "".join(self.sh["fields"][1])

    def name_problem(self):
        """Why the name cannot be used ("" when it can, or while the gallery's names are not known yet)."""
        st, name = self.sh, self.share_name()
        if not name and not st.get("tried"):  # nothing typed yet: nothing wrong yet
            return ""
        try:
            check_preset_name(name)
        except ValueError as e:
            return str(e)
        names = st["check"]["names"] if st["check"] else None
        return name_taken(name, st["kind"]) if names and name in names else ""

    def description_problem(self, typed_only=True):
        text = self.share_description()
        if typed_only and not text.strip():
            return ""
        try:
            check_description(text)
        except ValueError as e:
            return str(e)
        return ""

    def _share_dialog(self, st):
        while True:
            check = st["check"]
            waiting = check is not None and not self.checked(check)
            self.scr.timeout(250 if waiting else -1)  # draw again when the names come
            context = "share-done" if st["done"] else "share-problems" if st["problems"] else \
                ("share-name", "share-description")[st["field"]]
            with self.in_context(context):
                self.draw()
                self.draw_share()
                self.scr.refresh()
                k = self.key()
            if k is None:
                continue
            if k == self.c.KEY_MOUSE:
                k = self.share_mouse()
                if k is None:
                    continue
            if st["done"] or st["problems"]:
                if k == "\x1b" or self.is_enter(k) or k == "q" and st["problems"]:
                    return
                continue
            if k == "\x1b":
                self.msg = _("not shared", "pas partagé")
                return
            field = st["fields"][st["field"]]
            if self.is_enter(k):
                if st["field"] == 0:
                    st["field"], st["error"] = 1, ""
                else:
                    self.share_confirm(st)
            elif k in (self.c.KEY_UP, self.c.KEY_DOWN, "\t") or k == self.btab():
                st["field"], st["error"] = 1 - st["field"], ""
            elif self.is_backspace(k):
                if field:
                    field.pop()
                st["error"] = ""
            elif k == "\x15":  # ctrl-u
                field.clear()
                st["error"] = ""
            elif isinstance(k, str) and k.isprintable():
                field.append(k)
                st["error"] = ""

    def share_confirm(self, st):
        """⏎ on the description: the last checks, then the browser and the link."""
        st["tried"] = True
        if self.name_problem():
            st["field"] = 0
            return
        problem = self.description_problem(typed_only=False)
        if problem:
            st["error"] = problem
            return
        check = st["check"]
        if check and not self.checked(check):  # the names did not come yet: wait for them, a while
            self.msg = _("checking the gallery's names…", "vérification des noms de la galerie…")
            self.draw()
            self.draw_share()
            self.scr.refresh()
            check["thread"].join(self.SHARE_WAIT[1])
            self.msg = ""
            if not self.checked(check):
                check["error"] = _("no answer", "pas de réponse")
            if self.name_problem():
                st["field"] = 0
                return
        name, kind = self.share_name(), st["kind"]
        description = check_description(self.share_description())
        url, path = share_link(name, description, st["layout"], kind)
        opened = self.open_browser(url)
        room = self.share_link_room()
        # to copy, the link must fit: the layout goes to a file when that is enough; when it is not, the whole link
        # goes to share-NAME.url instead (share_link_shown)
        if not opened and not path and len(url) > room:
            if len(share_url(name, description, st["layout"], kind, room)[0]) <= room:
                url, path = share_link(name, description, st["layout"], kind, limit=room)
        st["done"] = {"url": url, "path": path, "opened": opened}
        self.msg = "✓ " + (_("opened in your browser: check it and press Submit", "ouvert dans ton navigateur : relis et clique sur Submit")
                           if opened else _("copy the link into a browser, then press Submit",
                                            "copie le lien dans un navigateur, puis clique sur Submit"))

    def open_browser(self, url):
        """The link in the browser, the editor's screen put aside meanwhile (a browser in the terminal has it);
        True when one opened. A desktop browser (xdg-open's Firefox or Chrome) may print to the terminal after it
        is back to the editor: it gets the null device as its output instead, and the whole screen is drawn again
        after."""
        import webbrowser
        try:
            self.c.def_prog_mode()
            self.c.endwin()
        except self.c.error:
            pass
        saved = [] if self.browser_in_terminal(webbrowser) else self.mute_output()
        try:
            return bool(webbrowser.open(url))
        except Exception:  # no browser of any kind
            return False
        finally:
            self.unmute_output(saved)
            self.scr.clearok(True)  # the next refresh draws every cell again, whatever the terminal shows

    @staticmethod
    def browser_in_terminal(webbrowser):
        """Whether the browser webbrowser.open() tries first runs in this terminal (lynx, w3m, a $BROWSER of the
        kind): it needs the terminal's output then, a desktop browser does not."""
        try:
            browser = webbrowser.get()
        except Exception:  # none: whatever runs needs nothing of the terminal
            return False
        if isinstance(browser, getattr(webbrowser, "BackgroundBrowser", ())):
            return False
        if isinstance(browser, getattr(webbrowser, "UnixBrowser", ())):  # Firefox, Chrome…; not Elinks
            return not getattr(browser, "background", True)
        return type(browser) is getattr(webbrowser, "GenericBrowser", None)

    @staticmethod
    def mute_output():
        """File descriptors 1 and 2 on the null device, for what starts now to inherit; [(fd, a copy of it)] for
        unmute_output() to put them back."""
        import os
        import sys
        for stream in (sys.stdout, sys.stderr):  # what Python holds goes out first, where it was going
            try:
                stream.flush()
            except (AttributeError, OSError, ValueError):
                pass
        saved = []
        try:
            null = os.open(os.devnull, os.O_WRONLY)
        except OSError:
            return saved
        try:
            for fd in (1, 2):
                try:
                    saved.append((fd, os.dup(fd)))
                    os.dup2(null, fd)
                except OSError:  # no such descriptor (pythonw on Windows)
                    pass
        finally:
            os.close(null)
        return saved

    @staticmethod
    def unmute_output(saved):
        import os
        for fd, kept in saved:
            try:
                os.dup2(kept, fd)
            except OSError:
                pass
            os.close(kept)

    def share_link_room(self):
        """How many characters of link the dialog shows once done (see draw_share)."""
        h, w = self.scr.getmaxyx()
        top, bottom = self.inspector
        return max(1, bottom - top - 1 - 3) * max(1, w - 6)  # 3 rows for what to do with it

    def share_link_shown(self, done):
        """Whether the dialog shows the link: when it does not fit (a long description, a small window), it shows
        the file the link is then written to, share-NAME.url, rather than a link cut. Written once, the file stays
        what the dialog shows, even if the window grows."""
        if "link_file" not in done and len(done["url"]) > self.share_link_room():
            try:
                done["link_file"] = save_link(self.share_name(), done["url"])
            except OSError:  # nowhere to write it: the link, on as many rows as there are
                done["link_file"] = None
        return not done.get("link_file")

    def share_mouse(self):
        """A mouse event in the dialog, as a key: a click on a field focuses it, on an action does it."""
        if not self.mouse:
            return None
        x, y, kind = self.mouse
        if kind not in ("click", "double", "press"):
            return None
        for hy, x0, x1, what in self.sh["hits"]:
            if hy == y and x0 <= x < x1:
                if isinstance(what, int):
                    self.sh["field"] = what
                    return None
                if kind != "press":  # an action on the click, once
                    return {"⏎": "\n", self.ESC: "\x1b"}.get(what, what)
        return None

    def draw_share(self):
        """The dialog over the inspector's rows: what the canvas above shows, then the dialog's rows; the least
        important go first when they do not fit."""
        h, w = self.scr.getmaxyx()
        top, bottom = self.inspector
        if h < 16 or w < 60 or bottom - top < 3:
            return
        st = self.sh
        st["hits"] = []
        dim, bold, accent = self.attr(None, "dim"), self.attr(None, "bold"), self.attr("claude", "bold")
        red, yellow, green = self.attr("red"), self.attr("yellow"), self.attr("green")
        width = w - 6
        self.put(2, 0, " " * w)
        x = self.GUTTER + self.put(2, self.GUTTER, _("Sharing ", "Partage de "), dim)
        x += self.put(2, x, fit(st["what"], max(0, w - 1 - x)), bold)
        shows = _(" — the gallery shows it on its default layout, with sample data",
                  " — la galerie l'affiche sur sa disposition par défaut, avec des données d'exemple") \
            if st["kind"] == "theme" else _(" — the gallery shows it with sample data",
                                            " — la galerie l'affiche avec des données d'exemple")
        self.put(2, x, fit(shows, max(0, w - 1 - x)), dim)
        for y in range(top, bottom):
            self.put(y, 0, " " * w)
        rows = []  # (priority: the lowest go first, [(dx, text, attr, what a click does)])
        wrapped = []  # ([a text's rows], [its wrapped parts], room): the last row kept ends with … if some go

        def text(s, a, prio, lines=2, dx=0, first=None, then=2, what=None):
            """A text wrapped on up to `lines` rows from dx (`first` before it on the first), its rows after the
            first at priority `then` at most."""
            parts = wrap_words(s, width - dx)
            if len(parts) > lines:
                parts = parts[:lines - 1] + [fit(" ".join(parts[lines - 1:]), width - dx)]
            mine = [(prio if i == 0 else min(prio, then), ([first] if first and i == 0 else []) + [(dx, part, a, what)])
                    for i, part in enumerate(parts)]
            rows.extend(mine)
            wrapped.append((mine, parts, width - dx))

        if st["done"]:
            done = st["done"]
            title = _("Shared", "Partagé")
            shown = self.share_link_shown(done)
            if shown:
                text(SHARE_OPENED if done["opened"] else
                     _("No browser opened: open this link in one, check it and press Submit:",
                       "Aucun navigateur ouvert : ouvre ce lien dans un navigateur, relis et clique sur Submit :"),
                     green if done["opened"] else yellow, 4, 2, then=3)
            else:
                text(_("Opened in your browser: check it and press Submit.",
                       "Ouvert dans ton navigateur : relis et clique sur Submit.") if done["opened"] else
                     _("No browser opened: open the link in one, check it and press Submit.",
                       "Aucun navigateur ouvert : ouvre le lien dans un navigateur, relis et clique sur Submit."),
                     green if done["opened"] else yellow, 4, 2, then=3)
            if done["path"]:
                text(paste_file(short_home(done["path"]), st["kind"]), 0, 5, 3, then=5)
            # the link, or the file that has it, on as many rows as it takes: cut, neither could be copied
            if not shown:
                text(_("The link, too long to show here, is in:", "Le lien, trop long pour s'afficher ici, est dans :"),
                     dim, 5, 1)
            link = done["url"] if shown else short_home(done["link_file"])
            chunks = [link[i:i + width] for i in range(0, len(link), width)]
            room = max(1, bottom - top - 1)
            if len(chunks) > room:  # only when the file could not be written: … says the link goes on
                chunks = chunks[:room - 1] + [fit(chunks[room - 1] + "…", width)]
            rows += [(6, [(0, chunk, self.attr("claude"), None)]) for chunk in chunks]
        elif st["problems"]:
            title = _("Cannot share", "Partage impossible")
            what = _("This theme", "Ce thème") if st["kind"] == "theme" else _("This layout", "Cette disposition")
            rows.append((6, [(0, _(f"{what} cannot go into the gallery:", f"{what} ne peut pas aller dans la galerie :"), bold, None)]))
            for problem in st["problems"]:
                text(problem, red, 4, 2, 2, (0, "✗", red, None))
            text(_("Change it, then P again. esc closes.", "Modifie-le, puis P à nouveau. échap ferme."), dim, 3, 1)
        else:
            title = _("Share to the gallery", "Partager dans la galerie")
            labelw = max(text_width(_("Name", "Nom")), text_width(_("Description", "Description"))) + 2
            for i, label in enumerate((_("Name", "Nom"), _("Description", "Description"))):
                value, on = "".join(st["fields"][i]), st["field"] == i
                length = len(" ".join(value.split()))
                count = f"{length}/100" if i == 1 else ""
                room = max(3, width - labelw - text_width(count) - 3)
                shown = value if text_width(value) < room else "…" + value[-(room - 2):]
                row = [(0, label, accent if on else dim, i), (labelw, shown + ("▏" if on else ""), bold if on else 0, i)]
                if count:
                    row.append((width - text_width(count), count, red if length > 100 else dim, i))
                rows.append((6, row))
                if i == 0:
                    check, problem = st["check"], self.name_problem()
                    if problem:
                        text("✗ " + problem, red, 5, 1, labelw)
                    elif check and check["error"]:
                        text("⚠ " + _("you can share anyway · ", "tu peux partager quand même · ") + names_unchecked(check["error"]),
                             yellow, 3, 2, labelw)
                    elif check and check["names"] is None:
                        text(_("checking the gallery's names…", "vérification des noms de la galerie…"), dim, 3, 1, labelw)
                    else:
                        text("✓ " + _("no such name in the gallery yet", "ce nom n'est pas encore dans la galerie"), green, 3, 1, labelw)
            problem = st["error"] or self.description_problem()
            if problem:
                text("✗ " + problem, red, 5, 1, labelw)
            rows.append((1, []))
            shared = _("Only its colors are shared.", "Seules ses couleurs sont partagées.") if st["kind"] == "theme" else \
                _("Only the layout and its look are shared: not your theme, budgets or alerts.",
                  "Seuls la disposition et son apparence sont partagées : ni ton thème, ni tes budgets, ni tes alertes.")
            text(shared, dim, 2, 1)
            key = self.keys_text("⏎")
            text(_("opens a prefilled GitHub issue in your browser; it becomes public once you submit it",
                   "ouvre une issue GitHub préremplie dans ton navigateur ; elle devient publique une fois envoyée"),
                 dim, 5, 3, text_width(key) + 1, (0, key, accent, "⏎"), 5, "⏎")
        avail = max(0, bottom - top - 1)
        while len(rows) > avail:  # the least important first, from the bottom
            low = min(p for p, _parts in rows)
            del rows[max(i for i, (p, _parts) in enumerate(rows) if p == low)]
        kept = {id(r) for r in rows}
        for mine, parts, room in wrapped:
            last = max((i for i, r in enumerate(mine) if id(r) in kept), default=None)
            if last is not None and last < len(mine) - 1:
                dx, _s, a, what = mine[last][1][-1]
                mine[last][1][-1] = (dx, fit(" ".join(parts[last:]), room), a, what)
        self.pane_title(top, 0, w - 1, title, "· " + st["what"])
        for i, (_prio, parts) in enumerate(rows):
            y = top + 1 + i
            for dx, s, a, what in parts:
                n = self.put(y, 4 + dx, clip(s, max(0, width - dx)), a)
                if what is not None:
                    st["hits"].append((y, 2 if isinstance(what, int) else 4 + dx, w - 1 if isinstance(what, int) else 4 + dx + n, what))
