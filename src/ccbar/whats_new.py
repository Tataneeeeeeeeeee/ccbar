"""What's new in each version, for the editor's "What's new" screen and ccbar update (only ccbar.py is installed:
the changelog is not), and the last version whose news you saw."""

import json
import sys

from . import __version__
from .config import write_json
from .i18n import _
from .paths import STATE_PATH
from .update import parse_version

# A few lines per version, written for the people who use ccbar, in English and French: the newest first. A test
# checks that the version being released has its lines.
WHATS_NEW = {
    "2.3.0": [
        ("P in Presets and Themes proposes one of your presets, your layout or one of your themes to the gallery: "
         "a dialog checks it, then opens the GitHub issue for you.",
         "P dans Presets et Thèmes propose un de tes presets, ta disposition ou un de tes thèmes à la galerie : une "
         "fenêtre le vérifie, puis ouvre l'issue GitHub pour toi."),
        ("This screen: after an update, the editor shows what changed. w in Settings or in the key list (?) shows "
         "it again.",
         "Cet écran : après une mise à jour, l'éditeur montre ce qui a changé. w dans Réglages ou dans la liste des "
         "touches (?) le remontre."),
        ("ccbar completion powershell --install turns on Tab completion in PowerShell in one command; --uninstall "
         "takes it out.",
         "ccbar completion powershell --install active la complétion Tab dans PowerShell en une commande ; "
         "--uninstall la retire."),
        ("ccbar update tells what the version it installed brings.",
         "ccbar update dit ce qu'apporte la version qu'il installe."),
    ],
    "2.2.0": [
        ("e in Themes edits a theme's colors, live on your layout: darker, lighter, or a hex code you type.",
         "e dans Thèmes modifie les couleurs d'un thème, que ta disposition montre en direct : plus sombre, plus "
         "clair, ou un code hex tapé."),
        ("Tab completion in PowerShell: ccbar completion powershell, like bash, zsh and fish.",
         "La complétion Tab dans PowerShell : ccbar completion powershell, comme bash, zsh et fish."),
        ("Home and End go to the first and last row in the add dialog and the key list too.",
         "Début et Fin vont à la première et à la dernière ligne dans l'ajout et la liste des touches aussi."),
    ],
    "2.1.0": [
        ("Themes, Usage and Settings are full views, like Presets: tab goes from one to the next.",
         "Thèmes, Usage et Réglages sont des vues entières, comme Presets : tab passe de l'une à l'autre."),
        ("n in Themes makes a theme of yours from any theme, d deletes one of yours, and the gallery's themes "
         "preview on your layout.",
         "n dans Thèmes fait un thème à toi depuis n'importe quel thème, d en supprime un des tiens, et les thèmes "
         "de la galerie s'essaient sur ta disposition."),
        ("g in Usage sets your budgets.", "g dans Usage règle tes budgets."),
        ("In ASCII mode ⏎ reads Enter, and in French the dates have French day names.",
         "En mode ASCII ⏎ s'écrit Enter, et en français les dates ont des noms de jours français."),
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
        json.dump([[v, [list(pair) for pair in lines]] for v, lines in news], sys.stdout)  # ASCII: any console
        print()
        return
    for version, lines in news:
        print(_(f"What's new in {version}:", f"Nouveautés de la {version} :"))
        for line in lines:
            print("  • " + _(*line))
