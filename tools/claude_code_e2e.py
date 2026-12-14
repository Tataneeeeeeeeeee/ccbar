"""Run the real Claude Code with ccbar as its status line, and check what it shows.

  python3 tools/claude_code_e2e.py [--claude PATH] [--keep]

Claude Code starts in a pseudo-terminal, with a throwaway config folder, no account, a fake API key and an
API address that answers nothing: no request leaves the machine and nothing is sent. Its working folder is a
linked git worktree of a throwaway repository with an origin remote, and it gets a folder with --add-dir, so
that its JSON has the fields of a repository, a worktree and an added folder; the keys of that JSON are
printed, without their values. Its statusLine runs this
checkout's ccbar.py with a known layout. Once the status line is drawn, the screen is read (with pyte) and
checked against what ccbar renders itself for the JSON Claude Code sent:

- the status line appears, every row of it, where ccbar puts it (Claude Code indents it by 2 columns);
- a row that starts with spaces (a centered element) is not trimmed;
- Claude Code passes its width in COLUMNS, and ccbar renders at that width minus 4;
- the JSON holds the fields ccbar reads.

Exit 1 with what differs, and the screen, when something does. CI runs it on a schedule (claude-code.yml), so
that a change on Claude Code's side shows up without a commit here. Needs `claude` on the PATH and pyte.
"""
import json
import os
import re
import select
import shutil
import struct
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLS, ROWS = 100, 30
INDENT = 2  # Claude Code draws the status line 2 columns in
KEY = "sk-ant-api03-" + "e2e" * 30  # never sent: the API address below answers nothing
LAYOUT = {"lines": [
    {"left": [{"type": "text", "text": "E2E-LEFT"}, {"type": "model"}], "center": [],
     "right": [{"type": "version"}, {"type": "text", "text": "E2E-RIGHT"}]},
    {"left": [], "center": [{"type": "text", "text": "E2E-CENTER"}], "right": []},
]}
# What ccbar reads from Claude Code's JSON: a missing one is an element that shows nothing.
FIELDS = ["session_id", "transcript_path", "cwd", "model.id", "model.display_name", "workspace.current_dir",
          "workspace.project_dir", "version", "cost.total_cost_usd", "cost.total_duration_ms",
          "cost.total_lines_added", "cost.total_lines_removed", "context_window.context_window_size",
          "context_window.total_input_tokens", "context_window.total_output_tokens", "exceeds_200k_tokens",
          "cost.total_api_duration_ms", "output_style.name", "workspace.added_dirs"]
# ...and from a linked worktree of a repository with an origin remote (when git made one: see setup())
GIT_FIELDS = ["workspace.repo.host", "workspace.repo.owner", "workspace.repo.name", "workspace.git_worktree"]
ANSI = re.compile(r"\x1b\[[0-9;]*m|\x1b\]8;;[^\x07]*\x07")


def field(data, path):
    for part in path.split("."):
        if not isinstance(data, dict) or part not in data:
            return False
        data = data[part]
    return True


def key_tree(data, prefix=""):
    """Every key of the JSON, dotted, with the type of its value but not the value: what Claude Code sends,
    printed in CI without a path or an id of the runner."""
    out = []
    for key in sorted(data):
        value, path = data[key], prefix + key
        if isinstance(value, dict) and value:
            out += key_tree(value, path + ".")
        else:
            kind = ("null" if value is None else "bool" if isinstance(value, bool) else
                    "number" if isinstance(value, (int, float)) else "string" if isinstance(value, str) else
                    f"list of {len(value)}" if isinstance(value, list) else "{}")
            out.append(f"{path}: {kind}")
    return out


def extra_dir(work):
    """A folder added with --add-dir, next to the working folder: workspace.added_dirs."""
    return os.path.join(os.path.dirname(work), "extra")


def git_worktree(repo, work):
    """The working folder as a linked worktree of a repository with an origin remote, so that Claude Code sends
    workspace.repo and workspace.git_worktree; False without git (the folder is then a plain one)."""
    git = shutil.which("git")
    if not git:
        return False
    quiet = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    try:
        subprocess.run([git, "init", "-q", repo], check=True, **quiet)
        for args in (["remote", "add", "origin", "https://github.com/example/e2e.git"],
                     ["-c", "user.name=e2e", "-c", "user.email=e2e@example.com", "commit", "-q", "--allow-empty",
                      "-m", "e2e"],
                     ["worktree", "add", "-q", "-b", "e2e", work]):
            subprocess.run([git, "-C", repo] + args, check=True, **quiet)
    except (OSError, subprocess.CalledProcessError):
        return False
    return os.path.isdir(work)


def setup(tmp):
    claude, ccbar, work, repo = (os.path.join(tmp, d) for d in ("claude", "ccbar", "work", "repo"))
    for d in (claude, ccbar, extra_dir(work)):
        os.makedirs(d)
    if not git_worktree(repo, work):
        os.makedirs(work)
    command = f'"{sys.executable}" "{os.path.join(ROOT, "ccbar.py")}" render'
    with open(os.path.join(claude, "settings.json"), "w") as f:
        json.dump({"statusLine": {"type": "command", "command": command, "padding": 0}}, f)
    with open(os.path.join(claude, ".claude.json"), "w") as f:  # no first-run screens
        json.dump({"hasCompletedOnboarding": True, "theme": "dark",
                   "customApiKeyResponses": {"approved": [KEY[-20:]], "rejected": []},
                   "projects": {d: {"hasTrustDialogAccepted": True, "hasCompletedProjectOnboarding": True}
                                for d in (work, repo, extra_dir(work))}}, f)
    with open(os.path.join(ccbar, "config.json"), "w") as f:
        json.dump(LAYOUT, f)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ANTHROPIC", "CCBAR", "COLUMNS", "LINES"))}
    env.update(CLAUDE_CONFIG_DIR=claude, CCBAR_HOME=ccbar, CCBAR_LANG="en", ANTHROPIC_API_KEY=KEY,
               ANTHROPIC_BASE_URL="http://127.0.0.1:9", CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1",
               DISABLE_AUTOUPDATER="1", DISABLE_TELEMETRY="1", TERM="xterm-256color")
    return env, work, ccbar


