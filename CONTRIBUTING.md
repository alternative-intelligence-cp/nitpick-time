# Contributing

`ntime` is planned before it is written, and the plan is in the repository.
That is unusual and it is deliberate: the specifications catch design mistakes
that would otherwise be found by writing the wrong code twice.

**Where it stands:** cycle 0.3, the host boundary, is closed (2026-10-15) —
the clocks, the purity boundary's instruments, the system zone, the adoption
of compiler `7e91730` and the double — as cycle 0.2, instants and timestamps,
is (2026-10-02), and cycle 0.1, the civil calendar (2026-09-26); cycle 0.4,
formatting and parsing, is in progress, its three adoptions of newer
compilers, the layout type, the printer, the parsers and the round trip done.
`src/core/` and `src/cal/` are real, `src/span/` holds `Instant` since cycle
0.2.0, `Timestamp` since 0.2.1, the conversions between a `Timestamp` and its
civil reading since 0.2.2, and the `Duration` interop since 0.2.3, and
`src/host/` the clocks since 0.3.0 and the system zone since 0.3.2, and
`tests/double/` its double since 0.3.3, and `src/fmt/` the layout type since
0.4.0, the printer since 0.4.1 and the parsers since 0.4.2, and `src/zone/` the
time-zone tables since 0.5, which `tools/gen_tzdb.py` writes: never edit
`src/zone/tzdb.npk` or `version.npk`. The lookup and zoned time are there since 0.6.
`harness/run.py` is the runner, and it proves first, on every full run, that it
can fail (`meta/specs/TESTING.md` V-14, V-15). *(This paragraph described cycle
0.0.1's skeleton — "no self-check yet" — until cycle 0.1.5, said the cycle
"is in its close" between the close's two halves, said cycle 0.3 "is next"
until cycle 0.3.0, its first subcycle alone done until cycle 0.3.1,
its first two until cycle 0.3.2, its first three until cycle 0.3.3 —
which left out 0.3.2a — and its first five until cycle 0.3.4, the close;
and said cycle 0.4 "is next" until cycle 0.4.0a.)*

## Before you write anything

Read, in this order:

1. `meta/specs/SAFETY.md` — the constraints
2. `meta/specs/TIME_MODEL.md` — the type set, and why each distinction exists
3. `meta/DECISIONS.md` — why things are the way they are
4. `meta/roadmap/ROADMAP.md`, then the current cycle's `README.md`

## The shape of a change

**Every change belongs to a subcycle.** The current cycle's `README.md` has the
checklist; a change that is not on it either goes on it or is a finding to be
recorded first.

**A specification change is a decision.** If your change requires the library
to behave differently from what `meta/specs/` says, the specification is
amended and a numbered decision recorded in `meta/DECISIONS.md`, **in the same
commit**. A settled decision's text is never rewritten — supersede it.

**Every change is green under the full harness.** `--only` and `--quick` are
for iterating and never for concluding; nothing is committed on the strength of
a filtered run.

## The six things that will surprise you

The first four are design. **The last two were measured** by cycle 0.0.0's
probes, against the real compiler, and each one falsified something a document
had asserted — which is why they are here rather than in a specification only.

