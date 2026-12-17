"""The machine's battery, processor load and memory, for the battery, cpu and memory elements.

Each is read from what the system offers without a command where it can: /sys and /proc on Linux, the Windows API
through ctypes, the load average on macOS. What only a command tells (the battery and the memory on macOS) is kept
in SYSTEM_CACHE for a minute, so that a render seldom waits for it. A value the system does not give is None: the
element is hidden."""

import json
import os
import re
import sys
import time

from .paths import SYSTEM_CACHE, WINDOWS


CACHE_AGE = 60  # seconds a value read by a command (macOS) is kept


def _read_cache():
    try:
        with open(SYSTEM_CACHE, encoding="utf-8") as f:
            cache = json.load(f)
    except (OSError, ValueError):
        return {}
    return cache if isinstance(cache, dict) else {}


def _write_cache(cache):
    tmp = f"{SYSTEM_CACHE}.tmp{os.getpid()}"
    try:
        os.makedirs(os.path.dirname(SYSTEM_CACHE), exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cache, f)
        os.replace(tmp, SYSTEM_CACHE)
    except OSError:
        try:
            os.remove(tmp)
        except OSError:
            pass


def cached(key, read, now=None):
    """read(), kept CACHE_AGE seconds in SYSTEM_CACHE under key."""
    now = time.time() if now is None else now
    cache = _read_cache()
    hit = cache.get(key)
    if isinstance(hit, list) and len(hit) == 2 and isinstance(hit[0], (int, float)) and 0 <= now - hit[0] < CACHE_AGE:
        return hit[1]
    value = read()
    cache[key] = [now, value]
    _write_cache(cache)
    return value


def _run(*cmd):
    import subprocess  # here, not at the top: a render that runs no command does not load it
    try:
        r = subprocess.run(list(cmd), capture_output=True, text=True, timeout=1.0, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return ""
    return r.stdout if r.returncode == 0 else ""


def _read_file(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read().strip()
    except (OSError, ValueError):
        return ""


# ---- battery: {"pct": 0-100, "charging": bool, "plugged": bool}, or None without a battery

def battery_linux(root="/sys/class/power_supply"):
    try:
        names = sorted(os.listdir(root))
    except OSError:
        return None
    now = full = 0.0
    pcts, statuses, plugged = [], [], False
    for name in names:
        d = os.path.join(root, name)
        kind = _read_file(os.path.join(d, "type"))
        if kind == "Mains" and _read_file(os.path.join(d, "online")) == "1":
            plugged = True
        if kind != "Battery" or _read_file(os.path.join(d, "scope")) == "Device":  # not a mouse's battery
            continue
        status = _read_file(os.path.join(d, "status"))
        statuses.append(status)
        for a, b in (("energy_now", "energy_full"), ("charge_now", "charge_full")):
            x, y = _read_file(os.path.join(d, a)), _read_file(os.path.join(d, b))
            if x.isdigit() and y.isdigit() and int(y) > 0:
                now, full = now + int(x), full + int(y)
                break
        else:
            cap = _read_file(os.path.join(d, "capacity"))
            if cap.isdigit():
                pcts.append(int(cap))
    if not statuses:
        return None
    pct = now * 100 / full if full else (sum(pcts) / len(pcts) if pcts else None)
    if pct is None:
        return None
    charging = "Charging" in statuses
    plugged = plugged or charging or all(s in ("Full", "Not charging") for s in statuses)
    return {"pct": min(100.0, pct), "charging": charging, "plugged": plugged}


def parse_pmset(text):
    """The battery from `pmset -g batt` (macOS)."""
    m = re.search(r"(\d+)%;\s*([\w ]+)", text or "")
    if not m:
        return None
    state = m.group(2).strip().lower()
    plugged = "AC Power" in text or state in ("charging", "charged", "finishing charge")
    return {"pct": float(m.group(1)), "charging": state == "charging", "plugged": plugged}


def battery_windows():
    import ctypes  # here, not at the top: only Windows and macOS need it

    class PowerStatus(ctypes.Structure):
        _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte),
                    ("BatteryLifePercent", ctypes.c_ubyte), ("SystemStatusFlag", ctypes.c_ubyte),
                    ("BatteryLifeTime", ctypes.c_ulong), ("BatteryFullLifeTime", ctypes.c_ulong)]
    st = PowerStatus()
    if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(st)):
        return None
    if st.BatteryFlag & 128 or st.BatteryLifePercent > 100:  # no battery, or unknown
        return None
    return {"pct": float(st.BatteryLifePercent), "charging": bool(st.BatteryFlag & 8),
            "plugged": st.ACLineStatus == 1}


