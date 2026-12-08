"""The translation tables (src/ccbar/locales/) and how ccbar picks its language. The checks on the tables run for
every language in LANGUAGES, so a new one gets them as it is added: an entry for every English template of the
code, no stale entry, the same placeholders, and formatting that never raises. tools/i18n.py lists what a table
is missing and writes it a stub."""
import datetime
import glob
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from collections import Counter
from unittest import mock

from .helpers import FROM_SRC, PACKAGE, ROOT, RUN, SCRIPT, ccbar, load

spec = importlib.util.spec_from_file_location("ccbar_i18n_tool", os.path.join(ROOT, "tools", "i18n.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)

FILES = sorted(glob.glob(os.path.join(PACKAGE, "**", "*.py"), recursive=True)) if FROM_SRC else [SCRIPT]
ENTRIES, DYNAMIC = tool.extract(FILES)  # {key: (English template, [where])}, the code under test's
TABLES = {code: lang.strings() for code, lang in ccbar.LANGUAGES.items() if code != "en"}


def english(key):
    """The English template of a table's key: the key, or the first of (template, context)."""
    return key[0] if isinstance(key, tuple) else key


def where(key):
    return ENTRIES[key][1][0]


class Tables(unittest.TestCase):
    maxDiff = None

    def test_there_are_templates(self):
        self.assertGreater(len(ENTRIES), 900)
        self.assertIn("you have no theme named '{name}'", ENTRIES)
        self.assertIn(("delete", "short"), ENTRIES)  # a context
        self.assertIn(ccbar.WHATS_NEW["2.3.0"][0], ENTRIES)  # the lines of What's new
        self.assertNotIn("2.3.0", ENTRIES)

    def test_only_these_calls_show_data(self):
        # _() is given a template written in the call, which the extraction sees, but for the lines of WHATS_NEW
        # (shown by news_rows and ccbar whats-new) and _n(), which passes one of its two
        files = Counter(at.rsplit(":", 1)[0].rsplit("/", 1)[-1] for at in DYNAMIC)
        expected = {"news_view.py": 1, "whats_new.py": 2, "i18n.py": 1} if FROM_SRC else {"ccbar.py": 4}
        self.assertEqual(dict(files), expected, DYNAMIC)

    def test_element_names_are_templates(self):
        # the name and description of every element go through _(), so each table must have them (the next test):
        # module("Thinking", …) would show English in every language
        english = {key[0] if isinstance(key, tuple) else key for key in ENTRIES}
        for key, mod in ccbar.MODULES.items():
            for field in ("name", "desc"):
                with self.subTest(element=key, field=field):
                    self.assertIn(mod[field], english)

    def test_every_template_is_translated(self):
        for code, table in TABLES.items():
            with self.subTest(code):
                missing = [f"{where(k)}: {k!r}" for k in ENTRIES if k not in table]
                self.assertEqual(missing, [], f"python3 tools/i18n.py check {code}")

    def test_nothing_left_to_translate(self):
        # tools/i18n.py new and update give an entry its English text, marked: the tables have none left
        for path in FILES:
            with open(path, encoding="utf-8") as f:
                marked = [line.strip() for line in f if line.rstrip().endswith(tool.TODO)]
            self.assertEqual(marked, [], path)

    def test_no_stale_entries(self):
        for code, table in TABLES.items():
            with self.subTest(code):
                self.assertEqual([k for k in table if k not in ENTRIES], [], f"python3 tools/i18n.py update {code}")

    def test_placeholders(self):
        for key, (template, _used) in ENTRIES.items():
            with self.subTest(key=key):
                self.assertNotIn("context", tool.placeholders(template))  # plain names only, not _()'s keyword
        for code, table in TABLES.items():
            for key, value in table.items():
                with self.subTest(code=code, key=key):
                    self.assertIsInstance(value, str)
                    self.assertTrue(value.strip() or not key.strip())
                    self.assertEqual(tool.placeholders(value), tool.placeholders(english(key)))

    def test_formatting_never_raises(self):
        data = {line for lines in ccbar.WHATS_NEW.values() for line in lines}
        for code, table in [("en", {k: english(k) for k in ENTRIES})] + list(TABLES.items()):
            for key, value in table.items():
                with self.subTest(code=code, key=key):
                    values = {name: "x" for name in tool.placeholders(value)}
                    if key in data:
                        self.assertEqual(values, {})  # shown with no values: braces would be read as placeholders
                    value.format(**values)
                    ccbar.STRINGS, saved = table, ccbar.STRINGS
                    try:
                        template, context = key if isinstance(key, tuple) else (key, None)
                        text = ccbar._(template, context=context, **values)
                    finally:
                        ccbar.STRINGS = saved
                    self.assertEqual(text, value.format(**values))

    def test_whats_new_lines_stay_short(self):
        for code, table in TABLES.items():
            for lines in ccbar.WHATS_NEW.values():
                for line in lines:
                    with self.subTest(code=code, line=line):
                        self.assertLessEqual(len(table[line]), 200)

    def test_each_language(self):
        for code, lang in ccbar.LANGUAGES.items():
            with self.subTest(code):
                self.assertRegex(code, r"^[a-z]{2,3}$")
                self.assertTrue(isinstance(lang.name, str) and lang.name.strip())
                self.assertTrue(lang.dates is None or {k: len(v) for k, v in lang.dates.items()}
                                == {"a": 7, "A": 7, "b": 12, "B": 12})
                for n in range(0, 112):
                    self.assertIsInstance(lang.singular(n), bool)
                    self.assertTrue(lang.ordinal(n).startswith(str(n)))
        self.assertEqual(ccbar.LANGUAGES["en"].strings(), {})

    def test_the_tool(self):
        """tools/i18n.py writes what it reads: a table rewritten in the code's order is the same table."""
        if not FROM_SRC:
            entries, _dynamic = tool.extract()
            self.assertEqual(set(entries), set(ENTRIES))  # ccbar.py has the templates of src/ccbar/
        lines = tool.table_lines({"a": ("a", ["src/ccbar/x.py:1"]), ("b", "short"): ("b", ["src/ccbar/y.py:2"]),
                                  "c " * 70: ("c " * 70, ["src/ccbar/y.py:3"])}, {"a": 'l\'a "b"\n', ("b", "short"): "B"})
        table = eval("{\n" + "\n".join(lines) + "\n}")
        self.assertEqual(table, {"a": 'l\'a "b"\n', ("b", "short"): "B", "c " * 70: "c " * 70})
        self.assertIn("            # src/ccbar/y.py", lines)
        self.assertTrue(lines[-1].endswith("# to translate"))
        self.assertTrue(all(len(line) <= tool.WIDTH for line in lines))


class Translate(unittest.TestCase):
    """_(), _n(), ordinal() and fmt_date() in the UI's language."""

    def table(self, strings, code="fr"):
        stack = mock.patch.multiple(ccbar, STRINGS=strings, LANG=code)
        stack.start()
        self.addCleanup(stack.stop)

    def test_english(self):
        self.assertEqual(ccbar._("you have no theme named '{name}'", name="x"), "you have no theme named 'x'")
        self.assertEqual(ccbar._("{{literal}} {n}", n=2), "{literal} 2")
        self.assertEqual(ccbar._("delete", context="short"), "delete")
        with self.assertRaises(TypeError):
            ccbar._("en", "fr")  # the old way: one template now, the translations are in the tables

    def test_a_table(self):
        self.table({"a {n}": "un {n}", "delete": "supprimer", ("delete", "short"): "suppr.", "broken {n}": "cassé {m}"})
        self.assertEqual(ccbar._("a {n}", n=1), "un 1")
        self.assertEqual(ccbar._("delete"), "supprimer")
        self.assertEqual(ccbar._("delete", context="short"), "suppr.")
        self.assertEqual(ccbar._("delete", context="other"), "delete")  # missing: English
        self.assertEqual(ccbar._("not in it {x}", x=3), "not in it 3")
        self.assertEqual(ccbar._("broken {n}", n=1), "broken 1")  # a translation that does not format: English

    def test_plural(self):
        one, other = "{n} line", "{n} lines"
        self.assertEqual([ccbar._n(one, other, n) for n in (0, 1, 2)], ["0 lines", "1 line", "2 lines"])
        self.table({one: "{n} ligne", other: "{n} lignes"})
        self.assertEqual([ccbar._n(one, other, n) for n in (0, 1, 2)], ["0 ligne", "1 ligne", "2 lignes"])

    def test_ordinal(self):
        self.assertEqual([ccbar.ordinal(n) for n in (1, 2, 3, 4, 11, 12, 21, 112)],
                         ["1st", "2nd", "3rd", "4th", "11th", "12th", "21st", "112th"])
        self.table({})
        self.assertEqual([ccbar.ordinal(n) for n in (1, 2, 11)], ["1er", "2e", "11e"])
        self.table({}, "es")
        self.assertEqual([ccbar.ordinal(n) for n in (1, 2, 11)], ["1.º", "2.º", "11.º"])

    def test_dates(self):
        d = datetime.date(2026, 12, 2)
        self.assertEqual(ccbar.fmt_date(d, "%a %d/%m"), "Wed 02/12")  # English: what the locale says (C here)
        self.table({})
        self.assertEqual(ccbar.fmt_date(d, "%A %d %B, 100%% %%a"), "mercredi 02 décembre, 100% %a")
        self.table({}, "es")
        self.assertEqual(ccbar.fmt_date(d, "%a %d %b · %A %d de %B"), "mié. 02 dic. · miércoles 02 de diciembre")


class Selection(unittest.TestCase):
    """CCBAR_LANG, then the language setting, then the locale; English when the one that decides has no table."""
    LOCALE = {"CCBAR_LANG": "", "LC_ALL": "", "LC_MESSAGES": "", "LANG": ""}

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="ccbar-lang-")
        self.addCleanup(shutil.rmtree, self.dir)
        self.conf = os.path.join(self.dir, "config.json")

    def detect(self, setting=None, **env):
        if os.path.exists(self.conf):
            os.remove(self.conf)
        if setting is not None:
            with open(self.conf, "w", encoding="utf-8") as f:
                json.dump({"language": setting}, f)
        with mock.patch.dict(os.environ, dict(self.LOCALE, **env)), \
                mock.patch.object(ccbar, "CONF_PATH", self.conf):
            return ccbar.detect_language()

    def test_codes_and_locales(self):
        for name, code in (("fr", "fr"), ("FR", "fr"), ("fr_FR.UTF-8", "fr"), ("fr_CA", "fr"), ("french", "fr"),
                           ("en_US.UTF-8", "en"), ("C.UTF-8", "en"), ("POSIX", "en"), ("es", "es"), ("es_ES.UTF-8", "es"),
                           ("es_MX", "es"), ("ja", "en"), ("ja_JP", "en"), ("", "en")):
            self.assertEqual(ccbar.language_code(name), code, name)

    def test_the_order(self):
        self.assertEqual(self.detect(), "en")
        self.assertEqual(self.detect(LANG="fr_FR.UTF-8"), "fr")
        self.assertEqual(self.detect(LANG="es_ES.UTF-8"), "es")
        self.assertEqual(self.detect(LC_ALL="C.UTF-8", LANG="fr_FR.UTF-8"), "en")  # the first one set decides
        self.assertEqual(self.detect(LC_MESSAGES="fr_FR.UTF-8", LANG="en_US.UTF-8"), "fr")
        self.assertEqual(self.detect("fr", LANG="en_US.UTF-8"), "fr")  # the setting, before the locale
        self.assertEqual(self.detect("en", LANG="fr_FR.UTF-8"), "en")
        self.assertEqual(self.detect("auto", LANG="fr_FR.UTF-8"), "fr")
        self.assertEqual(self.detect("fr", CCBAR_LANG="en"), "en")  # CCBAR_LANG first
        self.assertEqual(self.detect("en", CCBAR_LANG="fr"), "fr")

    def test_no_table(self):
        self.assertEqual(self.detect(CCBAR_LANG="ja", LANG="fr_FR.UTF-8"), "en")  # ja decides: English
        self.assertEqual(self.detect("ja", LANG="fr_FR.UTF-8"), "en")
        for broken in (1, None, ["fr"], ""):
            self.assertEqual(self.detect(broken, LANG="fr_FR.UTF-8"), "fr", broken)  # auto
        with open(self.conf, "w") as f:
            f.write("{not json")
        with mock.patch.dict(os.environ, dict(self.LOCALE, CCBAR_LANG="", LANG="fr")), \
                mock.patch.object(ccbar, "CONF_PATH", self.conf):
            self.assertEqual(ccbar.configured_language(), "auto")

    def test_a_copy_in_japanese_is_english(self):
        ja = load("ccbar_ja", {"CCBAR_LANG": "ja"})
        self.assertEqual((ja.LANG, ja.STRINGS), ("en", {}))
        self.assertEqual(ja.OPTS["color"][0], "Color")

    def test_the_setting_as_ccbar_starts(self):
        home = os.path.join(self.dir, "home")
        os.makedirs(home)
        with open(os.path.join(home, "config.json"), "w") as f:
            json.dump({"language": "fr"}, f)
        env = dict(os.environ, CCBAR_HOME=home, CCBAR_LANG="", LC_ALL="C.UTF-8", PYTHONIOENCODING="utf-8")
        out = subprocess.run(RUN + ["theme", "use", "nope"], capture_output=True, text=True, encoding="utf-8", env=env)
        self.assertIn("aucun thème nommé « nope »", out.stderr)
        env["CCBAR_LANG"] = "ja"
        out = subprocess.run(RUN + ["theme", "use", "nope"], capture_output=True, text=True, encoding="utf-8", env=env)
        self.assertIn("no theme named 'nope'", out.stderr)
        del env["CCBAR_LANG"]
        env["LC_ALL"] = "es_ES.UTF-8"  # the setting comes before the locale
        out = subprocess.run(RUN + ["theme", "use", "nope"], capture_output=True, text=True, encoding="utf-8", env=env)
        self.assertIn("aucun thème nommé « nope »", out.stderr)
        os.remove(os.path.join(home, "config.json"))
        out = subprocess.run(RUN + ["theme", "use", "nope"], capture_output=True, text=True, encoding="utf-8", env=env)
        self.assertIn("no hay ningún tema llamado «nope»", out.stderr)


if __name__ == "__main__":
    unittest.main()
