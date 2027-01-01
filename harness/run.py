#!/usr/bin/env python3
"""ntime's build-and-test runner. Cycle 0.0.3.

WHAT A GREEN RUN HERE IS, AND IS NOT.

  IT IS: the self-check green FIRST (V-15), so the runner has been shown able
  to fail THIRTEEN ways before it is believed about anything -- all that V-14
  names, the ninth since cycle 0.1.4b (TM-187), the tenth to thirteenth
  since cycle 0.2.0a (TM-209, TM-210), and the sixth since cycle 0.5 (TM-292);
  this sentence claimed a wrong number for three cycles (TM-142); the manifest
  read
  and schema-checked; the three tools held to the pin's exact patch release;
  every `.npk` in the tree put in front of the real parser; the tree diffed
  against the documents that describe it by twelve checks, each of which has
  itself been seen red on a planted violation (nine from cycle 0.1.1 until
  cycle 0.2.3a added `check_check_registry`, `check_no_view_returns` and
  `check_int128_sites`, TM-227, TM-228 and TM-230; eight until 0.1.1 added
  `check_literal_divisors`, TM-163), and `check_specs_current` beside them,
  which reports; the library emitted -- and since cycle 0.3.1 its emission
  read for every call a function of `src/` outside `src/host/` makes and
  every wide value a function holds, by `check_call_edges` and
  `check_wide_types` (TM-250, TM-251), and since cycle 0.4.1 for every
  allocation an emitter makes, by `check_emitters_allocate_nothing` (TM-280)
  -- optimised, assembled and scanned; the IR proved identical from two working directories;
  and every test file held to its own header at -O0 and again under `opt -O2`.

  IT IS NOT a purity result from the SYMBOL SCAN. The undefined-symbol scan
  CANNOT FLAG A SYSCALL -- `npk_sys6` is the runtime's own and is in the
  allowlist by construction (`elf.py`, B-2c, TM-118, TM-153, RX-120). `check_purity` is
  a SOURCE-level check and is the only thing that answers that question.
  (One of two since cycle 0.3.1: `check_call_edges` reads the calls in the
  library's emission, TM-250. Neither is the symbol scan.)

  IT IS NOT evidence that the WHOLE library works. `src/core/` is real code
  since cycle 0.0.4 -- `Vec<T>`, `Bytes` and fifteen named constants,
  thirteen bounds and two unit conversions, thirteen in all until 0.2.3 added
  `Duration`'s two ends (it said "fifteen named bounds" from 0.2.3 to 0.2.4a,
  the cycle audit's K5) -- and
  `src/cal/` since 0.1.0 -- the civil types, Hinnant's two algorithms since
  0.1.1, swept over the whole range since 0.1.2 -- and the suite is evidence
  about both, and since 0.2.0 about `src/span/`'s `Instant` -- and since
  0.2.1 its `Timestamp`, since 0.2.2 the conversions between a
  `Timestamp` and its civil reading, and since 0.2.3 the `Duration`
  interop -- and since 0.3.0 about `src/host/`'s clocks, and since 0.4.0
  about `src/fmt/`'s layout type, since 0.4.1 about its printer, and since
  0.4.2 about its parsers.
  And since 0.5 about `src/zone/`'s tables, and since 0.6 about the lookup and zoned
  time, and since 0.7 about calendar arithmetic. (It said, until cycle 0.6, that nothing looks a zone up; until cycle 0.5, that `src/zone/` is a placeholder; until cycle 0.4.2, that nothing
  reads a time out of a text. It said two
  until cycle 0.4.0. It said three until cycle 0.3.0
  gave `host/` its clocks. It said "a timestamp to a date"
  too until cycle 0.2.2. It said four until
  cycle 0.2.0. Until cycle 0.1.2 this said "the other five ... so nothing here
  dates anything" -- false since 0.1.0 gave `cal/` a body, and since 0.1.1
  converted a date to a day.) AND IT IS A MEMORY RESULT FOR THE MANAGED HALF
  ONLY WHERE A HEADER SAYS SO: D-151's exit-0 trap counts `wild` allocations
  and a `buffer` is managed (TM-106), so exit 0 says nothing about `Bytes`
  (S-18b, S-18e). Since cycle 0.1.4b the files whose headers carry `heap:`
  -- seven [[sweep: heap_bounded=7]], the two leak/remedy twin pairs, the
  timed operations' own count since cycle 0.8.2, and the
  two `Bytes` tests (eight, and three pairs, from cycle 0.1.3c, which
  committed TM-150's churn pair, until cycle 0.2.0b retired it: TM-214) --
  are held on both legs to the runtime's own `NPK_HEAP_STATS` line, and the
  four twins [[sweep: cap_belted=4]] again under a 64 MiB address-space cap
  (TM-184 ... TM-186). Every other file's managed memory is asserted by
  nothing.

  IT IS NOT a `--quick` or `--only` run. Both say so twice, at the top and at
  the bottom, and both refuse to print the word GREEN on its own.

STAGE ORDER, and each line is a reason:

  1  self-check   V-15: a harness that has not proven it can fail has not
                  proven anything, so this is FIRST and its failure is fatal
  2  manifest     nothing else can start; every path and flag comes from it
  3  toolchain    a wrong `llc` makes every later result meaningless
  4  tree sweep   cheap, and it is the check that finds files no test owns
  5  tree checks  the documents diffed against the tree, before anything builds
  6  parse        every `.npk` in front of the real parser, each exactly once
  7  library      one build per run, and it is a check in its own right
  8  repro        before the suite, because it builds the library again
  9  suite        the `[[test]]` entries, in manifest order
"""

import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import arms as arms_mod                                          # noqa: E402
import build as build_mod                                        # noqa: E402
import checks as checks_mod                                      # noqa: E402
import elf                                                       # noqa: E402
import lexical                                                   # noqa: E402
import manifest as manifest_mod                                  # noqa: E402
import repro as repro_mod                                        # noqa: E402
import stages                                                    # noqa: E402
import toolchain                                                 # noqa: E402

