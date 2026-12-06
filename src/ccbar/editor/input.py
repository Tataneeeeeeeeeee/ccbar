"""Keys, escape sequences and the mouse; prompts and confirmations."""

from ..elements import MODULES
from ..helpers import clip
from ..i18n import _
from ..style import ZONES


class InputMixin:
    # -- input
    def key(self):
        if self.pending is not None:
            k, self.pending = self.pending, None
            return k
        try:
            k = self.scr.get_wch()
        except self.c.error:
            return None
        if k == "\x1b":
            return self.escape()
        if k == self.c.KEY_MOUSE:
            self.mouse = self.read_mouse()
            if self.mouse is None:
                return None
        return k

    # Keys as terminals send them, for when curses does not decode them: its terminfo entry for $TERM lists
    # another sequence (End is ESC [ F or ESC [ 4 ~ in many terminals, ESC O F in xterm's entry).
    ESCAPES = {"A": "KEY_UP", "B": "KEY_DOWN", "C": "KEY_RIGHT", "D": "KEY_LEFT", "H": "KEY_HOME", "F": "KEY_END",
               "1~": "KEY_HOME", "7~": "KEY_HOME", "4~": "KEY_END", "8~": "KEY_END", "3~": "KEY_DC",
               "5~": "KEY_PPAGE", "6~": "KEY_NPAGE"}

    def escape(self):
        """The key that starts with esc. curses hands a sequence it does not know as esc, then its characters, all
        already waiting; a lone esc has nothing behind it. So: esc, the key of a sequence (ESCAPES), or None for
        any other sequence, which no screen handles (read as esc, it closed the view or quit the editor)."""
        seq = ""
        self.scr.nodelay(True)
        try:
            while len(seq) < 16:
                try:
                    k = self.scr.get_wch()
                except self.c.error:
                    break
                if k == self.c.KEY_MOUSE:
                    self.mouse = self.read_mouse()
                if not isinstance(k, str) or not seq and k not in ("[", "O"):  # alt+key, or esc then a key: esc,
                    self.pending = k                                           # then that key
                    break
                seq += k
                if len(seq) > 1 and "@" <= k <= "~" and (seq[0] == "[" or len(seq) == 2):  # its last character
                    return getattr(self.c, self.ESCAPES.get(seq[1:], ""), None)
        finally:
            self.scr.nodelay(False)
        return None if seq else "\x1b"

    def read_mouse(self):
        """(x, y, kind) of a mouse event: kind is click, double, up or down (the wheel); None for others."""
        c = self.c
        try:
            _id, x, y, _z, b = c.getmouse()
        except c.error:
            return None
        if b & c.BUTTON4_PRESSED:
            kind = "up"
        elif b & getattr(c, "BUTTON5_PRESSED", 0x200000):
            kind = "down"
        elif b & c.BUTTON1_DOUBLE_CLICKED:
            kind = "double"
        elif b & c.BUTTON1_CLICKED:
            kind = "click"
        elif b & c.BUTTON1_PRESSED:  # held: maybe a drag, which ends with the release
            kind = "press"
        elif b & c.BUTTON1_RELEASED:
            kind = "release"
        else:
            return None
        return x, y, kind

    def mouse_in_list(self, k, sel, box, top, visible, off, count, value_x=None):
        """A mouse event in a list dialog, as (key, selection): the wheel moves, a click picks a row,
        a double-click is ⏎, a click on a value changes it, a click outside the box closes it."""
        if k != self.c.KEY_MOUSE or not self.mouse:
            return k, sel
        x, y, kind = self.mouse
        by, bx, bh, bw = box
        if kind in ("up", "down"):
            return (self.c.KEY_UP if kind == "up" else self.c.KEY_DOWN), sel
        if not (by <= y < by + bh and bx <= x < bx + bw):
            return "\x1b", sel
        row = off + y - top
        if not (0 <= y - top < visible and row < count):
            return None, sel
        if kind == "double":
            return "\n", row
        if value_x is not None and x >= value_x:
            return self.c.KEY_RIGHT, row
        return None, row

    def on_mouse(self):
        """The main screen: click an element to select it, double-click for its options, drag it to move it,
        wheel between lines."""
        x, y, kind = self.mouse
        if kind in ("up", "down"):
            self.nav("U" if kind == "up" else "D")
            return True
        if kind == "release":
            source, self.drag = self.drag, None
            if source:
                self.drop(source, x, y)
            return True
        tab = [name for x0, x1, name in self.tabs if y == 0 and x0 <= x < x1 and kind in ("click", "double")]
        if tab:
            self.open_view(tab[0])
            return True
        row = [h for h in self.hits if h[0] == y]
        if not row:
            return True
        exact = [h for h in row if h[1] <= x < h[2] and h[3][1] is not None]
        if exact:
            target = exact[0][3]
        else:  # the gutter or between elements: the closest element of that row, or the line
            elements = [h for h in row if h[3][1] is not None]
            target = min(elements, key=lambda h: min(abs(x - h[1]), abs(x - h[2] + 1)))[3] if elements and x >= self.GUTTER \
                else (elements[0][3] if elements else (row[0][3][0], None, None))
        self.sel = list(target)
        self.fix_sel()
        if kind == "press":
            exact_hit = bool(exact)
            self.drag = tuple(self.sel) if exact_hit and self.sel_item() else None
        if kind == "double" and self.sel_item():
            return self.handle("\n")
        return True

    def drop(self, source, x, y):
        """The element at `source`, dragged to (x, y): onto another element, it takes its place; onto the empty
        part of a line, it goes to the zone under the pointer (the end of the left and center zones, the start
        of the right one)."""
        row = [h for h in self.hits if h[0] == y]
        exact = [h[3] for h in row if h[1] <= x < h[2] and h[3][1] is not None]
        if exact:
            li, zone, i = exact[0]
            if (li, zone, i) == tuple(source):
                return
        elif row and x >= self.GUTTER:
            li = row[0][3][0]
            third = max(1, self.canvas_w) / 3
            zone = ZONES[min(2, int((x - self.GUTTER) // third))]
            i = None
        else:
            return
        sli, szone, si = source
        lines = self.lines()
        if not (sli < len(lines) and si < len(lines[sli][szone])):
            return
        self.checkpoint()
        item = lines[sli][szone].pop(si)
        dest = lines[li][zone]
        if i is None:
            i = 0 if zone == "right" else len(dest)
        i = min(i, len(dest))
        dest.insert(i, item)
        self.sel = [li, zone, i]
        self.fix_sel()
        name = MODULES.get(item.get("type"), {}).get("name", item.get("type"))
        self.msg = _(f"{name} moved · u to undo", f"{name} déplacé · u pour annuler")

    @staticmethod
    def is_enter(k):
        return k in ("\n", "\r") or k == 343  # KEY_ENTER

    @staticmethod
    def is_backspace(k):
        return k in ("\x7f", "\b") or k == 263  # KEY_BACKSPACE

    def prompt(self, label, initial=""):
        """A value typed on the message line; None for esc."""
        buf = list(str(initial))
        self.c.curs_set(1)
        try:
            with self.in_context("prompt"):
                while True:
                    self.draw()
                    h, w = self.scr.getmaxyx()
                    self.put(h - 3, 0, " " * w)
                    x = 1 + self.put(h - 3, 1, clip(label, w // 2), self.attr("claude", "bold"))
                    x += self.put(h - 3, x, "› ", self.attr("claude"))
                    x += self.put(h - 3, x, "".join(buf))
                    try:
                        self.scr.move(h - 3, min(x, w - 2))
                    except self.c.error:
                        pass
                    k = self.key()
                    if self.is_enter(k):
                        return "".join(buf)
                    if k == "\x1b":
                        return None
                    if self.is_backspace(k):
                        if buf:
                            buf.pop()
                    elif k == "\x15":  # ctrl-u
                        buf = []
                    elif isinstance(k, str) and k.isprintable():
                        buf.append(k)
        finally:
            self.c.curs_set(0)

    def confirm(self, question):
        self.msg = question + _(" (y/n)", " (o/n)")
        with self.in_context("confirm"):
            self.draw()
            k = self.key()
        self.msg = ""
        return k in ("y", "Y", "o", "O")