1. **Every identity a reachable `fail` site raises becomes a mandatory `pick`
   arm in every consuming program's `failsafe`** — public or private, named by
   its module; a declaration nothing raises costs nothing. *(It read "Every
   public `error:` this library declares" until 2026-09-27 — the ecosystem
   audit's EC3, TM-213.)* The language enforces it and
   forgetting one is a compile error. The budget is three, it is a ceiling, and
   adding a fourth is a major version. A distinction the *caller* cares about
   rides as a field on the returned value, not as a new error.

2. **Only `src/host/` may touch the machine.** Everything else is a pure
   function of its arguments — no clock, no syscall, no environment. That is
   what makes the library reproducible and testable to the nanosecond without a
   double, and `check_purity` fails the build if it stops being true.

3. **There is no format string, and there never will be.** No `strftime`, no
   `layout_from_pattern("%Y-%m-%d")`. A layout is a typed value the compiler
   checks. The temptation to add the convenience is obvious, which is why
   `check_no_format_string` is on the harness's list, live since cycle 0.4.0: a
   function in `src/` outside `src/host/` that is given a text copies it or
   reads its length, and anything else it does with that text fails the build. A
   parser in `src/fmt/` may read the text it is there to parse, and nothing else.
   It does not see a copy read back, or a text inside a `Bytes` or a struct, so review still looks
   (`meta/specs/TESTING.md` §2).

4. **Calendar arithmetic is not associative and not invertible**, on purpose.
   `2026-01-31 + 1 month + 1 month` is not `+ 2 months`, and
   `+ 1 month − 1 month` does not return to the start. `SPAN_MODEL.md` §3 has
   the worked examples. Do not "fix" it — every alternative trades one surprise
   for a worse one, and this one is written down.

5. **`exit 0` does not mean nothing leaked, and `Vec<T>` is not
   bounds-checked.** Two measurements, one lesson: *the guarantee attaches to
   something narrower than the word suggests.* D-151 watches **`wild`**
   allocations only, so a `Vec<string>` whose block is freed and whose elements
   are not retains its elements — 125 MiB over two million of them — **and
   exits 0** (TM-106). And the bounds check attaches to the **type**: slices,
   arrays and simd lanes trap, **a bare pointer does not**, and `Vec<T>.items`
   and `Bytes`' body are both reached as one (TM-108). So every accessor lays a
   length-carrying `#wild_slice` over the live count and indexes that, which
   puts the compiler's own bounds guard back — one unsigned compare, so
   `0 <= i` as well as `i < count` (TM-129, `meta/specs/SAFETY.md` S-17c). An
   index from a narrower signed field can be negative, and a hand-written
   `i < count` accepts it. *(Until cycle 0.1.5 this said every accessor checks
   its index "in code", the design TM-129 replaced at cycle 0.0.4.)*

6. **`npkc` exiting 0 is not "this program is well-formed".** It accepted a
   root file with `main` and no `failsafe` at exit 0, emitting IR whose trap
   paths called a `@npk_failsafe` nothing defined; only the linker refused it
   (TM-112, and `tests/probe/defect/missing_failsafe/` is the reproduction).
   The compiler has since fixed that particular case, and **the habit outlives
   it**: pair every exit code with the artefact it should have produced. A
   status that disagrees with an artefact is the tell.

## Tests

- **Expectations live in the test file**, as markers, and assert on codes and
  exit codes — never on message text.
- **A negative test with no expectation is a failing test.** And so is a test
  with **no marker at all**: `harness/run.py` partitions the tree and an
  uncovered `.npk` under `tests/` is a finding, not a silence (TM-115). Three
  files sat outside that sweep for two days and were exactly the three whose
  expectations had gone stale.
- **Every sweep prints its denominator.** A sweep that matched nothing and a
  sweep that opened nothing produce the same output otherwise, so the count of
  files opened is part of the result.
- **A test with a PRECONDITION says so in its header and exits a code no
  substantive assertion in that file uses** (TM-116). Otherwise an unmet
  precondition arrives dressed as a verdict, and a verdict is believed.
- **Unexpected diagnostics fail a test as surely as missing ones.**
- **Where a property can be checked over its whole domain, it is** — the civil
  round trip covers every day in the supported range, not a sample.
- **Every test of a `src/host/` function runs forty times**, not once
  (`meta/specs/TESTING.md` V-11; *"anything that reads a clock"* until cycle
  0.3.3, TM-262 — the documents audit's TA-4).
- **A red under stress is a stop sign, never a retry.**

## Compiler defects

You will find them; the library is written against a compiler that is itself
under construction. **Record the reproduction, stop, and raise it in the
compiler repository.** Do not work around it in library code: a workaround
buried here outlives the bug, is never removed, and is indefensible at
verification time.

## Style

Match the surrounding code. A public name is the one its specification gives
it: a family of functions over one type shares the type's prefix (`vec_`,
`bytes_`, `timestamp_`, `period_`, `zone_`), a function named for what it
computes carries none (`date_to_days`, `weekday`), and `host_` is the one
module prefix, because it marks the impure module (`meta/specs/BUILD.md` B-15,
amended at cycle 0.1.3); types are PascalCase; constants are SCREAMING_SNAKE.
`meta/specs/BUILD.md` §7 lists the reserved words that read like ordinary names
and the substitutes this library uses instead — use those, so the tree is
consistent.

**And one that is not in that table: `stack`.** It is a memory qualifier beside
`wild`, it is the natural name for a parser local, and it does not fail where
you wrote it — `PARSE-002` at the declaration, then *"this `{` is never
closed"* pointing at `main`'s closing brace. It reads as a brace imbalance
dozens of lines away and gets bisected as one; a sibling library lost about an
hour to it. If a parse error claims an unclosed brace and the braces balance,
look for a local named after a qualifier before you touch the braces. *(Since
compiler `2e1cb4a` the declaration's own report names it: `NITPICK-PARSE-001`
at the name, "`stack` is a keyword and cannot name a binding" — the
compiler's DEF-259; cycle 0.4.0a, TM-265.)*
