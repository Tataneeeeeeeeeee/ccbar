"""The languages of ccbar's texts: one module per language, with a class that holds its table (strings()), its
name, dates, singular and ordinals. English is the source language: the code is written in it, and its class
(en.py) holds what the others inherit. To add a language, see docs/development.md, "Translations"."""

from .en import English
from .de import German
from .es import Spanish
from .fr import French

# By code, as CCBAR_LANG, the locale (fr_FR.UTF-8) and the language setting name them
LANGUAGES = {
    "en": English,
    "de": German,
    "es": Spanish,
    "fr": French,
}
