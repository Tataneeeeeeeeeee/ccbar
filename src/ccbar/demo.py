"""ccbar demo: the presets and the themes, built-in and the gallery's (and yours with --mine), one after the other,
with sample data."""

import json
import os
import sys
import time

from .config import DEFAULT_CONFIG, load_config
from .gallery import GALLERY_THEMES, fetch_gallery, fetch_gallery_theme
from .helpers import fit, text_width
from .i18n import _, _n, set_time_locale
from .presets import BUILTIN_PRESETS, PRESET_DESCRIPTIONS, apply_layout, check_layout, preset_path, saved_presets
from .render import output_width, render_text, sample_data
from .share import fetch_layout, without_commands
from .style import (THEME_DESCRIPTIONS, THEMES, ascii_mode, ascii_text, check_theme, custom_themes, read_theme,
                    theme_label)


DEMO_DELAY = 4.0  # seconds a step stays on screen
DEMO_TIMEOUT = 8  # seconds a download of the gallery may take
# Not one of yours for --mine: the layout ccbar kept when another was loaded (ccbar load), not a preset you saved
NOT_MINE = ("autosave",)


def demo_options(args):
    """{presets, themes, delay, loop, gallery, mine, only_mine} of ccbar demo's arguments. Raises ValueError."""
    opts = dict(presets=False, themes=False, delay=DEMO_DELAY, loop=False, gallery=True, mine=False, only_mine=False)
    it = iter(args)
    for a in it:
        if a in ("--presets", "--themes", "--loop", "--mine"):
            opts[a[2:]] = True
        elif a == "--only-mine":
            opts["mine"] = opts["only_mine"] = True
        elif a == "--no-gallery":
            opts["gallery"] = False
        elif a == "--delay" or a.startswith("--delay="):
            value = a.split("=", 1)[1] if "=" in a else next(it, "")
            try:
                delay = float(value)
            except ValueError:
                delay = -1.0
            if not 0 <= delay <= 3600:  # nan too
                raise ValueError(_("--delay takes a number of seconds, such as 2.5"))
            opts["delay"] = delay
        else:
            raise ValueError(_("usage: ccbar demo [--presets] [--themes] [--delay SECONDS] [--loop] [--no-gallery] "
                               "[--mine | --only-mine]"))
    if not opts["presets"] and not opts["themes"]:
        opts["presets"] = opts["themes"] = True
    return opts


def printable(text):
    """A text of the gallery, without what would act on the terminal (escapes, new lines)."""
    return "".join(c for c in str(text) if c.isprintable())


def demo_steps(presets=True, themes=True, gallery=True, timeout=DEMO_TIMEOUT, mine=False, only_mine=False):
    """([{kind, source, name, desc}], notes): the built-in presets, the gallery's, yours (mine), the built-in themes,
    the gallery's, yours. When the gallery cannot be downloaded, the others only, and a note that says so; with
    only_mine, yours only. A file of yours that cannot be shown is left out, with a note."""
    steps, notes = [], []
    lists = {"preset": [], "theme": []}
    if gallery and not only_mine:
        for kind, url in (("preset", None), ("theme", GALLERY_THEMES)):
            if kind == "preset" and presets or kind == "theme" and themes:
                try:
                    lists[kind] = fetch_gallery(timeout=timeout, url=url)
                except ValueError:
                    notes.append(_("the gallery could not be downloaded: built-in presets and themes only")
                                 if not mine else _("the gallery could not be downloaded: it is left out"))
                    break  # no network: do not wait for the other list too
    yours = my_steps(presets, themes, notes) if mine else {"preset": [], "theme": []}
    if presets:
        if not only_mine:
            steps += [dict(kind="preset", source="built-in", name=n, desc=PRESET_DESCRIPTIONS.get(n, ""))
                      for n in BUILTIN_PRESETS]
            steps += [dict(kind="preset", source="gallery", name=n, desc=printable(d)) for n, d in lists["preset"]]
        steps += yours["preset"]
    if themes:
        if not only_mine:
            steps += [dict(kind="theme", source="built-in", name=n, desc=THEME_DESCRIPTIONS.get(n, ""))
                      for n in THEMES]
            steps += [dict(kind="theme", source="gallery", name=n, desc=printable(d)) for n, d in lists["theme"]]
        steps += yours["theme"]
    return steps, notes