def battery():
    if WINDOWS:
        return battery_windows()
    if sys.platform == "darwin":
        return cached("battery", lambda: parse_pmset(_run("pmset", "-g", "batt")))
    return battery_linux()


# ---- processor: the share of the processors at work, 0-100

def cpu_windows(now):
    """The processors' busy share since the previous render (GetSystemTimes), None at the first."""
    import ctypes  # here, not at the top: only Windows and macOS need it
    idle, kernel, user = (ctypes.c_ulonglong(), ctypes.c_ulonglong(), ctypes.c_ulonglong())
    if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
        return None
    sample = [idle.value, kernel.value + user.value]  # kernel time includes idle time
    cache = _read_cache()
    before = cache.get("cpu_times")
    cache["cpu_times"] = [now] + sample
    _write_cache(cache)
    if not (isinstance(before, list) and len(before) == 3) or now - before[0] > 600:
        return None
    total = sample[1] - before[2]
    return None if total <= 0 else max(0.0, min(100.0, (1 - (sample[0] - before[1]) / total) * 100))


def cpu(now=None):
    if WINDOWS:
        return cpu_windows(time.time() if now is None else now)
    try:
        load = os.getloadavg()[0]
    except (AttributeError, OSError):
        return None
    return min(100.0, load * 100 / (os.cpu_count() or 1))


# ---- memory: the share in use, 0-100

def parse_meminfo(text):
    values = {}
    for line in (text or "").splitlines():
        m = re.match(r"(\w+):\s+(\d+)", line)
        if m:
            values[m.group(1)] = int(m.group(2))
    total = values.get("MemTotal")
    available = values.get("MemAvailable")
    if available is None and "MemFree" in values:  # a kernel before 3.14
        available = values["MemFree"] + values.get("Buffers", 0) + values.get("Cached", 0)
    if not total or available is None:
        return None
    return max(0.0, min(100.0, (total - available) * 100 / total))


def parse_vm_stat(text, total):
    """The memory in use from `vm_stat` (macOS): active, wired and compressed pages, out of the total."""
    size = re.search(r"page size of (\d+) bytes", text or "")
    if not (size and total):
        return None
    pages = {}
    for line in text.splitlines():
        m = re.match(r'"?([^:"]+)"?:\s+(\d+)', line.strip())
        if m:
            pages[m.group(1).strip()] = int(m.group(2))
    used = sum(pages.get(k, 0) for k in ("Pages active", "Pages wired down", "Pages occupied by compressor"))
    return max(0.0, min(100.0, used * int(size.group(1)) * 100 / total))


def memory_windows():
    import ctypes  # here, not at the top: only Windows and macOS need it

    class MemoryStatus(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong)] + \
            [(name, ctypes.c_ulonglong) for name in ("ullTotalPhys", "ullAvailPhys", "ullTotalPageFile",
                                                     "ullAvailPageFile", "ullTotalVirtual", "ullAvailVirtual",
                                                     "ullAvailExtendedVirtual")]
    st = MemoryStatus()
    st.dwLength = ctypes.sizeof(MemoryStatus)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)) or not st.ullTotalPhys:
        return None
    return (st.ullTotalPhys - st.ullAvailPhys) * 100 / st.ullTotalPhys


def memory():
    if WINDOWS:
        return memory_windows()
    if sys.platform == "darwin":
        def read():
            total = _run("sysctl", "-n", "hw.memsize").strip()
            return parse_vm_stat(_run("vm_stat"), int(total)) if total.isdigit() else None
        return cached("memory", read)
    return parse_meminfo(_read_file("/proc/meminfo"))
