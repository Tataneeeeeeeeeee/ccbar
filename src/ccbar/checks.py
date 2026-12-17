"""The CI checks of the pull request the pr element shows, read by gh in the background.

A render never waits for the network: it reads what the last check found in PR_CHECKS and, when that is old,
starts `ccbar check-pr URL` in the background, which asks gh and writes the answer for the next renders. Checks
still running are asked again sooner than finished ones."""

import json
import os
import re
import time

from .paths import PR_CHECKS


PENDING_AGAIN = 20  # seconds: how old an answer can be while checks run
DONE_AGAIN = 90  # ...once they are all over (a push starts them again)
FAILED_AGAIN = 600  # ...when gh could not answer (not installed, not logged in, offline)
CHECKS_KEPT = 10  # pull requests whose checks are kept
GITHUB_PR = re.compile(r"https://[A-Za-z0-9.-]+/[\w.-]+/[\w.-]+/pull/\d+")


def read_checks():
    try:
        with open(PR_CHECKS, encoding="utf-8") as f:
            known = json.load(f)
    except (OSError, ValueError):
        return {}
    return known if isinstance(known, dict) else {}


def write_checks(known):
    tmp = f"{PR_CHECKS}.tmp{os.getpid()}"
    try:
        os.makedirs(os.path.dirname(PR_CHECKS), exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(dict(list(known.items())[-CHECKS_KEPT:]), f)
        os.replace(tmp, PR_CHECKS)
    except OSError:
        try:
            os.remove(tmp)
        except OSError:
            pass


def pr_checks(url, now):
    """{passed, failed, pending} of the pull request at url as the last check found them, or None; starts a check
    in the background when that one is old."""
    if not (isinstance(url, str) and GITHUB_PR.fullmatch(url)):
        return None
    known = read_checks()
    entry = known.get(url) if isinstance(known.get(url), dict) else {}
    found = entry.get("checks") if isinstance(entry.get("checks"), dict) else None
    again = FAILED_AGAIN if found is None and "checks" in entry else \
        PENDING_AGAIN if not found or found.get("pending") else DONE_AGAIN
    started = entry.get("started")
    if not (isinstance(started, (int, float)) and 0 <= now - started < again):
        from .update import check_in_background  # here, not at the top: update imports config, which imports usage
        known.pop(url, None)
        known[url] = dict(entry, started=now)  # first, so that the next renders do not start one too
        write_checks(known)
        try:
            check_in_background("check-pr", url)
        except OSError:
            pass
    return found


def count_checks(rollup):
    """{passed, failed, pending} from gh's statusCheckRollup: check runs (status, conclusion) and commit statuses
    (state). A skipped or neutral check counts as passed."""
    out = {"passed": 0, "failed": 0, "pending": 0}
    for check in rollup if isinstance(rollup, list) else []:
        if not isinstance(check, dict):
            continue
        state = str(check.get("conclusion") or check.get("state") or "").upper()
        status = str(check.get("status") or "").upper()
        if status and status != "COMPLETED" and not check.get("conclusion"):
            out["pending"] += 1
        elif state in ("SUCCESS", "NEUTRAL", "SKIPPED"):
            out["passed"] += 1
        elif state in ("PENDING", "EXPECTED", "QUEUED", "IN_PROGRESS", ""):
            out["pending"] += 1
        else:  # FAILURE, ERROR, CANCELLED, TIMED_OUT, ACTION_REQUIRED, STARTUP_FAILURE, STALE
            out["failed"] += 1
    return out


def cmd_check_pr(args):
    """The pr element's check (ccbar check-pr URL): asks gh, writes what it found for the next renders."""
    import subprocess
    url = args[0] if args else ""
    if not GITHUB_PR.fullmatch(url):
        return
    found = None
    try:
        r = subprocess.run(["gh", "pr", "view", url, "--json", "statusCheckRollup"], capture_output=True, text=True,
                           timeout=30, stdin=subprocess.DEVNULL, env=dict(os.environ, GH_PROMPT_DISABLED="1"))
        if r.returncode == 0:
            found = count_checks(json.loads(r.stdout).get("statusCheckRollup"))
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
        pass
    known = read_checks()
    entry = known.pop(url, None)
    known[url] = dict(entry if isinstance(entry, dict) else {}, checks=found, checked=time.time())
    write_checks(known)
