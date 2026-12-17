"""What the session's transcript says that Claude Code's JSON does not: Claude's task list, the tool it is running,
the subagents at work and the compactions. Read a few new lines at a time.

Claude Code sends the path of the session's transcript (transcript_path), a JSON line per event that grows during
the session, up to tens of megabytes. A render is a new process, so reading it whole at each refresh would cost more
than the rest of the render: the state below is kept in TRANSCRIPTS with the offset it was read to, and the next
render reads only the lines written since. A transcript that shrank or was replaced is read again from its start."""

import datetime
import json
import os
import re

from .helpers import get
from .paths import TRANSCRIPTS


TRANSCRIPTS_KEPT = 8  # transcripts whose state is kept: one per session open at the same time
READ_MAX = 64 * 1024 * 1024  # bytes read at most in one render; the rest waits for the next ones
TEXT_MAX = 60  # characters kept of a task, a command or a file name
DONE_STATUSES = ("completed", "failed", "killed", "stopped", "error", "cancelled")
CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]+")


def empty_state():
    return {"todos": None, "tasks": {}, "next_task": 1, "list": None, "pending": {}, "last": None, "calls": 0,
            "agents": {}, "compacts": 0, "compact_at": None, "idle": False}


def clean(text, limit=TEXT_MAX):
    """One line of plain text: no control characters (a command could hold escape sequences), at most `limit`
    characters."""
    text = CONTROL.sub(" ", str(text or "")).strip()
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit - 1] + "…"


def epoch(stamp):
    """Seconds since the epoch of a transcript's timestamp (2026-12-17T10:00:00.000Z), None if it is not one."""
    if not isinstance(stamp, str):
        return None
    try:
        return datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def tool_target(name, args):
    """What a tool works on, short: the file of an edit, the first line of a command, a search's pattern."""
    if not isinstance(args, dict):
        return ""
    for key in ("file_path", "notebook_path", "path"):
        if isinstance(args.get(key), str) and args[key]:
            return clean(os.path.basename(args[key].rstrip("/\\")) or args[key])
    if name == "Bash" and isinstance(args.get("command"), str):
        return clean(args["command"].strip().splitlines()[0] if args["command"].strip() else "")
    if isinstance(args.get("url"), str):
        m = re.match(r"[a-z]+://([^/?#]+)", args["url"], re.I)
        return clean(m.group(1) if m else args["url"])
    for key in ("pattern", "query", "description", "skill", "subject", "prompt"):
        if isinstance(args.get(key), str) and args[key]:
            return clean(args[key])
    return ""


def tool_name(name):
    """A tool's name as it shows: an MCP tool without its server's prefix (mcp__github__create_pr → create_pr)."""
    name = str(name or "")
    return clean(name.rsplit("__", 1)[-1] if name.startswith("mcp__") else name, 30)


def on_tool_use(st, block):
    name, args, use_id = block.get("name"), block.get("input"), block.get("id")
    if not isinstance(name, str):
        return
    st["calls"] += 1
    st["idle"] = False
    st["last"] = [tool_name(name), tool_target(name, args), False]
    if isinstance(use_id, str):
        st["pending"][use_id] = name
        if len(st["pending"]) > 50:  # results that never came (an interrupted session): forget the oldest
            st["pending"] = dict(list(st["pending"].items())[-50:])
    args = args if isinstance(args, dict) else {}
    if name in ("Agent", "Task") and isinstance(use_id, str):  # a subagent, at work until its result comes
        st["agents"][use_id] = clean(args.get("description") or args.get("subagent_type") or "agent", 40)
    elif name == "TodoWrite" and isinstance(args.get("todos"), list):
        st["todos"] = [[str(t.get("status") or "pending"), clean(t.get("activeForm") or t.get("content"))]
                       for t in args["todos"] if isinstance(t, dict)]
        st["list"] = "todos"
    elif name == "TaskCreate":
        tid = str(st["next_task"])
        st["next_task"] += 1
        st["tasks"][tid] = ["pending", clean(args.get("activeForm") or args.get("subject"))]
        st["list"] = "tasks"
    elif name == "TaskUpdate" and args.get("taskId") is not None:
        task = st["tasks"].get(str(args["taskId"]))
        if task is not None:
            if args.get("status") == "deleted":
                del st["tasks"][str(args["taskId"])]
            elif isinstance(args.get("status"), str):
                task[0] = args["status"]
            if args.get("activeForm") or args.get("subject"):
                task[1] = clean(args.get("activeForm") or args.get("subject"))
            st["list"] = "tasks"


def on_tool_result(st, block, result):
    use_id = block.get("tool_use_id")
    name = st["pending"].pop(use_id, None) if isinstance(use_id, str) else None
    if st["last"] and not st["pending"]:
        st["last"][2] = True  # done: nothing runs any more
    if use_id in st["agents"]:
        description = st["agents"].pop(use_id)
        if isinstance(result, dict) and (result.get("isAsync") or result.get("status") == "async_launched") \
                and isinstance(result.get("agentId"), str):
            st["agents"][result["agentId"]] = description  # it goes on in the background, until its notice
    if name == "TaskCreate" and isinstance(result, dict):
        # the id Claude Code gave the task, when its result names it (else the count above stays right)
        task = result.get("task") if isinstance(result.get("task"), dict) else {}
        real = task.get("id")
        last = str(st["next_task"] - 1)
        if real is not None and str(real) != last and last in st["tasks"]:
            st["tasks"][str(real)] = st["tasks"].pop(last)


NOTICE = re.compile(r"<task-notification>.*?</task-notification>", re.S)


def on_user_text(st, text):
    """A user message: a background task's notice ends the subagent it names; a prompt starts a turn."""
    if not end_agents(st, text):
        st["idle"] = False


