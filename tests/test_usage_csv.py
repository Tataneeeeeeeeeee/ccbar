"""ccbar usage --csv: the whole history as rows."""
import csv
import io
import unittest
from contextlib import redirect_stdout

from .helpers import ccbar, isolated

HISTORY = {"days": {"2026-12-02": 5.5, "2026-12-01": 3},
           "projects": {"/w/b": {"2026-12-02": 2}, "/w/a, \"quoted\"": {"2026-12-02": 3.5, "2026-12-01": 3}},
           "models": {"Opus 5.5": {"2026-12-01": 3, "2026-12-02": 5.5}, "odd": {"2026-12-02": "x"}},
           "sessions": {}}


class Csv(unittest.TestCase):
    def export(self, history):
        with isolated():
            if history is not None:
                ccbar.write_json(ccbar.HISTORY, history)
            with redirect_stdout(io.StringIO()) as out:
                ccbar.cmd_usage(["--csv"])
        return out.getvalue()

    def test_rows(self):
        text = self.export(HISTORY)
        rows = list(csv.reader(io.StringIO(text)))
        self.assertEqual(rows, [
            ["date", "scope", "name", "cost"],
            ["2026-12-01", "all", "", "3.0000"],
            ["2026-12-01", "project", "/w/a, \"quoted\"", "3.0000"],
            ["2026-12-01", "model", "Opus 5.5", "3.0000"],
            ["2026-12-02", "all", "", "5.5000"],
            ["2026-12-02", "project", "/w/a, \"quoted\"", "3.5000"],
            ["2026-12-02", "project", "/w/b", "2.0000"],
            ["2026-12-02", "model", "Opus 5.5", "5.5000"],
        ])  # sorted by day, then total / projects / models; a broken value is skipped
        self.assertNotIn("\r", text)
        self.assertNotIn("\033", text)

    def test_empty(self):
        self.assertEqual(self.export(None), "date,scope,name,cost\n")


if __name__ == "__main__":
    unittest.main()
