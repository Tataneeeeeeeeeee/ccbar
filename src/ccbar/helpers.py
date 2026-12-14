"""Text width and clipping, number formats, reading Claude Code's JSON, git, and the render context."""

import json
import os
import re
import time
import unicodedata

from .i18n import _
from .paths import GIT_BRANCHES
from .style import BARS, ascii_mode, seg


def char_width(ch):
    if unicodedata.combining(ch):
        return 0
    return 2 if unicodedata.east_asian_width(ch) in "WF" else 1


def text_width(s):
    if s.isascii():  # one column a character: most of what a render measures
        return len(s)
    return sum(char_width(c) for c in s)


def clip(s, width):
    out, w = "", 0
    for c in s:
        k = char_width(c)
        if w + k > width:
            break
        out += c
        w += k
    return out


def fit(s, width):
    """The text in `width` columns, cut with "…" when it is longer."""
    return s if text_width(s) <= width else clip(s, max(0, width - 1)) + "…" if width > 0 else ""


def segs_width(segs):
    return sum(text_width(s[0]) for s in segs)


def get(data, path, default=None):
    """Dotted lookup in nested dicts; None and missing keys give `default`."""
    cur = data
    for key in path.split("."):
        if isinstance(cur, dict) and cur.get(key) is not None:
            cur = cur[key]
        else:
            return default
    return cur


def fmt_tokens(n):
    n = float(n)
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1000:
        return f"{n / 1000:.1f}k"
    return f"{n:.0f}"


def fmt_tokens_short(n):
    """fmt_tokens without its decimal, for a narrow row: 84k, 1.2M."""
    n = float(n)
    if n >= 999_500:
        m = n / 1_000_000
        return (f"{m:.1f}".rstrip("0").rstrip(".") if m < 9.95 else f"{m:.0f}") + "M"
    if n >= 1000:
        return f"{n / 1000:.0f}k"
    return f"{n:.0f}"


# "Opus 5.5", "Sonnet 4.6 (1M context)", "Claude Haiku 4.5": a family, its version, maybe more
MODEL_NAME = re.compile(r"(?:claude\s+)?([a-z]{3,})[\s-]+(\d+(?:\.\d+)*)(\s*(?:\(.*\)|\[.*\])?)", re.I)


def model_forms(name):
    """The compact forms of a model's name, each shorter than the one before: Opus 5.5 → Op5.5, O5.5, O5 (the
    first letters of its family, then its version); a context size it names stays until the last two
    (Opus 4.6 (1M context) → Opus 4.6 1M, Op4.6 1M, O4.6 1M, O4.6, O4). A name ccbar cannot read has none."""
    m = MODEL_NAME.fullmatch(str(name).strip())
    if not m:
        return []
    family, version, rest = m.groups()
    size = re.search(r"\b(\d+(?:\.\d+)?[km])\b", rest, re.I)
    size = " " + size.group(1).upper() if size else ""
    forms = [f"{family} {version}{size}", family[:2] + version + size,
             family[:1] + version + size, family[:1] + version, family[:1] + version.split(".")[0]]
    out = []
    for form in forms:
        if text_width(form) < text_width(out[-1] if out else name):
            out.append(form)
    return out


def fmt_duration(sec):
    sec = int(sec)
    if sec >= 3600:
        return f"{sec // 3600}h{(sec % 3600) // 60:02d}m"
    if sec >= 60:
        return f"{sec // 60}m{sec % 60:02d}s"
    return f"{sec}s"


def fmt_duration_short(sec, level=1):
    """fmt_duration for a narrow row: 25m (not 25m20s), 1h05 then 1h."""
    sec = int(sec)
    if sec >= 3600:
        return f"{sec // 3600}h" if level > 1 else f"{sec // 3600}h{(sec % 3600) // 60:02d}"
    if sec >= 60:
        return f"{sec // 60}m"
    return f"{sec}s"


def fmt_remaining(epoch, now):
    d = max(0, int(float(epoch) - now))
    if d >= 86400:
        return f"{d // 86400}{_('d')}{(d % 86400) // 3600}h"
    if d >= 3600:
        return f"{d // 3600}h{(d % 3600) // 60:02d}"
    return f"{d // 60}m"


