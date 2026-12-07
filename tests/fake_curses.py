"""A fake curses screen for driving ccbar's editor in tests, without a terminal.

FakeScreen records what is drawn in a character grid (with the attributes of each cell) and hands the
editor keys from a list; when the list runs out it raises OutOfKeys, which ends the editor's loop. A key of
several characters that starts with esc ("\x1b[F") is an escape sequence curses does not decode: get_wch hands
esc, then its characters, as curses does.
"""
import curses as _curses

from .helpers import ccbar

K = _curses  # key codes: K.KEY_UP, K.KEY_SRIGHT...
ENTER, ESC = "\n", "\x1b"


class OutOfKeys(Exception):
    pass


class FakeCurses:
    """Stands in for the curses module: real constants, no terminal."""

    error = _curses.error
    COLORS = 256
    COLOR_PAIRS = 256

    def __getattr__(self, name):  # KEY_*, A_* constants
        return getattr(_curses, name)

    def has_colors(self):
        return True

    def start_color(self):
        pass

    def use_default_colors(self):
        pass

    def init_pair(self, n, fg, bg):
        pass

    def color_pair(self, n):
        return n << 8

    def curs_set(self, visible):
        pass

    def def_prog_mode(self):  # the screen put aside (endwin) while a program has the terminal
        pass

    def endwin(self):
        pass

    def mousemask(self, mask):
        self.mask = mask
        return mask, 0

    def mouseinterval(self, ms):
        pass

    def getmouse(self):
        if MOUSE.event is None:
            raise _curses.error("no mouse event")
        return MOUSE.event


class MOUSE:
    event = None  # the (id, x, y, z, bstate) the editor gets next from getmouse()


def click(x, y, double=False):
    """A key for FakeScreen: a click (or double-click) at x, y."""
    return ("mouse", (0, x, y, 0, _curses.BUTTON1_DOUBLE_CLICKED if double else _curses.BUTTON1_CLICKED))


def drag(x0, y0, x1, y1):
    """Keys for FakeScreen: the button pressed at x0, y0, then released at x1, y1."""
    return [("mouse", (0, x0, y0, 0, _curses.BUTTON1_PRESSED)), ("mouse", (0, x1, y1, 0, _curses.BUTTON1_RELEASED))]


def wheel(down=True):
    return ("mouse", (0, 0, 0, 0, getattr(_curses, "BUTTON5_PRESSED", 0x200000) if down else _curses.BUTTON4_PRESSED))


class FakeScreen:
    def __init__(self, rows, cols, keys):
        self.rows, self.cols = rows, cols
        self.keys = list(keys)
        self.sent, self.no_wait = [], False  # the rest of an escape sequence (see get_wch); nodelay()
        self.erase()

    def erase(self):
        self.chars = [[" "] * self.cols for _ in range(self.rows)]
        self.attrs = [[0] * self.cols for _ in range(self.rows)]

    def getmaxyx(self):
        return self.rows, self.cols

    def addstr(self, y, x, text, attr=0):
        for ch in text:
            w = ccbar.char_width(ch)
            if x + w > self.cols:
                raise _curses.error("addstr out of the screen")
            if w:
                self.chars[y][x], self.attrs[y][x] = ch, attr
                if w == 2:
                    self.chars[y][x + 1], self.attrs[y][x + 1] = "", attr
            x += w

    def move(self, y, x):
        pass

    def clear(self):
        self.erase()

    def timeout(self, ms):  # get_wch waits at most ms (a key comes after; the list never runs dry while waiting)
        self.waits = getattr(self, "waits", []) + [ms]

    def refresh(self):
        pass

    def clearok(self, flag):  # the next refresh draws every cell again
        self.repaints = getattr(self, "repaints", 0) + bool(flag)

    def keypad(self, flag):
        pass

    def nodelay(self, flag):
        self.no_wait = flag

    def get_wch(self):
        if self.sent:
            return self.sent.pop(0)
        if self.no_wait:  # nothing is waiting: a key comes later
            raise _curses.error("no input")
        if not self.keys:
            raise OutOfKeys
        k = self.keys.pop(0)
        if isinstance(k, tuple) and k[0] == "mouse":
            MOUSE.event = k[1]
            return _curses.KEY_MOUSE
        if isinstance(k, str) and len(k) > 1 and k[0] == "\x1b":  # a sequence curses does not decode: esc, then
            self.sent = list(k[1:])                                 # its characters, already waiting
            return k[0]
        return k

    # -- reading the screen
    def text(self):
        return "\n".join("".join(row).rstrip() for row in self.chars)

    def highlighted(self, header=False):
        """Text drawn in reverse video (the selected element), row by row; the header's (its active tab) only
        when asked."""
        out = []
        for row, attrs in list(zip(self.chars, self.attrs))[0 if header else 1:]:
            s = "".join(ch for ch, a in zip(row, attrs) if a & _curses.A_REVERSE).strip()
            if s:
                out.append(s)
        return out
