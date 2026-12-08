"""Render ANSI terminal output to a PNG, like a terminal window.

  python3 tools/screenshot.py OUT.png COLUMNS < output.ansi

tools/screenshots.py uses it to make every screenshot of the docs and the gallery.

Needs pyte, Pillow and fontTools, and the DejaVu fonts (CCBAR_FONT_DIR to point at them).
"""
import os
import sys

import pyte
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

S = 2  # drawn at 2x
FONT_DIRS = [os.environ.get("CCBAR_FONT_DIR", ""), "/usr/share/fonts/TTF", "/usr/share/fonts/truetype/dejavu",
             "/Library/Fonts", os.path.expanduser("~/Library/Fonts")]


def font_file(name):
    for d in FONT_DIRS:
        if d and os.path.exists(os.path.join(d, name)):
            return os.path.join(d, name)
    sys.exit(f"screenshot: {name} not found (install the DejaVu fonts or set CCBAR_FONT_DIR)")


FS = 15 * S
MONO = font_file("DejaVuSansMono.ttf")
CMAP = set(TTFont(MONO).getBestCmap())
FONTS = {(False, False): ImageFont.truetype(MONO, FS),
         (True, False): ImageFont.truetype(font_file("DejaVuSansMono-Bold.ttf"), FS),
         (False, True): ImageFont.truetype(font_file("DejaVuSans.ttf"), FS),
         (True, True): ImageFont.truetype(font_file("DejaVuSans-Bold.ttf"), FS)}
ASC, DESC = FONTS[(False, False)].getmetrics()
CW, CH = round(FONTS[(False, False)].getlength("M")), ASC + DESC
BG, FG = (30, 33, 39), (220, 223, 228)
LIGHT_BG, LIGHT_FG = (248, 248, 245), (56, 58, 66)  # a light terminal, for the themes made for one
PALETTE = {
    "black": (92, 99, 112), "red": (224, 108, 117), "green": (152, 195, 121), "brown": (229, 192, 123),
    "blue": (97, 175, 239), "magenta": (198, 120, 221), "cyan": (86, 182, 194), "white": (220, 223, 228),
    "brightblack": (127, 132, 142), "brightred": (240, 128, 136), "brightgreen": (170, 210, 140),
    "brightbrown": (240, 205, 140), "brightblue": (120, 190, 245), "brightmagenta": (210, 140, 230),
    "brightcyan": (110, 200, 210), "brightwhite": (240, 240, 240),
}


class Screen(pyte.Screen):
    """pyte ignores SGR 2 (dim): it is kept as 'blink', which nothing else uses."""

    def select_graphic_rendition(self, *attrs, **kw):
        out, i = [], 0
        while i < len(attrs):
            if attrs[i] in (38, 48) and i + 1 < len(attrs):  # extended colors: their parameters untouched
                n = 3 if attrs[i + 1] == 5 else 5
                out += attrs[i:i + n]
                i += n
                continue
            out.append(5 if attrs[i] == 2 else (25 if attrs[i] == 22 else attrs[i]))
            i += 1
        return super().select_graphic_rendition(*out, **kw)

    # ncurses scrolls a region with SU / SD (CSI n S, CSI n T), which pyte lacks: Stream feeds them here.
    def scroll_up(self, count=None, *_args, **_kw):
        y, x = self.cursor.y, self.cursor.x
        self.cursor.y = self.margins.bottom if self.margins else self.lines - 1
        for _ in range(count or 1):
            self.index()
        self.cursor.y, self.cursor.x = y, x

    def scroll_down(self, count=None, *_args, **_kw):
        y, x = self.cursor.y, self.cursor.x
        self.cursor.y = self.margins.top if self.margins else 0
        for _ in range(count or 1):
            self.reverse_index()
        self.cursor.y, self.cursor.x = y, x


class Stream(pyte.ByteStream):
    csi = dict(pyte.ByteStream.csi, S="scroll_up", T="scroll_down")


def color(name, default):
    if name == "default":
        return default
    if name in PALETTE:
        return PALETTE[name]
    try:
        return tuple(int(name[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        return default


def mix(a, b, t):
    return tuple(round(x * (1 - t) + y * t) for x, y in zip(a, b))


def screenshot(text, cols, out, light=False):
    """ANSI text (a preview) to a PNG, as tall as its rows; light: in a light terminal."""
    text = text.rstrip("\n").replace("\r\n", "\n").replace("\n", "\r\n")
    screen = Screen(cols, text.count("\r\n") + 2)
    pyte.ByteStream(screen).feed(text.encode())
    rows = max([y + 1 for y in range(screen.lines)
                if "".join(screen.buffer[y][x].data for x in range(cols)).strip()] or [1])
    draw(screen, rows, out, light)


def draw(screen, rows, out, light=False):
    """The first `rows` rows of a pyte screen to a PNG, in a terminal window (light: a light one)."""
    back, fore = (LIGHT_BG, LIGHT_FG) if light else (BG, FG)
    cols = screen.columns
    pad, bar = 22 * S, 30 * S
    w, h = cols * CW + 2 * pad, rows * CH + 2 * pad + bar
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=12 * S, fill=back + (255,),
                        outline=(200, 200, 196, 255) if light else (58, 62, 72, 255), width=S)
    for i, c in enumerate([(255, 95, 87), (254, 188, 46), (40, 200, 64)]):
        cx, cy = pad + i * 20 * S, 16 * S
        d.ellipse([cx - 6 * S, cy - 6 * S, cx + 6 * S, cy + 6 * S], fill=c)
    top = bar + pad - 6 * S
    for y in range(rows):
        for x in range(cols):
            ch = screen.buffer[y][x]
            fg, bg = color(ch.fg, fore), color(ch.bg, back)
            if ch.reverse:
                fg, bg = bg, fg
            if ch.blink:
                fg = mix(fg, bg, 0.45)
            px, py = pad + x * CW, top + y * CH
            if bg != back:
                d.rectangle([px, py, px + CW, py + CH], fill=bg)
            if ch.data and ch.data != " ":
                font = FONTS[(bool(ch.bold), ord(ch.data[0]) not in CMAP)]
                d.text((px, py + ASC), ch.data, font=font, fill=fg, anchor="ls")
            if ch.underscore:  # under the baseline, as wide as the cell, like a terminal
                uy = py + ASC + 2 * S
                d.rectangle([px, uy, px + CW - 1, uy + S - 1], fill=fg)
    img.save(out, optimize=True)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    screenshot(sys.stdin.read(), int(sys.argv[2]), sys.argv[1])
