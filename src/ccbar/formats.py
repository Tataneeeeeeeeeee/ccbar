"""The status line for other bars: ccbar render --format tmux|waybar|polybar|plain.

The quotas, what you spent today or the session's context also matter outside Claude Code: in tmux's status line,
in waybar or polybar. These commands render your layout (or a preset) with the last input Claude Code sent, as the
editor's preview does, and turn its terminal colors into the bar's own markup. They never read the standard input:
a bar runs them on its own, with nothing to send. A line's three zones are put one after the other, since a bar
has no terminal width to spread them over, and a rule that fills the line is left out."""

import json
import os
import re
import sys

from .i18n import _, _n
from .presets import apply_layout, read_preset
from .project import effective_config, session_folder
from .render import is_fill, load_last_input, render_text, sample_data
from .style import XTERM16, ZONES, xterm_hex


BAR_FORMATS = ("tmux", "waybar", "polybar", "plain")

CODES = re.compile(r"\033\[([0-9;]*)m|\033\]8;;[^\a\033]*(?:\a|\033\\)")


def spans(line):
    """[(text, fg, bg, bold, dim)] of a line with ANSI colors; fg and bg are #rrggbb, or None for the terminal's
    own. Links are dropped (their text stays)."""
    out, fg, bg, bold, dim, pos = [], None, None, False, False, 0
    for m in CODES.finditer(line):
        if m.start() > pos:
            out.append((line[pos:m.start()], fg, bg, bold, dim))
        pos = m.end()
        if m.group(1) is None:  # a link
            continue
        params = [int(p) if p.isdigit() else 0 for p in m.group(1).split(";")]
        i = 0
        while i < len(params):
            p = params[i]
            if p == 0:
                fg, bg, bold, dim = None, None, False, False
            elif p == 1:
                bold = True
            elif p == 2:
                dim = True
            elif p == 22:
                bold = dim = False
            elif 30 <= p <= 37 or 90 <= p <= 97:
                fg = XTERM16[p - 30 if p < 90 else p - 82]
            elif 40 <= p <= 47 or 100 <= p <= 107:
                bg = XTERM16[p - 40 if p < 100 else p - 92]
            elif p == 39:
                fg = None
            elif p == 49:
                bg = None
            elif p in (38, 48):
                if params[i + 1:i + 2] == [5] and i + 2 < len(params):
                    color, i = xterm_hex(params[i + 2]), i + 2
                elif params[i + 1:i + 2] == [2] and i + 4 < len(params):
                    color, i = "#{:02x}{:02x}{:02x}".format(*params[i + 2:i + 5]), i + 4
                else:
                    color = None
                if p == 38:
                    fg = color
                else:
                    bg = color
            i += 1
    if pos < len(line):
        out.append((line[pos:], fg, bg, bold, dim))
    merged = []
    for span in out:
        if not span[0]:
            continue
        if merged and (span[1:] == merged[-1][1:] or (not span[0].strip() and span[2] == merged[-1][2])):
            merged[-1] = (merged[-1][0] + span[0],) + merged[-1][1:]  # blanks need no color of their own
        else:
            merged.append(span)
    return merged


def to_plain(line):
    return "".join(s[0] for s in spans(line))


def to_tmux(line):
    """tmux's style markup: #[fg=#rrggbb,bold]text#[default]; a # of the text is doubled."""
    out = []
    for text, fg, bg, bold, dim in spans(line):
        style = [f"fg={fg}" if fg else "fg=default", f"bg={bg}" if bg else "bg=default"]
        style += ["bold"] if bold else ["nobold"]
        style += ["dim"] if dim else ["nodim"]
        out.append(f"#[{','.join(style)}]{text.replace('#', '##')}")
    return "".join(out) + ("#[default]" if out else "")


def to_polybar(line):
    """polybar's format tags: %{F#rrggbb}text%{F-}; a dim text is drawn half transparent, a % is doubled."""
    out = []
    for text, fg, bg, _bold, dim in spans(line):
        text = text.replace("%", "%%")
        if fg and dim:
            fg = "#80" + fg[1:]  # polybar reads #aarrggbb
        elif dim:
            fg = "#80ffffff"
        if bg:
            text = f"%{{B{bg}}}{text}%{{B-}}"
        if fg:
            text = f"%{{F{fg}}}{text}%{{F-}}"
        out.append(text)
    return "".join(out)


def to_pango(line):
    """Pango markup, which waybar shows: <span foreground="#rrggbb">text</span>."""
    out = []
    for text, fg, bg, bold, dim in spans(line):
        text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        attrs = []
        if fg:
            attrs.append(f'foreground="{fg}"')
        if bg:
            attrs.append(f'background="{bg}"')
        if bold:
            attrs.append('weight="bold"')
        if dim:
            attrs.append('alpha="60%"')
        out.append(f"<span {' '.join(attrs)}>{text}</span>" if attrs else text)
    return "".join(out)


