"""Text for the editor: values, option names and help, word wrapping."""

import re

from ..config import COMMON, OPTS, VALUE_LABELS
from ..elements import METRICS, MODULES, fmt_num
from ..helpers import clip, text_width
from ..i18n import _, language
from ..presets import item_name
from ..style import COLOR_KEYS, RULE_CHARS, color_label, style_label
from ..usage import QUOTA_WINDOWS, fmt_span


TRANSLATED_CHOICES = ("join", "wrap", "title_pos", "char", "period", "metric", "scope", "pace")


def fmt_value(key, kind, value):
    if kind == "bool":
        return _("yes") if value else _("no")
    if kind in ("text", "combo"):
        return f'"{value}"' if value else _("(empty)")
    if key == "hide" and not value:
        return _("never")
    if kind == "num" and key in ("warn_at", "crit_at"):
        return _("off") if not value else fmt_num(value)
    if key == "every":
        return _("each refresh") if not value else f"{fmt_num(value)} s"
    if kind == "num" and key.startswith("budget_"):
        return _("none") if not value else "$" + fmt_num(value)
    if kind == "num":
        return _("always") if not value else fmt_num(value)
    if key in COLOR_KEYS:
        return color_label(value)
    if key == "style":
        return style_label(value)
    if key == "char" and value in RULE_CHARS:
        return f"{VALUE_LABELS.get(value, value)}  {RULE_CHARS[value] * 3}"
    if key in TRANSLATED_CHOICES:
        return VALUE_LABELS.get(value, str(value))
    return str(value)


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
    "label": _("Prefix"), "wrap": _("Frame", context="short"), "join": _("Join previous"),
    "pad_left": _("Left margin"), "pad_right": _("Right margin"),
    "hide": _("Hide if narrow"), "when": _("Show only if"),
    "width": _("Width"), "forecast": _("Forecast"), "pace": _("Pace"), "show_tokens": _("Tokens"),
    "points": _("Points"), "show_value": _("Current value"),
    "how": _("Show the command"), "period_name": _("Period name"),
    "show_from": _("Show from"), "format": _("Date format"),
    "command": _("Command"), "every": _("Run again after"), "plugin": _("Plugin"),
    "char": _("Pattern"), "title": _("Title"),
    "title_pos": _("Title position"), "title_color": _("Title color"),
    "symbol": _("Symbol"), "sync": _("Ahead / behind"),
    "from_project": _("From the project"), "amount": _("Amount"),
    "current": _("In progress"), "done": _("When all done"), "target": _("Target"),
    "descriptions": _("Descriptions"), "since": _("Since"),
    "charging": _("Charging"), "unplugged": _("On battery only"),
    "warn_at": _("Yellow from", context="short"), "crit_at": _("Red from", context="short"),
}

OPT_HELP = {
    "color": _("The text's color; auto follows the level: green, then yellow, then red."),
    "bg": _("A background behind the element; none keeps the terminal's."),
    "style": _("Normal, bold or dim text."),
    "wrap": _("Brackets around the element: [ ] ( ) ⟨ ⟩…"),
    "label": _("A text shown before the value, like 5h before a quota."),
    "join": _("What links it to the element before: the separator, a space or nothing."),
    "pad_left": _("Spaces added on its left."),
    "pad_right": _("Spaces added on its right."),
    "hide": _("When the line is too narrow, the highest numbers go first; never keeps it."),
    "when": _("Show it only when this holds: branch=main, model=*opus*, !agent… Empty: always."),
    "width": _("Its width in characters; 0: no bar (a rule: the whole line)."),
    "bar": _("The look of the bar."),
    "pct": _("Show the percentage."),
    "show_tokens": _("Show the tokens used, out of the window's size."),
    "reset": _("Show when the window resets."),
    "remaining": _("Show the time left until the reset."),
    "forecast": _("Where it will be at the end, at the current pace."),
    "period": _("Which days it adds up."),
    "scope": _("All the sessions, or only this project's or this model's."),
    "metric": _("What the sparkline follows."),
    "points": _("How many points the sparkline keeps, one character each."),
    "show_name": _("Show what it follows before the sparkline."),
    "show_value": _("Show the current value after the sparkline."),
    "how": _("Add the command that updates: ccbar update."),
    "period_name": _("Show the period's name before the amount."),
    "changes": _("Show the number of changed files ●."),
    "sync": _("Show the commits ahead ↑ and behind ↓ the remote."),
    "stash": _("Show the stashes ⚑."),
    "full": _("The whole path instead of the folder's name."),
    "from_project": _("The path from the folder Claude Code started in: my-app/src."),
    "names": _("The names of the folders instead of how many there are."),
    "linked": _("Also a worktree made with git worktree add, outside a worktree session."),
    "misses": _("Show how many requests missed the cache."),
    "amount": _("Show the amount spent and the limit, in dollars: $60/$500."),
    "current": _("Show the task Claude is working on."),
    "done": _("Keep the list once every task is done, in green."),
    "target": _("Show what the tool works on: a file, a command, a search."),
    "calls": _("Show how many tools Claude called in the session."),
    "descriptions": _("What each subagent does instead of how many there are."),
    "since": _("Show how long ago the context was last compacted."),
    "charging": _("Show ↑ while the battery charges."),
    "unplugged": _("Hide it while the computer is plugged in."),
    "checks": _("Show the CI checks of the pull request: ✓ passed, ● running, ✗ failed. Needs gh."),
    "format": _("A strftime format like %H:%M or %a %d; empty picks one."),
    "text": _("The text it shows."),
    "command": _("A shell command; it gets the session's JSON on stdin, its first line shows."),
    "plugin": _("The name of a file of ~/.config/ccbar/elements, without .py; its render() says what shows."),
    "arg": _("A text given to render() as options[\"arg\"]: one file, several uses."),
    "every": _("Keep its output this many seconds instead of running it at each refresh; 0: each refresh."),
    "char": _("The pattern the rule repeats."),
    "title": _("A title inside the rule; empty: none."),
    "title_pos": _("Where the title sits in the rule."),
    "title_color": _("The title's color."),
    "symbol": _("←→ picks one, ⏎ types any."),
    "count": _("How many times the symbol repeats."),
    "spaces": _("A space on each side of it."),
}
SWATCHES = ("default", "claude", "red", "green", "yellow", "blue", "magenta", "cyan")