# The repository root, derived from THIS FILE rather than from the working
# directory, so `python3 harness/run.py` and `python3 /abs/path/run.py` mean the
# same run. B-4 wants two builds from different working directories to agree; a
# runner that resolved its own tree by `os.getcwd()` could not honour that.
# `--root` overrides it, and ONLY the self-check uses that.
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# THE EXEMPTION LIST IS THE DENOMINATOR'S OTHER HALF (TM-115, V-1c). A sweep
# reporting "no violations" and a sweep that opened nothing print the same line,
# so this check states how many files it opened, and every file it opened is
# either covered or named here with the reason it is not. The list is diffed in
# BOTH directions: a name here that no longer exists is itself a failure,
# because an exemption that outlives its file silently excuses the next file
# with that name.
#
# EVERY ENTRY CARRIES THE VERDICT IT WAS WRITTEN AGAINST, AND THAT IS TM-137.
# The first column is where the file STOPS -- `npkc`, `llc`, `ld`, `run:<code>`
# or `none` for a file no program roots -- and `check_exemptions_live` below
# re-derives it on every full run. Until 0.0.5 the both-directions diff checked
# only that the named file still EXISTED, and this list's own text claimed the
# entry "fails the both-directions diff" on the day its defect landed. It did
# not: O-N17 landed at pin `aaffb87`, `case1` and `case5` went from `llc` to
# `run:0`, the suite stayed GREEN, and nothing anywhere said so. An exemption
# whose reason has expired is exactly the shape this repository keeps finding
# -- a check whose NAME describes the property while its MECHANISM covers
# something narrower -- and it was in the mechanism written to prevent it.
EXPECT_EXEMPT = {
    "tests/probe/support/probe11_arms_lib.npk": ("none",
        "a library module probe 11 imports: no `main`, no `failsafe`, never "
        "run and never refused, so there is no exit code and no diagnostic to "
        "expect (tests/probe/README.md, 0.0.0 P-1)"),
    "tests/probe/support/probe11_calc_lib.npk": ("none",
        "the same: a support module, imported by probe 11c to price its "
        "arithmetic"),
    "tests/probe/support/probe11_silent_lib.npk": ("none",
        "the same: a support module that declares no error at all, the control "
        "for TM-107's per-module arm bill"),
    # The fourth support module, cycle 0.2.0: the self-check's relay specimen.
    "tests/probe/support/probe11_relay_lib.npk": ("none",
        "the same: a support module that raises an identity it imports -- "
        "the self-check's fourth arm-bill specimen, compiled by part C alone"),
    # O-N17's two reproductions ARE NOT HERE ANY MORE, and their absence is
    # the mechanism working. They were exempt because `npkc` accepted them at
    # exit 0 and `llc` then refused the IR, so neither `expect-error:` nor
    # `expect-exit:` was true of them. O-N17 landed at pin `aaffb87`: both now
    # link and run, both carry `// expect-exit: 0`, and both are ordinary
    # members of the `probe` stage. TM-137.
    # AND O-N18's AND O-N19's THREE ARE GONE THE SAME WAY, at cycle 0.1.0b.
    # `fixed_array_len/case1` was here at `npkc` (O-N18, the compiler's
    # DEF-22) and `generic_owning_copy`'s `case1` and `case4` at `run:0` and
    # `run:170` (O-N19). At pin `c3bdae2` all three verdicts MOVED --
    # `check_exemptions_live` reported "3 moved", naming each -- because both
    # fixes had landed: `case1_local_array_len` now runs clean and carries
    # `// expect-exit: 0`, and the other two are refused `NITPICK-TYPE-046`
    # inside the generic body (the compiler's D-264) and carry that as their
    # `expect-error:`. Each was run once against the kept `aaffb87` pin as its
    # control, and the three verdicts recorded here reproduced exactly
    # (`meta/roadmap/done/0.1/0.1.0b.md`'s execution record, TM-154).
    # AND O-N20's THREE ARE GONE THE SAME WAY, at cycle 0.1.4c. A MOVE OUT OF
    # `fixed` STORAGE -- found at cycle 0.1.3b re-measuring
    # `check_no_owning_fields`' premise: the workbench registry's O-N20, the
    # compiler's DEF-99 -- compiled at every pin through `c3bdae2` and faulted,
    # so `fixed_move_out/`'s case 1, 2 and 3 were here at `run:107`, `run:107`
    # and `run:95`: no `expect-exit:` could be written that would not make the
    # fault a committed expectation. At compiler `c970483` all three verdicts
    # MOVED to `npkc` -- `check_exemptions_live` reported "3 moved", naming
    # each -- because the fix had landed: the move is refused where it is
    # written, `NITPICK-TYPE-084`, and each file carries that as its
    # `expect-error:` now. Their `c3bdae2` verdicts are each file's control,
    # re-derived at the adoption and appended to the directory's
    # `TRANSCRIPT.txt` (`meta/roadmap/done/0.1/0.1.4c.md`, TM-189).
    # THE CIVIL CROSS-ORACLE'S CORPUS -- cycle 0.1.4 (TM-181). A module of data,
    # generated by `tools/gen_civil_oracle.py` and imported by
    # `tests/unit/sweep/every_oracle_date.npk` alone: no `main`, no `failsafe`,
    # so no exit code and no diagnostic to expect, exactly as the four support
    # modules above. Its `none` is re-derived on every run like every verdict
    # here (TM-137), so the day it grows a `main`, the harness says so.
    "tests/fixtures/civil/civil_oracle.npk": ("none",
        "the civil cross-oracle's corpus: a generated data module a sweep "
        "member imports, never run and never refused (TESTING.md V-6)"),
    # O-N23'S DECLARING MODULE -- cycle 0.1.4c (TM-192). The table, the scalar,
    # the struct and the function the seven cases of
    # `tests/probe/defect/fixed_import_scope/` import: no `main`, no
    # `failsafe`, so no exit code and no diagnostic to expect, exactly as the
    # support modules and the corpus above. Its `none` is re-derived on every
    # run (TM-137), so the day it grows a `main`, the harness says so.
    "tests/probe/defect/fixed_import_scope/rows.npk": ("none",
        "O-N23's declaring module: the struct, table, scalar and function the "
        "directory's seven cases import; never run and never refused"),
    # THE ROUND TRIP'S DATA -- cycle 0.4.3 (TM-287). Two modules generated by
    # `tools/gen_fmt_corpus.py`, the values and the texts, and the two exceptions,
    # written by hand; imported by the round trip's tests alone. No `main`, no
    # `failsafe`, so nothing to expect, exactly as the corpus above; each `none` is
    # re-derived on every run (TM-137).
    "tests/fixtures/fmt/fmt_corpus.npk": ("none",
        "the round trip's values: a generated data module a sweep member "
        "imports, never run and never refused (TESTING.md V-5)"),
    "tests/fixtures/fmt/fmt_texts.npk": ("none",
        "the round trip's texts: a generated data module a unit test imports, "
        "never run and never refused (TESTING.md V-4)"),
    "tests/fixtures/fmt/fmt_exceptions.npk": ("none",
        "the round trip's two exceptions: a data module a unit test imports, "
        "never run and never refused (FORMAT_MODEL.md F-20)"),
    # THE STANDARDS' EXAMPLES -- cycle 0.4.4 (TM-288). Written by hand, and
    # imported by `tests/unit/standards_examples.npk` alone.
    "tests/fixtures/fmt/standards.npk": ("none",
        "the standards' own examples: a data module a unit test imports, never "
        "run and never refused (TESTING.md V-8)"),
    # THE ZONE CROSS-ORACLE'S CORPUS -- cycle 0.6 (TM-298). Generated by
    # `tools/gen_zone_oracle.py`, and imported by `every_zone_change.npk` alone.
    "tests/fixtures/zone/zone_oracle.npk": ("none",
        "the zone cross-oracle's corpus: a generated data module a sweep member "
        "imports, never run and never refused (TESTING.md V-7)"),
    # THE RANDOM TEXTS AND THE TIMED WORK -- cycle 0.8 (TM-314, TM-315). Two modules a
    # test imports; and two programs, which `tools/fuzz_parse.py` and `harness/bench.py`
    # run with arguments and no stage runs at all. Without arguments each of those exits
    # 2, and that is its verdict here: every full run builds them, so neither can rot.
    "tests/fixtures/fuzz/fuzz.npk": ("none",
        "the random texts and what is owed of each: a module a sweep member and "
        "the program beside it import (TESTING.md V-9)"),
    "tests/fixtures/fuzz/fuzz_many.npk": ("run:2",
        "the program `tools/fuzz_parse.py` runs over a hundred million texts, by "
        "hand; it takes a seed and a count, and exits 2 without them"),
    "tests/fixtures/bench/work.npk": ("none",
        "the timed pieces of work: a module a unit and the program beside it "
        "import (TESTING.md V-12)"),
    "tests/fixtures/bench/bench.npk": ("run:2",
        "the program `harness/bench.py` runs, by hand; it takes a piece and a "
        "count, and exits 2 without them"),
    # THE TEST HOST -- cycle 0.3.3 (TM-261). The double: the seam a
    # clock-dependent function takes, the machine's `host` behind it and
    # `FakeHost` beside it, imported by its three tests. No `main`, no
    # `failsafe`, so no exit code and no diagnostic to expect, exactly as the
    # support modules and the corpus above; its `none` is re-derived on every
    # run (TM-137), so the day it grows a `main`, the harness says so.
    "tests/double/host_double.npk": ("none",
        "the test host: a module its three tests import, never run and never "
        "refused (HOST.md H-9 ... H-11, TM-261)"),
}

# The directories a `.npk` may not live in and be missed: none. This walk is
# over the whole tree deliberately, because the file that went uncovered for two
# days was under `tests/probe/defect/`, which every directory-scoped sweep
# written before it had left out.
# The skip list now lives in `checks.py` beside the walk that uses it; this
# name is kept because the module's own prose cites it.
WALK_SKIP = checks_mod.WALK_SKIP

STEPS = 9


