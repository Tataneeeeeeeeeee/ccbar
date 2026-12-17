"""What's new in each version, for the editor's "What's new" screen and ccbar update (only ccbar.py is installed:
the changelog is not), and the last version whose news you saw."""

import json
import sys

from . import __version__
from .config import write_json
from .i18n import _
from .paths import STATE_PATH
from .update import parse_version

# A few lines per version, written for the people who use ccbar, in English (each language's table translates them,
# _(line) shows them): the newest first. A test checks that the version being released has its lines: 3 to 6
# for a minor version, 1 to 6 for a patch (2.5.1).
WHATS_NEW = {
    "2.9.0": [
        "Claude at work, in the add dialog (a): Claude's task list, the tool it is running, its subagents and the "
        "compactions.",
        "The PR element can show the pull request's CI checks (CI checks, with gh), and the battery, processor and "
        "memory have elements too.",
        "A cmd element can keep its output a while (Run again after), and the py element shows an element of yours "
        "written in Python.",
        "ccbar render --format puts the status line in tmux, waybar or polybar, and ccbar watch is a live dashboard.",
        "ccbar export line.svg makes a picture of your status line, to share it.",
    ],
    "2.8.0": [
        "ccbar theme import FILE makes a theme of your terminal's colors (Alacritty, Kitty, iTerm2, Ghostty…); i in "
        "Themes (t) does the same.",
        "The desktop alerts can say when a 5-hour or weekly quota is available again: Back after, in Settings (g).",
        "ccbar stats shows the last days at a glance: cost per day, quota peaks, busiest hours.",
        "More of what Claude Code sends: Added folders, cache misses, the spend limit in dollars, the folder from the "
        "project, the linked git worktree.",
        "The status line starts faster, and ccbar doctor --time says what a render's time is made of.",
    ],
    "2.7.0": [
        "The quota forecasts can follow your recent pace, so a sudden burst shows early: Pace, in a quota's "
        "options, and in Settings (g) for the alerts.",
        "ccbar demo --mine adds your own presets and themes to the tour, and ccbar demo --only-mine shows only "
        "yours.",
        "On a narrow terminal, elements first take short forms that still read, such as Op5.5, hi and 25m, before "
        "anything is cut.",
        "The website's gallery shows every preset in every theme, live: ethanvertforest.fr/ccbar/gallery.html.",
    ],
    "2.6.2": [
        "A preview no longer runs the shell commands of a layout whose lines are in the old format (a plain list): "
        "it shows them as ‹cmd›.",
        "It affected ccbar preview URL, ccbar demo and the gallery in the editor; loading a layout always asked "
        "first.",
    ],
    "2.6.1": [
        "A narrow status line no longer goes past the edge: elements get shorter, then are cut with …, and a frame "
        "stays closed.",
        "The docs are in French too, in docs/fr and on the website: ethanvertforest.fr/ccbar/fr.",
    ],
    "2.6.0": [
        "The desktop alerts also warn before a quota or the context runs out at your pace: Warn ahead, in Settings "
        "(g), says how many minutes ahead.",
        "ccbar restore shows what it changes, setting by setting, and ccbar restore --undo takes a restore back.",
        "ccbar backup lists the shell commands the file holds, so you can check them before you send it.",
        "ccbar demo shows every preset and theme in your terminal, one after the other.",
        "ccbar has a website: the docs, the gallery and the changelog, at ethanvertforest.fr/ccbar.",
    ],
    "2.5.2": [
        "Type a color as the editor shows it in your language (rouge, rojo, rot), and none as aucun, ninguno or "
        "keins in ccbar theme use.",
        "The commands' messages leave no English word in French, Spanish and German either.",
    ],
    "2.5.1": [
        "French, Spanish and German leave no English word in the status line and the editor: tokens, effort, colors, "
        "styles and the theme none.",
        "A wrapped text no longer leaves a short word alone on its last line, as on the welcome screen.",
    ],
    "2.5.0": [
        "Every element's name shows in your language in the editor, Prompt cache and Fast mode included.",
        "This folder, in Settings (g): f gives the folder you are in a layout of its own, f again takes it away.",
        "Plain ccbar in a folder that has its own layout edits that layout, and s saves it there.",
        "The gallery has six new presets and six new themes: see them in Presets (o) and Themes (t).",
        "A row with a Spent element no longer goes past the edge of a narrow terminal.",
    ],
    "2.4.0": [
        "ccbar speaks Spanish and German too, next to English and French.",
        "The Language setting (g, under Look) picks one whatever your locale; auto follows it, as before.",
        "A click on w what's new in the About block of Settings opens this screen, as the key does.",
        "The share dialog never cuts its link: when it does not fit, the link goes to a file and the dialog says "
        "where.",
    ],
    "2.3.0": [
        "P in Presets and Themes proposes one of your presets, your layout or one of your themes to the gallery: "
        "a dialog checks it, then opens the GitHub issue for you.",
        "This screen: after an update, the editor shows what changed. w in Settings or in the key list (?) shows "
        "it again.",
        "ccbar completion powershell --install turns on Tab completion in PowerShell in one command; --uninstall "
        "takes it out.",
        "ccbar update tells what the version it installed brings.",
    ],
    "2.2.0": [
        "e in Themes edits a theme's colors, live on your layout: darker, lighter, or a hex code you type.",
        "Tab completion in PowerShell: ccbar completion powershell, like bash, zsh and fish.",
        "Home and End go to the first and last row in the add dialog and the key list too.",
    ],
    "2.1.0": [
        "Themes, Usage and Settings are full views, like Presets: tab goes from one to the next.",
        "n in Themes makes a theme of yours from any theme, d deletes one of yours, and the gallery's themes "
        "preview on your layout.",
        "g in Usage sets your budgets.",
        "In ASCII mode ⏎ reads Enter, and in French the dates have French day names.",
    ],
}


