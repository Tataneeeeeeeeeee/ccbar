"""Rendering: the elements of each zone, the layout of the lines at the terminal's width, colors."""

import json
import os
import re
import time

from .elements import METRICS, MODULES, condition_met, fmt_num, level_color, own_levels, rule_min_width
from .helpers import Ctx, clip, segs_width, text_width
from .i18n import _
from .paths import HOME, LAST_INPUT
from .presets import item_name, item_opts
from .style import BLANK, WRAPS, ZONES, ascii_mode, ascii_text, resolve_color, seg


def render_item(ctx, item, fill_width=None):
    mod = MODULES.get(item.get("type"))
    if not mod:
        return None
    o = item_opts(item)
    o["style"] = "" if o.get("style") == "normal" else o.get("style", "")
    o["_fill"] = fill_width
    if not condition_met(ctx, item, o):
        return None
    levels = own_levels(item, o)
    if levels and METRICS[item["type"]][1] == "%":
        o["color"], ctx.levels = "auto", levels  # its own thresholds instead of the global ones
    elif levels:
        try:
            value = METRICS[item["type"]][0](ctx, o)
        except (TypeError, ValueError, ZeroDivisionError):
            value = None
        if value is not None:
            o["color"] = level_color(value, *levels)
    try:
        r = mod["fn"](ctx, o)
    except Exception:
        return None
    finally:
        ctx.levels = None
    if not r:
        return None
    if isinstance(r, str):
        r = [seg(r, ctx.color(o["color"]), o["style"])]
    if o.get("label"):
        r = [seg(o["label"] + " ", None, "dim")] + r
    frame = WRAPS.get(o.get("wrap"))
    if frame:
        fc = ctx.color(o["color"])
        fc = fc if fc not in (None, "auto", "default") else None
        r = [seg(frame[0], fc, "dim")] + r + [seg(frame[1], fc, "dim")]
    pl, pr = int(o.get("pad_left") or 0), int(o.get("pad_right") or 0)
    if pl:
        r = [seg(" " * pl)] + r
    if pr:
        r = r + [seg(" " * pr)]
    bg = o.get("bg")
    if bg and bg not in ("default", "auto"):
        r = [(t, c, s, link, bg) for (t, c, s, link, _bg) in r]
    if ctx.ascii:
        r = [(ascii_text(t), c, s, link, b) for (t, c, s, link, b) in r]
    return r


def joiner(cfg, join):
    if join == "none":
        return None
    if join == "space":
        return seg(" ")
    style = cfg.get("separator_style", "dim")
    text = cfg.get("separator", " | ")
    return seg(ascii_text(text) if ascii_mode(cfg) else text, cfg.get("separator_color"), "" if style == "normal" else style)


def is_break(item):
    return item.get("type") == "newline"


def is_fill(item):
    return item.get("type") == "rule" and not int(item_opts(item).get("width") or 0)


def auto_join(prev, item):
    """Spacing around decoration elements, unless the user picked a link explicitly."""
    if "join" in item:
        return None
    types = (prev.get("type"), item.get("type"))
    if "sep" in types:
        return "none"  # a separator carries its own spaces
    if "deco" in types or "rule" in types:
        return "space"
    return None


def hide_level(item):
    try:
        return max(0, int(item_opts(item).get("hide") or 0))
    except (TypeError, ValueError):
        return 0


def placeholder_name(item):
    name = item_name(item)
    metric = METRICS.get(item.get("type"))
    try:
        threshold = float(item.get("show_from") or 0)
    except (TypeError, ValueError):
        threshold = 0
    name = f"{name} ≥ {fmt_num(threshold)} {metric[1]}" if metric and threshold > 0 else name
    when = str(item.get("when") or "").strip()
    return f"{name} · {_('if')} {when}" if when else name


