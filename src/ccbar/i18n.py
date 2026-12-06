"""The UI language: English, or French with a French locale (CCBAR_LANG); dates in French."""

import locale
import os
import re


def _detect_lang():
    for var in ("CCBAR_LANG", "LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(var)
        if value:
            return "fr" if value.lower().startswith("fr") else "en"
    return "en"


LANG = _detect_lang()


def _(en, fr=None):
    """Pick the UI string for the current language (English unless the locale is French)."""
    return fr if LANG == "fr" and fr else en


# Day and month names in French, as a French locale writes them: when the UI is French, dates use them whatever
# locale the system has (often none in French), so they match the words around them.
FRENCH_DATES = {
    "a": ("lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."),
    "A": ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"),
    "b": ("janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."),
    "B": ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre",
          "décembre"),
}


def fmt_date(when, fmt):
    """when.strftime(fmt) (a datetime or a date), with French day and month names (%a %A %b %B) in French."""
    if LANG == "fr":
        def name(m):
            code = m.group(1)
            if code not in FRENCH_DATES:
                return m.group()
            return FRENCH_DATES[code][when.weekday() if code in "aA" else when.month - 1].replace("%", "%%")
        fmt = re.sub(r"%(.)", name, fmt)
    return when.strftime(fmt)



def set_time_locale():
    try:
        locale.setlocale(locale.LC_TIME, "")
    except Exception:
        pass
