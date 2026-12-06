"""The elements (modules) of a status line, their options, and the conditions to show them."""

import datetime
import fnmatch
import os
import re
import subprocess

from . import __version__
from .helpers import bar, fmt_duration, fmt_remaining, fmt_tokens, get, git_branch, git_status, join_spaced, text_width
from .i18n import _, fmt_date
from .paths import HOME, REPO, SELF
from .settings import managed_by
from .style import RULE_CHARS, SEP_CHARS, seg
from .update import is_git_checkout, parse_version, update_available
from .usage import context_forecast, fmt_minutes, m_spent, m_trend, project_key, session_points, spent_value


# A module function takes (ctx, opts) and returns a string, a list of segments, or None (nothing to show).

def field(path, fmt="{}"):
    def fn(c, o):
        v = get(c.d, path)
        return None if v in (None, "") else fmt.format(v)
    return fn


def flag(path, text):
    return lambda c, o: text if get(c.d, path) is True else None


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
    return [seg(mode, col, o["style"])]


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
        parts.append([seg(f"{fmt_tokens(used)}/{fmt_tokens(size)}", None, "dim")])
    if o.get("forecast"):
        live = [int(c.now), float(pct)]
        minutes = 38 if c.sample else context_forecast(session_points(c, live), c.now)
        if minutes is not None:
            warn = "red" if minutes < 10 else ("yellow" if minutes < 30 else None)
            parts.append([seg(f"→ {_('full', 'plein')} ~{fmt_minutes(minutes)}", warn, "" if warn else "dim")])
    return join_spaced(parts)


def m_tokens(c, o):
    tin = get(c.d, "context_window.total_input_tokens")
    tout = get(c.d, "context_window.total_output_tokens")
    if tin is None and tout is None:
        return None
    return f"in {fmt_tokens(tin or 0)} out {fmt_tokens(tout or 0)}"


def m_cache(c, o):
    pc = get(c.d, "prompt_cache")
    if not isinstance(pc, dict):
        return None
    warm = bool(pc.get("warm"))
    txt = "cache " + (_("warm", "chaud") if warm else _("cold", "froid"))
    if pc.get("hit_ratio") is not None:
        txt += f" {float(pc['hit_ratio']) * 100:.0f}%"
    if warm and pc.get("expires_at"):
        txt += f" ({fmt_remaining(pc['expires_at'], c.now)})"
    col = o["color"] if o["color"] != "auto" else ("green" if warm else "gray")
    return [seg(txt, col, o["style"])]


def m_cost(c, o):
    v = get(c.d, "cost.total_cost_usd")
    return None if v is None else f"${float(v):.2f}"


def m_burn(c, o):
    cost, ms = get(c.d, "cost.total_cost_usd"), get(c.d, "cost.total_duration_ms")
    if cost is None or not ms or float(ms) < 60_000:  # meaningless during the first minute
        return None
    return f"${float(cost) * 3_600_000 / float(ms):.2f}/h"


def m_duration(c, o):
    v = get(c.d, "cost.total_duration_ms")
    return None if v is None else fmt_duration(float(v) / 1000)


def m_api_duration(c, o):
    v = get(c.d, "cost.total_api_duration_ms")
    return None if v is None else "api " + fmt_duration(float(v) / 1000)


def m_lines(c, o):
    added = get(c.d, "cost.total_lines_added")
    removed = get(c.d, "cost.total_lines_removed")
    if added is None and removed is None:
        return None
    return [seg(f"+{added or 0}", "green", o["style"]), seg("/", None, "dim"),
            seg(f"-{removed or 0}", "red", o["style"])]


def _current_dir(c):
    return get(c.d, "workspace.current_dir") or get(c.d, "cwd")


def m_dir(c, o):
    d = _current_dir(c)
    if not d:
        return None
    if o.get("full"):
        return "~" + d[len(HOME):] if d == HOME or d.startswith(HOME + "/") else d
    return os.path.basename(d.rstrip("/")) or d