class Report:
    """Verdict lines, the failure list, and the counts. One place, so the
    summary cannot disagree with what was printed.

    EVERYTHING GOES THROUGH THIS OBJECT, INCLUDING THE SKIPS. A `--quick` run
    that announced its skipped sweeps by writing to stdout directly would let
    the transcript and the summary disagree about what ran, which is precisely
    the failure `--verdicts` was built to make impossible.
    """

    def __init__(self, verdicts_path=None):
        self.failures = []
        self.units = 0
        self.passed = 0
        self.skipped = []
        self.pending = []
        self.verdicts = []
        self.verdicts_path = verdicts_path

    def say(self, line):
        sys.stdout.write(line + "\n")
        sys.stdout.flush()

    def fail(self, what, detail):
        self.failures.append(what)
        self.say("  FAIL  %s" % what)
        for line in str(detail).rstrip().splitlines():
            self.say("        %s" % line)

    def note(self, line):
        self.say("        %s" % line)

    def skip(self, what, why):
        """A stage or unit deliberately not run. LOUD, and counted (P-19)."""
        self.skipped.append(what)
        self.say("  SKIP  %s" % what)
        for line in str(why).rstrip().splitlines():
            self.say("        %s" % line)
        self.verdicts.append("SKIP %s" % what)

    def pend(self, what, why):
        """A case that is not written yet. PRINTS AS PENDING, NEVER AS A PASS."""
        self.pending.append(what)
        self.say("  PEND  %s" % what)
        for line in str(why).rstrip().splitlines():
            self.say("        %s" % line)
        self.verdicts.append("PEND %s" % what)

    def unit(self, name, problems, note=""):
        """One test unit's verdict. `--verdicts` writes one line per unit."""
        self.units += 1
        if problems:
            self.failures.append(name)
            self.say("  FAIL  %s" % name)
            for p in problems:
                for line in str(p).rstrip().splitlines():
                    self.say("        %s" % line)
            self.verdicts.append("FAIL %s" % name)
        else:
            self.passed += 1
            self.say("  ok    %-46s %s" % (name, note))
            self.verdicts.append("PASS %s%s" % (name,
                                                (" " + note) if note else ""))

    def write_verdicts(self):
        if not self.verdicts_path:
            return
        with open(self.verdicts_path, "w", encoding="utf-8") as fh:
            for line in self.verdicts:
                fh.write(line + "\n")
        self.say("wrote %d verdict line(s) to %s"
                 % (len(self.verdicts), self.verdicts_path))


# ---------------------------------------------------------------------------
# 4. the tree sweep
# ---------------------------------------------------------------------------

def all_npk(root):
    """ONE walk, and it lives in `checks.py` so `check_denominators` and this
    runner cannot disagree about what "every `.npk` in the tree" means."""
    return checks_mod.all_npk(root)


def exemptions_for(root):
    """`EXPECT_EXEMPT` names files in THIS repository, so it applies to THIS one.

    An inner run (`--root`, the self-check's scratch trees) gets an empty list
    and is told the number. That is not a loophole in V-1c: the rule is that an
    exemption is NAMED and diffed in both directions, and a list naming three
    files of another tree would fail the second half of it in every inner run
    -- which is what it did on this stage's first run, three times per case.
    """
    return EXPECT_EXEMPT if os.path.abspath(root) == HERE else {}


def check_expect_headers(rep, root, exempt_list=None):
    """Every `.npk` in the tree is in exactly ONE of four buckets.

      src/       judged by "it compiles" -- check 7 emits the whole graph the
                 entry reaches, and check 6 parses every file individually. A
                 library module has no exit code and no diagnostic to expect,
                 so it carries no marker.
      tests/     judged by a marker in its own header (B-5), or named in
                 EXPECT_EXEMPT with the reason it cannot have one.
      examples/  as `tests/`: the programs `docs/` shows, each with its marker
                 (cycle 1.0, TM-319).
      elsewhere  nothing. A `.npk` outside the three is a file no check owns.

    The counts are printed whether or not anything is wrong, and they are
    asserted to sum -- "swept, no violations" and "swept nothing" are the same
    line otherwise (TM-115, V-1b).

    THE READER IS `stages.read`, the same one the suite dispatches on. That is
    the point: the sweep and the dispatch cannot disagree about what a header
    says, and the sweep reaches files no `[[test]]` entry selects -- every file
    under `tests/probe/defect/`, which is all of them.

    `exempt_list` IS A PARAMETER BECAUSE THIS ROW WAS PLANTED NOWHERE (TM-141).
    It is `TESTING.md` §2's row 13 and V-14c claimed "every check in §2 is
    commissioned the same way"; this was the row that made the claim false, and
    the row it was false about is the one TM-115 was written to create. Its
    stale-exemption branch -- V-1c's both-directions diff -- cannot be driven
    at all without handing it a list, which is why it never was.
    """
    files = all_npk(root)
    if exempt_list is None:
        exempt_list = exemptions_for(root)
    in_src, in_tests, in_examples, orphan = [], [], [], []
    for rel in files:
        (in_src if rel.startswith("src/")
         else in_tests if rel.startswith("tests/")
         else in_examples if rel.startswith("examples/")
         else orphan).append(rel)

    covered, exempt, bad = [], [], []
    for rel in in_tests + in_examples:
        if rel in exempt_list:
            exempt.append(rel)
            continue
        try:
            stages.read(root, rel)
            covered.append(rel)
        except stages.MarkerError as err:
            bad.append((rel, err))

    nested = checks_mod.nested_repos(root)
    rep.say("[4/%d] expect- header sweep -- %d .npk in the tree = %d src/ + %d "
            "tests/ + %d examples/ + %d elsewhere%s"
            % (STEPS, len(files), len(in_src), len(in_tests), len(in_examples), len(orphan),
               "" if not nested else
               "; %d nested repositor%s pruned: %s"
               % (len(nested), "y" if len(nested) == 1 else "ies",
                  ", ".join(nested))))
    rep.say("      of the %d under tests/ and examples/: %d with a valid header, %d exempt of "
            "%d named, %d rejected" % (len(in_tests) + len(in_examples), len(covered), len(exempt),
                                       len(exempt_list), len(bad)))

    if not files:
        rep.fail("expect- sweep", "opened 0 .npk files; a sweep with an empty "
                                  "denominator reports green while checking "
                                  "nothing")
        return
    if not in_tests:
        rep.fail("expect- sweep", "found 0 .npk under tests/; the sweep's whole "
                                  "subject is missing, which is not the same "
                                  "as finding no violations in it")
        return
    if len(in_src) + len(in_tests) + len(in_examples) + len(orphan) != len(files):
        rep.fail("expect- sweep", "the buckets do not sum to the denominator")
    if len(covered) + len(exempt) + len(bad) != len(in_tests) + len(in_examples):
        rep.fail("expect- sweep", "the tests/ and examples/ buckets do not sum to %d"
                 % (len(in_tests) + len(in_examples)))

    for rel in orphan:
        rep.fail("unowned .npk: %s" % rel,
                 "a .npk in none of src/, tests/ and examples/ is judged by no check. Put "
                 "it under one, or give this sweep a bucket for it and say why.")
    for rel, err in bad:
        rep.fail("header: %s" % rel, err)
    for rel in sorted(exempt_list):
        if rel not in set(files):
            rep.fail("stale exemption: %s" % rel,
                     "EXPECT_EXEMPT names a file that is not in the tree. An "
                     "exemption that outlives its file is how a later file "
                     "with the same name gets excused without anyone deciding "
                     "to excuse it (V-1c).")


# A `main`, however it is spaced (TM-200): `func` and `:main` on two lines
# declare one, measured, and `func:main` as a substring would not see it.
_MAIN = re.compile(r"(?<![A-Za-z0-9_.])func[ \t\r\n]*:[ \t\r\n]*main(?![A-Za-z0-9_])")


