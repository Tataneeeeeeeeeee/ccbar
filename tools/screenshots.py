"""Make the screenshots of the docs and the gallery again, from sample data only.

  python3 tools/screenshots.py              all of them
  python3 tools/screenshots.py NAME...      some of them (editor, themes, gallery-zen, theme-ember, fr/editor...)
  python3 tools/screenshots.py --lang fr    the ones in French (--lang fr,de editor: the editor in French and German)
  python3 tools/screenshots.py --list       their names
  python3 tools/screenshots.py --check      exit 1 when a page shows an image with no recipe here, or an image
                                            in a screenshots folder is shown by no page (the tests run it)

Each screenshot is a recipe: a preview of a layout, or ccbar's editor run in a pseudo-terminal with keys
sent to it. Every run starts from an empty ccbar folder and the built-in presets, at a frozen instant, in
English and UTC; the gallery comes from this checkout, not from the network. A few of them (TRANSLATED) are
also made in every language that has a table, into docs/screenshots/<lang>/, for docs/languages.md. One is no page's:
og (site/assets/og.png), the picture of the site's link previews. Making them needs pyte, Pillow,
fontTools and the DejaVu fonts (see tools/screenshot.py), and a pseudo-terminal for the editor (Linux, macOS).
"""
import functools
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOW = 1_796_220_000  # Wed 2026-12-02 14:00 UTC, as in the tests
PAGES = ["README.md", "docs/*.md", "presets/README.md", "presets/themes/README.md"]
FOLDERS = ["docs/screenshots", "presets/screenshots", "presets/themes/screenshots"]  # and their folders, as fr/
# The screenshots also made in each language but English: the status line, the editor, a view and the welcome screen
TRANSLATED = ("statusline-framed", "editor", "editor-settings", "welcome")
OG = "site/assets/og.png"  # the site's link preview: no page shows it, tools/site.py names it in each page's head


def languages():
    """The codes of the languages with a table, but English: ["de", "es", "fr"], from src/ccbar/locales/."""
    with open(os.path.join(ROOT, "src", "ccbar", "locales", "__init__.py"), encoding="utf-8") as f:
        return sorted(set(re.findall(r'^\s+"(\w+)": \w+,$', f.read(), re.M)) - {"en"})


def localized(path, lang):
    """Where a screenshot goes in a language: docs/screenshots/fr/editor.png. English keeps its path."""
    if lang == "en":
        return path
    folder, name = path.rsplit("/", 1)
    return f"{folder}/{lang}/{name}"

# ccbar run at the frozen instant, with the gallery read from this checkout.
RUNNER = r"""
import importlib.util, os, sys, time
NOW, ROOT = float(sys.argv[1]), sys.argv[2]
time.time = lambda: NOW
spec = importlib.util.spec_from_file_location("ccbar", os.path.join(ROOT, "ccbar.py"))
ccbar = importlib.util.module_from_spec(spec)
sys.modules["ccbar"] = ccbar
spec.loader.exec_module(ccbar)
real_get = ccbar.http_get
def http_get(url, *a, **kw):
    if url.startswith(ccbar.GALLERY + "/"):
        with open(os.path.join(ROOT, "presets", url[len(ccbar.GALLERY) + 1:]), encoding="utf-8") as f:
            return f.read()
    return real_get(url, *a, **kw)
ccbar.http_get = http_get
sys.argv = ["ccbar"] + sys.argv[3:]
ccbar.main()
"""

BUDGETS = {"budget_day": 15, "budget_week": 60, "budget_month": 250}
TRENDS = {"lines": [
    {"left": [{"type": "trend", "metric": "context", "show_value": True},
              {"type": "trend", "metric": "burn", "show_value": True},
              {"type": "trend", "metric": "quota_5h", "show_value": True}]},
    {"left": [{"type": "spent"}, {"type": "spent", "period": "week"}, {"type": "spent", "period": "month"}]}]}
DAILY = [5.89, 3.81, 9.81, 0, 0, 2.87, 2.70, 8.09, 2.45, 7.20, 0, 0, 2.84, 11.92, 3.49, 4.68, 9.53, 0, 0,
         13.37, 13.72, 2.56, 12.30, 6.10, 0, 0, 4.40, 7.75]  # today (a Wednesday) first, nothing on weekends
