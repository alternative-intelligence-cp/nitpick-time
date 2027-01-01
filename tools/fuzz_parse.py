#!/usr/bin/env python3
"""The parsers' fuzzer -- `meta/specs/TESTING.md` V-9 (TM-314).

    python3 tools/fuzz_parse.py [--count N] [--seed S] [--jobs J]

Builds `tests/fixtures/fuzz/fuzz_many.npk` at -O2, with the compiler `$NPKC` and the runtime
`$NPKRT`, and `opt`, `llc` and `ld.lld` from PATH, and runs it J at a time, a million texts to a
run and each run with a seed of its own, until N texts are made: a hundred million unless told
otherwise, about a minute of one processor. What a text is owed is in `fuzz.npk` beside it.

Prints how many texts were made and how many of them were read, and exits 0. At a fault it prints
the run's seed, which parser, the code and the text, and exits 1. A program stopped by a signal, by
one of its `failsafe`'s codes or by the clock is a fault too, and its seed is what is printed: a text that
traps has no chance to say so, and the same seed finds it again.

A TEXT THAT FINDS SOMETHING IS KEPT FOR EVER (V-10), in `tests/fixtures/fuzz/`, with a test that
reads it. None has yet.
"""
import argparse
import concurrent.futures
import os
import subprocess
import sys
import tempfile

TREE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROGRAM = os.path.join("tests", "fixtures", "fuzz", "fuzz_many.npk")
EACH = 1000000
PARSERS = ("parse_rfc3339", "parse_rfc3339_lenient", "parse_rfc3339_prefix", "parse_iso_date",
           "parse_iso_date_expanded", "parse_iso_time", "parse_iso_datetime", "parse_iso_week_date",
           "parse_iso_ordinal_date", "parse_rfc5322", "parse_http_date", "from_unix_secs",
           "period_parse_iso", "parse_with", "parse_with_prefix")


def build(out):
    """The program, as the harness's second leg builds one."""
    for name in ("NPKC", "NPKRT"):
        if not os.path.isfile(os.environ.get(name, "")):
            sys.exit("`$%s` names no file" % name)
    base = os.path.join(out, "fuzz_many")
    for argv in ((os.environ["NPKC"], PROGRAM, "-o", base + ".ll"),
                 ("opt", "-O2", base + ".ll", "-o", base + ".bc"),
                 ("llc", "-O2", "-filetype=obj", "-relocation-model=static", base + ".bc", "-o", base + ".o"),
                 ("ld.lld", "-static", base + ".o", os.environ["NPKRT"], "-o", base)):
        p = subprocess.run(argv, cwd=TREE, capture_output=True, text=True)
        if p.returncode:
            sys.exit("%s: exit %d\n%s" % (" ".join(argv[:2]), p.returncode, p.stdout + p.stderr))
    return base


def run(exe, seed, count):
    """One run. (texts read, None) or (0, what was wrong)."""
    try:
        p = subprocess.run([exe, str(seed), str(count)], capture_output=True, text=True, timeout=600)
    except subprocess.TimeoutExpired:
        return 0, "seed %d: still running after ten minutes" % seed
    words = p.stdout.split()
    if p.returncode == 0 and len(words) == 2 and words[0] == "clean":
        return int(words[1]), None
    if p.returncode == 1 and len(words) in (4, 5) and words[0] == "fault":
        text = bytes.fromhex(words[4] if len(words) == 5 else "")
        return 0, "seed %d, text %s: %s, code %s: %r" % (seed, words[3], PARSERS[int(words[2])], words[1], text)
    return 0, "seed %d: exit %d, and nothing said: a trap, or a code of `failsafe`'s" % (seed, p.returncode)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--count", type=int, default=100 * EACH)
    ap.add_argument("--seed", type=int, default=1, help="the first run's; each run after has the next")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    a = ap.parse_args()
    if a.count < 1 or a.seed < 1:
        sys.exit("a count and a seed are numbers from 1")
    runs = [(a.seed + k, min(EACH, a.count - k * EACH)) for k in range((a.count + EACH - 1) // EACH)]
    was_read, faults = 0, []
    with tempfile.TemporaryDirectory() as out:
        exe = build(out)
        with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
            for n, fault in pool.map(lambda r: run(exe, *r), runs):
                was_read += n
                if fault:
                    faults.append(fault)
                    print(fault, flush=True)
    print("%d texts, %d of them read, seeds %d to %d: %s"
          % (a.count, was_read, runs[0][0], runs[-1][0], "%d fault(s)" % len(faults) if faults else "clean"))
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main())
