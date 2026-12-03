"""ASCII mode: nothing but ASCII in the status line, for terminals that cannot show Unicode."""
import glob
import json
import os
import unittest
from unittest import mock

from .helpers import ROOT, ccbar, isolated, plain, render

ALL = {"lines": [ccbar.make_line([{"type": t} for t in ccbar.MODULES if t not in ("cmd", "newline")])]}


def layouts():
    for name, cfg in ccbar.BUILTIN_PRESETS.items():
        yield name, cfg
    for path in sorted(glob.glob(os.path.join(ROOT, "presets", "*.json"))):
        if not path.endswith("index.json"):
            with open(path, encoding="utf-8") as f:
                yield os.path.basename(path), json.load(f)


def asc(cfg, **more):
    return dict(cfg, ascii=True, **more)


class Output(unittest.TestCase):
    def test_every_preset_and_element_is_ascii_and_fits(self):
        for name, cfg in list(layouts()) + [("all elements", ALL)]:
            for width in (40, 80, 120):
                with self.subTest(layout=name, width=width):
                    out = render(asc(cfg), width)
                    self.assertTrue(out.isascii(), [c for c in out if not c.isascii()][:5])
                    self.assertNotIn("?", plain(out))  # every character has a real stand-in
                    # exactly as wide as in Unicode: ASCII mode never changes the layout
                    unicode = [ccbar.text_width(r) for r in plain(render(cfg, width)).splitlines()]
                    self.assertEqual([len(r) for r in plain(out).splitlines()], unicode)

    def test_bars_and_rules_keep_their_width(self):
        for bar in ccbar.BARS:
            for kind in ("quota_5h", "context"):
                cfg = {"lines": [ccbar.make_line([{"type": kind, "bar": bar, "width": 10}])]}
                with self.subTest(bar=bar, kind=kind):
                    unicode, ascii = plain(render(cfg, 80)), plain(render(asc(cfg), 80))
                    self.assertEqual(len(ascii), ccbar.text_width(unicode))  # the same layout
                    full, empty = (ccbar.ascii_char(c) for c in ccbar.BARS[bar])
                    self.assertIn(full * 4 + empty * 6 if kind == "context" else full * 6 + empty * 4, ascii)
        for char in ccbar.RULE_CHARS:
            cfg = {"lines": [ccbar.make_line([{"type": "rule", "char": char, "title": "été"}])]}
            with self.subTest(rule=char):
                row = plain(render(asc(cfg), 60)).rstrip("\n")
                self.assertEqual(len(row), 60)
                self.assertIn(" ete ", row)

    def test_stand_ins(self):
        cfg = {"lines": [ccbar.make_line([{"type": "branch"}, {"type": "git_status"}, {"type": "pr"}],
                                         right=[{"type": "quota_5h", "forecast": True, "bar": "pills", "width": 6}])]}
        row = plain(render(asc(cfg), 100))
        for part in ("main *3 ^1 s1", "PR #42 v", "5h ####--", "@ ", "! full"):
            self.assertIn(part, row)
        self.assertEqual(ccbar.ascii_text("→ 54% ⚠ ✓ ✗ … ≥"), "> 54% ! v x . >")
        self.assertEqual(ccbar.ascii_text("Écrits/café"), "Ecrits/cafe")
        self.assertEqual(ccbar.ascii_text("╔═╗║╚╝"), "+=+|++")
        self.assertEqual(ccbar.ascii_text("漢"), "??")  # as wide as what it stands for
        self.assertEqual(ccbar.ascii_text("⇒ ⬆ ◀ ⭐ ✿"), "> ^ < ** *")  # no entry for these; ⭐ is two wide

    def test_separators_frames_symbols_and_user_text(self):
        items = [{"type": "text", "text": "déjà ✻"}, {"type": "model", "wrap": "⟨ ⟩", "label": "→"}]
        items += [{"type": "sep", "symbol": s} for s in ccbar.SEP_CHARS]
        items += [{"type": "deco", "symbol": s} for s in ccbar.DECO_CHARS]
        items += [{"type": "model", "wrap": w} for w in ccbar.WRAPS]
        for sep in ccbar.SEPARATORS:
            with self.subTest(separator=sep):
                out = render(asc({"separator": sep, "lines": [ccbar.make_line(items)]}), 400)
                self.assertTrue(out.isascii(), [c for c in out if not c.isascii()][:5])
        self.assertIn("deja *", plain(render(asc({"lines": [ccbar.make_line(items[:2])]}), 80)))
        self.assertIn("<> Opus 5.5>", plain(render(asc({"lines": [ccbar.make_line(items[1:2])]}), 80)))

    def test_rows_that_start_blank(self):
        cfg = {"lines": [ccbar.make_line(right=[{"type": "model"}]), ccbar.make_line([{"type": "newline"}])]}
        out = render(asc(cfg), 30)
        self.assertTrue(out.isascii())
        self.assertTrue(plain(out).splitlines()[0].endswith("Opus 5.5"))
        self.assertEqual(len(plain(out).splitlines()[0]), 30)

    def test_off_by_default_and_forced(self):
        cfg = {"lines": [ccbar.make_line([{"type": "context"}])]}
        self.assertFalse(render(cfg, 40).isascii())
        with mock.patch.dict(os.environ, {"CCBAR_ASCII": "1"}):
            self.assertTrue(render(cfg, 40).isascii())
        with mock.patch.dict(os.environ, {"CCBAR_ASCII": "0"}):
            self.assertFalse(render(asc(cfg), 40).isascii())


class Settings(unittest.TestCase):
    def test_a_setting_of_yours(self):
        self.assertIn("ascii", [k for k, _f in ccbar.GLOBAL_FIELDS])
        self.assertIn("ascii", ccbar.PERSONAL)  # loading a preset keeps it

    def test_doctor(self):
        with isolated(), mock.patch.object(ccbar.locale, "getpreferredencoding", return_value="cp1252"):
            ccbar.write_json(ccbar.CONF_PATH, {})
            hints = {t: h for _l, t, h in ccbar.doctor_checks(os.getcwd())}
            self.assertIn("turn on ASCII mode in the settings (g)", hints["the locale is not UTF-8 (cp1252): bars and symbols may show as '?'"])
            ccbar.write_json(ccbar.CONF_PATH, {"ascii": True})
            texts = [t for _l, t, _h in ccbar.doctor_checks(os.getcwd())]
            self.assertIn("ASCII mode is on: no Unicode in the status line", texts)
            self.assertFalse([t for t in texts if "not UTF-8" in t])


if __name__ == "__main__":
    unittest.main()