def bar(pct, width, style):
    full, empty = BARS.get(style, BARS["blocks"])
    width = max(0, int(width))
    n = int(round(max(0.0, min(100.0, float(pct))) * width / 100))
    return full * n + empty * (width - n)


def join_spaced(parts):
    """Join groups of segments with single spaces, skipping empty groups."""
    out = []
    for part in parts:
        if part:
            if out:
                out.append(seg(" "))
            out += part
    return out


_git_cache = {}


GIT_ENV = ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_CEILING_DIRECTORIES", "GIT_DISCOVERY_ACROSS_FILESYSTEM")


def git_head(path):
    """The HEAD file of the repository git finds from path, looking up from it as git does: in a .git folder, in
    the folder a .git file names (a worktree, a submodule), or in the folder itself (a bare repository). ""
    when there is none: git would find none either, so it need not be started. None when the environment
    changes how git looks (GIT_DIR...): then only git can tell."""
    if any(os.environ.get(v) for v in GIT_ENV):
        return None
    d = os.path.abspath(path)
    while True:
        dot = os.path.join(d, ".git")
        if os.path.isdir(dot):
            return os.path.join(dot, "HEAD")
        if os.path.isfile(dot):
            try:
                with open(dot, encoding="utf-8") as f:
                    line = f.readline().strip()
            except (OSError, ValueError):
                return None
            return os.path.join(d, line[len("gitdir:"):].strip(), "HEAD") if line.startswith("gitdir:") else None
        if os.path.isfile(os.path.join(d, "HEAD")) and os.path.isdir(os.path.join(d, "objects")) \
                and os.path.isdir(os.path.join(d, "refs")):
            return os.path.join(d, "HEAD")
        parent = os.path.dirname(d)
        if parent == d:
            return ""
        d = parent


def _head_stamp(head):
    if not head:
        return None
    try:
        st = os.stat(head)
    except OSError:
        return None
    return [head, st.st_mtime_ns, st.st_size, st.st_ino]


def git_branch(path):
    """The branch checked out at path (or the commit, detached), None outside a repository. The branch git gave
    is kept in GIT_BRANCHES with the date of HEAD: the next renders, each a new process, show it without
    starting git until HEAD changes (a checkout). A detached HEAD is asked to git each time."""
    hit = _git_cache.get(path)
    if hit and time.time() - hit[0] < 2:
        return hit[1]
    head = git_head(path)
    if head == "":  # not in a repository
        _git_cache[path] = (time.time(), None)
        return None
    stamp = _head_stamp(head)
    known = _read_branches() if stamp else {}
    entry = known.get(path)
    if stamp and isinstance(entry, list) and entry[:-1] == stamp and isinstance(entry[-1], str):
        _git_cache[path] = (time.time(), entry[-1])
        return entry[-1]
    import subprocess  # here, not at the top: a render that runs no command does not load it
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    branch = None
    for args in (["symbolic-ref", "--short", "-q", "HEAD"], ["rev-parse", "--short", "HEAD"]):
        try:
            r = subprocess.run(["git", "-C", path, *args], capture_output=True, text=True, timeout=0.8, env=env)
        except Exception:
            break
        if r.returncode == 0 and r.stdout.strip():
            branch = r.stdout.strip()
            if args[0] == "symbolic-ref" and stamp and stamp == _head_stamp(stamp[0]):
                _write_branches(known, path, stamp + [branch])
            break
    _git_cache[path] = (time.time(), branch)
    return branch


def _read_branches():
    try:
        with open(GIT_BRANCHES, encoding="utf-8") as f:
            known = json.load(f)
    except (OSError, ValueError):
        return {}
    return known if isinstance(known, dict) else {}