def flat_layout(cfg):
    """The layout with each line's zones one after the other in its left zone, without the rules that fill a
    line: a bar has no width to spread them over."""
    lines = []
    for line in cfg.get("lines") or []:
        items = [i for z in ZONES for i in (line.get(z) or []) if isinstance(i, dict) and not is_fill(i)]
        lines.append({"left": items, "center": [], "right": []})
    return dict(cfg, lines=lines)


def quota_level(data, cfg):
    """(the highest of the 5-hour and weekly quotas and the context, in %; ok, warn or crit by the thresholds)."""
    values = []
    for path in ("rate_limits.five_hour.used_percentage", "rate_limits.seven_day.used_percentage",
                 "context_window.used_percentage"):
        node = data
        for key in path.split("."):
            node = node.get(key) if isinstance(node, dict) else None
        if isinstance(node, (int, float)):
            values.append(float(node))
    if not values:
        return None, "ok"
    top = max(values)
    level = "crit" if top >= float(cfg.get("crit") or 80) else "warn" if top >= float(cfg.get("warn") or 50) else "ok"
    return top, level


def parse_format_args(args):
    opts = {"format": None, "preset": None, "line": None, "width": None, "sample": False, "join": "  "}
    it = iter(args)
    for a in it:
        key, _sep, value = a.partition("=")
        if key in ("--format", "--preset", "--line", "--width", "--join"):
            value = value if _sep else next(it, None)
            if value is None:
                raise ValueError(_("{option} needs a value", option=key))
            opts[key[2:]] = value
        elif a in ("-s", "--sample"):
            opts["sample"] = True
        else:
            raise ValueError(_("unknown option '{option}'", option=a))
    if opts["format"] not in BAR_FORMATS:
        raise ValueError(_("--format: one of {formats}", formats=", ".join(BAR_FORMATS)))
    for key in ("line", "width"):
        if opts[key] is not None:
            if not str(opts[key]).isdigit() or int(opts[key]) < 1:
                raise ValueError(_("{option} needs a number from 1", option="--" + key))
            opts[key] = int(opts[key])
    return opts


def format_output(opts):
    """What ccbar render --format prints."""
    sample = opts["sample"]
    if sample:
        data = sample_data()
        raw = json.dumps(data)
    else:
        data, raw = load_last_input()
        if not isinstance(data, dict):  # Claude Code never ran ccbar: what needs no session shows (the clock…)
            data, raw = {}, ""
    cfg = effective_config(session_folder(data))[0]
    if opts["preset"]:
        cfg = apply_layout(cfg, read_preset(opts["preset"]))
    if opts["width"]:
        cfg["width"] = opts["width"]
    else:
        cfg = dict(flat_layout(cfg), width=1000)
    if opts["line"]:
        lines = cfg.get("lines") or []
        if opts["line"] > len(lines):
            raise ValueError(_n("the layout has {n} line", "the layout has {n} lines", len(lines)))
        cfg["lines"] = [lines[opts["line"] - 1]]
    old = os.environ.pop("NO_COLOR", None)  # the bar's markup, not the terminal's, decides the colors
    try:
        rows = [r for r in render_text(data, cfg, raw, sample).split("\n") if to_plain(r).strip()]
    finally:
        if old is not None:
            os.environ["NO_COLOR"] = old
    rows = [r.replace("\u2800", " ").rstrip() for r in rows]  # the blank that keeps Claude Code's rows in place
    convert = {"tmux": to_tmux, "polybar": to_polybar, "plain": to_plain, "waybar": to_pango}[opts["format"]]
    if opts["format"] == "plain" and not opts["line"]:
        return "".join(to_plain(r) + "\n" for r in rows)
    text = opts["join"].join(convert(r) for r in rows)
    if opts["format"] != "waybar":
        return text + "\n" if text else ""
    pct, level = quota_level(data, cfg)
    out = {"text": text, "tooltip": "\n".join(to_pango(r) for r in rows), "class": level}
    if pct is not None:
        out["percentage"] = round(pct)
    return json.dumps(out, ensure_ascii=False) + "\n"


def cmd_render_format(args):
    """ccbar render --format FORMAT [--preset NAME] [--line N] [--width N] [--sample]."""
    sys.stdout.write(format_output(parse_format_args(args)))


# ---- an image of the status line: ccbar export FILE.svg

SVG_FONT = "'JetBrains Mono', 'DejaVu Sans Mono', Menlo, Consolas, monospace"
SVG_SIZE = 14  # px: a cell is 0.6 of it wide (monospace fonts), a row 1.45 of it high
SVG_PAD = 16


