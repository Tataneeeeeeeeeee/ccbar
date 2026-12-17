"""The elements (modules) of a status line, their options, and the conditions to show them."""

import datetime
import json
import os
import re

from . import __version__
from .helpers import (bar, fmt_duration, fmt_duration_short, fmt_remaining, fmt_tokens, fmt_tokens_short, get,
                      git_branch, git_status, join_spaced, model_forms, text_width)
from .i18n import _, _n, fmt_date
from .paths import CMD_CACHE, HOME, REPO, SELF
from .plugins import load_plugin, plugin_parts
from .settings import managed_by
from .style import RULE_CHARS, SEP_CHARS, seg
from .system import battery, cpu, memory
from .checks import pr_checks
from .transcript import session_transcript, task_list
from .update import is_git_checkout, parse_version, update_available
from .usage import (context_forecast, fmt_minutes, m_spent, m_trend, project_key, quota_forecast, session_points,
                    spent_value)


# A module function takes (ctx, opts) and returns a string, a list of segments, or None (nothing to show).
# opts["_compact"] (0, then 1, 2…) asks for its compact forms, when a row is too narrow: see module().


def compact(o):
    return int(o.get("_compact") or 0)


def field(path, fmt="{}"):
    def fn(c, o):
        v = get(c.d, path)
        return None if v in (None, "") else fmt.format(v)
    return fn


def flag(path, text, short=None):
    return lambda c, o: (short if short and compact(o) else text) if get(c.d, path) is True else None


def m_model(c, o):
    name = get(c.d, "model.display_name")
    if name in (None, ""):
        return None
    forms = model_forms(name) if compact(o) else []
    return forms[min(compact(o), len(forms)) - 1] if forms else str(name)


def m_output_style(c, o):
    v = get(c.d, "output_style.name")
    return None if not v or v == "default" else v


def m_vim(c, o):
    mode = get(c.d, "vim.mode")
    if not mode:
        return None
    col = o["color"]
    if col == "auto":
        col = {"INSERT": "green", "NORMAL": "blue"}.get(mode, "magenta")
    text = str(mode)
    if compact(o):  # INS, then I
        text = text[:3] if compact(o) == 1 else text[:1]
    return [seg(text, col, o["style"])]


