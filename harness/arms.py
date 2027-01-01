"""`check_failsafe_arms` -- the S-6 generator, and the compiler as its oracle.

WHAT S-6 ASKS FOR. The exact arm set a consuming program owes, per import, is
GENERATED into the documentation and checked by a test that builds a program
importing each public module and asserts its `failsafe` compiles with exactly
the documented arms AND NO MORE. An out-of-date arm list is the kind of document
that goes stale silently, so it is derived, not written.

THE THREE CONSTRAINTS TM-107 MEASURED, EACH OF WHICH THE OBVIOUS IMPLEMENTATION
GETS WRONG -- and each of which has a specimen in this tree, so none of them is
taken on trust (and a fourth since cycle 0.2.0, `SAFETY.md` S-6b's, below):

  1. IT COUNTS `fail`, `?!` AND `!!!` SITES, NEVER `error:` DECLARATIONS.
     `tests/probe/support/probe11_silent_lib.npk` declares `pub
     error:EProbeSilent` and never raises it. Measured at pin `0dfddac`: a
     program importing it owed FOUR identities -- the floor as it was then --
     and `EProbeSilent` was NOT among them. At pin `c3bdae2` it owes SIX, the
     floor of six (cycle 0.1.0b), and `EProbeSilent` is still not among them.
     An implementation that counted declarations would publish one too many
     and be wrong in the direction no build can catch (constraint 3).

  2. IT INCLUDES THE SYSTEM ARMS THE IMPORTED SUBGRAPH'S ARITHMETIC ARMS.
     `probe11_calc_lib.npk` declares no error at all and costs an importing
     program TEN at pin `c3bdae2` (EIGHT at `0dfddac`): the floor of six, plus
     `DivByZero` and `DivOverflow` from its `/` and `%`, `IntOverflow` from
     its `+` and `-`, and `OutOfBounds` from its one index. 10 - 6 = 4, which
     is S-4b's measured "four extra arms" from a module that declares
     nothing. A table that listed only declared identities would be short by
     exactly those four for every row that imports `cal`.

  3. "AND NO MORE" IS THIS HARNESS'S ASSERTION, NEVER THE COMPILER'S. A
     SUPERSET OF THE REQUIRED ARMS COMPILES -- `probe07_negative_div.npk`
     names `(OutOfBounds)`, contains no index expression, and exits 0. So a
     published table that OVERSTATES the bill would never turn a build red,
     and the only thing that can catch it is a set equality asserted here. It
     is asserted in BOTH directions below, which is the whole reason this file
     computes a bill from source instead of reading one out of the compiler
     and reprinting it.

  4. IT NAMES AN IDENTITY BY THE MODULE THAT DECLARES IT, never by the module
     whose `fail` site raises it (cycle 0.2.0, TM-217). The two are one module
     while every module raises only its own; `probe11_relay_lib.npk` raises
     `probe11_arms_lib`'s `EProbeZone`, which it imports, and the compiler
     lists `probe11_arms_lib.EProbeZone`, 7 identities -- where this file,
     until then, added a relay-qualified arm that does not exist, an
     overstatement in constraint 3's direction. Not one of TM-107's three:
     found at cycle 0.2.0's planning, when `span` was about to raise `cal`'s
     `ETimeValue`, and given a specimen of its own all the same.

THE ORACLE, AND WHY IT IS NOT CIRCULAR. `npkc` refuses a root with `main` and no
`failsafe` (`NITPICK-REACH-003`, the compiler's DEF-5, TM-112) and the
diagnostic LISTS THE IDENTITIES OWED. That list is the truth: it is what the
consuming program will actually have to write. This file computes the same set
from SOURCE -- from the `fail` sites and the arithmetic -- and the check is that
the two agree. The source computation is the thing under test and the thing S-6
publishes, because a table a reader can be shown the reason for is worth more
than a number scraped out of a diagnostic; the compiler is what says whether the
reasoning is right.

    computed from source  ==  what NITPICK-REACH-003 lists

A disagreement is a defect in THIS file, never in the compiler, and it is a red
run rather than a quiet drift.
"""

import os
import re