def _verdict(bld, root, rel, out_dir):
    """Where does this file STOP?  `npkc`, `llc`, `ld`, `run:<code>`, or
    `none` when nothing roots it.  Every status is taken from the call that
    produced it and paired with the artefact it should have written.
    """
    src = os.path.join(root, rel)
    # Read as the compiler reads it, and CODE only (TM-199): a `func:main` in a
    # comment or a literal is not a `main`.
    text = checks_mod.blank_code(lexical.read(src))
    # A module with no `main` is not a program: `npkc` has no root to compile
    # and the question does not arise.  This is the `none` bucket: the modules
    # a root imports -- the probe support modules, since cycle 0.1.4 the civil
    # cross-oracle's corpus, and since cycle 0.1.4c O-N23's declaring module,
    # `tests/probe/defect/fixed_import_scope/rows.npk` (TM-192) -- and since
    # cycle 0.2.0 one no root imports, the self-check's relay specimen
    # `tests/probe/support/probe11_relay_lib.npk` (TM-217).
    if not _MAIN.search(text):
        return "none"
    stem = os.path.splitext(os.path.basename(rel))[0]
    ll = os.path.join(out_dir, stem + ".exempt.ll")
    obj = os.path.join(out_dir, stem + ".exempt.o")
    exe = os.path.join(out_dir, stem + ".exempt")
    for path in (ll, obj, exe):
        if os.path.exists(path):
            os.remove(path)
    st, _out = bld.emit_expecting_refusal(src, ll)
    if st != 0 or not os.path.isfile(ll):
        return "npkc"
    try:
        bld.module_header(ll)           # B-1a and B-2 hold of this program as of any other
        bld.assemble(ll, obj)
    except build_mod.BuildError:
        return "llc"
    if not os.path.isfile(obj):
        return "llc"
    try:
        bld.scan(obj)
        bld.link([obj], exe)
    except build_mod.BuildError:
        return "ld"
    if not os.path.isfile(exe):
        return "ld"
    st, _out = build_mod.run([exe])
    return "run:%d" % st


def check_exemptions_live(rep, root, bld, exempt_list=None):
    """AN EXEMPTION'S REASON EXPIRES, AND NOTHING USED TO NOTICE.  TM-137.

    Every entry in `EXPECT_EXEMPT` records the verdict it was written against.
    This re-derives that verdict from the file itself, on every full run, and
    fails when it has changed -- because the reason an exemption exists is a
    claim about what the compiler does, and the compiler moves.

    THE CASE THAT MADE THIS NECESSARY IS THE ONE THE LIST ITSELF DESCRIBED.
    O-N17's two entries said, in the list, that on the day the defect landed
    the entry would "fail the both-directions diff until somebody deletes it".
    The diff checked only that the named file still EXISTED.  O-N17 landed;
    both files went from stopping at `llc` to running clean; the suite was
    green; nothing said a word.  A rule that asks a later reader to remember
    is not a mechanism, and this is the mechanism.

    `exempt_list` IS A PARAMETER SO THAT THIS CAN BE COMMISSIONED (TM-141).
    Until cycle 0.0.6 it read `EXPECT_EXEMPT` directly and could therefore only
    ever be run against a tree where every recorded verdict was correct -- so
    the mechanism written to catch a check that had never failed had itself
    never failed.  `selfcheck.py` part D hands it a list with one verdict moved
    and requires the red, and the same list unmoved and requires silence.
    """
    if exempt_list is None:
        exempt_list = exemptions_for(root)
    out_dir = os.path.join(root, "build", "exempt")
    os.makedirs(out_dir, exist_ok=True)
    checked, moved = 0, 0
    for rel in sorted(exempt_list):
        if rel not in set(all_npk(root)):
            continue                      # already failed as a stale exemption
        recorded = exempt_list[rel][0]
        got = _verdict(bld, root, rel, out_dir)
        checked += 1
        if got != recorded:
            moved += 1
            rep.fail("expired exemption: %s" % rel,
                     "the entry records that this file stops at `%s`; it now "
                     "stops at `%s`. An exemption is a claim about what the "
                     "compiler does, and that claim has changed. Either the "
                     "defect it stands on has landed -- in which case give "
                     "the file its `expect-` marker and delete this entry -- "
                     "or it has changed shape and the entry must say how "
                     "(TM-137)." % (recorded, got))
    rep.say("      exemption verdicts: %d of %d re-derived, %d moved"
            % (checked, len(exempt_list), moved))


DEFECT_DIR = "tests/probe/defect"


def run_defect_corpus(rep, root, bld, subdir=None):
    """THE REGRESSION CORPUS FOR EVERY DISCHARGED COMPILER DEFECT, ASSERTED.

    TM-141.  THE INVERSION THIS FIXES IS SHARP.  `tests/probe/defect/` holds
    24 `.npk`.  Three are EXEMPT from carrying an expectation, and those three
    had their verdict re-derived on every run since 0.0.5 (TM-137).  The other
    21 CARRY one -- `expect-exit: 121` for O-N10, `expect-error:
    NITPICK-BORROW-001` for O-N9, `expect-error: NITPICK-REACH-003` for O-N11,
    `expect-exit: 0` for the TM-137 fix -- and until cycle 0.0.6 NOTHING
    ASSERTED ANY OF THEM.  `nitpick.toml`'s `probe` entry is deliberately
    non-recursive, so the suite selected 0 of these 24; `check_expect_headers`
    checks only that a marker is WELL-FORMED; and `run_parse` compares only
    the diagnostic's phase family, never the code.

    So the files exempt from having an expectation were checked and the files
    that had one were not.  `TESTING.md` §1 described the coverage as "under
    `tests/` with an `expect-` marker of its own or a NAMED exemption", which
    reads as coverage and was, for 21 files, membership in a bucket nobody
    evaluated.

    WHY HERE AND NOT AS A `[[test]]` ENTRY.  The manifest selects by DIRECTORY
    with a non-recursive glob (`<path>/*.npk`), and this corpus is a file and
    eight subdirectories (six when this was written, at cycle 0.0.6; seven
    since 0.1.3b's `fixed_move_out/`, eight since 0.1.4c's
    `fixed_import_scope/`); a recursive entry over `tests/probe/` would also
    sweep `support/`, which must never be run.  One entry per subdirectory
    would put the coverage rule in eight places that can drift apart.  This walks
    the directory, so a NEW subdirectory is covered the day it is created --
    which is the property that failed here.

    THE ARITHMETIC IS PRINTED AND ASSERTED: 40 = 1 exempt + 39 asserted since
    cycle 0.4.0b's four crossed rows; 36 = 1 exempt + 35 asserted at
    compiler `c970483` since cycle 0.1.4c, whose re-pin gave O-N20's three
    reproductions their `expect-error:` markers (its fix landed, TM-189) and
    whose `fixed_import_scope/` (O-N23) brought seven asserted cases and one
    exempt declaring module (TM-192); 28 = 3 exempt + 25 asserted at compiler
    `c3bdae2` from cycle 0.1.3b, whose `fixed_move_out/` (O-N20)
    brought three reproductions exempt at their recorded verdicts and one
    asserted control; 24 = 0 + 24 from cycle 0.1.0b to 0.1.3; and 24 = 3 + 21
    until cycle 0.1.0b, when O-N18's and O-N19's three exemptions expired and
    their files took markers (TM-154).  A corpus that grew a file nobody judged
    would change the sum.

    `subdir` IS A PARAMETER FOR THE SAME REASON `check_exemptions_live` takes
    one: a stage that can only be pointed at a corpus where everything already
    passes cannot be shown to fail.  `selfcheck.py` part D points it at a
    scratch corpus holding one file whose `expect-exit:` is wrong by one.
    """
    if subdir is not None:
        return _defect_corpus(rep, root, bld, subdir, {})
    if os.path.abspath(root) != HERE:
        # An inner tree -- a self-check scratch root -- has no defect corpus,
        # for the reason `exemptions_for` gives about `EXPECT_EXEMPT`: this
        # corpus names files in THIS repository, so it applies to this one.
        # Saying so with a number is the difference between "nothing to judge"
        # and "judged nothing".
        rep.say("      defect corpus: not this tree (--root), 0 file(s)")
        return
    return _defect_corpus(rep, root, bld, DEFECT_DIR, exemptions_for(root))