PROJECTS = [("work/my-app", 0.55), ("work/api", 0.3), ("notes", 0.15)]
MODELS = [("Opus 5.5", 0.7), ("Sonnet 5.5", 0.25), ("Haiku 5.5", 0.05)]


# A working day's active minutes per hour, for a $1 day (ccbar stats): mornings and afternoons, a little evening
HOURS = {9: 2.5, 10: 4.5, 11: 4.5, 12: 1, 14: 3.5, 15: 5, 16: 5, 17: 3, 18: 1, 21: 0.8}


def sample_history(home):
    """Four weeks of spending, split between three projects and three models, with what ccbar stats shows: the
    quota peaks (the 5-hour limit reached on the busiest days), sessions and active hours."""
    days, projects, models, stats = {}, {}, {}, {}
    week = 0.0
    for i, cost in reversed(list(enumerate(DAILY))):
        when = time.gmtime(NOW - i * 86400)
        week = 0.0 if when.tm_wday == 0 else week  # the weekly quota starts again on Mondays
        if not cost:
            continue
        day = time.strftime("%Y-%m-%d", when)
        days[day] = cost
        for name, share in PROJECTS:
            projects.setdefault(os.path.join(home, name), {})[day] = round(cost * share, 2)
        for name, share in MODELS:
            models.setdefault(name, {})[day] = round(cost * share, 2)
        week += cost
        q5 = min(100, round(15 + cost * 7.2))
        stats[day] = {"q5": q5, "q7": round(week * 1.6), "sessions": 1 + int(cost // 4),
                      "hours": {str(h): min(60, round(cost * w)) for h, w in HOURS.items()}}
        if q5 >= 100:
            stats[day]["hits"] = [int(NOW - i * 86400 + 3600)]
    return {"days": days, "sessions": {}, "projects": projects, "models": models, "stats": {"days": stats}}


def version():
    """ccbar's version, as ccbar.py says."""
    with open(os.path.join(ROOT, "ccbar.py"), encoding="utf-8") as f:
        return re.search(r'^__version__ = "([^"]+)"', f.read(), re.M).group(1)


class Env:
    """An empty ccbar folder, Claude Code folder and home, for one recipe."""

    def __init__(self, lang="en"):
        self.tmp = tempfile.mkdtemp(prefix="ccbar-shot-")
        self.home = os.path.join(self.tmp, "home")
        self.conf = os.path.join(self.home, ".config", "ccbar")  # as ~/.config/ccbar, where ccbar keeps it
        self.folder = os.path.join(self.home, "work", "my-app")  # where the editor runs: ~/work/my-app
        os.makedirs(self.folder)
        self.vars = dict(os.environ, HOME=self.home, CCBAR_HOME=self.conf, CLAUDE_CONFIG_DIR=os.path.join(self.tmp, "claude"),
                         CCBAR_LANG=lang, TZ="UTC", LANG="C.UTF-8", LC_ALL="C.UTF-8", TERM="xterm-256color")
        for key in ("CCBAR_ASCII", "NO_COLOR", "COLUMNS", "LINES"):
            self.vars.pop(key, None)

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def argv(self, *args):
        return [sys.executable, "-c", RUNNER, str(NOW), ROOT, *args]

    def ccbar(self, *args, columns=96):
        out = subprocess.run(self.argv(*args), env=dict(self.vars, COLUMNS=str(columns)),
                             capture_output=True, text=True, encoding="utf-8")
        if out.returncode:
            raise SystemExit(f"ccbar {' '.join(args)}: {out.stderr.strip()}")
        return out.stdout

    def write(self, rel, data):
        path = os.path.join(self.conf, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        return path

    def setup(self, preset=None, config=None, saved=(), history=False, themes=(), seen=None):
        if preset:
            self.ccbar("load", preset)
        if config is not None:
            path = os.path.join(self.conf, "config.json")
            cfg = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
            self.write("config.json", dict(cfg, **config))
        for name in saved:
            self.ccbar("save", name)
        for name in themes:
            os.makedirs(os.path.join(self.conf, "themes"), exist_ok=True)
            shutil.copy(os.path.join(ROOT, "presets", "themes", name + ".json"), os.path.join(self.conf, "themes"))
        if history:
            self.write("history.json", sample_history(self.home))
        # the last version whose news the editor showed: this one, unless a recipe shows them
        self.write("state.json", {"seen": seen or version()})

    def preview(self, *args, columns=96):
        """A preview without its "(sample data)" line."""
        return "".join(self.ccbar("preview", *args, "-s", columns=columns).splitlines(True)[:-1])


KEYS = {"UP": "\x1bOA", "DOWN": "\x1bOB", "RIGHT": "\x1bOC", "LEFT": "\x1bOD", "ENTER": "\r", "ESC": "\x1b"}


def editor_screen(env, cols, rows, keys):
    """ccbar's editor in a pseudo-terminal of cols x rows, after the keys: the pyte screen."""
    import fcntl
    import pty
    import select
    import struct
    import termios

    from screenshot import Screen, Stream

    screen = Screen(cols, rows)
    stream = Stream(screen)
    pid, fd = pty.fork()
    if pid == 0:  # the child: ccbar's editor, in a folder of the sample home (Settings shows it), not the checkout
        os.chdir(env.folder)
        os.execve(sys.executable, env.argv(), dict(env.vars, COLUMNS=str(cols), LINES=str(rows)))
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))

    def pump(quiet):
        """Read until the editor has drawn nothing for `quiet` seconds."""
        last = time.monotonic()
        while time.monotonic() - last < quiet:
            if select.select([fd], [], [], 0.05)[0]:
                try:
                    stream.feed(os.read(fd, 65536))
                except OSError:
                    return
                last = time.monotonic()
    try:
        pump(1.0)
        for key in keys:
            os.write(fd, KEYS.get(key, key).encode())
            pump(0.6 if key == "ESC" else 0.3)
        pump(0.5)
    finally:
        os.kill(pid, 9)
        os.waitpid(pid, 0)
        os.close(fd)
    return screen


