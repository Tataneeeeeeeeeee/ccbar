"""Downloads, and the online gallery of presets and themes (ccbar gallery)."""

import json

from . import __version__
from .i18n import _
from .paths import REPO


def http_get(url, limit=2_000_000, timeout=20):
    """Text at url (http or https only, at most `limit` bytes). Raises ValueError with a readable message."""
    import urllib.error
    import urllib.request
    if not url.startswith(("https://", "http://")):
        raise ValueError(_(f"not a web address: {url}", f"pas une adresse web : {url}"))
    req = urllib.request.Request(url, headers={"User-Agent": f"ccbar/{__version__}"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(limit + 1)
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise ValueError(_(f"cannot download {url}: {e}", f"téléchargement impossible de {url} : {e}"))
    if len(body) > limit:
        raise ValueError(_(f"{url} is too big", f"{url} est trop gros"))
    try:
        return body.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError(_(f"{url} is not text", f"{url} n'est pas du texte"))


def fetch_source(ref):
    return http_get(f"https://raw.githubusercontent.com/{REPO}/{ref}/ccbar.py")


GALLERY = f"https://raw.githubusercontent.com/{REPO}/main/presets"


def is_remote(ref):
    return ref.startswith(("gallery/", "https://", "http://"))


GALLERY_THEMES = f"{GALLERY}/themes"


def fetch_gallery(timeout=20, url=None, full=False):
    """[(name, description)] of the online gallery (its themes with url=GALLERY_THEMES); full: with the author,
    [(name, description, author)]."""
    from .presets import PRESET_NAME  # here, not at the top: presets imports gallery (elements, update)
    try:
        index = json.loads(http_get(f"{url or GALLERY}/index.json", timeout=timeout))
    except json.JSONDecodeError:
        raise ValueError(_("the gallery index is not JSON", "l'index de la galerie n'est pas du JSON"))
    return [(str(e["name"]), str(e.get("description", ""))) + ((str(e.get("author", "")),) if full else ())
            for e in (index if isinstance(index, list) else [])
            if isinstance(e, dict) and PRESET_NAME.match(str(e.get("name", "")))]


def cmd_gallery():
    for name, description in fetch_gallery():
        print(f"  \033[1m{name:<14}\033[0m {description}")
    print("\033[2m  " + _("ccbar preview gallery/NAME -s to look · ccbar load gallery/NAME to use",
                           "ccbar preview gallery/NOM -s pour voir · ccbar load gallery/NOM pour l'utiliser"))
    print(f"  https://github.com/{REPO}/tree/main/presets\033[0m")
    try:
        themes = fetch_gallery(url=GALLERY_THEMES)
    except ValueError:
        themes = []
    if themes:
        print("\n" + _("Themes", "Thèmes"))
        for name, description in themes:
            print(f"  \033[1m{name:<14}\033[0m {description}")
        print("\033[2m  " + _("ccbar theme add gallery/NAME to install one", "ccbar theme add gallery/NOM pour en installer un"))
        print(f"  https://github.com/{REPO}/tree/main/presets/themes\033[0m")
