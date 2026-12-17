"""Every command that prints something for you, in every language that has a table: no word of ccbar's own is left
in English. The same check as the status line's in tests/test_languages.py (leftovers(), english_strings()): each
command runs in English and in the language, in the same isolated folders with the same sample data, and a word
both outputs show is a leftover. Not one: what the data gave (a path, a preset's name, a model, a description), a
word the language has too (normal, max, Cache), one of ALLOWED, a product's name (Claude Code, PowerShell), and
what scrub() takes out first: the usage text (ccbar --help, English by design), a command (ccbar theme use NAME), an
option, a path, a URL, a file name and an id (a built-in preset or theme, an element's id in ccbar modules).

The completion scripts are code and the CSV of ccbar usage --csv is data (its header and scopes are keys): both
run, but are not checked. To check a new command or message, add a line to COMMANDS. To see what each command
shows: python3 -m tests.test_cli_languages fr
"""
import contextlib
import io
import json
import os
import re
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from .helpers import ccbar, frozen_time, isolated, plain
from .test_languages import COPIES, NAMES, PAGES, Texts, english_strings, leftovers, same_words
from .test_stats import SAMPLE as STATS
from .test_usage_view import HISTORY

LAYOUT = {"lines": [{"left": [{"type": "model"}, {"type": "cost"}], "right": [{"type": "cmd", "command": "echo hi"}]}]}
THEME = {"base": "nord", "colors": {"red": "#e8594a"}}
BROKEN = {"lines": [{"left": [{"type": "model", "when": "colour=red"}, {"type": "hologram"}]}], "theme": "nowhere"}
# What the commands are given, by name or as data: words of it are not leftovers
IDS = ["mine", "mine-too", "zen", "risky", "braise", "brume", "rouille", "nosuch", "broken", "frobnicate", "tcsh", "hologram",
       "nowhere", "colour", "echo", "hi", "starship", "statusline", "Out-String", "Invoke-Expression",
       "main", "cp1252",  # main: the branch of the sample; cp1252: an encoding
       "sable", "sable-exact", "Sable", "Dune", *ccbar.SCHEME_KEYS]  # a scheme's name, its keys (color3, background)
SYSTEM = "python3: can't open file: [Errno 2] No such file or directory"  # what Python says, not ccbar


def values(data):
    """The values of some JSON, not its keys."""
    if isinstance(data, dict):
        return [v for value in data.values() for v in values(value)]
    if isinstance(data, list):
        return [v for value in data for v in values(value)]
    return [str(data)]


GIVEN = [v for data in (LAYOUT, BROKEN, ccbar.sample_data(), *map(json.loads, PAGES.values())) for v in values(data)]
GIVEN += [*HISTORY["projects"], *HISTORY["models"], *IDS, SYSTEM]
# What the built-in presets' layouts say themselves (ccbar demo shows them): the titles of their rules, in English
GIVEN += [str(item[f]) for layout in ccbar.BUILTIN_PRESETS.values() for line in layout["lines"]
          for zone in line.values() for item in zone for f in ("label", "title", "text") if item.get(f)]
# Lists of keys, as a file or a condition takes them: the bases of a theme file, the fields of a condition, the
# formats of --format
KEY_LISTS = [", ".join(ccbar.THEMES), ", ".join(ccbar.WHEN_FIELDS), ", ".join(ccbar.FORMATS),  # ccbar theme import
             ", ".join(ccbar.BAR_FORMATS)]  # ccbar render --format
# What the sample's transcript says: Claude's own words, as a session's
GIVEN += [text for _status, text in ccbar.TRANSCRIPT_SAMPLE["todos"]]
# Names, not words to translate: products, and a key of the keyboard
NAMES_TOO = {"Claude", "Code", "Python", "PowerShell", "GitHub", "JSON", "Tab", "NO_COLOR", "UTF", "ASCII", "Unicode",
             "Windows", "Terminal", "Alacritty", "Kitty", "iTerm2", "Xresources", "Ghostty", "base16"}
SHELLS = {"bash", "zsh", "fish", "powershell", "pwsh"}
UNCHECKED = {"usage --csv", "stats --json", "completion bash", "render --format waybar"}  # data and code


