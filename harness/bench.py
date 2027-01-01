#!/usr/bin/env python3
"""How long the library's work takes, and what it allocates -- `meta/specs/TESTING.md` V-12 (TM-315).

    python3 harness/bench.py            measure, and hold it to the newest baseline
    python3 harness/bench.py --write    measure, and write `meta/bench/<date>.txt`, a new baseline

Builds `tests/fixtures/bench/bench.npk` at -O2, as the harness's second leg builds a test, with `$NPKC`
and `$NPKRT`, and runs each piece of `work.npk` ROUNDS times, in turn and not one after the other. What is
kept of a piece is its FASTEST round: whatever else the machine was doing can only add.

TWO NUMBERS A PIECE. Nanoseconds a call are this machine's. Allocations a call are the runtime's own count
(`NPK_HEAP_STATS`) of a thousand calls less that of none, and are the same everywhere.

WHAT FAILS, exit 1: an allocation more than the baseline says, on any machine; and, where the newest baseline
was written on a machine that names itself as this one does, more than 20% more time. A piece past that is
measured twice more before it is believed. On another machine the times are printed and hold nothing.

IT IS NOT PART OF `harness/run.py`, which runs beside other work and would measure that. What is machine-
independent is on every full run: `tests/unit/work_allocates.npk` holds the allocations.
"""
import argparse
import datetime
import glob
import os
import re
import subprocess
import sys
import tempfile

TREE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROGRAM = os.path.join("tests", "fixtures", "bench", "bench.npk")
WORKS = 7
ROUNDS = 9
MOST = 1.20
ROW = re.compile(r"^ *([0-9.]+) ns +([0-9.]+) allocations  (.+)$", re.M)


def machine():
    with open("/proc/cpuinfo", encoding="utf-8", errors="replace") as fh:
        names = re.findall(r"^model name\s*: (.*)$", fh.read(), re.M)
    return "%s, %d processors" % (names[0] if names else "unknown", len(names))


def build(out):
    for name in ("NPKC", "NPKRT"):
        if not os.path.isfile(os.environ.get(name, "")):
            sys.exit("`$%s` names no file" % name)
    base = os.path.join(out, "bench")
    for argv in ((os.environ["NPKC"], PROGRAM, "-o", base + ".ll"),
                 ("opt", "-O2", base + ".ll", "-o", base + ".bc"),
                 ("llc", "-O2", "-filetype=obj", "-relocation-model=static", base + ".bc", "-o", base + ".o"),
                 ("ld.lld", "-static", base + ".o", os.environ["NPKRT"], "-o", base)):
        p = subprocess.run(argv, cwd=TREE, capture_output=True, text=True)
        if p.returncode:
            sys.exit("%s: exit %d\n%s" % (" ".join(argv[:2]), p.returncode, p.stdout + p.stderr))
    return base


def run(exe, which, count, heap=False):
    """(nanoseconds, the sum, the work's name, allocations or None)."""
    env = {"NPK_HEAP_STATS": "1"} if heap else {}
    p = subprocess.run([exe, str(which), str(count)], capture_output=True, text=True, env=env)
    if p.returncode:
        sys.exit("`bench %d %d` exited %d" % (which, count, p.returncode))
    ns, total, name = p.stdout.rstrip("\n").split(" ", 2)
    got = re.search(r"^heap: .* count=([0-9]+)$", p.stderr, re.M)
    return int(ns), int(total), name, int(got.group(1)) if got else None


def measure(exe, works, counts):
    """The fastest of ROUNDS for each, in nanoseconds a call. The sum is the same every time."""
    best, sums = {}, {}
    for _ in range(ROUNDS):
        for w in works:
            ns, total, _name, _ = run(exe, w, counts[w])
            if sums.setdefault(w, total) != total:
                sys.exit("work %d answered %d and then %d" % (w, sums[w], total))
            best[w] = min(best.get(w, 1e99), ns / counts[w])
    return best


def newest():
    files = sorted(glob.glob(os.path.join(TREE, "meta", "bench", "*.txt")))
    if not files:
        return None, "", {}
    with open(files[-1], encoding="utf-8") as fh:
        text = fh.read()
    where = re.search(r"^machine: (.*)$", text, re.M)
    return (os.path.relpath(files[-1], TREE), where.group(1) if where else "",
            {name: (float(ns), float(n)) for ns, n, name in ROW.findall(text)})


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as out:
        exe = build(out)
        every = range(WORKS)
        names = {w: run(exe, w, 1)[2] for w in every}
        # Enough calls for about thirty milliseconds a round, by a first try.
        counts = {w: max(1000, int(3e7 / max(1.0, run(exe, w, 20000)[0] / 20000))) for w in every}
        allocs = {w: (run(exe, w, 1000, True)[3] - run(exe, w, 0, True)[3]) / 1000 for w in every}
        best = measure(exe, every, counts)
        base, where, old = newest()
        same = where == machine()
        problems = []
        if not a.write:
            slow = [w for w in every if same and names[w] in old and best[w] > MOST * old[names[w]][0]]
            for _ in range(2):
                if slow:
                    again = measure(exe, slow, counts)
                    best.update({w: min(best[w], again[w]) for w in slow})
                    slow = [w for w in slow if best[w] > MOST * old[names[w]][0]]
            problems += ["%s: %.1f ns a call, and %.1f in %s" % (names[w], best[w], old[names[w]][0], base)
                         for w in slow]
            problems += ["%s: %.3f allocations a call, and %.3f in %s" % (names[w], allocs[w], old[names[w]][1], base)
                         for w in every if names[w] in old and allocs[w] > old[names[w]][1]]
            problems += ["%s: in %s, and not measured" % (n, base) for n in old if n not in names.values()]
    rows = "".join("%9.1f ns %7.3f allocations  %s\n" % (best[w], allocs[w], names[w]) for w in every)
    print(rows, end="")
    if a.write:
        path = os.path.join(TREE, "meta", "bench", "%s.txt" % datetime.date.today().isoformat())
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("# Written by `python3 harness/bench.py --write`, which says what each number is.\n"
                     "machine: %s\n" % machine() + rows)
        print("written to %s" % os.path.relpath(path, TREE))
        return 0
    for p in problems:
        print("WORSE  %s" % p)
    print("held to %s, %s" % (base or "no baseline",
                              "times and allocations" if same else "allocations alone: the times are another machine's"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
