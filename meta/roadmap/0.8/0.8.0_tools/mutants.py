#!/usr/bin/env python3
"""0.8.0 -- what the fuzz sweep alone sees of every small change to the parsers.

    python3 -I -B mutants.py TREE TOOLCHAIN [JOBS]      # opt, llc and ld.lld on PATH

0.4.2's tool and its changes, each one token of the parsers in `src/fmt/fmt.npk` made alone, with
one test for the seven there: `tests/unit/sweep/every_fuzzed_text`, at -O2. That tool's run says that the
tests together catch them. This one says what a million random texts catch, and how: by something
owed and not given (an exit of 40 to 52), by a trap or a run that never ends, or only because
another number of texts was read (19).
"""
import concurrent.futures
import os
import re
import shutil
import subprocess
import sys
import tempfile

TESTS = ("tests/unit/sweep/every_fuzzed_text",)
SWAP = {"<": "<=", "<=": "<", ">": ">=", ">=": ">", "==": "!=", "!=": "==", "&&": "||",
        "||": "&&", "+": "-", "-": "+", "true": "false", "false": "true"}
TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|//[^\n]*|->\??|=>!?|\?\?|\?\||<-|'
                   r"(?<![A-Za-z0-9_.])[0-9]+(?=(?:i64|u8|i32)\b)|"
                   r"(?<= )(?:<=|>=|==|!=|&&|\|\||<|>|\+|-)(?= )|"
                   r"\btrue\b|\bfalse\b|!(?=\()|"
                   r"(?m:^ *(?:relay|drop) [a-z_]+\([^;{}]*\);\n)")


def regions(text):
    a = text.index("func:only_digits")
    b = text.index("pub func:layout_free")
    c = text.index("// THE PARSER (cycle 0.4.2")
    return ((a, b), (c, len(text)))


def mutants(text):
    for a, b in regions(text):
        for m in TOKEN.finditer(text, a, b):
            t = m.group()
            if t.isdigit():
                new = str(int(t) + 1)
            elif t in SWAP:
                new = SWAP[t]
            elif t == "!":
                new = ""
            elif t.lstrip()[:6] in ("relay ", "drop n"):
                new = "\n"
            else:
                continue
            line = text.count("\n", 0, m.start() + len(t) - len(t.lstrip())) + 1
            yield line, t.strip(), new.strip(), text[:m.start()] + new + text[m.end():]


def verdict(tree, tc, out):
    for t in TESTS:
        base = os.path.join(out, os.path.basename(t))
        r = subprocess.run([os.path.join(tc, "npkc"), t + ".npk", "-o", base + ".ll"],
                           cwd=tree, capture_output=True, text=True)
        if r.returncode:
            return "no mutant: " + (r.stdout + r.stderr).splitlines()[0][:80]
        subprocess.run(["opt", "-O2", "-S", base + ".ll", "-o", base + ".ll"], check=True)
        subprocess.run(["llc", "-O2", "-filetype=obj", "-relocation-model=static",
                        base + ".ll", "-o", base + ".o"], check=True)
        subprocess.run(["ld.lld", "-static", base + ".o", os.path.join(tc, "npkrt.o"),
                        "-o", base], check=True)
        try:
            r = subprocess.run([base], capture_output=True, timeout=60)
        except subprocess.TimeoutExpired:
            return "caught: %s never ends" % os.path.basename(t)
        if r.returncode:
            return "caught: %s exit %d" % (os.path.basename(t), r.returncode)
        txt = os.path.join(tree, t + ".txt")
        if os.path.exists(txt) and open(txt, "rb").read() != r.stdout:
            return "caught: %s differs" % os.path.basename(t)
    return "SURVIVED"


def main(tree, tc, jobs):
    with tempfile.TemporaryDirectory() as tmp:
        spare = []
        for j in range(jobs):
            work = os.path.join(tmp, str(j))
            os.makedirs(os.path.join(work, "out"))
            for d in ("src", "tests"):
                shutil.copytree(os.path.join(tree, d), os.path.join(work, d))
            spare.append(work)
        text = open(os.path.join(tree, "src/fmt/fmt.npk")).read()

        def one(row):
            work = spare.pop()
            try:
                with open(os.path.join(work, "src/fmt/fmt.npk"), "w") as fh:
                    fh.write(row[3])
                return row, verdict(work, tc, os.path.join(work, "out"))
            finally:
                spare.append(work)

        _row, first = one((0, "", "", text))
        print("the tree as it is: %s" % first, flush=True)
        if first != "SURVIVED":
            return 1
        counts, how = {"caught": 0, "no mutant": 0, "SURVIVED": 0}, {}
        with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
            for row, v in pool.map(one, mutants(text)):
                counts[v.split(":")[0]] += 1
                how[v.split(" ", 2)[-1]] = how.get(v.split(" ", 2)[-1], 0) + 1
                if v == "SURVIVED":
                    print("%d: `%s` made `%s`: %s" % (
                        row[0], row[1], row[2], text.split("\n")[row[0] - 1].strip()), flush=True)
        print("%(caught)d caught, %(SURVIVED)d survived, %(no mutant)d refused by npkc" % counts)
        for v, n in sorted(how.items(), key=lambda r: -r[1]):
            print("%6d  %s" % (n, v))
    return 0


sys.exit(main(os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]),
              int(sys.argv[3]) if len(sys.argv) > 3 else 4))