# A recipe is (its path, make(lang="en")): the line and editor ones can be made in another language, into
# localized(path, lang); the others are English only.
def line(out, *args, cols=92, light=False, **setup):
    def make(lang="en"):
        from screenshot import screenshot
        with Env(lang) as env:
            env.setup(**setup)
            screenshot(env.preview(*args, columns=cols + 4), cols, os.path.join(ROOT, localized(out, lang)), light)
    return out, make


def editor(out, cols, rows, keys, **setup):
    def make(lang="en"):
        from screenshot import draw
        with Env(lang) as env:
            env.setup(**setup)
            draw(editor_screen(env, cols, rows, keys), rows, os.path.join(ROOT, localized(out, lang)))
    return out, make


def themes_grid(out):
    def make():
        from screenshot import screenshot
        with Env() as env:
            text = ""
            for theme in ("none", "catppuccin", "nord", "dracula", "gruvbox"):
                text += f"\033[2m{theme}\033[0m\n"
                for layout in ("presets/powerline.json", "presets/gauges.json"):
                    text += env.preview(os.path.join(ROOT, layout), "--theme", theme, columns=94)
            screenshot(text, 92, os.path.join(ROOT, out))
    return out, make


def trends(out):
    def make():
        from screenshot import screenshot
        with Env() as env:
            path = env.write("trends.json", TRENDS)
            screenshot(env.preview(path, columns=84), 80, os.path.join(ROOT, out))
    return out, make


def stats(out):
    """ccbar stats over two weeks of the sample history, in 80 columns."""
    def make():
        from screenshot import screenshot
        with Env() as env:
            env.setup(history=True)
            screenshot(env.ccbar("stats", "--days", "14", columns=80), 80, os.path.join(ROOT, out))
    return out, make


def gallery():
    """A recipe per preset and per theme of the online gallery, from their index."""
    def index(*path):
        with open(os.path.join(ROOT, "presets", *path), encoding="utf-8") as f:
            return json.load(f)
    out = {}
    for entry in index("index.json"):
        name = entry["name"]
        out["gallery-" + name] = line(f"presets/screenshots/{name}.png", os.path.join(ROOT, "presets", name + ".json"))
    for entry in index("themes", "index.json"):
        name = entry["name"]
        light = index("themes", name + ".json").get("base") == "light"  # made for a light terminal: shown in one
        out["theme-" + name] = line(f"presets/themes/screenshots/{name}.png", "--theme", name, preset="default",
                                    themes=[name], light=light)
    return out


