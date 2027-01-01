# Building, testing, and the module conventions

How `ntime` is built today, how it will be built when the tooling catches up,
and the file-and-import conventions everything in `src/` follows.

---

## 1. What cannot build this yet, measured

Read at the compiler's commit for cycle 1.5.0 (2026-09-03):

- **`npkg build` is the compiler's own bootstrap ladder.** It assembles
  `runtime/npkrt.ll` and `bootstrap/seed/stage1.ll` into a builder, has that
  builder compile `[build] entry`, scans, links, and names the result `npkc`.
  There is no generic-project path and no `target = "library"` behaviour; the
  key is accepted by the schema and read by nothing.
- **`[dependencies]` resolves to nothing.** The loader's dependency-root list
  (`RootList`, `src/frontend/resolve_path.npk`) is created empty in
  `src/driver/pipeline.npk` and `rootlist_add` is never called from anywhere.
  A `use "ntime/cal.npk"` path — the dependency-root form — therefore resolves
  against an empty set. Only `./` and `../` paths work.
- **`npkg` has no `install` and no `update`.**
- **The frontend tools are SOURCE, not binaries** (measured at 0.0.3, TM-123).
  `tools/parse_check.npk` and `tools/check.npk` — the two this library's `parse`
  and `check` stages were planned around — are `.npk` files importing twenty of
  `src/frontend/` and the whole driver pipeline respectively. Building either is
  building the compiler, from a tree that moves ahead of our pin, so the `parse`
  stage asks the pinned `npkc` instead and reads the diagnostic's code family
  (B-7b). If the toolchain pin ever ships those tools built, that decision is
  superseded rather than worked around.

None of this is a criticism of `npkg`; D-206 scoped it to the compiler's own
suite. It is written down because a plan that assumes tooling it has not
checked is a plan that discovers the gap at the first step.

**Decision TM-003: `harness/` builds and tests `ntime` until `npkg` can, and
retires into it** — the same relationship `bootstrap/harness/` has to `npkg`,
including both running side by side with a parity check before the older is
retired. Python is not a dependency violation: **zero-dependency governs the
artifact, not the workbench** (the compiler's `ORCHESTRATION.md` §6 says so in
as many words), and the compiler's own harness is Python for the same reason.

---

## 2. The build, step by step

```
the library, ONCE per run — a check in its own right, linked into nothing:
src/lib.npk  (and every module it reaches by `use`)
   → npkc              →  build/ntime.ll         the emitted LLVM IR text
   → opt -O2           →  build/ntime.opt.ll     only on the check leg
   → llc               →  build/ntime.o          at the manifest's flags
   → undefined-symbol scan against the runtime allowlist

each program, its own whole graph:
tests/…/p.npk
   → npkc → p.ll → llc → p.o → scan → ld.lld -static (p.o, npkrt.o) → run
   → npkc → p.ll → opt -O2 → p.opt.ll → llc -O2 → p.opt.o → scan → link → run
```

**Rule B-0b (TM-117) — a program links with `npkrt.o` and nothing else.** There
is **no separate compilation**: `npkc` takes one root and emits the whole module
graph it reaches, the prelude included, so an importing program's object already
contains everything the imported module's object contains. Measured at pin
`0dfddac`, `ld.lld -static p.o ntime.o npkrt.o` is exit 1 with 121 lines of
`duplicate symbol`. The library is still built exactly once per run — it is the
first block above — but as a **check**, never as an input. The cost of every
program carrying the prelude is real and is **measured rather than avoided**:
the harness prints per-unit and total wall time on every run.

**Rule B-1.** Every tool invocation is built from `nitpick.toml`'s
`[toolchain]` lists. No tool ever runs at its own defaults — `llc` defaults to
`-O2` and would optimise a build the manifest declined, which cost the compiler
project a measured 25× on one module.

**Rule B-1a (TM-209) — the manifest pins the TARGET, and the runner holds every
emission to it.** Since the compiler's landing 71 (its E-8, D-322 (5)) every
module opens with a `target datalayout` and a `target triple` line, and `npkg`
refuses a manifest without `[toolchain]`'s `triple` and `datalayout`. Both rows
are here since cycle 0.2.0a, and both are READ: `harness/toolchain.py`'s
`check_target` requires the layout to be exactly what the pinned `opt` derives
from the triple — `opt` keeps a wrong layout as written and `llc` accepts one in
silence, so a stated layout proves nothing about itself — and `harness/build.py`
requires every emission's two `target` lines to be the pinned ones, in that
order. *(Cycle 0.8.4: this is so of each emission the harness builds into a program or the library. The
`parse` stage and the verdicts of refusal tests ask the compiler for its answer and keep no emission.)* The compiler's own runner does both (`check_datalayout_pin`,
`check_module_header`); `nitpick-regex` ported them first (its RX-176), and
self-check cases 10 and 11 (`TESTING.md` V-14) are each one's red.

**Rule B-2.** The undefined-symbol scan is a **build step, not a test**. Every
object the harness links or keeps is scanned *(cycle 0.8.4: that of a program `EXPECT_EXEMPT` names among them, which was not;
`bench.py` and `fuzz_parse.py` build the same programs by hand and scan nothing)* and the build fails on any undefined symbol outside the
runtime allowlist. This is what makes "no C, ever" structural rather than a
convention.

**Rule B-2b (TM-118) — the allowlist is derived from `$NPKRT`, not from
`runtime/npkrt.ll`.** This rule said *"`runtime/npkrt.ll`'s own `define`s plus
`main`"* until 0.0.2, and that set is wrong in **both** directions: 166 `define`s
against 111 global symbols in the object, with **56** of them `internal` (so an
allowlist holding them excuses a reference that then fails at link) and **two**
— `_start` and `npk_clone_raw` — reaching the object from `module asm` blocks a
`define` scan cannot see. "Plus `main`" was short too: a library object
legitimately references `@npk_failsafe`, because the prelude's trap paths are
emitted into every root and the handler is the program's. So both halves are
derived from the linked artefact's own ELF symbol table: **what the runtime
provides** (its global defined symbols) ∪ **what the runtime requires of the
program** (its own undefined symbols). **113 symbols, measured at pin `0dfddac`
and again at `aaffb87`** — and **121 at compiler `c3bdae2`** (cycle 0.1.0b):
the runtime object's defined globals went from 111 to 119 with the compiler's
cycle 1.5, and its undefined symbols are still exactly `main` and
`npk_failsafe`. Nothing here had to change for it, which is the rule working:
the list is read from the artefact, so it moved with the artefact.

