import unittest

from .helpers import NOW, ccbar


class Format(unittest.TestCase):
    def test_tokens(self):
        self.assertEqual(ccbar.fmt_tokens(950), "950")
        self.assertEqual(ccbar.fmt_tokens(84_000), "84.0k")
        self.assertEqual(ccbar.fmt_tokens(1_250_000), "1.2M")

    def test_duration(self):
        self.assertEqual(ccbar.fmt_duration(42), "42s")
        self.assertEqual(ccbar.fmt_duration(1520), "25m20s")
        self.assertEqual(ccbar.fmt_duration(7260), "2h01m")

    def test_remaining(self):
        self.assertEqual(ccbar.fmt_remaining(NOW + 300, NOW), "5m")
        self.assertEqual(ccbar.fmt_remaining(NOW + 7140, NOW), "1h59")
        self.assertEqual(ccbar.fmt_remaining(NOW + 300_000, NOW), "3d11h")
        self.assertEqual(ccbar.fmt_remaining(NOW - 10, NOW), "0m")

    def test_bar(self):
        self.assertEqual(ccbar.bar(50, 4, "blocks"), "██░░")
        self.assertEqual(ccbar.bar(0, 3, "blocks"), "░░░")
        self.assertEqual(ccbar.bar(150, 3, "blocks"), "███")
        self.assertEqual(ccbar.bar(-5, 2, "unknown-style"), "░░")
        for style in ccbar.BARS:
            self.assertEqual(ccbar.text_width(ccbar.bar(37, 10, style)), 10, style)

    def test_widths(self):
        self.assertEqual(ccbar.text_width("abc"), 3)
        self.assertEqual(ccbar.text_width("日本"), 4)
        self.assertEqual(ccbar.text_width("é"), 1)
        self.assertEqual(ccbar.clip("日本語", 5), "日本")
        self.assertEqual(ccbar.clip("abc", 10), "abc")

    def test_blank_protection(self):
        self.assertEqual(ccbar.protect_blanks("   "), ccbar.BLANK)
        self.assertEqual(ccbar.protect_blanks("  x"), ccbar.BLANK + " x")
        self.assertEqual(ccbar.protect_blanks("x  "), "x  ")
        colored = "\033[90m │ \033[0m"
        self.assertEqual(ccbar.protect_blanks(colored), "\033[90m" + ccbar.BLANK + "│ \033[0m")

    def test_auto_color(self):
        ctx = ccbar.Ctx({}, {"warn": 50, "crit": 80})
        self.assertEqual([ctx.color("auto", p) for p in (10, 50, 79, 80)], ["green", "yellow", "yellow", "red"])
        self.assertEqual(ctx.color("blue", 99), "blue")


if __name__ == "__main__":
    unittest.main()
