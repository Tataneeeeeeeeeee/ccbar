"""Write the parts of the docs that come from the code: the element reference and the command list.

  python3 tools/docs.py           rewrite them in docs/
  python3 tools/docs.py --check   exit 1 when they are out of date (the tests run it too)

Each generated part sits between <!-- generated: NAME --> and <!-- end generated --> in its page.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ["CCBAR_LANG"] = "en"  # before ccbar is imported: the docs are in English
sys.path.insert(0, ROOT)

import ccbar  # noqa: E402

COLOR_KEYS = ("color", "bg", "title_color")


def esc(text):
    """Text for a table cell: | would end the cell, * would start italics."""
    return str(text).replace("|", "\\|").replace("*", "\\*")


def code(text):
    return "`" + str(text).replace("|", "\\|") + "`"


def _default(value):
    if value is True:
        return "on"
    if value is False:
        return "off"
    if value in ("", None):
        return "empty"
    return code(value)


def _choices(key, choices):
    if key in COLOR_KEYS or not choices:
        return ""
    shown = [code(c) for c in choices if c != ""]
    return ": " + ", ".join(shown)


def option_line(key, default):
    label, kind, choices = ccbar.OPTS[key]
    if key in COLOR_KEYS:
        kind = "a color name, `auto` or `#rrggbb`" if key != "bg" else "a color name or `#rrggbb`"
    else:
        kind = {"bool": "on / off", "int": "a whole number", "num": "a number", "text": "text",
                "choice": "one of", "combo": "one of, or any text"}[kind]
    return f"| `{key}` | {esc(label)} | {kind}{_choices(key, choices)} | {_default(default)} |"


def elements():
    out = ["| Element | Name | Shows |", "| --- | --- | --- |"]
    for kind, mod in ccbar.MODULES.items():
        out.append(f"| [`{kind}`](#{kind}) | {esc(mod['name'])} | {esc(mod['desc'])} |")  # GitHub keeps the _ in anchors
    out += ["", "### Options every element has", "", "| Option | In the editor | Value | Default |", "| --- | --- | --- | --- |"]
    out += [option_line(k, ccbar.COMMON_DEFAULTS[k]) for k in ccbar.COMMON]
    for kind, mod in ccbar.MODULES.items():
        out += ["", f"### {kind}", "", f"**{mod['name']}**: {mod['desc']}."]
        defaults = {**ccbar.COMMON_DEFAULTS, **mod["defaults"]}
        changed = {k: v for k, v in mod["defaults"].items() if k in ccbar.COMMON and v != ccbar.COMMON_DEFAULTS[k]}
        if mod["opts"]:
            out += ["", "| Option | In the editor | Value | Default |", "| --- | --- | --- | --- |"]
            out += [option_line(k, defaults.get(k)) for k in mod["opts"]]
        if changed:
            out += ["", "Its own defaults: " + ", ".join(f"`{k}` {_default(v)}" for k, v in changed.items()) + "."]
    return "\n".join(out)


def commands():
    usage = ccbar.__doc__.split("Usage:\n", 1)[1].split("\n\n", 1)[0]
    return "```\n" + "\n".join(line[2:] for line in usage.splitlines()) + "\n```"


PARTS = {"elements.md": {"elements": elements}, "commands.md": {"commands": commands}}
BLOCK = re.compile(r"(<!-- generated: (\w+) -->\n).*?(<!-- end generated -->)", re.S)


def updated(text, parts):
    def fill(m):
        return m.group(1) + parts[m.group(2)]() + "\n" + m.group(3)
    found = {m.group(2) for m in BLOCK.finditer(text)}
    missing = set(parts) - found
    if missing:
        raise ValueError(f"no generated block for {', '.join(sorted(missing))}")
    return BLOCK.sub(fill, text)


def stale(root=ROOT):
    """{page: (current text, up-to-date text)} of the pages whose generated parts are out of date."""
    out = {}
    for page, parts in PARTS.items():
        path = os.path.join(root, "docs", page)
        with open(path, encoding="utf-8") as f:
            text = f.read()
        new = updated(text, parts)
        if new != text:
            out[path] = (text, new)
    return out


def main(argv):
    pages = stale()
    if "--check" in argv:
        for path in pages:
            print(f"{os.path.relpath(path, ROOT)} is out of date: python3 tools/docs.py")
        return 1 if pages else 0
    for path, (_old, new) in pages.items():
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)
        print("wrote", os.path.relpath(path, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
