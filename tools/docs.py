"""Write the parts of the docs that come from the code, the element reference and the command list, and keep track of
the translations of the docs (docs/fr/, README.fr.md).

  python3 tools/docs.py                     rewrite the generated parts, in docs/ and in each translation
  python3 tools/docs.py --check             exit 1 when they are out of date, or a translation is behind its English
                                            page (the tests run it too)
  python3 tools/docs.py --translated PAGE   after updating the translation PAGE (docs/fr/editor.md): record that it
                                            now translates its English page as it is

Each generated part sits between <!-- generated: NAME --> and <!-- end generated --> in its page. A translation's
generated parts come from ccbar.py loaded in its language: the names, descriptions and option labels of the elements
are the UI's; the usage text (ccbar --help) stays English, as the commands do.

Each translated page starts with <!-- translated from docs/editor.md: source VERSION -->, VERSION being version() of
the English page when it was last translated: a hash of its text, generated parts left out (they follow the code on
their own). When the English page changes, its translation is stale until someone updates it and runs --translated.
"""
import hashlib
import importlib.util
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ["CCBAR_LANG"] = "en"  # before ccbar is imported: the docs are in English
sys.path.insert(0, ROOT)

import ccbar  # noqa: E402

COLOR_KEYS = ("color", "bg", "title_color")
TRANSLATIONS = ("fr",)  # the languages the docs are translated into: docs/LANG/, README.LANG.md

# The words of the generated parts, per language (the rest comes from ccbar: element names, descriptions, labels)
WORDS = {
    "en": {
        "on": "on", "off": "off", "empty": "empty", "Element": "Element", "Name": "Name", "Shows": "Shows",
        "Option": "Option", "In the editor": "In the editor", "Value": "Value", "Default": "Default",
        "Options every element has": "Options every element has", "Its own defaults: ": "Its own defaults: ", ": ": ": ",
        "{name}: {desc}.": "**{name}**: {desc}.",
        "color": "a color name, `auto` or `#rrggbb`", "bg": "a color name or `#rrggbb`",
        "bool": "on / off", "int": "a whole number", "num": "a number", "text": "text", "choice": "one of",
        "combo": "one of, or any text",
    },
    "fr": {
        "on": "oui", "off": "non", "empty": "vide", "Element": "Élément", "Name": "Nom", "Shows": "Affiche",
        "Option": "Option", "In the editor": "Dans l'éditeur", "Value": "Valeur", "Default": "Par défaut",
        "Options every element has": "Les options de tous les éléments", "Its own defaults: ": "Ses valeurs par défaut : ", ": ": " : ",
        "{name}: {desc}.": "**{name}** : {desc}.",
        "color": "un nom de couleur, `auto` ou `#rrggbb`", "bg": "un nom de couleur ou `#rrggbb`",
        "bool": "oui / non", "int": "un nombre entier", "num": "un nombre", "text": "du texte", "choice": "au choix",
        "combo": "au choix, ou tout texte",
    },
}
_LOADED = {"en": ccbar}


def ccbar_in(lang):
    """ccbar.py loaded in the language lang: its element names, descriptions and option labels are translated as
    it loads."""
    if lang not in _LOADED:
        name = "ccbar_docs_" + lang
        spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "ccbar.py"))
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        os.environ["CCBAR_LANG"] = lang
        try:
            spec.loader.exec_module(module)
        finally:
            os.environ["CCBAR_LANG"] = "en"
        _LOADED[lang] = module
    return _LOADED[lang]


def esc(text):
    """Text for a table cell: | would end the cell, * would start italics."""
    return str(text).replace("|", "\\|").replace("*", "\\*")


def code(text):
    return "`" + str(text).replace("|", "\\|") + "`"


def _default(value, words=WORDS["en"]):
    if value is True:
        return words["on"]
    if value is False:
        return words["off"]
    if value in ("", None):
        return words["empty"]
    return code(value)


def _choices(key, choices, words=WORDS["en"]):
    if key in COLOR_KEYS or not choices:
        return ""
    shown = [code(c) for c in choices if c != ""]
    return words[": "] + ", ".join(shown)


def option_line(key, default, lang="en"):
    words = WORDS[lang]
    label, kind, choices = ccbar_in(lang).OPTS[key]
    kind = words["bg" if key == "bg" else "color"] if key in COLOR_KEYS else words[kind]
    return f"| `{key}` | {esc(label)} | {kind}{_choices(key, choices, words)} | {_default(default, words)} |"


def elements(lang="en"):
    c, w = ccbar_in(lang), WORDS[lang]
    head = [f"| {w['Option']} | {w['In the editor']} | {w['Value']} | {w['Default']} |", "| --- | --- | --- | --- |"]
    out = [f"| {w['Element']} | {w['Name']} | {w['Shows']} |", "| --- | --- | --- |"]
    for kind, mod in c.MODULES.items():
        out.append(f"| [`{kind}`](#{kind}) | {esc(mod['name'])} | {esc(mod['desc'])} |")  # GitHub keeps the _ in anchors
    out += ["", f"### {w['Options every element has']}", ""] + head
    out += [option_line(k, c.COMMON_DEFAULTS[k], lang) for k in c.COMMON]
    for kind, mod in c.MODULES.items():
        out += ["", f"### {kind}", "", w["{name}: {desc}."].format(name=mod["name"], desc=mod["desc"])]
        defaults = {**c.COMMON_DEFAULTS, **mod["defaults"]}
        changed = {k: v for k, v in mod["defaults"].items() if k in c.COMMON and v != c.COMMON_DEFAULTS[k]}
        if mod["opts"]:
            out += [""] + head
            out += [option_line(k, defaults.get(k), lang) for k in mod["opts"]]
        if changed:
            out += ["", w["Its own defaults: "] + ", ".join(f"`{k}` {_default(v, w)}" for k, v in changed.items()) + "."]
    return "\n".join(out)