def uses(cfg, kind):
    """Whether a line of the layout shows an element of this type."""
    return any(isinstance(item, dict) and item.get("type") == kind
               for line in cfg.get("lines") or [] if isinstance(line, dict)
               for zone in line.values() if isinstance(zone, list) for item in zone)


def m_branch(c, o):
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
    if o.get("stash") and st["stash"]:
        parts.append([seg(f"⚑{st['stash']}", own, "dim")])
    return join_spaced(parts) or None


def m_repo(c, o):
    owner, name = get(c.d, "workspace.repo.owner"), get(c.d, "workspace.repo.name")
    return f"{owner}/{name}" if owner and name else None


def m_pr(c, o):
    number = get(c.d, "pr.number")
    if number is None:
        return None
    label = ("!" if get(c.d, "pr.kind") == "mr" else "#") + str(number)
    out = [seg("PR ", o["color"], o["style"]), seg(label, o["color"], o["style"], get(c.d, "pr.url"))]
    state = {
        "approved": ("✓", "green", ""), "changes_requested": ("✗", "red", ""),
        "pending": ("●", "yellow", ""), "draft": ("draft", None, "dim"),
    }.get(get(c.d, "pr.review_state"))
    if state:
        out += [seg(" "), seg(*state)]
    return out


def forecast(pct, resets, now, window):
    """Where the current pace leads: ("full", when) if it hits 100% before the reset, else ("end", pct at reset).

    None when it means little: start of the window (under 10% elapsed), nothing used yet, already full.
    """
    pct, resets = float(pct), float(resets)
    elapsed = now - (resets - window)
    if elapsed < window * 0.1 or pct <= 0 or pct >= 100 or resets <= now:
        return None
    rate = pct / elapsed  # % per second
    full_at = now + (100 - pct) / rate
    if full_at < resets:
        return "full", full_at
    return "end", min(100.0, pct + rate * (resets - now))


def quota(path, datefmt, window=None):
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
        resets = get(c.d, path + ".resets_at")
        if resets and o.get("reset"):
            when = fmt_date(datetime.datetime.fromtimestamp(float(resets)), o.get("format") or datefmt)
            parts.append([seg("↻ " + when, None, "dim")])
        if resets and o.get("remaining"):
            txt = f"{_('in', 'dans')} {fmt_remaining(resets, c.now)}"
            parts.append([seg(f"({txt})" if o.get("reset") else txt, None, "dim")])
        f = forecast(p, resets, c.now, window) if (resets and window and o.get("forecast")) else None
        if f and f[0] == "full":
            when = fmt_date(datetime.datetime.fromtimestamp(f[1]), o.get("format") or datefmt)
            parts.append([seg(f"⚠ {_('full', 'plein')} {when}", "red")])
        elif f:
            end_color = c.color("auto", f[1]) if o["color"] == "auto" else None
            parts.append([seg(f"→ {f[1]:.0f}%", end_color, "" if end_color else "dim")])
        return join_spaced(parts)
    return fn


def m_clock(c, o):
    return fmt_date(datetime.datetime.now(), o.get("format") or "%H:%M")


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
        r = subprocess.run(cmd, shell=True, input=c.raw, capture_output=True, text=True, timeout=1.5)
    except Exception:
        return None
    lines = (r.stdout or "").strip().splitlines()
    return lines[0] if lines else None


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
    out = [seg(f"⇡ ccbar {new}", o["color"], o["style"], f"https://github.com/{REPO}/releases/tag/v{new}")]
    if o.get("how"):
        out += [seg(" "), seg("ccbar update", None, "dim")]
    return out


def module(name, desc, fn, opts=(), choices=None, **defaults):
    return {"name": name, "desc": desc, "fn": fn, "opts": list(opts), "choices": choices or {}, "defaults": defaults}


QUOTA_OPTS = ["width", "bar", "pct", "reset", "remaining", "format"]
WINDOW_OPTS = QUOTA_OPTS[:5] + ["forecast"] + QUOTA_OPTS[5:]