def _defect_corpus(rep, root, bld, subdir, exempt_list):
    base = os.path.join(root, subdir)
    if not os.path.isdir(base):
        rep.fail("defect corpus", "%s is not a directory. The regression "
                 "corpus for every discharged compiler defect lives there "
                 "(TM-141)." % subdir)
        return
    files = sorted(rel for rel in all_npk(root)
                   if rel.startswith(subdir + os.sep))
    exempt_here = [rel for rel in files if rel in exempt_list]
    judged = [rel for rel in files if rel not in exempt_list]
    refusals, runs, bad_header = 0, 0, 0
    for rel in judged:
        try:
            e = stages.read(root, rel)
        except stages.MarkerError as err:
            bad_header += 1
            rep.unit(rel, [str(err)])
            continue
        if e.is_refusal:
            refusals += 1
            rep.unit(rel, stages.refusal(bld, rel, e),
                     "refused %s" % ", ".join(sorted(set(e.errors))))
        else:
            runs += 1
            t0 = time.time()
            problems = stages.program(bld, rel, e)
            rep.unit(rel, problems, "exit %d, both legs, %.1f s%s"
                     % (e.exit, time.time() - t0, stages.memory_note(e)))
    rep.say("      defect corpus: %d file(s) = %d exempt (verdict re-derived "
            "above) + %d asserted (%d run, %d refusal, %d unowned)"
            % (len(files), len(exempt_here), len(judged), runs, refusals,
               bad_header))
    if len(exempt_here) + len(judged) != len(files):
        rep.fail("defect corpus", "the buckets do not sum to %d" % len(files))


# ---------------------------------------------------------------------------
# 5. the tree checks
# ---------------------------------------------------------------------------

def run_tree_checks(rep, root, bld, extra=None):
    """`TESTING.md` §2's family. Every one runs on every full invocation (P-20).

    A CHECK WITH NOTHING TO CHECK RUNS ANYWAY AND SAYS SO WITH A NUMBER. That
    is not politeness: `check_no_owning_fields` over an empty set is the right
    answer, and running it today is what makes it exist -- already written,
    already commissioned -- on the day the first table type is written, rather
    than being invented in the same week as the thing it guards.
    """
    live = list(checks_mod.LIVE)
    rep.say("[5/%d] tree checks -- %d live, %d pending"
            % (STEPS, len(live) + 1, len(checks_mod.PENDING)))
    for fn in live:
        # `extra` carries the two denominators that need the manifest. Every
        # check takes `**_`, so the ones that do not want it never see it.
        res = fn(root, extra=extra)
        if res.problems:
            rep.fail(res.name, res.headline)
            for p in res.problems:
                rep.note("")
                for line in str(p).rstrip().splitlines():
                    rep.note(line)
        else:
            rep.say("  ok    %-24s %s" % (res.name, res.headline))
        for r in res.reports:
            rep.note("report: %s" % r)

    # check_failsafe_arms needs the compiler: it diffs its generated table
    # against what NITPICK-REACH-003 actually demands.
    res = arms_mod.check_failsafe_arms(
        root, bld, os.path.join(root, "build", "arms"))
    if res.problems:
        rep.fail(res.name, res.headline)
        for p in res.problems:
            rep.note("")
            for line in str(p).rstrip().splitlines():
                rep.note(line)
    else:
        rep.say("  ok    %-24s %s" % (res.name, res.headline))
    for r in res.reports:
        rep.note("report: %s" % r)

    for name, cycle, why in checks_mod.PENDING:
        rep.pend("%s (cycle %s)" % (name, cycle), why)


# ---------------------------------------------------------------------------
# 6. the parse stage
# ---------------------------------------------------------------------------