def run_claude(claude, env, work, timeout=60):
    """Claude Code's screen once ccbar's status line is on it (or at the timeout): its rows."""
    import fcntl  # Linux and macOS only, like the pseudo-terminal
    import pty
    import termios

    import pyte
    screen = pyte.Screen(COLS, ROWS)
    stream = pyte.ByteStream(screen)
    pid, fd = pty.fork()
    if pid == 0:
        os.chdir(work)
        os.execve(claude, [claude, "--add-dir", extra_dir(work)], env)
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLS, 0, 0))
    end, seen, answered = time.monotonic() + timeout, None, False
    try:
        while time.monotonic() < end:
            if select.select([fd], [], [], 0.1)[0]:
                try:
                    stream.feed(os.read(fd, 65536))
                except OSError:
                    break
            text = "\n".join(screen.display)
            if not answered and "Yes, add it" in text:  # trust the folder of --add-dir, if Claude Code asks
                time.sleep(0.5)
                os.write(fd, b"\x1b[B")
                time.sleep(0.3)
                os.write(fd, b"\r")
                answered = True
            if all(m in text for m in ("E2E-LEFT", "E2E-RIGHT", "E2E-CENTER")):
                seen = seen or time.monotonic()
                if time.monotonic() - seen > 2:  # let it settle
                    break
    finally:
        os.kill(pid, 9)
        os.waitpid(pid, 0)
        os.close(fd)
    return list(screen.display)


def ccbar_rows(raw, ccbar, columns):
    """What ccbar renders for this input at this width, without its colors."""
    env = dict(os.environ, CCBAR_HOME=ccbar, CCBAR_LANG="en", CCBAR_DOCTOR="1", COLUMNS=str(columns))
    out = subprocess.run([sys.executable, os.path.join(ROOT, "ccbar.py"), "render"], input=raw.encode(),
                         capture_output=True, env=env, check=True).stdout.decode()
    return [ANSI.sub("", row) for row in out.splitlines()]


def check(screen, raw, ccbar):
    problems = []
    data = json.loads(raw)
    in_git = os.path.exists(os.path.join(os.path.dirname(ccbar), "work", ".git"))
    missing = [f for f in FIELDS + (GIT_FIELDS if in_git else []) if not field(data, f)]
    if missing:
        problems.append("Claude Code's JSON lacks " + ", ".join(missing))
    try:
        with open(os.path.join(ccbar, "last-columns")) as f:
            columns = int(f.read())
    except (OSError, ValueError):
        columns = None
    if columns != COLS:
        problems.append(f"Claude Code passed COLUMNS={columns}, its terminal has {COLS}")
    expected = ccbar_rows(raw, ccbar, COLS)
    if len(expected[0]) != COLS - 4 or not expected[0].endswith("E2E-RIGHT"):
        problems.append(f"ccbar rendered {len(expected[0])} columns for a {COLS}-column terminal: {expected[0]!r}")
    top = next((i for i, row in enumerate(screen) if "E2E-LEFT" in row), None)
    if top is None:
        return problems + ["ccbar's status line is not on the screen"]
    for i, want in enumerate(expected):
        got = screen[top + i] if top + i < len(screen) else ""
        if got[:INDENT].strip() or got[INDENT:].rstrip() != want.rstrip():
            problems.append(f"row {i + 1} of the status line:\n    ccbar renders  {' ' * INDENT}{want.rstrip()!r}\n"
                            f"    Claude Code shows {got.rstrip()!r}")
    center = screen[top + 1] if top + 1 < len(screen) else ""
    if "E2E-CENTER" in center and abs(center.index("E2E-CENTER") + 5 - COLS // 2) > 3:
        problems.append(f"the centered row moved (leading spaces trimmed?): {center.rstrip()!r}")
    return problems


def main(argv):
    claude = argv[argv.index("--claude") + 1] if "--claude" in argv else shutil.which("claude")
    if not claude:
        sys.exit("claude_code_e2e: claude is not on the PATH (npm install -g @anthropic-ai/claude-code)")
    version = subprocess.run([claude, "--version"], capture_output=True, text=True).stdout.strip()
    tmp = tempfile.mkdtemp(prefix="ccbar-e2e-")
    try:
        env, work, ccbar = setup(tmp)
        screen = run_claude(claude, env, work)
        try:
            with open(os.path.join(ccbar, "last-input.json"), encoding="utf-8") as f:
                raw = f.read()
        except OSError:
            raw = None
        problems = check(screen, raw, ccbar) if raw else ["Claude Code never ran ccbar (no last-input.json)"]
        print(f"{version}, {COLS}x{ROWS}:")
        print("\n".join(f"  |{row.rstrip()}" for row in screen if row.strip()))
        if raw:
            print("JSON fields (values left out):")
            print("\n".join("  " + line for line in key_tree(json.loads(raw))))
        for p in problems:
            print("✗ " + p)
        if not problems:
            print("✓ ccbar's status line is shown as ccbar renders it")
        return 1 if problems else 0
    finally:
        if "--keep" in argv:
            print("kept", tmp)
        else:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
