#!/usr/bin/env python3
"""0.8.4 -- is every refusal asked WHICH error it is?

    python3 -I -B identity.py TREE TOOLCHAIN [JOBS [FILE:LINE,... | FILE:LINE-]]     # llc and ld.lld on PATH

Makes each `fail ETimeValue`, `fail ETimeParse` and `fail ETimeZone` of `src/` a `fail HeapOom`, alone, in a copy,
and runs the units and goldens that call the library, at -O0, until one of them fails. A site that survives
refuses what it should, and no test says with which error. `src/host/host.npk`'s five are left out: each
is a reading no kernel that keeps its word gives, and is held by reading (TM-249).
"""
import concurrent.futures
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile

TREE, TOOLS = os.path.realpath(sys.argv[1]), os.path.realpath(sys.argv[2])
JOBS = int(sys.argv[3]) if len(sys.argv) > 3 else 4
ONLY = sys.argv[4] if len(sys.argv) > 4 else ":0-"        # these places, or from this one on
FIRST = {"src/fmt": ("parse_refused", "layout_build", "format_refused", "parsed_moment", "parse_named", "parse_layout", "parse_damaged",
                     "formats_named", "formats_layout", "format_zoned", "layout_enough"),
         "src/span": ("period_examples", "period_series", "timestamp_add_edges", "timestamp_since_edges",
                      "timestamp_construct", "instant_ops", "instant_since_edges", "civil_to_utc_edges", "period_text", "rounding"),
         "src/zone": ("zone_lookup", "zoned_time", "zoned_distance", "format_zoned", "period_examples", "rounding"),
         "src/cal": ("civil_construct", "leap_rule", "days_to_date_refused", "ordinal_to_date_refused", "iso_week_to_date_refused",
                     "every_fuzzed_text")}


def tests():
    out = {}
    for pat in ("tests/unit/*.npk", "tests/golden/*.npk", "tests/unit/sweep/every_fuzzed_text.npk"):
        for path in sorted(glob.glob(os.path.join(TREE, pat))):
            head = open(path, encoding="utf-8").read(4000)
            if re.search(r"^// expect-exit: 0$", head, re.M) and "// env:" not in head:
                out[os.path.basename(path)[:-4]] = os.path.relpath(path, TREE)
    return out


def verdict(root, rel, work):
    base = os.path.join(work, "p")
    for argv in (([TOOLS + "/npkc", rel, "-o", base + ".ll"]),
                 (["llc", "-O0", "-filetype=obj", "-relocation-model=static", base + ".ll", "-o", base + ".o"]),
                 (["ld.lld", "-static", base + ".o", TOOLS + "/npkrt.o", "-o", base])):
        if subprocess.run(argv, cwd=root, capture_output=True).returncode:
            return "BUILD"
    p = subprocess.run([base], cwd=root, capture_output=True, timeout=120)
    golden = os.path.join(root, rel[:-4] + ".txt")
    if p.returncode == 0 and rel.startswith("tests/golden/") and p.stdout != open(golden, "rb").read():
        return "bytes"
    return p.returncode


def one(job):
    rel, text, at, name, all_tests = job
    line = text.count("\n", 0, at) + 1
    with tempfile.TemporaryDirectory() as work:
        root = os.path.join(work, "t")
        for d in ("src", "tests"):
            shutil.copytree(os.path.join(TREE, d), os.path.join(root, d))
        shutil.copy(os.path.join(TREE, "nitpick.toml"), root)
        with open(os.path.join(root, rel), "w", encoding="utf-8") as fh:
            fh.write(text[:at] + "fail HeapOom" + text[at + len(name):])
        first = [t for t in FIRST.get(os.path.dirname(rel), ()) if t in all_tests]
        for t in first + [t for t in all_tests if t not in first]:
            v = verdict(root, all_tests[t], work)
            if v != 0:
                return "%s:%d %-16s %s, %s" % (rel, line, name[5:], t, v)
    return "%s:%d %-16s SURVIVED" % (rel, line, name[5:])


def main():
    all_tests, jobs = tests(), []
    for path in sorted(glob.glob(os.path.join(TREE, "src", "*", "*.npk"))):
        if os.sep + "host" + os.sep in path:
            continue
        text = open(path, encoding="utf-8").read()
        for m in re.finditer(r"\bfail (?:ETimeValue|ETimeParse|ETimeZone)\b", text):
            if "//" not in text[text.rfind("\n", 0, m.start()):m.start()]:
                jobs.append((os.path.relpath(path, TREE), text, m.start(), m.group(), all_tests))
    def wanted(job):
        line = job[1].count("\n", 0, job[2]) + 1
        if ONLY.endswith("-"):
            name, first = ONLY[:-1].split(":")
            return (job[0], line) >= (name, int(first))
        return "%s:%d" % (job[0], line) in ONLY.split(",")
    jobs = [j for j in jobs if wanted(j)]
    lost = 0
    with concurrent.futures.ThreadPoolExecutor(JOBS) as pool:
        for said in pool.map(one, jobs):
            print(said, flush=True)
            lost += said.endswith("SURVIVED")
    print("%d refusals, %d of them with an error no test asks for" % (len(jobs), lost))


main()
