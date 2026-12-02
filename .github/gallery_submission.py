"""Gallery submissions: the issues `ccbar share` opens (.github/ISSUE_TEMPLATE/preset.yml).

  python3 .github/gallery_submission.py check EVENT.json COMMENT.md   the bot's comment on the issue
  python3 .github/gallery_submission.py add EVENT.json                add it to presets/, print name=NAME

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
    sub = {"name": f.get("name", "").strip(), "description": " ".join(f.get("description", "").split()),
           "author": (issue.get("user") or {}).get("login", ""), "layout": None, "problems": []}
    problems = sub["problems"]
    try:
        ccbar.check_preset_name(sub["name"])
    except ValueError as e:
        problems.append(f"Name: {e}")
    else:
        if os.path.exists(os.path.join(root, "presets", sub["name"] + ".json")):
            problems.append(f"Name: the gallery already has a preset named '{sub['name']}'")
    d = sub["description"]
    if not d or len(d) > 100 or re.search(r"[<>`\[\]]", d):
        problems.append("Description: one line of at most 100 characters, without < > ` [ ]")
    try:
        raw = json.loads(f.get("layout", ""))
    except ValueError as e:
        problems.append(f"Layout: not valid JSON ({e})")
    else:
        sub["layout"] = ccbar.share_layout(raw) if isinstance(raw, dict) else raw
        problems += ["Layout: " + p for p in ccbar.gallery_problems(sub["layout"])]
    return sub


def fenced(text):
    """A code block that the text cannot close early."""
    fence = "`" * max([3] + [len(r) + 1 for r in re.findall(r"`+", text)])
    return f"{fence}\n{text}\n{fence}"


def comment(sub):
    if sub["problems"]:
        return ("❌ This layout cannot go into the gallery yet:\n\n" + "\n".join(f"- {p}" for p in sub["problems"])
                + "\n\nEdit the issue to fix it: this comment follows.")
    preview = re.sub(r"\x1b\[[0-9;]*m|\x1b\]8;;[^\x07]*\x07", "", ccbar.share_preview(sub["layout"])).rstrip()
    return (f"✅ `{sub['name']}` is ready for the gallery. With sample data, 90 columns wide:\n\n{fenced(preview)}\n\n"
            "A maintainer adds it by labelling this issue `accepted`.")


def add(sub, root=ROOT, screenshot=True):
    """Write the preset, its index entry, its section of the gallery README and its screenshot."""
    if sub["problems"]:
        raise ValueError("; ".join(sub["problems"]))
    name, presets = sub["name"], os.path.join(root, "presets")
    with open(os.path.join(presets, name + ".json"), "w", encoding="utf-8") as f:
        json.dump(sub["layout"], f, ensure_ascii=False, indent=2)
        f.write("\n")
    index_path = os.path.join(presets, "index.json")
    with open(index_path, encoding="utf-8") as f:
        index = json.load(f)
    index.append({"name": name, "description": sub["description"], "author": sub["author"] or "unknown"})
    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)
        f.write("\n")
    readme = os.path.join(presets, "README.md")
    with open(readme, encoding="utf-8") as f:
        text = f.read()
    section = (f"## {name}\n\n{sub['description']}. `ccbar load gallery/{name}`\n\n"
               f"![{name}](screenshots/{name}.png)\n\n")
    text = text.replace("## Add yours\n", section + "## Add yours\n", 1) if "## Add yours\n" in text else text + "\n" + section
    with open(readme, "w", encoding="utf-8") as f:
        f.write(text)
    if screenshot:
        sys.path.insert(0, os.path.join(root, "tools"))
        from screenshot import screenshot as shoot
        shoot(ccbar.share_preview(sub["layout"]), 90, os.path.join(presets, "screenshots", name + ".png"))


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