def run_parse(rep, root, bld):
    """Every `.npk` in the tree in front of the real parser, each exactly once.

    THE DENOMINATOR IS THE WHOLE TREE AND THAT IS WHY THE STAGE IS WORTH ITS
    COST. Re-measured at cycle 1.0 (`[6/9] parse -- 255 .npk`): of the 255 `.npk`
    files here [[sweep: npk_total=255]] the library build roots 12
    [[sweep: lib_reach=12]], the suite roots 187 [[sweep: suite_roots=187]]
    (232 and 164 until cycle 1.0 added the twenty-two examples and `every_name`; 226 and 162 until cycle 0.8 added a unit, a sweep and the four modules of `tests/fixtures/fuzz/` and
    `tests/fixtures/bench/`; 221 and 157 until cycle 0.7.4 added three units, a sweep and a golden; 210 and 146 until cycle 0.7 added three units, five sweeps and three probes; 201, 10 and 138 until cycle 0.6 added three units, three sweeps, their corpus and two probes, and the
    lookup, which imports the tables; 197, 8 and 137 until cycle 0.5 gave `src/zone/` its tables, their rows and the release's name, and added a unit; 189 and 133 until cycles 0.4.3 and 0.4.4 added the round trip's two sweeps and a unit, the standards' unit, and four data modules; 183 and 127 until cycle 0.4.2 added the parsers' three goldens, two units and a probe; 179 and 123 until cycle 0.4.1 added the printer's two goldens and two units; 171, 7 and 115 until cycle 0.4.0 gave `fmt` a body the library reaches and
    added its three units and five probes; 169 until cycle 0.4.0b's step 4b wrote `case1b` and `case5b`; 166 and 114 until cycle 0.4.0b's step 4 added `tests/probe/probe03b_timespec_uncrossed_refused.npk`
    and two crossed defect rows; 165 and 113 until cycle 0.4.0b added `tests/unit/bytes_range_traps.npk`;
    163 and 111 from cycle 0.3.3 until cycle 0.4.0a added two refusal
    probes, TM-265;
    159 and 108 from cycle 0.3.2's third step until cycle 0.3.3 added the
    double's three tests, two units and the `golden` stage's first member,
    TM-262; 127 and 77 from cycle 0.1.3c until `tests/unit/civil_total_edges.npk`
    joined; 128 and 78 from then until cycle 0.2.0b retired the churn pair,
    TM-214; 126 and 76 until cycle 0.2.0 added `span`'s body to the
    library's reach and a unit and two probes to the suite; 130 and 79 until
    cycle 0.2.1 added two units and six probes; 138 and 87 until cycle 0.2.2
    added two units and two sweeps; 142 and 91 until cycle 0.2.3 added five
    units; 147 and 96 until cycle 0.2.4b added a unit and a probe; 150, 7 and
    99 from cycle 0.3.0 until cycle 0.3.2 added the unit that instantiates
    every generic function, TM-254, 151 and 100 until its second step added
    `probe22`, TM-255, and 152 and 101 until its third added the system
    zone's seven units, TM-257; 149, 6
    and 98 until cycle 0.3.0 gave `host` a body the library reaches and added
    its unit), and of the 4
    support modules [[sweep: support_total=4]] 3 are reached by `use` from
    a suite root -- and since cycle 0.1.4 so is the civil cross-oracle's
    corpus, which only its member imports, and since cycle 0.3.3 the double,
    `tests/double/host_double.npk`, which its three tests import (TM-261) --
    so 44 are put in front of the compiler by NOTHING ELSE (cycle 1.0, by this
    docstring's own formula: 255 - 12 - 187 - 3 - 1 - 1 - 4 - 1 - 2 = 44; cycle 0.8: 232 - 12 - 164 - 3 - 1 - 1 - 4 - 1 - 2 = 44, the 2 being
    `fuzz.npk` and `work.npk`, which a sweep and a unit import, where `fuzz_many.npk` and
    `bench.npk` are programs no stage runs; 42 at cycle 0.7.4: 226 - 12 - 162 - 3 - 1 - 1 - 4 - 1 = 42, the 1 being
    `tests/fixtures/zone/zone_oracle.npk`; 42 at cycle 0.7; 42 at cycle 0.6; 42 at cycle 0.5, by this
    docstring's own formula: 201 - 10 - 138 - 3 - 1 - 1 - 4 - 2 = 42, the 2 being
    `src/zone/rows.npk` and `tzdb.npk`, which a unit imports and the library does not
    yet; 43 at cycle 0.4.4, by this
    docstring's own formula: 197 - 8 - 137 - 3 - 1 - 1 - 4 = 43, the 4 the
    data modules of `tests/fixtures/fmt/`, which is 2
    placeholders + 40 reproductions + the relay specimen; 44 with three
    placeholders at cycle 0.4.0b; it read 40 until cycle 0.4.0b added two crossed defect rows at step 4 and
    two more at step 4b). Two of those are the remaining `src/`
    placeholders, the layer note `src/core/core.npk` one of them (three until
    cycle 0.4.0 gave `fmt/` a body, four until
    cycle 0.3.0 gave `host/` a body, five until cycle 0.2.0 gave `span/`
    one); 40 are the reproductions under
    `tests/probe/defect/` [[sweep: defect_total=40]] (38 until cycle 0.4.0b's step 4b wrote `case1b` and `case5b`; 36 until cycle 0.4.0b's step 4 added two crossed rows) -- the directory whose
    files went two days with no expectation at all (TM-115), and whose markers
    then went three cycles asserted by nothing (TM-141), for exactly this
    reason; and since cycle 0.2.0 one is the self-check's relay specimen,
    a support module no suite root imports, which only its part C compiles
    (TM-217).

        197 = 8 (library) + 137 (suite roots) + 3 + 1 + 1 + 4 (reached by `use`) + 43

    (`189 = 8 + 133 + 3 + 1 + 1 + 43` at cycle 0.4.2; `183 = 8 + 127 + 3 + 1 + 1 + 43` at cycle 0.4.1; `179 = 8 + 123 + 3 + 1 + 1 + 43` at cycle 0.4.0; `171 = 7 + 115 + 3 + 1 + 1 + 44` from cycle 0.4.0b until cycle 0.4.0; `165 = 7 + 113 + 3 + 1 + 1 + 40` from cycle 0.4.0a until cycle 0.4.0b; step 7's
    parse stage reads 171, the library 7, the suite 62 + 43 + 8 + 1 + 1 = 115.)

    (It read `116 = 5 + 66 + 3 + 1 + 41` from cycle 0.1.4c until cycle 0.1.3c
    added eleven suite roots -- seven probes and four unit tests -- and none
    anywhere else; and `127 = 5 + 77 + 3 + 1 + 41` until cycle 0.2.0b -- a
    root short of the tagged sentence above from cycle 0.1.5's second half,
    when `civil_total_edges` joined, and found at 0.2.0b's planning;
    `130 = 6 + 79 + 3 + 1 + 41` until cycle 0.2.1;
    `138 = 6 + 87 + 3 + 1 + 41` until cycle 0.2.2;
    `142 = 6 + 91 + 3 + 1 + 41` until cycle 0.2.3;
    `147 = 6 + 96 + 3 + 1 + 41` until cycle 0.2.4b;
    `149 = 6 + 98 + 3 + 1 + 41` until cycle 0.3.0; and
    `150 = 7 + 99 + 3 + 1 + 40` from cycle 0.3.0 -- which this equation went
    on reading through cycle 0.3.2's three steps, while the tagged sentence
    moved to 159, 108 and 40, found at cycle 0.3.3's planning -- until the
    double; and `163 = 7 + 111 + 3 + 1 + 1 + 40` from the double until cycle
    0.4.0a's two probes.)

    EVERY NUMBER IN THAT SENTENCE IS TAGGED AND CHECKED (TM-142). It read
    `50 = 1 + 27 + 3 + 19` until cycle 0.0.6, three subcycles after the tree
    stopped being that size, and nothing anywhere compared it to the line this
    function PRINTS on every run. Cycle 0.1.0 moved it again -- `src/cal/`
    joined the library's reach, three unit tests and one probe joined the
    suite -- and the check found every stale site rather than a reader
    noticing one.

    (Cycle 0.1.2: that holds for the sentence's MEASURED numbers, and not for
    its two differences -- the 29, and the five placeholders -- nor for the
    equation above, which restates the sentence untagged: it read
    `83 = 5 (library) + 46 (suite roots) + 3 (reached by `use`) + 29` from
    cycle 0.1.0 until 0.1.2's planning found it two subcycles stale, the
    limit TM-142 states for itself.)
    """
    files = all_npk(root)
    verdicts = {"parses": 0, "refused later": 0, "does not parse": 0}
    problems = 0
    rep.say("[6/%d] parse -- %d .npk, each rooted once at `npkc` (there is no "
            "parse-only mode: TM-123)" % (STEPS, len(files)))
    for rel in files:
        try:
            e = stages.read(root, rel)
        except stages.MarkerError:
            # No usable marker block. Every `src/` file is here by design, and
            # a broken header is check 4's finding, not this stage's.
            e = None
        probs, note = stages.parse_verdict(bld, rel, e)
        if probs:
            problems += 1
            for p in probs:
                rep.fail("parse: %s" % rel, p)
            continue
        if note.startswith("does not parse"):
            verdicts["does not parse"] += 1
            rep.say("  ok    %-46s %s" % (rel, note))
        elif "refused later" in note:
            verdicts["refused later"] += 1
        else:
            verdicts["parses"] += 1
    rep.say("      %d parse cleanly, %d parse and are refused by a later phase, "
            "%d must not parse and do not, %d failed"
            % (verdicts["parses"], verdicts["refused later"],
               verdicts["does not parse"], problems))
    if not files:
        rep.fail("parse", "opened 0 .npk files. A stage with an empty "
                          "denominator reports green while checking nothing "
                          "(V-1b).")
    total = sum(verdicts.values()) + problems
    if total != len(files):
        rep.fail("parse", "the verdicts sum to %d and %d files were opened"
                 % (total, len(files)))


def _report_check(rep, res):
    """A tree check's verdict, printed as step 5 prints one."""
    if res.problems:
        rep.fail(res.name, res.headline)
        for p in res.problems:
            rep.note("")
            for line in str(p).rstrip().splitlines():
                rep.note(line)
    else:
        rep.say("  ok    %-24s %s" % (res.name, res.headline))
    for r in res.reports:
        rep.note("report: %s" % r)


# ---------------------------------------------------------------------------
# 7. the library
# ---------------------------------------------------------------------------