def end_agents(st, text):
    """End the subagents the background tasks' notices in text say are over; whether there was a notice."""
    notices = NOTICE.findall(text)
    for notice in notices:
        status = re.search(r"<status>([^<]*)</status>", notice)
        if status and status.group(1).strip() in DONE_STATUSES:
            for tag in ("task-id", "tool-use-id"):
                m = re.search(rf"<{tag}>([^<]*)</{tag}>", notice)
                if m:
                    st["agents"].pop(m.group(1).strip(), None)
    return bool(notices)


def read_line(st, line):
    # most lines are of no interest here: skip them before decoding them
    if '"tool_use' not in line and "compact_boundary" not in line and "turn_duration" not in line \
            and '"user"' not in line and "task-notification" not in line:
        return
    try:
        d = json.loads(line)
    except ValueError:
        return
    if not isinstance(d, dict) or d.get("isSidechain"):
        return
    kind = d.get("type")
    if kind == "queue-operation":  # a notice that came while Claude was busy waits in a queue
        content = d.get("content")
        text = content if isinstance(content, str) else json.dumps(content) if isinstance(content, list) else ""
        if "<task-notification>" in text:
            end_agents(st, text)
        return
    if kind == "system":
        if d.get("subtype") == "compact_boundary":
            st["compacts"] += 1
            st["compact_at"] = epoch(d.get("timestamp"))
        elif d.get("subtype") == "turn_duration":
            st["idle"] = True
            st["pending"] = {}
            if st["last"]:
                st["last"][2] = True
        return
    msg = d.get("message")
    content = msg.get("content") if isinstance(msg, dict) else None
    if kind == "assistant" and isinstance(content, list):
        for block in content:
            if isinstance(block, dict) and block.get("type") == "tool_use":
                on_tool_use(st, block)
    elif kind == "user":
        if isinstance(content, str):
            if not d.get("isMeta") and not d.get("isCompactSummary"):
                on_user_text(st, content)
        elif isinstance(content, list):
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_result":
                    on_tool_result(st, block, d.get("toolUseResult"))
                elif block.get("type") == "text" and not d.get("isMeta"):
                    on_user_text(st, str(block.get("text") or ""))


def _read_states():
    try:
        with open(TRANSCRIPTS, encoding="utf-8") as f:
            known = json.load(f)
    except (OSError, ValueError):
        return {}
    return known if isinstance(known, dict) else {}


def _write_states(known):
    tmp = f"{TRANSCRIPTS}.tmp{os.getpid()}"
    try:
        os.makedirs(os.path.dirname(TRANSCRIPTS), exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(known, f, ensure_ascii=False)
        os.replace(tmp, TRANSCRIPTS)
    except OSError:  # a folder ccbar cannot write, or another render replacing it at the same time (Windows)
        try:
            os.remove(tmp)
        except OSError:
            pass


def read_transcript(path):
    """The state of the transcript at path, read on from where the last render stopped; None when there is no
    such file."""
    try:
        info = os.stat(path)
    except (OSError, TypeError, ValueError):
        return None
    known = _read_states()
    entry = known.get(path)
    fresh = not (isinstance(entry, dict) and isinstance(entry.get("state"), dict)
                 and entry.get("ino") == info.st_ino and isinstance(entry.get("offset"), int)
                 and 0 <= entry["offset"] <= info.st_size)
    if fresh:
        entry = {"ino": info.st_ino, "offset": 0, "state": empty_state()}
    state = dict(empty_state(), **entry["state"])
    if entry["offset"] == info.st_size and not fresh:
        return state
    try:
        with open(path, "rb") as f:
            f.seek(entry["offset"])
            chunk = f.read(READ_MAX)
    except OSError:
        return state if not fresh else None
    end = chunk.rfind(b"\n") + 1  # a line still being written waits for the next render
    for line in chunk[:end].decode("utf-8", "replace").splitlines():
        read_line(state, line)
    entry = {"ino": info.st_ino, "offset": entry["offset"] + end, "state": state}
    known.pop(path, None)
    known[path] = entry
    _write_states(dict(list(known.items())[-TRANSCRIPTS_KEPT:]))
    return state


TRANSCRIPT_SAMPLE = {
    "todos": [["completed", "Reading the auth module"], ["completed", "Writing the token refresh"],
              ["completed", "Updating the callers"], ["in_progress", "Running the tests"],
              ["pending", "Fixing what fails"], ["pending", "Updating the docs"], ["pending", "Writing the changelog"]],
    "tasks": {}, "next_task": 1, "list": "todos", "pending": {"toolu_sample": "Edit"},
    "last": ["Edit", "render.py", False], "calls": 128,
    "agents": {"toolu_a": "review the auth flow", "toolu_b": "search the docs"},
    "compacts": 1, "compact_at": None, "idle": False,
}


def session_transcript(c):
    """The transcript's state for this render (read once a render, whatever the number of elements using it);
    the sample's in a preview with sample data."""
    if c.sample:
        return dict(TRANSCRIPT_SAMPLE, compact_at=c.now - 25 * 60)
    cached = getattr(c, "_transcript", False)
    if cached is False:
        path = get(c.d, "transcript_path")
        cached = read_transcript(path) if isinstance(path, str) and path else None
        c._transcript = cached
    return cached


def task_list(st):
    """[(status, text)] of Claude's task list: the last one it wrote, TodoWrite's or the task tools'."""
    if not st:
        return []
    if st.get("list") == "tasks":
        return [tuple(t) for t in st["tasks"].values() if isinstance(t, list) and len(t) == 2]
    return [tuple(t) for t in st.get("todos") or [] if isinstance(t, list) and len(t) == 2]