def command_words():
    """The words of ccbar's commands, from its usage text (render, theme, new, add…), and its shells."""
    found = set(SHELLS) | {"list"}  # ccbar theme list
    for line in ccbar.USAGE.splitlines():
        m = re.match(r"  ccbar (\S.*?)(?:\s{2,}|$)", line)
        if m:
            found |= {w for w in re.split(r"[\s|\[\]]+", m.group(1)) if re.fullmatch(r"[a-z]+", w)}
    return found


COMMAND_WORDS = command_words()


def is_command_part(token):
    """A token of a command line after "ccbar": a command word, a placeholder (NAME, NOM, DATEI), an option, a
    path or a file, an id, or a group of these ([list | new NAME [BASE]], bash|zsh)."""
    parts = [p for p in re.split(r"[|\[\]()]+", token) if p]
    return all(p in COMMAND_WORDS or p.isupper() or p.startswith("-") or "/" in p or "." in p or p in IDS
               or p in NAMES for p in parts)


def scrub(module, text):
    """A command's output without what no language translates: the usage text, the commands, options, paths,
    URLs, file names and ids. The element ids that start the rows of ccbar modules go too."""
    text = text.replace(module.USAGE.strip(), "")
    for keys in KEY_LISTS:
        text = text.replace(keys, "")
    rows = []
    for row in text.splitlines():
        tokens, kept, in_command = row.split(), [], False
        for k, token in enumerate(tokens):
            if token in ("ccbar", "ccbar:") or re.search(r"[/\\]ccbar(\.py|_run\.py)?[\"']?$", token):  # ccbar: an error
                in_command = token != "ccbar:"
                continue
            if in_command and is_command_part(token):
                continue
            in_command = False
            bare = token.strip("'«»\"“”„‘’()[],.:;")
            if (re.search(r"[/\\~]|^--?\w|^\w+=|\.(json|md|py|bak|url|yml|conf)$|^#[0-9a-f]{6}$", bare) or bare in IDS
                    or bare in NAMES
                    or (k == 0 and bare in module.MODULES)):
                continue
            kept.append(token)
        rows.append(" ".join(kept))
    return "\n".join(rows)


# A light Windows Terminal scheme, with a yellow and a cyan too pale for its background: ccbar theme import
SCHEME = {"name": "Sable", "background": "#fbfaf4", "foreground": "#3a3b44", "black": "#3a3b44", "red": "#c4302b",
          "green": "#3d8a3d", "yellow": "#e8c000", "blue": "#2a5fc8", "purple": "#a22ca0", "cyan": "#6ad0d8",
          "white": "#e8e6dc", "brightBlack": "#80828c", "brightRed": "#d8463f", "brightGreen": "#4fa04f",
          "brightYellow": "#9a7600", "brightBlue": "#3d76e0", "brightPurple": "#b845b5", "brightCyan": "#1a8a92",
          "brightWhite": "#ffffff"}


def text_file(name, text):
    """Write a text file in the folder first."""
    def setup(module, folder):
        with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
            f.write(text)
        return contextlib.nullcontext()
    return setup


def env(**values):
    return lambda module, folder: mock.patch.dict(os.environ, values)


def write(where, data):
    """Write a file first: where(module) is its path."""
    def setup(module, folder):
        module.write_json(where(module), data)
        return contextlib.nullcontext()
    return setup


def settings(data):
    return lambda module, folder: (module.write_json(module.SETTINGS, data), contextlib.nullcontext())[1]


def a_copy_to_update(module, folder):
    """ccbar update writes its own file: a copy of it, here."""
    path = os.path.join(folder, "ccbar-copy.py")
    with open(path, "w") as f:
        f.write("old")
    return mock.patch.multiple(module, SELF=path, news_of_new_copy=lambda old: [("9.9.9", [module._("Themes")])],
                               refresh_command=lambda: None)


def doctor_finds_much(module, folder):
    """A broken config and a project that sets its own status line: most of the doctor's warnings at once."""
    module.write_json(os.path.join(folder, ".ccbar.json"), BROKEN)
    module.write_json(os.path.join(folder, ".claude", "settings.json"), {"statusLine": {"command": "x"}})
    return contextlib.ExitStack()


