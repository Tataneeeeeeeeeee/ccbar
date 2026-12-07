"""English, the source language: the code is written in it, so it has no table. Its class holds what the other
languages inherit and may change: dates by the system's locale, the singular for 1 only, 1st 2nd 3rd."""


class English:
    name = "English"  # the language's own name, in the settings

    # Day and month names for fmt_date (%a %A %b %B), as a locale of this language writes them: {"a": 7 short days
    # from Monday, "A": 7 days, "b": 12 short months, "B": 12 months}. None: the system's locale writes them.
    dates = None

    # Whether its nouns keep their capital inside a sentence (German): a label then stays as it is in a list of
    # options ("Farbe, Präfix"), where English writes it in lowercase ("color, prefix").
    capital_nouns = False

    @staticmethod
    def singular(n):
        """Whether a count of n takes the singular (_n): in English, 1 only (0 lines, 1 line, 2 lines)."""
        return n == 1

    @staticmethod
    def ordinal(n):
        """1st, 2nd, 3rd, 4th…: the inspector's "2nd of 4"."""
        return f"{n}" + ("th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th"))

    @staticmethod
    def strings():
        """{English template: template in this language}, built only when ccbar runs in it: none for English."""
        return {}