import build as build_mod
import lexical
from build import BuildError
from checks import Result, blank_code, _ERROR_DECL


# The unconditional floor, measured rather than read: a program with `main`, no
# `failsafe`, no import, no arithmetic and no allocation owes exactly these six
# (`tests/probe/probe11d_floor_only.npk`). FOUR until pin `c3bdae2`; cycle
# 0.1.0b added the two the compiler's cycle 1.5 made universal --
# `StackExhausted` (D-305: every emitted function checks its stack) and
# `MachineFault` (D-307: a hardware fault reaches `failsafe`) -- each read out
# of the `NITPICK-REACH-002` lines of all 61 roots in this tree that reach the
# reachability analysis before it was written here (TM-155).
FLOOR = ("Unreachable", "HeapOom", "HeapBadRequest", "WildLeak",
         "StackExhausted", "MachineFault")

# The system arms, and the machinery in a module's TEXT that arms each. S-4b.
DIV_ARMS = ("DivByZero", "DivOverflow")
OVERFLOW_ARM = "IntOverflow"
INDEX_ARM = "OutOfBounds"
MEASURE_ARM = "DecreasesViolated"
LIMIT_ARM = "LimitViolated"

_REACH_003 = re.compile(r"--\s+(\d+)\s+identit(?:y|ies):\s+(.*?)\s+--")
_FAIL_SITE = re.compile(r"\bfail\s+([A-Z][A-Za-z0-9_]*)")
_PROPAGATE = re.compile(r"\?!|!!!")


# `blank_code` -- every comment and every literal blanked -- lives in
# `checks.py` and is imported above: `check_literal_divisors` reads operators
# too, and one definition of "what is code" serves both. (From cycle 0.1.1 it
# was `strip_strings(strip_comments(...))`, two scanners that knew `//` and
# `"` and nothing else; since cycle 0.1.5 both halves are `lexical.py`'s,
# TM-199.)


def code_only(path):
    """A file's text with every comment and every literal blanked, read the
    way the compiler reads it (`lexical.read`, TM-199)."""
    return blank_code(lexical.read(path))


def _arith_arms(text):
    """The system arms a module's own text arms. S-4b, and each exclusion is
    a false positive this tree actually contains."""
    arms = set()
    # `/` and `%`. Both are DivByZero AND DivOverflow: the walk does not know a
    # divisor is a nonzero literal, and the over-approximation is the
    # compiler's deliberate direction (`reach.npk`: "the walk may require an arm
    # the backend's emitted guards never fire, never the reverse").
    if re.search(r"[/%]", text):
        arms.update(DIV_ARMS)
    # `+ - *` on plain integers. `->` is a POINTER, not a subtraction, and
    # `wild T->:items` is the shape this library's own `Vec<T>` takes -- so the
    # minus is matched only where a `>` does not follow it.
    if re.search(r"\+|\*|-(?!>)", text):
        arms.add(OVERFLOW_ARM)
    # An index. `[` also opens an array TYPE (`int64[12]`) and a fixed-array
    # literal, neither of which indexes anything, so the match wants a `[` that
    # follows a name or a `]`.
    if re.search(r"[A-Za-z0-9_\]]\s*\[", text):
        arms.add(INDEX_ARM)
    # A `decreases` clause (cycle 0.1.0b, TM-155). The compiler's D-304 checks a
    # loop's measure in every build and traps `DecreasesViolated` when it fails
    # to shrink, so a module whose text carries one arms it in every consumer.
    # `unbounded` -- the other clause D-304 admits -- checks nothing and arms
    # nothing. Comments and strings are already blanked by `code_only`, so a
    # comment that EXPLAINS a measure does not charge the module for one.
    if re.search(r"\bdecreases\b", text):
        arms.add(MEASURE_ARM)
    # A `limit<` in the code text (cycle 0.1.0c, TM-159). The compiler's D-308
    # checks a limited field after every write to it, in every build, and traps
    # `LimitViolated` -- and since cycle 0.1.0c `Vec<T>`'s `count`/`cap` and
    # `Bytes`' `len` carry the prelude's `ListLen`, so a module that declares
    # one arms it in every consumer. The same holds for a limited parameter or
    # local, which is checked at its write too.
    #
    # AN OVER-APPROXIMATION, AND IN ONE DIRECTION ONLY. The compiler arms the
    # identity "at the writes and nowhere else" (`VERIFICATION_REFERENCE.md`
    # §2.1 at the pin), so a `limit<` on a field this module never writes would
    # make the computed bill OVERSTATE by exactly this arm -- which
    # `check_failsafe_arms` reports in both directions, so it cannot drift in
    # silence. The umbrella row is the calibration on real code: without this
    # rule it is short by exactly `LimitViolated`, because only it reaches
    # `src/core/`'s limited fields.
    if re.search(r"\blimit\s*<", text):
        arms.add(LIMIT_ARM)
    return arms


