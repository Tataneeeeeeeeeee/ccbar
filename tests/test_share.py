"""ccbar share, the gallery checks, and the workflow script that handles the issues it opens."""
import importlib.util
import io
import json
import os
import shutil
import tempfile
import unittest
import urllib.parse
from contextlib import redirect_stdout
from unittest import mock

from .helpers import ROOT, ccbar, isolated

ZEN = os.path.join(ROOT, "presets", "zen.json")
spec = importlib.util.spec_from_file_location("gallery_submission", os.path.join(ROOT, ".github", "gallery_submission.py"))
submission = importlib.util.module_from_spec(spec)
spec.loader.exec_module(submission)


def layout(*items, **settings):
    return dict(settings, lines=[ccbar.make_line(items)])


class Checks(unittest.TestCase):
    def test_shared_part(self):
        cfg = dict(ccbar.read_preset(ZEN), budget_day=20, alerts=True, refresh=5, theme="nord", warn=50,
                   previous_statusline={"command": "x"})
        shared = ccbar.share_layout(cfg)
        self.assertEqual(sorted(shared), ["lines", "separator"])  # no personal settings, none at their default

    def test_gallery_presets_pass(self):
        self.assertEqual(ccbar.gallery_problems(ccbar.share_layout(ccbar.read_preset(ZEN))), [])

    def test_problems(self):
        cases = {
            "commands": (layout({"type": "model"}, {"type": "cmd", "command": "id"}), "Command elements"),
            "unknown element": (layout({"type": "nope"}), "unknown element: nope"),
            "unknown option": (layout({"type": "model", "colour": "red"}), "unknown options colour"),
            "empty": (layout(), "it is empty"),
            "not a layout": ({"left": []}, "not a ccbar layout"),
            "too big": (layout(*[{"type": "text", "text": "x" * 500}] * 40), "too big"),
            "shows nothing": (layout({"type": "agent", "when": "!agent"}), "shows nothing"),
        }
        for case, (lay, expected) in cases.items():
            with self.subTest(case):
                problems = ccbar.gallery_problems(lay)
                self.assertTrue(any(expected in p for p in problems), problems)

    def test_url(self):
        lay = ccbar.share_layout(ccbar.read_preset(ZEN))
        url, complete = ccbar.share_url("my-zen", "Calm, but mine", lay)
        self.assertTrue(complete)
        self.assertTrue(url.startswith("https://github.com/Tataneeeeeeeeeee/ccbar/issues/new?template=preset.yml&"))
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
        self.assertEqual((q["title"], q["name"], q["description"]), (["Preset: my-zen"], ["my-zen"], ["Calm, but mine"]))
        self.assertEqual(json.loads(q["layout"][0]), lay)
        big = layout(*[{"type": "text", "text": "y" * 200}] * 30)
        url, complete = ccbar.share_url("big", "d", big)
        self.assertFalse(complete)
        self.assertNotIn("layout=", url)


class Command(unittest.TestCase):
    def share(self, *args, gallery=("zen",)):
        with mock.patch.object(ccbar, "fetch_gallery", return_value=[(n, "") for n in gallery]), \
                mock.patch("webbrowser.open") as browser, redirect_stdout(io.StringIO()) as out:
            ccbar.cmd_share(list(args))
        browser.assert_not_called()  # not a terminal
        return out.getvalue()

    def test_share_a_preset(self):
        with isolated():
            out = self.share("my-zen", ZEN, "-d", "Calm,   but mine")
        url = out.strip().splitlines()[-1]
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
        self.assertEqual(q["description"], ["Calm, but mine"])
        self.assertIn("Opus 5.5", out)  # the preview

    def test_share_the_current_layout(self):
        with isolated():
            ccbar.write_json(ccbar.CONF_PATH, dict(layout({"type": "model"}), budget_day=9))
            out = self.share("mine", "-d", "Just the model", "--print")
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(out.strip().splitlines()[-1]).query)
        self.assertEqual(json.loads(q["layout"][0]), {"lines": [ccbar.make_line([{"type": "model"}])]})

    def test_refusals(self):
        with isolated():
            ccbar.write_json(ccbar.CONF_PATH, layout({"type": "cmd", "command": "id"}))
            for args, expected in ((["zen", ZEN, "-d", "x"], "already has a preset named 'zen'"),
                                   (["x", "-d", "x"], "Command elements"),
                                   (["bad name", ZEN, "-d", "x"], "preset names"),
                                   (["ok", ZEN, "-d", "<b>hi</b>"], "description"),
                                   (["ok", ZEN, "-d", ""], "description"),
                                   (["ok", ZEN], "add a description"),
                                   ([], "usage")):
                with self.subTest(args=args), mock.patch("sys.stdin", io.StringIO("")):
                    with self.assertRaises(ValueError) as e:
                        self.share(*args)
                    self.assertIn(expected, str(e.exception))

    def test_offline(self):
        with isolated(), mock.patch.object(ccbar, "fetch_gallery", side_effect=ValueError("no network")), \
                redirect_stdout(io.StringIO()) as out:
            ccbar.cmd_share(["my-zen", ZEN, "-d", "x"])
        self.assertIn("could not check the gallery's names: no network", out.getvalue())

    def test_too_long_for_a_link(self):
        with isolated():
            ccbar.write_json(ccbar.CONF_PATH, layout(*[{"type": "text", "text": "y" * 200}] * 30))
            out = self.share("long", "-d", "Long")
            self.assertTrue(os.path.exists(os.path.join(ccbar.CONF_DIR, "share-long.json")))
        self.assertIn("too long for a link", out)


