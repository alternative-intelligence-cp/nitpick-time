#!/usr/bin/env python3
"""0.7.0 -- every small change that can be made to the calendar arithmetic, made alone.

    python3 -I -B mutants.py TREE TOOLCHAIN [JOBS [ONLY]]      # llc and ld.lld on PATH

0.4.2's tool, on what cycle 0.7 added: `src/span/span.npk` from `Period` to its end,
`src/zone/zone.npk` from `ZoneChoice` to its end, and the span's writer and reader in
`src/fmt/fmt.npk`. The changes are not chosen: each is one token, comments and texts left
alone. A number becomes one more; `<` and `<=`, `>` and `>=`, `==` and `!=`, `&&` and `||`,
`+` and `-`, and `true` and `false` become each other; a `!(` loses its `!`; and a `relay f(...);`
or `drop f(...);` on a line of its own is taken out. ONLY keeps the changes of a token that
has that text in it.

A mutant is CAUGHT when one of the eight tests exits other than 0, at -O0, and NO MUTANT when
`npkc` refuses it. What survives is printed, for somebody to read: `0.7.0.md` says of each
why nothing can tell it apart.
"""
import concurrent.futures
import os
import re
import shutil
import subprocess
import sys
import tempfile

FILES = ("src/span/span.npk", "src/zone/zone.npk", "src/fmt/fmt.npk")
TESTS = ("tests/unit/period_examples", "tests/unit/rounding", "tests/unit/period_text",
         "tests/unit/sweep/every_span_reads_back", "tests/unit/sweep/every_month_step",
         "tests/unit/sweep/every_distance", "tests/unit/sweep/every_zone_step",
         "tests/unit/sweep/every_zone_rounding")
SWAP = {"<": "<=", "<=": "<", ">": ">=", ">=": ">", "==": "!=", "!=": "==", "&&": "||",
        "||": "&&", "+": "-", "-": "+", "true": "false", "false": "true"}
TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|//[^\n]*|->\??|=>!?|\?\?|\?\||<-|'
                   r"(?<![A-Za-z0-9_.])[0-9]+(?=(?:i64|i32|u8|u16)\b)|"
                   r"(?<= )(?:<=|>=|==|!=|&&|\|\||<|>|\+|-)(?= )|"
                   r"\btrue\b|\bfalse\b|!(?=\()|"
                   r"(?m:^ *(?:relay|drop) [a-z_]+\([^;{}]*\);\n)")


def regions(name, text):
    if name == FILES[0]:
        return [(text.index("fixed int64:INT32_LEAST"), len(text))]
    if name == FILES[1]:
        return [(text.index("pub func:zoned_by"), len(text))]
    a, b = text.index("func:put_part_of_span"), text.index("fixed int64:SPAN_NUMBER_MOST")
    return [(a, text.index("// =====", a)), (b, text.index("// -----", b))]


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


def verdict(tree, tc, out):
    for t in TESTS:
        base = os.path.join(out, os.path.basename(t))
        r = subprocess.run([os.path.join(tc, "npkc"), t + ".npk", "-o", base + ".ll"],
                           cwd=tree, capture_output=True, text=True)
        if r.returncode:
            return "no mutant: " + (r.stdout + r.stderr).splitlines()[0][:80]
        subprocess.run(["llc", "-O0", "-filetype=obj", "-relocation-model=static",
                        base + ".ll", "-o", base + ".o"], check=True)
        subprocess.run(["ld.lld", "-static", base + ".o", os.path.join(tc, "npkrt.o"),
                        "-o", base], check=True)
        try:
            r = subprocess.run([base], capture_output=True, timeout=60)
        except subprocess.TimeoutExpired:
            return "caught: %s never ends" % os.path.basename(t)
        if r.returncode:
            return "caught: %s exit %d" % (os.path.basename(t), r.returncode)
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
                got = verdict(work, tc, os.path.join(work, "out"))
                with open(os.path.join(work, row[0]), "w") as fh:
                    fh.write(texts[row[0]])
                return row, got
            finally:
                spare.append(work)

        _row, first = one((FILES[0], 0, "", "", texts[FILES[0]]))
        print("the tree as it is: %s" % first, flush=True)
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