# A piece that never starts a line: a short abbreviation (i., z. B., p. ej.) or French punctuation (" :", " ?")
STICKY = re.compile(r"(\w{1,2}\.|[:;!?»]+)$")
ORPHAN = 6  # a last line this narrow or narrower (one short word: "i.", "mit i.") takes a word from the line before


def wrap_words(words, width):
    """Words put on lines of at most `width` columns, a space between them, a word too long cut: `words` is a
    text (cut between words, but not at a no-break space) or a list of pieces. A piece that cannot start a line
    stays with the one before it, and a last line of a short word or two is balanced with the line before, so no
    word is left alone at the end of a paragraph."""
    if isinstance(words, str):
        words = [w for w in re.split(r"[^\S\u00a0]+", words) if w]
    groups = []  # the pieces that go on one line together
    for word in words:
        if groups and STICKY.match(word) and text_width(" ".join(groups[-1] + [word])) <= width:
            groups[-1].append(word)
        else:
            groups.append([word])
    lines = []  # [groups] per line
    for group in groups:
        if lines and text_width(join_groups(lines[-1] + [group])) <= width:
            lines[-1].append(group)
        else:
            lines.append([group])
    while len(lines) > 1 and len(lines[-2]) > 1 and text_width(join_groups(lines[-1])) <= ORPHAN:
        last = [lines[-2][-1]] + lines[-1]
        if text_width(join_groups(last)) > min(width, text_width(join_groups(lines[-2][:-1]))):
            break
        lines[-2:] = [lines[-2][:-1], last]
    return [clip(join_groups(line), width) for line in lines]


def join_groups(groups):
    return " ".join(word for group in groups for word in group)


def option_groups(item):
    """The element's options as the options panel groups them: [(title, [keys])], empty groups left out."""
    mod = MODULES[item["type"]]
    text = _("Text")
    groups = [(_("Appearance"), ["color", "bg", "style", "wrap"]), (text, ["label"]),
              (mod["name"], list(mod["opts"])),
              (_("Spacing"), ["pad_left", "pad_right", "join"]),
              (_("Visibility"), ["hide", "when"])]
    if mod["name"] == text:  # the Text element: its text goes with its prefix
        groups[1] = (text, mod["opts"] + ["label"])
        del groups[2]
    return [(title, keys) for title, keys in groups if keys]


def item_fields(item):
    """{key: (label, kind, choices)} of an element's options, thresholds labeled with their unit."""
    mod = MODULES[item["type"]]
    unit = METRICS.get(item["type"], (None, ""))[1]
    zero = {"show_from": _("always"),
            "warn_at": _("global") if unit == "%" else _("never")}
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
    if name[1:2].islower() and not language().capital_nouns:  # "the cost", not "the PR"; German keeps "Kosten"
        name = name[0].lower() + name[1:]
    if key in ("warn_at", "crit_at"):
        w, c = item.get("warn_at") or 0, item.get("crit_at") or 0
        first = ""
        if w and c:
            first = _("From {yellow} the {name} turns yellow, from {red} red. ",
                      yellow=fmt_amount(w, unit), name=name, red=fmt_amount(c, unit))
        elif w or c:
            first = _("From {yellow} the {name} turns yellow. ", yellow=fmt_amount(w, unit), name=name) if w else \
                _("From {red} the {name} turns red. ", red=fmt_amount(c, unit), name=name)
        off = _("0 uses the global thresholds.") if unit == "%" else \
            _("0 turns that step off.")
        return first + off
    if key == "show_from":
        return _("Hidden until the value reaches this ({unit}); 0 shows it always.", unit=unit)
    if key == "pace" and item.get("type") in QUOTA_WINDOWS:
        return _("The forecast's pace: since the window started, the recent one (the last {span}), or the sooner "
                 "of the two, which sees a sudden burst early.", span=fmt_span(QUOTA_WINDOWS[item["type"]][3]))
    return OPT_HELP.get(key) or OPTS[key][0]