# name: (arguments, what to set up first: a function (module, folder) → a context to run it in). They run in this
# order, in one set of folders per language: install before uninstall, a backup before its restore…
COMMANDS = {
    "install": (["install"],),
    "doctor": (["doctor"],),
    "doctor --time": (["doctor", "--time"],),
    "doctor, NO_COLOR and ASCII": (["doctor"], env(NO_COLOR="1", CCBAR_ASCII="1")),
    "doctor, not UTF-8": (["doctor"], lambda module, folder: mock.patch("locale.getpreferredencoding",
                                                                         return_value="cp1252")),
    "modules": (["modules"],),
    "presets": (["presets"],),
    "save": (["save", "mine"],),
    "save again": (["save", "mine"],),
    "backup": (["backup", "backup.json", "--history"],),
    "restore, the same": (["restore", "backup.json", "--yes"],),
    "restore --undo, nothing to undo": (["restore", "--undo", "--yes"],),
    "load": (["load", "framed"],),
    "presets, one loaded": (["presets"], write(lambda m: m.CONF_PATH, {"preset": "framed", "lines": []})),
    "load gallery": (["load", "gallery/zen"],),
    "load gallery, commands": (["load", "gallery/risky"],),
    "delete": (["delete", "mine"],),
    "export": (["export", "layout.json"],),
    "export a picture": (["export", "line.svg", "minimal"],),
    "render --format plain": (["render", "--format", "plain", "-s", "--preset", "minimal"],),
    "render --format waybar": (["render", "--format", "waybar", "-s", "--line", "1"],),
    "watch --once": (["watch", "--once", "-s"],),
    "watch --once, before Claude Code": (["watch", "--once"],),
    "modules, a Python element": (["modules"], text_file("x.py", "")),
    "doctor, a Python element": (["doctor"], write(lambda m: m.CONF_PATH, {"lines": [{"left": [
        {"type": "py", "plugin": "nowhere"}]}]})),
    "themes": (["themes"],),
    "theme new": (["theme", "new", "brume", "nord"],),
    "theme add": (["theme", "add", "theme.json", "rouille"],),
    "theme use": (["theme", "use", "brume"],),
    "theme delete": (["theme", "delete", "brume"],),
    "themes, one broken": (["themes"], write(lambda m: m.theme_path("nowhere"), {"base": "x", "colors": {"y": 1}})),
    "theme add, broken": (["theme", "add", "../../ccbar/themes/nowhere.json", "broken"],),
    "theme import": (["theme", "import", "scheme.json"], text_file("scheme.json", json.dumps(SCHEME))),
    "theme import --exact --use": (["theme", "import", "scheme.json", "--exact", "--use", "--name", "sable-exact"],),
    "theme import, taken": (["theme", "import", "scheme.json"],),
    "theme import, which scheme": (["theme", "import", "settings.json"], text_file("settings.json", json.dumps(
        {"schemes": [SCHEME, dict(SCHEME, name="Dune")]}))),
    "theme import, no such scheme": (["theme", "import", "settings.json", "--scheme", "nosuch"],),
    "theme import, unknown format": (["theme", "import", "scheme.json", "--format", "frobnicate"],),
    "theme import, not a scheme": (["theme", "import", "notes.conf"], text_file("notes.conf", "hello\n")),
    "theme import, half a scheme": (["theme", "import", "half.conf"], text_file("half.conf", "background #000000\n")),
    "theme import, not a color": (["theme", "import", "bad.conf"], text_file("bad.conf", "".join(
        f"color{i} #10203{i % 10}\n" for i in range(16)) + "background #000\nforeground nowhere\n")),
    "theme import, empty stdin": (["theme", "import", "-", "--format", "kitty"],),
    "theme import, no name": (["theme", "import", "!!.conf"], text_file("!!.conf", "background #000\nforeground #fff\n"
                                                                     + "".join(f"color{i} #8{i}8\n" for i in range(16)))),
    "theme import, bad option": (["theme", "import", "scheme.json", "--frobnicate"],),
    "theme import, no file": (["theme", "import"],),
    "gallery": (["gallery"],),
    "preview": (["preview", "-s"],),
    "preview a theme": (["preview", "minimal", "-s", "--theme", "nord"],),
    "demo": (["demo"],),
    "demo, offline": (["demo", "--themes"], lambda module, folder: mock.patch.object(
        module, "http_get", side_effect=ValueError("cannot download: no network"))),
    "demo --mine": (["demo", "--mine", "--no-gallery"], write(lambda m: m.theme_path("nowhere"), {"base": "x"})),
    "demo --only-mine": (["demo", "--only-mine"], write(lambda m: m.preset_path("broken"), {"no": "lines"})),
    "demo --mine, offline": (["demo", "--mine", "--presets"], lambda module, folder: mock.patch.object(
        module, "http_get", side_effect=ValueError("cannot download: no network"))),
    "demo --only-mine, none": (["demo", "--only-mine"], lambda module, folder: mock.patch.multiple(
        module, saved_presets=lambda: [], custom_themes=lambda: [])),
    "usage": (["usage"],),
    "usage --projects": (["usage", "--projects"],),
    "usage --models": (["usage", "--models"],),
    "usage --csv": (["usage", "--csv"],),
    "stats, the cost only": (["stats"],),
    "stats": (["stats", "--days", "14"], write(lambda m: m.HISTORY, dict(HISTORY, stats=STATS["stats"]))),
    "stats --json": (["stats", "--json"],),
    "stats, ASCII and no colors": (["stats", "--no-color"], env(CCBAR_ASCII="1")),
    "project": (["project"],),
    "project init": (["project", "init"],),
    "project, its own": (["project"],),
    "trust": (["trust"],),
    "path": (["path"],),
    "restore": (["restore", "backup.json", "--yes", "--allow-commands"],),
    "restore, not sure": (["restore", "backup.json"], write(lambda m: m.preset_path("mine"), LAYOUT)),
    "restore --undo": (["restore", "--undo", "--yes", "--allow-commands"],),
    "restore --undo, again": (["restore", "--undo", "--yes", "--allow-commands"],),
    "backup, a command": (["backup", "backup-2.json"], write(lambda m: m.CONF_PATH, LAYOUT)),
    "update --check": (["update", "--check", "--force"],),
    "update": (["update", "--force"], a_copy_to_update),
    "update, up to date": (["update"], lambda module, folder: mock.patch.object(
        module, "fetch_source", return_value=f'__version__ = "{module.__version__}"\n')),
    "share --print": (["share", "mine-too", "-d", "Le modèle et le coût", "--print"],),
    "share a theme": (["share", "--theme", "rouille", "-d", "Un thème", "--print"],),
    "share, no description": (["share", "mine-too", "--print"],),
    "share, taken": (["share", "zen", "-d", "Un thème", "--print"],),
    "whats-new": (["whats-new", "2.4.0"],),
    "completion bash": (["completion", "bash"],),
    "completion powershell --install": (["completion", "powershell", "--install"],),
    "completion powershell --uninstall": (["completion", "powershell", "--uninstall"],),
    "uninstall": (["uninstall"],),
    "uninstall again": (["uninstall"],),
    "doctor, not installed": (["doctor"], env(COLORTERM="")),
    "install over another": (["install"], settings({"statusLine": {"type": "command", "command": "starship statusline"}})),
    "uninstall, the other back": (["uninstall"],),
    "doctor, another status line": (["doctor"],),
    "doctor, much to say": (["doctor"], settings({"statusLine": {"type": "command", "command": "python3 /nope/ccbar.py"},
                                                  "disableAllHooks": True})),
    "doctor, a broken config": (["doctor"], doctor_finds_much),
    # bad arguments
    "unknown command": (["frobnicate"],),
    "load, no such preset": (["load", "nosuch"],),
    "save, no name": (["save"],),
    "delete, no name": (["delete"],),
    "delete, no such": (["delete", "nosuch"],),
    "export, no file": (["export"],),
    "theme, bad": (["theme", "frob"],),
    "theme use, no such": (["theme", "use", "nosuch"],),
    "theme new, built-in": (["theme", "new", "nord"],),
    "theme delete, no such": (["theme", "delete", "nosuch"],),
    "preview, no such theme": (["preview", "-s", "--theme", "nosuch"],),
    "demo, bad delay": (["demo", "--delay", "soon"],),
    "demo, bad argument": (["demo", "zen"],),
    "completion, bad": (["completion", "tcsh"],),
    "backup, too many": (["backup", "a", "b"],),
    "backup, exists": (["backup", "backup.json"],),
    "restore, no file": (["restore"],),
    "restore, not a backup": (["restore", "layout.json"],),
    "share, no name": (["share"],),
    "share, no such theme": (["share", "--theme", "nosuch", "-d", "x"],),
    "trust, nothing": (["trust", "nothing.json"],),
    "project init, exists": (["project", "init"],),
    "stats, bad days": (["stats", "--days", "0"],),
    "stats, bad argument": (["stats", "--frob"],),
    "usage, nothing yet": (["usage"], write(lambda m: m.HISTORY, {})),
    "stats, nothing yet": (["stats"],),
    "render --format, bad": (["render", "--format", "html"],),
    "render --format, bad line": (["render", "--format", "plain", "--line", "9"],),
    "render --format, no value": (["render", "--format", "tmux", "--preset"],),
    "export a picture, bad width": (["export", "line.svg", "--width", "3"],),
    "export a picture, too many": (["export", "line.svg", "a", "b"],),
    "watch, bad interval": (["watch", "--interval", "0"],),
    "watch, bad argument": (["watch", "--frob"],),
}