MODULES = {
    # session
    "model": module(_("Model", "Modèle"), _("Model name (Opus 5.5…)", "Nom du modèle (Opus 5.5…)"),
                    field("model.display_name"), color="cyan"),
    "effort": module(_("Effort", "Effort"), _("Reasoning effort (low → max)", "Niveau d'effort (low → max)"),
                     field("effort.level"), style="dim", join="space"),
    "thinking": module("Thinking", _("Shown when extended thinking is on", "Affiché si la réflexion étendue est active"),
                       flag("thinking.enabled", "thinking"), color="purple"),
    "fast": module("Fast mode", _("Shown when fast mode is on", "Affiché si le mode rapide est actif"),
                   flag("fast_mode", "fast"), color="gold"),
    "output_style": module(_("Output style", "Style de sortie"),
                           _("Active output style (hidden when default)", "Output style actif (masqué si default)"),
                           m_output_style, style="dim"),
    "session": module(_("Session name", "Nom de session"),
                      _("Name from /rename, else the generated title", "Nom donné par /rename, sinon titre auto"),
                      field("session_name"), color="white"),
    "agent": module("Agent", _("Active agent (--agent)", "Agent actif (--agent)"), field("agent.name", "@{}"),
                    color="pink"),
    "vim": module(_("Vim mode", "Mode vim"), "NORMAL / INSERT / VISUAL", m_vim, color="auto"),
    "update": module(_("Update", "Mise à jour"), _("A newer ccbar exists (checked once a day)",
                                                     "Un ccbar plus récent existe (vérifié une fois par jour)"),
                     m_update, ["how"], color="claude", how=False),
    "version": module("Version", _("Claude Code version", "Version de Claude Code"), field("version", "v{}"),
                      style="dim"),
    # context & cost
    "context": module(_("Context", "Contexte"), _("Context window usage", "Remplissage de la fenêtre de contexte"),
                      m_context, ["width", "bar", "pct", "show_tokens", "forecast"],
                      color="auto", width=5, bar="pills", pct=True, show_tokens=True, forecast=False),
    "over200k": module(_("200k warning", "Alerte 200k"),
                       _("Shown when the context exceeds 200k tokens", "Affiché si le contexte dépasse 200k tokens"),
                       flag("exceeds_200k_tokens", ">200k"), color="red", style="bold"),
    "tokens": module(_("Tokens in/out", "Tokens in/out"), _("Session token totals", "Tokens consommés sur la session"),
                     m_tokens, color="blue"),
    "cache": module("Prompt cache", _("Warm/cold, hit ratio, expiry", "Chaud/froid, hit ratio, expiration"),
                    m_cache, color="auto"),
    "cost": module(_("Cost", "Coût"), _("Estimated session cost", "Coût estimé de la session"), m_cost,
                   color="yellow"),
    "burn": module(_("Cost rate", "Coût horaire"), _("Session cost per hour ($/h)", "Coût de la session par heure ($/h)"),
                   m_burn, color="yellow", style="dim"),
    "spent": module(_("Spent", "Dépensé"),
                    _("All sessions, this project or this model: today, this week, 7 days or this month",
                      "Toutes les sessions, ce projet ou ce modèle : aujourd'hui, la semaine, 7 jours ou le mois"),
                    m_spent, ["period", "scope", "period_name", "width", "bar", "pct", "forecast"], color="auto",
                    period="today", scope="all", period_name=True, width=10, bar="blocks", pct=True, forecast=False),
    "trend": module(_("Trend", "Tendance"), _("Sparkline ▁▂▅▇ of context, cost rate or a quota over the session",
                                               "Mini-graphe ▁▂▅▇ du contexte, du coût horaire ou d'un quota sur la session"),
                    m_trend, ["metric", "points", "show_name", "show_value"], color="auto", metric="context",
                    points=12, show_name=True, show_value=False),
    "duration": module(_("Duration", "Durée"), _("Session duration", "Durée de la session"), m_duration,
                       style="dim"),
    "api_duration": module(_("API time", "Durée API"), _("Time spent waiting for the API", "Temps passé à attendre l'API"),
                           m_api_duration, style="dim"),
    "lines": module(_("Lines +/-", "Lignes +/-"), _("Lines added / removed", "Lignes ajoutées / supprimées"), m_lines),
    # workspace
    "dir": module(_("Folder", "Dossier"), _("Current folder", "Dossier courant"), m_dir, ["full"], color="magenta"),
    "branch": module(_("Git branch", "Branche git"), _("Current git branch", "Branche git courante"), m_branch,
                     color="green", join="space"),
    "git_status": module(_("Git status", "Statut git"),
                         _("Changed files ●, ahead ↑ / behind ↓, stash ⚑", "Fichiers modifiés ●, avance ↑ / retard ↓, stash ⚑"),
                         m_git_status, ["changes", "sync", "stash"], join="space", changes=True, sync=True, stash=True),
    "repo": module(_("Repository", "Dépôt"), _("owner/name of the origin remote", "owner/nom du dépôt (remote origin)"),
                   m_repo, style="dim"),
    "worktree": module("Worktree", _("Session worktree", "Worktree de la session"), field("worktree.name", "⎇ {}"),
                       color="teal"),
    "pr": module("PR", _("Open PR + review state (clickable)", "PR ouverte + état de review (cliquable)"), m_pr,
                 color="blue"),
    # limits
    "quota_5h": module(_("5h quota", "Quota 5h"), _("5-hour window usage + reset", "Usage de la fenêtre de 5h + reset"),
                       quota("rate_limits.five_hour", "%H:%M", 5 * 3600), WINDOW_OPTS, color="auto", label="5h",
                       width=20, bar="blocks", pct=True, reset=True, remaining=True, forecast=False, format=""),
    "quota_7d": module(_("Weekly quota", "Quota semaine"), _("Weekly usage + reset", "Usage hebdomadaire + reset"),
                       quota("rate_limits.seven_day", "%a %Hh", 7 * 86400), WINDOW_OPTS, color="auto",
                       label=_("7d", "7j"), width=20, bar="blocks", pct=True, reset=True, remaining=True,
                       forecast=False, format=""),
    "spend": module(_("Spend", "Budget"), _("Spend vs limit (Claude apps gateway)", "Dépense vs limite (gateway Claude apps)"),
                    quota("rate_limits.spend_limit", "%d/%m"), QUOTA_OPTS, color="auto", label=_("spend", "budget"),
                    width=20, bar="blocks", pct=True, reset=True, remaining=False, format=""),
    # misc
    "clock": module(_("Clock", "Heure"), _("Current time", "Heure actuelle"), m_clock, ["format"], style="dim",
                    format="%H:%M"),
    "text": module(_("Text", "Texte libre"), _("Any fixed text", "Un texte fixe de ton choix"), m_text, ["text"],
                   text="✻", color="claude"),
    "cmd": module(_("Command", "Commande"),
                  _("Output of a shell command (gets the JSON on stdin)", "Sortie d'une commande shell (reçoit le JSON sur stdin)"),
                  m_cmd, ["command"], command="date +%A"),
    # layout & decoration
    "spacer": module(_("Spacer", "Espace"), _("Blank of a given width", "Un blanc de la largeur voulue"), m_spacer,
                     ["width"], width=4, join="none"),
    "newline": module(_("Line break", "Saut de ligne"),
                      _("Breaks the line here · alone or doubled: blank line", "Coupe la ligne ici · seul ou doublé : ligne vide"),
                      lambda c, o: None, join="space"),
    "rule": module(_("Rule", "Trait"),
                   _("Horizontal line ─── filling the width, optional title", "Ligne horizontale ─── qui remplit la largeur, titre possible"),
                   m_rule, ["char", "width", "title", "title_pos", "title_color"],
                   color="gray", char="thin", width=0, title="", title_pos="left", title_color="default"),
    "sep": module(_("Separator", "Séparateur"), _("A separator you place yourself: │ ┃ · • / ❯ »…", "Un séparateur à placer à la main : │ ┃ · • / ❯ »…"),
                  m_sep, ["symbol", "spaces"], choices={"symbol": SEP_CHARS}, color="gray", symbol="│", spaces=True),
    "deco": module(_("Ornament", "Ornement"), _("A decorative symbol: ✻ ✦ ◆ ● ▸ ★ ░▒▓…", "Un symbole décoratif : ✻ ✦ ◆ ● ▸ ★ ░▒▓…"),
                   m_deco, ["symbol", "count"], color="claude", symbol="✻", count=1),
}

