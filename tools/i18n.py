"""The translation tables of src/ccbar/locales/: what each one is missing, and a stub to translate.

  python3 tools/i18n.py               each language: its entries, what is missing, stale, or still to translate
  python3 tools/i18n.py check CODE    list the entries CODE is missing and those it no longer needs (exit 1 when
                                      there is one, or an entry still marked "# to translate")
  python3 tools/i18n.py new CODE LANGUAGE NAME
                                      write src/ccbar/locales/CODE.py: class LANGUAGE (its name in English) with a
                                      table that has the English text of every entry, to translate; NAME is how the
                                      language calls itself (new es Spanish Español)
  python3 tools/i18n.py update CODE   rewrite CODE's table in the code's order: keep its translations, add the
                                      missing entries with their English text (marked "# to translate"), drop the
                                      stale ones

The English templates come from the code (its AST): the first argument of each _() call (with its context, if it
has one: the key is then ("template", "context")), the two of each _n() call, and the lines of WHATS_NEW. The
tests use the same extraction (tests/test_i18n.py). See docs/development.md, "Translations".
"""
import ast
import glob
import importlib
import os
import re
import string
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src", "ccbar")
LOCALES = os.path.join(SRC, "locales")
DATA = ("WHATS_NEW",)  # module-level data whose strings are English templates, translated where they are shown
TODO = "# to translate"
WIDTH = 120  # the longest line the writer makes, but for a word longer than that
PLACEHOLDER = re.compile(r"{([^{}]*)}")
NAME = re.compile(r"[a-z_][a-z0-9_]*$")


def source_files():
    return sorted(glob.glob(os.path.join(SRC, "**", "*.py"), recursive=True))


def where(path, node):
    rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
    return f"{rel}:{node.lineno}"


def extract(files=None):
    """(entries, dynamic): entries {key: (English template, [where it is used])}, in the order of the code;
    dynamic: [where] of the _() calls whose template is not written in the call (they show data)."""
    entries, dynamic = {}, []

    def add(key, english, at):
        entries.setdefault(key, (english, []))[1].append(at)

    for path in files or source_files():
        with open(path, encoding="utf-8") as f:
            tree = ast.parse(f.read(), path)
        found = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("_", "_n"):
                found.append(node)
            elif isinstance(node, ast.Assign) and any(getattr(t, "id", None) in DATA for t in node.targets):
                values = node.value.values if isinstance(node.value, ast.Dict) else [node.value]  # not its keys
                found.extend(n for v in values for n in ast.walk(v) if isinstance(n, ast.Constant)
                             and isinstance(n.value, str))
        for node in sorted(found, key=lambda n: (n.lineno, n.col_offset)):
            at = where(path, node)
            if isinstance(node, ast.Constant):
                add(node.value, node.value, at)
                continue
            count = 2 if node.func.id == "_n" else 1
            args = node.args[:count]
            if len(args) < count or not all(isinstance(a, ast.Constant) and isinstance(a.value, str) for a in args):
                dynamic.append(at)
                continue
            context = next((k.value for k in node.keywords if k.arg == "context"), None)
            if context is not None and not (isinstance(context, ast.Constant) and isinstance(context.value, str)):
                dynamic.append(at)
                continue
            for a in args:
                add((a.value, context.value) if context else a.value, a.value, at)
    return entries, dynamic


def placeholders(text):
    """The names of a template's {placeholders} (doubled braces are literal), as a sorted list; ValueError when
    one is not a plain name ({name}: no index, attribute, conversion or format spec) or a brace is unpaired."""
    names = []
    for literal, field, spec, conversion in string.Formatter().parse(text):
        if field is None:
            continue
        if not NAME.match(field) or spec or conversion:
            raise ValueError(f"{{{field}{'!' + conversion if conversion else ''}{':' + spec if spec else ''}}}: "
                             "a placeholder is a plain name, like {name}")
        names.append(field)
    return sorted(names)


def load_table(code):
    """The language class of src/ccbar/locales/CODE.py (French...), from the package src/ccbar/."""
    if os.path.dirname(SRC) not in sys.path:
        sys.path.insert(0, os.path.dirname(SRC))
    module = importlib.import_module(f"ccbar.locales.{code}")
    classes = [v for v in vars(module).values() if isinstance(v, type) and v.__module__ == module.__name__]
    if len(classes) != 1:
        raise SystemExit(f"{module.__file__}: one class per language, found {len(classes)}")
    return classes[0]


def languages():
    """The codes of the tables in src/ccbar/locales/ (en.py, the source language, has none)."""
    return sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(LOCALES, "*.py"))
                  if not os.path.basename(p).startswith(("_", "en.")))


def to_translate(code):
    """The keys of CODE's table that still have the mark "# to translate" (their English text, from new or
    update): a test fails while there is one."""
    path = os.path.join(LOCALES, code + ".py")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    lines = text.split("\n")
    for node in ast.walk(ast.parse(text, path)):
        if isinstance(node, ast.FunctionDef) and node.name == "strings":
            table = node.body[-1].value
            return [ast.literal_eval(k) for k, v in zip(table.keys, table.values)
                    if lines[v.end_lineno - 1].rstrip().endswith(TODO)]
    return []


# ------------------------------------------------------------------ writing a table


def literal(text, quote='"'):
    if quote in text and "'" not in text:
        quote = "'"
    out = []
    for ch in text:
        if ch == "\\" or ch == quote:
            out.append("\\" + ch)
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\t":
            out.append("\\t")
        elif ord(ch) < 32 or ord(ch) == 127:
            out.append(f"\\x{ord(ch):02x}")
        else:
            out.append(ch)
    return quote + "".join(out) + quote


