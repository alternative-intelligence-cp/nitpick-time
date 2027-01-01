#!/usr/bin/env python3
"""0.4.2 -- every small change that can be made to the parser, made alone.

    python3 -I -B mutants.py TREE TOOLCHAIN [JOBS]      # llc and ld.lld on PATH

The changes are not chosen: each is one token of `src/fmt/fmt.npk`, from
`only_digits` to `layout_validate`'s end and from the parser's heading to the end
of the file, comments and texts left alone. A number becomes one more; `<` and
`<=`, `>` and `>=`, `==` and `!=`, `&&` and `||`, `+` and `-`, and `true` and
`false` become each other; a `!(` loses its `!`; and a statement `relay f(...);`
or `drop note(...);` that stands on a line of its own is taken out.

A mutant is CAUGHT when one of the seven tests exits other than 0 or prints other
than its golden, at -O0, and NO MUTANT when `npkc` refuses it. What survives is
printed, for somebody to read: `0.4.2.md` says of each why no text can tell it
apart.
"""
import concurrent.futures
import os
import re
import shutil
import subprocess
import sys
import tempfile

TESTS = ("tests/golden/parse_named", "tests/golden/parse_layout", "tests/unit/parse_refused",
         "tests/unit/layout_enough", "tests/unit/layout_two_ways", "tests/unit/layout_build",
         "tests/golden/parse_damaged")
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
        counts = {"caught": 0, "no mutant": 0, "SURVIVED": 0}
        with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
            for row, v in pool.map(one, mutants(text)):
                counts[v.split(":")[0]] += 1
                if v == "SURVIVED":
                    print("%d: `%s` made `%s`: %s" % (
                        row[0], row[1], row[2], text.split("\n")[row[0] - 1].strip()), flush=True)
        print("%(caught)d caught, %(SURVIVED)d survived, %(no mutant)d refused by npkc" % counts)
    return 0


sys.exit(main(os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]),
              int(sys.argv[3]) if len(sys.argv) > 3 else 4))