def m_context(c, o):
    size = get(c.d, "context_window.context_window_size")
    pct = get(c.d, "context_window.used_percentage")
    usage = get(c.d, "context_window.current_usage")
    used = None
    if isinstance(usage, dict):
        used = sum((usage.get(k) or 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    if not used and pct is not None and size:
        used = float(pct) * size / 100
    if pct is None and used and size:
        pct = used * 100 / size
    if pct is None:
        return None
    col = c.color(o["color"], pct)
    parts = []
    if int(o.get("width") or 0) > 0:
        parts.append([seg(bar(pct, o["width"], o["bar"]), col)])
    if o.get("pct"):
        parts.append([seg(f"{float(pct):.0f}%", col, o["style"])])
    if o.get("show_tokens") and used is not None and size:
        tokens = (f"{fmt_tokens(used)}/{fmt_tokens(size)}", f"{fmt_tokens_short(used)}/{fmt_tokens_short(size)}",
                  fmt_tokens_short(used))[min(compact(o), 2)]
        parts.append([seg(tokens, None, "dim")])
    if o.get("forecast"):
        live = [int(c.now), float(pct)]
        minutes = 38 if c.sample else context_forecast(session_points(c, live), c.now)
        if minutes is not None:
            warn = "red" if minutes < 10 else ("yellow" if minutes < 30 else None)
            parts.append([seg(f"→ {_('full')} ~{fmt_minutes(minutes)}", warn, "" if warn else "dim")])
    return join_spaced(parts)


def m_tokens(c, o):
    tin = get(c.d, "context_window.total_input_tokens")
    tout = get(c.d, "context_window.total_output_tokens")
    if tin is None and tout is None:
        return None
    if compact(o) > 1:  # sent ↑, received ↓, as Claude Code shows them
        return f"↑{fmt_tokens_short(tin or 0)} ↓{fmt_tokens_short(tout or 0)}"
    fmt = fmt_tokens_short if compact(o) else fmt_tokens
    return _("in {input} out {output}", input=fmt(tin or 0), output=fmt(tout or 0))


# Claude Code's effort levels in the UI's language, short: the status line counts every column. A level ccbar does
# not know shows as Claude Code sends it, and a condition (effort=high) reads the level, not this.
EFFORT_LABELS = {"low": _("low", context="effort"), "medium": _("medium", context="effort"),
                 "high": _("high", context="effort"), "xhigh": _("xhigh", context="effort"),
                 "max": _("max", context="effort")}
# ...and as short as they can be, for a narrow row
EFFORT_SHORT = {"low": _("lo", context="effort, short"), "medium": _("med", context="effort, short"),
                "high": _("hi", context="effort, short"), "xhigh": _("xhi", context="effort, short"),
                "max": _("max", context="effort")}


def m_effort(c, o):
    level = get(c.d, "effort.level")
    if level in (None, ""):
        return None
    return (EFFORT_SHORT if compact(o) else EFFORT_LABELS).get(level, str(level))


def m_cache(c, o):
    pc = get(c.d, "prompt_cache")
    if not isinstance(pc, dict):
        return None
    warm = bool(pc.get("warm"))
    txt = _("warm") if warm else _("cold")
    if compact(o) < 2:  # warm 91%, without the word
        txt = _("cache") + " " + txt
    if pc.get("hit_ratio") is not None:
        txt += f" {float(pc['hit_ratio']) * 100:.0f}%"
    if warm and pc.get("expires_at") and not compact(o):
        txt += f" ({fmt_remaining(pc['expires_at'], c.now)})"
    col = o["color"] if o["color"] != "auto" else ("green" if warm else "gray")
    out = [seg(txt, col, o["style"])]
    misses = pc.get("misses")
    if o.get("misses") and isinstance(misses, (int, float)) and misses > 0:  # ✗2 when narrow
        text = f"✗{int(misses)}" if compact(o) else _n("{n} miss", "{n} misses", int(misses))
        out += [seg(" "), seg(text, "yellow" if o["color"] == "auto" else col, o["style"])]
    return out


def m_cost(c, o):
    v = get(c.d, "cost.total_cost_usd")
    if v is None:
        return None
    return f"${float(v):.0f}" if compact(o) and float(v) >= 10 else f"${float(v):.2f}"


def m_burn(c, o):
    cost, ms = get(c.d, "cost.total_cost_usd"), get(c.d, "cost.total_duration_ms")
    if cost is None or not ms or float(ms) < 60_000:  # meaningless during the first minute
        return None
    rate = float(cost) * 3_600_000 / float(ms)
    if compact(o):
        return f"${rate:.0f}/h" if rate >= 9.95 else f"${rate:.1f}/h"
    return f"${rate:.2f}/h"


def m_duration(c, o):
    v = get(c.d, "cost.total_duration_ms")
    if v is None:
        return None
    return fmt_duration_short(float(v) / 1000, compact(o)) if compact(o) else fmt_duration(float(v) / 1000)


def m_api_duration(c, o):
    v = get(c.d, "cost.total_api_duration_ms")
    if v is None:
        return None
    return "api " + (fmt_duration_short(float(v) / 1000) if compact(o) else fmt_duration(float(v) / 1000))


def m_lines(c, o):
    added = get(c.d, "cost.total_lines_added")
    removed = get(c.d, "cost.total_lines_removed")
    if added is None and removed is None:
        return None
    fmt = fmt_tokens_short if compact(o) else (lambda n: str(n))  # +1.2k/-340
    return [seg(f"+{fmt(added or 0)}", "green", o["style"]), seg("/", None, "dim"),
            seg(f"-{fmt(removed or 0)}", "red", o["style"])]


def _current_dir(c):
    return get(c.d, "workspace.current_dir") or get(c.d, "cwd")


def m_version(c, o):
    v = get(c.d, "version")
    return None if v in (None, "") else (str(v) if compact(o) else f"v{v}")


def from_project(d, project):
    """The path of folder d from the project folder, the project's name first (my-app/src/api); None when d is
    not inside it."""
    if not project:
        return None
    try:
        rel = os.path.relpath(d, project)
    except ValueError:  # another drive, on Windows
        return None
    if rel == os.pardir or rel.startswith(os.pardir + os.sep) or os.path.isabs(rel):
        return None
    name = os.path.basename(project.rstrip("/\\")) or project
    return name if rel == os.curdir else os.path.join(name, rel)


def m_dir(c, o):
    d = _current_dir(c)
    if not d:
        return None
    if o.get("from_project") and not compact(o):
        path = from_project(d, get(c.d, "workspace.project_dir"))
        if path:
            return path
    if o.get("full") and not compact(o):
        return "~" + d[len(HOME):] if d == HOME or d.startswith(HOME + "/") else d
    return os.path.basename(d.rstrip("/")) or d


def m_added_dirs(c, o):
    dirs = get(c.d, "workspace.added_dirs")
    dirs = [d for d in dirs if isinstance(d, str) and d] if isinstance(dirs, list) else []
    if not dirs:
        return None
    if compact(o) or not o.get("names"):
        return f"+{len(dirs)}" if compact(o) else _n("+{n} folder", "+{n} folders", len(dirs))
    return " ".join("+" + (os.path.basename(d.rstrip("/\\")) or d) for d in dirs)


def m_worktree(c, o):
    name = get(c.d, "worktree.name")
    if name in (None, "") and o.get("linked"):
        name = get(c.d, "workspace.git_worktree")
    return None if name in (None, "") else f"⎇ {name}"


def m_tasks(c, o):
    """Claude's task list: ✓ 3/7, a bar, the task in progress."""
    items = task_list(session_transcript(c))
    if not items:
        return None
    done, total = sum(1 for status, _text in items if status == "completed"), len(items)
    if done == total and not o.get("done"):
        return None
    col = o["color"] if o["color"] != "auto" else ("green" if done == total else None)
    parts = []
    if int(o.get("width") or 0) > 0:
        parts.append([seg(bar(done * 100 / total, o["width"], o["bar"]), col)])
    parts.append([seg(f"{done}/{total}" if compact(o) else f"✓ {done}/{total}", col, o["style"])])
    current = next((text for status, text in items if status == "in_progress" and text), None)
    if o.get("current") and current and done < total:
        parts.append([seg(current, None, "dim")])
    return join_spaced(parts)


def m_activity(c, o):
    """What Claude is doing: ▸ Edit render.py while a tool runs, the last one between two; nothing once its turn
    is over."""
    st = session_transcript(c)
    last = st.get("last") if st else None
    if not (isinstance(last, list) and len(last) == 3):
        return None
    name, target, finished = last
    parts = []
    if not st.get("idle"):
        col = None if finished else o["color"]
        what = [seg(name if finished or compact(o) else f"▸ {name}", col, "dim" if finished else o["style"])]
        if o.get("target") and target:
            what += [seg(" "), seg(target, None, "dim")]
        parts.append(what)
    calls = st.get("calls") or 0
    if o.get("calls") and calls:
        parts.append([seg(_n("{n} call", "{n} calls", int(calls)), None, "dim")])
    return join_spaced(parts) or None


def m_subagents(c, o):
    """The subagents at work, counted (◇ 2 agents) or named."""
    st = session_transcript(c)
    agents = [str(a) for a in (st.get("agents") or {}).values()] if st else []
    if not agents:
        return None
    if compact(o):
        return f"◇{len(agents)}"
    if o.get("descriptions"):
        return "◇ " + ", ".join(agents)
    return "◇ " + _n("{n} agent", "{n} agents", len(agents))


def m_compacts(c, o):
    """How many times the context was compacted in the session, and how long ago the last time."""
    st = session_transcript(c)
    n = int(st.get("compacts") or 0) if st else 0
    if not n:
        return None
    if compact(o):
        return f"⟲{n}"
    text = "⟲ " + _n("{n} compaction", "{n} compactions", n)
    at = st.get("compact_at")
    if o.get("since") and isinstance(at, (int, float)):
        text += " (" + _("{time} ago", time=fmt_duration_short(max(0, c.now - at))) + ")"
    return text


def uses(cfg, kind):
    """Whether a line of the layout shows an element of this type."""
    return any(isinstance(item, dict) and item.get("type") == kind
               for line in cfg.get("lines") or [] if isinstance(line, dict)
               for zone in line.values() if isinstance(zone, list) for item in zone)


def short_branch(name):
    """A branch without the part before its last / (feat/narrow-forms → narrow-forms), when what is left says
    something."""
    rest = name.rstrip("/").rsplit("/", 1)[-1]
    return rest if len(rest) >= 3 else name


def m_branch(c, o):
    name = _branch_name(c)
    return short_branch(name) if name and compact(o) else name


def _branch_name(c):
    if c.sample:
        return "main"
    d = _current_dir(c)
    if not (d and os.path.isdir(d)):
        return None
    if uses(c.cfg, "git_status"):  # one git command for both elements
        st = git_status(d)
        return st["branch"] if st else None
    return git_branch(d)


def m_git_status(c, o):
    if c.sample:
        st = {"changed": 3, "ahead": 1, "behind": 0, "stash": 1}
    else:
        d = _current_dir(c)
        st = git_status(d) if d and os.path.isdir(d) else None
    if not st:
        return None
    own = o["color"] if o["color"] not in ("default", "auto") else None
    parts = []
    if o.get("changes") and st["changed"]:
        parts.append([seg(f"●{st['changed']}", own or "yellow", o["style"])])
    if o.get("sync") and st["ahead"]:
        parts.append([seg(f"↑{st['ahead']}", own or "green", o["style"])])
    if o.get("sync") and st["behind"]:
        parts.append([seg(f"↓{st['behind']}", own or "red", o["style"])])
    if o.get("stash") and st["stash"] and not (compact(o) and parts):  # the stash goes first, unless it is alone
        parts.append([seg(f"⚑{st['stash']}", own, "dim")])
    if compact(o) > 1:  # ●3↑1
        return [s for part in parts for s in part] or None
    return join_spaced(parts) or None


def m_repo(c, o):
    owner, name = get(c.d, "workspace.repo.owner"), get(c.d, "workspace.repo.name")
    if not (owner and name):
        return None
    host = get(c.d, "workspace.repo.host")
    link = f"https://{host}/{owner}/{name}" if isinstance(host, str) and REPO_HOST.fullmatch(host) else None
    return [seg(str(name) if compact(o) else f"{owner}/{name}", c.color(o["color"]), o["style"], link)]


REPO_HOST = re.compile(r"[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+")  # github.com, gitlab.example.org: the repository's page


def m_pr(c, o):
    number = get(c.d, "pr.number")
    if number is None:
        return None
    label = ("!" if get(c.d, "pr.kind") == "mr" else "#") + str(number)
    out = [] if compact(o) else [seg("PR ", o["color"], o["style"])]  # #42 alone
    out.append(seg(label, o["color"], o["style"], get(c.d, "pr.url")))
    state = {
        "approved": ("✓", "green", ""), "changes_requested": ("✗", "red", ""),
        "pending": ("●", "yellow", ""), "draft": (_("draft"), None, "dim"),
    }.get(get(c.d, "pr.review_state"))
    if state:
        out += [seg(" "), seg(*state)]
    checks = None
    if o.get("checks") and get(c.d, "pr.kind") != "mr":
        checks = {"passed": 7, "failed": 0, "pending": 2} if c.sample else pr_checks(get(c.d, "pr.url"), c.now)
    if checks:
        if checks.get("failed"):
            text, col = f"✗{checks['failed']}" if compact(o) else f"✗ {checks['failed']}", "red"
        elif checks.get("pending"):
            text, col = f"●{checks['pending']}" if compact(o) else f"● {checks['pending']}", "yellow"
        elif checks.get("passed"):
            text, col = "✓", "green"
        else:  # no CI on this pull request
            return out
        out += [seg(" "), seg("CI" if compact(o) else "CI ", None, "dim"), seg(text, col)]
    return out


def quota(path, datefmt, key=None):
    """A quota element; `key` names its forecast (QUOTA_WINDOWS), the spend limit has none."""
    def fn(c, o):
        p = get(c.d, path + ".used_percentage")
        if p is None:
            return None
        col = c.color(o["color"], p)
        parts = []
        if int(o.get("width") or 0) > 0:
            parts.append([seg(bar(p, o["width"], o["bar"]), col)])
        if o.get("pct"):
            # padded to 3 digits after a bar, so stacked bars stay aligned
            parts.append([seg(f"{float(p):3.0f}%" if parts else f"{float(p):.0f}%", col, o["style"])])
        used_usd = get(c.d, path + ".used_usd")
        if o.get("amount") and isinstance(used_usd, (int, float)):
            limit = get(c.d, path + ".limit_usd")
            txt = dollars(used_usd)
            if isinstance(limit, (int, float)) and not compact(o):
                txt += "/" + dollars(limit)
            parts.append([seg(txt, col, o["style"])])
        resets = get(c.d, path + ".resets_at")
        if resets and o.get("reset"):
            fmt = o.get("format") or datefmt
            fmt = short_date_format(fmt) if compact(o) else fmt
            when = fmt_date(datetime.datetime.fromtimestamp(float(resets)), fmt)
            parts.append([seg("↻ " + when, None, "dim")])
        if resets and o.get("remaining"):
            txt = fmt_remaining(resets, c.now) if compact(o) else f"{_('in')} {fmt_remaining(resets, c.now)}"
            parts.append([seg(f"({txt})" if o.get("reset") else txt, None, "dim")])
        f = None
        if resets and key and o.get("forecast"):
            pace = o.get("pace") or "window"
            points = session_points(c) if pace != "window" and not c.sample else []
            f = quota_forecast(key, p, resets, c.now, points, pace, c.sample)
        if f and f[0] == "full":
            when = fmt_date(datetime.datetime.fromtimestamp(f[1]), o.get("format") or datefmt)
            parts.append([seg(f"⚠ {_('full')} {when}", "red")])
        elif f:
            end_color = c.color("auto", f[1]) if o["color"] == "auto" else None
            parts.append([seg(f"→ {f[1]:.0f}%", end_color, "" if end_color else "dim")])
        return join_spaced(parts)
    return fn


def dollars(v):
    """$314, $4.20: cents only under $10, where they count."""
    v = float(v)
    return f"${v:.0f}" if v >= 10 or v == int(v) else f"${v:.2f}"


def short_date_format(fmt):
    """A date format for a narrow row: day and month names abbreviated, no seconds nor century, the day of a
    reset without its hour (%a %Hh → %a)."""
    if fmt == "%a %Hh":
        return "%a"
    for long, short in (("%A", "%a"), ("%B", "%b"), ("%Y", "%y"), (":%S", ""), ("%S", "")):
        fmt = fmt.replace(long, short)
    return fmt


SYSTEM_SAMPLE = {"battery": {"pct": 76.0, "charging": False, "plugged": False}, "cpu": 23.0, "memory": 58.0}


def system_value(c, key, o=None):
    """The battery, cpu or memory, read once a render (the sample's in a preview with sample data)."""
    if c.sample:
        return SYSTEM_SAMPLE[key]
    values = c.__dict__.setdefault("_system", {})
    if key not in values:
        try:
            values[key] = {"battery": battery, "cpu": cpu, "memory": memory}[key]()
        except Exception:  # a system ccbar cannot read: the element is hidden
            values[key] = None
    return values[key]


def gauge(c, o, pct, col):
    """A bar and a percentage, as the options ask."""
    parts = []
    if int(o.get("width") or 0) > 0:
        parts.append([seg(bar(pct, o["width"], o["bar"]), col)])
    if o.get("pct") or not parts:
        parts.append([seg(f"{float(pct):3.0f}%" if parts else f"{float(pct):.0f}%", col, o["style"])])
    return parts


def m_battery(c, o):
    b = system_value(c, "battery")
    if not isinstance(b, dict) or b.get("pct") is None or (o.get("unplugged") and b.get("plugged")):
        return None
    pct = float(b["pct"])
    col = o["color"]
    if col == "auto":  # the lower, the worse
        col = "red" if pct <= 15 else ("yellow" if pct <= 30 else "green")
    parts = gauge(c, o, pct, col)
    if b.get("charging") and o.get("charging"):
        parts[-1] = parts[-1] + [seg("↑" if compact(o) else " ↑", "green")]
    return join_spaced(parts)


def m_cpu(c, o):
    v = system_value(c, "cpu")
    return None if v is None else join_spaced(gauge(c, o, v, c.color(o["color"], v)))


def m_memory(c, o):
    v = system_value(c, "memory")
    return None if v is None else join_spaced(gauge(c, o, v, c.color(o["color"], v)))


def m_clock(c, o):
    fmt = o.get("format") or "%H:%M"
    return fmt_date(datetime.datetime.now(), short_date_format(fmt) if compact(o) else fmt)


def m_text(c, o):
    return o.get("text") or None


def m_spacer(c, o):
    return [seg(" " * max(1, int(o.get("width") or 1)))]


def rule_min_width(o):
    title = o.get("title") or ""
    return (text_width(title) + 2 if title else 0) + 4


def m_rule(c, o):
    ch = RULE_CHARS.get(o.get("char"), "─")
    n = o.get("_fill")  # set by the layout when the rule stretches to fill the row
    n = int(o.get("width") or 0) if n is None else n
    n = max(n, rule_min_width(o))
    col = c.color(o["color"])
    title = o.get("title") or ""
    if not title:
        return [seg(ch * n, col, o["style"])]
    title = f" {title} "
    rest = n - text_width(title)
    pos = o.get("title_pos")
    a = rest // 2 if pos == "center" else (rest - 2 if pos == "right" else 2)
    title_color = o.get("title_color") if o.get("title_color") != "default" else None
    return [seg(ch * a, col, o["style"]), seg(title, title_color, "bold"), seg(ch * (rest - a), col, o["style"])]


def m_sep(c, o):
    s = o.get("symbol") or "│"
    return f" {s} " if o.get("spaces") else s


def m_deco(c, o):
    return (o.get("symbol") or "✻") * max(1, int(o.get("count") or 1))


def m_cmd(c, o):
    cmd = o.get("command")
    if not cmd:
        return None
    try:
        every = max(0.0, float(o.get("every") or 0))
    except (TypeError, ValueError):
        every = 0.0
    if not every:
        return run_command(cmd, c.raw)
    key = f"{cmd}\0{_current_dir(c) or ''}"  # the same command in another project may say something else
    known = read_command_cache()
    hit = known.get(key)
    if isinstance(hit, list) and len(hit) == 2 and isinstance(hit[0], (int, float)) and 0 <= c.now - hit[0] < every:
        return hit[1]
    out = run_command(cmd, c.raw)
    known.pop(key, None)
    known[key] = [c.now, out]
    write_command_cache(dict(list(known.items())[-30:]))
    return out


def m_py(c, o):
    """An element of your own, in Python: what render(session, options) of its file returns."""
    try:
        fn = load_plugin(o.get("plugin"))
        value = fn(c.d, {"arg": str(o.get("arg") or ""), "compact": compact(o), "sample": c.sample, "now": c.now})
    except Exception:  # missing, broken or failing: nothing shown, ccbar doctor says why
        return None
    parts = plugin_parts(value)
    if not parts:
        return None
    return [seg(text, color or c.color(o["color"]), style or o["style"]) for text, color, style in parts]


def run_command(cmd, raw):
    """The first line a shell command prints, with the session's JSON on its stdin; None if it prints nothing,
    fails to start or takes more than 1.5 s."""
    import subprocess
    try:
        r = subprocess.run(cmd, shell=True, input=raw, capture_output=True, text=True, timeout=1.5)
    except Exception:
        return None
    lines = (r.stdout or "").strip().splitlines()
    return lines[0] if lines else None


def read_command_cache():
    try:
        with open(CMD_CACHE, encoding="utf-8") as f:
            known = json.load(f)
    except (OSError, ValueError):
        return {}
    return known if isinstance(known, dict) else {}


def write_command_cache(known):
    tmp = f"{CMD_CACHE}.tmp{os.getpid()}"
    try:
        os.makedirs(os.path.dirname(CMD_CACHE), exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(known, f, ensure_ascii=False)
        os.replace(tmp, CMD_CACHE)
    except OSError:
        try:
            os.remove(tmp)
        except OSError:
            pass


def m_update(c, o):
    """⇡ ccbar 1.15.0 when a newer release exists; nothing when up to date, offline, or updated by a package
    manager or git. The check runs in the background, at most once a day."""
    if c.sample:
        major, minor = (parse_version(__version__) + (0, 0))[:2]
        new = f"{major}.{minor + 1}.0"
    else:
        if managed_by() or is_git_checkout(SELF):
            return None
        new = update_available(c.now)
        if not new:
            return None
    link = f"https://github.com/{REPO}/releases/tag/v{new}"
    if compact(o):
        return [seg(f"⇡ {new}", o["color"], o["style"], link)]
    out = [seg(f"⇡ ccbar {new}", o["color"], o["style"], link)]
    if o.get("how"):
        out += [seg(" "), seg("ccbar update", None, "dim")]
    return out


def module(name, desc, fn, opts=(), shorter=None, choices=None, compact=None, **defaults):
    """shorter: a function of the element's options giving its shorter forms, [{option: value}], each one
    applied on top of the ones before it: what a row too narrow takes away once nothing in it can be hidden.
    compact: the same for its compact forms (Opus 5.5 → Op5.5, high → hi, 25m20s → 25m), which a row takes once
    every element in it has taken all its shorter forms, before cutting anything with "…"; most are levels()."""
    return {"name": name, "desc": desc, "fn": fn, "opts": list(opts), "choices": choices or {}, "defaults": defaults,
            "shorter": shorter, "compact": compact, "cut": "end"}


def levels(n):
    """n compact forms: the element's function reads o["_compact"], 1 to n, the higher the shorter."""
    return lambda o: [{"_compact": k} for k in range(1, n + 1)]


def without_bar(o):
    """The last shorter form of an element with a bar and a percentage: the percentage alone."""
    return [{"width": 0}] if o.get("pct") else []


def quota_shorter(o):
    """A quota without its time left (when the reset time says it too), its forecast, its reset time, its bar.
    Without a bar or a percentage, the reset time (or the time left) stays: it is all the quota shows."""
    steps = [{"remaining": False}] if o.get("reset") and o.get("remaining") else []
    shows = o.get("pct") or int(o.get("width") or 0) > 0
    return steps + [{"forecast": False}] + ([{"reset": False, "remaining": False}] if shows else []) + without_bar(o)


def context_shorter(o):
    """The context without its forecast, its tokens (unless they are all it shows) and its bar."""
    shows = o.get("pct") or int(o.get("width") or 0) > 0
    return [{"forecast": False}] + ([{"show_tokens": False}] if shows else []) + without_bar(o)


def spent_compact(o):
    """Spent without its forecast, with a shorter period (week, not this week), without its bar, then the amount
    without the period."""
    steps = [{"forecast": False}, {"_compact": 1}] + ([{"width": 0}] if int(o.get("width") or 0) > 0 else [])
    return steps + ([{"period_name": False}] if o.get("period_name", True) else [])


def trend_compact(o):
    """A sparkline of half as many points (4 at least), then without the name of what it shows."""
    try:
        points = max(2, int(o.get("points") or 12))
    except (TypeError, ValueError):
        points = 12
    return ([{"points": max(4, points // 2)}] if points > 4 else []) + [{"show_name": False}]


def tasks_shorter(o):
    """The task list without the task in progress, then without its bar."""
    return ([{"current": False}] if o.get("current") else []) + \
        ([{"width": 0}] if int(o.get("width") or 0) > 0 else [])


def activity_shorter(o):
    """The activity without its count of calls, then without what the tool works on."""
    return ([{"calls": False}] if o.get("calls") else []) + ([{"target": False}] if o.get("target") else [])


def spend_shorter(o):
    """The spend limit without its amount in dollars (when the percentage or the bar says how much), then as a
    quota."""
    shows = o.get("pct") or int(o.get("width") or 0) > 0
    return ([{"amount": False}] if o.get("amount") and shows else []) + quota_shorter(o)


QUOTA_OPTS = ["width", "bar", "pct", "reset", "remaining", "format"]
WINDOW_OPTS = QUOTA_OPTS[:5] + ["forecast", "pace"] + QUOTA_OPTS[5:]

MODULES = {
    # session
    "model": module(_("Model"), _("Model name (Opus 5.5…)"),
                    m_model, compact=levels(5), color="cyan"),
    "effort": module(_("Effort"), _("Reasoning effort (low → max)"),
                     m_effort, compact=levels(1), style="dim", join="space"),
    "thinking": module(_("Thinking"), _("Shown when extended thinking is on"),
                       flag("thinking.enabled", _("thinking"), _("think")), compact=levels(1), color="purple"),
    "fast": module(_("Fast mode"), _("Shown when fast mode is on"),
                   flag("fast_mode", _("fast")), color="gold"),
    "output_style": module(_("Output style"),
                           _("Active output style (hidden when default)"),
                           m_output_style, style="dim"),
    "session": module(_("Session name"),
                      _("Name from /rename, else the generated title"),
                      field("session_name"), color="white"),
    "agent": module(_("Agent"), _("Active agent (--agent)"), field("agent.name", "@{}"),
                    color="pink"),
    "vim": module(_("Vim mode"), _("NORMAL / INSERT / VISUAL"), m_vim, compact=levels(2), color="auto"),
    "update": module(_("Update"), _("A newer ccbar exists (checked once a day)"),
                     m_update, ["how"], compact=levels(1), color="claude", how=False),
    "version": module(_("Version"), _("Claude Code version"), m_version, compact=levels(1),
                      style="dim"),
    # context & cost
    "context": module(_("Context"), _("Context window usage"),
                      m_context, ["width", "bar", "pct", "show_tokens", "forecast"],
                      color="auto", shorter=context_shorter, compact=levels(2), width=5, bar="pills", pct=True,
                      show_tokens=True, forecast=False),
    "over200k": module(_("200k warning"),
                       _("Shown when the context exceeds 200k tokens"),
                       flag("exceeds_200k_tokens", ">200k"), color="red", style="bold"),
    "tokens": module(_("Tokens in/out"), _("Session token totals"),
                     m_tokens, compact=levels(2), color="blue"),
    "cache": module(_("Prompt cache"), _("Warm/cold, hit ratio, expiry"),
                    m_cache, ["misses"], compact=levels(2), color="auto", misses=False),
    "cost": module(_("Cost"), _("Estimated session cost"), m_cost,
                   compact=levels(1), color="yellow"),
    "burn": module(_("Cost rate"), _("Session cost per hour ($/h)"),
                   m_burn, compact=levels(1), color="yellow", style="dim"),
    "spent": module(_("Spent"),
                    _("All sessions, this project or this model: today, this week, 7 days or this month"),
                    m_spent, ["period", "scope", "period_name", "width", "bar", "pct", "forecast"],
                    compact=spent_compact, color="auto", period="today", scope="all", period_name=True, width=10,
                    bar="blocks", pct=True, forecast=False),
    "trend": module(_("Trend"), _("Sparkline ▁▂▅▇ of context, cost rate or a quota over the session"),
                    m_trend, ["metric", "points", "show_name", "show_value"], compact=trend_compact,
                    color="auto", metric="context", points=12, show_name=True, show_value=False),
    "duration": module(_("Duration"), _("Session duration"), m_duration,
                       compact=levels(2), style="dim"),
    "api_duration": module(_("API time"), _("Time spent waiting for the API"),
                           m_api_duration, compact=levels(1), style="dim"),
    "lines": module(_("Lines +/-"), _("Lines added / removed"), m_lines, compact=levels(1)),
    # what Claude is doing, from the session's transcript
    "tasks": module(_("Tasks"), _("Claude's task list: done / total, the task in progress"),
                    m_tasks, ["width", "bar", "current", "done"], shorter=tasks_shorter, compact=levels(1),
                    color="auto", width=0, bar="pills", current=True, done=False),
    "activity": module(_("Activity"), _("The tool Claude is running: ▸ Edit render.py"),
                       m_activity, ["target", "calls"], shorter=activity_shorter, compact=levels(1), color="claude",
                       target=True, calls=False),
    "subagents": module(_("Subagents"), _("Subagents at work"), m_subagents, ["descriptions"],
                        compact=levels(1), color="purple", descriptions=False),
    "compacts": module(_("Compactions"), _("Times the context was compacted"), m_compacts, ["since"],
                       compact=levels(1), style="dim", since=False),
    # workspace
    "dir": module(_("Folder"), _("Current folder"), m_dir, ["full", "from_project"],
                  compact=lambda o: [{"_compact": 1}] if o.get("full") or o.get("from_project") else [],
                  color="magenta", full=False, from_project=False),
    "branch": module(_("Git branch"), _("Current git branch"), m_branch,
                     compact=levels(1), color="green", join="space"),
    "git_status": module(_("Git status"),
                         _("Changed files ●, ahead ↑ / behind ↓, stash ⚑"),
                         m_git_status, ["changes", "sync", "stash"], compact=levels(2), join="space", changes=True,
                         sync=True, stash=True),
    "repo": module(_("Repository"), _("owner/name of the origin remote"),
                   m_repo, compact=levels(1), style="dim"),
    "worktree": module(_("Worktree"), _("Worktree of the session or the folder"), m_worktree,
                       ["linked"], color="teal", linked=True),
    "added_dirs": module(_("Added folders"), _("Folders added with /add-dir"),
                         m_added_dirs, ["names"], compact=levels(1), style="dim", names=False),
    "pr": module(_("PR"), _("Open PR + review state (clickable)"), m_pr, ["checks"],
                 compact=levels(1), color="blue", checks=False),
    # limits
    "quota_5h": module(_("5h quota"), _("5-hour window usage + reset"),
                       quota("rate_limits.five_hour", "%H:%M", "quota_5h"), WINDOW_OPTS, quota_shorter,
                       compact=levels(1), color="auto", label="5h", width=20, bar="blocks", pct=True, reset=True,
                       remaining=True, forecast=False, pace="window", format=""),
    "quota_7d": module(_("Weekly quota"), _("Weekly usage + reset"),
                       quota("rate_limits.seven_day", "%a %Hh", "quota_7d"), WINDOW_OPTS, quota_shorter,
                       compact=levels(1), color="auto", label=_("7d"), width=20, bar="blocks", pct=True, reset=True,
                       remaining=True, forecast=False, pace="window", format=""),
    "spend": module(_("Spend"), _("Spend vs limit (Claude apps gateway)"),
                    quota("rate_limits.spend_limit", "%d/%m"), QUOTA_OPTS[:3] + ["amount"] + QUOTA_OPTS[3:],
                    spend_shorter, compact=levels(1), color="auto", label=_("spend"), width=20, bar="blocks",
                    pct=True, amount=False, reset=True, remaining=False, format=""),
    # the machine
    "battery": module(_("Battery"), _("Battery level, ↑ when charging"), m_battery,
                      ["width", "bar", "pct", "charging", "unplugged"], shorter=without_bar, compact=levels(1),
                      color="auto", label=_("bat"), width=0, bar="pills", pct=True, charging=True, unplugged=False),
    "cpu": module(_("Processor"), _("Processor load (load average on Linux and macOS)"), m_cpu,
                  ["width", "bar", "pct"], shorter=without_bar, color="auto", label="cpu", width=0, bar="pills",
                  pct=True),
    "memory": module(_("Memory"), _("Memory in use"), m_memory, ["width", "bar", "pct"], shorter=without_bar,
                     color="auto", label=_("mem"), width=0, bar="pills", pct=True),
    # misc
    "clock": module(_("Clock"), _("Current time"), m_clock, ["format"], compact=levels(1), style="dim",
                    format="%H:%M"),
    "text": module(_("Text", context="element"), _("Any fixed text"), m_text, ["text"],
                   text="✻", color="claude"),
    "cmd": module(_("Command"),
                  _("Output of a shell command (gets the JSON on stdin)"),
                  m_cmd, ["command", "every"], command="date +%A", every=0),
    "py": module(_("Python"), _("An element of your own: render() of ~/.config/ccbar/elements/NAME.py"),
                 m_py, ["plugin", "arg"], compact=levels(1), plugin="", arg=""),
    # layout & decoration
    "spacer": module(_("Spacer"), _("Blank of a given width"), m_spacer,
                     ["width"], width=4, join="none"),
    "newline": module(_("Line break"),
                      _("Breaks the line here · alone or doubled: blank line"),
                      lambda c, o: None, join="space"),
    "rule": module(_("Rule"),
                   _("Horizontal line ─── filling the width, optional title"),
                   m_rule, ["char", "width", "title", "title_pos", "title_color"],
                   color="gray", char="thin", width=0, title="", title_pos="left", title_color="default"),
    "sep": module(_("Separator"), _("A separator you place yourself: │ ┃ · • / ❯ »…"),
                  m_sep, ["symbol", "spaces"], choices={"symbol": SEP_CHARS}, color="gray", symbol="│", spaces=True),
    "deco": module(_("Ornament"), _("A decorative symbol: ✻ ✦ ◆ ● ▸ ★ ░▒▓…"),
                   m_deco, ["symbol", "count"], color="claude", symbol="✻", count=1),
}

# How the last resort cuts an element with "…" (see _cut_to_fit): a name in its middle (feat…forms: its start and
# its end tell it from the others), a value only once the names and words of its row are cut (a cut number reads
# as another: 5h 6…), the others at their end (auth refac…).
for _key in ("dir", "added_dirs", "branch", "repo", "worktree", "agent", "activity", "subagents"):
    MODULES[_key]["cut"] = "middle"
for _key in ("context", "over200k", "tokens", "cache", "cost", "burn", "spent", "trend", "duration", "api_duration",
             "lines", "tasks", "compacts", "git_status", "pr", "quota_5h", "quota_7d", "spend", "battery", "cpu", "memory",
             "clock", "version"):
    MODULES[_key]["cut"] = "value"

# The categories of the add dialog (a), in order: every element of MODULES is in exactly one (a test checks it)
CATEGORIES = [
    (_("Model & session"),
     ["model", "effort", "thinking", "fast", "output_style", "session", "agent", "vim", "version", "update"]),
    (_("Context & tokens"), ["context", "over200k", "tokens", "cache"]),
    (_("Cost & time"), ["cost", "burn", "spent", "trend", "duration", "api_duration", "clock"]),
    (_("Project & git"), ["dir", "branch", "git_status", "repo", "worktree", "added_dirs", "pr", "lines"]),
    (_("Claude at work"), ["tasks", "activity", "subagents", "compacts"]),
    (_("Limits"), ["quota_5h", "quota_7d", "spend"]),
    (_("This machine"), ["battery", "cpu", "memory"]),
    (_("Text & layout"), ["text", "cmd", "py", "spacer", "newline", "rule", "sep", "deco"]),
]

# What an element needs to show anything, for the add dialog (the others always show)
_GIT = _("a git repository; hidden elsewhere")
NEEDS = {
    "agent": _("a session started with --agent"),
    "vim": _("vim mode on in Claude Code"),
    "thinking": _("extended thinking on"),
    "fast": _("fast mode on"),
    "update": _("a ccbar installed by hand (not by a package manager or git)"),
    "over200k": _("a context over 200k tokens"),
    "trend": _("a few refreshes of the session"),
    "branch": _GIT, "git_status": _GIT,
    "repo": _("a git repository with a remote"),
    "worktree": _("a git worktree (a worktree session, git worktree add)"),
    "added_dirs": _("folders added with /add-dir or --add-dir"),
    "pr": _("an open pull request for the branch"),
    "quota_5h": _("a claude.ai subscription, from the first response"),
    "quota_7d": _("a claude.ai subscription, from the first response"),
    "spend": _("a gateway with a spend limit"),
    "tasks": _("a task list Claude wrote in the session"),
    "activity": _("a tool Claude runs; hidden between two turns"),
    "subagents": _("subagents at work"),
    "compacts": _("a compacted context"),
    "battery": _("a battery"),
    "py": _("a file of yours in ~/.config/ccbar/elements (Plugin: its name)"),
}

# The value of an element, for its "show from" condition: (function of the context, unit)


def _num(*paths, scale=1.0):
    def fn(c, o=None):
        values = [get(c.d, p) for p in paths]
        if all(v is None for v in values):
            return None
        return sum(float(v or 0) for v in values) * scale
    return fn


def _burn_value(c, o=None):
    cost, ms = get(c.d, "cost.total_cost_usd"), get(c.d, "cost.total_duration_ms")
    if cost is None or not ms or float(ms) < 60_000:
        return None
    return float(cost) * 3_600_000 / float(ms)


METRICS = {
    "context": (_num("context_window.used_percentage"), "%"),
    "quota_5h": (_num("rate_limits.five_hour.used_percentage"), "%"),
    "quota_7d": (_num("rate_limits.seven_day.used_percentage"), "%"),
    "spend": (_num("rate_limits.spend_limit.used_percentage"), "%"),
    "cache": (_num("prompt_cache.hit_ratio", scale=100), "%"),
    "cost": (_num("cost.total_cost_usd"), "$"),
    "burn": (_burn_value, "$/h"),
    "duration": (_num("cost.total_duration_ms", scale=1 / 60_000), "min"),
    "api_duration": (_num("cost.total_api_duration_ms", scale=1 / 60_000), "min"),
    "tokens": (_num("context_window.total_input_tokens", "context_window.total_output_tokens", scale=1 / 1000),
               _("k tokens")),
    "lines": (_num("cost.total_lines_added", "cost.total_lines_removed"), _("lines")),
    "spent": (spent_value, "$"),
    "cpu": (lambda c, o=None: system_value(c, "cpu"), "%"),
    "memory": (lambda c, o=None: system_value(c, "memory"), "%"),
}
for _key in METRICS:
    MODULES[_key]["opts"].append("show_from")
    MODULES[_key]["defaults"]["show_from"] = 0
# own yellow / red thresholds; not the cache (higher is better) nor lines (green / red already)
LEVEL_METRICS = [k for k in METRICS if k not in ("cache", "lines")]
for _key in LEVEL_METRICS:
    MODULES[_key]["opts"] += ["warn_at", "crit_at"]
    MODULES[_key]["defaults"].update(warn_at=0, crit_at=0)


def own_levels(item, o):
    """(yellow from, red from) of an element that has its own thresholds, else None."""
    if item.get("type") not in LEVEL_METRICS:
        return None
    try:
        levels = (max(0.0, float(o.get("warn_at") or 0)), max(0.0, float(o.get("crit_at") or 0)))
    except (TypeError, ValueError):
        return None
    return levels if any(levels) else None


def level_color(value, warn, crit):
    if crit > 0 and value >= crit:
        return "red"
    if warn > 0 and value >= warn:
        return "yellow"
    return "green"


def fmt_num(v):
    v = float(v)
    return str(int(v)) if v == int(v) else f"{v:g}"


# "Show only if": branch=main · model=*opus*|*sonnet* · dir!=~/scratch/* · worktree · !agent
# Clauses separated by commas must all hold; patterns are globs, case-insensitive, alternatives with |.

def _folder_values(folder):
    return [folder, os.path.basename(folder.rstrip("/\\"))] if folder else []


WHEN_FIELDS = {
    "model": lambda c: [get(c.d, "model.display_name"), get(c.d, "model.id")],
    "branch": lambda c: [_branch_name(c)],
    "dir": lambda c: _folder_values(_current_dir(c)),
    "project": lambda c: _folder_values(project_key(c.d)),
    "effort": lambda c: [get(c.d, "effort.level")],
    "agent": lambda c: [get(c.d, "agent.name")],
    "style": lambda c: [get(c.d, "output_style.name")],
    "vim": lambda c: [get(c.d, "vim.mode")],
    "worktree": lambda c: [get(c.d, "worktree.name")],
    "session": lambda c: [get(c.d, "session_name")],
}


def parse_when(text):
    """[(field, negated, patterns or None)] from a condition; ValueError with the reason if it cannot be read."""
    clauses = []
    for part in str(text or "").split(","):
        part = part.strip()
        if not part:
            continue
        m = re.fullmatch(r"(!?)\s*([a-z_]+)\s*(?:(!?=)\s*(.*))?", part, re.I)
        if not m or (m.group(1) and m.group(3)):
            raise ValueError(_("cannot read '{part}'", part=part))
        field = m.group(2).lower()
        if field not in WHEN_FIELDS:
            raise ValueError(_("unknown field '{field}' (fields: {fields})", field=field, fields=", ".join(WHEN_FIELDS)))
        if m.group(3) is None:
            clauses.append((field, bool(m.group(1)), None))
            continue
        patterns = [p.strip() for p in m.group(4).split("|")]
        if patterns[0].startswith("="):
            raise ValueError(_("one = is enough in '{part}'", part=part))
        if not all(patterns):
            raise ValueError(_("empty value in '{part}'", part=part))
        clauses.append((field, m.group(3) == "!=", patterns))
    return clauses


def when_met(ctx, text):
    """True when the condition holds; an unreadable condition never hides an element (the doctor reports it)."""
    if not text:
        return True
    try:
        clauses = parse_when(text)
    except ValueError:
        return True
    for field, negated, patterns in clauses:
        values = [str(v) for v in WHEN_FIELDS[field](ctx) if v not in (None, "")]
        if patterns is None:
            ok = bool(values)
        else:
            import fnmatch
            pats = [os.path.expanduser(p) if field in ("dir", "project") else p for p in patterns]
            ok = any(fnmatch.fnmatchcase(v.lower(), p.lower()) for v in values for p in pats)
        if ok == negated:
            return False
    return True


def condition_met(ctx, item, o):
    """False when the element's "show only if" does not hold, or its "show from" threshold is not reached."""
    if not when_met(ctx, o.get("when")):
        return False
    threshold = o.get("show_from") or 0
    metric = METRICS.get(item.get("type"))
    if not metric:
        return True
    try:
        threshold = float(threshold)
    except (TypeError, ValueError):
        return True
    if threshold <= 0:
        return True
    try:
        value = metric[0](ctx, o)
    except (TypeError, ValueError, ZeroDivisionError):
        value = None
    return value is not None and value >= threshold