def build_library(rep, root, bld):
    """One build per run, both legs, scanned. It is a check, not an input.

    `npkc` has no separate-compilation mode (TM-117), so nothing links against
    this object -- every program re-emits the whole graph it reaches. What this
    step asserts is that the library's entry point emits, survives `opt -O2`,
    assembles at both optimisation levels, and needs no symbol the runtime does
    not define.

    AND SINCE CYCLE 0.3.1 ITS EMISSION IS READ, before `opt` (TM-250, TM-251):
    `check_call_edges` for every call a function of `src/` outside
    `src/host/` makes, and `check_wide_types` for every integer wider than
    `i64` a function holds -- what the source does not spell, the emission
    holds. Each is a tree check over this step's own output, and reports as
    step 5's do. Since cycle 0.4.1 there is a third, for what no emitter may
    call: `check_emitters_allocate_nothing` (F-11, TM-280).
    """
    entry = bld.manifest["build"]["entry"]
    reached = build_mod.reachable_sources(os.path.join(root, entry))
    rep.say("[7/%d] library -- %s, reaching %d source(s) by `use`"
            % (STEPS, entry, len(reached)))
    ll = os.path.join(bld.out_dir, "ntime.ll")
    # AND THE INSTANCES' EMISSION BESIDE IT (cycle 0.3.2, TM-254): the unit
    # that instantiates every generic function `src/` declares, emitted here
    # so the two readings below read its instances as they read the
    # umbrella's functions -- the umbrella instantiates no generic function.
    # A tree without the unit -- the self-check's scratch trees -- emits none,
    # and `check_call_edges` says so if `src/` declares a generic function.
    ill = os.path.join(bld.out_dir, os.path.basename(checks_mod.INSTANCES))
    try:
        bld.emit(entry, ll)
        rep.say("  ok    npkc            %9d B of IR" % os.path.getsize(ll))
        if os.path.isfile(os.path.join(root, checks_mod.INSTANCES_ROOT)):
            bld.emit(checks_mod.INSTANCES_ROOT, ill)
            rep.say("  ok    npkc            %9d B of IR, the instances (%s)"
                    % (os.path.getsize(ill), checks_mod.INSTANCES_ROOT))
        elif os.path.exists(ill):
            os.remove(ill)
        _report_check(rep, checks_mod.check_call_edges(root, emission=ll,
                                                       instances=ill))
        _report_check(rep, checks_mod.check_wide_types(root, emission=ll,
                                                       instances=ill))
        _report_check(rep, checks_mod.check_emitters_allocate_nothing(
            root, emission=ll))
        obj = os.path.join(bld.out_dir, "ntime.o")
        bld.assemble(ll, obj)
        bld.scan(obj)
        rep.say("  ok    llc + scan      %9d B object, 0 forbidden symbols of "
                "%d undefined" % (os.path.getsize(obj), len(elf.undefined(obj))))
        opt_ll = os.path.join(bld.out_dir, "ntime.opt.ll")
        bld.optimise(ll, opt_ll)
        opt_obj = os.path.join(bld.out_dir, "ntime.opt.o")
        bld.assemble(opt_ll, opt_obj, optimised=True)
        bld.scan(opt_obj)
        rep.say("  ok    opt -O2 + scan  %9d B object (B-3: the scan is "
                "repeated on the optimised object)" % os.path.getsize(opt_obj))
        return True
    except build_mod.BuildError as err:
        rep.fail("library build (%s)" % err.step, err.detail)
        return False


# ---------------------------------------------------------------------------
# 9. the suite
# ---------------------------------------------------------------------------

def select(root, entry):
    """The files a `[[test]]` entry selects: `<path>/*.npk`, non-recursive.

    NOT recursive, and the omission is load-bearing (the manifest says so at
    length): a plain glob over `tests/probe/` is exactly the 73
    [[sweep: probe_dir=73]] probe programs (70 until cycle 0.7, 68 until cycle 0.6, 67 until cycle 0.4.2, 62 until cycle 0.4.0, 61 until cycle 0.4.0b's step 4 added `probe03b`, 59 until cycle 0.4.0a, 58 until
    cycle 0.3.2, 57 until cycle 0.2.4b) and
    excludes `support/` -- four
    library modules with no `main`, three until cycle 0.2.0 -- and `defect/`, whose files are
    reproductions rather than tests of this library and are judged by
    `run_defect_corpus` instead (TM-141). The schema has no `recursive` key, so
    writing one is refused by name rather than silently ignored.
    """
    d = os.path.join(root, entry["path"])
    if not os.path.isdir(d):
        return None
    return sorted(
        os.path.join(entry["path"], n).replace(os.sep, "/")
        for n in os.listdir(d) if n.endswith(".npk"))


# `BUILD.md` B-9's threshold for the `sweep` stage's sum, in seconds.
SWEEP_THRESHOLD = 180


def run_entry(rep, root, bld, entry, only, quick):
    name, stage, path = entry["name"], entry["stage"], entry["path"]

    # B-9: `sweep` is separable but NOT optional, and a skip is announced
    # through this Report like everything else -- so the transcript and the
    # summary cannot disagree about what ran.
    if stage == "sweep" and quick:
        files = select(root, entry) or []
        rep.skip("[[test]] %s (%d file(s), stage `sweep`)" % (name, len(files)),
                 "--quick. THE EXHAUSTIVE GATE DID NOT RUN. `ntime`'s strongest "
                 "claim is a sweep over a whole domain (V-2, V-3), and this run "
                 "did not make it. The flag exists for a developer iterating on "
                 "one function; nothing is concluded from a run that used it "
                 "(B-9).")
        return

    files = select(root, entry)
    if files is None:
        rep.fail("[[test]] %s" % name,
                 "path `%s` is not a directory" % path)
        return
    if not files:
        # The manifest's own comment: an entry naming a directory with nothing
        # in it is a suite that reports green while checking nothing.
        rep.fail("[[test]] %s" % name,
                 "`%s/*.npk` matched 0 files. An entry naming an empty "
                 "directory is a suite that reports green while checking "
                 "nothing (B-8)." % path)
        return

    chosen = [f for f in files if only is None or only in f]
    refusals, runs = 0, 0
    began = time.time()
    for rel in chosen:
        try:
            e = stages.read(root, rel)
        except stages.MarkerError as err:
            rep.unit(rel, [str(err)])
            continue

        # THE FILE'S OWN HEADER DECIDES (B-4c, TM-119) -- but an entry's stage
        # decides what KIND of member is legal in it. A `check` entry holding a
        # file that wants to run, or a `golden` entry holding one with no
        # golden, is an entry whose stage disagrees with its files, which is
        # worse than an empty one because it fails for a reason that is not the
        # library's.
        if stage == "check":
            if not e.is_refusal:
                rep.unit(rel, [
                    "%s is under a `check` entry and carries `expect-exit:`. "
                    "Every member of the `check` stage must be refused with "
                    "exactly its expected codes (B-7); a file that wants to "
                    "RUN belongs under a `program` entry." % rel])
                continue
            refusals += 1
            rep.unit(rel, stages.refusal(bld, rel, e),
                     "refused %s" % ", ".join(sorted(set(e.errors))))
            continue

        if e.is_refusal:
            refusals += 1
            rep.unit(rel, stages.refusal(bld, rel, e),
                     "refused %s" % ", ".join(sorted(set(e.errors))))
            continue

        runs += 1
        t0 = time.time()
        if stage == "golden":
            problems = stages.golden(bld, rel, e)
            note = "exit %d, both legs, golden `%s`, %.1f s" % (
                e.exit, e.golden or "<none>", time.time() - t0)
        elif stage == "sweep":
            problems = stages.sweep(bld, rel, e)
            note = "exit %d, both legs, swept %s, %.1f s" % (
                e.exit, e.sweep_count, time.time() - t0)
        else:
            problems = stages.program(bld, rel, e)
            note = "exit %d, both legs, %.1f s" % (e.exit, time.time() - t0)
        if e.stress > 1:
            note += ", stress %d" % e.stress
        if e.env:
            note += ", env %s" % " ".join(sorted(e.env))
        note += stages.memory_note(e)
        rep.unit(rel, problems, note)

    rep.say("      %s: %d of %d file(s) -- %d run, %d refusal%s"
            % (name, len(chosen), len(files), runs, refusals,
               "" if only is None else "  [FILTERED by --only]"))
    if stage == "sweep" and runs:
        # B-9: the sum stands beside the threshold past which the stage's place
        # is asked again. It is a note and never a failure: a slow machine is
        # not a wrong library.
        took = time.time() - began
        rep.say("      %s: %.1f s in all, against B-9's %d s%s"
                % (name, took, SWEEP_THRESHOLD,
                   "" if took <= SWEEP_THRESHOLD else
                   " -- PAST IT: read `BUILD.md` B-9 before adding a member"))


# ---------------------------------------------------------------------------

USAGE = ("usage: run.py [--only SUBSTRING] [--quick] [--verdicts PATH] "
         "[--root DIR]")