def my_preset(name):
    """The layout of your saved preset `name`, read from its file (whatever its name looks like). Raises
    ValueError."""
    path = preset_path(name)
    try:
        with open(path, encoding="utf-8") as f:
            return check_layout(json.load(f), path)
    except (OSError, ValueError) as e:
        raise ValueError(str(e))


def my_theme(name):
    """The palette of your theme `name`. Raises ValueError when its file cannot be read or has a mistake."""
    palette, problems = read_theme(name)
    if problems:
        raise ValueError(problems[0])
    return palette


def my_steps(presets, themes, notes):
    """{kind: [step]}: your saved presets (autosave left out, see NOT_MINE) and your themes, those that can be read.
    Adds to notes the ones that cannot, and that you have none."""
    found = {"preset": [], "theme": []}
    broken = {"preset": [], "theme": []}
    asked = [k for k, on in (("preset", presets), ("theme", themes)) if on]
    names = {"preset": [n for n in saved_presets() if n not in NOT_MINE] if presets else [],
             "theme": custom_themes() if themes else []}
    for kind in asked:
        read = my_preset if kind == "preset" else my_theme
        for name in names[kind]:
            try:
                read(name)
            except ValueError:
                broken[kind].append(printable(name))
                continue
            found[kind].append(dict(kind=kind, source="mine", name=name, desc=""))
    none = [k for k in asked if not names[k]]
    if none == ["preset", "theme"]:
        notes.append(_("you have no presets or themes of your own"))
    elif none == ["preset"]:
        notes.append(_("you have no presets of your own"))
    elif none == ["theme"]:
        notes.append(_("you have no themes of your own"))
    if broken["preset"]:
        notes.append(_n("your preset {names} cannot be read: left out", "your presets {names} cannot be read: left out",
                        len(broken["preset"]), names=", ".join(broken["preset"])))
    if broken["theme"]:
        notes.append(_n("your theme {names} has mistakes: left out", "your themes {names} have mistakes: left out",
                        len(broken["theme"]), names=", ".join(broken["theme"])))
    return found


def demo_base():
    """What a step keeps of your config: your theme (for the presets) and the ASCII mode; nothing else of yours."""
    cfg = load_config()
    return {k: cfg[k] for k in ("theme", "ascii") if cfg.get(k)}


def step_config(step, base, cache, timeout=DEMO_TIMEOUT):
    """The config a step shows: a preset as it is, its commands not run (yours too), or a theme on the default
    layout. None when a preset or a theme of the gallery cannot be downloaded (cache keeps what was, for --loop).
    Raises ValueError when one of yours can no longer be read."""
    name, got = step["name"], None
    if step["source"] == "mine":
        got = without_commands(my_preset(name)) if step["kind"] == "preset" else my_theme(name)
    elif step["source"] == "gallery":
        key = (step["kind"], name)
        if key not in cache:
            try:
                if step["kind"] == "preset":
                    cache[key] = without_commands(fetch_layout("gallery/" + name, timeout=timeout)[1])
                else:
                    palette, problems = check_theme(fetch_gallery_theme(name, timeout=timeout))
                    cache[key] = None if problems else palette
            except ValueError:
                cache[key] = None
        got = cache[key]
        if got is None:
            return None
    if step["kind"] == "preset":
        layout = got if step["source"] != "built-in" else without_commands(BUILTIN_PRESETS[name])
        return apply_layout(base, layout)
    cfg = apply_layout(base, DEFAULT_CONFIG)
    cfg["theme"] = got if step["source"] != "built-in" else name
    return cfg


STEP_LABELS = {
    ("preset", "built-in"): _("built-in preset"), ("preset", "gallery"): _("gallery preset"),
    ("theme", "built-in"): _("built-in theme"), ("theme", "gallery"): _("gallery theme"),
    ("preset", "mine"): _("your preset"), ("theme", "mine"): _("your theme"),
}