def compute_bill(tree, module_rel):
    """The arm set a program importing `module_rel` owes, computed from SOURCE.

    Over the module's whole `use` subgraph -- `build.reachable_sources`, the
    walk the build already uses, carrying a seen-set because a `use` cycle is
    legal (D-086). Returns `(arms, evidence)` where `evidence` says which rule
    put each arm in, so the published table can be read rather than believed.
    """
    root = os.path.join(tree, module_rel)
    subgraph = build_mod.reachable_sources(root)
    arms = set(FLOOR)
    evidence = {a: "the unconditional floor (S-4b)" for a in FLOOR}
    fail_sites, propagate_sites = 0, 0

    # WHO DECLARES EACH IDENTITY, over the whole subgraph (cycle 0.2.0). The
    # compiler qualifies an identity by the module that DECLARES it, and this
    # qualified it by the module whose `fail` site raised it -- the same answer
    # while every module raised only its own, and an arm that does not exist
    # the moment `span` raised `cal`'s `ETimeValue` (`probe11_relay_lib.npk` is
    # the specimen). Matched as `check_error_budget` matches a declaration.
    texts, declared = [], {}
    for path in subgraph:
        text = code_only(path)
        mod = os.path.basename(path)[:-4]
        texts.append((path, mod, text))
        for m in _ERROR_DECL.finditer(text):
            declared.setdefault(m.group(2), []).append(mod)

    for path, mod, text in texts:
        for arm in _arith_arms(text):
            if arm not in arms:
                arms.add(arm)
                evidence[arm] = "arithmetic in %s (S-4b)" % mod
        # CONSTRAINT 1: SITES, never declarations. `pub error:X;` on its own
        # arms nothing -- `probe11f_declared_unraised.npk` measured that, and
        # `probe11_silent_lib.npk` is the specimen this check is calibrated on.
        for identity in _FAIL_SITE.findall(text):
            # The site's own module if it declares the name; else the ONE
            # module in the subgraph that does; two or none is a problem this
            # reports, never a guess.
            owners = declared.get(identity, [])
            if mod in owners:
                owner = mod
            elif len(owners) == 1:
                owner = owners[0]
            else:
                raise BuildError(
                    "arms", "%s raises `%s`, which %s in its `use` subgraph -- "
                    "the compiler qualifies an identity by the module that "
                    "declares it, so this bill cannot name it"
                    % (os.path.relpath(path, tree), identity,
                       "no module declares" if not owners else
                       "%d modules declare (%s)" % (len(owners),
                                                    ", ".join(sorted(owners)))))
            qualified = "%s.%s" % (owner, identity)
            if qualified not in arms:
                arms.add(qualified)
                evidence[qualified] = ("a `fail` site in %s (S-4c)" % mod
                                       if owner == mod else
                                       "a `fail` site in %s, declared in %s "
                                       "(S-4c)" % (mod, owner))
            fail_sites += 1
        propagate_sites += len(_PROPAGATE.findall(text))

    return arms, {
        "evidence": evidence,
        "modules": len(subgraph),
        "fail_sites": fail_sites,
        "propagate_sites": propagate_sites,
    }