**AND THE NUMBER TO EXPECT ELSEWHERE IS 112, WHICH IS NOT A DISAGREEMENT
(E3).** The compiler's own reconciliation, recorded on the workbench board,
calls the allowlist *"the runtime's exports: 112 entries with `main`"*. Both
are right about different lists, and the difference is one symbol:
`defined_globals(npkrt.o)` is **111** at both pins; **+ `main` = 112**, which is
the compiler's; **+ `npk_failsafe` = 113**, which is ours, because a library
object legitimately references the handler and the sentence above is about a
LIBRARY object rather than about the runtime. Stating the 112 here is what
stops the number travelling as a contradiction.

**Rule B-2b2 (TM-140) — the toolchain's version is matched against the WHOLE
`--version` output, not its first line.** The three tools print three different
banner shapes and one of them does not contain "LLVM" at all, which is why the
match is on the dotted number; **it is also not always on line 1.** The
Ubuntu-vendored build this workbench has puts it there; the upstream release
tarball CI installs is built without `PACKAGE_VENDOR` and prints
`LLVM (http://llvm.org/):` first, with the number on line two. A first-line
match would have failed the first CI run this repository ever had — and would
have failed it as *"the SELF-CHECK failed"*, three levels from the cause.

**Rule B-2c (TM-118, amended by TM-153) — the scan cannot FLAG a syscall, and
is not a purity result.** `npk_sys6` is the runtime's own syscall trampoline and
is in the allowlist by construction, so a module that issues a raw syscall
passes the scan exactly as one that does not. B-2's claim is "no C, ever" and
that is the whole of what it supports. **`check_purity` (`TESTING.md` §2,
`SAFETY.md` S-10) is a source-level check and is the only thing that answers
"did this module touch the kernel".**

> **Amended at cycle 0.1.0b (TM-153): the conclusion stands and its evidence
> did not.** This rule said the scan *cannot see* a syscall — that a module
> issuing one has *the same undefined set* as one that does not, measured as
> `nitpick-regex`'s RX-120 (a symbol diff coming out empty, 29 each way) and
> "reproduced here". That was true at pins that emitted the whole prelude into
> every program. Measured at compiler `c3bdae2` (`npkc`, `llc -O0`, `nm -u`): a
> floor-only program has **5** undefined symbols and the same program calling
> `sys(39)` has **8**, adding `npk_chain_push`, `npk_raise` and `npk_sys6`; at
> `aaffb87`, this repository's previous pin, the same pair gives **2** and
> **5**, so the sentence had been false here since that re-pin. The scan SEES
> the call and allows it. The IR call-edge scan that could flag one is
> `../OPEN_QUESTIONS.md` O-X9.
>
> **Cycle 0.3.1 (TM-250): O-X9 is answered, and `check_purity` is no longer the
> only reading.** `check_call_edges` reads `npkc`'s emission of the umbrella —
> every call a function of `src/` outside `src/host/` makes, followed through
> the prelude, held to a reviewed allowlist of runtime symbols — so it FLAGS
> `npk_sys6` where this scan allows it: by the function that reaches it, which
> an object's undefined set cannot name. This scan's boundary is unchanged: it
> cannot flag a syscall, and is no purity result.

**Rule B-3.** The optimised leg runs on every program, every time: the same
program re-emitted through `opt -O2` + `llc -O2` must produce the **same exit
code**, and the zero-dependency scan is repeated on the optimised object. This
is the compiler's 1.3.8 instrument, and its first run there found a real defect
that had passed for six cycles.

**Rule B-4 — reproducibility.** Two builds of the same tree from different
working directories produce byte-identical IR (D-078, D-204, D-236), and the
harness has a `repro` stage that measures it. Doubly important here: **the
generated zone tables are the largest source file in the tree**, and a
generator whose output varied by dictionary iteration order would break
reproducibility in a way no other check would notice. *(Since cycle 0.5 `check_tables_regenerate`
notices too: it makes the tables again on every full run.)*

---

## 3. Test stages

The harness mirrors the compiler's stage vocabulary (`BUILD_REFERENCE.md`
§7.1), so the eventual move to `npkg` is a change of runner and not of suite.

| Stage | Directory | Passes when |
|---|---|---|
| `compile` **(the default)** | `tests/conformance/` | held to its `kind`, `positive`: it **compiles, links, runs and exits with the expected code**. The compiler's own runner has two more, `negative` and `diagnostic`; an entry here that asks for one is refused by name *(since cycle 0.8.4, TM-317: until then it was read and run as `positive`)*, and a program that must not compile is an `expect-error:` member of `program` or `check` |
| `parse` | every `.npk` in the tree | **rooted at `$NPKC` once each, and no `NITPICK-LEX-*` or `NITPICK-PARSE-*` comes back** — unless the file's own header names one, in which case one must (B-7b, TM-123). A whole-tree stage: a `[[test]]` entry naming it is refused by name |
| `accept` | *(DECLINED by this library — B-4b, TM-124)* | accepted by `tools/check` in silence |
| `check` | `tests/rejection/` | refused by the frontend with **exactly** the expected codes |
| `program` | `tests/unit/`, `tests/probe/` | emitted, scanned, assembled, linked, run at -O0 and again under `opt -O2`, the same exit both times |
| `golden` | `tests/golden/`, and since cycle 1.0 `examples/` (TM-319) | as `program`, and the emitted text matches the committed golden byte for byte. A golden stands beside its program |
| `sweep` | `tests/unit/sweep/` | as `program`, but **long** — the exhaustive sweeps: the calendar's, since cycle 0.2.2 the `Timestamp` ↔ civil round trip (TM-224), since cycle 0.4.3 the formats' (TM-287), since cycle 0.6 the zones', since cycle 0.7 the spans', and since cycle 0.8 the parsers' random texts (TM-314) — run in full on a full invocation and skipped loudly under `--quick` |
| `fixture` | *(no entry; TM-181)* | the compiler's: a PROGRAM built and never run, its uppercased stem becoming an `// argv:` token. This library has none, and `tests/fixtures/` holds corpora instead — since cycle 0.1.4 `civil/civil_oracle.npk`, a generated module the `sweep` member `every_oracle_date.npk` imports, rooted by the `parse` stage alone and named in `EXPECT_EXEMPT` at `none`, and since cycles 0.4.3 and 0.4.4 `fmt/`'s four, and since cycle 0.6 `zone/`'s, in the same way. Since cycle 0.8 `fuzz/` and `bench/` hold no corpus and two files each: a module that a test imports, named there at `none`, and a program that `tools/fuzz_parse.py` or `harness/bench.py` runs by hand, named there at `run:2`, which is what it answers when it is given no arguments, so every full run builds both. Until then this row's directory read `tests/fixtures/` |