# The categories of the add dialog (a), in order: every element of MODULES is in exactly one (a test checks it)
CATEGORIES = [
    (_("Model & session", "Modèle et session"),
     ["model", "effort", "thinking", "fast", "output_style", "session", "agent", "vim", "version", "update"]),
    (_("Context & tokens", "Contexte et tokens"), ["context", "over200k", "tokens", "cache"]),
    (_("Cost & time", "Coût et temps"), ["cost", "burn", "spent", "trend", "duration", "api_duration", "clock"]),
    (_("Project & git", "Projet et git"), ["dir", "branch", "git_status", "repo", "worktree", "pr", "lines"]),
    (_("Limits", "Limites"), ["quota_5h", "quota_7d", "spend"]),
    (_("Text & layout", "Texte et décor"), ["text", "cmd", "spacer", "newline", "rule", "sep", "deco"]),
]

# What an element needs to show anything, for the add dialog (the others always show)
_GIT = _("a git repository; hidden elsewhere", "un dépôt git ; masqué ailleurs")
NEEDS = {
    "agent": _("a session started with --agent", "une session lancée avec --agent"),
    "vim": _("vim mode on in Claude Code", "le mode vim actif dans Claude Code"),
    "thinking": _("extended thinking on", "la réflexion étendue active"),
    "fast": _("fast mode on", "le mode rapide actif"),
    "update": _("a ccbar installed by hand (not by a package manager or git)",
                "un ccbar installé à la main (pas par un gestionnaire de paquets ni git)"),
    "over200k": _("a context over 200k tokens", "un contexte de plus de 200k tokens"),
    "trend": _("a few refreshes of the session", "quelques rafraîchissements de la session"),
    "branch": _GIT, "git_status": _GIT,
    "repo": _("a git repository with a remote", "un dépôt git avec un remote"),
    "worktree": _("a session in a worktree", "une session dans un worktree"),
    "pr": _("an open pull request for the branch", "une pull request ouverte pour la branche"),
    "quota_5h": _("a claude.ai subscription, from the first response", "un abonnement claude.ai, dès la 1re réponse"),
    "quota_7d": _("a claude.ai subscription, from the first response", "un abonnement claude.ai, dès la 1re réponse"),
    "spend": _("a gateway with a spend limit", "une gateway avec une limite de dépense"),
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
               _("k tokens", "k tokens")),
    "lines": (_num("cost.total_lines_added", "cost.total_lines_removed"), _("lines", "lignes")),
    "spent": (spent_value, "$"),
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
    "branch": lambda c: [m_branch(c, {})],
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
            raise ValueError(_(f"cannot read '{part}'", f"illisible : « {part} »"))
        field = m.group(2).lower()
        if field not in WHEN_FIELDS:
            raise ValueError(_(f"unknown field '{field}' (fields: {', '.join(WHEN_FIELDS)})",
                               f"champ inconnu « {field} » (champs : {', '.join(WHEN_FIELDS)})"))
        if m.group(3) is None:
            clauses.append((field, bool(m.group(1)), None))
            continue
        patterns = [p.strip() for p in m.group(4).split("|")]
        if patterns[0].startswith("="):
            raise ValueError(_(f"one = is enough in '{part}'", f"un seul = suffit dans « {part} »"))
        if not all(patterns):
            raise ValueError(_(f"empty value in '{part}'", f"valeur vide dans « {part} »"))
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