def step_text(step, cfg, columns):
    """A step as it shows: its name and where it comes from, its description, then the status line it gives with
    the sample data, as wide as the terminal lets it be."""
    if not int(cfg.get("width") or 0) > 0:
        cfg = dict(cfg, width=output_width(cfg, columns))
    data = sample_data()
    name = theme_label(step["name"]) if step["kind"] == "theme" else printable(step["name"])
    label = STEP_LABELS[step["kind"], step["source"]]
    head = f"\033[1m{fit(name, columns)}\033[0m"
    if text_width(name) + 2 + text_width(label) <= columns:
        head += f"  \033[2m{label}\033[0m"
    desc = f"\033[2m{fit(step['desc'], columns)}\033[0m\n" if step["desc"] else ""
    return in_ascii(f"{head}\n{desc}\n", cfg) + render_text(data, cfg, json.dumps(data), True)


def shown_step(step, base, cache):
    """step_text() at the terminal's width, or None when the step cannot be shown (not downloaded, or a layout of
    the gallery that does not render): the demo goes on with the next one."""
    import shutil
    try:
        cfg = step_config(step, base, cache)
        return None if cfg is None else step_text(step, cfg, shutil.get_terminal_size((100, 24)).columns)
    except Exception:
        return None


def in_ascii(text, cfg):
    """What the demo writes around the status line, in ASCII in ASCII mode, as the status line is."""
    return ascii_text(text) if ascii_mode(cfg) else text


def demo_hint():
    return "\033[2m" + _("to use a preset: ccbar load NAME, or gallery/NAME\n"
                          "to use a theme: ccbar theme use NAME, or ccbar theme add gallery/NAME") + "\033[0m\n"


def run_demo(opts, out=None, sleep=time.sleep, clock=time.monotonic, tty=None):
    """ccbar demo: in a terminal, a screen per step at opts["delay"] seconds each (again and again with --loop),
    the cursor hidden and the screen given back at the end; elsewhere (a pipe, a file), every step once, at once.
    Ctrl-C stops it; the terminal is restored."""
    import shutil
    out = out or sys.stdout
    tty = out.isatty() if tty is None else tty
    steps, notes = demo_steps(opts["presets"], opts["themes"], opts["gallery"], mine=opts.get("mine", False),
                              only_mine=opts.get("only_mine", False))
    base, cache = demo_base(), {}
    note = in_ascii("".join(f"\033[2m({n})\033[0m\n" for n in notes), base)
    if not steps:  # --only-mine, and nothing of yours: the note says so, no screen to take
        out.write(note)
        out.flush()
        return
    if not tty:
        out.write(note)
        for step in steps:
            text = shown_step(step, base, cache)
            if text is not None:
                out.write(text + "\n")
        out.write(in_ascii("\033[2m" + _("(sample data)") + "\033[0m\n" + demo_hint(), base))
        return
    out.write("\033[?1049h\033[?25l")  # the terminal's other screen, without the cursor
    out.flush()
    try:
        shown = None
        while True:
            for k, step in enumerate(steps):
                text = shown_step(step, base, cache)  # a download takes from the time of the step before
                if text is None:
                    continue
                if shown is not None:
                    sleep(max(0.0, opts["delay"] - (clock() - shown)))
                columns = shutil.get_terminal_size((100, 24)).columns
                footer = _("{n}/{total} · sample data · Ctrl-C to stop", n=k + 1, total=len(steps))
                out.write("\033[H\033[2J" + text + "\n" + note
                          + in_ascii(f"\033[2m{fit(footer, columns)}\033[0m", base))
                out.flush()
                shown = clock()
            if not opts["loop"] or shown is None:
                break
        if shown is not None:
            sleep(max(0.0, opts["delay"] - (clock() - shown)))
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\n\033[?25h\033[?1049l")  # a terminal without the other screen keeps the last step
        out.flush()
    out.write(note + in_ascii(demo_hint(), base))
    out.flush()


def cmd_demo(args):
    opts = demo_options(args)
    set_time_locale()
    try:
        run_demo(opts)
    except KeyboardInterrupt:  # while the gallery downloads, before the screen is taken
        print()
    except BrokenPipeError:  # ccbar demo | head: the reader is gone
        try:
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        except (OSError, ValueError, AttributeError):
            pass
