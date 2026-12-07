"""The UI language: English, the language of the code, or one of locales/ (CCBAR_LANG, the language setting, then
the locale). _() looks an English template up in that language's table, then fills in its {placeholders}."""

import json
import locale
import os
import re

from .locales import LANGUAGES
from .paths import CONF_PATH


def configured_language():
    """The language setting of the config file ("auto", or a code), read as ccbar starts: the texts are
    translated as the modules load, before the config is."""
    try:
        with open(CONF_PATH, encoding="utf-8") as f:
            value = json.load(f).get("language")
    except (OSError, ValueError, AttributeError):  # no config yet, or not one ccbar can read
        return "auto"
    return value if isinstance(value, str) and value else "auto"


def language_code(name):
    """The code of the language a code or a locale names (fr, fr_FR.UTF-8, French), or "en" when no table has it
    (es without a Spanish table, C.UTF-8)."""
    name = name.lower()
    return next((code for code in sorted(LANGUAGES, key=len, reverse=True) if name.startswith(code)), "en")


def detect_language():
    """CCBAR_LANG, then the language setting (unless auto), then the locale (LC_ALL, LC_MESSAGES, LANG): the first
    one set decides; English when it names a language without a table."""
    wanted = os.environ.get("CCBAR_LANG")
    if not wanted:
        setting = configured_language()
        wanted = setting if setting != "auto" else (os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES")
                                                    or os.environ.get("LANG"))
    return language_code(wanted) if wanted else "en"


LANG = detect_language()  # read once, as ccbar starts: a new language setting applies at the next start
STRINGS = LANGUAGES[LANG].strings()  # only this language's table is built


def language():
    """The class of the UI's language (locales/): its name, dates, singular and ordinals."""
    return LANGUAGES.get(LANG, LANGUAGES["en"])


def language_name(code):
    """A value of the language setting as the settings show it: auto, or the language under its own name
    (English, Français); a code without a table as it is."""
    if code == "auto":
        return _("auto")
    return LANGUAGES[code].name if code in LANGUAGES else str(code)


def _(template, *, context=None, **values):
    """The UI text for an English template, in the UI's language, with its {placeholders} filled from `values`:
    _("you have no theme named '{name}'", name=name). Braces that are text are doubled ({{ }}). `context` tells
    apart two places where the same English needs two translations ("delete" in full, or short in the footer):
    the tables then have the entry ("template", "context"). A text a table lacks stays in English."""
    text = STRINGS.get((template, context) if context else template, template)
    try:
        return text.format(**values)
    except (KeyError, IndexError, ValueError):  # a translation with a broken placeholder: the English, then
        return template.format(**values)


def _n(one, other, n, **values):
    """_() for a count n, which the template shows as {n}: `one` when the language puts n in the singular (1 in
    English; 0 and 1 in French), else `other`: _n("{n} match", "{n} matches", len(shown))."""
    return _(one if language().singular(n) else other, n=n, **values)


def lowercase(text):
    """A label in lowercase, inside a sentence or a list ("color, prefix"); as it is in a language whose nouns keep
    their capital (German: "Farbe, Präfix")."""
    return text if language().capital_nouns else text.lower()


def ordinal(n):
    """1st, 2nd, 3rd… (1er, 2e… in French)."""
    return language().ordinal(n)


def fmt_date(when, fmt):
    """when.strftime(fmt) (a datetime or a date), with the language's day and month names (%a %A %b %B) when its
    table has them (French does: they then match the words around them, whatever locale the system has)."""
    dates = language().dates
    if dates:
        def name(m):
            code = m.group(1)
            if code not in dates:
                return m.group()
            return dates[code][when.weekday() if code in "aA" else when.month - 1].replace("%", "%%")
        fmt = re.sub(r"%(.)", name, fmt)
    return when.strftime(fmt)


def set_time_locale():
    try:
        locale.setlocale(locale.LC_TIME, "")
    except Exception:
        pass
