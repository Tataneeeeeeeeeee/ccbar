"""The What's new screen: after an update, as the editor opens; w in Settings and in the key list (?) again."""

from .. import __version__
from ..helpers import fit, text_width
from ..i18n import _
from ..whats_new import news_since, remember_seen
from .options import wrap_words


class NewsMixin:
    def whats_new(self, news=None, launch=False):
        """news: [(version, [(en, fr)])], the newest first (None: every version up to this one). ↑↓, Page Up /
        Down, Home, End and the wheel scroll; any other key (or a click) closes it, and this version counts as
        seen. launch: as the editor opens, after an update."""
        news = news_since() if news is None else news
        off = 0
        while True:
            h, w = self.scr.getmaxyx()
            if h < 16 or w < 60:  # "too small", until a key
                self.draw()
                k = self.key()
                if k is None or k == getattr(self.c, "KEY_RESIZE", None):
                    continue
                break
            rows = self.news_rows(news, min(w - 4, 96))
            top = 4
            visible = max(1, h - 2 - top)
            total = len(rows)
            off = max(0, min(off, total - visible))
            self.draw_news(h, w, rows, top, visible, off, launch)
            k = self.key()
            if k == self.c.KEY_MOUSE and self.mouse:
                kind = self.mouse[2]
                k = {"up": self.c.KEY_UP, "down": self.c.KEY_DOWN}.get(kind, "\n" if kind in ("click", "double") else None)
            if k is None or k == getattr(self.c, "KEY_RESIZE", None):
                continue
            if k in (self.c.KEY_UP, "k"):
                off -= 1
            elif k in (self.c.KEY_DOWN, "j"):
                off += 1
            elif k == self.c.KEY_PPAGE:
                off -= visible
            elif k == self.c.KEY_NPAGE:
                off += visible
            elif k in (self.c.KEY_HOME, self.c.KEY_END):
                off = 0 if k == self.c.KEY_HOME else total
            else:
                break
        remember_seen()  # closed: seen (not when the editor stops on an error)

    def news_rows(self, news, width):
        """The screen's rows, [(kind, text)]: a version's title, then its lines as bullets wrapped to `width`."""
        rows = []
        for version, lines in news:
            if rows:
                rows.append(("", ""))
            rows.append(("version", version))
            for line in lines:
                for i, part in enumerate(wrap_words(self.keys_text(_(*line)), width - 4)):
                    rows.append(("bullet" if i == 0 else "more", part))
        if not rows:
            rows.append(("more", _("Nothing new to tell for this version.", "Rien de neuf à dire pour cette version.")))
        return rows

    def draw_news(self, h, w, rows, top, visible, off, launch):
        dim, accent = self.attr(None, "dim"), self.attr("claude", "bold")
        self.scr.erase()
        self.draw_header(w, self.data()[2])
        x = 2 + self.put(2, 2, _(f"What's new in ccbar {__version__}", f"Les nouveautés de ccbar {__version__}"),
                         self.attr(None, "bold"))
        total = len(rows)
        mark = f"{off + 1}-{min(total, off + visible)}/{total}" if total > visible else ""
        extra = _("· since your last update", "· depuis ta dernière mise à jour") if launch else \
            _("· the last versions", "· les dernières versions")
        self.put(2, x + 1, fit(extra,
                               max(0, w - x - 4 - text_width(mark))), dim)
        if mark:
            self.put(2, w - 2 - text_width(mark), mark, dim)
        width = min(w - 4, 96)
        for i, (kind, text) in enumerate(rows[off:off + visible]):
            y = top + i
            if kind == "version":
                n = self.put(y, 2, "── ", dim)
                n += self.put(y, 2 + n, text, accent)
                self.put(y, 3 + n, "─" * max(0, width - n - 1), dim)
            elif kind == "bullet":
                self.put(y, 4, "•", self.attr("claude"))
                self.put(y, 6, text)
            elif kind == "more":
                self.put(y, 6, text)
        if off + visible < total:
            self.put(h - 3, 0, "↓", dim)
        self.put(h - 2, 0, "─" * w, dim)
        context = "whats-new-scroll" if total > visible else "whats-new"
        self.draw_keys(h - 1, w, *self.FOOTER[context], self.FOOTER_ORDER[context])
        self.scr.refresh()