def key_literal(key):
    """A table's key: an English template, or (template, context)."""
    return f"({literal(key[0])}, {literal(key[1])})" if isinstance(key, tuple) else literal(key)


def literal_lines(text, indent, width=WIDTH, end=""):
    """A string as Python literals on lines of at most `width` (`end` after the last one): cut after a space or a
    line break, as the code writes long strings."""
    if len(indent) + len(literal(text)) + len(end) <= width:
        return [indent + literal(text) + end]
    pieces = re.findall(r"[^ \n]*(?: +|\n|$)", text)
    pieces = [p for p in pieces if p]
    lines, chunk = [], ""
    for piece in pieces:
        if chunk and (len(indent) + len(literal(chunk + piece)) + len(end) > width or chunk.endswith("\n")):
            lines.append(chunk)
            chunk = ""
        chunk += piece
    lines.append(chunk)
    out = [indent + literal(chunk) for chunk in lines]
    out[-1] += end
    return out


def table_lines(entries, translations, indent=" " * 12):
    """The lines of a table's dict, `entries` in their order (grouped by the file that first uses them), with the
    translation of each, or its English text marked "# to translate"."""
    out, group = [], None
    for key, (english, used) in entries.items():
        file = used[0].rsplit(":", 1)[0]
        if file != group:
            if group is not None:
                out.append("")
            out.append(f"{indent}# {file}")
            group = file
        value = translations.get(key)
        todo = "  " + TODO if value is None else ""
        value = english if value is None else value
        one = f"{indent}{key_literal(key)}: {literal(value)},{todo}"
        if len(one) <= WIDTH:
            out.append(one)
            continue
        if isinstance(key, tuple):  # ("template", "context"):
            lines = literal_lines(key[0], indent + " ", end=f", {literal(key[1])}):")
            out += [indent + "(" + lines[0][len(indent) + 1:]] + lines[1:]
        else:
            out += literal_lines(key, indent, end=":")
        out += literal_lines(value, indent + "    ", end="," + todo)
    return out


def strings_span(text, path):
    """(first line, last line) of the dict that strings() returns, 1-based, in a table's source."""
    for node in ast.walk(ast.parse(text, path)):
        if isinstance(node, ast.FunctionDef) and node.name == "strings":
            ret = node.body[-1]
            if isinstance(ret, ast.Return) and isinstance(ret.value, ast.Dict):
                return ret.value.lineno, ret.value.end_lineno
    raise SystemExit(f"{path}: no strings() that returns a dict")


def write_table(code, entries, translations):
    path = os.path.join(LOCALES, code + ".py")
    with open(path, encoding="utf-8") as f:
        lines = f.read().split("\n")
    first, last = strings_span("\n".join(lines), path)
    head = lines[first - 1]
    body = [head[:head.index("{") + 1]] + table_lines(entries, translations) + [" " * 8 + "}"]
    lines[first - 1:last] = body
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))


STUB = '''"""{english} ({name}): ccbar's texts by their English template. See docs/development.md, "Translations"."""

from .en import English


class {cls}(English):
    name = {name_literal}  # the language's own name, in the settings

    # What English (en.py) does, unless this class says otherwise: set `dates` to this language's day and month
    # names (see fr.py), and write singular(n) and ordinal(n) when it counts or orders differently.

    @staticmethod
    def strings():
        """{{English template: {english} template}}, built only when ccbar runs in {english}."""
        return {{
        }}
'''


def main(args):
    entries, _dynamic = extract()
    if not args:
        for code in languages():
            table = load_table(code).strings()
            missing = [k for k in entries if k not in table]
            stale = [k for k in table if k not in entries]
            print(f"{code}: {len(table)} entries, {len(missing)} missing, {len(stale)} stale, "
                  f"{len(to_translate(code))} to translate")
        return 0
    command, code = args[0], args[1] if len(args) > 1 else None
    if command == "new" and code and len(args) == 4:
        path = os.path.join(LOCALES, code + ".py")
        if os.path.exists(path):
            raise SystemExit(f"{path} exists: python3 tools/i18n.py update {code}")
        if not re.match(r"[a-z]{2,3}$", code):
            raise SystemExit("a code is 2 or 3 lowercase letters, like es or de")
        cls = args[2]
        if not re.match(r"[A-Z][A-Za-z]*$", cls):
            raise SystemExit("LANGUAGE is the language's name in English, a class name: Spanish, German...")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(STUB.format(english=cls, cls=cls, name=args[3], name_literal=literal(args[3])))
        write_table(code, entries, {})
        print(f"wrote {os.path.relpath(path, ROOT)}: {len(entries)} entries to translate. Then add it to "
              "LANGUAGES in src/ccbar/locales/__init__.py.")
        return 0
    if command in ("check", "update") and code:
        table = load_table(code).strings()
        missing = [k for k in entries if k not in table]
        stale = [k for k in table if k not in entries]
        todo = to_translate(code)
        if command == "update":  # what is still to translate keeps its mark
            write_table(code, entries, {k: v for k, v in table.items() if k in entries and k not in todo})
            print(f"{code}: {len(missing)} entries added to translate, {len(stale)} stale ones dropped")
            return 0
        for key in missing:
            print(f"missing: {key!r}  ({entries[key][1][0]})")
        for key in stale:
            print(f"stale: {key!r}")
        for key in todo:
            print(f"to translate: {key!r}  ({entries[key][1][0] if key in entries else 'stale'})")
        print(f"{code}: {len(table)} entries, {len(missing)} missing, {len(stale)} stale, {len(todo)} to translate")
        return 1 if missing or stale or todo else 0
    print(__doc__.strip(), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
