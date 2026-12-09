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
        raise ValueError(_("not a web address: {url}", url=url))
    req = urllib.request.Request(url, headers={"User-Agent": f"ccbar/{__version__}"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(limit + 1)
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise ValueError(_("cannot download {url}: {error}", url=url, error=e))
    if len(body) > limit:
        raise ValueError(_("{url} is too big", url=url))
    try:
        return body.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError(_("{url} is not text", url=url))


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
        raise ValueError(_("the gallery index is not JSON"))
    return [(str(e["name"]), str(e.get("description", ""))) + ((str(e.get("author", "")),) if full else ())
            for e in (index if isinstance(index, list) else [])
            if isinstance(e, dict) and PRESET_NAME.match(str(e.get("name", "")))]


def fetch_gallery_theme(name, timeout=20):
    """The JSON of a theme of the gallery, as it is (check_theme() says what it gives). Raises ValueError."""
    from .presets import check_preset_name  # here, not at the top: presets imports gallery (elements, update)
    url = f"{GALLERY_THEMES}/{check_preset_name(name)}.json"
    try:
        return json.loads(http_get(url, limit=100_000, timeout=timeout))
    except json.JSONDecodeError:
        raise ValueError(_("{url} is not JSON", url=url))


def cmd_gallery():
    for name, description in fetch_gallery():
        print(f"  \033[1m{name:<14}\033[0m {description}")
    print("\033[2m  " + _("ccbar preview gallery/NAME -s to look · ccbar load gallery/NAME to use"))
    print(f"  https://github.com/{REPO}/tree/main/presets\033[0m")
    try:
        themes = fetch_gallery(url=GALLERY_THEMES)
    except ValueError:
        themes = []
    if themes:
        print("\n" + _("Themes"))
        for name, description in themes:
            print(f"  \033[1m{name:<14}\033[0m {description}")
        print("\033[2m  " + _("ccbar theme add gallery/NAME to install one"))
        print(f"  https://github.com/{REPO}/tree/main/presets/themes\033[0m")
