"""Gallery submissions: the issues `ccbar share` opens (.github/ISSUE_TEMPLATE/preset.yml and theme.yml).

  python3 .github/gallery_submission.py check EVENT.json COMMENT.md   the bot's comment on the issue
  python3 .github/gallery_submission.py add EVENT.json                add it to presets/, print name=NAME

An issue labelled "theme" proposes a theme (presets/themes/), any other a layout (presets/).

The issue is untrusted input: it is only read from the event file, never put in a command line, and the
name that comes out has been checked against ccbar's preset names.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ["CCBAR_LANG"] = "en"
sys.path.insert(0, ROOT)
import ccbar  # noqa: E402


def fields(body):
    """{label: text} of an issue form's body: '### Label' headings, code fences dropped, _No response_ empty."""
    out, key = {}, None
    for line in (body or "").replace("\r\n", "\n").split("\n"):
        m = re.match(r"^### (.+?)\s*$", line)
        if m:
            key = m.group(1).strip().lower()
            out[key] = []
        elif key:
            out[key].append(line)
    result = {}
    for key, lines in out.items():
        text = "\n".join(lines).strip()
        m = re.fullmatch(r"(`{3,})[\w-]*\n(.*?)\n?\1", text, re.S)
        text = (m.group(2) if m else text).strip()
        result[key] = "" if text == "_No response_" else text
    return result


def read_submission(event, root=ROOT):
    issue = event.get("issue") or {}
    f = fields(issue.get("body"))
    kind = "theme" if any(label.get("name") == "theme" for label in issue.get("labels") or []) else "preset"
    sub = {"kind": kind, "name": f.get("name", "").strip(), "description": " ".join(f.get("description", "").split()),
           "author": (issue.get("user") or {}).get("login", ""), "layout": None, "problems": []}
    problems = sub["problems"]
    folder = os.path.join(root, "presets", "themes") if kind == "theme" else os.path.join(root, "presets")
    try:
        ccbar.check_preset_name(sub["name"])
    except ValueError as e:
        problems.append(f"Name: {e}")
    else:
        if os.path.exists(os.path.join(folder, sub["name"] + ".json")):
            problems.append(f"Name: the gallery already has a {kind} named '{sub['name']}'")
        elif kind == "theme" and sub["name"] in ccbar.THEMES:
            problems.append(f"Name: '{sub['name']}' is a built-in theme")
    d = sub["description"]
    if not d or len(d) > 100 or re.search(r"[<>`\[\]]", d):
        problems.append("Description: one line of at most 100 characters, without < > ` [ ]")
    field = "Theme" if kind == "theme" else "Layout"
    try:
        raw = json.loads(f.get(field.lower(), ""))
    except ValueError as e:
        problems.append(f"{field}: not valid JSON ({e})")
    else:
        if kind == "theme":
            sub["layout"] = {"base": raw.get("base", "none"), "colors": raw.get("colors", {})} if isinstance(raw, dict) else raw
            problems += [f"{field}: " + p for p in ccbar.check_theme(sub["layout"])[1]]
        else:
            sub["layout"] = ccbar.share_layout(raw) if isinstance(raw, dict) else raw
            problems += [f"{field}: " + p for p in ccbar.gallery_problems(sub["layout"])]
    return sub


def fenced(text):
    """A code block that the text cannot close early."""
    fence = "`" * max([3] + [len(r) + 1 for r in re.findall(r"`+", text)])
    return f"{fence}\n{text}\n{fence}"


def comment(sub):
    what = "theme" if sub["kind"] == "theme" else "layout"
    if sub["problems"]:
        return (f"❌ This {what} cannot go into the gallery yet:\n\n" + "\n".join(f"- {p}" for p in sub["problems"])
                + "\n\nEdit the issue to fix it: this comment follows.")
    if sub["kind"] == "theme":
        palette = ccbar.check_theme(sub["layout"])[0]
        rows = "\n".join(f"| {c} | `{palette[c]}` |" for c in ccbar.THEMEABLE if c in palette)
        return (f"✅ `{sub['name']}` is ready for the gallery, on `{sub['layout']['base']}`:\n\n| color | shade |\n|---|---|\n"
                f"{rows}\n\nA maintainer adds it by labelling this issue `accepted`; a screenshot of a status line "
                "in it is made then.")
    preview = re.sub(r"\x1b\[[0-9;]*m|\x1b\]8;;[^\x07]*\x07", "", ccbar.share_preview(sub["layout"])).rstrip()
    return (f"✅ `{sub['name']}` is ready for the gallery. With sample data, 90 columns wide:\n\n{fenced(preview)}\n\n"
            "A maintainer adds it by labelling this issue `accepted`.")


def add(sub, root=ROOT, screenshot=True):
    """Write the preset (or theme), its index entry, its section of the gallery README and its screenshot."""
    if sub["problems"]:
        raise ValueError("; ".join(sub["problems"]))
    name = sub["name"]
    presets = os.path.join(root, "presets", "themes") if sub["kind"] == "theme" else os.path.join(root, "presets")
    os.makedirs(os.path.join(presets, "screenshots"), exist_ok=True)
    with open(os.path.join(presets, name + ".json"), "w", encoding="utf-8") as f:
        json.dump(sub["layout"], f, ensure_ascii=False, indent=2)
        f.write("\n")
    index_path = os.path.join(presets, "index.json")
    try:
        with open(index_path, encoding="utf-8") as f:
            index = json.load(f)
    except FileNotFoundError:
        index = []
    index.append({"name": name, "description": sub["description"], "author": sub["author"] or "unknown"})
    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)
        f.write("\n")
    readme = os.path.join(presets, "README.md")
    try:
        with open(readme, encoding="utf-8") as f:
            text = f.read()
    except FileNotFoundError:  # the first one of its kind
        text = "# Theme gallery\n\n" if sub["kind"] == "theme" else "# Preset gallery\n\n"
    command = f"ccbar theme add gallery/{name}" if sub["kind"] == "theme" else f"ccbar load gallery/{name}"
    section = f"## {name}\n\n{sub['description']}. `{command}`\n\n![{name}](screenshots/{name}.png)\n\n"
    text = text.replace("## Add yours\n", section + "## Add yours\n", 1) if "## Add yours\n" in text else text + "\n" + section
    with open(readme, "w", encoding="utf-8") as f:
        f.write(text)
    if screenshot:
        sys.path.insert(0, os.path.join(root, "tools"))
        from screenshot import screenshot as shoot
        shown = ccbar.theme_preview(sub["layout"]) if sub["kind"] == "theme" else ccbar.share_preview(sub["layout"])
        light = sub["kind"] == "theme" and sub["layout"].get("base") == "light"  # made for a light terminal
        shoot(shown, 90, os.path.join(presets, "screenshots", name + ".png"), light)


def main(argv):
    if len(argv) < 2 or argv[0] not in ("check", "add"):
        sys.exit(__doc__)
    with open(argv[1], encoding="utf-8") as f:
        sub = read_submission(json.load(f))
    if argv[0] == "check":
        with open(argv[2], "w", encoding="utf-8") as f:
            f.write(comment(sub) + "\n")
        return
    try:
        add(sub)
    except ValueError as e:
        sys.exit(f"cannot add it: {e}")
    print(f"name={sub['name']}")


if __name__ == "__main__":
    main(sys.argv[1:])