def fake_get(url, *a, **k):
    if url in PAGES:
        return PAGES[url]
    raise ValueError(f"cannot download {url}: HTTP Error 404: Not Found")


def run(module, args):
    """What ccbar prints for `args`, stdout and stderr, without colors."""
    out = io.StringIO()
    with mock.patch.object(sys, "argv", ["ccbar", *args]), redirect_stdout(out), redirect_stderr(out), \
            mock.patch("sys.stdin", io.StringIO("")):
        try:
            module.main()
        except SystemExit:
            pass
    return plain(out.getvalue())


def render_here(module):
    """subprocess.run, but the status line's command, which the doctor runs, renders in this process: a copy of
    ccbar run as a script would write its launcher next to itself."""
    real = subprocess.run

    def fake_run(command, *args, **kw):
        if not (kw.get("shell") and str(command).endswith(" render")):
            return real(command, *args, **kw)
        out = io.StringIO()
        with redirect_stdout(out), mock.patch("sys.stdin", io.StringIO(kw.get("input") or "")):
            module.cmd_render()
        return subprocess.CompletedProcess(command, 0, out.getvalue(), "")
    return mock.patch.object(subprocess, "run", fake_run)


def outputs(module, code):
    """{command: what it prints} for every command of COMMANDS, in `module`'s language."""
    shown = {}
    with contextlib.ExitStack() as stack:
        tmp = stack.enter_context(isolated(module))
        folder = os.path.join(tmp, "work", "my-app")
        os.makedirs(folder)
        stack.callback(os.chdir, os.getcwd())
        os.chdir(folder)
        stack.enter_context(frozen_time())
        stack.enter_context(mock.patch.dict(os.environ, {"COLUMNS": "100", "COLORTERM": "truecolor"}))
        stack.enter_context(mock.patch("locale.getpreferredencoding", return_value="UTF-8"))  # Windows: cp1252
        stack.enter_context(render_here(module))
        for name in ("NO_COLOR", "CCBAR_ASCII"):
            stack.enter_context(mock.patch.dict(os.environ))
            os.environ.pop(name, None)
        stack.enter_context(mock.patch.object(module, "http_get", side_effect=fake_get))
        stack.enter_context(mock.patch.object(module, "fetch_source", return_value='__version__ = "9.9.9"\n'))
        stack.enter_context(mock.patch.object(module, "is_git_checkout", return_value=False))
        stack.enter_context(mock.patch.object(module, "managed_by", return_value=None))
        module.write_json(module.HISTORY, HISTORY)
        module.write_json(os.path.join(module.PRESETS_DIR, "mine-too.json"), LAYOUT)
        module.write_json(os.path.join(folder, "theme.json"), THEME)
        module.write_json(module.CONF_PATH, dict(module.load_config(), lines=LAYOUT["lines"]))
        for name, (args, *setup) in COMMANDS.items():
            with (setup[0](module, folder) if setup else contextlib.nullcontext()):
                shown[name] = run(module, args)
    return shown


