"""Text for the editor: values, option names and help, word wrapping."""

from ..config import COMMON, OPTS, VALUE_LABELS
from ..elements import METRICS, MODULES, fmt_num
from ..helpers import clip, text_width
from ..i18n import LANG, _
from ..presets import item_name
from ..style import RULE_CHARS


TRANSLATED_CHOICES = ("join", "wrap", "title_pos", "char", "period", "metric", "scope")


def fmt_value(key, kind, value):
    if kind == "bool":
        return _("yes", "oui") if value else _("no", "non")
    if kind in ("text", "combo"):
        return f'"{value}"' if value else _("(empty)", "(vide)")
    if key == "hide" and not value:
        return _("never", "jamais")
    if kind == "num" and key in ("warn_at", "crit_at"):
        return _("off", "non") if not value else fmt_num(value)
    if kind == "num" and key.startswith("budget_"):
        return _("none", "aucun") if not value else "$" + fmt_num(value)
    if kind == "num":
        return _("always", "toujours") if not value else fmt_num(value)
    if key == "char" and value in RULE_CHARS:
        return f"{VALUE_LABELS.get(value, value)}  {RULE_CHARS[value] * 3}"
    if key in TRANSLATED_CHOICES:
        return VALUE_LABELS.get(value, str(value))
    return str(value)


def ordinal(n):
    """1st, 2nd, 3rd, 4th… (1er, 2e… in French)."""
    if LANG == "fr":
        return "1er" if n == 1 else f"{n}e"
    return f"{n}" + ("th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th"))


def fmt_amount(value, unit):
    """A threshold in the element's unit: $5, 50%, $3/h, 20 min."""
    try:
        n = fmt_num(value)
    except (TypeError, ValueError):  # a hand-edited config
        return str(value)
    if unit == "$":
        return "$" + n
    if unit == "$/h":
        return f"${n}/h"
    if unit == "%":
        return n + "%"
    return f"{n} {unit}" if unit else n


# The options in place (⏎ in the editor): short labels for the columns, and a sentence of help per option
OPT_SHORT = {
    "label": _("Prefix", "Préfixe"), "wrap": _("Frame", "Cadre"), "join": _("Join previous", "Lien au précédent"),
    "pad_left": _("Left margin", "Marge gauche"), "pad_right": _("Right margin", "Marge droite"),
    "hide": _("Hide if narrow", "Masquer si étroit"), "when": _("Show only if", "Seulement si"),
    "width": _("Width", "Largeur"), "forecast": _("Forecast", "Prévision"), "show_tokens": _("Tokens", "Tokens"),
    "points": _("Points", "Points"), "show_value": _("Current value", "Valeur actuelle"),
    "how": _("Show the command", "Montrer la commande"), "period_name": _("Period name", "Nom de la période"),
    "show_from": _("Show from", "Afficher dès"), "format": _("Date format", "Format de date"),
    "command": _("Command", "Commande"), "char": _("Pattern", "Motif"), "title": _("Title", "Titre"),
    "title_pos": _("Title position", "Position du titre"), "title_color": _("Title color", "Couleur du titre"),
    "symbol": _("Symbol", "Symbole"), "sync": _("Ahead / behind", "Avance / retard"),
    "warn_at": _("Yellow from", "Jaune dès"), "crit_at": _("Red from", "Rouge dès"),
}

OPT_HELP = {
    "color": _("The text's color; auto follows the level: green, then yellow, then red.",
               "La couleur du texte ; auto suit le niveau : vert, puis jaune, puis rouge."),
    "bg": _("A background behind the element; none keeps the terminal's.",
            "Un fond derrière l'élément ; aucun garde celui du terminal."),
    "style": _("Normal, bold or dim text.", "Texte normal, gras ou atténué."),
    "wrap": _("Brackets around the element: [ ] ( ) ⟨ ⟩…", "Des crochets autour de l'élément : [ ] ( ) ⟨ ⟩…"),
    "label": _("A text shown before the value, like 5h before a quota.",
               "Un texte affiché avant la valeur, comme 5h avant un quota."),
    "join": _("What links it to the element before: the separator, a space or nothing.",
              "Ce qui le lie à l'élément d'avant : le séparateur, une espace ou rien."),
    "pad_left": _("Spaces added on its left.", "Espaces ajoutées à sa gauche."),
    "pad_right": _("Spaces added on its right.", "Espaces ajoutées à sa droite."),
    "hide": _("When the line is too narrow, the highest numbers go first; never keeps it.",
              "Quand la ligne est trop étroite, les plus grands numéros partent d'abord ; jamais le garde."),
    "when": _("Show it only when this holds: branch=main, model=*opus*, !agent… Empty: always.",
              "Ne l'afficher que si c'est vrai : branch=main, model=*opus*, !agent… Vide : toujours."),
    "width": _("Its width in characters; 0: no bar (a rule: the whole line).",
               "Sa largeur en caractères ; 0 : pas de barre (un trait : toute la ligne)."),
    "bar": _("The look of the bar.", "L'allure de la barre."),
    "pct": _("Show the percentage.", "Afficher le pourcentage."),
    "show_tokens": _("Show the tokens used, out of the window's size.", "Afficher les tokens utilisés, sur la taille de la fenêtre."),
    "reset": _("Show when the window resets.", "Afficher l'heure de remise à zéro."),
    "remaining": _("Show the time left until the reset.", "Afficher le temps restant avant la remise à zéro."),
    "forecast": _("Where it will be at the end, at the current pace.", "Où il en sera à la fin, au rythme actuel."),
    "period": _("Which days it adds up.", "Quels jours il additionne."),
    "scope": _("All the sessions, or only this project's or this model's.",
               "Toutes les sessions, ou seulement celles de ce projet ou de ce modèle."),
    "metric": _("What the sparkline follows.", "Ce que suit le mini-graphe."),
    "points": _("How many points the sparkline keeps, one character each.",
                "Combien de points garde le mini-graphe, un caractère chacun."),
    "show_name": _("Show what it follows before the sparkline.", "Afficher ce qu'il suit avant le mini-graphe."),
    "show_value": _("Show the current value after the sparkline.", "Afficher la valeur actuelle après le mini-graphe."),
    "how": _("Add the command that updates: ccbar update.", "Ajouter la commande qui met à jour : ccbar update."),
    "period_name": _("Show the period's name before the amount.", "Afficher le nom de la période avant le montant."),
    "changes": _("Show the number of changed files ●.", "Afficher le nombre de fichiers modifiés ●."),
    "sync": _("Show the commits ahead ↑ and behind ↓ the remote.", "Afficher les commits d'avance ↑ et de retard ↓."),
    "stash": _("Show the stashes ⚑.", "Afficher les stashs ⚑."),
    "full": _("The whole path instead of the folder's name.", "Le chemin entier au lieu du nom du dossier."),
    "format": _("A strftime format like %H:%M or %a %d; empty picks one.",
                "Un format strftime comme %H:%M ou %a %d ; vide en choisit un."),
    "text": _("The text it shows.", "Le texte qu'il affiche."),
    "command": _("A shell command; it gets the session's JSON on stdin, its first line shows.",
                 "Une commande shell ; elle reçoit le JSON de la session sur stdin, sa première ligne s'affiche."),
    "char": _("The pattern the rule repeats.", "Le motif que le trait répète."),
    "title": _("A title inside the rule; empty: none.", "Un titre dans le trait ; vide : aucun."),
    "title_pos": _("Where the title sits in the rule.", "Où le titre se place dans le trait."),
    "title_color": _("The title's color.", "La couleur du titre."),
    "symbol": _("←→ picks one, ⏎ types any.", "←→ en choisit un, ⏎ en tape un."),
    "count": _("How many times the symbol repeats.", "Combien de fois le symbole se répète."),
    "spaces": _("A space on each side of it.", "Une espace de chaque côté."),
}
SWATCHES = ("default", "claude", "red", "green", "yellow", "blue", "magenta", "cyan")


