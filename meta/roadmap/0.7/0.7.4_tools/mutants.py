#!/usr/bin/env python3
"""0.7.4 -- every small change that can be made to what the first two programs had added, made alone.

    python3 -I -B mutants.py TREE TOOLCHAIN [JOBS [ONLY]]      # llc and ld.lld on PATH

0.7.0's tool, on the functions `PLACES` names, each whole, and on the lines of `src/fmt/fmt.npk` that
name one of the five new parts. The changes are not chosen: each is one token, comments and texts left
alone. A number becomes one more; `<` and `<=`, `>` and `>=`, `==` and `!=`, `&&` and `||`, `+` and `-`,
and `true` and `false` become each other; a `!(` loses its `!`; and a `relay f(...);` or `drop f(...);`
on a line of its own is taken out. ONLY keeps the changes of a token that has that text in it.

A mutant is CAUGHT when one of its file's tests exits other than 0, or prints other than its golden, at
-O0 and for a sweep at -O2, and NO MUTANT when `npkc` refuses it. What survives is printed, for somebody
to read: `0.7.4.md` says of each why nothing can tell it apart.
"""
import concurrent.futures
import os
import re
import shutil
import subprocess
import sys
import tempfile

FILES = ("src/span/span.npk", "src/zone/zone.npk", "src/fmt/fmt.npk")
PLACES = {
    FILES[0]: ("period_years", "period_months", "period_days", "period_from_duration", "period_times",
               "times_within", "civil_until", "timestamp_until"),
    FILES[1]: ("lands_past", "is_after", "zone_steps", "zoned_until", "most_steps"),
    FILES[2]: ("layout_validate", "month_name", "weekday_name", "parsed_timestamp", "read_half",
               "read_bare", "period_parse_iso"),
}
PARTS = re.compile(r"^ *\(FmtPart\.(?:Month|Day|Hour24|Hour12|AmPmSmall)\)[^\n]*(?:\n {12,}[^\n]*)*", re.M)
TESTS = {
    FILES[0]: ("tests/unit/period_series", "tests/unit/period_examples", "tests/unit/zoned_distance",
               "tests/unit/sweep/every_distance"),
    FILES[1]: ("tests/unit/zoned_distance", "tests/unit/sweep/every_zone_distance"),
    FILES[2]: ("tests/unit/parsed_moment", "tests/unit/period_text", "tests/unit/layout_two_ways",
               "tests/unit/layout_enough", "tests/unit/parse_refused", "tests/golden/formats_layout",
               "tests/golden/parse_layout", "tests/golden/parse_damaged",
               "tests/unit/sweep/every_sampled_layout"),
}
SWAP = {"<": "<=", "<=": "<", ">": ">=", ">=": ">", "==": "!=", "!=": "==", "&&": "||",
        "||": "&&", "+": "-", "-": "+", "true": "false", "false": "true"}
TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|//[^\n]*|->\??|=>!?|\?\?|\?\||<-|'
                   r"(?<![A-Za-z0-9_.])[0-9]+(?=(?:i64|i32|u8|u16)\b)|"
                   r"(?<= )(?:<=|>=|==|!=|&&|\|\||<|>|\+|-)(?= )|"
                   r"\btrue\b|\bfalse\b|!(?=\()|"
                   r"(?m:^ *(?:relay|drop) [a-z_]+\([^;{}]*\);\n)")


def regions(name, text):
    got = []
    for f in PLACES[name]:
        a = re.search(r"^(?:pub )?func:%s = " % f, text, re.M).start()
        got.append((a, text.index("\n};", a)))
    if name == FILES[2]:
        got += [m.span() for m in PARTS.finditer(text) if not any(a <= m.start() < b for a, b in got)]
    return got


def mutants(name, text):
    for a, b in regions(name, text):
        for m in TOKEN.finditer(text, a, b):
            t = m.group()
            if t.isdigit():
                new = str(int(t) + 1)
            elif t in SWAP:
                new = SWAP[t]
            elif t == "!":
                new = ""
            elif t.lstrip().split(" ")[0] in ("relay", "drop"):
                new = "\n"
            else:
                continue
            line = text.count("\n", 0, m.start() + len(t) - len(t.lstrip())) + 1
            yield name, line, t.strip(), new.strip(), text[:m.start()] + new + text[m.end():]


def verdict(tree, tc, out, name):
    for t in TESTS[name]:
        base = os.path.join(out, os.path.basename(t))
        r = subprocess.run([os.path.join(tc, "npkc"), t + ".npk", "-o", base + ".ll"],
                           cwd=tree, capture_output=True, text=True)
        if r.returncode:
            return "no mutant: " + (r.stdout + r.stderr).splitlines()[0][:80]
        o = "-O0"
        if "/sweep/" in t:
            o = "-O2"
            subprocess.run(["opt", "-O2", "-S", base + ".ll", "-o", base + ".ll"], check=True)
        subprocess.run(["llc", o, "-filetype=obj", "-relocation-model=static",
                        base + ".ll", "-o", base + ".o"], check=True)
        subprocess.run(["ld.lld", "-static", base + ".o", os.path.join(tc, "npkrt.o"),
                        "-o", base], check=True)
        try:
            r = subprocess.run([base], capture_output=True, timeout=120)
        except subprocess.TimeoutExpired:
            return "caught: %s never ends" % os.path.basename(t)
        if r.returncode:
            return "caught: %s exit %d" % (os.path.basename(t), r.returncode)
        if "/golden/" in t:
            with open(os.path.join(tree, t + ".txt"), "rb") as fh:
                if fh.read() != r.stdout:
                    return "caught: %s prints something else" % os.path.basename(t)
    return "SURVIVED"


def main(tree, tc, jobs, only):
    with tempfile.TemporaryDirectory() as tmp:
        spare = []
        for j in range(jobs):
            work = os.path.join(tmp, str(j))
            os.makedirs(os.path.join(work, "out"))
            for d in ("src", "tests"):
                shutil.copytree(os.path.join(tree, d), os.path.join(work, d))
            spare.append(work)
        texts = {n: open(os.path.join(tree, n)).read() for n in FILES}

        def one(row):
            work = spare.pop()
            try:
                with open(os.path.join(work, row[0]), "w") as fh:
                    fh.write(row[4])
                got = verdict(work, tc, os.path.join(work, "out"), row[0])
                with open(os.path.join(work, row[0]), "w") as fh:
                    fh.write(texts[row[0]])
                return row, got
            finally:
                spare.append(work)

        for n in FILES:
            _row, first = one((n, 0, "", "", texts[n]))
            print("the tree as it is, %s: %s" % (n, first), flush=True)
            if first != "SURVIVED":
                return 1
        counts = {"caught": 0, "no mutant": 0, "SURVIVED": 0}
        every = [m for n in FILES for m in mutants(n, texts[n]) if only in m[2]]
        with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
            for (name, line, was, new, _), v in pool.map(one, every):
                counts[v.split(":")[0]] += 1
                if v == "SURVIVED":
                    print("%s:%d: `%s` made `%s`: %s" % (
                        name, line, was, new, texts[name].split("\n")[line - 1].strip()), flush=True)
        print("%(caught)d caught, %(SURVIVED)d survived, %(no mutant)d refused by npkc" % counts)
    return 0


sys.exit(main(os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]),
              int(sys.argv[3]) if len(sys.argv) > 3 else 4,
              sys.argv[4] if len(sys.argv) > 4 else ""))
