"""The Usage view: what your sessions cost, per day, project and model; budgets."""

import datetime
import time

from ..helpers import clip, fit, text_width
from ..i18n import _
from ..usage import (USAGE_TABS, budget_for, day_label, fit_start, fmt_money, read_history, short_home, spent,
    usage_days, usage_item_days, usage_split, usage_totals)
from .options import wrap_words


class UsageMixin:
    # -- the usage view ($): a screen of its own, no canvas
    USAGE_DAYS = 28

    def usage(self):
        """The usage view ($): today, this week and this month against your budgets, then the last 28 days with a
        bar each (or the projects, or the models: ←→), and the picked row's details (↑↓). g sets the budgets."""
        self.uv = {"tab": 0, "sel": 0, "off": 0, "hits": [], "history": read_history()}
        self.page = self.draw_usage
        try:
            with self.in_context("usage"):
                self._usage()
        finally:
            self.page = None

    def usage_rows(self, now):
        """The rows of the tab: [(key, label, cost)]; a day's key is its date."""
        st = self.uv
        h = st["history"]
        tab = USAGE_TABS[st["tab"]]
        if tab == "days":
            days = usage_days(h, now, self.USAGE_DAYS)
            return [(d, day_label(d), v) for d, v in days] if any(v for _d, v in days) else []
        return [(name, short_home(name) if tab == "projects" else name, v)
                for name, v in usage_totals(h, tab, now, self.USAGE_DAYS)]

    def _usage(self):
        st = self.uv
        c = self.c
        while True:
            now = time.time()
            rows = self.usage_rows(now)
            st["rows"] = rows
            st["sel"] = max(0, min(st["sel"], len(rows) - 1))
            self.context = ("usage", "usage-projects", "usage-models")[st["tab"]]
            self.draw()
            k = self.key()
            self.msg = ""
            if k == c.KEY_MOUSE:
                k, row = self.view_mouse(st["hits"])
                if row is not None:
                    st["sel"] = row
                    continue
                if isinstance(k, tuple):  # a sub-tab
                    st.update(tab=k[1], sel=0, off=0)
                    continue
                if k is None:
                    continue
                if k == self.LEAVE:
                    return
            k = {"h": c.KEY_LEFT, "l": c.KEY_RIGHT, "k": c.KEY_UP, "j": c.KEY_DOWN}.get(k, k)
            if k == "g":  # the settings, on the budgets
                self.settings_focus = "budget_day"
            if k in ("\x1b", "q") or self.view_switch(k):
                return
            if k == "?":
                self.show_keys()
            elif k in (c.KEY_LEFT, c.KEY_RIGHT):
                st.update(tab=(st["tab"] + (1 if k == c.KEY_RIGHT else -1)) % len(USAGE_TABS), sel=0, off=0)
            elif k in (c.KEY_UP, c.KEY_DOWN):
                st["sel"] += 1 if k == c.KEY_DOWN else -1
            elif k in (c.KEY_PPAGE, c.KEY_NPAGE):
                st["sel"] += (st.get("visible") or 1) * (1 if k == c.KEY_NPAGE else -1)
            elif k == c.KEY_HOME:
                st["sel"] = 0
            elif k == c.KEY_END:
                st["sel"] = len(rows) - 1
            st["sel"] = max(0, st["sel"])

    def level_attr(self, pct):
        """Green, yellow or red for a share of a budget, by the thresholds of the settings."""
        try:
            warn, crit = float(self.cfg.get("warn") or 50), float(self.cfg.get("crit") or 80)
        except (TypeError, ValueError):
            warn, crit = 50.0, 80.0
        return self.attr("red" if pct >= crit else "yellow" if pct >= warn else "green")

    def draw_usage(self, h, w):
        """The Usage view, between the header and the footer: the cards, the sub-tabs, the list and the details of
        the picked row (on a narrow terminal, on the message line instead)."""
        st = self.uv
        hist, rows, sel = st["history"], st["rows"], st["sel"]
        dim, bold = self.attr(None, "dim"), self.attr(None, "bold")
        st["hits"] = []
        now = time.time()
        compact = h < 22
        y = 2 if compact else 3
        cw = (w - 2) // 3
        for i, (period, name) in enumerate((("today", _("Today", "Aujourd'hui")), ("week", _("This week", "Cette semaine")),
                                            ("month", _("This month", "Ce mois")))):
            x = 2 + i * cw
            v, budget = spent(hist, period, now), budget_for(self.cfg, period)
            self.put(y, x, clip(name, cw - 2), dim)
            end = x + self.put(y + 1, x, clip(f"${v:.2f}", cw - 2), bold)
            if budget:
                self.put(y + 1, end, clip(_(f" of {fmt_money(budget)}", f" sur {fmt_money(budget)}"), max(0, x + cw - 2 - end)), dim)
                pct = v / budget * 100
                gw = max(4, min(20, cw - 7))
                fill = min(gw, round(min(pct, 100) / 100 * gw))
                a = self.level_attr(pct)
                self.put(y + 2, x, "▰" * fill, a)
                self.put(y + 2, x + fill, "▱" * (gw - fill), dim)
                self.put(y + 2, x + gw + 1, f"{pct:.0f}%", a)
        ty = y + (3 if compact else 4)
        x = 2
        for i, name in enumerate((_("Days", "Jours"), _("Projects", "Projets"), _("Models", "Modèles"))):
            a = self.attr("claude", "bold") | self.c.A_REVERSE if i == st["tab"] else dim
            width = self.put(ty, x, f" {name} ", a)
            st["hits"].append((ty, x, x + width, ("tab", i)))
            x += width + 1
        spent_days = [v for _d, v in usage_days(hist, now, self.USAGE_DAYS)]
        total, working = sum(spent_days), sum(1 for v in spent_days if v > 0)
        right = _(f"last {self.USAGE_DAYS} days · ${total:.2f}", f"{self.USAGE_DAYS} derniers jours · ${total:.2f}")
        if working:
            right += _(f" · ${total / working:.2f} a working day", f" · ${total / working:.2f} par jour travaillé")
        if text_width(right) <= w - 3 - x:
            self.put(ty, w - 2 - text_width(right), right, dim)
        wide = w >= 90 and bool(rows)
        lw = w - 44 if wide else w
        self.put(ty + 1, 0, "─" * lw, dim)
        if wide:
            self.put(ty + 1, lw + 2, "─" * (w - lw - 2), dim)
        top = ty + 2
        visible = max(1, h - 4 - top)  # a row under the list: the scroll mark and the budget's
        st["visible"] = visible
        if not rows:
            empty = _("No spending in the last 28 days.", "Aucune dépense ces 28 derniers jours.") if hist["days"] else \
                _("No usage yet: ccbar notes what your sessions spend each time Claude Code renders the status line.",
                  "Pas encore d'usage : ccbar note ce que tes sessions dépensent à chaque rendu de la status line.")
            for r, part in enumerate(wrap_words(empty, max(10, w - 6))[:visible]):
                self.put(top + r, 2, part, dim)
            return
        self.draw_usage_list(top, visible, lw, rows, sel)
        if wide:
            self.draw_usage_details(top, h - 4, lw + 2, w)
        elif not self.msg:
            self.put(h - 3, 1, fit(self.usage_summary(), w - 2), dim)

    def draw_usage_list(self, top, visible, lw, rows, sel):
        st = self.uv
        dim = self.attr(None, "dim")
        days = st["tab"] == 0
        off = st["off"]
        if sel < off:
            off = sel
        if sel >= off + visible:
            off = sel - visible + 1
        off = st["off"] = max(0, min(off, len(rows) - visible))
        labw = min(max(text_width(label) for _k, label, _v in rows), max(8, lw // 3))
        bx = 2 + labw + (3 if days else 2)
        amount_end = lw - 7  # the amounts end there, right-aligned
        bw = max(1, amount_end - 9 - bx)
        budget = budget_for(self.cfg, "today") if days else 0
        scale = bw / max([v for _k, _l, v in rows] + [budget, 0.01])
        line_x = bx + min(bw, round(budget * scale)) if budget else None
        today = datetime.date.fromtimestamp(time.time())
        for r, (key, label, v) in enumerate(rows[off:off + visible]):
            y, on = top + r, off + r == sel
            st["hits"].append((y, 0, lw, off + r))
            if on:
                self.put(y, 0, "❯", self.attr("claude", "bold"))
            strong = on or (days and key == today)
            self.put(y, 2, fit_start(label, labw) if st["tab"] == 1 else fit(label, labw),
                     self.attr(None, "bold") if strong else dim if days else 0)
            bar = max(1, round(v * scale)) if v > 0 else 0
            if bar:
                self.put(y, bx, "█" * min(bar, bw), self.attr(None, "bold") if on else self.attr("claude"))
            if line_x is not None and bar < line_x - bx + 1:
                self.put(y, line_x, "┆", self.attr("yellow"))
            amount = f"${v:.2f}" if v > 0 else "·"
            self.put(y, amount_end - text_width(amount), amount, self.attr(None, "bold") if on else 0 if v > 0 else dim)
        y = top + min(visible, len(rows) - off)
        if len(rows) > visible:
            mark = _(f"{off + 1}-{off + visible} of {len(rows)}", f"{off + 1}-{off + visible} sur {len(rows)}")
            mark += " ↓" if off + visible < len(rows) else " ↑" if off else ""
            self.put(y, 2, mark, dim)
        if line_x is not None:
            self.put(y, line_x, clip("└ " + _(f"budget {fmt_money(budget)}", f"budget {fmt_money(budget)}"), max(0, lw - line_x)),
                     self.attr("yellow"))

    def usage_detail(self):
        """The picked row's details: (title, [(text, attr)] summary, [(heading, [(name, cost)], bar color, the cost
        of a full bar)])."""
        st = self.uv
        hist = st["history"]
        key, label, v = st["rows"][st["sel"]]
        if st["tab"] == 0:
            day = key.isoformat()
            budget = budget_for(self.cfg, "today")
            summary = [(f"${v:.2f}", self.attr(None, "bold"))]
            if budget and v:
                summary.append((_(f" · {v / budget * 100:.0f}% of the day's budget", f" · {v / budget * 100:.0f} % du budget du jour"),
                                self.attr(None, "dim")))
            return label, summary, [(_("Projects", "Projets"), [(short_home(n), c) for n, c in usage_split(hist, "projects", day)],
                                     "claude", v), (_("Models", "Modèles"), usage_split(hist, "models", day), "blue", v)]
        group = USAGE_TABS[st["tab"]]
        scope = {"project" if group == "projects" else "model": key}
        total = sum(c for _k, _l, c in st["rows"])
        summary = [(f"${v:.2f}", self.attr(None, "bold")),
                   (_(f" over {self.USAGE_DAYS} days · {v / total * 100:.0f}% of all",
                      f" en {self.USAGE_DAYS} jours · {v / total * 100:.0f} % du total"), self.attr(None, "dim"))]
        now = time.time()
        periods = [(_("Today", "Aujourd'hui"), spent(hist, "today", now, **scope)),
                   (_("This week", "Cette semaine"), spent(hist, "week", now, **scope)),
                   (_("This month", "Ce mois"), spent(hist, "month", now, **scope))]
        days = [(day_label(d), c) for d, c in usage_item_days(hist, group, key, now, self.USAGE_DAYS)]
        return label, summary, [("", periods, None, 0), (_("Days", "Jours"), days, "claude", max([c for _d, c in days] + [0]))]

    def usage_summary(self):
        """The picked row's details in one line, for a terminal too narrow for its pane."""
        title, summary, parts = self.usage_detail()
        out = title + " · " + "".join(t for t, _a in summary).lstrip(" ·")
        for heading, items, _color, _full in parts:
            if items:
                out += " · " + ", ".join(f"{name} ${c:.2f}" for name, c in items[:3])
        return out

    def draw_usage_details(self, top, bottom, x0, x1):
        """The pane on the right: the picked day split by project and by model; or the picked project or model,
        its periods and its days. Then the keys."""
        dim = self.attr(None, "dim")
        title, summary, parts = self.usage_detail()
        self.pane_title(top, x0, x1, fit(title, x1 - x0 - 6))
        width = x1 - x0 - 4
        x = x0 + 2
        y = top + 1
        xx = x
        for text, a in summary:
            xx += self.put(y, xx, clip(text, max(0, x + width - xx)), a)
        foot = 3  # a blank row, g, the csv
        y += 2
        if not any(items for _h, items, _c, _f in parts):
            self.put(y, x, fit(_("Nothing spent that day.", "Rien de dépensé ce jour-là.") if summary[0][0] == "$0.00" else
                               _("No split by project or model recorded for that day.",
                                 "Aucune répartition par projet ou modèle notée ce jour-là."), width), dim)
            y += 2
        nw = min(16, max([text_width(n) for _h, items, color, _f in parts if color for n, _c in items] + [8]))
        bw = max(0, min(14, width - nw - 12))
        for heading, items, color, full in parts:
            if not items or y >= bottom - foot:
                continue
            if heading:
                self.put(y, x, heading, self.attr("claude", "bold"))
                y += 1
            room = bottom - 2 - y  # the last rows: a blank one, g and the csv
            shown = items if len(items) <= room else items[:max(0, room - 1)]
            namew = nw if color else min(20, max(text_width(n) for n, _c in items))
            for name, c in shown:
                self.put(y, x, fit_start(name, namew) if "/" in name else fit(name, namew), 0 if color else dim)
                if color and bw:
                    self.put(y, x + nw + 1, "█" * max(1, min(bw, round(c / (full or c) * bw))), self.attr(color))
                amount = f"${c:.2f}"
                self.put(y, x + width - 2 - text_width(amount), amount, dim if color else self.attr(None, "bold"))
                y += 1
            if len(shown) < len(items):
                self.put(y, x, _(f"… {len(items) - len(shown)} more", f"… {len(items) - len(shown)} de plus"), dim)
                y += 1
            y += 1
        y = min(y, bottom - 1)
        if y > top + 1:
            n = self.put(y, x, "g", self.attr("claude", "bold"))
            n += 1 + self.put(y, x + n + 1, clip(_("set the budgets", "régler les budgets"), width - n - 1), dim)
            self.uv["hits"].append((y, x, x + n, "g"))
            n = self.put(y + 1, x, "ccbar usage --csv")
            self.put(y + 1, x + n + 1, clip(_("exports it all", "exporte tout"), max(0, width - n - 1)), dim)