def commands():
    usage = ccbar.__doc__.split("Usage:\n", 1)[1].split("\n\n", 1)[0]
    return "```\n" + "\n".join(line[2:] for line in usage.splitlines()) + "\n```"


def elements_fr():
    return elements("fr")


# the pages with generated parts, as paths of docs/: each translation has its own (the usage text stays English)
PARTS = {"elements.md": {"elements": elements}, "commands.md": {"commands": commands},
         "fr/elements.md": {"elements": elements_fr}, "fr/commands.md": {"commands": commands}}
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
        path = os.path.join(root, "docs", *page.split("/"))
        with open(path, encoding="utf-8") as f:
            text = f.read()
        new = updated(text, parts)
        if new != text:
            out[path] = (text, new)
    return out


# ---------------------------------------------------------------- translations

SOURCE = re.compile(r"\A<!-- translated from ([\w./-]+): source ([0-9a-f]{12}) -->\n")


def read(path):
    with open(path, encoding="utf-8") as f:  # universal newlines: a Windows checkout has \r\n
        return f.read()


def version(text):
    """The version of an English page that a translation records: a hash of its text, without the contents of its
    generated parts (they follow the code, in each language, on their own)."""
    text = BLOCK.sub(lambda m: m.group(1) + m.group(3), text.replace("\r\n", "\n"))
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


def translations(root=ROOT):
    """{translated page: English page}, as paths of the repository: docs/LANG/X.md translates docs/X.md, and
    README.LANG.md the README."""
    out = {}
    for lang in TRANSLATIONS:
        if os.path.exists(os.path.join(root, f"README.{lang}.md")):
            out[f"README.{lang}.md"] = "README.md"
        folder = os.path.join(root, "docs", lang)
        for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            if name.endswith(".md"):
                out[f"docs/{lang}/{name}"] = f"docs/{name}"
    return out


def source_of(page, root=ROOT):
    """(English page, version) that the translated page says it translates, or None when it says nothing."""
    m = SOURCE.match(read(os.path.join(root, *page.split("/"))))
    return (m.group(1), m.group(2)) if m else None


def commit_of(source, wanted, root=ROOT, limit=200):
    """The last commit where the English page source had the version wanted, or None (no git, not found)."""
    try:
        log = subprocess.run(["git", "log", f"-{limit}", "--format=%H", "--", source], cwd=root, capture_output=True,
                             text=True, timeout=30)
        for sha in log.stdout.split():
            show = subprocess.run(["git", "show", f"{sha}:{source}"], cwd=root, capture_output=True, timeout=30)
            if show.returncode == 0 and version(show.stdout.decode("utf-8", "replace")) == wanted:
                return sha
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def stale_translations(root=ROOT, git=True):
    """What is wrong with the translations: [message], empty when each one translates its English page as it is."""
    out = []
    for page, english in translations(root).items():
        if not os.path.exists(os.path.join(root, *english.split("/"))):
            out.append(f"{page} translates {english}, which does not exist")
            continue
        found = source_of(page, root)
        if found is None or found[0] != english:
            out.append(f"{page} must start with <!-- translated from {english}: source "
                       f"{version(read(os.path.join(root, *english.split('/'))))} --> (python3 tools/docs.py --translated {page})")
            continue
        now = version(read(os.path.join(root, *english.split("/"))))
        if found[1] != now:
            sha = commit_of(english, found[1], root) if git else None
            changes = f"git diff {sha[:10]} -- {english} shows what changed" if sha else f"git log -p -- {english} shows its changes"
            out.append(f"{page} is behind {english}, which changed since it was translated ({changes}): update the "
                       f"translation, then record it with python3 tools/docs.py --translated {page}")
    return out


def mark_translated(page, root=ROOT):
    """Record in the translated page that it translates its English page as it is now. page: a path of the
    repository (docs/fr/editor.md), or an absolute path in it."""
    page = (os.path.relpath(page, root) if os.path.isabs(page) else os.path.normpath(page)).replace(os.sep, "/")
    english = translations(root).get(page)
    if english is None:
        raise SystemExit(f"{page} is not a translated page (docs/LANG/X.md or README.LANG.md)")
    path = os.path.join(root, *page.split("/"))
    text = SOURCE.sub("", read(path), count=1)
    line = f"<!-- translated from {english}: source {version(read(os.path.join(root, *english.split('/'))))} -->\n"
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(line + text)
    return line.strip()


def main(argv):
    if "--translated" in argv:
        pages = argv[argv.index("--translated") + 1:]
        if not pages:
            raise SystemExit("usage: python3 tools/docs.py --translated docs/fr/PAGE.md…")
        for page in pages:
            print(f"{page}: {mark_translated(page)}")
        return 0
    pages = stale()
    if "--check" in argv:
        for path in pages:
            print(f"{os.path.relpath(path, ROOT)} is out of date: python3 tools/docs.py")
        behind = stale_translations()
        for problem in behind:
            print(problem)
        return 1 if pages or behind else 0
    for path, (_old, new) in pages.items():
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)
        print("wrote", os.path.relpath(path, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