def og_image(out):
    """The picture a link to the site shows (Open Graph, 1200x630): the home page's title over the framed status line,
    in the site's colors and fonts (site/assets/fonts/, which Pillow's FreeType reads as WOFF2)."""
    def make():
        from PIL import Image, ImageDraw, ImageFont
        from screenshot import screenshot
        with Env() as env:
            env.setup(preset="framed")
            path = os.path.join(env.tmp, "line.png")
            screenshot(env.preview(columns=96), 92, path)
            with Image.open(path) as shot:
                line = shot.convert("RGBA")
        bg, green, accent, head, dim = "#101113", "#7fb38a", "#e8a184", "#f3eee4", "#9a968d"  # site/assets/site.css

        def font(size, weight):
            f = ImageFont.truetype(os.path.join(ROOT, "site", "assets", "fonts", "jetbrains-mono.woff2"), size,
                                   layout_engine=ImageFont.Layout.BASIC)
            f.set_variation_by_axes([weight])
            return f
        w, h, pad = 1200, 630, 64
        img = Image.new("RGB", (w, h), bg)
        d = ImageDraw.Draw(img)
        small, title = font(26, 400), font(60, 800)
        d.text((pad, 52), "~ $ ccbar", font=small, fill=green)
        x = pad + small.getlength("~ $ ccbar") + 10
        d.rectangle([x, 56, x + 13, 56 + 28], fill=accent)
        for i, text in enumerate(("Build your own Claude", "Code status line.")):
            d.text((pad, 112 + i * 74), text, font=title, fill=head)
        width = w - 2 * pad
        line = line.resize((width, round(line.height * width / line.width)), Image.LANCZOS)
        top = 290
        img.paste(line, (pad, top), line)
        d.text((pad, h - 52), "ethanvertforest.fr", font=small, fill=dim, anchor="ls")
        d.text((pad + small.getlength("ethanvertforest.fr"), h - 52), "/ccbar", font=small, fill=accent, anchor="ls")
        img.quantize(256, dither=Image.Dither.NONE).save(os.path.join(ROOT, out), optimize=True)
    return out, make


DOWN = ["DOWN"]


def recipes():
    """{name: (path from the repository's root, make())}: the English ones, then TRANSLATED in each language
    (fr/editor: docs/screenshots/fr/editor.png)."""
    out = english()
    for lang in languages():
        for name in TRANSLATED:
            path, make = out[name]
            out[f"{lang}/{name}"] = localized(path, lang), functools.partial(make, lang=lang)
    return out


def english():
    return {
        "statusline-framed": line("docs/screenshots/statusline-framed.png", preset="framed"),
        "statusline-default": line("docs/screenshots/statusline-default.png", preset="default"),
        "editor": editor("docs/screenshots/editor.png", 110, 24, DOWN * 2 + ["RIGHT"], preset="framed"),
        # the cost's options: yellow from $5, red from $10 typed, then the focus back on yellow
        "editor-options": editor("docs/screenshots/editor-options.png", 110, 32,
                                 DOWN * 2 + ["RIGHT", "ENTER", "\t", "\t", "DOWN", "ENTER", "\x15", "5", "ENTER",
                                             "DOWN", "ENTER", "\x15", "1", "0", "ENTER", "UP"], preset="framed"),
        "editor-add": editor("docs/screenshots/editor-add.png", 110, 30, DOWN * 2 + ["RIGHT"] * 3 + ["a"] + DOWN,
                             preset="framed"),
        "editor-keys": editor("docs/screenshots/editor-keys.png", 110, 28, ["?"], preset="framed"),
        "editor-ascii": editor("docs/screenshots/editor-ascii.png", 110, 22, ["o"], preset="framed", config={"ascii": True}),
        "editor-width": editor("docs/screenshots/editor-width.png", 110, 20, ["w"], config={}),
        "editor-usage": editor("docs/screenshots/editor-usage.png", 110, 32, ["$"] + DOWN * 2, config=BUDGETS, history=True),
        # dracula highlighted, with ember (from the gallery) as a theme of yours
        "editor-themes": editor("docs/screenshots/editor-themes.png", 110, 30, ["t"] + DOWN * 3, preset="framed",
                                themes=["ember"]),
        # a copy of nord: its green typed, its claude two steps lighter (not saved yet)
        "editor-theme-edit": editor("docs/screenshots/editor-theme-edit.png", 110, 32,
                                    ["t"] + DOWN * 2 + ["e", "ENTER", "\t", "DOWN", "ENTER", "\x15", *"#a3d9a5", "ENTER",
                                                       "\t", "RIGHT", "RIGHT"], preset="framed"),
        # the daily budget focused
        "editor-settings": editor("docs/screenshots/editor-settings.png", 110, 33, ["g", "\t", "\t", "\t"],
                                  preset="framed", config=BUDGETS),
        # P on a preset of yours, a description typed
        "editor-share": editor("docs/screenshots/editor-share.png", 110, 24, ["o", "P", *"Framed, with the quotas as bars"],
                               preset="framed", saved=["my-layout"]),
        # the editor as it opens after an update from 2.1.0
        "editor-whats-new": editor("docs/screenshots/editor-whats-new.png", 110, 24, [], preset="framed", seen="2.1.0"),
        "editor-gallery": editor("docs/screenshots/editor-gallery.png", 110, 32, ["o"] + DOWN * 6 + ["ENTER"] + DOWN,
                                 preset="framed", saved=["work"]),
        "welcome": editor("docs/screenshots/welcome.png", 110, 26, DOWN + ["ENTER"] + DOWN * 2),  # no config yet
        "presets": editor("docs/screenshots/presets.png", 110, 30, ["o"] + DOWN * 3, preset="sections", saved=["my-layout"]),
        "themes": themes_grid("docs/screenshots/themes.png"),
        "trends": trends("docs/screenshots/trends.png"),
        "stats": stats("docs/screenshots/stats.png"),
        **gallery(),
        # not a page's: the picture of the site's link previews (tools/site.py names it in each page's head)
        "og": og_image(OG),
    }