def main(argv):
    only, verdicts_path, quick, root = None, None, False, None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--only" and i + 1 < len(argv):
            only, i = argv[i + 1], i + 2
        elif a.startswith("--only="):
            only, i = a.split("=", 1)[1], i + 1
        elif a == "--verdicts" and i + 1 < len(argv):
            verdicts_path, i = argv[i + 1], i + 2
        elif a.startswith("--verdicts="):
            verdicts_path, i = a.split("=", 1)[1], i + 1
        elif a == "--root" and i + 1 < len(argv):
            root, i = argv[i + 1], i + 2
        elif a.startswith("--root="):
            root, i = a.split("=", 1)[1], i + 1
        elif a == "--quick":
            quick, i = True, i + 1
        else:
            sys.stderr.write("run.py: unknown argument %r\n%s\n" % (a, USAGE))
            return 2
        continue

    inner = root is not None
    root = os.path.abspath(root) if root else HERE
    rep = Report(verdicts_path)
    t0 = time.time()
    rep.say("ntime harness -- cycle 0.0.3. The self-check runs FIRST (V-15) and")
    # THE NUMBER IS DERIVED (TM-142). V-14 named eight cases then, and case 6 was
    # `PEND` until cycle 0.5, so seven faults were planted. This line said "eight" for three cycles and `0.0/README.md`'s Gate --
    # which says seven -- was the only place that had it right. (Eight of
    # nine since cycle 0.1.4b added case 9, TM-187 -- still derived, still
    # printed from `selfcheck`'s two constants.)
    import selfcheck as selfcheck_mod        # local: `selfcheck` imports this
    rep.say("this runner has been shown able to fail %d ways (V-14), of the "
            "%d V-14 names."
            % (selfcheck_mod.PLANTED_CASES, selfcheck_mod.V14_CASES))

    # P-22: a FILTERED RUN CONCLUDES NOTHING, and it says so twice.
    if only is not None:
        rep.say("")
        rep.say("*** --only %r: THIS RUN CONCLUDES NOTHING. A filtered run is "
                "for iterating; ***" % only)
        rep.say("*** nothing is committed on the strength of one.               "
                "             ***")
    if quick:
        rep.say("")
        rep.say("*** --quick: THIS RUN CONCLUDES NOTHING. The `sweep` stage is "
                "separable but  ***")
        rep.say("*** NOT OPTIONAL (B-9); the exhaustive gate is this library's "
                "strongest claim. ***")
    rep.say("")

    # 1. THE SELF-CHECK (V-15).
    if inner:
        rep.say("[1/%d] self-check -- SKIPPED: this is an inner run against "
                "%s." % (STEPS, root))
        rep.say("      `--root` exists so `selfcheck.py` can point this runner "
                "at a tree it has")
        rep.say("      planted a fault in. Running the self-check from inside "
                "one would not")
        rep.say("      terminate. An inner run concludes nothing about the "
                "library.")
    else:
        import selfcheck as selfcheck_mod
        if not selfcheck_mod.run(rep, HERE, STEPS):
            rep.say("")
            rep.say("RED -- the SELF-CHECK failed. Nothing below it was run "
                    "(V-15).")
            rep.say("A harness that has not proven it can fail has not proven "
                    "anything, so a")
            rep.say("green suite under a red self-check is the exact state "
                    "this ordering exists")
            rep.say("to make unreachable.")
            rep.write_verdicts()
            return 1

    # 2. the manifest
    try:
        man = manifest_mod.load(root)
    except manifest_mod.ManifestError as err:
        rep.say("[2/%d] manifest" % STEPS)
        rep.fail("nitpick.toml", err)
        rep.say("")
        rep.say("RED -- the manifest is where every path and flag comes from "
                "(P-12); nothing runs without it.")
        rep.write_verdicts()
        return 1
    rep.say("[2/%d] manifest -- %s %s, entry %s, %d [[test]] entr%s"
            % (STEPS, man["project"]["name"], man["project"]["version"],
               man["build"]["entry"], len(man["test"]),
               "y" if len(man["test"]) == 1 else "ies"))

    # 3. the toolchain
    rep.say("[3/%d] toolchain -- nitpick.toml pins LLVM %s exactly"
            % (STEPS, man["toolchain"]["llvm"]))
    npkc, npkrt = os.environ.get("NPKC"), os.environ.get("NPKRT")
    ok_env = True
    for var, val in (("NPKC", npkc), ("NPKRT", npkrt)):
        if not val or not os.path.isfile(val):
            rep.fail("$%s" % var, "not set, or not a file: %r" % val)
            ok_env = False
    try:
        for tool, version, banner in toolchain.check(man):
            rep.say("  ok    %-8s %-8s %s" % (tool, version, banner))
        rep.say("  ok    %s" % toolchain.check_target(man))     # TM-209
    except toolchain.ToolchainError as err:
        rep.fail("toolchain", err)
        ok_env = False

    # 4. the tree sweep -- runs even when the toolchain is wrong, because it
    #    needs no toolchain and its finding is worth having either way.
    check_expect_headers(rep, root)

    if not ok_env:
        rep.say("")
        rep.say("RED -- the toolchain is a build input (D-204). Nothing was "
                "built.")
        rep.write_verdicts()
        return 1

    bld = build_mod.Build(root, man, npkc, npkrt, os.path.join(root, "build"))
    rep.say("      allowlist: %d symbol(s), derived from %s (TM-118)"
            % (len(bld.allowlist), os.path.basename(npkrt)))

    # 4b. every exemption's recorded verdict, re-derived (TM-137). It belongs
    #     to step 4 and runs here because it needs a toolchain and step 4 does
    #     not -- step 4's finding is worth having even when the toolchain is
    #     wrong, and this one cannot be taken at all without one.
    check_exemptions_live(rep, root, bld)

    # 4c. and the OTHER files in the same directory, whose `expect-` markers
    #     were asserted by nothing (TM-141). It runs beside 4b because the two
    #     together are what make the coverage claim in `TESTING.md` §1 true:
    #     exempt + asserted = the whole corpus -- 3 + 21 when this was written,
    #     0 + 24 since cycle 0.1.0b (TM-154). Not under `--only`'s or
    #     `--quick`'s control, for 4b's reason -- this is coverage, not a
    #     suite a developer iterates on.
    run_defect_corpus(rep, root, bld)

    # 5. the tree checks. `suite_roots` and `lib_reach` need the manifest, so
    #    they are measured here and handed to `check_denominators`; everything
    #    else it needs is a property of the directory.
    suite_roots = set()
    for entry in man["test"]:
        for rel in (select(root, entry) or ()):
            suite_roots.add(rel)
    try:
        lib_reach = len(build_mod.reachable_sources(
            os.path.join(root, man["build"]["entry"])))
    except Exception:
        lib_reach = -1
    run_tree_checks(rep, root, bld,
                    extra={"suite_roots": len(suite_roots),
                           "lib_reach": lib_reach})

    # 6. parse
    run_parse(rep, root, bld)

    # 7. the library
    if build_library(rep, root, bld):
        # 8. repro
        roots = [man["build"]["entry"]]
        rep.say("[8/%d] repro -- %d root(s), each built twice from two working "
                "directories (B-4)" % (STEPS, len(roots)))
        for p in repro_mod.check(bld, roots, say=rep.say):
            rep.fail("repro", p)

    # 9. the suite
    rep.say("[9/%d] suite" % STEPS)
    for entry in man["test"]:
        run_entry(rep, root, bld, entry, only, quick)

    rep.say("")
    rep.write_verdicts()
    elapsed = time.time() - t0
    tail = ""
    if rep.skipped:
        tail += "; %d SKIPPED: %s" % (len(rep.skipped), ", ".join(rep.skipped))
    if rep.pending:
        tail += "; %d pending" % len(rep.pending)
    if rep.failures:
        rep.say("RED -- %d unit(s) of %d passed; %d failure(s) in %.1f s: %s%s"
                % (rep.passed, rep.units, len(rep.failures), elapsed,
                   ", ".join(rep.failures), tail))
        return 1
    if only is not None or quick or inner:
        why = ", ".join(
            x for x in (
                "--only %r" % only if only is not None else "",
                "--quick" if quick else "",
                "--root" if inner else "") if x)
        rep.say("GREEN under %s in %.1f s -- %d unit(s) ran%s."
                % (why, elapsed, rep.units, tail))
        rep.say("*** THIS CONCLUDES NOTHING. A filtered run iterates; it never "
                "concludes. ***")
        return 0
    rep.say("GREEN -- %d unit(s), 0 failures%s, %.1f s. Read this file's "
            "header for what that does not mean." % (rep.units, tail, elapsed))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
