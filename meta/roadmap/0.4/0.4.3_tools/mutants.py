#!/usr/bin/env python3
"""0.4.3 -- what the round trip sees by itself, and what it cannot.

    python3 -I -B mutants.py TREE TOOLCHAIN      # needs llc and ld.lld on PATH

TREE is copied; TOOLCHAIN holds `npkc` and `npkrt.o`. Each row breaks a file of the
copy alone and runs the round trip's three tests at -O0. HALVES are faults in one of
the printer and the parser, and have to be CAUGHT. LISTS are changes to the two
exceptions or the corpus, and have to be caught too. SHARED is a fault both halves
have: the round trip passes it, which is its limit, and a golden has to catch it.
"""
import concurrent.futures
import os
import shutil
import subprocess
import sys
import tempfile

GATE = ("tests/unit/format_folds", "tests/unit/sweep/every_sampled_layout",
        "tests/unit/sweep/every_format_reads_back")
GOLDENS = ("tests/golden/formats_named", "tests/golden/formats_layout",
           "tests/golden/parse_named", "tests/golden/parse_layout")
FMT = "src/fmt/fmt.npk"
EXC = "tests/fixtures/fmt/fmt_exceptions.npk"

PRINT_SIGN = ("        drop bytes_push(sink, 45u8);\n        mins = 0i64 - mins;",
              "        drop bytes_push(sink, 43u8);\n        mins = 0i64 - mins;")
HALVES = (
    ("the printer's negative offset has a +", FMT, (PRINT_SIGN,)),
    ("the parser's minus is not taken", FMT, (("    if (minus) { secs = 0i64 - secs; }\n", ""),)),
    ("unix seconds keep the offset", FMT, (("+ sod) - offset_secs;", "+ sod);"),)),
    ("three digits are read as microseconds", FMT,
     (("f.value[F_MILLI] * 1000000i64", "f.value[F_MILLI] * 1000i64"),)),
    ("a fraction's first digit is dropped", FMT,
     (("                n = n + (digit * scale);", "                n = digit * scale;"),)),
    ("noon is read as midnight", FMT,
     (("(f.value[F_HOUR12] % 12i64) + (f.value[F_PM] * 12i64)", "(f.value[F_HOUR12] % 12i64)"),)),
    ("Z is a known offset", FMT,
     (("pass Offset{ given: true, secs: 0i64, unknown: true, stop: stop };",
       "pass Offset{ given: true, secs: 0i64, unknown: false, stop: stop };"),)),
    ("a printed fraction is rounded", FMT,
     (("put_digits(sink, n / 1000i64, 6i64); }", "put_digits(sink, (n + 500i64) / 1000i64, 6i64); }"),)),
    ("twelve is written as zero", FMT, (("    if (r == 0i64) { pass 12i64; }\n", ""),)),
    ("a week-year before 0 is written", FMT,
     (("pass raw year_in_four(raw iso_week_year(c.date));", "pass raw year_in_four(c.date.year => int64);"),)),
    ("unix seconds past the calendar are written", FMT,
     (("(s >= NTIME_SECS_MIN) && (s <= NTIME_SECS_MAX)", "true"),)),
    ("a layout is refused for two wide numbers far apart", FMT,
     (("{ var_in_run = false; unix_in_run = false; }", "{ unix_in_run = false; }"),)),
    ("a leap second says nothing", FMT, (("folded_leap: ", "folded_leap: false && "),)),
    ("an hour 24 says nothing", FMT, (("folded_hour24: ", "folded_hour24: false && "),)),
)
LISTS = (
    ("the list has lost the leap second's row", EXC,
     (("FmtException[2]", "FmtException[1]"),
      ("    FmtException{ hour: false, written: 60i64, read: 59i64 },\n", ""))),
    ("the list has a third row", EXC,
     (("FmtException[2]", "FmtException[3]"),
      ("read: 59i64 },\n", "read: 59i64 },\n    FmtException{ hour: true,  written: 23i64, read: 23i64 },\n"))),
    ("a row names a number no text has", EXC, (("written: 24i64", "written: 25i64"),)),
    ("a leap second is listed as read 58", EXC, (("read: 59i64", "read: 58i64"),)),
    ("the values have lost an offset", "tests/fixtures/fmt/fmt_corpus.npk",
     (("int64[145]", "int64[144]"), ("63900i64,\n    64800i64\n", "63900i64\n"))),
)
SHARED = (
    ("the names of March and May change places", FMT,
     (('(3i64)  { pass "March"; }', '(3i64)  { pass "May"; }'),
      ('(5i64)  { pass "May"; }', '(5i64)  { pass "March"; }'))),
)


def run(tree, tc, out, tests):
    for t in tests:
        base = os.path.join(out, os.path.basename(t))
        r = subprocess.run([os.path.join(tc, "npkc"), t + ".npk", "-o", base + ".ll"],
                           cwd=tree, capture_output=True, text=True)
        if r.returncode:
            return "no mutant: " + (r.stdout + r.stderr).splitlines()[0][:160]
        subprocess.run(["llc", "-O0", "-filetype=obj", "-relocation-model=static",
                        base + ".ll", "-o", base + ".o"], check=True)
        subprocess.run(["ld.lld", "-static", base + ".o", os.path.join(tc, "npkrt.o"),
                        "-o", base], check=True)
        r = subprocess.run([base], capture_output=True, timeout=60)
        name = os.path.basename(t)
        if r.returncode:
            return "caught: %s exit %d" % (name, r.returncode)
        want = None
        if os.path.exists(os.path.join(tree, t + ".txt")):
            want = open(os.path.join(tree, t + ".txt"), "rb").read()
        for line in open(os.path.join(tree, t + ".npk")):
            if line.startswith("// sweep-count: "):
                want = b"swept " + line.split()[2].encode() + b"\n"
        if want is not None and want != r.stdout:
            return "caught: %s differs" % name
    return "passed"


def main(tree, tc):
    def one(row):
        label, rel, edits = row
        with tempfile.TemporaryDirectory() as tmp:
            for d in ("src", "tests"):
                shutil.copytree(os.path.join(tree, d), os.path.join(tmp, d))
            os.mkdir(os.path.join(tmp, "out"))
            text = open(os.path.join(tmp, rel)).read()
            cuts = []                               # each place, in the file as it was
            for a, b in edits:
                assert text.count(a) == 1, (label, text.count(a), a)
                cuts.append((text.index(a), a, b))
            for at, a, b in sorted(cuts, reverse=True):
                text = text[:at] + b + text[at + len(a):]
            with open(os.path.join(tmp, rel), "w") as fh:
                fh.write(text)
            gate = run(tmp, tc, os.path.join(tmp, "out"), GATE)
            if row in SHARED:
                return label, gate, run(tmp, tc, os.path.join(tmp, "out"), GOLDENS)
            return label, gate, None

    bad = 0
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        rows = [("the tree as it is", FMT, ())] + list(HALVES + LISTS + SHARED)
        for i, (label, gate, goldens) in enumerate(pool.map(one, rows)):
            good = gate.startswith("caught")
            if i == 0:
                good = gate == "passed"
            if goldens is not None:
                good = gate == "passed" and goldens.startswith("caught")
            bad += not good
            print("%s %-48s %s%s" % ("ok  " if good else "BAD ", label, gate,
                                     "" if goldens is None else "; the goldens: " + goldens), flush=True)
    print("%d as expected, %d not" % (len(rows) - bad, bad))
    return 1 if bad else 0


sys.exit(main(os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])))