def _zone_pieces(ctx, cfg, pairs, zone, placeholders, cache):
    pieces, prev = [], None
    for i, item in pairs:
        if (zone, i) not in cache:  # each element is rendered once per row, even when the row is laid out again
            cache[zone, i] = render_item(ctx, item, 0 if is_fill(item) else None)
        r = cache[zone, i]
        placeholder = False
        if not r:
            if not placeholders:
                continue
            r = [seg("↵", "claude")] if is_break(item) else [seg(f"‹{placeholder_name(item)}›", None, "dim")]
            placeholder = True
        if pieces:
            j = joiner(cfg, auto_join(prev, item) or item_opts(item).get("join", "sep"))
            if j:
                pieces.append({"segs": [j], "ref": None, "ph": False})
        piece = {"segs": r, "ref": (zone, i), "ph": placeholder}
        if is_fill(item):
            piece["fill"] = item
        pieces.append(piece)
        prev = item
    return pieces


def _row_width(zones):
    """Width the row needs: its pieces (rules at their minimum) and 2 columns between zones."""
    used = sum(segs_width(p["segs"]) for z in ZONES for p in zones[z])
    return used + 2 * max(0, sum(1 for z in ZONES if zones[z]) - 1)


BAR_MIN = 5  # bars never shrink below this many columns


def shrinkable_bar(item):
    mod = MODULES.get(item.get("type"), {})
    try:
        return "bar" in mod.get("opts", ()) and int(item_opts(item).get("width") or 0) > BAR_MIN
    except (TypeError, ValueError):
        return False


def _shrink_widths(bars, over, floor=BAR_MIN):
    """Take `over` columns from the bars, one at a time from the widest, never below floor."""
    widths = dict(bars)
    for _step in range(over):
        key = max(widths, key=lambda k: widths[k])
        if widths[key] <= floor:
            break
        widths[key] -= 1
    return widths


def shorter_forms(item):
    """(forms, n): the element's shorter forms then its compact ones, each one an item (see module() in
    elements.py), shortest last; the first n of them are its shorter forms."""
    mod = MODULES.get(item.get("type"), {})
    out, opts, first = [], {}, 0
    for key in ("shorter", "compact"):
        fn = mod.get(key)
        for step in fn(item_opts(item)) if fn else ():
            opts.update(step)
            out.append(dict(item, **opts))
        if key == "shorter":
            first = len(out)
    return out, first


CUT_MIN = 2  # an element cut to fit keeps at least this many columns, "…" included
# The narrowest width every built-in preset fits in, in every language: under it, the first row of sections (its
# titled rule, then the model at its shortest, O5, and the branch cut to CUT_MIN) is wider. A test checks it.
MIN_WIDTH = 25
NEVER_CUT = ("rule", "sep", "spacer", "deco", "newline")  # the drawing of a layout: frames, rules, separators
CUT_LAST = ("text",)  # fixed texts (a frame's corners too) are cut only when nothing else can be


def cut_segs(segs, width):
    """Segments in `width` columns, cut with "…" (in the style of the text it ends) when they are wider."""
    if segs_width(segs) <= width:
        return segs
    out, room = [], max(0, width - 1)
    for text, color, style, link, bg in segs:
        kept = clip(text, room)
        room -= text_width(kept)
        out.append((kept, color, style, link, bg))
        if kept != text:
            break
    while len(out) > 1 and not out[-1][0].strip():  # no blank before the "…"
        out.pop()
    text, color, style, link, bg = out[-1]
    return out[:-1] + [(text.rstrip() + "…", color, style, link, bg)]


MIDDLE_MIN = 6  # a name cut in its middle keeps at least this many columns of it, else it is cut at its end