class PersonalSettings(unittest.TestCase):
    def test_a_preset_keeps_your_budgets_and_alerts(self):
        mine = ccbar.normalize_config(dict(layout({"type": "cost"}), budget_day=20, budget_month=300, alerts=True,
                                           alert_at=75, alert_ahead=45, alert_pace="recent", alert_reset=100,
                                           ascii=True, language="fr"))
        loaded = ccbar.apply_layout(mine, ccbar.read_preset(ZEN))
        self.assertEqual([loaded[k] for k in ccbar.PERSONAL], [20, 0, 300, True, 75, 45, "recent", 100, True, "fr"])
        self.assertFalse(set(ccbar.PERSONAL) & set(ccbar.layout_of(mine)))  # nor are they saved in presets


BODY = """### Name

{name}

### Description

{description}

### Layout

```json
{layout}
```

### Public

- [X] This layout holds nothing private (texts, folder names) and may be shared under the MIT license."""


def event(name="night", description="A quiet night bar", lay=None, login="someone"):
    lay = json.dumps(lay if lay is not None else layout({"type": "model", "color": "blue"}), indent=2)
    return {"issue": {"number": 7, "user": {"login": login},
                      "body": BODY.format(name=name, description=description, layout=lay).replace("\n", "\r\n")}}


class Submissions(unittest.TestCase):
    """On a copy of the gallery: the real one may come to hold any name used here."""

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        shutil.copytree(os.path.join(ROOT, "presets"), os.path.join(self.root, "presets"))
        for name in os.listdir(os.path.join(self.root, "presets")):
            if name.startswith("night"):
                os.remove(os.path.join(self.root, "presets", name))

    def read(self, ev):
        return submission.read_submission(ev, self.root)

    def test_fields(self):
        f = submission.fields(event()["issue"]["body"])
        self.assertEqual(f["name"], "night")
        self.assertEqual(json.loads(f["layout"]), layout({"type": "model", "color": "blue"}))
        self.assertEqual(submission.fields("### Name\n\n_No response_\n")["name"], "")

    def test_a_good_one(self):
        sub = self.read(event())
        self.assertEqual(sub["problems"], [])
        text = submission.comment(sub)
        self.assertIn("✅ `night` is ready", text)
        self.assertIn("```\nOpus 5.5\n```", text)

    def test_bad_ones(self):
        cases = [(event(name="zen"), "already has a preset named 'zen'"),
                 (event(name="../x"), "Name:"),
                 (event(description="<script>"), "Description:"),
                 (event(lay=layout({"type": "cmd", "command": "curl x | sh"})), "Command elements"),
                 ({"issue": {"body": "### Layout\n\n{oops"}}, "not valid JSON")]
        for ev, expected in cases:
            with self.subTest(expected):
                sub = self.read(ev)
                self.assertTrue(any(expected in p for p in sub["problems"]), sub["problems"])
                self.assertIn("❌", submission.comment(sub))
                self.assertRaises(ValueError, submission.add, sub, self.root, False)

    def test_preview_cannot_close_its_block(self):
        sub = self.read(event(lay=layout({"type": "text", "text": "``` @someone"})))
        self.assertIn("````\n``` @someone\n````", submission.comment(sub))

    def test_add(self):
        root = self.root
        sub = self.read(event())
        submission.add(sub, root, screenshot=False)
        with open(os.path.join(root, "presets", "night.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), layout({"type": "model", "color": "blue"}))
        with open(os.path.join(root, "presets", "index.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)[-1], {"name": "night", "description": "A quiet night bar", "author": "someone"})
        with open(os.path.join(root, "presets", "README.md"), encoding="utf-8") as f:
            readme = f.read()
        self.assertIn("## night\n\nA quiet night bar. `ccbar load gallery/night`\n\n![night](screenshots/night.png)\n\n"
                      "## Add yours", readme)
        self.assertTrue(self.read(event())["problems"])  # now taken


@unittest.skipUnless(importlib.util.find_spec("pyte") and importlib.util.find_spec("PIL"), "screenshot tools")
class Screenshot(unittest.TestCase):
    def test_png(self):
        import sys
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        from screenshot import screenshot
        out = os.path.join(tempfile.mkdtemp(), "x.png")
        screenshot(ccbar.share_preview(ccbar.read_preset(ZEN)), 90, out)
        with open(out, "rb") as f:
            self.assertEqual(f.read(8), b"\x89PNG\r\n\x1a\n")


if __name__ == "__main__":
    unittest.main()