def _write_branches(known, path, entry):
    """Keep the branch of path, with the last folders seen (a few: one per project open in Claude Code)."""
    known = {k: v for k, v in known.items() if k != path}
    known[path] = entry
    known = dict(list(known.items())[-20:])
    tmp = f"{GIT_BRANCHES}.tmp{os.getpid()}"
    try:
        os.makedirs(os.path.dirname(GIT_BRANCHES), exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(known, f)
        os.replace(tmp, GIT_BRANCHES)
    except OSError:  # a folder ccbar cannot write, or another render replacing it at the same time (Windows)
        try:
            os.remove(tmp)
        except OSError:
            pass


_status_cache = {}
_show_stash = [True]  # git status --show-stash: the stash count in the same command, from git 2.35


def _git(path, *args, timeout=1.0):
    import subprocess  # here, not at the top: a render that runs no command does not load it
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")  # never take the index lock a running git command needs
    return subprocess.run(["git", "-C", path, *args], capture_output=True, text=True, timeout=timeout, env=env)


def may_have_stash(head):
    """Whether the repository of this HEAD file may have stash entries: the stash's log is there, in its folder or
    the main one of a worktree. True when it cannot tell (no HEAD file known)."""
    if not head:
        return True
    folders = [os.path.dirname(head)]
    try:
        with open(os.path.join(folders[0], "commondir"), encoding="utf-8") as f:  # a worktree's: the main .git
            folders.append(os.path.join(folders[0], f.read().strip()))
    except (OSError, ValueError):
        pass
    for folder in folders:
        try:
            if os.path.getsize(os.path.join(folder, "logs", "refs", "stash")):
                return True
        except OSError:
            pass
    return False


def git_status(path):
    """{changed, ahead, behind, stash} for the repository at path (cached 2 s), or None outside a repository.
    One git command; a second one to count the stash with a git older than 2.35, when there is a stash."""
    hit = _status_cache.get(path)
    if hit and time.time() - hit[0] < 2:
        return hit[1]
    status = None
    head_file = git_head(path)
    if head_file == "":  # not in a repository
        _status_cache[path] = (time.time(), status)
        return status
    import subprocess  # here, not at the top: a render that runs no command does not load it
    try:
        show_stash = _show_stash[0]
        r = _git(path, "status", "--porcelain=v2", "--branch", *(["--show-stash"] if show_stash else []))
        if r.returncode == 129 and show_stash:  # an option this git does not know
            _show_stash[0] = show_stash = False
            r = _git(path, "status", "--porcelain=v2", "--branch")
        if r.returncode == 0:
            status = {"changed": 0, "ahead": 0, "behind": 0, "stash": 0, "branch": None}
            oid, counted = None, False
            for line in r.stdout.splitlines():
                if line.startswith("# branch.head "):
                    head = line[len("# branch.head "):].strip()
                    status["branch"] = None if head == "(detached)" else head
                elif line.startswith("# branch.oid "):
                    oid = line.split()[2]
                elif line.startswith("# branch.ab "):
                    ahead, behind = line.split()[2:4]
                    status["ahead"], status["behind"] = int(ahead), -int(behind)
                elif line.startswith("# stash "):
                    status["stash"], counted = int(line.split()[2]), True
                elif line[:1] in ("1", "2", "u", "?"):
                    status["changed"] += 1
            if not status["branch"] and oid and oid != "(initial)":
                status["branch"] = oid[:7]  # detached: the commit, as git_branch shows it
            if not counted and may_have_stash(head_file):  # a git before 2.35 does not count it in porcelain v2
                s = _git(path, "rev-list", "--walk-reflogs", "--count", "refs/stash")
                if s.returncode == 0 and s.stdout.strip().isdigit():
                    status["stash"] = int(s.stdout.strip())
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        status = None
    _status_cache[path] = (time.time(), status)
    return status


class Ctx:
    """What a module needs to render: the session JSON, the config, the clock."""

    def __init__(self, data, cfg, raw="", sample=False):
        self.d = data if isinstance(data, dict) else {}
        self.cfg = cfg
        self.raw = raw
        self.sample = sample
        self.now = time.time()
        self._history = None
        self.levels = None  # (yellow from, red from) of the element being rendered, when it has its own
        self.ascii = ascii_mode(cfg)

    def history(self):
        from .usage import read_history  # here, not at the top: usage imports helpers
        if self._history is None:
            self._history = read_history()
        return self._history

    def color(self, name, pct=None):
        """Resolve 'auto' to green / yellow / red from a percentage and the thresholds."""
        from .elements import level_color  # here, not at the top: elements imports helpers
        if name != "auto":
            return name
        if pct is None:
            return None
        warn, crit = self.cfg.get("warn", 50), self.cfg.get("crit", 80)
        if self.levels:
            warn, crit = self.levels[0] or warn, self.levels[1] or crit
        return level_color(float(pct), float(warn), float(crit))