IMAGE = re.compile(r"!\[[^\]]*\]\(([^)\s]+\.png)\)")


def shown():
    """{image path from the root: [pages that show it]}"""
    import glob
    out = {}
    for pattern in PAGES:
        for page in sorted(glob.glob(os.path.join(ROOT, pattern))):
            with open(page, encoding="utf-8") as f:
                for target in IMAGE.findall(f.read()):
                    if "://" in target:
                        continue
                    path = os.path.relpath(os.path.normpath(os.path.join(os.path.dirname(page), target)), ROOT)
                    out.setdefault(path.replace(os.sep, "/"), []).append(os.path.relpath(page, ROOT).replace(os.sep, "/"))
    return out


def problems():
    made = {path for path, _make in recipes().values()}
    used = shown()
    files = set()
    for folder in FOLDERS:
        for path, _dirs, names in os.walk(os.path.join(ROOT, folder)):
            rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
            files |= {f"{rel}/{f}" for f in names if f.endswith(".png")}
    out = []
    for path, pages in sorted(used.items()):
        if path not in made:
            out.append(f"{path} (shown in {', '.join(pages)}) has no recipe in tools/screenshots.py")
        if not os.path.exists(os.path.join(ROOT, path)):
            out.append(f"{path} (shown in {', '.join(pages)}) does not exist: python3 tools/screenshots.py")
    for path in sorted((files | made) - set(used) - {OG}):
        out.append(f"{path} is shown by no page")
    return out


def chosen(argv):
    """The names of the recipes to make: NAME..., all of them, or with --lang fr,de [NAME...] those (by default
    TRANSLATED, or every English one for en) in these languages."""
    names = [a for a in argv if not a.startswith("-")]
    if "--lang" not in argv:
        return names or list(recipes())
    i = argv.index("--lang")
    langs = argv[i + 1].split(",") if i + 1 < len(argv) else []
    if not langs or any(lang != "en" and lang not in languages() for lang in langs):
        sys.exit(f"--lang takes en or {', '.join(languages())}, comma separated")
    names = [a for j, a in enumerate(argv) if not a.startswith("-") and j != i + 1]
    return [name if lang == "en" else f"{lang}/{name}" for lang in langs
            for name in names or (list(english()) if lang == "en" else TRANSLATED)]


def main(argv):
    if "--check" in argv:
        found = problems()
        for p in found:
            print(p)
        return 1 if found else 0
    all_recipes = recipes()
    if "--list" in argv:
        for name, (path, _make) in all_recipes.items():
            print(f"{name:<20} {path}")
        return 0
    names = chosen(argv)
    unknown = [n for n in names if n not in all_recipes]
    if unknown:
        sys.exit(f"no screenshot named {', '.join(unknown)} (python3 tools/screenshots.py --list)")
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    for name in names:
        path, make = all_recipes[name]
        os.makedirs(os.path.dirname(os.path.join(ROOT, path)), exist_ok=True)
        make()
        print("wrote", path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
