#!/usr/bin/env python3
"""0.8.3 -- `contracts.py TREE SCRATCH`: every contract comment of `src/` made a live clause, one
at a time, in a scratch copy of its module, and put to the pinned compiler (`$NPKC`).

0.2.4b's tool (`VERIFICATION.md` P-1b: a comment-form obligation is checked by uncommenting it), with
every module of `src/`, an `invariant` put at the loop that follows it, and the modules side by side.
A contract comment is a `//` comment whose text begins with a backtick and `ensures`, `requires`,
`prove` or `invariant`, and runs to the closing backtick. An `ensures` or a `requires` goes before the
body's `{` of the next function; a `prove` stands where it is. Prints one line a clause and a summary.
"""
import concurrent.futures, glob, os, re, shutil, subprocess, sys

NPKC = os.environ["NPKC"]
tree = os.path.realpath(sys.argv[1])
MODULES = sorted(os.path.relpath(p, tree) for p in glob.glob(os.path.join(tree, "src", "*", "*.npk")))
OPEN = re.compile(r"^(\s*)//\s?`((?:ensures|requires|prove|invariant)\b.*)$")
FUNC = re.compile(r"^(?:pub\s+)?func:([A-Za-z_][A-Za-z0-9_]*)")
scratch = os.path.realpath(sys.argv[2])


def clauses(lines):
    """[(first, last, text)] -- 0-based line span of each contract comment."""
    out, i = [], 0
    while i < len(lines):
        m = OPEN.match(lines[i])
        if not m:
            i += 1
            continue
        text, j = m.group(2), i
        while "`" not in text and j + 1 < len(lines):
            j += 1
            text += " " + re.sub(r"^\s*//\s*", "", lines[j])
        out.append((i, j, text[:text.index("`")] if "`" in text else text))
        i = j + 1
    return out


def body_of(lines, i):
    """The function whose body holds line i, as (name, open_line), or None."""
    depth, name = 0, None
    for k in range(i, -1, -1):
        depth += lines[k].count("}") - lines[k].count("{")
        if depth < 0:
            m = FUNC.match(lines[k].lstrip())
            if m:
                return m.group(1)
            return "<body>"
    return None


def compile_one(rel, new_lines, n):
    work = os.path.join(scratch, "c%03d" % n)
    if os.path.exists(work):
        shutil.rmtree(work)
    shutil.copytree(os.path.join(tree, "src"), os.path.join(work, "src"))
    shutil.copy(os.path.join(tree, "nitpick.toml"), work)   # the manifest too (the compiler's D-236)
    with open(os.path.join(work, rel), "w", encoding="utf-8") as fh:
        fh.write("\n".join(new_lines))
    d = os.path.dirname(os.path.join(work, rel))
    r = subprocess.run([NPKC, os.path.basename(rel), "-o", "/dev/null"], cwd=d,
                       capture_output=True, text=True)
    shutil.rmtree(work, ignore_errors=True)
    codes = re.findall(r"^(NITPICK-[A-Z]+-\d+) ", r.stdout + r.stderr, re.M)
    return "compiles" if r.returncode == 0 and not codes else " ".join(sorted(set(codes))) or "exit %d" % r.returncode


jobs = []
for rel in MODULES:
    lines = open(os.path.join(tree, rel), encoding="utf-8").read().split("\n")
    for first, last, text in clauses(lines):
        kind = text.split("(")[0].split()[0]
        new = list(lines)
        if kind == "prove":
            fn = body_of(lines, first)
            pad = lines[first][:len(lines[first]) - len(lines[first].lstrip())]
            new = lines[:first] + [pad + text] + lines[last + 1:]
        else:
            want = re.compile(r"^\s*while\b") if kind == "invariant" else FUNC
            j = next(k for k in range(last + 1, len(lines)) if want.match(lines[k]))
            k = j
            while "{" not in lines[k]:
                k += 1
            at = lines[k].index("{")
            new[k] = lines[k][:at] + text + " " + lines[k][at:]
            fn = body_of(lines, j) if kind == "invariant" else FUNC.match(lines[j]).group(1)
        jobs.append((rel, first + 1, fn, kind, new))
with concurrent.futures.ThreadPoolExecutor(4) as pool:
    said = list(pool.map(lambda x: compile_one(x[1][0], x[1][4], x[0]), enumerate(jobs)))
for (rel, line, fn, kind, _), verdict in zip(jobs, said):
    print("%s:%d %-22s %-9s %s" % (rel, line, fn, kind, verdict))
live = sum(1 for v in said if v == "compiles")
print("contracts: %d comment(s), %d compile as live clauses, %d do not" % (len(jobs), live, len(jobs) - live))