def measure_bill(bld, tree, module_rel, scratch_dir):
    """The arm set the COMPILER says is owed. `NITPICK-REACH-003`'s own list.

    Generates a program that imports the module, declares `main`, and declares
    NO `failsafe`. `npkc` refuses it and names every identity the absent handler
    would have to carry. The generated program contains no arithmetic of its
    own, so what comes back is the imported subgraph's bill and nothing else.
    """
    os.makedirs(scratch_dir, exist_ok=True)
    stem = "arm_" + os.path.basename(module_rel)[:-4]
    prog = os.path.join(scratch_dir, stem + ".npk")
    target = os.path.relpath(os.path.join(tree, module_rel), scratch_dir)
    with open(prog, "w", encoding="utf-8") as fh:
        fh.write(
            "// GENERATED by harness/arms.py -- not source, not committed.\n"
            "// A program that imports one module and declares NO `failsafe`,\n"
            "// so `NITPICK-REACH-003` lists every identity it would owe.\n"
            "mod:%s;\n"
            'use "%s".*;\n'
            "\n"
            "func:main = int32(cstring[]:_~argv) {\n"
            "    exit 0i32;\n"
            "};\n" % (stem, target.replace(os.sep, "/")))

    st, out = bld.emit_expecting_refusal(
        prog, os.path.join(scratch_dir, stem + ".ll"))
    if st == 0:
        raise BuildError(
            "arms", "%s: npkc exited 0 on a program with `main` and no "
                    "`failsafe`. The oracle this check rests on is "
                    "NITPICK-REACH-003 (TM-112); at a pin without it there is "
                    "no oracle and this check must not report success."
                    % module_rel)
    m = _REACH_003.search(out)
    if not m:
        raise BuildError(
            "arms", "%s: npkc exit %d, and no NITPICK-REACH-003 identity list "
                    "in its output:\n%s" % (module_rel, st, out.rstrip()))
    stated = int(m.group(1))
    listed = [x.strip() for x in m.group(2).split(",") if x.strip()]
    # THE DIAGNOSTIC'S OWN ARITHMETIC, CHECKED. It says "N identities" and then
    # lists them; if those two ever disagree the list is the half we parse and
    # the count is the half a reader believes, so neither is trusted alone.
    if stated != len(listed):
        raise BuildError(
            "arms", "%s: NITPICK-REACH-003 says %d identities and lists %d: %s"
                    % (module_rel, stated, len(listed), ", ".join(listed)))
    return set(listed)


def diff_bill(tree, bld, module_rel, scratch_dir):
    """Computed against measured. Returns `(problems, computed, measured, meta)`."""
    computed, meta = compute_bill(tree, module_rel)
    measured = measure_bill(bld, tree, module_rel, scratch_dir)
    problems = []
    short = sorted(measured - computed)
    over = sorted(computed - measured)
    if short:
        problems.append(
            "%s: the generated table is SHORT by %d arm(s) -- %s. A consumer "
            "written from it would not compile (REACH-002), which is the "
            "direction a build does catch, one cycle later and a long way from "
            "here." % (module_rel, len(short), ", ".join(short)))
    if over:
        problems.append(
            "%s: the generated table OVERSTATES by %d arm(s) -- %s. THIS IS "
            "THE DIRECTION NOTHING ELSE CATCHES (TM-107 constraint 3): a "
            "superset of the required arms compiles and runs, so a consumer "
            "would write arms it can never enter and no build would ever say "
            "so." % (module_rel, len(over), ", ".join(over)))
    return problems, computed, measured, meta


def public_modules(tree):
    """The `src/` modules a consumer can import: every layer's own file, AND
    the umbrella `src/lib.npk`.

    The umbrella was excluded until cycle 0.1.0b, on the argument that its bill
    is the union of everything it re-exports and becomes a row of its own
    "once there is anything to re-export". There has been since cycle 0.0.4,
    and it is the import a consumer actually writes -- so it is a row (TM-155).
    It is also the row that CALIBRATES `MEASURE_ARM` on real code: the layer
    files carry no loop, `src/core/bytes.npk` does, and only the umbrella
    reaches it, so without the `decreases` rule this row is short by exactly
    `DecreasesViolated`.
    """
    out = []
    base = os.path.join(tree, "src")
    if not os.path.isdir(base):
        return out
    if os.path.isfile(os.path.join(base, "lib.npk")):
        out.append("src/lib.npk")
    for d in sorted(os.listdir(base)):
        sub = os.path.join(base, d)
        if not os.path.isdir(sub):
            continue
        for n in sorted(os.listdir(sub)):
            if n.endswith(".npk") and n[:-4] == d:
                out.append("src/%s/%s" % (d, n))
    return out