def wrap_words(words, width):
    """Words put on lines of at most `width` columns, a space between them, a word too long cut: `words` is a
    text (cut between words) or a list of pieces."""
    if isinstance(words, str):
        words = words.split()
    lines = []
    for word in words:
        if lines and text_width(lines[-1]) + 1 + text_width(word) <= width:
            lines[-1] += " " + word
        else:
            lines.append(clip(word, width))
    return lines


def option_groups(item):
    """The element's options as the options panel groups them: [(title, [keys])], empty groups left out."""
    mod = MODULES[item["type"]]
    text = _("Text", "Texte")
    groups = [(_("Appearance", "Apparence"), ["color", "bg", "style", "wrap"]), (text, ["label"]),
              (mod["name"], list(mod["opts"])),
              (_("Spacing", "Espacement"), ["pad_left", "pad_right", "join"]),
              (_("Visibility", "Visibilité"), ["hide", "when"])]
    if mod["name"] == text:  # the Text element: its text goes with its prefix
        groups[1] = (text, mod["opts"] + ["label"])
        del groups[2]
    return [(title, keys) for title, keys in groups if keys]


def item_fields(item):
    """{key: (label, kind, choices)} of an element's options, thresholds labeled with their unit."""
    mod = MODULES[item["type"]]
    unit = METRICS.get(item["type"], (None, ""))[1]
    zero = {"show_from": _("always", "toujours"),
            "warn_at": _("global", "global") if unit == "%" else _("never", "jamais")}
    zero["crit_at"] = zero["warn_at"]
    out = {}
    for f in COMMON + mod["opts"]:
        label, kind, choices = OPTS[f][0], OPTS[f][1], mod["choices"].get(f, OPTS[f][2])
        if f in zero:
            label = f"{label.split(' (')[0]} ({unit}, 0 = {zero[f]})"
        out[f] = (label, kind, choices)
    return out


def short_label(key):
    return OPT_SHORT.get(key) or OPTS[key][0].split(" (")[0]


def option_help(item, key):
    """A sentence on an option of the element, with its own values where they say more."""
    unit = METRICS.get(item.get("type"), (None, ""))[1]
    name = item_name(item)
    name = name[0].lower() + name[1:] if name[1:2].islower() else name  # "the cost", not "the PR"
    if key in ("warn_at", "crit_at"):
        w, c = item.get("warn_at") or 0, item.get("crit_at") or 0
        first = ""
        if w and c:
            first = _(f"From {fmt_amount(w, unit)} the {name} turns yellow, from {fmt_amount(c, unit)} red. ",
                      f"Dès {fmt_amount(w, unit)} : {name} en jaune, dès {fmt_amount(c, unit)} en rouge. ")
        elif w or c:
            first = _(f"From {fmt_amount(w or c, unit)} the {name} turns {'yellow' if w else 'red'}. ",
                      f"Dès {fmt_amount(w or c, unit)} : {name} en {'jaune' if w else 'rouge'}. ")
        off = _("0 uses the global thresholds.", "0 garde les seuils globaux.") if unit == "%" else \
            _("0 turns that step off.", "0 désactive ce palier.")
        return first + off
    if key == "show_from":
        return _(f"Hidden until the value reaches this ({unit}); 0 shows it always.",
                 f"Masqué tant que la valeur n'atteint pas ce seuil ({unit}) ; 0 l'affiche toujours.")
    return OPT_HELP.get(key) or OPTS[key][0]
