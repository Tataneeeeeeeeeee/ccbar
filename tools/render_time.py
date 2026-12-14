"""How long the status line takes, as Claude Code runs it: a new Python process at each refresh.

  python3 tools/render_time.py               the built-in presets with the sample data, median of 9 renders each
  python3 tools/render_time.py --runs 21     more renders, for steadier numbers
  python3 tools/render_time.py --src         the package, src/ccbar/, instead of ccbar.py
  python3 tools/render_time.py --check       exit 1 past the budget, or when a render loads a module it should not
                                             (CI runs it, and tests/test_speed.py the same checks)

Each render is the launcher's (`import ccbar; ccbar.main()`, from compiled code Python keeps), with `render`,
the sample data on stdin and a working folder outside any git repository, in an empty ccbar folder whose config is
the preset. Python's own start (`python -c pass`) is timed between them, in the same conditions: the budget is
relative to it, so a slower machine (a CI runner, Windows) has a larger one, and the median of several runs ignores
a hiccup. The budget catches a render gone slow (a command, the network, ccbar compiled again at each run), not a
millisecond: that is what the list of loaded modules is for. A render must load none of LAZY (tools/bundle.py),
nor the other modules of NEVER: ccbar loads them only for commands, the editor, git or a cmd element.

Standard library only, Python 3.8 or later.
"""
import importlib
import importlib.util
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("ccbar_bundle", os.path.join(ROOT, "tools", "bundle.py"))
_bundle = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_bundle)

# Modules a render with no git repository and no cmd element must not load, besides LAZY: the network, files
# ccbar does not read at a render, what only the editor or a command needs.
NEVER = _bundle.LAZY | {"argparse", "colorsys", "difflib", "email", "http", "inspect", "logging", "platform", "plistlib",
                "socket", "ssl", "tarfile", "tempfile", "zipfile"}
FACTOR, MARGIN = 4, 0.1  # a render takes at most 4 Python starts and 100 ms
PRESETS = ["default", "framed", "minimal", "sections"]
# The launcher's code, which reports the modules the render loaded on stderr after the status line.
CHILD = ("import sys; before = set(sys.modules); sys.path.insert(0, sys.argv.pop(1)); import ccbar; ccbar.main(); "
         "sys.stdout.flush(); sys.stderr.write('\\nloaded: ' + ' '.join(sorted(set(sys.modules) - before)) + '\\n')")


def budget(python_start):
    return FACTOR * python_start + MARGIN


def _run(args, env, data=""):
    t = time.perf_counter()
    r = subprocess.run(args, input=data, env=env, capture_output=True, text=True, encoding="utf-8")
    took = time.perf_counter() - t
    if r.returncode != 0:
        raise RuntimeError(f"{' '.join(args[:2])}… failed ({r.returncode}): {r.stderr.strip()}")
    return took, r


def ccbar_function(import_dir, module, name):
    """A function of ccbar: of ccbar.py, or of its module in the package (src/ccbar/)."""
    sys.path.insert(0, import_dir)
    try:
        import ccbar
        return getattr(ccbar, name) if hasattr(ccbar, name) else getattr(importlib.import_module("ccbar." + module), name)
    finally:
        sys.path.remove(import_dir)


def measure(import_dir, runs=9, presets=PRESETS, python=sys.executable):
    """{"python": median seconds of python -c pass, "presets": {name: median seconds of a render}, "loaded":
    {name: the modules the render loaded}, "lines": {name: the status line}}."""
    tmp = tempfile.mkdtemp(prefix="ccbar-render-time-")
    try:
        work = os.path.join(tmp, "project")  # the session's folder: no git repository
        os.makedirs(work)
        base = {k: v for k, v in os.environ.items() if not k.startswith(("CCBAR_", "CLAUDE_", "GIT_"))}
        base.update(CCBAR_LANG="en", PYTHONIOENCODING="utf-8", CLAUDE_CONFIG_DIR=os.path.join(tmp, "claude"))
        sample_data, read_preset = ccbar_function(import_dir, "render", "sample_data"), \
            ccbar_function(import_dir, "presets", "read_preset")
        data = sample_data()
        data["cwd"] = data["workspace"]["current_dir"] = data["workspace"]["project_dir"] = work
        data = json.dumps(data)
        envs = {}
        for name in presets:
            home = os.path.join(tmp, name)
            os.makedirs(home)
            with open(os.path.join(home, "config.json"), "w", encoding="utf-8") as f:
                json.dump(read_preset(name), f)
            envs[name] = dict(base, CCBAR_HOME=home)
        render = [python, "-c", CHILD, import_dir, "render"]
        times = {name: [] for name in presets}
        starts, loaded, lines = [], {}, {}
        for name in presets:  # once first: Python writes the compiled code, ccbar its files
            _took, r = _run(render, envs[name], data)
            loaded[name] = r.stderr.rsplit("loaded: ", 1)[-1].split()
            lines[name] = r.stdout
        for _ in range(runs):  # in turns, so that a slower moment of the machine weighs on all of them
            starts.append(_run([python, "-c", "pass"], base)[0])
            for name in presets:
                times[name].append(_run(render, envs[name], data)[0])
        return {"python": statistics.median(starts), "presets": {n: statistics.median(t) for n, t in times.items()},
                "loaded": loaded, "lines": lines}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def problems(result):
    """What is wrong with a measure: a render past the budget, a module it should not load."""
    out = []
    limit = budget(result["python"])
    for name, took in result["presets"].items():
        if took > limit:
            out.append(f"{name}: {took * 1000:.0f} ms, past the budget of {limit * 1000:.0f} ms "
                       f"({FACTOR} × Python's start, {result['python'] * 1000:.0f} ms, + {MARGIN * 1000:.0f} ms)")
    for name, mods in result["loaded"].items():
        bad = sorted({m.split(".")[0] for m in mods} & NEVER)
        if bad:
            out.append(f"{name}: the render loads {', '.join(bad)} (see NEVER in tools/render_time.py)")
    return out


def main(args):
    runs = 9
    if "--runs" in args:
        runs = int(args[args.index("--runs") + 1])
    import_dir = os.path.join(ROOT, "src") if "--src" in args else ROOT
    result = measure(import_dir, runs)
    py = result["python"]
    print(f"Python {sys.version.split()[0]} on {sys.platform}, {'src/ccbar/' if '--src' in args else 'ccbar.py'}, "
          f"median of {runs}")
    print(f"  python -c pass   {py * 1000:6.1f} ms")
    for name, took in result["presets"].items():
        print(f"  {name:<16} {took * 1000:6.1f} ms   ccbar's own: {(took - py) * 1000:5.1f} ms")
    print(f"  budget           {budget(py) * 1000:6.1f} ms")
    found = problems(result)
    for p in found:
        print("render_time.py: " + p, file=sys.stderr)
    return 1 if found and "--check" in args else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
