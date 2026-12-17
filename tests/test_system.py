"""The machine's battery, processor and memory: read from the system, hidden when it does not tell."""
import os
import tempfile
import unittest
from unittest import mock

from .helpers import ccbar, isolated, plain, render


def row(item, width=80):
    return plain(render({"lines": [ccbar.make_line([item])]}, width, {"session_id": "s"})).strip().strip(ccbar.BLANK)


class Battery(unittest.TestCase):
    def supply(self, root, name, **files):
        d = os.path.join(root, name)
        os.makedirs(d)
        for key, value in files.items():
            with open(os.path.join(d, key), "w") as f:
                f.write(str(value) + "\n")

    def test_linux(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertIsNone(ccbar.battery_linux(root))  # a desktop: no battery
            self.supply(root, "AC", type="Mains", online=0)
            self.supply(root, "hidpp_battery_0", type="Battery", scope="Device", capacity=5, status="Discharging")
            self.supply(root, "BAT0", type="Battery", status="Discharging", energy_now=30, energy_full=60)
            self.supply(root, "BAT1", type="Battery", status="Discharging", energy_now=30, energy_full=40)
            self.assertEqual(ccbar.battery_linux(root), {"pct": 60.0, "charging": False, "plugged": False})
        with tempfile.TemporaryDirectory() as root:
            self.supply(root, "AC", type="Mains", online=1)
            self.supply(root, "BAT0", type="Battery", status="Charging", capacity=42)
            self.assertEqual(ccbar.battery_linux(root), {"pct": 42.0, "charging": True, "plugged": True})

    def test_macos(self):
        text = "Now drawing from 'Battery Power'\n -InternalBattery-0 (id=123)\t85%; discharging; 4:20 remaining"
        self.assertEqual(ccbar.parse_pmset(text), {"pct": 85.0, "charging": False, "plugged": False})
        text = "Now drawing from 'AC Power'\n -InternalBattery-0 (id=123)\t100%; charged; 0:00 remaining"
        self.assertEqual(ccbar.parse_pmset(text), {"pct": 100.0, "charging": False, "plugged": True})
        self.assertIsNone(ccbar.parse_pmset("Now drawing from 'AC Power'"))  # a Mac without a battery

    def test_element(self):
        with isolated():
            for value, shown in (({"pct": 76.0, "charging": False, "plugged": False}, "bat 76%"),
                                 ({"pct": 50.0, "charging": True, "plugged": True}, "bat 50% ↑"),
                                 (None, "")):
                with mock.patch.object(ccbar, "battery", return_value=value):
                    self.assertEqual(row({"type": "battery"}), shown)
            with mock.patch.object(ccbar, "battery", return_value={"pct": 50.0, "charging": True, "plugged": True}):
                self.assertEqual(row({"type": "battery", "unplugged": True}), "")
                self.assertEqual(row({"type": "battery", "charging": False}), "bat 50%")
            with mock.patch.object(ccbar, "battery", side_effect=OSError):  # never breaks the status line
                self.assertEqual(row({"type": "battery"}), "")

    def test_lower_is_worse(self):
        with isolated():
            for pct, code in ((80, "\033[32m"), (25, "\033[33m"), (10, "\033[31m")):
                with mock.patch.object(ccbar, "battery", return_value={"pct": pct, "charging": False,
                                                                        "plugged": False}):
                    out = render({"theme": "none", "lines": [ccbar.make_line([{"type": "battery"}])]}, 80,
                                 {"session_id": "s"})
                    self.assertIn(code + f"{pct}%", out)


class Memory(unittest.TestCase):
    def test_linux(self):
        text = "MemTotal:       16000000 kB\nMemFree:         1000000 kB\nMemAvailable:    6000000 kB\n"
        self.assertAlmostEqual(ccbar.parse_meminfo(text), 62.5)
        old = "MemTotal: 1000 kB\nMemFree: 100 kB\nBuffers: 100 kB\nCached: 300 kB\n"  # no MemAvailable
        self.assertAlmostEqual(ccbar.parse_meminfo(old), 50.0)
        self.assertIsNone(ccbar.parse_meminfo(""))

    def test_macos(self):
        text = ('Mach Virtual Memory Statistics: (page size of 16384 bytes)\nPages free: 1000.\n'
                'Pages active: 200000.\nPages wired down: 100000.\n"Pages occupied by compressor": 100000.\n')
        self.assertAlmostEqual(ccbar.parse_vm_stat(text, 16384 * 800000), 50.0)
        self.assertIsNone(ccbar.parse_vm_stat("nothing", 1000))

    def test_element_and_its_thresholds(self):
        with isolated(), mock.patch.object(ccbar, "memory", return_value=62.5):
            self.assertEqual(row({"type": "memory"}), "mem 62%")
            self.assertEqual(row({"type": "memory", "width": 4}), "mem ▰▰▱▱  62%")
            self.assertEqual(row({"type": "memory", "show_from": 80}), "")  # a metric: shown from a value
            self.assertEqual(row({"type": "memory", "show_from": 60}), "mem 62%")


class Cpu(unittest.TestCase):
    def test_unix(self):
        if not hasattr(os, "getloadavg"):
            self.skipTest("no load average here")
        with mock.patch("os.getloadavg", return_value=(2.0, 1.0, 1.0)), mock.patch("os.cpu_count", return_value=8):
            with mock.patch.object(ccbar, "WINDOWS", False):
                self.assertEqual(ccbar.cpu(), 25.0)
        with mock.patch("os.getloadavg", return_value=(20.0, 1.0, 1.0)), mock.patch("os.cpu_count", return_value=4):
            with mock.patch.object(ccbar, "WINDOWS", False):
                self.assertEqual(ccbar.cpu(), 100.0)

    def test_element(self):
        with isolated(), mock.patch.object(ccbar, "cpu", return_value=None):
            self.assertEqual(row({"type": "cpu"}), "")
        with isolated(), mock.patch.object(ccbar, "cpu", return_value=37.4):
            self.assertEqual(row({"type": "cpu"}), "cpu 37%")


class Cache(unittest.TestCase):
    def test_a_command_s_value_is_kept_a_minute(self):
        with isolated():
            read = mock.Mock(return_value=42)
            self.assertEqual(ccbar.cached("x", read, now=1000), 42)
            self.assertEqual(ccbar.cached("x", read, now=1030), 42)
            self.assertEqual(read.call_count, 1)
            ccbar.cached("x", read, now=1100)
            self.assertEqual(read.call_count, 2)


class Sample(unittest.TestCase):
    def test_sample(self):
        out = plain(render({"lines": [ccbar.make_line([{"type": "battery"}, {"type": "cpu"},
                                                        {"type": "memory"}])]}, 80))
        self.assertEqual(out.strip(), "bat 76% | cpu 23% | mem 58%")


if __name__ == "__main__":
    unittest.main()