def cut_middle(segs, width):
    """A name in `width` columns, cut in its middle (feat…forms: its start and its end tell it from the others),
    or at its end (cut_segs) when it would keep less than MIDDLE_MIN columns."""
    over = segs_width(segs) - width
    if over <= 0:
        return segs
    k = max(range(len(segs)), key=lambda n: text_width(segs[n][0]))  # the name, not its prefix or its frame
    text = segs[k][0]
    keep = text_width(text) - over - 1
    if keep < MIDDLE_MIN:
        return cut_segs(segs, width)
    head = clip(text, (keep + 1) // 2).rstrip()
    tail = clip(text[::-1], keep // 2)[::-1].lstrip()
    return segs[:k] + [(head + "…" + tail,) + tuple(segs[k][1:])] + segs[k + 1:]


LABEL_CUT = 3  # a prefix wider than this is cut before the value it names (ses… $1.84, not session…)


def cut_element(segs, width, how="end", label=""):
    """An element in `width` columns: its prefix first when it is long, then the rest, at its end or in its
    middle (how)."""
    texts = [s[0] for s in segs]
    over = segs_width(segs) - width
    if over > 0 and text_width(label) > LABEL_CUT and label + " " in texts:
        k = texts.index(label + " ")
        short = cut_segs([(label,) + tuple(segs[k][1:])], max(CUT_MIN, text_width(label) - over))[0]
        kept = (short[0] + " ",) + tuple(short[1:])
        segs = segs[:k] + [kept] + segs[k + 1:]
    if segs_width(segs) <= width:
        return segs
    return cut_middle(segs, width) if how == "middle" else cut_segs(segs, width)


def _cut_to_fit(zones, row, over):
    """The last resort for a row still too wide: cut its elements with "…", a column at a time from the widest,
    never below CUT_MIN: names and words first, values (a cut number reads as another: 5h 6…) only when that is
    not enough, fixed texts only when nothing else is left, the drawing of the layout never."""
    types = {(z, i): it.get("type") for z in ZONES for i, it in row[z]}
    labels = {(z, i): str(item_opts(it).get("label") or "") for z in ZONES for i, it in row[z]}
    pieces = [p for z in ZONES for p in zones[z] if p["ref"] and not p.get("fill") and not p["ph"]
              and types.get(p["ref"]) not in NEVER_CUT]

    def rank(p):
        kind = types[p["ref"]]
        return 2 if kind in CUT_LAST else 1 if MODULES[kind].get("cut") == "value" else 0

    for level in (0, 1, 2):
        group = [p for p in pieces if rank(p) == level]
        while over > 0 and group:
            widths = {k: segs_width(p["segs"]) for k, p in enumerate(group)}
            freed = 0
            for k, w in _shrink_widths(widths, over, CUT_MIN).items():
                if w < widths[k]:
                    ref = group[k]["ref"]
                    group[k]["segs"] = cut_element(group[k]["segs"], w, MODULES[types[ref]].get("cut"), labels[ref])
                    freed += widths[k] - segs_width(group[k]["segs"])
            if not freed:
                break
            over -= freed


def _fit_row(ctx, cfg, row, width, placeholders, shrink, caps=None, report=None):
    """Lay out the zones of a row so that it fits, when shrink is on.

    First the bars get narrower (down to BAR_MIN). When that is not enough, the elements of the lowest
    'hide' level are hidden and the bars start again from their own width, so they keep what hiding frees.
    Once nothing is left to hide, the elements that have shorter forms take them, one at a time (a quota loses
    its time left, then its forecast, its reset time, its bar), the bars starting again each time; then their
    compact forms, the same way (Opus 5.5 → Op5.5, high → hi, 25m20s → 25m); then, as a last resort, the
    elements are cut with "…". So a row is never wider than `width`, down to the narrowest a layout can go
    (MIN_WIDTH for the built-in presets): a frame stays closed.
    caps: {full width: width} bars of that full width start at most that wide (see layout_all).
    report: filled with {full width: [final widths]} of the bars shown.
    """
    cache, hidden = {}, set()
    full = {(z, i): int(item_opts(it)["width"]) for z in ZONES for i, it in row[z] if shrinkable_bar(it)}
    if caps:
        row = {z: [(i, dict(it, width=caps[full[z, i]]) if caps.get(full.get((z, i))) else it)
                   for i, it in row[z]] for z in ZONES}
    shorter, first = {}, {}
    for z in ZONES:
        for i, it in row[z] if shrink else ():
            shorter[z, i], first[z, i] = shorter_forms(it)
    taken = dict.fromkeys(shorter, 0)  # how many of its forms each element has taken
    order = [(z, i) for z in ZONES for i, _it in row[z]]

    def done(zones, widths):
        if shrink and report is not None:
            for k, w in widths.items():
                report.setdefault(full[k], []).append(w)
        return zones

    def lay_out(rendered):
        return {z: _zone_pieces(ctx, cfg, [(i, it) for i, it in row[z] if (z, i) not in hidden], z,
                                placeholders, rendered) for z in ZONES}

    resized = {}  # (key, width): the element rendered with its bar that wide

    def at_width(k, it, w):
        if (k, w) not in resized:
            resized[k, w] = render_item(ctx, dict(it, width=w), None) or cache[k]
        return resized[k, w]

    def drawn(k, it):
        """The element draws its bar: a narrower bar makes it narrower (a spent without a budget has none)."""
        return segs_width(at_width(k, it, BAR_MIN)) < segs_width(cache[k])

    while True:
        zones = lay_out(cache)
        over = _row_width(zones) - width
        visible = {(z, i): it for z in ZONES for i, it in row[z] if (z, i) not in hidden and cache.get((z, i))}
        bars = {k: int(item_opts(it)["width"]) for k, it in visible.items() if shrinkable_bar(it)}
        if not shrink or over <= 0:
            return done(zones, bars)
        bars = {k: w for k, w in bars.items() if drawn(k, visible[k])}  # only room a bar can really free
        levels = {hide_level(it) for it in visible.values()} - {0}
        room = sum(w - BAR_MIN for w in bars.values())
        if levels and room < over:
            low = min(levels)
            hidden |= {(z, i) for z in ZONES for i, it in row[z] if hide_level(it) == low}
            continue
        # the next form: the shorter forms of every element before any compact form, the least taken first
        # (every quota loses its time left before any its bar), then the element furthest right
        forms = []
        for k in visible:
            if taken.get(k, 0) < len(shorter.get(k, ())):
                compacting = taken[k] >= first[k]
                forms.append((compacting, taken[k] - (first[k] if compacting else 0), -order.index(k), k))
        if forms and room < over:
            k = min(forms)[3]
            taken[k] += 1
            row = {z: [(i, shorter[k][taken[k] - 1] if (z, i) == k else it) for i, it in row[z]] for z in ZONES}
            cache.pop(k, None)
            resized.clear()
            continue
        narrower, widths = dict(cache), _shrink_widths(bars, over) if bars else {}
        for k, w in widths.items():
            if w != bars[k]:
                narrower[k] = at_width(k, visible[k], w)
        zones = lay_out(narrower)
        _cut_to_fit(zones, row, _row_width(zones) - width)
        return done(zones, widths)


def _stretch_rules(ctx, zones, width):
    """Rules without a fixed width share the free space of the row."""
    fills = [p for z in ZONES for p in zones[z] if p.get("fill")]
    if not fills:
        return
    used = sum(segs_width(p["segs"]) for z in ZONES for p in zones[z])
    gaps = 2 * (sum(1 for z in ZONES if zones[z]) - 1)
    share, extra = divmod(max(0, width - used - gaps), len(fills))
    for k, p in enumerate(fills):
        n = rule_min_width(item_opts(p["fill"])) + share + (1 if k < extra else 0)
        p["segs"] = render_item(ctx, p["fill"], n) or p["segs"]


def _place(zones, width):
    w = {z: sum(segs_width(p["segs"]) for p in zones[z]) for z in ZONES}
    xc = (width - w["center"]) // 2
    xr = width - w["right"]
    if w["center"]:
        if w["right"]:  # off center rather than past the edge, when the right zone needs the room
            xc = min(xc, xr - 2 - w["center"])
        xc = max(xc, w["left"] + (2 if w["left"] else 0))
        xr = max(xr, xc + w["center"] + 2)
    else:
        xr = max(xr, w["left"] + (2 if w["left"] else 0))
    out = []
    for zone, x in (("left", 0), ("center", xc), ("right", xr)):
        for p in zones[zone]:
            p["x"] = x
            x += segs_width(p["segs"])
            out.append(p)
    return out


def layout_rows(ctx, cfg, line, width, placeholders=False, shrink=None, caps=None, report=None):
    """Split a line at its line breaks, then lay out each row.

    Returns [(placed, cut)]: placed = [{x, segs, ref, ph}] where ref = (zone, index), or None for a
    separator; cut = the row ends with a line break (so it is shown even when empty).
    shrink: hide elements by 'hide' level when a row is too wide (default: not in the editor's
    placeholder view, where every element must stay selectable).
    """
    if shrink is None:
        shrink = not placeholders
    rows, cuts = [{z: [] for z in ZONES}], [False]
    for zone in ZONES:
        for i, item in enumerate(line.get(zone, [])):
            rows[-1][zone].append((i, item))
            if is_break(item):
                cuts[-1] = True
                rows.append({z: [] for z in ZONES})
                cuts.append(False)
    out = []
    for row, cut in zip(rows, cuts):
        zones = _fit_row(ctx, cfg, row, width, placeholders, shrink, caps, report)
        _stretch_rules(ctx, zones, width)
        out.append((_place(zones, width), cut))
    return out


def ansi_code(name, base, theme=None):
    c = resolve_color(name, theme)
    if isinstance(c, tuple):
        return f"\033[{base + 8};2;{c[0]};{c[1]};{c[2]}m"
    if not isinstance(c, int):
        return ""
    if c < 8:
        return f"\033[{base + c}m"
    if c == 8:
        return f"\033[{base + 60}m"
    return f"\033[{base + 8};5;{c}m"


def no_color():
    """NO_COLOR (https://no-color.org), set and not empty: no colors anywhere."""
    return bool(os.environ.get("NO_COLOR"))


SGR = re.compile(r"\033\[([0-9;]*)m")


def _uncolor_sgr(m):
    params, out, i = m.group(1).split(";"), [], 0
    while i < len(params):
        p = params[i]
        n = int(p) if p.isdigit() else 0
        if n in (38, 48):  # 38;5;N or 38;2;R;G;B
            i += 3 if params[i + 1:i + 2] == ["5"] else 5
            if n == 48:
                out.append("7")
            continue
        if 40 <= n <= 47 or 100 <= n <= 107:
            out.append("7")  # a background shows as reverse video, so a colored block stays a block
        elif not (30 <= n <= 39 or 90 <= n <= 97 or n == 49):
            out.append(p)
        i += 1
    out = list(dict.fromkeys(out))
    return f"\033[{';'.join(out)}m" if out or not m.group(1) else ""


def uncolor(text):
    """Text without its colors: bold, dim and links stay, a background becomes reverse video."""
    return SGR.sub(_uncolor_sgr, text) if "\033[" in text else text


class Uncolored:
    """A stream that drops the colors of what is written to it (NO_COLOR)."""

    def __init__(self, stream):
        self.stream = stream

    def write(self, text):
        return self.stream.write(uncolor(text))

    def __getattr__(self, name):
        return getattr(self.stream, name)


def placed_to_ansi(placed, theme=None):
    s, x = "", 0
    for p in sorted(placed, key=lambda p: p["x"]):
        if p["x"] > x:
            s += " " * (p["x"] - x)
            x = p["x"]
        for text, color, style, link, bg in p["segs"]:
            x += text_width(text)
            code = ansi_code(color, 30, theme) + ansi_code(bg, 40, theme) + {"dim": "\033[2m", "bold": "\033[1m"}.get(style, "")
            if link:
                text = f"\033]8;;{link}\a{text}\033]8;;\a"
            s += f"{code}{text}\033[0m" if code else text
    return s


ESCAPES = re.compile(r"(?:\033\[[0-9;]*m|\033\]8;;[^\a]*\a)*")


def protect_blanks(s):
    """Claude Code drops blank lines and trims leading spaces: put a non-space blank in front."""
    plain = s.replace("\033[0m", "")
    if not plain.strip() and "\033[" not in plain:
        return BLANK
    k = ESCAPES.match(s).end()  # the first visible character may come after color codes
    if s[k:k + 1] == " ":
        return s[:k] + BLANK + s[k + 1:]
    return s


def output_width(cfg, columns=None):
    if int(cfg.get("width") or 0) > 0:
        return int(cfg["width"])
    cols = columns
    if cols is None:
        try:
            cols = int(os.environ.get("COLUMNS", ""))
        except ValueError:
            cols = 0
    if cols <= 0:
        return 100
    # Claude Code truncates with "…" without this margin (see its status line docs)
    return max(20, cols - 4 - 2 * int(cfg.get("padding") or 0))


def layout_all(ctx, cfg, width):
    """(rows of every line, caps) as Claude Code shows them.

    Bars that have the same width at full size stay the same width when some of them shrink: they all
    take the width of the narrowest, so stacked bars (5h above 7d) stay lined up. Nothing is laid out
    twice unless bars of the same width came out different."""
    caps = {}
    for _attempt in range(6):
        report = {}
        rows = [layout_rows(ctx, cfg, line, width, caps=caps, report=report) for line in cfg.get("lines", [])]
        narrowest = {w: min(ws) for w, ws in report.items() if min(ws) < max(ws)}
        if not narrowest:
            break
        caps.update(narrowest)  # widths only go down, so this ends
    return rows, caps


def render_text(data, cfg, raw="", sample=False):
    ctx = Ctx(data, cfg, raw, sample)
    width = output_width(cfg)
    out = []
    for laid in layout_all(ctx, cfg, width)[0]:
        for placed, cut in laid:
            if placed:
                out.append(protect_blanks(placed_to_ansi(placed, cfg.get("theme"))))
            elif cut:
                out.append(BLANK)
    if ctx.ascii:  # what the layout added (…, the blank that keeps rows in place)
        out = [ascii_text(line) for line in out]
    if no_color():
        out = [uncolor(line) for line in out]
    return "\n".join(out) + ("\n" if out else "")


def sample_data():
    n = int(time.time())
    proj = os.path.join(HOME, "code", "my-app")
    return {
        "session_id": "sample", "session_name": "auth refactor", "version": "2.1.300",
        "cwd": proj, "model": {"id": "claude-opus-5-5", "display_name": "Opus 5.5"},
        "workspace": {"current_dir": proj, "project_dir": proj,
                      "added_dirs": [os.path.join(HOME, "code", "shared-lib")],
                      "repo": {"host": "github.com", "owner": "acme", "name": "my-app"}},
        "output_style": {"name": "Explanatory"},
        "cost": {"total_cost_usd": 1.84, "total_duration_ms": 1_520_000, "total_api_duration_ms": 610_000,
                 "total_lines_added": 156, "total_lines_removed": 23},
        "context_window": {"total_input_tokens": 152_300, "total_output_tokens": 9_870, "context_window_size": 200_000,
                           "used_percentage": 42, "remaining_percentage": 58,
                           "current_usage": {"input_tokens": 1200, "output_tokens": 800,
                                             "cache_creation_input_tokens": 3000, "cache_read_input_tokens": 79_800}},
        "exceeds_200k_tokens": False,
        "prompt_cache": {"warm": True, "ttl": "1h", "expires_at": n + 2400, "hit_ratio": 0.91, "requests": 14,
                         "misses": 2},
        "fast_mode": True, "effort": {"level": "high"}, "thinking": {"enabled": True},
        "rate_limits": {"five_hour": {"used_percentage": 63, "resets_at": n + 7140},
                        "seven_day": {"used_percentage": 27, "resets_at": n + 300_000},
                        "spend_limit": {"used_percentage": 12, "resets_at": n + 1_500_000, "used_usd": 60,
                                        "limit_usd": 500, "period": "monthly"}},
        "vim": {"mode": "INSERT"}, "agent": {"name": "reviewer"},
        "pr": {"number": 42, "url": "https://github.com/acme/my-app/pull/42", "review_state": "approved"},
        "worktree": {"name": "feature-auth"},
    }


def load_last_input():
    try:
        with open(LAST_INPUT, encoding="utf-8") as f:
            raw = f.read()
        return json.loads(raw), raw
    except Exception:
        return None, ""