def same_in(code):
    """The words a language has too (same_words()), but those of the commands its texts name (ccbar theme use)."""
    return same_words(ccbar.LANGUAGES[code].strings(), lambda text: scrub(ccbar, text))


class CliLanguages(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls.english = outputs(ccbar, "en")
        cls.shown = {code: outputs(module, code) for code, module in COPIES.items()}

    def test_every_command_runs(self):
        for code, shown in [("en", self.english), *self.shown.items()]:
            for name, out in shown.items():
                with self.subTest(code=code, command=name):
                    self.assertTrue(out.strip())
                    self.assertNotIn("Traceback", out)

    def test_no_english(self):
        for code, shown in self.shown.items():
            module, texts, same = COPIES[code], Texts(code), same_in(code)
            for name, out in shown.items():
                if name in UNCHECKED:
                    continue
                english, out = scrub(ccbar, self.english[name]), scrub(module, out)
                with self.subTest(code=code, command=name):
                    self.assertEqual((leftovers(english, out, same, GIVEN) - NAMES_TOO,
                                      [s for s in english_strings(texts, out) if s not in GIVEN]), (set(), []))

    def test_the_check_sees_a_leftover(self):
        # an English message in a French output is found; the commands, paths and ids around it are not
        english = scrub(ccbar, "✓ theme 'brume' deleted\nccbar theme use NAME · ccbar themes\n/tmp/a/config.json")
        shown = scrub(COPIES["fr"], "✓ theme 'brume' deleted\nccbar theme use NOM · ccbar themes\n/tmp/a/config.json")
        self.assertEqual(leftovers(english, shown, same_in("fr"), GIVEN), {"theme", "deleted"})


class TypedThemes(unittest.TestCase):
    """The commands that take a theme take none by the name your language shows (aucun, ninguno, keins), and still
    in English; a theme of yours by that name wins. ccbar keeps none."""

    def test_none_in_each_language(self):
        for code, module in [("en", ccbar), *COPIES.items()]:
            shown = module.theme_label("none")
            with self.subTest(code=code), isolated(module):
                for typed in (shown, shown.upper(), "none"):
                    module.write_json(module.CONF_PATH, {"theme": "nord"})
                    out = run(module, ["theme", "use", typed])
                    self.assertEqual(module.load_config()["theme"], "none", out)
                    self.assertIn(shown, out)
                run(module, ["theme", "new", "brume", shown])
                with open(module.theme_path("brume"), encoding="utf-8") as f:
                    self.assertEqual(json.load(f)["base"], "none")
                self.assertEqual(module.theme_arg(["--theme", shown, "-s"]), ("none", ["-s"]))  # preview
                self.assertEqual(module.theme_arg([f"--theme={shown.title()}"]), ("none", []))
                out = run(module, ["theme", "use", "nosuch"])  # the themes it lists: none in the language
                self.assertIn(module._("no theme named '{name}' (themes: {themes})", name="nosuch",
                                       themes=", ".join([shown, *list(module.THEMES)[1:], "brume"])), out)
                self.assertTrue(run(module, ["themes"]).startswith(f"  ● {shown} "))
                if code != "en":  # a theme of yours named aucun is yours
                    module.write_json(module.theme_path(shown), {"base": "nord", "colors": {}})
                    run(module, ["theme", "use", shown])
                    self.assertEqual(module.load_config()["theme"], shown)


if __name__ == "__main__":
    lang = sys.argv[1] if len(sys.argv) > 1 else "fr"
    module = ccbar if lang == "en" else COPIES[lang]
    for name, out in outputs(module, lang).items():
        print(f"===== {name}: ccbar {' '.join(COMMANDS[name][0])}\n{out}")