def light_theme(theme):
    """Whether a theme is made for a light terminal: its text color (white) is dark."""
    from .style import hex_rgb, theme_palette  # here, not at the top: style is loaded by then
    text = hex_rgb(theme_palette(theme or "none").get("white") or "") or (229, 229, 229)
    return sum(text) / 3 < 128


def xml(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def to_svg(rows, light=False):
    """An SVG picture of rows with ANSI colors, as a terminal draws them: a cell per column, the backgrounds as
    rectangles, on the terminal's own background (light or dark)."""
    from .helpers import text_width  # here, not at the top: helpers is loaded by then
    back, fore = ("#fafafa", "#383a42") if light else ("#1e1e2e", "#cdd6f4")
    cw, lh = SVG_SIZE * 0.6, round(SVG_SIZE * 1.45)
    columns = max([sum(text_width(s[0]) for s in spans(r)) for r in rows] + [1])
    width, height = round(columns * cw + 2 * SVG_PAD), len(rows) * lh + 2 * SVG_PAD
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'viewBox="0 0 {width} {height}" font-family="{xml(SVG_FONT)}" font-size="{SVG_SIZE}">',
           f'<rect width="{width}" height="{height}" rx="8" fill="{back}"/>']
    for k, r in enumerate(rows):
        y = SVG_PAD + k * lh
        col, texts = 0, []
        for text, fg, bg, bold, dim in spans(r):
            w = text_width(text)
            x = SVG_PAD + col * cw
            if bg:
                out.append(f'<rect x="{x:.1f}" y="{y}" width="{w * cw:.1f}" height="{lh}" fill="{bg}"/>')
            if text.strip():
                attrs = f' fill="{fg or fore}"' + (' font-weight="bold"' if bold else "") + \
                    (' fill-opacity="0.6"' if dim else "")
                texts.append(f'<tspan x="{x:.1f}"{attrs}>{xml(text)}</tspan>')
            col += w
        if texts:
            out.append(f'<text y="{y + lh * 0.72:.1f}" xml:space="preserve">' + "".join(texts) + "</text>")
    out.append("</svg>")
    return "\n".join(out) + "\n"


def image_options(args):
    opts = {"path": None, "layout": None, "theme": None, "width": 92, "live": False}
    it = iter(args)
    for a in it:
        key, has, value = a.partition("=")
        if key in ("--theme", "--width"):
            value = value if has else next(it, None)
            if value is None:
                raise ValueError(_("{option} needs a value", option=key))
            opts[key[2:]] = value
        elif a == "--live":
            opts["live"] = True
        elif a.startswith("-"):
            raise ValueError(_("unknown option '{option}'", option=a))
        elif opts["path"] is None:
            opts["path"] = a
        elif opts["layout"] is None:
            opts["layout"] = a
        else:
            raise ValueError(_("usage: ccbar export FILE.svg [PRESET|FILE] [--theme NAME] [--width N] [--live]"))
    if not str(opts["width"]).isdigit() or not 20 <= int(opts["width"]) <= 400:
        raise ValueError(_("--width takes a number of columns, from 20 to 400"))
    opts["width"] = int(opts["width"])
    return opts


def export_image(args):
    """ccbar export FILE.svg: a picture of your status line (or a preset's), with the sample data unless --live.
    The sample's picture shows your commands and Python elements as ‹cmd› and ‹py›: what they print is yours."""
    from .config import load_config, write_text  # here, not at the top: config is loaded by then
    from .share import without_commands
    from .style import all_themes, theme_names, typed_theme
    opts = image_options(args)
    cfg = load_config()
    if opts["layout"]:
        cfg = apply_layout(cfg, read_preset(opts["layout"]))
    elif not opts["live"]:
        cfg = effective_config(os.getcwd())[0]
    if opts["theme"] is not None:
        theme = typed_theme(opts["theme"])
        if theme not in all_themes():
            raise ValueError(_("no theme named '{theme}' (themes: {themes})", theme=theme, themes=theme_names()))
        cfg["theme"] = theme
    data, raw = (None, "") if not opts["live"] else load_last_input()
    sample = not isinstance(data, dict)
    if sample:
        data = sample_data()
        raw = json.dumps(data)
        cfg = dict(cfg, lines=without_commands(cfg)["lines"])
    cfg["width"] = opts["width"]
    old = os.environ.pop("NO_COLOR", None)  # a picture keeps its colors
    try:
        rows = [r.replace("\u2800", " ") for r in render_text(data, cfg, raw, sample).rstrip("\n").split("\n")]
    finally:
        if old is not None:
            os.environ["NO_COLOR"] = old
    path = os.path.abspath(os.path.expanduser(opts["path"]))
    write_text(path, to_svg(rows, light_theme(cfg.get("theme"))))
    print("✓ " + _("picture of the status line written to {path}", path=path)
          + ("" if not sample else " " + _("(sample data)")))