def version_seen():
    """The last version whose news you saw (state.json), or None."""
    try:
        with open(STATE_PATH, encoding="utf-8") as f:
            seen = json.load(f).get("seen")
    except (OSError, ValueError, AttributeError):
        return None
    return seen if isinstance(seen, str) and parse_version(seen) else None


def remember_seen(version=None):
    """Remember that you saw the news up to `version` (this one by default; never an older one than before: a
    downgrade keeps it)."""
    version = version or __version__
    try:
        with open(STATE_PATH, encoding="utf-8") as f:
            state = json.load(f)
        if not isinstance(state, dict):
            state = {}
    except (OSError, ValueError):
        state = {}
    seen = version_seen()
    if seen and parse_version(seen) >= parse_version(version):
        return
    try:
        write_json(STATE_PATH, dict(state, seen=version))
    except OSError:
        pass


def news_since(since=None, upto=None):
    """[(version, [(en, fr)])] of the versions after `since` (None: all of them) up to `upto` (this one), the
    newest first."""
    low, high = (parse_version(since) + (0, 0, 0))[:3] if since else (), parse_version(upto or __version__)
    versions = sorted((v for v in WHATS_NEW if low < parse_version(v) <= high), key=parse_version, reverse=True)
    return [(v, WHATS_NEW[v]) for v in versions]


def news_at_start(first):
    """What the editor shows as it opens: the versions you have not seen, newest first. None on the first launch
    (the welcome shows; this version counts as seen), nor when nothing is new. Without a state file, a config
    means ccbar was there before it kept one: an update from the version before this one."""
    if first:
        remember_seen()
        return []
    seen = version_seen()
    if seen is None:
        older = [v for v in WHATS_NEW if parse_version(v) < parse_version(__version__)]
        seen = max(older, key=parse_version) if older else None
    news = news_since(seen)
    if not news:
        remember_seen()
    return news


def cmd_whats_new(args):
    """ccbar whats-new [SINCE] [--json] (not listed): the news of the versions after SINCE (by default this one's).
    ccbar update runs it with the file it installed, so that the new version tells its own news."""
    args = list(args)
    as_json = "--json" in args
    args = [a for a in args if a != "--json"]
    news = news_since(args[0]) if args and parse_version(args[0]) else news_since()[:1]
    if as_json:
        # [English, in the UI's language] per line, which a copy older than tables reads as [English, French]
        json.dump([[v, [[line, _(line)] for line in lines]] for v, lines in news], sys.stdout)  # ASCII: any console
        print()
        return
    for version, lines in news:
        print(_("What's new in {version}:", version=version))
        for line in lines:
            print("  • " + _(line))