# The module that holds nothing, and so has no row in the table a consumer reads.
NOTHING_IN_IT = ("src/core/core.npk",)
ARMS_PAGE = "docs/failsafe.md"


def published(bills):
    """S-6's table as `docs/failsafe.md` has it, from `{module: arms}`: what each import asks a
    program's `failsafe` to name. The library's own identities first, in the order `SAFETY.md`
    S-1 gives the three, and then the language's.

    WHAT EVERY PROGRAM NAMES IS IN ONE ROW OF ITS OWN and not in each, so that a reader sees
    what an import adds."""
    own = ("ETimeValue", "ETimeParse", "ETimeZone")
    lines = ["| You import | This library's | The language's, beside the six | In all |",
             "|---|---|---|---|",
             "| nothing | | | %d: %s |" % (len(FLOOR), ", ".join("`%s`" % a for a in sorted(FLOOR)))]
    for rel in sorted(bills, key=lambda r: (r != "src/lib.npk", len(bills[r]), r)):
        if rel in NOTHING_IN_IT:
            continue
        names = {a.split(".")[-1] for a in bills[rel]}
        mine = [a for a in own if a in names]
        rest = sorted(names - set(mine) - set(FLOOR))
        lines.append("| `%s` | %s | %s | %d |" % (rel, ", ".join("`%s`" % a for a in mine),
                                                   ", ".join("`%s`" % a for a in rest), len(names)))
    return "\n".join(lines)


def _page_problems(tree, bills):
    """The table on the page against the one the compiler's own lists make (TM-321). No page, no
    table to hold: a scratch tree has none."""
    path = os.path.join(tree, ARMS_PAGE)
    if not os.path.isfile(path):
        return []
    table = published(bills)
    if table + "\n" in lexical.read(path):
        return []
    return ["%s does not have the table of what each import asks a `failsafe` to name as it is "
            "now. It is:\n%s" % (ARMS_PAGE, table)]


def check_failsafe_arms(tree, bld=None, scratch_dir=None, **_):
    """S-6: the per-import arm table, generated and diffed against the compiler.

    ONE ROW PER PUBLIC MODULE, THE UMBRELLA INCLUDED. This docstring said "zero
    rows today" from cycle 0.0.3, when `src/` held six placeholder modules and
    nothing was re-exported. `cal` has had a body and a `fail` site since
    cycle 0.1.0, and the umbrella has re-exported names since 0.0.4, so at
    cycle 0.1.0b there are seven rows (`SAFETY.md` S-4 publishes them). The
    check reports its denominator and is CALIBRATED against four modules --
    three whose bills were measured at cycle 0.0.0, and since cycle 0.2.0 one
    that raises an identity it imports -- see `selfcheck.py` §C, which is
    where it is shown able to fail.
    """
    modules = public_modules(tree)
    if bld is None:
        return Result("check_failsafe_arms",
                      "%d public module(s) in src/; not run (no toolchain)"
                      % len(modules),
                      ["check_failsafe_arms needs `npkc` and did not get it. "
                       "A check that could not run is a failure, not a skip."])
    scratch_dir = scratch_dir or os.path.join(tree, "build", "arms")
    problems, rows, bills = [], [], {}
    for rel in modules:
        try:
            probs, computed, measured, meta = diff_bill(
                tree, bld, rel, scratch_dir)
        except BuildError as err:
            problems.append("%s: %s" % (rel, err.detail))
            continue
        problems.extend(probs)
        bills[rel] = measured
        rows.append("%s owes %d arm(s) over %d module(s): %s"
                    % (rel, len(measured), meta["modules"],
                       ", ".join(sorted(measured))))
    if len(bills) == len(modules):
        problems.extend(_page_problems(tree, bills))
    headline = ("%d public module(s) in src/, %d row(s) generated and diffed "
                "against NITPICK-REACH-003" % (len(modules), len(rows)))
    return Result("check_failsafe_arms", headline, problems, rows)