**Rule B-4b (TM-114) — `tests/conformance/` is `compile`/`positive`, and NOT
`accept`.** This table said `accept` until 0.0.1 and that was a defect, not a
simplification: `accept` stops at *"accepted in silence"*, and this repository
holds the reproduction of what that misses. A root file with `main` and no
`failsafe` was accepted by `npkc` at exit 0 and refused only by the linker
(`tests/probe/defect/missing_failsafe/`, O-N11, TM-112). **`npkc` exit 0 is not
well-formedness**, so the conformance suite is judged on the RUN. `accept` is
kept in the table because the stage exists upstream, with the note that this
library does not use it.

**And the runner refuses it by name with that reason (TM-124), which is a
different refusal from "not implemented yet".** *"Not yet"* invites a later
session to implement it; this says *not here*, and names `compile` with
`kind = "positive"` as the thing to write instead. A runner that implemented
`accept` would be offering the exact shape this rule exists to keep out of
reach, and `meta/roadmap/done/0.0/0.0.3.md` §2 — which listed it among the stages to
add — is the document that was wrong.

**Rule B-4c (TM-119) — inside a `program` entry, the FILE'S OWN HEADER decides
what kind of test it is. This is a deliberate divergence from `npkg`'s `kind`.**
A `[[test]]` selects by **directory** and `kind` is per entry, so one entry over
`tests/probe/` cannot be true about both the 30 files carrying `expect-exit:`
<!-- [[sweep: probe_exit=30]] --> (29 until cycle 0.3.2, 28 until cycle 0.2.4b)
and the 43 carrying `expect-error:` <!-- [[sweep: probe_error=43]] --> (O-X7; 40 until cycle 0.7, 38 until cycle 0.6, 37 until cycle 0.4.2, 32 until cycle 0.4.0, 31 until cycle 0.4.0b's step 4 — this said 31 until cycle 0.4.0, untagged; 8 until cycle 0.1.0c, 13 until 0.1.3b, 15 until 0.1.3c, 21 until 0.2.0, 23 until 0.2.1, 29 until 0.4.0a). The runner therefore dispatches per
file: `expect-error:` present makes it a **refusal** member — `npkc` must fail
and the *set* of codes must equal the set named (B-7), each code named once
per site it is reported at (B-7c, since cycle 0.2.0a) — and `expect-exit:`
present makes it a **run** member. **Both markers is a failure; neither is a
failure and not a skip.** The compiler's own runner already has per-file
membership rules inside a stage, so this is an extension rather than a new
mechanism; ours refuses where the compiler's skips, because a skip is how a
suite reports green while checking nothing. **The migration cost is stated
here** so the day `npkg` can build a library (O-N1, O-B1) it is a known item:
either `npkg` grows the same rule, or the refusal files — thirteen at cycle
0.1.0c, seven when this rule was written — move to a directory of their own.

**Four further stages exist upstream and are deliberately absent here**, each
to be added by the cycle that can honour it rather than sit dormant:
`resolve` (loader refusals), `runtime` (a hand-written `.ll`), `verify`
(`--obligations` under the pinned z3, the compiler's D-218) and `cost` (the
allocator's own `NPK_HEAP_STATS` numbers held to a stated bound — the
instrument cycle 0.0.4's managed-memory gate is waiting for, and the reason
that gate is a `ulimit -v` cap today). *(Cycle 0.1.4b: the instrument arrived
in the runtime, and the gate is a MARKER on the file rather than the `cost`
stage — `heap:` and `cap:` in B-5, `TESTING.md` V-17 — because a stage and a
unit format for six files would split each file from its own stage and
header. The `ulimit -v` cap stays, as a belt, and is run on every invocation
for the first time. `cost` stays absent.)*

**Rule B-5 — expectations live in the test file**, marker for marker as the
compiler's:

```
// expect-exit: 7            the exit a run must produce
// expect-error: NITPICK-TYPE-046      one line per reported site (B-7c); the SET must match (B-7)
// expect-error-at: 14:9
// env: TZ=Europe/Kyiv       one variable per line, repeatable (TM-120)
// stress: 40                run it that many times, the SAME answer every time
// argv: …
// expect-golden: name       the golden file this test asserts against
// sweep-count: 7304484      the domain a `sweep` must visit (TM-122)
// heap: peak_live <= 64000  a bound on NPK_HEAP_STATS's line; repeatable (V-17)
// cap: 65536 KiB, exit 92   run again under `ulimit -v 65536`; its exit there (V-17)
```

*(The last two since cycle 0.1.4b: `heap:` bounds a field of the runtime's
`heap: allocated=N peak_live=N count=N` line, `allocated`, `peak_live` or
`count`, with `<=` or `>=`, and sets `NPK_HEAP_STATS` for its file and no
other; `cap:` reruns the program under an address-space cap, beside the floor
program as its control. `TESTING.md` V-17 is the rule.)*

*(The example read `7304485` until cycle 0.1.1 — the civil range's size with
its first day one day early, TM-161.)*

**Rule B-5e (TM-122) — a `sweep` member declares its domain and the program
prints what it visited.** `// sweep-count: N`, and the program writes exactly one
line `swept <N>` to stdout; the harness requires the two numbers to be equal. An
exhaustive loop that returns after one iteration exits 0 exactly like one that
ran to the end, so the exit code cannot carry this and the program is made to
testify. The marker is read by the `sweep` stage and by nothing else: absent on
a `sweep` member it is a failure, and present on a member of any other stage it
is a failure too, because there it is an expectation that does nothing (B-5b's
rule applied to a marker that is real but misplaced). *(Since cycle 0.8.4, TM-317, a `golden`
member's too, which passed until then; `expect-golden` outside `golden` is the same failure, and
so is any marker of a run on a file that must not compile.)*

**Rule B-5b (TM-121) — the marker block is contiguous from LINE 1.** It is the
maximal run of marker lines starting at line 1 and ends at the first line that is
not one; the grammar is exact — `//`, one space, a known key, a colon. **A
marker-shaped line below the block is a failure**, named with its file and line,
because a marker that looks real and does nothing is a silent no-op in an
expectation. Two files in this tree carry one in prose, which is how the rule
was found. Indent such a line so it is not marker-shaped.

**Rule B-5c (TM-120) — a test's environment is CONSTRUCTED from `// env:`, never
inherited.** The harness builds each program's environment from a fixed declared
base plus that file's own markers, and passes nothing of its own through.
Otherwise a developer with `TZ` set and CI without it get different verdicts from
the same tree — `probe09_environ_split` exits 39 under `TZ=UTC` — which is what
D-076 and B-4 exist to prevent. **The base is non-empty and that is measured**:
under a genuinely empty environment that probe exits 10, one of its substantive
codes, which is TM-116's failure through a second door.

**Rule B-5d — `expect-error-at` cites a line in its OWN file**, so adding a
header line moves it. The check catches that; the caution is written down because
the fix reads like a mystery otherwise.

**Rule B-6 — assert on codes and exit codes, never on message text.**

**Rule B-7 — unexpected diagnostics fail a test as surely as missing ones**
(D-237): the set of codes a rejection test reports must **equal** the set its
expectations name.

**Rule B-7c (TM-210) — and each code is named once PER SITE it is reported at.**
A refusal's header carries one `expect-error` line for every site a code is
reported at — the compiler's D-332, held by both of its runners since its
landing 82 — because a set of codes cannot see a silent site: a code expected
at two places and reported at one passes B-7, and so does one reported at four
and named once. `harness/stages.py` counts, per code both named and reported,
and names the sites when the count differs; self-check cases 12 and 13
(`TESTING.md` V-14) are its reds. Notes are not sites. Since cycle 0.2.0a.

**Rule B-7b (TM-123) — the `parse` stage asserts the PARSE half, and only that.**
`npkc` has no parse-only mode, so the stage reads the diagnostic's code FAMILY:
`NITPICK-LEX-*` comes from the compiler's `src/frontend/diag_codes.npk` and
`NITPICK-PARSE-*` from `parse_codes.npk`; every other family belongs to a later
phase, so a file reported with one of those **necessarily parsed**. That is what
lets the stage cover the 63 files here that must not compile
<!-- [[sweep: tests_error=63]] --> (60 until cycle 0.7 added `probe26`, `probe26b` and `probe26c`; 58 until cycle 0.6 added `probe25` and `probe25b`; 57 until cycle 0.4.2 added `probe24`; 52 until cycle 0.4.0 added `probe23` and `probe23b` to `probe23e`, whose last two are `MOVE-001`; 47 until cycle 0.4.0b's step 4 re-baselined four defect files to refusals and added `probe03b`; 45 until cycle 0.4.0a, TM-265) — they are
refused at `PARSE-001`, `LEX-004`, `PARSE-002`, `TYPE-007` and `TYPE-032`
(since cycle 0.2.1, `probe20c` … `probe20f`), `TYPE-009`, `TYPE-017`,
`TYPE-046`, `TYPE-079`, `TYPE-080`, `TYPE-084`, `TYPE-087` *(and, since cycle 0.4.0b, 2026-12-17, TM-269: `TYPE-097`, `TYPE-104`, `TYPE-107` and `BORROW-011` -- 23 codes in the 52 files' `expect-error` headers of that day, `PARSE-002` named by none; and `MOVE-001` since cycle 0.4.0)* (`TYPE-047` until
cycle 0.2.0a, whose `probe19` asks `Copy` where it asked `Pod`, TM-211 — this
list kept the old code until cycle 0.2.0), `TYPE-099` and `BORROW-015` (since
cycle 0.4.0a, `probe19b` and `probe10d`), `BORROW-001`, `BORROW-012`,
`RESOLVE-001`, `RESOLVE-002` (since cycle 0.2.0, `probe20b`),
`REACH-002` and `REACH-003`, and every family
after the first three runs only on something that parsed. Re-measured at pin
`2e1cb4a`, cycle 0.4.0a: **165 files = 118 parse cleanly + 45
parse and are refused later + 2 do not parse** (255 files since cycle 1.0 added twenty-two examples and a conformance member, measured at `374cc0bb`: **255 = 192 parse cleanly + 61 parse and are refused later + 2 do not parse** <!-- [[sweep: npk_total=255]] -->; 232 at cycle 0.8, which added a unit, a sweep and four modules under `tests/fixtures/`: 232 = 169 + 61 + 2; 226 files since cycle 0.7.4 added three units, a sweep and a golden, measured at `374cc0bb`: **226 = 163 parse cleanly + 61 parse and are refused later + 2 do not parse**; 221 files since cycle 0.7 added three units, five sweeps and three probes, measured at `374cc0bb`: **221 = 158 parse cleanly + 61 parse and are refused later + 2 do not parse**; 210 files since cycle 0.6 added three units, three sweeps, two probes and a corpus, measured at `374cc0bb`: **210 = 150 parse cleanly + 58 parse and are refused later + 2 do not parse**; 201 files since cycle 0.5 added three of `src/zone/`'s and a unit, measured at `374cc0bb`: **201 = 143 parse cleanly + 56 parse and are refused later + 2 do not parse**; 197 files since cycles 0.4.3 and 0.4.4 added two sweeps, two units and four data modules, measured at `374cc0bb`: **197 = 139 parse cleanly + 56 parse and are refused later + 2 do not parse**; 189 at cycle 0.4.2, whose parsers added three goldens, two units and a probe: 131 + 56 + 2; 183 at cycle 0.4.1, whose printer added two goldens and two units: 126 + 55 + 2; 179 at cycle 0.4.0, whose layout type added three units and five probes: 122 + 55 + 2; 171 files since cycle 0.4.0b's step 4b wrote `case1b` and `case5b`, 169 since its step 4 added `probe03b` and two crossed defect rows, 166 after its one unit; the composition above is the pin's, not re-measured) (re-measured at step 7 of cycle 0.4.0b, 2026-12-17, at `84f79d41`: **171 files = 119 parse cleanly + 50 parse and are refused later + 2 do not parse**, the parse stage's own line, the 52 refused being 50 + 2; `165 = 118 + 45 + 2` was 0.4.0a's, at `2e1cb4a`; `163 = 118 + 43 + 2` at pin `7e91730`
from cycle 0.3.3 until cycle 0.4.0a added two refusal probes, TM-265;
`159 = 114 + 43 + 2` from cycle 0.3.2's
third step until cycle 0.3.3 added the double and its three tests, TM-261,
TM-262; `152 = 107 + 43 + 2` from its second step
until its third added the system zone's seven units, TM-257; `151 = 106 + 43 + 2` from cycle 0.3.2's
first step, which added `tests/unit/generic_instances.npk`, TM-254, until its
second added `probe22`, TM-255; `150 = 105 + 43 + 2` from cycle 0.3.0 until
then; `127 = 90 + 35 + 2` from cycle 0.1.3c until
`tests/unit/civil_total_edges.npk` joined, `128 = 91 + 35 + 2` from then
until cycle 0.2.0b retired the churn pair, TM-214, `126 = 89 + 35 + 2`
until cycle 0.2.0 added `Instant`'s unit, its two refusals and the relay
specimen, `130 = 91 + 37 + 2` until cycle 0.2.1 added `Timestamp`'s two
units and six refusals, `138 = 93 + 43 + 2` until cycle 0.2.2 added the
conversions' two units and two sweeps, `142 = 97 + 43 + 2` until cycle
0.2.3 added the interop's five units, `147 = 102 + 43 + 2` until cycle
0.2.4b added a unit and a probe, and `149 = 104 + 43 + 2` until cycle 0.3.0
added the clocks' unit), and the two
are `probe02d_wide_literal_refused.npk` (LEX-004, PARSE-002) and
`probe14_error_payload_refused.npk` (PARSE-001, TM-147). *(Since compiler
`7e91730`, cycle 0.3.2a, TM-259: `probe02d` is `LEX-004` alone — the
compiler's DEF-164 keeps a refused literal a token, so no `PARSE-002` follows
it — and no file here is refused at `PARSE-002`; the three counts are the
same at both pins.)* It read
`50 = 36 + 13 + 1` for three subcycles after the tree stopped being that size,
which is TM-142; and at `aaffb87`, cycle 0.1.0, it read `66 + 15 + 2`, with 16
files that must not compile and `EMIT-002` in place of `TYPE-046`. The
difference is O-N18 and O-N19 landing (TM-154): three `generic_owning_copy`
files became asserted `TYPE-046` refusals, and `fixed_array_len/case1` stopped
being refused at all. At cycle 0.1.0b it read `83 = 64 + 17 + 2` with 19 that
must not compile; cycle 0.1.0c's seals (TM-156, TM-157) turned `probe15` into a
`TYPE-079` refusal and added four refusal probes and one that runs, which is
the `+ 5` in each of the two sums: `88 = 64 + 22 + 2`, with 24 that must not
compile. Cycle 0.1.1 added three unit tests that run, all three in the first
term — `91 = 67 + 22 + 2` — and the 24 did not move; and cycle 0.1.2 added
three sweeps that run, all three in the first term again — `94 = 70 + 22 + 2`
(TM-166); and cycle 0.1.3 added five that run — two sweeps and three unit
tests — all five in the first term again: `99 = 75 + 22 + 2` (TM-174); and
cycle 0.1.3b added seven — three probes, one that runs and two refused
`TYPE-046`, and four reproductions that compile — so `106 = 80 + 24 + 2`
(TM-177); and cycle 0.1.4 added two that parse cleanly — the civil
cross-oracle's member and the corpus it imports — so `108 = 82 + 24 + 2`
(TM-181); and cycle 0.1.4c's re-pin moved `fixed_move_out/`'s three from the
first term to the second — refused `TYPE-084` — while `probe13d`, refused
`TYPE-047` at the new pin until its accessor named `int64`, stayed in the
first, and it added eight that parse, `fixed_import_scope/`'s seven cases and
their declaring module, one of them refused `RESOLVE-001` — so
`116 = 86 + 28 + 2` (TM-189, TM-190, TM-192); and cycle 0.1.3c added eleven
that parse — six refused, the four `probe16` fixtures and `probe18b` and
`probe19`, and five that run, `probe18` and four unit tests — and moved
`generic_owning_copy/case5` from the first term to the second, refused
`TYPE-017` — so `127 = 90 + 35 + 2` (TM-193 … TM-196).

**AND THE TWO NUMBERS IN THAT PARAGRAPH ARE DIFFERENT SETS** — worth one
sentence, because earlier versions had two sixteens, and before that two
fifteens, in the same position, and read as though one number were being
quoted twice. `tests_error` is *files under `tests/` whose header names an
`expect-error:`*; "parse and are refused later" is *files the parse stage
rooted that produced a non-parse diagnostic*, whatever their header says. At
`aaffb87` the second set held one file the first did not —
`fixed_array_len/case1`, refused `EMIT-002` with no marker because it was
exempt — so 16 and 15 overlapped in fourteen. At `c3bdae2` that file compiles,
and the second set is exactly the first minus its two files that do not parse
at all: **19 = 17 + 2**, and **24 = 22 + 2** at cycle 0.1.0c, whose five new
refusals are in both sets — and **26 = 24 + 2** at cycle 0.1.3b, whose two
are in both as well — and **30 = 28 + 2** at cycle 0.1.4c, whose four new
refusals, three `TYPE-084` and one `RESOLVE-001`, are in both too. **Ask
what was counted, not who miscounted.**

**Rule B-8 — the harness is itself tested.** A self-check feeds it wrong
expectations and requires it to report every one as a failure. A suite that
only ever agrees with what it is handed reports green while checking nothing.
It runs **first** in every full invocation and its failure is fatal
(`TESTING.md` V-14, V-15).

**Rule B-9 — the `sweep` stage is separable but not optional.** The exhaustive
calendar round trip (`CALENDAR.md` §5) takes seconds, not minutes, so it runs on
every full invocation; `--quick` skips it **with a loud line**, and nothing is
concluded from a `--quick` run. *(Measured at cycle 0.1.2, when the stage got
its members: the three civil sweeps cost **4.5 s** together on a full
invocation — 2.1 + 1.9 + 0.5 s, both legs, compile included, the harness's own
per-unit figures — against a 30 s threshold `meta/roadmap/done/0.1/0.1.2.md` §6 set
in advance. That measurement is what "seconds, not minutes" now rests on.)*
*(Measured at cycle 0.1.3, when the ordinal and ISO week members joined: the
five sweeps cost **16.5 s** together on a full invocation — 2.7 + 1.9 + 7.9 +
0.5 + 3.5 s for `every_civil_date`, `every_day_number`, `every_iso_week_date`,
`every_month_length` and `every_ordinal_date`, both legs, compile included, the
harness's own per-unit figures — against a 30 s threshold
`meta/roadmap/done/0.1/0.1.3.md` §8 set in advance. The ISO week member is the long
pole: about ten evaluations of Hinnant's formula per date, by design.)*
*(Measured at cycle 0.1.4, when the civil cross-oracle joined: the six sweeps
cost **22.2 s** together on a full invocation — 2.8 + 2.0 + 8.0 + 0.5 + 5.4 +
3.5 s for `every_civil_date`, `every_day_number`, `every_iso_week_date`,
`every_month_length`, `every_oracle_date` and `every_ordinal_date`, both legs,
compile included, the harness's own per-unit figures — against a 30 s
threshold `meta/roadmap/done/0.1/0.1.4.md` §8 set in advance.)*
*(Measured at cycle 0.1.5's planning, compiler `c970483`, the same six: **22.5
s** — 2.8 + 2.0 + 8.1 + 0.5 + 5.5 + 3.6 s — so the threshold holds with 7.5 s
to spare, and neither it nor the stage changes at the close. **The next member
is the one that crosses it**: cycle 0.2.2's round trip over every second of
512 days, about 44 million cases, whose plan measures it before it lands and
chooses — the stage whole and this rule amended to its measured cost, the
member's −O2 leg over a sample, or its domain split across the two legs — with
the first the default if the stage stays under 60 s. `meta/roadmap/done/0.2/README.md`
carries it.)*
*(Measured at cycle 0.2.2's planning, compiler `5fbaf4a`, when the round trip's
two members joined: the eight sweeps cost **43.3 s** together on a full
invocation — 2.9 + 5.3 + 2.1 + 8.1 + 0.6 + 5.6 + 3.6 + 15.1 s for
`every_civil_date`, `every_day_boundary`, `every_day_number`,
`every_iso_week_date`, `every_month_length`, `every_oracle_date`,
`every_ordinal_date` and `every_sampled_second`, both legs, compile included,
the harness's own per-unit figures. Over the 30 s threshold and under the note
above's 60 s, so the stage stays whole — that note's default — and this rule
is amended to its cost (TM-224): **the threshold is 60 s from here**, and the
member that would take the stage past it chooses, measured before it lands,
between its −O2 leg over a sample and its domain split across the two legs.
"Seconds, not minutes" still holds.)*

*(Measured at cycle 0.4.3, compiler `374cc0bb`, when the formats' round trip joined: its
two members cost 4.8 and 2.6 s, both legs, compile included, and the ten together
26.3 s, on the machine of that day.)*

*(Measured at cycle 0.8.4, when the rule above had been passed by and nobody had noticed: cycles
0.6 and 0.7 added nine members and the nineteen cost **121.7 s** together at cycle 0.7.4, both legs,
compile included, the harness's own figures; the three longest are the zones', `every_zone_distance`
25.3, `every_zone_rounding` 20.1 and `every_zone_step` 11.1. **The stage stays whole** (TM-317). What the threshold
was for is a run nobody skips, and the whole of one is about nine minutes, which CI and a push both bear. So the
threshold is **180 s** from here, the harness prints the stage's sum beside it, and a run past it
says so. The choice for the member that passes it is as it was. "Seconds, not minutes" no longer
holds of the stage, and does of each member.)*

**Rule B-9b (TM-125) — no CI workflow may pass `--quick`**, and O-X5 is settled
that way. The argument is not that the sweeps are cheap — they are, and that
would stop being an argument the moment one got slow, which is exactly when
somebody would reach for the flag. It is what the sweeps ARE: `TESTING.md` V-2
makes the exhaustive gate *the* gate, and V-3 calls the civil sweep the
strongest statement this library makes, so a CI run that skipped it would be a
CI run that concluded nothing. **It is enforced by shape rather than by
policy**: a `--quick` run announces twice that it concludes nothing, emits a
`SKIP` line per skipped entry through the same report object as every other
verdict — so the transcript and the summary cannot disagree about what ran — and
**refuses to print the unqualified word `GREEN`**.

---

## 4. Dependencies

**Rule B-10 (TM-027).** `ntime` depends on the language, its prelude, and
nothing else.
`[dependencies]` is empty and stays empty until a decision says otherwise.

Specifically and deliberately:

- **not the compiler's `src/`** — reaching into a compiler's internals for a
  growable array couples this library's correctness to a file whose own header
  says it exists for the compiler's tables.
- **not the compiler's `lib/`** — `lib/nsys.npk` and friends are on their way
  out of that repository into an `nlibc` sibling, so importing them today is
  importing a path that is scheduled to change. The four syscall numbers
  `ntime` needs are x86-64 ABI facts and are declared in `src/host/sys.npk`
  with the same shape `nsys` uses. *(Cycle 0.3.0, TM-248: the clocks' two,
  `clock_gettime` 228 and `clock_getres` 229, are private `fixed int64`s in
  `src/host/host.npk`, each with its source — the compiler's runtime at the
  pin and the kernel's table — and no header; a file of their own is cycle
  0.3.2's to choose, when its syscalls join them.)*
- **not `nitpick-parse`**, even though the two overlap on datetime scanning —
  `nparse`'s TOML plugin needs the four TOML datetime types and `ntime` is
  where they belong. Recorded as O-X1 and resolvable when dependency
  resolution lands; until then each library carries its own, and the *test
  vectors* are shared by being committed in both.
- **not `/usr/share/zoneinfo`, not `libc`, not any system database**
  (TM-007; `ZONE_MODEL.md` §1).

**Rule B-11.** The prelude is fair game and is used heavily: `Duration`,
`Ordering`, the derivable traits, the named errnos, `environ`, `read_file`,
and the trap error identities. Every module has it bound with no import.

---

## 5. Storage primitives

**Rule B-12 (TM-005).** `ntime` declares its own storage primitives, in
`src/core/`:

- **`Vec<T>`** — `{ hidden wild T->:items; sealed limit<ListLen> int64:count;
  sealed limit<ListLen> int64:cap; hidden string[0]:move_only; }` — the fourth
  field since cycle 0.1.3c, zero bytes, and what makes a `Vec` move-only
  (TM-193, `SAFETY.md` S-18g) — the compiler's `List<T>` in shape
  because that shape is right and has been exercised across twenty-two
  families, and **ours** because a library must not import a compiler's
  internals (B-10). *(The qualifiers are cycle 0.1.0c's, TM-156, and the
  prelude `List`'s own — the compiler's D-313, D-314 and D-308: `items` is
  touched by nothing outside `vec`, the two lengths are read anywhere and
  written only there, and each length is checked against the prelude's
  `ListLen` after every write. Until then the shape read `{ wild T->:items;
  int64:count; int64:cap; }`.)* *(Since cycle 0.2.0b the type is `Vec<T:
  Copy>` and every function over it states the bound — an owning element is
  refused where it is written (TM-214, `SAFETY.md` S-18d). The fields are
  unchanged.)*
- **`Bytes`** — `{ hidden buffer:body; sealed limit<ListLen> int64:len; }`
  since cycle 0.1.3c (TM-195; from 0.1.0c, TM-156, `body` was sealed and not
  hidden, because its `cap` was read across modules — `bytes_capacity` reads
  it now) — an owning byte sink over `buffer`, with `push`, `extend`,
  `extend_str`, `put_uint` (decimal, allocation-free) and `take` — an owned
  copy since cycle 0.1.4b, a view before it (`SAFETY.md` S-18f). Every
  formatter writes into one. It exists because `string_concat` allocates per
  call and formatting a million rows should allocate once — the compiler
  measured exactly that shape as quadratic in `npkg`'s first full run,
  seventeen minutes of fifty-six spent in the kernel.
- **`limits.npk`** — every named bound in one file.

**Rule B-13 — `ntime` declares no other container.** In particular no hash map:
the zone lookup is a binary search over a sorted index (`ZONE_MODEL.md` Z-9),
which at 598 entries beats a hash and has one invariant instead of four.

---

## 6. Modules, files, and imports

**Rule B-14.** One module per file, and **a file's `mod:` name must equal its
basename** — the loader reports `NITPICK-RESOLVE-012` at line 1 otherwise, and names
both. *(Measured at `374cc0bb`, cycle 0.8.4. It said `NITPICK-RESOLVE-005` until then, which is
the code for a file that is not there.)*

**Rule B-15 (amended at cycle 0.1.3 — TM-176).** A public name is the one its
specification gives it. A family of functions over one type shares that type's
prefix — `vec_` and `bytes_` today, and the `timestamp_`, `period_` and `zone_`
families `SPAN_MODEL.md` and `ZONE_MODEL.md` name — and a function named for
what it computes carries none: `civil_date`, `date_to_days`, `weekday`,
`iso_week_year` (`CALENDAR.md` C-7 … C-15). **`host_` is the one MODULE
prefix, and deliberately so**: it marks the impure module at every call site
(TM-018, `SAFETY.md` S-10). A `pub struct` takes PascalCase (`Timestamp`,
`CivilDate`, `ZonedDateTime`, `Vec`, `Bytes`); constants are `SCREAMING_SNAKE`
and, where they are named bounds, carry the LIBRARY's prefix `NTIME_` rather
than a module's, because `src/core/limits.npk` owns them for the whole library
(`check_constants_named`). The review point for a new public name is the
umbrella's one line per name (B-16), where a name becomes a MAJOR version to
take away (TM-013).

*(Amended at cycle 0.1.3, TM-176. The rule read: "Public names carry **their
module's** short prefix and nothing else carries it: `vec_`, `bytes_`, `cal_`,
`span_`, `zone_`, `fmt_`, `host_`", and its note promised a
`check_public_prefix` "at cycle 0.1, when `src/cal/` gives it a second
directory to be right about". By cycle 0.1.2 `cal` had shipped eight public
functions and not one carried `cal_` — they carry the names `CALENDAR.md`
gives them — and three of the six model documents name their functions for
what they compute rather than for their module. The rule was followed by
`host_` and by the `Vec` and `Bytes` families and by nothing else; the check
was never scheduled, and would have failed on its first run against the
specifications it was meant to hold the code to. Both are withdrawn: the rule
now says what the specifications do.)*

*(The list read `cal_`, `span_`, `zone_`, `fmt_`, `host_` — one entry per
directory that existed when it was written — and `src/core/` then shipped
`vec_*`, `bytes_*` and `NTIME_*` and no `core_` at all. The rule was not
amended and nothing checks it, so it quietly became a rule about five of the
six layers. **The prefix is the MODULE's and not the directory's**, which is
the sentence that makes `vec_`/`bytes_` correct rather than exceptions: `core/`
holds three modules and each carries its own. Nothing checks B-15 today; a
`check_public_prefix` is cycle 0.1's, when `src/cal/` gives it a second
directory to be right about.)* *(That check was withdrawn with the rule's old
text at cycle 0.1.3 — TM-176, the note above — and nothing is owed.)*

**Rule B-16 — imports are relative today.** Until dependency roots are
populated (§1), every internal import is `use "./x.npk".*;` or
`use "../y/z.npk".*;`, and a consumer imports `ntime` by a relative path to
`src/lib.npk`, which is the umbrella: it `pub use`s the public surface so a
consumer writes one import.

> **`use` is not transitive** (`MODULE_REFERENCE.md` §2.3), so `src/lib.npk`
> re-exports deliberately — which is a feature: the public surface is a list in
> one file a reviewer can read.

**Rule B-17 — the layering, and the direction of every arrow.**

```
        fmt  ──►  zone  ──►  span  ──►  cal  ──►  core
         │                     │         │          ▲
         └─────────────────────┴─────────┴──────────┘

        host ──►  span (for the readings' types and their constructors)
             ──►  zone (for the name lookup)
             ──►  cal  (for the range check)
             ──►  core
```

`core` depends on nothing. **Nothing depends on `host`** except `src/lib.npk`
and an application — which is `SAFETY.md` §3's purity boundary expressed as a
layering rule, and `check_layering` enforces it.

*(Cycle 0.3.0, TM-247: `host` → `span` is drawn. `host_now_instant` and
`host_now_boot` return `Instant`s and `host_now_utc` a `Timestamp`, both types'
fields are sealed (TM-215, TM-219), and only `span`'s constructors build them.
`span` is pure, so the arrow costs the purity boundary nothing: it still points
one way, into `host`'s callees. Until then `host` reached `zone`, `cal` and
`core` alone, and `check_layering` refused the arrow — five findings over the
module, one per `use` of `span`.)* *(Cycle 0.3.2, TM-256: `host` → `zone` stays
drawn and is not taken. `host_system_zone` answers the zone's NAME, and the
lookup is the caller's, `zone_by_name` at cycle 0.6, so a program that reads a
clock owes no zone arm; "for the name lookup" names what `host` does not do.)*
*(Cycle 0.3.3, TM-260: the test host, `tests/double/`, stands in for `host`,
and its imports are read as `host`'s are — the four arrows above, `host`
itself, or another file of the double, and nothing else. `check_layering`
reads that directory beside `src/`, and no other of `tests/`.)*

A `use` cycle is legal in the language (D-086) and is still a decomposition
mistake; `ntime`'s layers are acyclic and the harness says so.

---

## 7. Reserved words that will bite

The compiler's list, filtered to the ones a date library reaches for. Each of
these reads like an ordinary local name and is not:

| Wanted as a name | Actually |
|---|---|
| `unit` | the unit-declaration keyword — and "unit" is what a rounding granularity wants to be called |
| `end` | the `when`/`then`/`end` terminator — and "end" is what a range's upper bound wants to be called |
| `in` | the `for … in` keyword |
| `on` | a keyword — `Zone?:on = …` does not parse |
| `limit` | the verification keyword — and "limit" is what a range bound wants to be called |
| `move`, `drop`, `pass`, `fail`, `relay`, `give`, `pick`, `fall` | keywords |
| `error` | the declaration keyword; `Result`'s field is `.err` |
| `buffer`, `raw` | type and keyword |
| `any`, `as`, `with`, `where`, `is`, `is_err`, `never`, `fails`, `defaults` | keywords |
| `fixed` | the immutability keyword — and "fixed offset" is this library's own term |
| `range` | the builtin generic type name |
| `mod` | the module keyword — and "mod" is what a modulus wants to be called |
| `Ordering` | the prelude's enum (which we want, and must not shadow) |
| `old`, `result`, `pure` | **VERIFICATION keywords** (D-221) — and the first two are the natural names for a value being replaced and for a computed answer |
| `prove`, `assert_static`, `requires`, `ensures`, `acquires`, `gives`, `invariant` | the rest of the same production |
| `decreases`, `unbounded` | **the loop clause's two words** (D-304), in the same production since compiler `c3bdae2` — and "unbounded" is what an open range wants to be called (TM-151) |
| `sealed`, `hidden` | **field qualifiers** (D-313, D-314) since compiler `c3bdae2` — and "hidden" is what a flag wants to be called |
| `uid`, `gid`, `pid`, `tid`, `fd`, `thread`, `cfg`, `arena` | **refused as local names**, `NITPICK-PARSE-002` at the declaration — measured at pin `5fbaf4a` (cycle 0.3.2), each by declaring `int64:<name> = 1i64;`, with `ppid` compiling beside them. The first two are what a user namespace's maps want: `probe22` and the system zone's unit write `me` and `mg`; `fd` is the prelude's descriptor type *(`NITPICK-PARSE-001` at the NAME since pin `2e1cb4a`, cycle 0.4.0a — the note below)* |

**Rule B-18 (TM-130) — the ten `VerificationKeyword` spellings are reserved as
ordinary names, and the diagnostic will not tell you.** Measured one at a time
at pin `0dfddac`, by declaring `int64:<name> = 1i64;`: **all ten refused, 10 of
10** — `prove`, `assert_static`, `requires`, `ensures`, `acquires`, `gives`,
`invariant`, `old`, `result`, `pure`. `old`'s token is `KwOld` and `result`'s
is `KwResultValue`; the compiler's D-221 added the last three at its 1.5.1 and
renamed two locals and a field in its own tree to make room.

> **At compiler `c3bdae2` (cycle 0.1.0b, TM-151) the production has TWELVE.**
> D-304 added `decreases` and `unbounded`, and the same measurement — declaring
> `int64:<name> = 1i64;` — refuses each, `NITPICK-PARSE-002` at the
> declaration, with a local named `measure` compiling beside them as the
> control. The field qualifiers `sealed` and `hidden` (D-313, D-314) are not in
> this production and are refused the same way; §7's table carries all four.

**`old` and `result` are the two that will actually bite here, and this
library's own documents invite them.** `0.0.4.md` §2's API table writes
`ensures v.count == old(v.count)` and `VERIFICATION.md` P-3 writes
`ensures (result.year >= YEAR_MIN …)`, so a reader meets both **as things to
write** — in the contract comments every cycle from 0.0.4 is required to
produce — with nothing anywhere saying they cannot also be locals.

**And it fails where you did not write it**, exactly as `stack` does:
`T:old = move(v.items[i]);` gives

    NITPICK-PARSE-001 …:47:6:  expected `;`, found `:`
    NITPICK-PARSE-001 …:47:28: expected `;`, found `)`

pointing at the **colon** and at a closing paren, so it reads as punctuation
trouble rather than as a name. Cycle 0.0.4 met it in
`tests/probe/probe12b_set_overwrite_drop.npk`.

> **At compiler `2e1cb4a` (cycle 0.4.0a, TM-265) THE DIAGNOSTIC TELLS YOU.** A
> local declared `T:<keyword>` is `NITPICK-PARSE-001` at the NAME — *"expected
> a name: `old` is a keyword and cannot name a binding, a parameter, a field
> or a variant"* — where it was `NITPICK-PARSE-002`, *"expected an
> expression"*, at the declaration's type (the compiler's DEF-258 and DEF-259,
> landing 136). Measured by declaring `int64:<name> = 1i64;` for every keyword
> of the table and the rule above, at both pins: each is `PARSE-001` at the
> name at `2e1cb4a` but `result`, which is `PARSE-002` at the declaration at
> both, and `Ordering`, `ppid` and `measure` compile at both. `int64:old =
> move(s[0i64]);` reports the name first, and the report after it is its
> use's. The table and the rule stand as what to avoid; what the compiler says
> is what moved.

The names this library uses instead, fixed here so they are used consistently:
**`gran`** for a rounding granularity, **`hi`** and **`lo`** for range bounds,
**`rem`** for a modulus result, **`zone_off`** for a fixed offset in seconds,
**`bound`** for a limit, **`src`** for an input byte slice, **`sink`** for an
output `Bytes`, **`outgoing`** for a value being replaced, and **`answer`** for
a computed result.

---

## 8. Three more shapes that are not what a C or Rust habit expects

- **Adjacent string literals do not concatenate.** `"a" "b"` is two literals; a
  long format is built with `Bytes`.
- **`discard(expr);` takes parentheses; `defer { … }` takes no trailing
  semicolon.**
- **Struct/trait/impl/function declarations end `};`. Control-flow blocks do
  not.**

---

## 9. Open items

- **O-B1 — when `npkg` can build a library.** Gated on O-N1. Neither
  `target = "library"` nor dependency-root population is on the compiler's 1.5
  or 1.6 map, so this is a request to be made, not a date to wait for. **Two
  items ride on it**: B-4c's per-file dispatch, and TM-117's separate
  compilation — the second is a `npkc` feature rather than an `npkg` one.
