# Design decisions

Every settled design decision for `ntime`, with the reasoning, the alternatives
that were considered, and the date. **This is the file to read when something
in the specifications looks unusual**, because it is recorded why.

Referenced as `TM-nnn` from the specifications. `D-nnn` in those documents
refers to the **compiler's** `meta/specs/DECISIONS.md`; those are language
decisions and are not ours to amend.

**Rule: a settled decision's text is never rewritten.** A decision that turns
out to be wrong is superseded by a new one that says so and says why; the old
text stays, dated, because it records what was true when it was made. This is
the compiler's D-085/D-202 pattern.

**Numbering is allocation order, grouped by the batch that settled it.**
TM-001 … TM-030 are the founding batch, written with the specification set and
organised below by area. Later batches are appended whole with their own
heading, because a batch ratified together is a unit — the compiler's own
shape, where D-194 … D-200 and D-201 … D-209 are batches, not areas.

---

## Foundations

### TM-001 — the library is `ntime`; the repository is `nitpick-time`
**2026-09-03.** The module prefix, every public symbol's prefix, and the
eventual package name are `ntime`, matching the ecosystem's `n`-prefix
convention (`nfs`, `nproc`, `nio`, `nsys`, `ntui`). The repository keeps the
longer name because a repository name is a search term and `ntime` alone is
not one.

*Alternatives:* `time` (collides with a user's own module of that name, and
breaks a convention every other library follows); `nitpick_time` (verbose at
every import site).

### TM-002 — the specifications are the authority
**2026-09-03.** Code that disagrees with `meta/specs/` is a defect in the code.
A specification that is wrong is amended by a decision recorded here, never by
editing the text and moving on. The compiler's own cycle notes record the same
finding repeatedly — the compiler and the thing that describes it have to be
diffed, because reading either alone never reveals the gap — and
`TESTING.md` §2's checks are that diff, applied here.

### TM-003 — `harness/` builds and tests `ntime` until `npkg` can
**2026-09-03.** Measured at the compiler's 1.5.0: `npkg build` is the
compiler's own bootstrap ladder with no generic-project path, and
`[dependencies]` is parsed but the loader's dependency-root list is created
empty and never populated, so cross-repository imports do not resolve. A Python
harness drives `npkc`, `llc` and `ld.lld` directly, mirroring
`bootstrap/harness/`'s relationship to `npkg`, and retires the same way — both
running side by side with a parity check before the older is removed.

*Not a dependency violation:* zero-dependency governs the artifact, not the
workbench (the compiler's `ORCHESTRATION.md` §6 says so in as many words).

### TM-004 — the prelude's `Duration` is the one exact span type
**2026-09-03.** `ntime` uses `Duration` from `src/prelude/prelude.npk` —
`{ int64:ns }`, ±292.277 years — and declares no span type of its own for exact
time. It adds constructors (`duration_mins`, `duration_hours`, `duration_days`,
`duration_weeks`) and nothing else.

*Reasoning:* it is the ecosystem's one span type. D-176 makes it what every
deadline takes; every `Reader`/`Writer` method takes it; `sleep` takes it. A
second one would immediately become the type everybody converts to and from,
and the conversion would be the bug.

*The cost, accepted and stated:* `Duration`'s ±292 years does not cover the
library's ±9999-year civil range. `TIME_MODEL.md` §8 handles it by making
`timestamp_since` **fail** `ETimeValue`/`Overflow` past the range rather than
saturating, and by offering `timestamp_until` in calendar units — a different
*operation*, not a different span type.

*Alternatives:* an `ntime`-local wide duration in `int128` nanoseconds
(rejected: two span types, and every API taking a deadline would need the
narrow one anyway); a duration in seconds-plus-nanos like `Timestamp`
(rejected for the same reason, plus it would not be the type `sleep` takes).

### TM-005 — `ntime` declares its own storage primitives
**2026-09-03.** `Vec<T>`, `Bytes` and the named limits live in `src/core/` and
are ours. The compiler's `List<T>` is not imported: it is a compiler internal
whose own header says it exists for the compiler's tables, and reaching into
another project's `src/` couples this library's correctness to a file that is
not a published interface. `Vec<T>` is `List<T>`'s shape, deliberately, because
that shape is right and has been exercised across twenty-two families.

### TM-006 — UTC without leap seconds
**2026-09-03.** Every day is exactly 86 400 seconds; `Timestamp ↔ civil` is a
pure bijection; the library models no leap seconds and carries no leap table.
This is the POSIX `time_t` model.

*Reasoning:*
1. **It is what the machine provides.** `CLOCK_REALTIME` is stepped or smeared
   by NTP, and there is no interface through which this library could obtain
   true TAI — so a leap table would describe a scale the clock is not on.
2. **A leap table expires.** Leap seconds are announced about six months ahead.
   A compiled-in table would be a second dataset with a shorter shelf life than
   the tzdb, and a program built today would be *wrong* about a leap second
   announced tomorrow — worse than the one-second approximation it replaced.
3. **It would break purity.** With a table, `Timestamp → civil` stops being a
   pure function of the timestamp and becomes a function of the table's
   version, taking the whole library out of TM-018's rule.

*The residue, stated rather than hidden:* a `Duration` between two timestamps
straddling a leap second is short by one second against true elapsed SI time —
at most 27 seconds over the whole era since 1972. Anything needing SI-exact
elapsed time uses `Instant`, which is unaffected, **which is itself an argument
for TM-010's split.**

*Alternatives:* a compiled leap table (rejected above); TAI as a separate scale
with conversion (rejected: the conversion needs the same expiring table, and
nothing can produce a TAI reading on this platform anyway).

### TM-007 — the time-zone database is compiled in from a pinned release
**2026-09-03.** `ntime` generates its zone tables from a named IANA release and
commits them as Nitpick source. It does not read `/usr/share/zoneinfo`, does
not parse TZif at run time, and does not consult `$TZ` unless a program asks
(TM-019).

*Reasoning, in order of weight:*
1. **A TZif reader is an untrusted-input binary parser** inside a library whose
   claim is that it has none.
2. **Its answers would depend on machine state**, so the same program on two
   machines would disagree about what time it is — which takes the library out
   of TM-018's purity rule and makes every zoned test a test of the machine it
   ran on.
3. **The ecosystem has answered the analogous question twice already**: the
   compiler generates and commits its builtin and flag tables; `ntui` refused
   terminfo (T-003) and generates its Unicode tables (T-021). A third answer
   here would be an inconsistency, not a nuance.
4. **The size objection does not survive measurement.** Measured on the
   workbench against tzdata 2026c: 447 canonical zones, 26 838 transitions,
   2 484 local-time types — **≈ 348 KiB** in the representation
   `ZONE_MODEL.md` §3 specifies. That is a decision made against a number
   rather than a fear.

*The cost, stated:* the tzdb changes several times a year, and a program built
with release *R* believes *R* until it is rebuilt. TM-028 is the answer for
software where that is not acceptable, and it is deliberately not the default.

*Alternatives:* read the system database (rejected above); ship a subset of
zones (rejected: a build-configuration knob the ecosystem does not have, and
348 KiB does not justify one — though `ZONE_MODEL.md` O-Z1 keeps the question
open until 0.5 measures the real emitted size).

### TM-008 — Linux on x86-64 only, at 1.0
**2026-09-03.** `src/host/` is Linux syscalls with Linux numbers. Everything
outside it is platform-independent by construction (TM-018), so a port is a
rewrite of one module — but it is a cycle with its own decision rather than
something left half-done behind a conditional. `aarch64` Linux is the first
port to consider: the numbers differ, the structures do not.

*(2027-01-01, cycle 0.8.4: and one call is not there to renumber. `aarch64` has no `readlink`, and
`readlinkat` is what it has: `COMPAT.md` K-1.)*

### TM-009 — there is no format-specifier language
**2026-09-03.** No `strftime`, no `strptime`, no function that takes a pattern
as text and interprets it at run time. Named functions for the named formats
(RFC 3339, ISO 8601, RFC 5322, HTTP-date), and a **typed layout** — a
`Vec<FmtPart>` — for everything else.

*Reasoning:* D-053 removed `printf`/`scanf` from the language and its argument
transfers exactly — a format string fuses the output text, the layout
instruction and a type assertion into one literal, and every format defect is
that fusion coming apart. D-053 went further and explicitly **rejected adding
format specifiers to string interpolation**, on the grounds that it would
reintroduce "a second mini-language, with its own grammar, its own diagnostics,
and its own conformance surface … purely to save characters." A `strftime` here
would be exactly that mini-language.

*The consequence, and the guard:* there is no `layout_from_pattern("%Y-%m-%d")`
and there never will be, because adding it later would reintroduce everything
this removed. `check_no_format_string` makes the rule checkable rather than
remembered.

*Alternatives:* a compile-time-checked pattern via `comptime` (rejected: it is
still a grammar, still needs diagnostics, and the typed layout is the same
thing with the compiler's own type checker doing the work); method chains only
(rejected: a custom layout would be unreusable and unparseable — a layout has
to be a value so that one of them drives both directions, F-6).

---

## The type model

### TM-010 — three scales, three types, and no monotonic ↔ absolute conversion
**2026-09-03.** `Instant` (monotonic, no epoch), `Timestamp` (absolute UTC),
and the civil types are three separate types. There is **no conversion between
`Instant` and `Timestamp` in either direction, ever.**

*Reasoning:* the compiler's own runtime makes the argument, in the floor's
source at `npk_mono_now`: *"Wall clocks are excluded from the deadline path:
NTP steps them, and a deadline that moves with the wall silently voids D-056's
containment."* A library that offers the conversion offers a caller the ability
to write a timeout against a clock a network time daemon can move backwards by
an hour. Here that program does not compile.

*Corollary (TM-010.1):* `Instant` records which clock produced it —
`CLOCK_MONOTONIC` or `CLOCK_BOOTTIME`, which differ across suspend — and
`instant_since` refuses a pair from different clocks. The same argument, one
level down.

*Alternatives:* a single `Instant` type with an epoch flag (rejected: a mode
field selecting behaviour at run time, which D-072 rejected for channels for
the same reason); offering the conversion with a warning (there are no warnings
in this ecosystem, and a comment is not a type).

### TM-011 — `Timestamp` is `{ int64:secs; uint32:nanos }`, and field order is semantic
**2026-09-03.** Seconds since the Unix epoch plus a non-negative nanosecond
remainder in `[0, 999 999 999]`, so every instant has exactly one
representation.

*Field order is load-bearing:* `#[derive(Ord)]` compares in **declaration
order** (TRAITS_REFERENCE §2.5), so seconds-then-nanoseconds is exactly the
comparison wanted, and reordering the fields would silently change what `<`
means. Recorded as a decision rather than a comment because it looks like a
style question and is not.

*Why not `int64` nanoseconds:* it would cap the range at ±292 years from the
epoch — 1678 to 2262 — which is not a date library. Why not `int128`
nanoseconds: it would make every comparison and every arithmetic operation
double-width for a range nothing needs, and `int128` division emits libcalls
the floor has to provide.

### TM-012 — `Period` is a separate type and cannot be added to an instant
**2026-09-03.** `Period { years, months, days, ns }` is a calendar span.
`Duration` is an exact one. A `Period` may be added only to `CivilDate`,
`CivilDateTime` or `ZonedDateTime` — never to `Timestamp` or `Instant`.

*Reasoning:* "one month" is 28, 29, 30 or 31 days and "one day" is 23, 24 or 25
hours in a zone with DST, so a `Period` has no meaning without a starting point
on a calendar. Libraries that fuse the two are why "add one month to an epoch
second" has a different answer in every language. This refusal is the type
system answering a question that otherwise has no answer.

### TM-013 — versioning, and adding an error identity is a MAJOR version
**2026-09-03.**

- `0.x` until the compiler reaches its own 1.0 **and** the API has survived a
  real consumer. Before that, anything may move.
- Semantic versioning thereafter.
- **A tzdb release bump is a MINOR version, never a patch** (`COMPAT.md` K-4):
  it changes computed answers, which is not a bug fix and should not arrive in
  a patch.
- **Adding a public `error:` identity is a MAJOR version**, because REACH-002
  makes it a new mandatory `pick` arm in every consuming program's `failsafe` —
  a compiler-enforced source break in every consumer.

That last rule is the one thing about this ecosystem a consumer most needs to
know, and it is the practical teeth behind TM-017's budget of three: the budget
is not a style guide, it is what keeps the major version from moving.

### TM-014 — the supported range is year ±9999, astronomical numbering
> **SUPERSEDED IN PART by TM-161 (2026-09-25).** Its day-number and seconds
> bounds are one day early at the bottom: −9999-01-01 is day **−4 371 587**, not
> −4 371 588 (which is −10000-12-31), so the range holds **7 304 484** days and
> its first second is **−377 705 116 800**. The range itself — years ±9999,
> astronomical numbering — and every reason below stand. The text below is
> left exactly as written.

**2026-09-03.** `year ∈ [−9999, +9999]`, proleptic Gregorian, with year 0
existing and meaning 1 BCE. Every constructor checks it and returns
`ETimeValue` before D-210's trap can fire.

*Reasoning:*
- **It is testable exhaustively.** 7 304 485 days is a few seconds of
  computation, so "every date round-trips" is a *gate* (TM-026) rather than an
  aspiration. A wider range would make the strongest test in this library
  impossible.
- **Four digits is what every text format carries.** RFC 3339 requires exactly
  four.
- **Astronomical numbering makes arithmetic uniform** with no gap to
  special-case, which is what ISO 8601 uses.
- The exact bounds — day numbers `−4 371 588 … +2 932 896`, seconds
  `−377 705 203 200 … +253 402 300 799` — are computed, not estimated, and
  cycle 0.1 pins them with a test that recomputes them.

*Alternatives:* Java's ±999 999 999 (rejected: not exhaustively testable, and
no text format can carry it); the `int64`-nanosecond range 1678–2262 (rejected:
not a date library); year 1 … 9999 with no year 0 (rejected: a gap in the
number line that every arithmetic path would have to special-case).

### TM-015 — proleptic Gregorian only, with no Julian cutover
**2026-09-03.** The Gregorian rules extended backwards past 1582, uniformly.

*Reasoning:* a cutover date is a **locale** property — Britain 1752, Russia
1918, Greece 1923 — so honouring it would make the calendar itself
zone-dependent and every date operation would need a zone. ISO 8601 specifies
proleptic Gregorian for exactly this reason. A caller doing historical work
needs a different library, and `COMPAT.md` §4 says so.

### TM-016 — Howard Hinnant's civil algorithms, used as given
**2026-09-03.** `date_to_days` / `days_to_date` are `days_from_civil` /
`civil_from_days`: branch-free, exact well past our range, defined for negative
years, with a published derivation. `ntime` cites the source in the module
header and does not reinvent them.

*Reasoning:* they are the best-known correct answer to a problem where "looks
right" and "is right" diverge at century boundaries and negative years, and
every division in them is by a nonzero literal — so D-007's trap is unreachable
by construction and the obligation is discharged by inspection, which matters
for `VERIFICATION.md`.

### TM-017 — the error budget is three
**2026-09-03.** `ETimeValue`, `ETimeParse`, `ETimeZone`, and nothing else.

*Reasoning:* REACH-002 makes every identity a mandatory `failsafe` arm in every
consumer, where forgetting one is a compile error. Three is what survives
asking, of each candidate, *"would a shutdown handler treat this differently
from the others?"* — "out of range" and "not a real date" would not, so they
are one error with a `ValueFault` detail field; every parse failure is one
error with a `ParseError` detail carrying the offset and what was expected.

*The decomposition is part of the budget*, because REACH is import-scoped:
`ntime/cal.npk` declares only `ETimeValue`, so **a program that only wants
calendar arithmetic owes one arm.** That is the whole reason `cal` does not
import `zone`.

*Alternatives:* one identity for everything (rejected: a `failsafe` genuinely
would treat an unknown zone differently from a malformed input, because one is
a programming error and the other is data); seven or eight, one per fault class
(rejected: it is the caller who cares about the distinction, and S-3's detail
fields carry it at no cost to any consumer).

### TM-018 — purity: only `src/host/` is impure, and a check enforces it
> **SUPERSEDED IN PART by TM-252 (2026-10-08, cycle 0.3.1)**: its list of the
> names `check_purity` greps for is forty-three since then — every bare-name
> builtin and public prelude function at the pin that reaches past the
> program's own memory — and TM-250 reads the rule a second way, from the
> library's emission. The text below is left exactly as written.
> *(Corrected 2026-10-08 by cycle 0.3.1's verification: every bare-name
> builtin and every SYNCHRONOUS public prelude function that does. The
> asynchronous prelude names that do and are not on the list are named in
> TM-252's dated note, with where each is read: a call of one is legal only
> in an `async func`, which `check_call_edges` refuses in `src/` unless it is
> generic.)*
**2026-09-03.** Every function in `ntime` outside `src/host/` is a pure
function of its arguments — no syscall, no clock, no environment read, no file
read. `src/host/` contains exactly five functions and nothing else calls them.

*Reasoning:* it is what makes the library reproducible, testable to the
nanosecond without a double, and portable by rewriting one module. It is also
what makes TM-007's compiled tzdb *necessary* rather than merely tidy — a
runtime database read would put impurity in the middle of the library.

*The rule is not a convention because `check_purity` greps for it* (`sys(`,
`mono_now`, `environ`, `read_file`, `open`, `write` outside `src/host/`) and
fails the build. A rule nothing checks is a rule that decays.

### TM-019 — there is no implicit local time
**2026-09-03.** `ntime` has no `now_in_local_zone()`. A program that wants
local time calls `host_system_zone()`, which reports **which** mechanism
answered — `$TZ`, `/etc/localtime`'s link target, `/etc/timezone`, or nothing —
and then converts explicitly. Not finding one is `found: false`, not a silent
fallback to UTC.

*Reasoning:* a library that reads `$TZ` behind the caller's back produces a
program whose output depends on an environment variable nobody mentioned. It is
the same objection `ntui` raised against inferring behaviour from `$TERM`
(T-003), and the same objection D-076 raised against inferring buffering from
`isatty`. A program that needs local time and cannot find one should decide
what to do; a library that substitutes UTC has decided badly on its behalf.

### TM-020 — four zone-resolution modes, and no default
**2026-09-03.** Converting a civil reading to an instant in a zone has three
possible outcomes — unique, ambiguous (a fall-back transition), nonexistent (a
spring-forward gap) — and four named functions: `zoned_strict` (errors on
either edge), `zoned_earlier`, `zoned_later`, and `zoned_compatible` (the
earlier occurrence; shifted forward across a gap).

*Reasoning:* the caller has to type one of the names. A default here is a
silent choice about an hour of somebody's day, and which default is right
depends entirely on what the program is for — a calendar appointment and a log
timestamp want different answers. `zoned_compatible` is named for the behaviour
ICU and Temporal call "compatible" and is what most software wants, which is
exactly why it should be typed rather than assumed.

### TM-021 — calendar arithmetic clamps, and is neither associative nor invertible
**2026-09-03.** Adding a `Period` applies years, then months, then days, then
nanoseconds. The year and month steps **clamp** the day to the last day of the
target month; the day step is exact and never clamps.

The consequences are stated with worked examples in `SPAN_MODEL.md` §3 so that
nobody "fixes" them:

- `2026-01-31 + 1 month + 1 month` is `2026-03-28`, while
  `2026-01-31 + 2 months` is `2026-03-31`. Both are right.
- `2026-01-31 + 1 month − 1 month` is `2026-01-28`, not `2026-01-31`.

*Reasoning:* every alternative trades one surprise for a worse one. Carrying
the original day-of-month through the arithmetic would make the result depend
on history; refusing to clamp would make "the last day of next month"
inexpressible. Clamping is what ISO 8601, Temporal, `java.time` and every other
considered design chose, and the value of writing it down is that it stops
being rediscovered.

### TM-022 — on a zoned value, calendar steps move the wall clock and durations move the instant
**2026-09-03.** `ZonedDateTime + Period{days: 1}` is the same wall time
tomorrow, which may be 23 or 25 hours later. `ZonedDateTime + Duration` of 24
hours is 24 hours later, which may be a different wall time.

*Reasoning:* both are correct answers to different questions, and the type the
caller wrote is which question they asked. This is the rule most often got
wrong, and getting it wrong makes a daily alarm drift by an hour twice a year.

### TM-023 — the layout is a typed value, and `layout_from_pattern` will never exist
**2026-09-03.** A custom format is a `Vec<FmtPart>` built in code. `FmtPart` is
an enum the type checker sees, so a bad layout is a bad program rather than a
bad string. One layout drives both formatting and parsing, so a format and its
parser cannot drift.

*The guard is explicit* because the temptation is obvious: a
`layout_from_pattern("%Y-%m-%d")` would be a small convenience that
reintroduces the entire mini-language TM-009 removed, and `check_no_format_string`
exists to make adding one a red run rather than a review comment.

### TM-024 — no locale; month and weekday names are English
**2026-09-03.** `MonthName` yields `January`, `WeekdayAbbr` yields `Mon`.

*Reasoning:* localisation is a data problem the size of the tzdb with no
canonical source, varying by more than language (calendars, numerals,
ordering), and half-right is worse than absent. A program needing localised
names supplies its own table and formats the numeric parts with `ntime`. The
English names in RFC 5322 and HTTP-date are protocol constants, not locale.

### TM-025 — strict by default; leniency is a second function name, not a flag
**2026-09-03.** `parse_rfc3339` requires exactly RFC 3339;
`parse_rfc3339_lenient` accepts the common departures and lists each one in its
documentation comment.

*Reasoning:* a leniency flag makes the call site's behaviour depend on a value
a reader has to trace. Two names make it visible where it is used. The same
shape covers `parse_*_prefix` (trailing input allowed) versus the strict form
that requires end-of-input.

### TM-026 — the exhaustive sweep is the gate
> **SUPERSEDED IN PART by TM-161 (2026-09-25).** Its count is one high: the
> range holds **7 304 484** days in each direction, its first day having been
> taken one day early. The decision — the exhaustive sweep is the gate — stands.
> The text below is left exactly as written.

**2026-09-03.** Where a property can be checked over its whole domain, it is,
and that is the cycle's gate. The civil round trip covers **every** day in the
supported range — 7 304 485 in each direction — and runs in seconds.

*Reasoning:* it is self-evidently the right property, it needs no external
corpus to trust, and it covers the negative years no external oracle reaches.
Sampling is what you do when you cannot enumerate. The cross-oracles
(`TESTING.md` §5) are supplements, kept separate precisely because they trust
somebody else's library.

### TM-027 — no dependencies, including on the sibling libraries
**2026-09-03.** `[dependencies]` is empty and stays empty. Not the compiler's
`src/`, not its `lib/`, not `nitpick-parse`, not `/usr/share/zoneinfo`, not
libc.

*The one real overlap is recorded rather than resolved:* `nitpick-parse`'s TOML
plugin needs the four TOML datetime types, which are `ntime`'s. Until
dependency resolution lands, each library carries its own scanner and **the two
share test vectors by committing the same corpus in both**, so a divergence is
a red run somewhere rather than a silent disagreement. Tracked as O-X1.

### TM-028 — reading the system tzdb is post-1.0, opt-in, and never the default
**2026-09-03.** Cycle 1.1 adds `ntime/tzif.npk`: a TZif reader with its own
bounds, its own fuzzer and its own error identity, which a program must import
and call on purpose. It produces `ZoneId`s into a separate, runtime-built table
so a program using both can say which answered.

*Reasoning:* it is the honest answer for a long-running server that must track
the current database, and it must not be the default because it would make
every other program's behaviour machine-dependent. Deferred past 1.0 because
1.0 should not ship a binary parser nobody has needed yet — and because its
error identity is a fourth, which TM-013 makes a major version, so it belongs
at a major boundary anyway.

### TM-029 — `:60` and `24:00:00` fold, and the exception list has exactly two entries
**2026-09-03.** RFC 3339 permits a second value of 60 and ISO 8601 permits
`24:00:00`. `ntime` accepts both on input, folds them (`:60` to `:59` of the
same minute, the POSIX repeat *(Linux's: POSIX leaves it open; cycle 0.8.4)*; `24:00:00` to `00:00:00` of the next day), never
emits either, and records the fact on the returned `Parsed` record.

*Reasoning:* refusing them would reject real input that real systems emit;
accepting them silently would hide a fact a caller might care about. The
`folded_leap` and `folded_hour24` fields are `SAFETY.md` S-3's detail-field
rule — a caller's distinction that a `failsafe` would not make.

*These are the only two places parsing is not injective*, so the format
round-trip gate carries them as a committed exception list, and **a test
asserts the list has exactly two entries** — a third arriving is a red run
rather than a quiet edit.

*(2027-01-01, cycle 0.4.2.)* Parsers take more than one spelling of a time (TM-284), so
reading is not injective in many more places than two. What is true of these two alone is
that the time read is not the one the text's digits say. `FORMAT_MODEL.md` F-20 says so
now, and the list keeps its two entries.

### TM-030 — no recursion anywhere
**2026-09-03.** The calendar algorithms are closed-form, the searches are
binary, the parsers are linear scans. `ntime` contains no recursive function
and no unbounded loop.

*Reasoning:* the language has no stack guard, so recursion on
attacker-controlled input is a denial of service — the playbook's
adversarial-input rule. Here the property is free rather than engineered, so it
is worth stating as a property and checking, rather than discovering later that
one function grew a recursive case.

---

# The second batch — ratified 2026-09-03

The four questions this plan put to the project's author, answered as
recommended, with one amendment on where a consumer lives.

### TM-100 — the tzdata release is the latest at cycle 0.5
**2026-09-03, settling Q-1.** Recorded in `src/zone/version.npk`; the workbench
currently carries 2026c, and the pass records what it actually pinned rather
than what was predicted.

**A bump is a minor version, not a patch** (TM-013), because a zone rule change
alters computed answers for dates the program already handled. That is the
honest classification and it is the cost of compiling the database in (TM-007):
the answers are deterministic across machines, and keeping them current is a
release rather than a background fact.

### TM-101 — intervals and recurrence are post-1.0, as cycle 1.3
**2026-09-03, settling Q-2.** An `Interval` and a recurrence rule are genuinely
useful and genuinely separable: everything they need is in the 1.0 surface, so
they are built on top without touching it.

**`Interval` before `RRULE`**, and they are not one cycle. RFC 5545's `RRULE`
is a small language with its own grammar, its own conformance surface and its
own edge cases — it deserves the scrutiny `FORMAT_MODEL.md` §1 gave format
strings, and bundling it with a two-field struct would deny it that.

### TM-102 — no humanised or relative formatting, at 1.0 or after
**2026-09-03, settling Q-3.** "3 hours ago" does not ship.

*Reasoning:* every product wants it and no two agree on the rounding policy or
the thresholds — is 90 minutes "an hour ago" or "2 hours ago"? — and the answer
is localisation-shaped (TM-024), which this library does not do. Shipping one
opinion means every consumer with a different one has to work around it.

`period_between` and the numeric parts are shipped instead: a program's own
two-line function then says what *that* program means, and is right for it.
This is a case where the library's job is to make the caller's version easy,
not to have a version.

### TM-103 — the dogfood consumers are `date` and `crontab`/`at`, in `nitpick-posix`
**2026-09-03, settling Q-4, with the author's amendment on location.** Two
programs, because they exercise different halves and the second half is where
date libraries are actually wrong:

- **`date`** exercises formatting and parsing breadth — every layout part,
  both directions, the round trip.
- **`crontab` / `at`** exercise **DST edges**: "the next run of this rule in
  this zone" is the question that produces a wrong answer twice a year, and no
  amount of round-trip testing finds it.

Both live in
[`nitpick-posix`](https://github.com/alternative-intelligence-cp/nitpick-posix),
not in this repository's `examples/`: consumers are real programs with their
own lifetimes and belong in the application workbench, and all three of these
are POSIX utilities, so they join the set rather than taking repositories of
their own.

### TM-104 — `date`'s `%` formatting is the utility's, not the library's
**2026-09-03. A consequence of TM-103 and TM-009 meeting, and the general shape
worth naming.**

POSIX `date` takes `+%Y-%m-%d`. TM-009 established that this library has **no
format-specifier language**, following D-053's removal of `printf` and its
explicit rejection of format specifiers as "a second mini-language purely to
save characters".

There is no conflict, and the resolution is the one to reuse everywhere:
**`date` parses the `%` grammar at run time and maps it onto this library's
typed layout.** The compatibility layer lives in the utility; the library stays
principled and is not asked to carry a syntax it rejected on purpose.

The contrast with `nitpick-regex`'s RX-102 is instructive and both are recorded
so the difference is visible: there, the standard requires a *capability* the
library structurally lacks, and the departure has to be stated. Here the
standard requires a *syntax*, and syntax is exactly what a compatibility layer
can absorb.

---

# The third batch — what the cycle 0.0.0 probes measured

Decisions forced by a probe rather than by a discussion. Each names the probe
that produced it, because the evidence is a file in this tree and a reader
should be able to re-run it.

### TM-105 — there is no checked narrowing, so every narrowing carries its own range check
**2026-09-03. Measured by `tests/probe/probe02b_narrow_unchecked.npk` and
`tests/probe/probe02c_narrow_refused.npk` against compiler commit `950bb1d`.**
This is cycle 0.0.0's first negative verdict and it changes library code that
has not been written yet, which is the whole point of running the probes first.

**What was assumed.** `SAFETY.md` S-15 and `TIME_MODEL.md` M-20 say that
calendar-scale nanosecond arithmetic "computes in `int128` and narrows with
`=>!` at a point where the value is known to fit", and `VERIFICATION.md` P-5
calls the `prove` at those sites "the single most valuable proof in the
library". Both sentences are compatible with two different worlds, and the plan
did not say which one it was written for: either `=>!` **checks** at run time
and traps when the value does not fit — in which case `prove` is a belt over a
brace and a missing range check costs a controlled stop — or it does not, in
which case the range check is the only thing there is.

**What is true.** It does not check. Two measurements, both committed:

- `=>!` from `int128` to `int64` at a value that does not fit **keeps the low
  64 bits and discards the rest, in silence** — no trap, no diagnostic, exit 0.
  Four shapes are pinned, and the third is the one to remember: **a positive
  `int128` narrows to a negative `int64`**, because what is discarded is
  everything above the destination's sign bit.
- The checked spelling `=>` at the same narrowing is **not** a runtime check
  either. It is refused where it is written, `NITPICK-TYPE-009`: *"`int128`
  does not fit in `int64`, so this conversion can lose information: the target
  is narrower than the source. Write `=>!` to accept that."*

So a narrowing conversion in this language is **refused at compile time, or
unchecked when it runs.** There is no third spelling. And the excellent
diagnostic above is itself the path a careless author takes to the silent
truncation: it names `=>!` as the way to proceed, which is correct, and says
nothing about the range check that must accompany it.

**The decision.** *Every narrowing conversion in `ntime` is preceded, on the
same path, by a runtime range check against the destination type's bounds, and
the check returns `ETimeValue`/`Overflow` rather than trapping.* The check is
**ordinary library code that must be written**. It is not a belt over a
language guarantee, because there is no language guarantee.

Stated as rules where the code will be written: `SAFETY.md` **S-15b** for the
arithmetic, and `SPAN_MODEL.md` **N-20b** for the `int128` sites §5 enumerates.
`tests/probe/probe02_int128.npk`'s `ns_add_checked` is the shape they require,
and it is committed so the shape is a file rather than a description.

**Why not rely on `prove`.** `VERIFICATION.md` P-5's `prove` is retained and is
still worth what it was worth — but until the compiler's cycle 1.5 makes
`prove` real it is a comment, and even afterwards it is a *static* obligation
discharged by a solver. A discharged proof and a runtime check answer different
questions: the proof says the narrowing cannot lose for any input the
precondition admits, and the check says what happens to a caller who violated
the precondition. A library whose public entry points take `int64` from a
caller it does not control needs the second regardless of the first.

**Why this is not a compiler defect and nothing is being worked around.**
`=>!` is *named* for being unchecked and `TYPE_REFERENCE.md` describes it that
way; the language is behaving as specified and D-210's trap covers plain
arithmetic, which is the case it was designed for. What was wrong was this
library's plan, which had read a guarantee into a cast that never offered one.
Correcting the plan is not a workaround.

*Alternatives declined:*

- **Rely on the trap.** There is none to rely on. This is the assumption the
  probe was written to test, and it failed.
- **Rely on `prove` alone.** It is a comment today and a static obligation
  afterwards; see above.
- **Forbid `int128` entirely and reshape the arithmetic to fit `int64`.**
  Nanoseconds across the ±9999-year range are 6.3 × 10²⁰ and `int64` holds
  9.2 × 10¹⁸ (`TIME_MODEL.md` §8), so the range does not fit and the
  reshaping would be a smaller supported range wearing a decision's clothes.
- **A helper that narrows and returns `Optional<int64>`.** Attractive, and it
  is what S-15b's rule amounts to in practice — but naming one helper here
  would settle the API shape of code no cycle has designed yet. The rule
  constrains every site; which function realises it is `src/`'s business, and
  0.0.4 decides it with `Vec<T>` and the other primitives.

### TM-106 — a `Vec<T>` over an owning `T` is emptied before its block is freed, and `exit 0` will not tell you otherwise
**2026-09-03. Measured by `tests/probe/probe06_generic_vec.npk`** against
compiler commit `950bb1d`.

**What was assumed.** `SAFETY.md` S-18 says growable storage is `Vec<T>`,
"whose block is `wild` and whose lifetime is its owner's scope; every `wild`
byte is released on every path, so `exit 0` never trips D-151". Cycle 0.0.4's
P-23 puts it more strongly: "every `Vec` has a `vec_free` and every scope that
made one calls it, **or `exit 0` traps under D-151**".

Both sentences are true of the **block**. Neither is true of the **elements**,
and the "so" in the first one is doing work it cannot do.

**What is true.** D-151 watches `wild` allocations. A `string`'s body is
**managed**, so a `Vec<string>` whose block is freed and whose elements are not
is a leak that **exits 0**. Measured at 2 000 000 iterations of {init, push one
35-byte string, free}:

| | peak RSS | exit |
|---|---:|---|
| block freed, elements orphaned | 125 184 KiB | **0** |
| elements moved out first, then the block freed | 0 KiB | 0 |

and, because a peak-RSS figure is arguable and an exit code is not, the same
pair under `ulimit -v 65536` — a 64 MiB address space:

| | exit |
|---|---|
| block freed, elements orphaned | **92 — `HeapOom`** |
| elements moved out first | **0** |

**The decision.** *Every `Vec<T>` instantiated at an owning `T` is emptied
before its block is freed, by moving each element into a scope that ends.* The
shape is ordinary code and is committed as `free_names` in probe 06:

```nitpick
int64:i = 0i64;
while (i < v.count) {
    string:owned = move(v.items[i]);   // dies at the bottom of this iteration
    i = i + 1i64;
}
v.count = 0i64;
```

**This is not a compiler defect and nothing is worked around.** A generic
`vec_free<T>` cannot do it: moving an element out needs a destination of type
`T`, and a generic function has no scope in which a bare `T` may simply die.
The language is behaving exactly as specified; what was wrong was this
library's reading of what `exit 0` proves.

**Three entries in cycle 0.0.4's API table silently carry this obligation** —
`vec_free`, `vec_clear` and `vec_truncate` all discard elements, and all three
of their stated postconditions speak only of `count`, `cap` and `items`. Each
needs an element-drop path for an owning `T`, or a stated restriction to
non-owning ones. `SAFETY.md` **S-18b** is the rule; 0.0.4 is where it is built.

**And the general lesson, which is bigger than `Vec`:** *`exit 0` proves no
`wild` allocation is live. It proves nothing about managed bodies.* Every
"the leak test exits 0, so nothing leaked" claim in this plan is a claim about
`wild` only, and a suite that tests owning containers needs a memory assertion
that D-151 does not provide — cycle 0.0.3's business.

*Alternatives declined:*

- **Make `Vec<T>`'s block managed rather than `wild`.** That changes B-12's
  shape away from the compiler's `List<T>`, which was chosen because it has
  been exercised across twenty-two families, and it would trade a stated
  obligation for an implicit one.
- **Restrict `Vec<T>` to non-owning `T`.** `Layout` holds `Vec<FmtPart>` (non-
  owning) but the zone name pool and any future string collection want the
  owning case, and forbidding it would push every such site back to a
  hand-written array — the ninety hand-written doubling sites D-209 exists to
  remove.
- **Say nothing and rely on review.** The measurement above is what review
  would have to catch, twice: once for the missing drop and once for the exit-0
  reasoning that hides it.

---

### TM-107 — an import's arm bill is its `fail` SITES plus its ARITHMETIC, and it is charged per module rather than per call

> **TM-223 (2026-10-01) reads one clause of it:** *"`cal` divides by 4, 100, 400,
> 146097, 86400 and 1000000000"* was `SAFETY.md` S-16's list when this was
> written. `cal` has never divided by 86 400 or 1 000 000 000 — TM-163 restated
> S-16 at cycle 0.1.1 — and since cycle 0.2.2 the one division by 86 400 is
> `span`'s, by name. The four arms stand: `cal` divides by Hinnant's literals,
> indexes its month table and adds. The text below is left exactly as written.

**2026-09-03. Measured by `tests/probe/probe11_failsafe_arms.npk` and its five
twins** against compiler commit `950bb1d`. The transcript with every exit code
is `tests/probe/probe11_arm_contract.txt`.

**What was assumed.** `SAFETY.md` S-4 publishes a table of what a consumer's
`failsafe` owes per imported module, and every cell in it is a count of **error
identities** — "nothing", "one arm", "two arms", "three arms". S-6 has a
conformance test generate that table and assert a program compiles "with
exactly the documented arms and no more".

**What is true.** The arm set REACH-002 requires is computed over **every
module in the program graph except the prelude** (`src/driver/pipeline.npk`'s
`rc0` loop), and it has two parts, only one of which is an identity:

1. **Identities**, from `fail`, `?!` and `!!!` **sites**. A `pub error:`
   declaration with no site arms nothing — probe 11f imports one and compiles
   with a floor-only `failsafe`. The charge arrives with the first `fail`.
2. **System arms**, from the *machinery any module's text contains*:
   `DivByZero` and `DivOverflow` wherever `/` or `%` appears, `IntOverflow`
   wherever plain-integer `+ - *` does, `OutOfBounds` wherever an index does —
   on top of the unconditional floor of `Unreachable`, `HeapOom`,
   `HeapBadRequest` and `WildLeak`, which probe 11d pins by compiling and
   running with exactly those four and nothing else.

**The measurement.** `probe11c_import_arm_cost.npk` contains no division, no
remainder, no index and no plain-integer arithmetic of its own; its `failsafe`
is `probe11d_floor_only.npk`'s, character for character, and 11d compiles and
runs at exit 0 with it. The only difference between the two files is one `use`
line and four calls. `npkc` exit 1, four diagnostics:

```
NITPICK-REACH-002 …: `failsafe` does not name `DivByZero`,   which can reach it (D-179)…
NITPICK-REACH-002 …: `failsafe` does not name `DivOverflow`, which can reach it (D-179)…
NITPICK-REACH-002 …: `failsafe` does not name `IntOverflow`, which can reach it (D-179)…
NITPICK-REACH-002 …: `failsafe` does not name `OutOfBounds`, which can reach it (D-179)…
```

**Four arms, from a module that declares no error at all.** `cal` divides by 4,
100, 400, 146097, 86400 and 1000000000, indexes the month tables, and adds, so
a consumer that imports it owes all four however pure its own text is.

**And the charge is levied by the IMPORT, not by the call.**
`probe11e_unused_import_refused.npk` imports the module that raises
`EProbeZone`, calls only its infallible half, and is still refused for the
missing arm. Module boundaries are the only granularity available; avoiding the
failing *function* buys nothing.

**The decision.** *`SAFETY.md` S-4's table states the **total** arm set per
import — identities and system arms together — and S-6's generator derives it
from `fail`/`?!`/`!!!` sites and from the arithmetic present in the imported
subgraph, never from `error:` declarations.* The table is published to
consumers as the bill; a bill that lists only identities understates every row
that imports arithmetic, and understates them unevenly — pure `core` adds
nothing, `cal` adds four.

**This is not a compiler defect and nothing is worked around.** `reach.npk`'s
own header states the direction: *"Over-approximation is the safe direction:
the walk may require an arm the backend's emitted guards never fire, never the
reverse."* Every divisor in `cal` is a nonzero literal (S-16) and every index
goes through S-17's checked accessor pair, so these are arms a correct `ntime`
can never enter. They are still arms the consumer must write, which makes them
a fact about the API rather than about the arithmetic.

**Two smaller facts the same probes pin**, both of which a generator would
otherwise get wrong:

- **A superset of the required arms is accepted.** `probe07_negative_div.npk`
  names `(OutOfBounds)` and contains no index expression, and compiles and runs
  at exit 0. So S-6's "and no more" cannot be enforced by the compiler; it is
  the harness's assertion, and without it a published table that overstates
  would never be caught by a build.
- **Both arm spellings work.** The bare `(EProbeZone)` satisfies the walk under
  a `use "…".*`, and the diagnostic recommends the qualified
  `probe11_arms_lib.EProbeZone`, which the walk matches by name pair with no
  resolution and no import at all.

**What is NOT yet measured, and where it lands.** These are `ntime`'s real
modules' numbers, and `src/` does not exist yet. S-4's table therefore carries
the *rule* now and its arithmetic column is filled at cycle 0.1, when `cal` is
written and the totals can be generated rather than predicted. Nothing is
guessed into the table in the meantime.

*Alternatives declined:*

- **Publish identities only and mention the system arms in prose.** The table
  is the thing a consumer copies; a caveat beside it is a caveat they compile
  without. The four arms are not optional and belong in the cell.
- **Restructure `cal` to avoid arming the system family.** It cannot be done —
  a calendar divides — and it would be a library contorted around a diagnostic
  rather than around a requirement.
- **Treat the over-approximation as a compiler defect and raise it.** It is the
  compiler's stated and deliberate design, written into `reach.npk`'s header,
  and the safe direction. Raising it would be asking for a less conservative
  analysis of trap reachability in a language whose whole proposition is that
  a trap is accounted for.

---

# The fourth batch — corrections the record forced

*Not measurements. Each of these is a sentence this repository had already
written, re-read against the compiler's source and found to promise more than
the language does.*

### TM-108 — the bounds check attaches to the type, so `Vec<T>` and `Bytes` are unchecked
**2026-09-03. Read out of the compiler's source** at commit `950bb1d`, against
the compiler's D-070. Nothing was compiled for this decision; it is a
documentation defect, not a measurement.

**What was written.** `SAFETY.md` §1 carried the row *"Array, slice and buffer
indexing is bounds-checked and traps | D-070 | A zone-table index out of range
is a crash, not a wrong offset."*

**The sentence was not false. It was narrow, and it was read as broad** — and
that distinction is the whole reason this decision exists rather than a one-line
fix. Taken literally it makes a true claim about arrays and slices, two of the
kinds the emitter actually guards. What it does is invite a reader to conclude
that *indexing* is checked in this language, and then to index a `Vec` or a
`Bytes` on the strength of it.

**What is true.** The compiler's `ExprIndexExpr` lowering
(`src/backend/ir/ir_expr.npk`) switches on the indexed object's type kind:
`TY_SLICE`, `TY_ARRAY` and `TY_SIMD` each call `emit_bounds_guard`;
`TY_POINTER` emits a `getelementptr` and nothing else; and there is **no
`TY_BUFFER` branch**. D-070 says so itself — its title is "`T[]` is a slice:
bounds live in the array type, **not the pointer type**", and its body gives the
slice as "where out-of-bounds detection actually comes from, and it is why
pointers do not need to carry it". `parse_type.npk`'s second header fact closes
it: qualifiers are not part of the type, so `wild T->:items` is a bare pointer
to the emitter.

**Three specific consequences, none of which the old row would have suggested:**

1. **`simd<T, N>` is guarded and nobody here knew it.** The row named three
   things and omitted one of the kinds that actually traps.
2. **`buffer` is named by the old row but reached by the pointer route.**
   `TYPE_REFERENCE.md` §23's own example is `buf.ptr[0i64]` — *"byte reads
   index the ptr"* — and `.ptr` is a `uint8->`. There is no slice view to reach
   instead: `buffer_bytes` sits under §23's "deliberately NOT landed".
3. **`Bytes`, not just `Vec`, is in the blast radius.** `BUILD.md` B-12 makes
   `Bytes` an owning byte sink over `buffer`, and every formatter writes into
   one. The library's two containers are both unchecked, and the specification
   said the opposite.

**The zone table, which is what the old row's example was about, still traps** —
S-19 makes the generated tables `fixed` module state, so they are `T[N]`. The
example was right by accident, and being right by accident is why the sentence
survived.

**The decision.** *The bounds check is a property of the indexed type, not of
indexing. `SAFETY.md` **S-17b** states the four kinds with a row each, says how
a `buffer` is reached, and records that `Vec<T>` and `Bytes` are unchecked; S-17's
accessor pair is promoted from tidiness to the library's only bounds check and
extended to `src/core/`; and the tree check that no `.items[` appears outside
`src/core/vec.npk` and no `.ptr[` outside `src/core/bytes.npk` goes on cycle
0.0.3's list.* Every accessor checks `0 <= i` as well as `i < count`, because an
index derived from a narrower signed field can be negative and `i < count`
accepts it.

**And the part that does not generalise.** There is **no compiler-prelude
`Vec<T>`**: no `struct:Vec` exists in the compiler's tree, and `lib/nvec.npk` is
D-200's small-vector tier over `simd<flt64, N>`, not a container. The shared
shape is a convention each library adopts from `List<T>`
(`src/frontend/list.npk`, `items` declared `wild T->` and commented "WILD,
DELIBERATELY"), which is what B-12 already says. So **this rule is a claim about
`ntime`'s `Vec` and `Bytes` and nothing else** — a sibling library that gives its
`Vec` a managed body or a slice field gets a different safety property, silently,
and a reader who carries S-17b across will be wrong with no diagnostic to tell
them.

*Alternatives declined:*

- **Correct the row and move on.** That is what the rule forbids, and it is how
  the sentence lasted this long. The row was cited in four repositories in the
  direction opposite to D-070's own title, and `check_refs.py` passed all four,
  because a wrong citation still resolves.
- **Call the old sentence false.** It is not, and calling it false invites a
  reader to distrust the rest of §1's table — which is otherwise sound. The
  useful diagnosis is "true about three named types, read as a general
  guarantee it never made", because that is the mistake that will recur.
- **Give `Vec<T>` a slice field so the language checks it.** It would work, and
  it would abandon B-12's shape — the compiler's `List<T>`, exercised across
  twenty-two families — to buy a check the accessor pair already owes. It would
  also make `Vec` unable to own its block.
- **Rely on cycle 1.5's `prove` obligations.** `VERIFICATION.md` P-5's `prove`
  is a comment until the compiler's 1.5 and a static obligation afterwards; it
  says nothing about what happens at run time to a caller who violated the
  precondition. Same argument as S-15b's.

---

### TM-109 — "a view is a parameter, never a return value" is a belt, and it is stricter than the language will be
> **SUPERSEDED IN PART by TM-110 (2026-09-04).** Its three-row table and its
> "no new diagnostic code" claim were read out of an unlanded plan and are
> wrong at the landed pin. The text below is left exactly as written, because
> it records what was believed on 2026-09-03; read TM-110 for what was
> measured. What survives unchanged: the house rule itself, and the reason it
> is kept as a belt.
>
> **SUPERSEDED IN PART by TM-204 as well (2026-09-26).** The house rule's
> absolute — *no function in `src/` returns a view* — was false of this
> library's own surface from cycle 0.0.4: `bytes_view` returns one, and its
> check was never built. The belt stands with one exemption named, a
> container's accessor over its own storage through a pointer parameter, whose
> lifetime is `SAFETY.md` S-18e's rule.

**2026-09-03. Read out of the compiler's source and its written cycle 1.5.1b
plan** at commit `950bb1d`. Nothing was compiled for this decision.

**What was written.** This repository answered O-N9 with the house rule *"a
view is a parameter, never a return value"*, recorded in
`OPEN_QUESTIONS.md`'s Q-5 and in `tests/probe/defect/view_escape/README.md`,
and the author's ruling kept it as a belt rather than as the guarantee.

**Why it needs a decision rather than a note.** The rule is *one* sentence
covering *two* shapes, and it was written that way because at the time there
was no way to tell them apart — O-N9's six cases all root at a local. The
compiler's fix distinguishes them, so a later cycle reading the house rule
would take a strictness this library chose for a constraint the language
imposed, and would plan `src/fmt/` around a limit that is not there.

**What the compiler's fix actually does.** DEF-3 is the second commit of the
compiler's cycle 1.5.1b, proposed as its D-249: builtins gain a `Views` column
naming which argument's storage a result aliases (`string_bytes` its first,
`string_from_bytes` its pointer argument), and the escape analysis treats such
a call as a borrow **rooted where that argument is rooted** — as if `@` had
been written at the argument. Three consequences, each verified in the
compiler's own source rather than in a summary of it:

1. **A view of a local, returned, is refused.** As `string_bytes(local)` is
   today at exit 0 with no diagnostic.
2. **A view of a temporary, returned, is refused** — bind the intermediate
   first. And that same bind fixes a second, independent bug: the inner
   `string_concat` result is an unbound temporary passed as an argument and
   nothing frees it, the compiler's D-183 debt proposed as its D-246 and
   scheduled in the same subcycle.
3. **A view whose borrows are all rooted at a parameter, returned, stays
   legal** — and is legal *today*. `borrows_only_param_rooted`
   (`src/frontend/analysis/escape.npk`) is an existing second look taken before
   refusing, on the reasoning that a parameter's target lives in the caller or
   older, so each frame proves its own hop. It is the constructor pattern the
   compiler is built out of.

**The refusal is `NITPICK-BORROW-001`** — `BORROW_RETURNED` in
`src/frontend/analysis/analysis_codes.npk`, the same code a returned
`@`-borrow already gets. **DEF-3 adds no new diagnostic code**; its own plan
says `check_codes_tested` needs nothing new. This is recorded explicitly
because a plan that waits for a new code is waiting for nothing.

**The decision.** *`SAFETY.md` **S-22** carries the house rule, in the place
§1's borrow row already promised it, together with the statement that it is
deliberately stricter than the language will be and a three-row table of the
shapes DEF-3 distinguishes.* `meta/roadmap/0.4/README.md` — the cycle that
writes `src/fmt/` — carries the same warning where its planner will meet it. A
later cycle that finds `src/fmt/` wanting to return a view of its own parameter
is meeting the belt, and the question is whether to loosen S-22 by decision,
not whether the compiler permits it.

**What is deliberately NOT claimed.** Whether a view over a **locally allocated
`wild` block** may be returned — `string_from_bytes(buf, n)` where `buf` came
from `alloc` in this frame — is **not settled by anything on file**, and this
decision does not settle it. The compiler's plan lists
`string_from_bytes(local.ptr, local.len)` among the *new refusals*, and its
`wild_provenance` carve-out (`escape.npk`) belongs to the store rule (D-223,
`NITPICK-BORROW-011`) rather than to the return rule. So it is an open question
for the compiler, raised in `OPEN_QUESTIONS.md` under O-N9, and S-22 forbids it
meanwhile — which costs nothing, because no design in this repository returns
one.

*Alternatives declined:*

- **Write the loosening into S-22 now.** DEF-3 has not landed and this
  repository is pinned to a compiler that does not have it. A specification
  that describes an unlanded fix is a specification that is wrong for as long
  as the fix slips.
- **Drop the house rule once DEF-3 lands.** The rule costs this library
  nothing — `FORMAT_MODEL.md` already has parsers return a value and an offset
  — and `check_no_view_returns` is a cheaper thing to keep than an escape
  analysis is to re-verify at every re-pin.
- **Say only "the rule is conservative" without the table.** That is the
  sentence a later reader cannot act on. The three shapes are the content; the
  adjective is not.

---

## The re-pin batch — measured against `94874ce`

### TM-110 — the returned-view rule keys on the ROOT'S SHAPE, not on parameterhood; and DEF-3 does add a diagnostic code
**2026-09-04. Measured**, against pinned compiler `94874ce`, which carries
DEF-3 (the compiler's cycle 1.5.1b step 2, its D-249). **Supersedes TM-109 in
part.** Every claim below was produced by compiling a file, not by reading a
plan — which is the whole reason it differs from TM-109.

**Why this decision exists.** TM-109 was written on 2026-09-03 from the
compiler's source and its *written plan*, at a pin that did not have the fix.
It said so honestly — *"Nothing was compiled for this decision."* Two of its
claims did not survive measurement, and both would have shaped `src/fmt/`.

**What was measured.** `tests/probe/probe10_view_edges.npk` and its two
refusal twins, `tests/probe/probe09b_environ_view_returned.npk`, and the six
files of `tests/probe/defect/view_escape/` re-run at the new pin. The
transcripts are in `tests/probe/defect/view_escape/TRANSCRIPT.txt`, Part A.

**1. O-N9 is DISCHARGED.** Cases 3, 4 and 5 — a view of a local returned, in a
struct, and read after free — are now **refused `NITPICK-BORROW-001`**, the
same code and the same message cases 1 and 2 always got. Case 6, the shape
this library actually writes, still compiles and runs at exit 0. The ask
`view_escape/README.md` made was granted exactly.

**2. `NITPICK-BORROW-012` EXISTS, so DEF-3 DOES add a diagnostic code.** It is
`BORROW_VIEW_OF_TEMPORARY` in
`src/frontend/analysis/analysis_codes.npk`, and `probe10b` fires it:

> `NITPICK-BORROW-012 …:33:22: a view of a temporary: the value viewed here
> has no name and dies when its statement ends (D-246), so bind it first — the
> view is then a borrow of that binding, checked like any other (D-249)`

TM-109, `SAFETY.md` S-22, `OPEN_QUESTIONS.md`, `view_escape/README.md`,
`roadmap/0.4/README.md` and `roadmap/done/0.0/0.0.0.md` all stated the opposite,
because DEF-3's *plan* ended "`check_codes_tested` needs nothing new (no new
code)" and the plan was overtaken by its own step 2. **Why the code was needed
at all, which the plan had not foreseen:** DEF-3's other refusals are all
shaped like "as if `@` had been written at that argument" and so are
`BORROW-001`; but `@` of a temporary cannot be *spelled*, so no existing
code's text is true of it. It needed a root with no name, and that needed a
code of its own.

**3. The rule keys on the ROOT'S SHAPE, not on parameterhood.** This is the
correction that changes a plan. TM-109's third row said a returned view is
legal when its borrows are *rooted at a parameter*, and recorded a view over a
locally allocated `wild` block as an open sub-question the compiler had to
answer. **The sub-question is answered, and the answer is that it is legal.**

| Shape, returned out of its frame | Measured at `94874ce` | Evidence |
|---|---|---|
| a view of a **local** — `string_bytes(local)` | **refused** `NITPICK-BORROW-001` | `view_escape/case3`, `case4`, `case5` |
| a view of a **temporary** — `string_bytes(string_concat(a,b))` | **refused** `NITPICK-BORROW-012` | `probe10b` |
| a view of a **`move` parameter** | **refused** `NITPICK-BORROW-001` | `probe10c` |
| a view rooted at a plain **parameter** | **legal** | `probe10` §2, §3 |
| a view rooted at a **pointer-shaped binding** — a `wild` block from `alloc`, a `cstring`'s `.ptr`, a slice | **legal** | `probe10` §1, `probe09b` |

**Why one probe could not settle row 5, and why there are two.** `probe09b`
returns a view of a `cstring`'s `.ptr` and compiles — but its `cstring` comes
out of a `cstring[]` **parameter**, so the parameter-rooted reading and the
pointer-shaped reading both predict it compiles. `probe10` §1 removes the
confound: `blk` is a `wild int8->` from `alloc`, a local, with **no parameter
anywhere in its root chain**. It compiles. Parameterhood is therefore not the
rule; the root's shape is. The compiler states it in `escape.npk`'s own D-249
comment — a view whose place roots at a pointer-shaped binding *"aliases the
POINTEE, which lives wherever the pointer's provenance says"* — and
`view_is_frame_borrow` is the discriminator.

**A fourth row TM-109 did not have at all: a `move` parameter is not a
parameter for this purpose.** It is consumed at the call and dropped at the
callee's frame exit, so a view of it travels up into storage that frame just
freed. `vec_push<T>(Vec<T>->:v, move T:x)` already takes one (probe 06), so
this is not a hypothetical shape here.

**Three refinements from DEF-3's own whole-tree sweep, all exercised by
`probe10` and none of them in O-N9's six cases:** a view over `#ptr_add` looks
*through* to the pointer; a `for` over a range cannot carry a borrow whatever
its bound reads; and a struct literal is rooted where its **field values** are.

**The decision.** *`SAFETY.md` **S-22** keeps the house rule and replaces its
three-row table with the five measured rows above, marked as measured rather
than predicted. The rule stays a **belt**: it is still stricter than the
language, it still costs this library nothing, and `check_no_view_returns`
stays on 0.0.3's list.* Every site that said DEF-3 adds no new diagnostic code
is corrected in this commit.

**Why keep the belt now that the language enforces the rule.** Because what
the language now enforces is *narrower* than what S-22 forbids: rows 4 and 5
are legal, and S-22 forbids them anyway. A `src/fmt/` that returns a view of
its own parameter would compile and would be correct — and would also make
every future re-pin a re-verification of somebody else's escape analysis. The
belt costs nothing here (`FORMAT_MODEL.md` already returns a value and an
offset), so it stays. **What changes is that a later cycle wanting to loosen
it now knows exactly what it is loosening towards, and that the answer is a
decision rather than a compiler question.**

*Alternatives declined:*

- **Rewrite TM-109 rather than supersede it.** Against this file's own rule,
  and it would erase the more useful record: TM-109 is a worked example of a
  careful reading of an unlanded plan being wrong in two places. That is worth
  keeping precisely because the reading was competent.
- **Drop S-22 now that DEF-3 has landed.** Rows 1–3 are refused by the
  compiler, so the belt's remaining work is rows 4 and 5 — small, but free.
  Dropping it buys nothing and spends a re-verification at every re-pin.
- **Record the pointer-shaped row from `escape.npk`'s comment alone.** A
  comment is a claim about a code path; it is not evidence the path is
  reached. `probe10` §1 is four lines and settles it, and this ecosystem has
  been wrong often enough reading source without compiling.

### TM-111 — the payload-enum derives are fixed, and `case2`'s own header nearly hid it
**2026-09-04. Measured**, against pinned compiler `94874ce`, which carries the
compiler's DEF-4 as widened and ratified in its **D-250** (cycle 1.5.1b step
3b). **O-N10 is discharged.**

**What was measured**, running `tests/probe/defect/derive_payload_enum/`'s
three cases and `tests/probe/probe05b_derive_eq_refused.npk` through the full
four-step recipe:

| File | Was, at `950bb1d` | Now, at `94874ce` |
|---|---|---|
| `case1_eq_refused.npk` | `NITPICK-TYPE-034` inside `<derived-1>` | **compiles, runs, exit 0** |
| `probe05b_derive_eq_refused.npk` | `NITPICK-TYPE-034` | **compiles, runs, exit 0** |
| `case2_ord_ignores_payload.npk` | exit **221** — `Equal`, `Equal`, `Less` | exit **121** — `Less`, `Equal`, `Less` |
| `case3_hash_and_clone.npk` | exit 107 | exit 107, unchanged |

**A derive that compiles is not a derive that is right, so the quiet half was
checked separately.** `case1` only asserts that `#[derive(Eq)]` *builds*; it
never compares anything. A scratch program over the same declaration confirmed
the derived `eq` **distinguishes payloads**: `Literal(7).eq(Literal(9))` is
false, `Literal(7).eq(Literal(7))` is true, and `Literal(7).eq(Year4)` is
false. Without that check this decision would have rested on the same kind of
green O-N10 was originally about — a derive that is accepted and wrong.

**`case2`'s header contradicts itself, and the contradiction pointed the wrong
way.** Its line 3 says *"When O-N10 closes, the expected exit becomes 321 —
`Less`, `Equal`, `Less`"*. Those words encode as **121**, not 321: the file's
own legend is `1=Less 2=Equal 3=Greater` and the digits are `ab`, `aa`, `ac`.
The measured value is 121 — exactly what the words predict and not what the
number predicts. **So the committed prediction of the fix was itself wrong by
one digit, and a reader comparing 121 against 321 would have concluded the fix
was broken.** The number was a transcription slip on 2026-09-03; the words
were right.

**The decision.** *The four files' `expect-` headers are corrected to the
measured values in this commit, each with a dated note of what it said before
— never a silent edit. `case1_eq_refused.npk` and
`probe05b_derive_eq_refused.npk` change from `expect-error` to `expect-exit`,
and both stop being defect reproductions and become regression cases, which is
what their own headers said would happen when O-N10 closed.*

*Alternatives declined:*

- **Leave the headers and note the change in the record only.** A committed
  `expect-error: NITPICK-TYPE-034` on a file that compiles is a lie the 0.0.2
  harness will read as a plan. The headers are machine-facing.
- **Delete the two defect files now that the defect is gone.** They are the
  regression cases; deleting them is how the bug comes back.

### TM-112 — `main` without `failsafe` is refused, and the arm counts are FOUR and SIX
**2026-09-04. Measured**, against pinned compiler `94874ce`, which carries the
compiler's **DEF-5** (cycle 1.5.1b step 1b). **O-N11 is discharged.**

**The ask was granted in full, including the part that was a stretch.** O-N11
asked for a refusal naming D-013 and the file, *and* — because `reach_settle`
had just computed the set at the line where it returned early — for the
diagnostic to **list the arms the absent handler would owe**. It does:

> `NITPICK-REACH-003 …:30:1: `main` without `failsafe` (D-013): an executable
> supplies exactly one handler, the trap route calls it by name, and this
> program's would have to name every error that can reach it — 4 identities:
> Unreachable, HeapOom, HeapBadRequest, WildLeak — with `(*)` beneath them but
> not in for them (D-179)`

**The counts, measured rather than relayed.** A board carried **six** for
`case1`, from the compiler session's message. It is **four**.

| File | Identities owed | Which |
|---|---:|---|
| `case1_no_failsafe.npk` | **4** | `Unreachable`, `HeapOom`, `HeapBadRequest`, `WildLeak` |
| `case3_arm_contract_evaded.npk` | **6** | the four, plus `probe11_arms_lib.EProbeZone` and `IntOverflow` |

`case1` has no import, no arithmetic and no allocation, so its bill is exactly
S-4b's unconditional floor — which is `probe11d_floor_only.npk`'s measured
result, arrived at independently. **The six was real and belonged to the other
file**, which imports the raiser and subtracts. This is a small thing recorded
at length because it is the third time in this subcycle a number was carried
between documents and attached to the wrong subject.

**S-4b is confirmed, not amended.** The floor it states, measured in 0.0.0 from
the *positive* direction by `probe11d_floor_only.npk`, is now confirmed from
the *negative* direction by a compiler that itemises the bill in a refusal.
Two independent instruments, same four names.

**The control still holds, and it is what makes REACH-003 the right check.**
An ordinary library module with neither `main` nor `failsafe`
(`tests/probe/support/probe11_arms_lib.npk`) is still accepted at exit 0. The
refusal is asked only of a root that declares `main`, which is precisely the
join O-N11 said `npkc` was failing to make.

**What does NOT change.** Cycle 0.0.3's harness must still not read `npkc`
exit 0 as "well-formed", and still gains its extra selfcheck case. That
constraint was *surfaced* by O-N11 but does not depend on it: `npkc` exit 0 is
not a claim about the IR, which is why the `llc` leg exists in the recipe at
all. Removing the leg because this defect is fixed would be the wrong lesson.

**The decision.** *Both transcripts are re-recorded in this commit as a Part A
(the re-recording at `94874ce`) above a Part B (the 2026-09-03 original, kept
verbatim), so the pair is readable as a before and after rather than as a
replacement.*

*Alternatives declined:*

- **Overwrite the transcripts with the new run.** A transcript claiming to be
  verbatim must show where it was touched. The defect reproduction is the
  evidence O-N11 was real, and it is not re-creatable at this pin.
- **Write the four/six counts into `SAFETY.md` §2's table.** S-4b already says
  the totals column is generated at cycle 0.1 from measurement, and these are
  two probe programs rather than the library. Nothing is guessed into it here.

---

### TM-113 — `List<T>` moved into the prelude and became OWNING, so `Vec<T>`'s divergence from it widened
> **SUPERSEDED IN PART by TM-193 (2026-09-26), noted at cycle 0.1.5.** Its
> "three fields, `wild T->` first" and its "gets none of that": since cycle
> 0.1.3c a `Vec<T>` has a fourth field, `hidden string[0]:move_only`, zero
> bytes, and the layout walk marks a `Vec` owning for it, while the drop the
> compiler generates for one frees nothing. The conclusion stands — the
> element-lifetime obligation is `ntime`'s — and `SAFETY.md`'s note under
> "Where `List<T>` is" says so where the paragraph is read.

**2026-09-05. Read out of the compiler's source at the pinned commit
`0dfddac`**, not out of its working tree, which had already moved on to
`daa5057`. Nothing was compiled for this decision; it is a documentation
defect, like TM-108 whose paragraph it corrects.

**What was written.** Four documents and one probe cited `List<T>` as living at
the compiler's `src/frontend/list.npk`, and three of them quoted a comment on
its `items` field: *"WILD, DELIBERATELY"*.

**What is true at the pin, with the denominator stated.**

| Claim | Measured | How |
|---|---|---|
| `src/frontend/list.npk` exists | **no** | `git cat-file -e 0dfddac:src/frontend/list.npk` → fatal, exit 128 |
| `List<T>` is in the prelude | **yes** | `pub struct:List<T>` at `src/prelude/prelude.npk:2078` |
| `list_init<T>` still exists | **yes** | `pub func:list_init<T>` at `src/prelude/prelude.npk:2087`, floor-of-one intact, same reason in its own comment |
| *"WILD, DELIBERATELY"* appears | **0 times in 607 `.npk`** | `git grep -n 'WILD, DELIBERATELY' 0dfddac -- '*.npk'` → exit 1, 0 lines |
| `struct:Vec` appears | **0 times in 607 `.npk`** | `git grep -n 'struct:Vec' 0dfddac -- '*.npk'` → exit 1, 0 lines |

So one half of S-17b's nuance — *there is no compiler-prelude `Vec<T>`* — is
**re-confirmed**, and the other half was resting on a path and a quotation that
no longer exist. D-239 is the move; the prelude's own comment gives the reason
(the snapshot could not carry a prelude that declared it until D-205).

**The part that is not bookkeeping, and it is the reason this is a decision
rather than a find-and-replace.** The prelude's `List<T>` is now
**compiler-known and OWNING** (the compiler's D-247): the layout marks it
owning, and *a generated drop releases its `count` elements through `T`'s drop
and hands the block back*. `ntime`'s `Vec<T>` is an ordinary struct and gets
none of that. The two types still share a layout — three fields, `wild T->`
first — and they no longer share a lifetime story at all.

**Which makes S-17b's warning stronger rather than weaker.** It already said a
sibling library spelling its `Vec` differently gets a different safety property
with no diagnostic. The same is now true of the *compiler's own* `List<T>`, in
the opposite direction: a reader reasoning "our `Vec` is the compiler's `List`,
so its elements are handled" gets TM-106 exactly backwards. `ntime` owns the
bounds obligation (S-17b) **and** the element-lifetime obligation (TM-106), and
the second is the one the move made easier to lose.

**The decision.** *`SAFETY.md`'s S-17b nuance paragraph is amended in this
commit: the dead path and the vanished quotation are removed, the prelude
location and D-247's ownership are stated, and the measurement above is what
the paragraph now rests on. `tests/probe/probe06_generic_vec.npk`'s three
citations (lines 14, 92 and 107 as they stood) are corrected in place, because
they are comments. `meta/roadmap/done/0.0/README.md`'s live checklist line is
corrected.*

**Two sites are deliberately NOT corrected**, and this decision is where a
grep for the dead path is meant to land:

- **`meta/DECISIONS.md:884`, inside TM-108.** A settled decision's text is
  never rewritten (`CLAUDE.md`; the compiler's D-085/D-202 pattern). TM-108's
  reasoning is about a sentence that was *narrow and read as broad*, and its
  citation was true when it was written.
- **`meta/roadmap/done/0.0/0.0.0.md:1350`**, a closed subcycle's execution record.
  A record says what was known then. Rewriting it would destroy the only
  evidence of what 0.0.0 actually had in front of it.

*Alternatives declined:*

- **Edit all seven sites and record nothing.** The stale path was found because
  a sweep was run with its denominator stated; the *quotation* was found only
  because the sweep was re-run against the compiler at the pin rather than
  against its working tree. Neither instrument survives as a habit unless the
  finding is written down.
- **Amend TM-108 in place.** It is settled. This supersedes the citation, not
  the decision — TM-108's conclusion (the bounds check attaches to the type) is
  untouched and is re-confirmed by the `struct:Vec` row above.
- **Say only "the file moved".** That is the small half. The ownership change
  is the half that can make a later reader wrong about memory.

---

### TM-114 — `BUILD.md` §3's stage table was incomplete, and its `accept` row is the O-N11 shape
**2026-09-05. Read out of the compiler's `BUILD_REFERENCE.md` §7.1 at pin
`0dfddac`**, while writing the manifest's first `[[test]]` entries (0.0.1 step
3). Found because the subcycle's own step 3 and its own acceptance criterion
disagreed, and the specification was consulted to settle which was right.

**What was written.** `BUILD.md` §3 presented a seven-row stage table and said
the harness *"mirrors the compiler's stage vocabulary (`BUILD_REFERENCE.md`
§7.1)"*. It assigned `tests/conformance/` to the **`accept`** stage, which it
defined as *"accepted by `tools/check` in silence"*.

**What is true.** The compiler's §7.1 has **eleven** stages, and the one that is
missing from ours is the **default**: `compile`, held to a `kind` —

> `positive` **compiles, links, runs, and exits with the expected code**;
> `negative` fails to compile, emitting exactly the expected diagnostics;
> `diagnostic` compiles, emitting exactly the expected warnings

and its own example entry is, verbatim, `name = "conformance"`,
`stage = "compile"`, `kind = "positive"`, `path = "tests/conformance"`. Also
absent from ours: `resolve`, `runtime`, `verify` and `cost`.

**Why this is a defect and not a simplification.** 0.0.1's acceptance criterion
says `tests/conformance/import.npk` *"compiles, links, runs, exits 0"* — which
is `compile`/`positive` exactly, and is **strictly more** than `accept`'s
"accepted in silence". A conformance suite judged by acceptance alone is
precisely the shape O-N11 walked through: `npkc` accepted a root with `main`
and no `failsafe` at exit 0, and only the *link* refused it. So the weaker
reading was not merely less thorough — it was the one this repository already
has a defect reproduction for, sitting in
`tests/probe/defect/missing_failsafe/`.

**The decision.** *`BUILD.md` §3's table gains the `compile` row with its three
kinds and a note that four further stages exist upstream and are not used here
yet; `tests/conformance/` is `compile`/`positive`, and the `accept` row is kept
with the reason it is NOT what this library's conformance suite uses. The
manifest's two entries are written accordingly in this commit, and the
`conformance` entry carries the O-N11 reason next to it.*

*Alternatives declined:*

- **Use `accept` because §3 said so.** The specification is the authority over
  the code, not over the compiler it claims to mirror. Where our document
  disagrees with the thing it says it mirrors, ours is what is wrong.
- **Copy all eleven rows.** A stage this library has no way to run is a dormant
  row, and the audit hunts those. The four absent ones are named in a sentence
  and will be added by the cycle that can honour them.
- **Leave the plan's word `compile` as the discrepancy and use it silently.**
  The plan happened to be right, but nobody could have known that from these
  documents — which is the whole finding.

---

### TM-115 — a sweep states its denominator, and the tree is partitioned so nothing falls between buckets
**2026-09-05. Measured**, and prompted by a gap that had been open for two days
in the files least able to afford it.

**The gap.** Three tracked `.npk` carried **no `expect-` marker at all** —
`tests/probe/defect/missing_failsafe/case1`, `case2` and `case3`. Not a wrong
expectation: none. The expect-header sweep run at the 2026-09-04 re-pin covered
**36 of 42** tracked `.npk`; three of the six uncovered are support libraries
that correctly have none, and these three were the real gap.

**Why those three and not some harmless others.** They are the files whose
expected behaviour *completely changed* on 2026-09-04, when O-N11 was fixed and
an `npkc` `NITPICK-REACH-003` refusal replaced an `llc` failure. The general
finding they produced is that **a defect reproduction's header goes stale the
day its defect is fixed**, and that the sweep is the check for it. These three
sat outside the sweep — so the check could not see the files it most needed to.

**And the reason it could not be noticed: a sweep that matches nothing and a
sweep that ran over nothing print the same thing.** "Swept, no violations" and
"swept nothing" are byte-identical outputs. The same shape bit this workbench
at the root, where `grep` honours ignore files and the root `.gitignore` opens
with `/*/`, so a sweep from there sees none of the library checkouts and reports
silence.

**The decision.** *`harness/run.py` gains `check_expect_headers`, and it states
its denominator on every run, green or red. Every `.npk` in the tree is placed
in exactly one of three buckets and the partition is asserted:*

| Bucket | Judged by | Today |
|---|---|---:|
| `src/**` | *"it compiles"* — check 2. A library module has no exit code and no diagnostic to expect | 7 |
| `tests/**` | a marker in its own header (B-5), or a NAMED entry in `EXPECT_EXEMPT` with its reason | 43 |
| anywhere else | **nothing — and that is a failure** | 0 |

*The three `missing_failsafe` cases are given their headers in this commit,
verified against the compiler rather than written from the transcript:
`case1` `expect-error: NITPICK-REACH-003` at `62:1`, `case3` the same at
`58:1`, `case2` `expect-exit: 0`. The count moves from 36 of 42 to 40 headered
+ 3 exempt of 43 under `tests/`, and the exemptions are the three
`tests/probe/support/` modules, each with the reason written beside it.*

**The exemption list is diffed in both directions.** An exemption naming a file
that is not in the tree is itself a failure — because an exemption that
outlives its file is how a later file with the same name gets excused without
anyone deciding to excuse it. That is the second list, and *"every hole was
found by a check that diffs two lists, and none by a test"*.

**Commissioned, positive and negative**, before it was trusted: green over the
real tree; red when a header is removed (the exact gap that existed); red on a
stale exemption; red on a `.npk` in neither bucket.

*Alternatives declined:*

- **Fix the three headers and stop.** That fixes the instance and leaves the
  instrument blind, which is how the instance happened.
- **Require a marker on `src/**` too.** A library module has nothing to
  expect; the check would be satisfied by a marker that means nothing, which is
  worse than no marker. Its expectation is that it compiles, and check 2 is it.
- **Exempt `src/**` as a pattern rather than partition the tree.** A pattern
  exemption silently excuses anything later placed there. The partition makes
  an unowned file a *finding*, which is the property that was missing.
- **Defer it to 0.0.3 with the other tree checks.** The deferral is what left
  the gap open; and the sweep needs no harness, only a denominator.

---

### TM-116 — a probe's precondition gets a dedicated exit code, or it is indistinguishable from a verdict
**2026-09-05. Measured** at pin `0dfddac`, on both files, across six values of
`TZ`.

**The defect.** `tests/probe/probe09b_environ_view_returned.npk` needs
`TZ=Europe/Kyiv` exported. Its header said only `expect-exit: 0`. Run bare it
exited **10** — which is its own `string_byte_length(hit) != 14`, a substantive
code from its own map meaning *the returned view is not the entry*. That is the
single question the probe exists to ask, so an unmet precondition and a real
failure of the language were the same signal.

**And the file held up as the model had a quieter version of the same defect.**
`probe09_environ_split.npk` documents its precondition and exits a dedicated
**30** when `TZ` is absent — which is right, and is why it was the model. But
`TZ` **present and set to something else** landed on its substantive codes.
Measured before the fix:

| `TZ` | probe09 | probe09b |
|---|---:|---:|
| unset | 30 *(dedicated)* | **10** *(substantive)* |
| `Europe/Kyiv` | 0 | 0 |
| `Europe/Kiev` — the old IANA spelling | **0** | **0** |
| `Europe/KIEV` | **34** *(substantive)* | **13** *(substantive)* |
| `UTC` | **31** *(substantive)* | **10** *(substantive)* |
| `America/New_York` | **31** *(substantive)* | **10** *(substantive)* |

**The `Europe/Kiev` row is the sharp one.** Both probes exited **0** under the
*wrong zone name*, because everything either one checks — an 11-byte value,
`'E'` at the front, `'u'` next, `'v'` at the end, `'/'` at offset 6, and for 09b
a 14-byte entry with `'E'` at index 3 and `'v'` at index 13 — is equally true
of `Kiev` and `Kyiv`. So probe09's assertion was weaker than its name implied,
and nothing in either file would ever have said so.

*(A claim reached this subcycle that `TZ=Europe/KIEV` still exited 0. It does
not: probe09 exits **34**, because `'V'` is not `'v'`. The underlying point was
right and the spelling that demonstrates it is the mixed-case `Europe/Kiev`.
Recorded because the difference is the whole reason claims get re-run.)*

**The decision.** *A probe with a precondition states it in its header and exits
a code no substantive assertion in that file uses. Both files now use the same
two numbers for the same two conditions, so the pair reads as one instrument:*

- **30** — the `TZ=` entry is **absent** from the environment.
- **39** — it is **present and is not `TZ=Europe/Kyiv`**.

*In `probe09b` the precondition is checked by `tz_index`, a helper that returns
an INDEX and never a view — deliberately, so that the check cannot be answered
by the very mechanism under test. In `probe09` the check sits between locating
`TZ` and the first assertion about it, so 31…35 are now verdicts. Measured
after the fix: both files give 30 unset, 0 at `Europe/Kyiv`, and 39 at
`Europe/KIEV`, `Europe/Kiev`, `UTC` and `America/New_York`.*

**What this does not fix, and it is 0.0.2's.** `// expect-exit: 0` plus a prose
`PRECONDITION:` line is not something a runner can honour: `BUILD.md` B-5's
marker grammar has `// argv:` and no way to state an environment variable, so
the harness will run both probes bare and see 30. Two probes now depend on
that being resolved, and the resolution is a marker, not a wrapper script.

*Alternatives declined:*

- **Give `probe09b` exit 30 only.** It would leave `TZ=UTC` landing on 10 —
  which is the case that actually occurs, since a machine with `TZ` set to
  something is far commoner than one with it unset.
- **Make the probes accept any zone name.** They would then assert nothing
  about the split, which is what they are for.
- **Check the precondition with `tz_entry`, the function under test.** It
  reintroduces the defect in one line: a failed experiment and an unmet
  precondition become the same event again.
- **Widen the check to accept `Europe/Kiev` as an alias.** The probe is not
  about zone naming; it is about `environ()`. An alias would be a second thing
  the file quietly tolerates.

---

## The harness batch — cycle 0.0.2, measured against pin `0dfddac`

Five decisions, all produced by building the runner `BUILD.md` describes and
finding where the description and the compiler disagree. Four of the five
correct something this repository had already written down.

### TM-117 — there is no separate compilation, so a program links with the runtime and nothing else
**2026-09-05. Measured** at pin `0dfddac`. **Corrects `meta/roadmap/done/0.0/0.0.2.md`
P-16 and its §2 pipeline diagram.**

**What was written.** 0.0.2's plan drew the last step of the pipeline as
`ld.lld(p.o, ntime.o, npkrt.o)`, and P-16 said *"one build of the library per
run, reused by every program: the library compiles once to an object; each test
program compiles and links against it. A per-test rebuild is the difference
between a two-minute suite and a forty-minute one."*

**What `npkc` actually does.** Its usage line is
`npkc <root.npk> [-o out.ll] [--obligations DIR] [--elide …] [--extra-picky=…]`
— one root in, one `.ll` out, and **no flag that emits a translation unit
separately**. It compiles the whole module graph the root reaches, the prelude
included, into that one file. Measured on the smallest pair in this tree:

    npkc tests/probe/support/probe11_arms_lib.npk   ->  608 `define`s
    npkc tests/probe/probe11_failsafe_arms.npk      ->  613 `define`s

and 608 of the 613 are the SAME names, including the library's own
`npk.probe11_arms_lib.zone_count` and `npk.probe11_arms_lib.zone_offset_strict`.
So the importing program's object already contains everything the imported
module's object contains.

**The link the plan drew is an error, and it was run rather than argued:**

    ld.lld -static p11.o npkrt.o           -> exit 0
    ld.lld -static p11.o armslib.o npkrt.o -> exit 1, 121 lines of diagnostic,
        first: duplicate symbol: npk.prelude.int8:ToString.to_string

**The decision.** *A `program`-stage test links its own object with `npkrt.o`
and nothing else. The library is still built exactly once per run — emitted,
optimised, assembled and symbol-scanned — but as a **check in its own right**
rather than as an input to anything, and `build/ntime.o` is never linked into a
test.*

**P-16's reason survives its remedy, so the cost is measured instead of
avoided.** Every program re-emits the prelude, and at 0.0.2's twenty-seven units
the suite takes **65 s**, about 2.6 s per program with both legs (the two
2 000 000-iteration container probes and the 30 000-row table probe are 4.0–4.3 s
each). `run.py` prints the per-unit and total wall time on every run, so the day
this becomes a problem it is a number rather than a feeling. **The remedy, if
one is ever needed, belongs to `npkc` and not to this harness** — a library
that reshaped its module graph to dodge a compiler limitation is exactly what
`CLAUDE.md`'s "never work around a compiler defect" forbids, and this is a
missing feature rather than a defect.

*Alternatives declined:*

- **Link the library object anyway and pass `--allow-multiple-definition`.**
  It links, and it silently picks one of two copies of every prelude function.
  A suite whose correctness depends on which copy the linker chose is worse
  than a slow one.
- **Give each test its own module graph that excludes the library.** That is
  what already happens; the point of the entry was to test the library.
- **Wait for `npkg`.** O-N1/O-B1 are not on the compiler's 1.5 or 1.6 map, and
  a harness that cannot run until they land is not a harness.

### TM-118 — the runtime allowlist is derived from `npkrt.o`, not from `npkrt.ll`, and the scan cannot see a syscall
> **SUPERSEDED IN PART by TM-250 (2026-10-08, cycle 0.3.1)**: `check_purity` is
> one of TWO readings that answer "did this module touch the kernel" —
> `check_call_edges` reads the calls in `npkc`'s emission (`OPEN_QUESTIONS.md`
> O-X9, answered). The symbol scan still answers neither.
>
> **SUPERSEDED IN PART by TM-153 (2026-09-25).** Its "what the scan cannot
> see" paragraph says a module issuing a raw syscall has an *identical*
> undefined set to one that does not, 29 symbols each way. At compiler
> `c3bdae2` the two sets are 5 and 8, and at `aaffb87` they were already 2 and
> 5. The allowlist decision stands, and so does the conclusion that matters:
> the scan never FLAGS a syscall and is not a purity result. The text below is
> left exactly as written.

**2026-09-05. Measured** at pin `0dfddac`. **Corrects `BUILD.md` B-2 and
`meta/roadmap/done/0.0/0.0.2.md` P-14.**

**What was written.** Both said the undefined-symbol scan's allowlist is *"every
`define` in `runtime/npkrt.ll` plus `main`"*.

**That set is wrong in both directions.** Read at the compiler's `0dfddac`
against the `npkrt.o` this workbench actually links:

| | count |
|---|---:|
| `define`s in `runtime/npkrt.ll` | 166 |
| global defined symbols in `npkrt.o` | 111 |
| in the `.ll`, **not** global in the `.o` | **56** |
| global in the `.o`, **not** a `define` in the `.ll` | **2** |

The 56 are `internal` linkage — `npk_heap_init`, `npk_small_alloc`,
`npk_udivmod128` and 53 more — so they become local symbols the linker will not
resolve for anybody. **An allowlist holding them excuses a reference that then
fails at link**, which turns a build error into a link error a long way from its
cause. The 2 are `_start` and `npk_clone_raw`, which come from `module asm`
blocks (there are 28 in the file) and are invisible to any scan of `define`
lines; **an allowlist missing them fails a reference that would have linked.**

**And "plus `main`" is not enough either.** `src/lib.npk`'s object legitimately
references `@npk_failsafe`: `npkc` emits the prelude's trap paths into every
root, and the handler is the *program's* to supply. The first run of this scan
failed the library build on exactly that.

**The decision.** *The allowlist is derived from `$NPKRT`'s own ELF symbol
table, in two halves and both derived: what the runtime **provides** (its global
defined symbols) union what the runtime itself **requires** of the program (its
own undefined symbols, which are `main` and `npk_failsafe`). 113 symbols at this
pin. Nothing is written down, so nothing goes stale, and the list cannot
disagree with what the linker will accept because it is read from the artefact
the linker is given.*

**AND WHAT THE SCAN CANNOT SEE, STATED SO IT IS NOT CITED AS SOMETHING IT IS
NOT.** `npk_sys6` is the runtime's own generic syscall trampoline and is
therefore **in the allowlist by construction**, so a module that issues a raw
syscall and one that does not have **identical undefined sets**. This is
`nitpick-regex`'s RX-120 — measured there as a symbol diff coming out empty, 29
symbols each way — and it reproduces here: an `ntime` program's undefined set is
**29** symbols and `npk_sys6` is one of them whether or not anything calls it.
**A green symbol scan is not a purity result.** B-2's claim is "no C, ever", and
that is the whole of what it supports; `check_purity` (`TESTING.md` §2,
`SAFETY.md` S-10) is a **source-level** ban list over `src/` outside `src/host/`
and is the only thing that answers "did this module touch the kernel". It is
cycle 0.0.3's.

**The scan has been seen to fail.** Commissioned by hand at 0.0.2 against an
`npkc` wrapper that renamed one call target in the emitted IR: the run went red
at the library build and again at the program, naming
`ntime_c_helper_that_does_not_exist`, exit 1. The transcript is in
`meta/roadmap/done/0.0/0.0.2.md`.

*Alternatives declined:*

- **Read `runtime/npkrt.ll` and filter out `internal`.** It would give the
  right 111 and still miss the two `module asm` symbols, and it makes this
  harness depend on a path inside the **compiler's** repository — which B-10
  forbids for source and which the toolchain pin deliberately does not provide.
- **Write the list down and check it in.** P-14's own argument against itself:
  a written list goes stale the first time the floor gains a symbol, and the
  floor gained two between what the `.ll` shows and what the object provides.
- **Spawn `llvm-readelf` or `nm`.** A fourth tool outside the `[toolchain]`
  pin, whose text output nothing checks, under a rule that is law. P-13 already
  declined it and was right.
- **Claim the scan covers purity, since a syscall is rare.** It is exactly the
  claim RX-120 was raised to stop.

### TM-119 — a `program`-stage entry dispatches on the file's own header, which is a deliberate divergence from `npkg`'s `kind`
**2026-09-05. Settles O-X7.**

**The measurement, re-taken here rather than carried.** `tests/probe/*.npk` —
the plain non-recursive glob a `path` entry selects — is **26** files: **19**
carrying `// expect-exit:`, **7** carrying `// expect-error:`, none carrying
both, none carrying neither. The seven are `probe02c_narrow_refused`,
`probe02d_wide_literal_refused`, `probe10b_view_of_temporary_refused`,
`probe10c_view_of_move_param_refused`, `probe11b_arm_omitted_refused`,
`probe11c_import_arm_cost` and `probe11e_unused_import_refused`. A `[[test]]`
selects by **directory** and `kind` is per entry, so one entry cannot be true
about both halves.

**The decision.** *Within a `program`-stage entry the runner dispatches per
file, on the file's own header:*

- ***`expect-error:` present*** *— a refusal member. `npkc` must fail, and the
  **set** of codes it reports must **equal** the set the header names (B-7,
  D-237). Never assembled, never linked, never run.*
- ***`expect-exit:` present*** *— a run member. Emitted, scanned, assembled,
  linked and run at -O0, then again through `opt -O2` (B-3).*
- ***both*** *— a failure; they say contradictory things.*
- ***neither*** *— a failure and **not a skip**. It is the state the three*
  `missing_failsafe` *cases were in for two days (TM-115).*

**This is an extension of a mechanism the compiler's runner already has**, not
a new one: it already applies per-file membership rules inside a stage (*"a
`resolve`/`check` file with no `expect-error` is a fixture another file imports
and is skipped; a `compile`/`program` file some other file in its suite imports
is skipped"*). Ours differs in refusing rather than skipping, because a skip is
how a suite reports green while checking nothing.

**The cost, stated because it is the argument against.** `BUILD.md` §3 opens by
saying the harness mirrors the compiler's stage vocabulary *"so the eventual
move to `npkg` is a change of runner and not of suite"*, and this is a
divergence from that. It is written into `BUILD.md` §3 as **B-4c** so the day
`npkg` can build a library (O-N1, O-B1) the migration is a known item rather
than a discovery: either `npkg` grows the same rule, or the seven files move to
a directory of their own.

**It found something on its first run.** `probe02d_wide_literal_refused.npk`
reports **two** codes, `NITPICK-LEX-004` and `NITPICK-PARSE-002`; its prose said
in as many words that *"a harness entry for this file expects BOTH"* and its
header named only the first. The file that exists to state D-237's rule was the
file that broke it. Corrected in this commit.

*Alternatives declined:*

- **Move the seven into `tests/probe/refused/`.** It fits the schema exactly
  and needs no divergence — and it churns paths that `0.0.0.md`,
  `tests/probe/README.md`, `nitpick.toml` and several decisions cite by name,
  to buy conformance with a tool that cannot build this library and is not
  scheduled to. If `npkg` ever declines to grow the rule, this is the fallback
  and it stays cheap.
- **A second `[[test]]` entry with a `files` key.** The schema has no such key
  and `npkg` refuses a key the schema lacks, so the manifest would stop being
  a manifest.
- **Let the `probe` entry cover the nineteen and leave the seven to no
  entry.** Seven files no check owns, which is TM-115's failure exactly.

### TM-120 — a test states its environment in its header, and the harness constructs that environment rather than inheriting one
**2026-09-05. Measured** at pin `0dfddac`. **Extends `BUILD.md` B-5's marker
grammar** and discharges the half of TM-116 that TM-116 could not.

**The gap.** `probe09_environ_split` and `probe09b_environ_view_returned` need
`TZ=Europe/Kyiv`. TM-116 gave them dedicated exit codes so an unmet precondition
names itself — **30** absent, **39** present and wrong — and said plainly that
this *"is not something a runner can honour: B-5's marker grammar has `// argv:`
and no way to state an environment variable"*. Run bare, both are a red run the
harness cannot avoid.

**The decision, in two halves.**

*First: the marker.* **`// env: NAME=VALUE`**, one variable per line,
repeatable, in the header block. It joins `expect-exit`, `expect-error`,
`expect-error-at`, `expect-golden`, `stress` and `argv`. **A marker and not a
wrapper script**: the expectation belongs in the file with the test, which is
B-5's whole principle, and a wrapper is a second place for a test's truth to
live.

*Second, and it is the half nobody asked for: the environment is **constructed**,
never inherited.* A test program's environment is a fixed base plus its own
markers and **nothing from the harness's own environment**. Without this the
marker would be pointless: `probe09` exits 39 under `TZ=UTC`, so a developer
with `TZ` set in their shell and CI without it would get different verdicts from
the same tree — a suite whose answer depends on who ran it, which is what D-076
and B-4 exist to prevent.

**The base is NON-EMPTY, and that is measured rather than chosen.** Built with a
genuinely empty environment, `probe09_environ_split` exits **10** — its own
`env.len <= 0`, a substantive code meaning *`environ()` returned nothing*. That
is TM-116's failure through a second door: an unmet precondition arriving as a
verdict about the language. The probes were written against a shell environment,
which is never empty. The base is therefore one inert declared variable,
`NTIME_HARNESS=1`, which keeps `environ()` non-trivial and is identical on every
machine because it is declared here rather than inherited.

*Alternatives declined:*

- **A wrapper script, or an `env` key in `nitpick.toml`.** Both put a test's
  expectation somewhere other than the test. The manifest's `[[test]]` entries
  are per **directory**; these two probes want different environments from
  their twenty-four neighbours.
- **Inherit the environment and add the markers on top.** It is one line
  shorter and it makes every `environ()`-reading test's verdict a property of
  the operator's shell.
- **Empty base, and change probe09's exit 10 to a precondition code.** Exit 10
  is a real assertion about the language — *does `environ()` return the
  entries* — and rewriting a probe's assertion to suit the runner is the tail
  wagging the dog. A probe is never deleted (0.0.0 P-5) and its verdicts are a
  regression suite.
- **Pass `TZ` through from the harness's own environment when set.** The same
  defect, with an extra branch.

### TM-121 — the marker block is contiguous from line 1, and a marker-shaped line below it is a failure
**2026-09-05. Found by building the reader.**

**The hazard, and it is already in this tree.**
`tests/probe/defect/view_escape/case4_view_in_struct.npk:9` and
`case5_read_after_free.npk:15` each carry, in **prose**, the line

    // expect-error: NITPICK-BORROW-001".

— a wrapped continuation of a quoted sentence, at column zero, byte-identical to
a real marker but for the trailing `".`. Cycle 0.0.1's reader scanned the whole
leading comment for anything starting `// expect-`, so it would have read both
as markers.

**The decision.** *The marker block is the maximal run of marker lines starting
at **line 1**; it ends at the first line that is not one. The grammar is exact —
`//`, one space, a known key, a colon — so `//      expect-error: …` (six
spaces, the prose at `case3_view_returned.npk:17`) is not a marker and never
was. **A marker-shaped line below the block is reported and fails**, naming the
file and line.*

**Why a failure rather than a silent skip.** The line that matters is not the
prose already here; it is the `// stress: 40` somebody adds at line 20 of a file
next year, believing it took effect. That is a silent no-op, and a silent no-op
in an expectation is this repository's defining failure mode. The two prose
lines were indented by two spaces in this commit, which costs nothing and buys
a check that cannot be fooled.

*Alternatives declined:*

- **Accept markers anywhere in the leading comment.** It is what 0.0.1 did, and
  it makes the two prose lines above into expectations nobody wrote.
- **Warn instead of failing.** A warning in a green run is read by nobody.
- **Require the block to be the whole leading comment.** Every file here puts
  documentation under its markers, and that documentation is the most valuable
  thing in the directory.

---

## The self-check batch — cycle 0.0.3, measured against pin `0dfddac`

Five decisions, all produced by building `TESTING.md` V-14's self-check and
finding what a runner has to be able to do before it can be shown able to fail.
Two of them correct something this repository had already planned.

### TM-122 — a `sweep` declares its domain in its header and PRINTS the count it visited
> **SUPERSEDED IN PART by TM-161 (2026-09-25).** The domain it quotes, 7 304 485
> × 2, is 7 304 484 × 2: the range's first day was taken one day early. The
> marker and its rule stand. The text below is left exactly as written.

**2026-09-05. New marker, `// sweep-count: N`.** `BUILD.md` B-5 and B-9,
`TESTING.md` V-14 case 7 and the new V-16.

**The problem, and it is this library's most plausible way to be green and
wrong.** `ntime`'s strongest claim is an exhaustive sweep — V-2 and V-3: every
day in `[−9999-01-01, +9999-12-31]`, both directions, 7 304 485 × 2 — and **an
exhaustive loop that returns after one iteration exits 0 exactly like one that
ran to the end.** No exit code distinguishes them. Neither does wall time, on a
sweep that takes seconds. Nothing *outside* the program can tell the difference,
because the only evidence that the work happened is inside the process that did
it.

**The decision.** *A `sweep` member declares `// sweep-count: N` — the size of
the domain it must visit — and writes exactly one line `swept <N>` to stdout.
The harness requires the two numbers to be equal. A sweep member with no
`sweep-count` is a failure, not a skip; so is a `sweep-count` on a member of any
other stage, because there it is an expectation that does nothing (V-1f).*

**Why the evidence has to come from the program.** Every alternative that keeps
the program silent measures something other than the work: a timer measures the
machine, a coverage counter measures the compiler, and an exit code measures
nothing at all. The program is the only witness, so the design makes it testify.

**The three ways a sweep does not run, and all three are covered**, which is the
point — the marker alone would leave two of them open:

1. **the entry selects no files** — `run.py`'s `run_entry` fails an entry whose
   glob matched nothing, which is the rule the manifest already carried;
2. **`--quick` skipped the stage** — announced through the same `Report` object
   as every other verdict, so the transcript and the summary cannot disagree,
   and the run refuses to print the unqualified word GREEN;
3. **the program ran and did no work** — this marker.

*Alternatives declined:*

- **Reuse `expect-golden` and commit a golden file per sweep.** It works, and it
  costs a committed file per sweep to assert one integer. The marker says the
  same thing where a reader of the test will see it.
- **Have the harness time the sweep and fail a suspiciously fast one.** That is
  a threshold on somebody's machine, which is the shape D-076 and B-4 exist to
  keep out of this suite.
- **Let a sweep member without the marker run as an ordinary `program`.** It is
  the skip that makes a suite green while checking nothing, and this library
  already lost two days to one (TM-115).

### TM-123 — the `parse` stage asks `$NPKC` and reads the CODE FAMILY, because there is no parse-only mode
**2026-09-05. Measured** at pin `0dfddac`. **Corrects `BUILD.md` §3 and
`meta/roadmap/done/0.0/0.0.3.md` §2**, both of which name the compiler's
`tools/parse_check` as this stage's tool.

**What the plan assumed.** That the three frontend tools — `tools/parse_check`,
`tools/check`, `tools/resolve_check` — would be *"built once per run from the
pinned checkout"*.

**What is actually there.** They are `.npk` **source files**.
`tools/parse_check.npk` is 131 lines that `use` twenty of the compiler's
`src/frontend/` modules; `tools/check.npk` imports the whole driver pipeline.
Building either means building the compiler — from a working tree that is
**ahead of our pin and moving** — which W-18 forbids, and which would put an
**unpinned parser** behind a stage whose three sibling tools are held to an
exact LLVM patch release (D-204). A stage that asserts less than its neighbours
about its own provenance is the wrong shape for the one stage whose subject is
every file in the tree.

**And `npkc` has no parse-only mode.** Its usage line at the pin is
`npkc <root.npk> [-o out.ll] [--obligations DIR] [--elide …]
[--extra-picky=no-wildx]`. No `--parse`, no `-fsyntax-only`.

**The decision.** *The `parse` stage roots every `.npk` in the tree at `$NPKC` —
the pinned artefact — once each, and reads the FAMILY of any diagnostic that
comes back. `NITPICK-LEX-*` is declared in the compiler's
`src/frontend/diag_codes.npk` and `NITPICK-PARSE-*` in `parse_codes.npk`; every
other family in that tree belongs to a later phase, so a file reported with one
of those necessarily parsed. A file must parse unless its own header names a
parse-phase code.*

**Why that rule is exactly right for this tree, and it is not obvious.** Twenty-
six files here must NOT compile, and they are refused at `TYPE-009`,
`BORROW-001`, `BORROW-012`, `REACH-002` and `REACH-003` — every one of which is
a phase that only runs on something that parsed. Exactly **one** file in the
tree is expected not to parse (`probe02d_wide_literal_refused.npk`, a literal
outside the 64-bit envelope), and the stage's job is to confirm that it is
exactly that one. Measured: **50 = 36 parse cleanly + 13 parse and are refused
later + 1 does not parse**.

**It is a whole-tree stage and not a `[[test]]` entry**, and an entry naming it
is refused by name. `BUILD.md` §3's own Directory column for `parse` reads
*"every `.npk` in the tree"*, and that is the stage's whole value here: of the
50 files, the library build roots 1, the suite roots 27 and 3 more are reached
by `use` from a suite root, so **19 are put in front of the compiler by nothing
else** — the six `src/` placeholders, which `src/lib.npk` does not reach because
it re-exports nothing yet, and the thirteen reproductions under
`tests/probe/defect/`, the directory whose files went two days with no
expectation at all (TM-115).

**The cost is real, measured, and shrinking.** 40.1 s for the 50 files, because
`npkc` runs its whole pipeline and every root re-emits the prelude (TM-117); a
file that does not parse costs 0.03 s, since it fails at once and writes
nothing. The prelude cost is the compiler's own item and is being cut, so the
simple design is the right one to hold: it depends on no other stage's
membership and cannot silently un-cover a file.

*Alternatives declined:*

- **Extract the compiler at the pin and build the three tools.** Correct in
  principle and unavailable in practice: it is building the compiler, and the
  pinned artefacts this workbench distributes are `npkc` and `npkrt.o`. If the
  toolchain pin ever ships the frontend tools too, this decision is superseded
  rather than worked around.
- **Parse only the files no other stage roots.** Half the cost and a coupling
  to the suite's membership, so a `[[test]]` entry gaining a directory would
  silently stop the parse stage covering it.
- **Skip the stage.** It is the only thing that opens nineteen files.

### TM-124 — `accept` is DECLINED, not unimplemented, and the manifest says which
**2026-09-05.** Carries `BUILD.md` B-4b and TM-114 into the runner.

**The tension.** `meta/roadmap/done/0.0/0.0.3.md` §2 lists `accept` among the stages
this subcycle adds. `BUILD.md` §3 marks it *"(not used by this library)"* and
B-4b explains at length why, and `TESTING.md` §1 says *"the stage exists
upstream; this library does not use it"*. **The specifications are the
authority** (TM-002), so the plan is the document that is wrong.

**The decision.** *`accept` is refused by name with its reason, in the same
schema check that refuses an unimplemented stage — but as a different kind of
refusal. An unimplemented stage says "not yet"; `accept` says "not here, and
here is what to use instead".*

**Why the distinction is worth a decision.** *"Not yet"* invites a later session
to implement it. `accept` stops at *"accepted in silence"*, and this repository
holds the reproduction of exactly what that misses: a root with `main` and no
`failsafe` was accepted by `npkc` at exit 0 and refused only by the linker
(`tests/probe/defect/missing_failsafe/`, O-N11, TM-112). A runner that
implemented the stage would be offering the shape B-4b exists to keep out of
reach. The message names `compile` with `kind = "positive"` — judged on the RUN
— as the thing to write instead.

### TM-125 — CI never uses `--quick`, and the reason is a property of THIS library
**2026-09-05. Settles O-X5**, as its recommendation proposed, and the reasoning
is recorded because a later session under time pressure will want to reopen it.

**The decision.** *`--quick` is for a developer iterating on one function. No
CI workflow in this repository may pass it, and none does.*

**Why, and the argument is not "sweeps are cheap".** They are — V-3 says the
civil sweep runs in seconds — but cheapness is a fact about today's domain
sizes and would stop being an argument the moment a sweep got slow, which is
precisely when somebody would want the flag. The durable reason is what the
sweeps ARE: `TESTING.md` V-2 makes the exhaustive gate *the* gate for every
property that can be checked over its whole domain, and V-3 calls the civil
sweep **the strongest statement this library makes**. A CI run that skipped it
would be a CI run that concluded nothing — so the badge would be asserting
something no run had checked, which is worse than having no badge.

**And it is enforced by shape rather than by policy.** A `--quick` run announces
twice that it concludes nothing, prints a `SKIP` line per skipped entry through
the same `Report` object as every other verdict, and **refuses to print the
unqualified word `GREEN`**. So a `--quick` run pasted into a review reads as
what it is.

*Alternatives declined:*

- **Allow `--quick` on pull requests and run the full suite on `main`.** It is
  the arrangement that lets a sweep regression land and be discovered by
  somebody else's merge, and the bisect then spans every commit in between.
- **Leave it to reviewer discipline.** The flag exists to be convenient; a rule
  that depends on nobody reaching for it under deadline is not a rule.

### TM-126 — a tree check is COMMISSIONED, not merely written; `check_purity` and `check_host_isolation` go live now
> **SUPERSEDED IN PART by TM-250 (2026-10-08, cycle 0.3.1)**: `check_purity` is
> one of TWO readings that answer "did this module touch the kernel" —
> `check_call_edges` reads the calls in `npkc`'s emission (`OPEN_QUESTIONS.md`
> O-X9, answered). The symbol scan still answers neither.
>
> **SUPERSEDED IN PART by TM-153 (2026-09-25).** Its closing evidence — *"an
> identical undefined set … 29 symbols each way, diff empty, and reproduced
> here"* — is false at compiler `c3bdae2` (5 and 8) and was at `aaffb87` (2 and
> 5). The decision itself stands: every tree check is commissioned, and
> `check_purity` is the source-level answer the symbol scan cannot give. The
> text below is left exactly as written.

**2026-09-05. Supersedes the dormancy half of `meta/roadmap/done/0.0/0.0.3.md` P-21**
— which said `check_purity` and `check_host_isolation` are *"written now and
dormant"*, to go live at cycle 0.3 when `src/host/` exists.

**Why the plan said dormant, and what it got right.** P-21's reasoning is sound
and survives: *"writing them here means 0.3 turns them on rather than inventing
them, which is the compiler's rule that instruments precede the constructs they
guard."* The intent is that 0.3 inherits a working instrument.

**What building them showed.** `src/host/host.npk` already exists — as a
placeholder, but the check does not care — so both checks can RUN today, over
six files, and report `0` findings with the denominator printed. That is P-20's
own argument (*"`check_no_owning_fields` over an empty set is the right
answer"*) applied to these two, and there is no reason it applies to four of the
family and not to six.

**And a stronger thing became available.** The tree checks are pure functions of
a directory, so the self-check can plant a violation in a scratch tree and
require each check to find it — for nothing, in milliseconds, with no
compilation. **Nine planted violations, nine clean controls, on every full
invocation.** So `check_purity` is not merely live today; it has been *seen to
fail*, which is what 0.3's own note in `src/host/host.npk` asks for and which no
amount of dormancy would have delivered.

**The decision.** *Every tree check runs on every full invocation from the cycle
it can be written, and every one is commissioned in `selfcheck.py` §B against a
planted violation AND a clean control. A check that has never failed has never
been shown to work, and "written but not run" is the weakest state an instrument
can be in — weaker than absent, because absence is visible.*

**What 0.3 inherits instead.** Not a check to turn on: a check that is on, has a
denominator, and has been red. 0.3's job becomes the real one — planting a
`mono_now()` in `src/cal/` **and confirming the failing run says the right
thing about a real module**, rather than discovering on that day whether the
predicate works at all.

**And the boundary is stated wherever the check is described.** `check_purity`
is a **source-level** check. The build's undefined-symbol scan cannot answer the
question it answers: `npk_sys6` is the runtime's own syscall trampoline and is
in the allowlist by construction, so a module that issues a raw syscall has an
identical undefined set to one that does not — measured in `nitpick-regex` as
RX-120 (29 symbols each way, diff empty) and reproduced here (TM-118, B-2c). A
green symbol scan cited as a purity result is the failure mode, so the sentence
appears in `elf.py`, `checks.py`, `harness/README.md`, `BUILD.md` B-2c,
`TESTING.md` §2 and `CLAUDE.md` — six places, deliberately, because a reader
meets one of them at a time.

*Alternatives declined:*

- **Keep them dormant and print the dormancy** (the acceptance item as written).
  It is honest and it leaves two of the family unexercised for three cycles,
  which is exactly how an instrument arrives broken on the day it is needed.
- **Run them but do not commission them.** That is the state 0.0.2 ended in and
  named in its own §6: three checks commissioned by hand is not a runner.

---

### TM-127 — OVERWRITING a `Vec<T>` element discards one, so `vec_set` is the FOURTH entry that owes an element drop — **SETTLED; its reading of O-N17 is superseded by TM-136**

> **Read TM-136 next.** This decision's blockquote — *"the remedy is not
> available generically today"* — rests on O-N17, which is **FIXED** at pin
> `aaffb87`. The conclusion survives and the reason changed: the drop loop as
> `vec.npk` spells it is `NITPICK-MOVE-001`, and `NITPICK-TYPE-046` does not
> fire inside a generic body (O-N19). *(Note added at cycle 0.0.6 — D5. Zero
> of this file's 68 `TM-` headings carried a forward pointer, though
> `CLAUDE.md` names the pattern and the compiler follows it in 11 of its
> 266. A reader arriving here got the superseded reason with nothing to
> follow.)*

**2026-09-05, cycle 0.0.4. Extends TM-106 and amends `SAFETY.md` S-18b and
`meta/roadmap/done/0.0/0.0.4.md` §2's note**, both of which name three
element-discarding entries and there are four.

**What the documents said.** `0.0.4.md` §2: *"Three of those entries discard
elements and none of their postconditions says so — `vec_free`, `vec_clear` and
`vec_truncate`."* S-18b states the same obligation against the same three, and
`probe06_generic_vec.npk`'s header lists the same three.

**The fourth is `vec_set`,** and it is the least visible of them: `vec_free`,
`vec_clear` and `vec_truncate` all *sound* like they discard something, and
`vec_set` sounds like it replaces one. It discards the element that was there,
and nothing drops it.

**Measured, 2 000 000 overwrites of one occupied `Vec<string>` slot at pin
`0dfddac`, with the committed pair `tests/probe/probe12_set_overwrite_leak.npk`
and `probe12b_set_overwrite_drop.npk`, which differ in one statement and BOTH
EXIT 0:**

| | peak RSS | `ulimit -v 65536` | `ulimit -v 3072` |
|---|---|---|---|
| overwritten in place | 125 184 KiB | **exit 92**, `HeapOom` | exit 92 |
| outgoing moved out first | 1 596 KiB | exit 0 | exit 0 |

**It is NOT a compiler defect, and two controls are what established that** —
the first reading was that it contradicts the compiler's D-186, whose title is
*"overwriting an owning field or managed element drops the old value"*:

- **Control A** — the same 2 000 000 overwrites into a **local binding**
  (`s = string_concat(…)`): **1 660 KiB**, clean under a 64 MiB cap. A binding
  drops its old body, exactly as D-186 says and as `PLAYBOOK.md` records.
- **Control B** — the same overwrites written **directly at the site**, no
  function call anywhere: **125 184 KiB**, `HeapOom` under the cap — identical
  to the leaking half.

So the property belongs to the **destination**, not to the call: D-186's
*managed* element drops and a `wild T->` element does not, because `wild` is
the manual regime and the manual regime does not drop for you. That is the same
sentence that makes `vec_free` the caller's job, and TM-106 is its other half.

**The decision.** *Every operation that overwrites or discards a `Vec<T>`
element owes an element drop at an owning `T` — `vec_free`, `vec_clear`,
`vec_truncate` **and `vec_set`**, and any later in-place update. `vec_push` is
exempt and the reason is worth stating, because the two lines of code are
identical: it writes at `count`, which is past the last live element by
construction, so there is nothing there to discard.*

**And the remedy is not available generically today** (O-N17): a generic
`vec_set<T>` that moves the outgoing element into a dying local is accepted by
`npkc` at exit 0 and refused by `llc`. Both halves of the committed pair are
therefore written at the instantiation (`Vec<string>`), which is where S-18b
already puts element lifetime — and which is why `vec_pop<T>`'s row is HELD
(blocked on O-N17, see `0.0.4.md` §2) rather than the subcycle choosing between
a `vec_set` that leaks and one that does not link. The rest of 0.0.4 was built:
the defect blocks one row of one table, not a layer.

*Alternatives declined:*

- **Treat it as a restatement of TM-106 and add nothing.** TM-106 is about a
  container being *freed*; a reader applying it to `set` has to make an
  inference the document does not offer, and the three-entry list actively
  discourages it by being explicit and short.
- **Say it in a comment on `vec_set`.** `CLAUDE.md`: a specification that turns
  out to be wrong is amended by a decision, never by a comment.

### TM-128 — the element-drop pair's "under 768 KiB" is not reproducible; the bound is a 3 MiB address space, and 2 MiB is the machine's floor
**2026-09-05, cycle 0.0.4. Corrects a number carried by `SAFETY.md` S-18b (1),
`meta/roadmap/done/0.0/README.md` (1), `meta/roadmap/done/0.0/0.0.4.md` §6 (1),
`tests/probe/probe06_generic_vec.npk` (2) and `meta/roadmap/done/0.0/0.0.0.md` (2)**
— and the arithmetic is written out because this decision first stated it
wrongly:

    7 sites in 5 files = 1 + 1 + 1 + 2 + 2

**This entry originally said "six sites in five files", which does not equal its
own enumeration.** Re-derived 2026-09-05 by the subcycle's second worker: the
sweep `grep -rn '768 KiB\|at 768\|768,\|under 768\|768 K'` over the whole
working tree outside `.git` and `.internal` returns **15 candidates**, and
because the property is *"asserts the old figure as a live claim"* rather than a
lexical one, **reading is the verdict**: **6 assert it** (the 7 above less
`SAFETY.md`, corrected in the same diff that wrote this decision) and **9 are
this correction's own text** — 15 = 6 + 9. One unrelated hit, the timestamp
`-2041768800i64` in `probe04b_emission_shape.npk`, is excluded by the pattern
and named here so the exclusion is reviewable rather than silent.

**The claim.** *"The corrected half completes 2 000 000 iterations in UNDER 768
KiB (clean at 768, `HeapOom` at 512)."* It was measured at pin `94874ce` and the
0.0.4 dispatch asked for it to be re-measured rather than inherited.

**What re-measuring found, at pin `0dfddac`, on `probe06c_element_drop`:**

    ulimit -v   131072  65536  32768  8192  4096  3072  2048  1024   768
    exit             0      0      0     0     0     0   127   127   127

**and the control that says what the 127s mean:** `/bin/true` under the same
caps also fails to exec — *"failed to map segment from shared object"* — at
2048, 1024 and 768, and succeeds at 4096. **So ~2 MiB is this machine's exec
floor for any process, and a run "clean at 768" is not something this mechanism
can produce.** The 512 figure is below the same floor.

**The corrected numbers,** and they are *better* than the ones they replace,
because one of them was never a measurement at all:

| | peak RSS | smallest clean `ulimit -v` |
|---|---|---|
| `probe06b_element_leak` | 125 184 KiB | 131 072 (92 at 65 536) |
| `probe06c_element_drop` | **1 660 KiB** | **3 072** |

**The leaking half is unchanged to the kilobyte** — 125 184 KiB, `HeapOom` at a
64 MiB cap — so S-18b's finding stands and only its remedy-side bound moves.

**And the peak-RSS figure for the remedy half is now real.** S-18b says to quote
the address-space bound and not a peak RSS, because `/usr/bin/time -f %M`
reported **0 KiB** for these static binaries at the earlier pin. It does not
report 0 here: it reports 1 660 KiB, and 1 596 KiB for TM-127's twin. The gauge
under-reports a *small* RSS; it does not under-report this one. So both figures
can now be quoted, and the arithmetic between them is checkable:

    125 184 − 1 660 = 123 524 KiB retained over 2 000 000 orphaned elements
                    ≈ 63 bytes each, for a 35-byte body in a 64-byte size class

which is the corroboration the old pair of numbers could not offer, since one
of them was zero.

**The decision.** *Quote **peak RSS 1 660 KiB and a 3 MiB address-space cap**
for the remedy half, never "under 768 KiB". Any future address-space bound in
this repository is taken with a `/bin/true` control at the same cap, because
below about 2 MiB every exit code on this machine is the loader's.*

**How the six sites are corrected, which differs by what the file is.** The two
specification-and-plan sites (`SAFETY.md` S-18b, `0.0.4.md` §6) and the cycle
checklist take the new numbers with this decision cited. The two record sites in
`0.0.0.md` and the two in `probe06_generic_vec.npk`'s header keep their original
text and gain a **dated note** saying what it previously said and how the
correction was obtained — `PLAYBOOK.md`'s rule, that a correction to a committed
transcript is *added* and never *substituted*.

*Alternatives declined:*

- **Silently update the number everywhere.** It would leave two committed
  transcripts asserting they faithfully record a run that reported something
  else, which is the specific failure that rule exists to prevent.
- **Record it as "unchanged, probably".** The dispatch asked for a
  re-measurement precisely because "probably unchanged" is what the re-pin
  discipline refuses, and here the assumption would have been wrong.

### TM-129 — the accessor reinstates the language's OWN bounds guard with `#wild_slice`, rather than two hand-written comparisons
**2026-09-05, cycle 0.0.4. Settles the mechanism `SAFETY.md` S-17b and cycle
0.0's checklist require, and amends S-17b to say HOW its `0 <= i` half is
discharged.**

**The obligation.** S-17b: `Vec<T>.items` is a bare pointer, `ExprIndexExpr`
emits `emit_bounds_guard` on `TY_SLICE`, `TY_ARRAY` and `TY_SIMD` and not on
`TY_POINTER`, so *"the accessor pair is the only bounds check that exists"* —
and *"Signedness is half the check … Every accessor checks `0 <= i` as well as
`i < count`."* The obvious implementation is two `if`s.

**The decision.** *Every `Vec<T>` accessor lays a length-carrying slice over the
block and indexes that:*

```nitpick
func:vec_at<T> = T(Vec<T>->:v, int64:i) never fails {
    T[]:s = #wild_slice<T>(v.items, v.count);
    pass s[i];
};
```

*The slice is laid over `count`, never over `cap`.*

**Four things measured before choosing it, at pin `0dfddac`, committed as
`tests/probe/probe13_vec_bounds_guard.npk` and its three twins:**

1. **It traps past the end** — `probe13b`, `i == count` with room at that index
   because `cap` is larger: **exit 94**, `OutOfBounds`.
2. **It traps on a negative index** — `probe13c`, `i == -1`: **exit 94**, and
   the accessor contains **no `i >= 0` comparison at all**. The mechanism is
   read out of the compiler rather than inferred: `emit_bounds_guard` emits a
   single `icmp ult i64` — *unsigned* — and `index_as_i64` sign-extends first,
   so the compiler's own comment applies verbatim: *"a negative index of any
   width becomes a huge unsigned value and ONE unsigned compare rejects both
   `negative` and `past the end` (D-070)."* **So S-17b's two halves are
   discharged by one compare, and the second hand-written `if` would be dead
   code a reader still had to maintain.**
3. **The unguarded spelling really does return a wrong value** — `probe13d`,
   the same read through `v.items[i]` with a sentinel planted in the slot past
   `count`: **exit 0, and the sentinel comes back as an element.** Until this
   probe, TM-108 and S-17b rested on a *reading* of the emitter and nothing in
   this repository had ever run an out-of-range `Vec` index.
4. **It costs a consumer nothing** — and this is the measurement that removes
   the only argument against it. `NITPICK-REACH-003` bills a program importing
   a `vec.npk` with the guarded accessor **six** identities, and one with the
   bare-pointer accessor **the same six**:

       6 = 4 (S-4b's floor) + 1 (IntOverflow, from `n * #size_of<T>()`)
                            + 1 (OutOfBounds, from the index)

**And item 4 is worth more than the decision it settles.** The reachability
analysis arms `OutOfBounds` for a **bare pointer** index — for which no guard is
emitted at all — so every consumer of an unguarded `Vec` is compelled to write
an arm for a trap that *cannot fire*, while the read it is meant to protect
returns a wrong value in silence. **The arm bill, which is the one artefact a
library author reads when asking what can go wrong, is byte-identical between
the safe spelling and the unsafe one.** That is why TM-108 went unnoticed as
long as it did, and it is the same name-versus-mechanism shape as the `exit 0`
leak gate and the undefined-symbol scan. Adding the guard makes the arm honest;
it does not add it.

**It works from an imported module, not only from a root** — measured, because
`src/core/vec.npk` will be imported and `#wild_slice` is documented
`wild`-context-only: a two-file consumer built end to end returns **exit 94**
from an out-of-range `vec_at`.

*Alternatives declined:*

- **Two explicit comparisons.** They are what the checklist literally describes,
  and they are a second implementation of D-070 that can drift from it. One of
  the two would also be provably dead (item 2), and dead code that looks
  load-bearing is worse than none.
- **`fail` an error identity on an out-of-range index.** `core` declares no
  error (`SAFETY.md` S-4) and the budget is three with a ceiling (S-2); an
  accessor is not where a fourth identity gets spent, and a precondition
  violation is a caller's bug rather than a runtime condition.
- **Return a fallback value.** It converts a caller's bug into a wrong answer,
  which is precisely the failure mode S-17b exists to remove.

### TM-130 — the ten `VerificationKeyword` spellings are reserved, and none of them was in any table here
**2026-09-05, cycle 0.0.4. Adds them to `BUILD.md` §7 and `CLAUDE.md`.**

**How it was found.** A local named `old` — the natural name for the element
`vec_set` is about to discard — refused to parse, and the diagnostic named the
punctuation rather than the name:

    NITPICK-PARSE-001 …:47:6: expected `;`, found `:`
    NITPICK-PARSE-001 …:47:28: expected `;`, found `)`

pointing at the **colon** in `T:old = move(…)`. This is the `stack` failure
mode `PLAYBOOK.md` §10 records — *"it does not fail where you wrote it"* — with
a different keyword and the same hour available to lose.

**The full set, measured one at a time** at pin `0dfddac` by declaring
`int64:<name> = 1i64;` and reading `npkc`'s status beside its artefact. **All
ten are refused, 10 of 10:**

`prove` · `assert_static` · `requires` · `ensures` · `acquires` · `gives` ·
`invariant` · `old` · `result` · `pure`

They are `LEXICAL_REFERENCE.md`'s `VerificationKeyword` production; `old`,
`result` and `pure` were added by the compiler's **D-221** at its 1.5.1, whose
own note records that adding them renamed *"two locals and one field"* in the
compiler itself. `old`'s token is `KwOld` and `result`'s is `KwResultValue`.

**What made it worth a decision rather than a fix.** **Nine of the ten appear in
no reserved-word table anywhere in this ecosystem**, and none of the ten appears
in either of this repository's two — `BUILD.md` §7's table (0 of 10) or
`CLAUDE.md`'s list (0 of 10). Only `gives` is listed, in `PLAYBOOK.md` §10.

**And two of them are actively invited by this library's own documents.**
`0.0.4.md` §2's API table writes `ensures v.count == old(v.count)`, and
`VERIFICATION.md` P-3 writes `ensures (result.year >= YEAR_MIN …)`. So a reader
meets `old` and `result` **as things to write**, in the contracts this cycle is
required to write as comments, and has no way to learn from these documents that
they cannot also be locals. The words are not merely reserved; they are reserved
*and* prominent *and* undocumented, which is the combination that costs an hour.

**The decision.** *`BUILD.md` §7's table and `CLAUDE.md` carry all ten, with the
substitutions this library uses: **`outgoing`** for a value being replaced,
**`answer`** for a computed result, and `prev`/`dying` where they read better.
A verification keyword is never a local name here.*

*Alternatives declined:*

- **List only `old`, the one that bit.** `state-impact-and-full-extent`: the
  next session hits `result`, which is likelier still.
- **Wait for the compiler's 1.5 to make them live and list them then.** They are
  live *as tokens* now, at this pin, which is the only thing that decides
  whether a file compiles.

### TM-131 — `ulimit -v` cannot measure the remedy half AT ALL, because its bound and `/bin/true`'s are the same bound; the element-drop gate is the LEAKING half's refusal and the peak-RSS pair
> **SUPERSEDED IN PART by TM-186 (2026-09-26).** Its CONTROL, not its
> conclusion. `/bin/true` measured the dynamic loader at `0dfddac`; at
> compiler `c3bdae2` a Nitpick program that allocates nothing takes HeapOom
> below about 10.5 MiB, where `/bin/true` runs from 2.75 MiB, so the control
> for this runtime is that floor program. The pair — one shared 64 MiB cap,
> opposite outcomes — stands, and since cycle 0.1.4b the harness runs it. The
> text below is left exactly as written.
**2026-09-05, cycle 0.0.4. Refines TM-128, which is confirmed in every figure
it states, and corrects the inference TM-128 and `0.0.4.md` §6 draw from it.**

**What TM-128 established, re-measured independently here and reproduced to the
kilobyte** at pin `0dfddac`, each status paired with the artefact or gauge it
produced:

| | peak RSS | exit at `-v 65536` |
|---|---|---|
| `probe06b_element_leak` | **125 184 KiB** | **92**, `HeapOom` |
| `probe06c_element_drop` | **1 660 KiB** | **0** |

**What TM-128 did not test, and what it changes.** TM-128 bisected
`3072 → 2048` and found `/bin/true` failing below ~2 MiB, and concluded *"the
bound is a 3 MiB address space"*. Bisecting the gap shows the two curves are
**the same curve**:

    cap (KiB)   2560  2688  2816  2944  3008  3072
    /bin/true    127   127     0     0     0     0
    probe06c     127   127     0     0     0     0

**At every cap tested, `probe06c` and `/bin/true` return the SAME exit code**,
and both cross between **2688 and 2816 KiB**. So 3 MiB is not a fact about
`probe06c`; it is a fact about this machine's loader. `probe06c`'s own
requirement is **≤ 2816 KiB and not measurable by this mechanism**, which the
peak RSS corroborates: 1 660 KiB is *below the floor at which anything execs*.

**The decision, and it is about what the gate asserts.** *"`probe06c` is clean
at a 3 MiB cap" is not an assertion about `probe06c`* — `/bin/true` passes it
too, and so would a `probe06c` that had been silently emptied. **A gate that a
trivially correct program and a trivially empty one both pass is not a gate.**
So the element-drop pair is asserted by the two things that do discriminate:

1. **`probe06b` takes exit 92 at `ulimit -v 65536` and `probe06c` takes exit
   0 at the same cap.** One cap, two programs, opposite outcomes, and 64 MiB is
   twenty-three times the loader floor so neither result is the loader's.
2. **The peak-RSS pair, 125 184 KiB against 1 660 KiB**, whose difference is
   checkable against the thing being leaked:

       125 184 − 1 660 = 123 524 KiB over 2 000 000 orphaned elements
                       ≈ 63 bytes each, for a 35-byte body in a 64-byte class

*Never quote a low `ulimit -v` as a program's bound without the `/bin/true`
control **at the same cap**, and if the control fails with it, the number
measures the machine.* TM-128 already required the control; this entry is what
happens when it is run at every point rather than at the ends.

*Alternatives declined:*

- **Leave the 3 MiB figure as the gate and note the caveat.** The figure would
  stay in the acceptance as something to assert, and the next worker asserts it,
  and it passes for a reason unrelated to the library. That is the same
  name-versus-mechanism failure as the `exit 0` leak gate and the arm bill —
  the third in this repository, and the second found in this subcycle.
- **Report it as agreeing with TM-128 and move on.** The figures do agree; the
  conclusion drawn from them does not survive the two extra rows. Recording
  agreement would have carried the wrong gate forward under a confirmation.

### TM-132 — O-N17 blocks FIVE rows of the `Vec<T>` table and not one, because all five are one primitive; the library ships `Vec<T>` at a NON-OWNING `T` and says so — **SETTLED; the RESTRICTION stands, its REASON is superseded by TM-136**

> **Read TM-136 next.** The restriction to a non-owning `T` is unchanged and
> is now stronger, not weaker: O-N17 is fixed and the restriction rests on
> **O-N19** — `NITPICK-TYPE-046` unenforced inside a generic body, which no
> compiler check and no leak gate can catch. This is the decision a reader
> reaches when asking *why is `Vec<T>` restricted*, so the forward pointer
> matters most here (D5, added at cycle 0.0.6).
>
> **And at cycle 0.1.0b, read TM-150.** O-N19 is fixed at compiler `c3bdae2`,
> so the restriction no longer rests on it; it stands on the four element drops
> `Vec<T>` does not perform at an owning `T`.
>
> **And at cycle 0.2.0b, read TM-214.** The restriction is the type's —
> `Vec<T: Copy>` — so the compiler refuses an owning `T` wherever it is
> written, and the four drops are owed at no `T` the type admits.

**2026-09-05, cycle 0.0.4. Establishes the extent of O-N17, amends `SAFETY.md`
S-18c and `0.0.4.md` §2's API table, and settles what `src/core/vec.npk` ships.**

**What was believed.** O-N17 was raised, and ratified at re-dispatch, as
blocking **one row** of `0.0.4.md` §2's nine-row table — `vec_pop<T>` — on the
argument that *"the defect blocks one row of one table, not a layer of the
library"*. That argument's conclusion survives. Its premise does not.

**What the primitive actually is.** Not "popping". It is

    T:x = move(v.items[i]);        // inside a GENERIC function, at an OWNING T

and **five of the nine rows are built on it** — `vec_pop` returns the moved
value, `vec_set` overwrites after it, and `vec_clear`, `vec_truncate` and
`vec_free` each drop in a loop around it. A loop is a different *caller*, not a
different primitive.

**Measured at pin `0dfddac`, every owning case with a non-owning control built
from the SAME source text, each status beside its artefact:**

| shape | `T` | `npkc` | `llc` | link+run |
|---|---|---|---|---|
| move out and return (`vec_pop`) | `string` | 0, `.ll` | **1, NO OBJECT** | — |
| move out and overwrite (`vec_set`) | `string` | 0, `.ll` | **1, NO OBJECT** | — |
| move out and drop, loop (`vec_clear`) | `string` | 0, `.ll` | **1, NO OBJECT** | — |
| move out and drop, countdown (`vec_truncate`) | `string` | 0, `.ll` | **1, NO OBJECT** | — |
| **all four, same source** | **`int64`** | **0** | **0, object** | **0, exit 0** |

Every owning failure is the same diagnostic, `use of undefined value
'@npk.vacant.<dty>'`. The controls are what make the boundary exact rather than
suspected: **generic × owning × move-out, and no two of the three.**

**So the four rows that are UNAFFECTED are `vec_init`, `vec_reserve`,
`vec_push` and `vec_at`** — and `vec_push` is unaffected for TM-127's reason,
that it writes past the last live element and so moves nothing out.

**The decision.** *`src/core/vec.npk` ships all nine rows **at a non-owning
`T`**, which is every use `ntime` has. `vec_pop<T>` ships too — it is correct at
a non-owning `T` and that is the only `T` this library instantiates. What is
**not** shipped, and is recorded as blocked rather than approximated, is the
**element-drop path at an owning `T`**: `SAFETY.md` S-18b already puts element
lifetime **at the instantiation**, and the sanctioned spellings are
`probe06_generic_vec.npk`'s `free_names` and `probe12b`'s `vec_set_string`,
both concrete and both measured clean.*

**Why this is a restriction and not a workaround (W-11).** The distinction is
whether library code is bent around the bug. None is: every function here is the
one that would have been written anyway, and the restriction was **already one
of the two options the plan offered** — `0.0.4.md` §2 required each
element-discarding entry to have *"an element-drop path for an owning `T` **or a
stated restriction to non-owning ones**"*, written before this defect was known.
The defect removes the first option; it did not invent the second. **What would
have been a workaround** is a generic `vec_clear<T>` that silently does not drop,
shipped without saying so — leaking at an owning `T`, passing `exit 0` because
D-151 cannot see a managed body (TM-106), and reading later as a design choice.

**The restriction is CHECKED and not merely stated**, which is the difference
between this and a house rule: `check_no_owning_fields` already refuses an
owning field in a table, and `src/core/vec.npk` carries the restriction in its
header beside the reproduction path.

*Alternatives declined:*

- **Hold all five rows and ship four.** It would leave `Vec<T>` without
  `vec_free`, so no `Vec` could be released at all, and D-151 would trap `exit
  0` on every program that made one. The defect would have taken the layer.
- **Report agreement with the one-row reading.** Two shapes were tested before
  the reading was questioned and both failed; a third (`vec_set`) was asserted
  by TM-127 and had never been run. Confirming "one row" would have shipped a
  generic `vec_clear<T>` that does not drop.

### TM-133 — `Bytes` has NO `free`, and the plan's operation list is corrected
**2026-09-05, cycle 0.0.4. Corrects `meta/roadmap/done/0.0/0.0.4.md` §3, which lists
`free` among `Bytes`' operations.**

**What the plan said.** §3: *"`init`, `push`, `extend`, `extend_str`,
`put_uint`, `put_int`, `len`, `view` …, `take` …, `clear`, `free`."*

**Why `free` cannot exist.** `Bytes`' body is a `buffer`, and the compiler's
`TYPE_REFERENCE.md` §23 lists `buffer_free` among the things **deliberately not
landed**: *"the managed drop IS the free; manual reclaim is the `wild` regime's
spelling"*. There is no reclaim function to call, so a `bytes_free` could only
be a no-op.

**And a no-op named `free` is worse than no function.** It teaches a caller to
pair something that needs no pairing, and — in a repository where `Vec<T>`'s
`vec_free` is genuinely mandatory and a missed one traps `WildLeak` at `exit 0`
— it would read as the same obligation applying to both types. That is exactly
the distinction P-24 exists to draw: `Vec<T>` is `wild` and manual, `Bytes` is
managed and automatic, and the two files differ because the regimes differ.

**The reclaim path is MEASURED rather than assumed**, because TM-127 found the
contrary behaviour one field-kind away. Overwriting the `body` field drops the
old buffer: 4096 rounds of allocate-copy-overwrite at 64 KiB each — **256 MiB
of churn — peaks at 1 660 KiB**. Three points on that axis are now measured and
they agree with D-186 as written:

| destination | overwritten | measured |
|---|---|---|
| managed local binding | **drops** | 1 660 KiB (TM-127 control A) |
| **managed struct field** | **drops** | **1 660 KiB (this decision)** |
| `wild T->` element | **does NOT drop** | 125 184 KiB (TM-127) |

**The decision.** *`Bytes` declares no `free`, and `src/core/bytes.npk`'s header
says why in the file rather than only here. `0.0.4.md` §3's list is corrected.*

*Alternatives declined:*

- **Ship a no-op `bytes_free` "for symmetry with `Vec`".** The symmetry is
  false; the types are in different memory regimes and that is the design.
- **Ship one that zeroes `len`.** That is `bytes_clear`, which exists and is
  named for what it does.

### TM-134 — `uint64`'s maximum is a CONSTANT spelling, not an expression; D-148 does not say so, and this cost a red run twice in one hour
> **SUPERSEDED IN PART by TM-149 (2026-09-25).** Its spelling is refused at
> compiler `c3bdae2`: `0u64 - 1u64` is `NITPICK-TYPE-076` even as a `fixed`
> initialiser (the compiler's D-310), and D-311 makes `~0u64` the spelling. Its
> lesson — a named constant, declared once, never an expression in a function
> body — stands. The text below is left exactly as written.

**2026-09-05, cycle 0.0.4. A language fact, measured at pin `0dfddac`, that the
compiler's `LEXICAL_REFERENCE.md` states incompletely.**

**What the document says.** D-148: *"Values outside the envelope are constructed,
not spelled: `uint64` above 2⁶³−1 (`0u64 - 1u64` is the maximum) …"* And the
envelope really is the **signed** 64-bit one regardless of suffix — measured:
`9223372036854775807u64` scans, `9223372036854775808u64` is `NITPICK-LEX-004`,
and so is `18446744073709551615u64`.

**What it does not say.** *`0u64 - 1u64` works as a `fixed` initialiser and
TRAPS as a runtime statement.* Measured both ways, with the un-foldable form
(`0u64 - argv.len`) as the control:

| spelling | result |
|---|---|
| `fixed uint64:U64_MAX = 0u64 - 1u64;` | **correct value** — verified `/2 == int64 MAX` and `%10 == 5` |
| `uint64:u = 0u64 - 1u64;` in a body | **`IntOverflow`, exit 93** |
| `0u64 - z` where `z` comes from `argv` | **`IntOverflow`, exit 93** |

D-210 makes plain integer arithmetic trap, an unsigned `0 - 1` underflows, and
only the constant-folded form never executes the subtraction. Both facts are
correct on their own; the sentence that joins them is missing.

**It cost a red run TWICE IN ONE HOUR**, which is why it is a decision and not a
comment. `tests/unit/bytes_put_int.npk` exited 93 on its first green compile —
and the diagnosis was briefly that `put_int` was negating at `int64` MIN, which
is the failure that test exists to catch, so the wrong conclusion was the
*available* one. Then `tests/unit/limits_named.npk`, written minutes after the
first was fixed and documented, made the identical mistake.

**The decision.** *Where this library wants `uint64`'s maximum it declares a
`fixed` constant and uses the name. The expression is never written in a
function body. Both test files carry the reason at the declaration.*

**And the narrowing rule beside it, since they were met together:** there is no
checked narrowing (TM-105), so `d =>! uint8` is the only spelling and TM-105
requires the range check to be written by hand — in `bytes_put_uint` it is
written **by construction**, `d = x % 10u64` giving `d ∈ [0,9]`, and the comment
says so rather than leaving a bare `=>!`.

*Alternatives declined:*

- **Treat it as a compiler defect and stop.** It is not one: both behaviours
  follow from decisions that are individually correct and documented. What is
  wrong is a documentation gap in a sibling repository, which this library
  records and reports rather than fixes.
- **Use `9223372036854775807u64 * 2u64 + 1u64`.** It traps for the same reason,
  and it is arithmetic a reader has to verify instead of a name.

### TM-135 — the compiled tzdb is 475 006 bytes of read-only data, not ≈348 KiB; the estimate was wrong in four independent ways and `ZONE_MODEL.md` §3 is amended
**2026-09-05, cycle 0.0.5. Closes O-X2, settles O-Z1, amends `ZONE_MODEL.md`
§3 and `meta/research/tzdb-size.md`.**

**The measurement.** A real zone table was emitted from tzdata **2026c** at
`/usr/share/zoneinfo` — the release `ZONE_MODEL.md` Z-4 pins and the one the
estimate was taken from, so the two numbers are comparable — compiled, linked
and run. The spike is `meta/scratch/tzdb_spike/` (P-28: throwaway, and named
throwaway); `TRANSCRIPT.txt` there has every command with its exit status
beside the artefact it produced.

**The tables, read off the object with `nm -S` rather than computed:**

| symbol | bytes | = rows × width |
|---|---|---|
| `TRANSITIONS` | 434 928 | 27 183 × 16 |
| `TYPES` | 20 104 | 2 513 × 8 |
| `ZONES` | 12 516 | 447 × 28 |
| `NAME_POOL` | 6 592 | 6 592 × 1 |
| `ABBR_POOL` | 866 | 866 × 1 |
| **total** | **475 006** | **463.9 KiB** |

434 928 + 20 104 + 12 516 + 6 592 + 866 = **475 006**, and every one of the five
symbols is `R` in `nm` — read-only data, global.

**With `POSIX_RULES` at its real cardinality** — 447 rows of 32 bytes = 14 304,
emitted with placeholder contents because Z-12's footer parsing is 0.5's work
and only the row *width* matters to a size question — the total is **489 310 B
= 477.8 KiB**.

**The three artefact sizes P-29 asks for**, four-table variant, three runs each
and the object byte-identical every time:

| | four tables | + `POSIX_RULES` |
|---|---|---|
| emitted `.npk` | 2 040 106 B | 2 156 824 B |
| emitted `.ll` | 1 900 429 B | 1 956 382 B |
| **object (`.o`)** | **510 872 B** | **525 600 B** |
| linked static binary | 543 432 B | 558 064 B |
| `npkc` | 0, 1.28–1.39 s, 28 160–28 352 KiB | 0, 1.39–1.42 s, ~31 660 KiB |
| `llc` | 0, 0.07–0.08 s | 0, 0.07–0.08 s |

**The `.ll` byte count is the one number here that is not stable, and the
reason is worth knowing:** it embeds `npk.site.paths`, so moving the emitted
file between two directories whose names differ by one character changed it by
exactly 14 bytes — one per site — while the object and the binary did not move
at all. Quote the object; treat the `.ll` figure as approximate.

**THE OBJECT IS NOT THE TABLES, and the control says by how much.** The same
program emitted at **one** zone gives an object of 36 096 B carrying 82 B of
tables. So the program-and-prelude share is 36 096 − 82 = **36 014 B**, against
510 872 − 475 006 = **35 866 B** taken the other way: two independent routes to
the same overhead, agreeing to 148 B. In the linked binary the same subtraction
gives 68 414 and 68 426, agreeing to 12 B. **The tables cost the same 475 006
bytes in the object and in the binary**, because they are `.rodata` and are
copied verbatim.

**The four ways the estimate was wrong**, each measured:

1. **`#size_of<ZoneTransition>` is 16, not 12** — the estimate summed field
   widths. `PLAYBOOK.md` says never to; it was done anyway, and this is the
   largest table.
2. **`#size_of<ZoneEntry>` is 28, not 16** — same cause, worse ratio. Six
   fields totalling 22 bytes, aligned to 28.
3. **The transition count is 27 183, not 26 838** — the estimate read the v1
   block, which stops at 2038 by construction. `meta/research/tzdb-size.md`
   predicted this direction and not its size. Types are 2 513, not 2 484; the
   largest zone is `Asia/Hebron` at 310, not `Europe/London` at 242.
4. **There was no abbreviation pool at all.** The estimate's "name pool | 7 039"
   is the zone names plus a NUL each (6 592 + 447 = 7 039). `ZoneType`'s
   `abbr_offset` needs a second pool; it is 866 bytes NUL-terminated, and the
   zone-name pool needs no NULs because `ZoneEntry` carries `name_len`.

**The zone count is 447 and the relation is worth writing down**, because the
first sweep here returned 446: 447 = 446 + `Factory`, a real TZif file the
distribution ships and `zoneinfo` resolves, excluded by name in the first pass.
Denominator: 600 files outside `posix/` and `right/` = 447 non-symlink TZif +
153 symlinks (Z-10 resolves links at generation time) + the metadata files.

**THE VERDICT AGAINST `0.0.5.md` §3's THRESHOLDS: row one.** 477.8 KiB is at or
under ~500 KiB, so **TM-007 stands, O-X2 closes, O-Z1 is settled as "ship them
all", and cycle 0.5 proceeds.** The estimate was low by 37% and the decision it
supported survives it, which is the outcome a spike is for.

**And the margin is stated rather than left to be discovered.** The gap to the
row-two boundary is 512 000 − 489 310 = **22 690 bytes, which is 1 418
transitions at 16 bytes a row** — about 4.4%. tzdata adds transitions at every
release. A future bump does not silently cross that line: `0.5`'s regeneration
check re-measures, and the number belongs in `COMPAT.md` when the generator
lands.

**Read-only, and no startup cost, confirmed at the real scale** — probe 04's
question, which it could only answer at 300 rows because answering it at 30 000
cost 281 s and 30.9 GiB before O-N4 landed:

- all five (six with `POSIX_RULES`) table symbols are `= constant` in the IR,
  never `= global`;
- `llvm.global_ctors` appears **0** times, and no `^@… = global ` line exists
  at all;
- in the object, `.rodata` is 484 576 B with flags `A` and not `W`;
- in the linked binary, `.rodata` is 485 312 B with flags `AM`, `.data` is
  **112 B** and `.bss` is 696 B — there is no room in either for a table, let
  alone a routine that fills one.

**The instrument was commissioned before it was believed**, positive and
negative: five zones emit, compile and run clean printing `swept 101`, the
domain its header declares; the same file with one row's clock wound backwards
exits **23** on Z-8's strictly-increasing invariant; and the same file with one
zone's `trans_count` understated by three exits **24** and prints no `swept`
line at all.

*Alternatives declined:*

- **Report the object size (510 872 B) as the answer.** It is the program's as
  well as the tables', and P-29's question is what a consumer pays for the
  database. The symbol sizes answer that exactly and the baseline control
  proves the split.
- **Emit `posix_rule: -1` everywhere and stop there, as `0.0.5.md` §2 step 2
  says.** The step is right that the footer must not be *parsed* here; it would
  have left the measurement short by a whole table, and a size answer that
  omits 14 304 bytes of a 500 KiB budget with a 22 690-byte margin is the shape
  of error this spike exists to prevent. Both numbers are reported.

### TM-136 — `NITPICK-TYPE-046` is not enforced inside a generic body; `vec_pop<T>` shipped a duplicate owner, `vec_at<T>` is destructive, and TM-132's restriction stands for a NEW reason
> **SUPERSEDED IN PART by TM-150 (2026-09-25).** Its reason 2 — `NITPICK-TYPE-046`
> does not fire inside a generic body — is false at compiler `c3bdae2`, where
> the compiler's D-264 refuses the copy in the generic body at every
> instantiation (O-N19, fixed; TM-154). Its reason 1 stands, and so does the
> restriction, now resting on the four element drops `Vec<T>` does not
> perform; `vec_reserve`'s row relocates with `ralloc`. The text below is left
> exactly as written.
>
> **SUPERSEDED IN PART by TM-194 as well (2026-09-26).** Its finding that
> `vec_at<T>` is destructive at an owning `T`: since `vec_at` takes `T: Pod`
> (`T: Copy` since TM-211, 2026-09-27),
> that read is refused at the call, `NITPICK-TYPE-017`, and `case5` asserts
> the refusal. The restriction stands, on the four element drops.
>
> **SUPERSEDED IN PART by TM-214 as well (2026-10-01).** The restriction is
> stated at the type since `Vec<T: Copy>`: an owning `T` is refused wherever
> it is written, and the four drops are owed at no `T` the type admits.

**2026-09-05, cycle 0.0.5. Amends `SAFETY.md` S-18, `src/core/vec.npk`,
`src/lib.npk` and `0.0.4.md` §2's API table. Does not supersede TM-132: that
decision's conclusion survives and its premise is replaced.**

**What was believed.** TM-132 restricted `Vec<T>` to a non-owning `T` because
O-N17 blocked the generic element-drop path. **O-N17 is fixed at pin
`aaffb87`** — all five reproduction cases compile, assemble, link and run at
exit 0 (`tests/probe/defect/generic_element_move/TRANSCRIPT.txt` PART D) — so
the reason had expired and the restriction was expected to lift.

**It does not lift, and two measurements say why.**

**1. The library's own spelling of the drop loop is REFUSED.** One hoisted
`#wild_slice` binding with `move(s[i])` inside a loop is `NITPICK-MOVE-001`,
*"this binding was moved out of and is invalid until it is assigned again"* —
moving out of an element invalidates the binding it was reached **through**,
and the next iteration reads that binding again. The boundary, measured with
controls:

| shape | `npkc` | artefact |
|---|---|---|
| hoisted slice, `move(s[i])` in a loop, `T = string` | **1** | none — `MOVE-001` |
| the same at **`T = int64`** | **1** | none — the *same* `MOVE-001` |
| `move(v.items[i])` in a loop, bare pointer, `T = string` | 0 | `.ll`, `.o`, links, exit 0 |
| `move(s[i])` **once**, no loop, `T = string` | 0 | links, exit 0 |
| the slice **re-made inside** the loop body, `T = string` | 0 | links, exit 0 |

It fires at a scalar too, so it is a move-tracker granularity rule and not an
ownership one, and it is not obviously a defect. A spelling that works exists —
re-make the slice per iteration — and it keeps TM-129's bounds guard, which
`move(v.items[i])` would lose.

**2. And the one that decides it: `NITPICK-TYPE-046` DOES NOT FIRE INSIDE A
GENERIC BODY.** `T:answer = s[i]` at an owning `T` is a copy of an owner, and:

| case | shape | `npkc` | run |
|---|---|---|---|
| `case1` | GENERIC, owning `T`, bare read | **0**, links | **0** |
| `case2` | CONCRETE, `string` spelled out, same statement | **1**, no `.ll` | — |
| `case3` | GENERIC at `T = int64` | 0, links | 0 |
| `case4` | `case1`'s duplicate, first owner dropped, second read | 0, links | **170** |

Exit 170 is the allocator's `0xAA` poison (D-183): a **use-after-free**, at
exit 0 from every stage of the toolchain. `case2`'s diagnostic is the sentence
`case1` is not told — *"copying it here would leave two owners and one double
free"*. Reproduction and mechanism: `tests/probe/defect/generic_owning_copy/`.
The mechanism is `require_move_if_owning`'s early return when `type_drops` is
false, which it is of an unsubstituted `T`; it was read at the pin and then
**produced**, in that order.

**It is not a regression at this pin.** The same pair was run at `0dfddac`,
`950bb1d` and `94874ce`: `case1` accepted and `case2` refused at all four, and
`case4` reads the poison at `0dfddac` too. What changed at `aaffb87` is that
O-N17's fix lets the owning instantiation reach the linker, so the consequence
became *runnable* rather than only readable off the IR.

**THE EXTENT, WHICH IS A SEPARATE MEASUREMENT FROM THE EXISTENCE.** All nine
rows instantiated at `T = string` against the real `src/core/vec.npk`; **all
nine compile, link and run at exit 0**, which is exactly why the exit code
decides nothing here:

| row | body | at an owning `T` |
|---|---|---|
| `vec_init` | allocates a block | correct |
| `vec_reserve` | `into[i] = from[i]` | copies handles, old block freed → one owner. **Correct by accident**: 0 vacate and 0 drop calls in the whole emitted body |
| `vec_push` | `room[count] = move(x)` | correct |
| `vec_at` | `pass s[i]` | **DESTRUCTIVE** — see below |
| `vec_set` | `s[i] = move(x)` | leaks the outgoing element (S-18c, known) |
| `vec_pop` | `T:answer = s[i]` | **DUPLICATE OWNER** (`case1`/`case4`) |
| `vec_truncate`, `vec_clear` | lower `count` | leak (S-18b, known) |
| `vec_free` | `dalloc` only | leak (S-18b, known) |

Two rows are new and neither is a leak. **`vec_at<T>` at an owning `T` REMOVES
the element**: `pass` of a place at an owning type moves implicitly, so the
emitted body stores `zeroinitializer` over the slot and calls `npk.vacant`,
while `count` is untouched — a second `vec_at` of the same index returns a
length-0 string (`case5_vec_at_destructive.npk`, exit **11**). That is the
language behaving as specified and is **not** a defect; what was wrong is this
repository's comment beside it, which said *"at an owning `T` a copy is refused
by TYPE-046"* — false in both halves at every pin.

**The decision, in three parts.**

*1. `Vec<T>` remains restricted to a NON-OWNING `T`, and the reason is now that
the compiler cannot police the type the lift would open. A future function here
that reads an owning element without `move` compiles, links, runs and exits 0,
and nothing in this repository or in `npkc` would say a word. Lifting on a
house rule — "always write `move`" — is precisely what
`compiler-defects-block-not-house-rules` says not to do, and the leak gate
cannot catch it either, because D-151 counts `wild` blocks and a `string` body
is managed (TM-106).*

*2. `vec_pop<T>` gets the `move` that always belonged there.* `T:answer =
move(s[v.count - 1i64])`. This is not a workaround for the missing check: a pop
**transfers** ownership, the `move` is the correct spelling at any `T`, it costs
nothing at a scalar, and the emitted body now stores `zeroinitializer` and calls
`npk.vacant.3` on the slot where it previously left the pointer. All nine rows
still build and run at `T = string` and at `T = int64`, and the full suite is
green.

*3. The defect is raised by PATH and not by number.* `O-N` is the workbench
registry's namespace and a worker cannot see what it has issued; the last
worker to number its own cost ten edits in ten files. The reproduction is
`tests/probe/defect/generic_owning_copy/` and the orchestrator assigns the id.

*Alternatives declined:*

- **Lift the restriction anyway, writing the drop loops in the spelling that
  compiles.** The code would be correct today and unguarded forever. The
  restriction's cost is nil — `ntime` instantiates no owning `T`, by design:
  `Layout`'s vector is a payload-free enum but for `Literal(uint16)` and the
  zone tables hold offsets into a name pool precisely so no row owns anything,
  which `check_no_owning_fields` enforces rather than trusts.
- **Leave `vec_pop<T>` as it shipped, since the type is documented non-owning.**
  A latent use-after-free left in a file because a comment says nobody will
  reach it is the same bargain this repository refuses everywhere else, and the
  fix is one word.
- **Assert `// expect-exit: 0` on `case1` and `// expect-exit: 170` on
  `case4`.** Both are true and both would make a use-after-free a committed
  expectation of this suite, green forever and red on the fix. They are
  exempt with their verdicts recorded instead (TM-137), which fails on the fix
  rather than passing through it.

### TM-137 — an exemption records the verdict it was written against, because O-N17 landed and the entry that promised to expire did not
**2026-09-05, cycle 0.0.5. Amends `harness/run.py`'s `EXPECT_EXEMPT` and
`tests/probe/defect/generic_element_move/README.md`.**

**What the tree claimed.** `EXPECT_EXEMPT`'s entry for O-N17's `case1` said that
on the day the defect landed *"this entry fails the both-directions diff until
somebody deletes it and gives the file its `// expect-exit: 0` — which is the
mechanism that makes the gap close itself rather than be remembered"*. The
directory's README said the same thing in its own words.

**What the mechanism did.** The both-directions diff checks that every named
file still **exists**. Nothing else. O-N17 landed at pin `aaffb87`; `case1` and
`case5` went from stopping at `llc` to linking and running clean; the full
harness reported **GREEN — 40 units, 0 failures** with both stale entries in
place, and nothing anywhere said a word. It was found by hand, by a worker
removing the entries because it happened to know the defect had landed — which
is the "remembered" half the sentence said had been engineered away.

**This is the fourth instance of one shape in this repository** — a check whose
NAME describes the property while its MECHANISM covers something narrower,
after the `exit 0` leak gate (TM-106), `SAFETY.md`'s bounds promise (TM-108)
and the undefined-symbol scan (TM-118). What makes this one worth its own
decision is *where* it was: in the mechanism written to prevent exactly this,
by the session most alert to it, and it survived the review that produced
TM-115.

**The decision.** *Every `EXPECT_EXEMPT` entry is a pair — the verdict the
exemption was written against, and the reason. The verdict is where the file
STOPS: `npkc`, `llc`, `ld`, `run:<code>`, or `none` for a module no program
roots. `check_exemptions_live` re-derives it from the file on every full run
and fails when it has moved, naming both verdicts.*

**Commissioned positive and negative before it was believed**, which is the
rule this decision is an instance of: with the true verdicts the run is green
and prints `exemption verdicts: 6 of 6 re-derived, 0 moved`; with one entry's
verdict changed from `run:170` to `llc` the run is **RED**, `1 moved`, and the
message reads *"the entry records that this file stops at `llc`; it now stops
at `run:170`"*.

**O-N17's two entries are gone** and both files carry `// expect-exit: 0`. The
list now holds six: three support modules at `none`, `fixed_array_len/case1` at
`npkc`, and `generic_owning_copy`'s `case1` at `run:0` and `case4` at
`run:170` — the two whose expiry this check exists to catch, since a landing
there turns `run:0` into `npkc` and fails the entry.

*Alternatives declined:*

- **A `// expect-` marker on each exempt file instead.** That is the thing they
  are exempt from: no marker is true of a file the compiler accepts and the
  assembler refuses, and an exit-code marker on a use-after-free commits the
  suite to it.
- **Re-derive the verdict but only warn.** Printing is what "green because it
  never ran" looks like. The check fails.

---

### TM-138 — a check commissioned on ONE spelling is commissioned on none: `check_no_owning_fields` could not see a single-line struct, and both of this repository's structs are one
**2026-09-06, cycle 0.0.6. Amends `harness/checks.py` `_structs` and adds a
second plant to `harness/selfcheck.py`. From the pre-close audit, finding A1.**

**What was believed.** `check_no_owning_fields` is `ZONE_MODEL.md` Z-7's stated
gate on the row types — `src/core/vec.npk`'s header says it *"enforces rather
than trusts"* — and it was commissioned at cycle 0.0.3 with a planted violation
and a clean control, which is `TESTING.md` V-14c's rule.

**What is true.** `_structs` did `continue` after matching a declaration line,
so the rest of THAT line was never read. For

```
pub struct:Vec<T> = { wild T->:items; int64:count; int64:cap; };
pub struct:Bytes = { buffer:body; int64:len; };
```

— **both of this repository's structs** — every field was skipped, `cur` was
never cleared because the closing `};` had been on the same line, and the
following lines were attributed to the type as fields. Measured: `Vec` "had"
four fields, all of them `vec_init`'s statements, and `Bytes` two. **Neither
type's real fields had ever been examined.** Run against the same violation
written both ways:

```
multi-line (the self-check's fixture)   -> 1 problem(s)
single-line (the tree's own form)       -> 0 problem(s)
```

**Why it was invisible.** The headline read `0 table(s) ... against 2
struct(s)`, and *"there is no table to check"* and *"the fields cannot be seen"*
print the same line. The check's own docstring said `src/` held *"six
placeholders and one umbrella; there is no table and no struct"*, which had been
false since cycle 0.0.4.

**The decision.** *`_structs` parses fields on the declaration line and
terminates on that line's `};`, through one `_absorb` helper so there is a
single definition of what a field looks like. And `PLANTED` carries the same
violation TWICE — multi-line and single-line — because a fix commissioned on
one spelling would repeat the original error exactly.*

**The general rule, which is the durable half.** A plant is written in the form
the fixture's author finds natural, and the tree is written in the form the
tree's author finds natural, and those are not always the same form. **When a
check is lexical, plant every spelling the tree actually uses.** This is the
third instrument in this repository whose NAME described a property while its
MECHANISM covered something narrower (TM-115, TM-137, this).

*Alternatives declined:*

- **Parse `src/` with a real parser instead.** There is none available to a
  Python check; `npkc` has no parse-only mode (TM-123) and emits no AST.
- **Require structs to be written multi-line.** A house rule to make a check
  work is the check working on the rule rather than on the tree.

---

### TM-139 — `bytes_view`'s view is invalidated by growth; the comment said the opposite, and a use-after-free on the public surface is found by a WRONG ANSWER and by no gate here
> **Read with TM-263 and TM-265 (2026-10-22, cycle 0.4.0a).** Since compiler
> `2e1cb4a` the compiler refuses the use-after-free this decision says no gate
> here finds: a caller holding `bytes_view`'s answer across a call that can
> grow the sink is `NITPICK-BORROW-015` at the call (its D-341). Measured call
> by call, the six this decision names as growing are refused and the five it
> names as not are admitted, so its rule is the compiler's, to the function.
> `bytes_view_lifetime` takes each view in a block of its own, and its stale
> read is `probe10d`'s refusal. The text below is left exactly as written.

**2026-09-06, cycle 0.0.6. Amends `src/core/bytes.npk`, adds `SAFETY.md`
S-18e and `tests/unit/bytes_view_lifetime.npk`. From the pre-close audit,
finding A2 — the finding the audit said to read first.**

**What the code said.** `bytes_view`'s header, written at cycle 0.0.4 and
untouched at 0.0.5: *"THE BORROW OUTLIVES NOTHING IT SHOULD NOT: the slice
refers to the sink's body, so it is valid exactly as long as the `Bytes` is."*

**What is true.** `bytes_reserve` grows by allocating a fresh `buffer`, copying,
and overwriting `b.body` — which **drops the old one** (D-186, and the line is
marked *"THE OVERWRITE THAT DROPS THE OLD BODY"* 150 lines above the claim).
The view is valid as long as the `Bytes` is **and is not grown**, and
`bytes_push`, `bytes_extend`, `bytes_extend_str`, `bytes_put_uint`,
`bytes_put_int` and `bytes_reserve` all grow it.

**Measured at pin `aaffb87`**, two programs differing only in the initial
capacity:

```
cap 64, no growth, view held across 40 pushes   run exit 0, the view reads 65
cap  2, growth forced, otherwise identical      the stale view reads 170
```

**170 is the allocator's `0xAA` free poison** (D-183) — measured directly by a
variant that exits with the byte.

**`bytes_view` and `bytes_push` are both public** (`src/lib.npk`), so a consumer
following that comment wrote a use-after-free that compiles, links, runs and
reads poison.

**The decision.** *The comment is the defect and is corrected to state the
invalidation rule; the rule is `SAFETY.md` **S-18e** so `src/fmt/` inherits it
at cycle 0.3; and `tests/unit/bytes_view_lifetime.npk` holds both halves — a
view across forty NON-growing pushes read back correctly, with the capacity
asserted not to have moved, and the same program at a capacity that forces
growth.*

**Why the test asserts `!=` and not `== 170`.** The rule is "the stale view no
longer reads the sink's bytes", not "freed memory contains `0xAA`". Asserting
170 would make a unit test of this library into a test of the allocator, and a
later pin that changed the poison would redden a file whose subject is a
lifetime rule. The measured 170 is recorded here and in the file's header
instead.

**THE STRUCTURAL FINDING, WHICH IS WORTH MORE THAN THE FIX.** This is the
**second** use-after-free cycle 0.0 shipped on this library's own public surface
— `vec_pop<T>` at 0.0.4 was the first (TM-136) — and both passed review, a
green suite and an independent verification. The reason is one sentence:
**every gate this repository owns is a LEAK gate.** D-151's exit-0 trap counts
`wild` allocations and cannot see a managed body (TM-106); `check_raw_index` is
about indexing; the undefined-symbol scan is blind; `check_purity` answers a
different question. **A leak is found by a gate. A use-after-free is found by a
wrong answer** — so it is found by a test that READS, and by nothing else. Both
of cycle 0.0's were found by a reader and neither by a run.

**And the question asked in the same pass, because the answer is not "no" by
luck.** `Vec<T>` has the identical reallocation shape — `vec_reserve` does
`dalloc(v.items)` and rebinds — and does **not** have this defect, because **no
function in `vec.npk` returns a slice**; `vec_at<T>` returns by value. Inside
both files every `#wild_slice` binding is made AFTER the `*_reserve` call in the
same body. S-18e states that ordering as the rule for `src/fmt/`.

*Alternatives declined:*

- **Make `bytes_view` safe.** It cannot be, without a lifetime the language does
  not have. The honest surface is a documented rule and a test.
- **Remove `bytes_view` from the public surface.** Every formatter needs it, and
  removing a public name is a MAJOR version (TM-013).
- **Put the demonstration under `tests/probe/defect/`.** That directory is for
  COMPILER defects. This was ours.

---

### TM-140 — the version banner is not always on line one, and CI had never run to say so
**2026-09-06, cycle 0.0.6. Amends `harness/toolchain.py` and
`.github/workflows/ci.yml`. From the pre-close audit, findings A3 and A4 —
one commit, because the push that closes this cycle is the first CI run in this
repository's history.**

**A3, what the mechanism did.** `toolchain.py` took `out.splitlines()[0]` and
required a dotted version in it. Its own docstring argued *"the match is on the
dotted number and not on the surrounding words"* — which is the right argument,
and the mechanism was narrower than the argument: it was also on the first line
only.

**Why that matters exactly here.** This workbench has the **Ubuntu-vendored**
LLVM, whose banner is `Ubuntu LLVM version 20.1.2` on line 1. CI installs the
**upstream release tarball**, which is built without `PACKAGE_VENDOR`; read at
LLVM's own source at tag `llvmorg-20.1.2`,
`llvm/lib/Support/CommandLine.cpp` then prints `LLVM (http://llvm.org/):` first
and the number on line **two**. So `llc` and `opt` from that tarball would have
raised `ToolchainError` on the first CI run — and the failure would have
surfaced three levels from its cause, as *"the SELF-CHECK failed"*, because
every inner run dies at step 3 having written no unit verdicts.

**A4, the pin.** `.github/workflows/ci.yml` pinned compiler
`0dfddac045bdab6abbd367b1ffb31de695b9bf22` under a comment claiming it was
*"`../BOARD.md`'s pinned toolchain"*. The board moved to `aaffb87` on
2026-09-05 and this file did not. **A workflow that has never run cannot go
red**, which is the whole reason both of these survived.

**The decision.** *Match the dotted version against the WHOLE `--version`
output and report the line it was found on, so a run log still names one line
per tool and names which line answered. And bump `NITPICK_COMMIT`,
`NITPICK_COMMIT_SHORT` and both workbench digests to `aaffb87`'s in the same
commit.*

**Commissioned in three directions before it was believed**: a shim printing
the upstream banner is accepted at `20.1.2` with the banner reported as
`LLVM version 20.1.2`; this machine's Ubuntu banner still answers `Ubuntu LLVM
version 20.1.2`; and a tool printing no dotted version anywhere still raises,
with both known banner shapes named in the message.

**The full sha was READ, not reconstructed** — `git -C ../nitpick rev-parse
aaffb87` gives `aaffb8768dd60b61b7a82cdf5b4736d40deac8fb`, and `aaffb87` is an
ancestor of the compiler's pushed `origin/main`, so CI's checkout will find it.
The digests are the workbench's own `SHA256SUMS`: `npkc` 7 346 792 B
`a3b0dadc…`, `npkrt.o` 55 576 B `c9ddbcff…` — the second byte-identical to the
`0dfddac` pin's, which is why only one of the two lines changed.

**Pin portability was measured before the bump, not assumed**: the audit built
the library and every runnable suite member at `0dfddac`, including
`vec_pop<T>`'s new `move`, which had never been compiled there. The content was
portable; what was wrong was the pin and the comment.

---

### TM-141 — the files EXEMPT from having an expectation were checked and the files that HAD one were not
**2026-09-06, cycle 0.0.6. Adds `run.run_defect_corpus`, `TESTING.md` V-1g and
two §2 rows, and `selfcheck.py` part D. Amends V-14c. From the pre-close audit,
findings A5 and B2.**

**The inversion, which is the whole finding.** `tests/probe/defect/` holds 24
`.npk`. **Three** are named in `EXPECT_EXEMPT` and have their verdict
re-derived on every run by `check_exemptions_live` (TM-137). The other **21
carry an `expect-exit:` or `expect-error:` marker that nothing asserted** —
`derive_payload_enum/case2` at 121 and `case3` at 107 (O-N10),
`view_escape/case1…case5` at `NITPICK-BORROW-001` (O-N9),
`missing_failsafe/case1` and `case3` at `NITPICK-REACH-003` (O-N11),
`generic_element_move/case1` and `case5` at 0 (the TM-137 fix), and four more.
**That is this repository's entire regression corpus for four discharged
compiler defects, asserting nothing.**

**How it stayed invisible.** `nitpick.toml`'s `probe` entry is non-recursive by
design and selected 0 of the 24; `check_expect_headers` checks a marker is
WELL-FORMED and never whether it is TRUE; `run_parse` compares only the
diagnostic's phase family. `TESTING.md` §1 described the coverage as *"under
`tests/` with an `expect-` marker of its own or a NAMED exemption"*, which reads
as coverage and was, for 21 files, **membership in a bucket nobody evaluated**.
It is also why the stale CI pin (TM-140) was survivable: `case1` and `case5`'s
brand-new `// expect-exit: 0`, which would have been wrong at `0dfddac`, were
inert.

**The second half — the two instruments that found this cycle's worst faults
had never been driven.** `V-14c` said *"every check in §2 is commissioned the
same way"* and that was false twice: `check_expect_headers` is in §2's table and
was planted **nowhere** — the row TM-115 exists to create — and
`check_exemptions_live`, built at 0.0.5, was in **neither** §2 nor the
self-check. `0.0.5.md` records it as *"commissioned green at 6 of 6, and red
with one verdict changed"* — by hand, in one session, which is the state
`selfcheck.py`'s own docstring condemns: *"three instruments had been
commissioned by hand there, and three checks is not a runner."*

**The decision.** *Every `expect-` marker under `tests/probe/defect/` is
asserted on every full run, by walking the directory rather than by one
`[[test]]` entry per subdirectory — so a NEW subdirectory is covered the day it
is created, which is the property that failed. The arithmetic is printed and
asserted: **24 = 3 exempt + 21 asserted**. And `check_exemptions_live`,
`run_defect_corpus` and `check_expect_headers` take their list as a PARAMETER,
so `selfcheck.py` part D can hand each one a planted fault and require the red,
then the same input unfaulted and require silence.*

**V-14c is made true rather than softened.** It now names its commissioner per
row and names the four `PEND` rows as the exception. A rule that says "every"
and means "most" teaches a reader to discount the document.

*Alternatives declined:*

- **A `[[test]]` entry per `defect/` subdirectory.** Six entries stating one
  coverage rule, which can drift apart, and a seventh directory would be
  uncovered until somebody remembered.
- **`recursive = true` on the `probe` entry.** It would also sweep
  `tests/probe/support/`, three library modules with no `main`, which must never
  be run — and the schema has no such key, refused by name.
- **Assert only the `expect-exit:` half.** The eight refusal members are the
  regression corpus for O-N9 and O-N11, which is the half most likely to move
  under a re-pin.

---

### TM-142 — a derived number in a live document is TAGGED and diffed against the sweep, or it is history
**2026-09-06, cycle 0.0.6. Adds `checks.check_denominators` and `TESTING.md`
V-1h; corrects eleven sites in six files. From the pre-close audit, finding C1,
with C2 … C6 and D1 as the same defect in six other spellings.**

**What happened.** The tree went from 50 `.npk` at cycle 0.0.3 to 78 at 0.0.6.
**Eleven sites in six live files still carried the 0.0.3 figures** — `run.py`'s
own docstring (`50 = 1 + 27 + 3 + 19`), `stages.py` twice, `BUILD.md` twice,
`TESTING.md`, `nitpick.toml` three times and `OPEN_QUESTIONS.md`. The harness
**prints every denominator on every run** (V-1b) and no document was ever
diffed against the print, so a reader had two numbers and no way to tell which
was current.

**The same defect in six other places, all found by the same audit:** V-1a's
arithmetic did not close (`9 + 4 = 13` against a 14-row table — C2, and the row
that fell out was the one V-14c was false about); *"this runner has been shown
able to fail eight ways"*, printed on every run and repeated in four documents,
is **seven** (C3, and the cycle Gate was the only place that had it right);
`manifest.py` said `BUILD.md` §3 lists nine stages and the table has eight
(C4); `harness/README.md`'s cost table was 184 s against a measured 62 s and
`CLAUDE.md` pointed readers at it (C5); six live sites still said the library
computes nothing (C6); and a **ticked** acceptance item claimed `run.py`
*"asserts the count is at least 7"* when no such assertion was in the tree —
0.0.2 replaced `run.py` rather than extending it and the minimum went with the
old file (D1).

**The decision.** *A number that describes the tree as it is now carries
`[[sweep: name=N]]` and `check_denominators` diffs it against a measured sweep
on every run. A number inside a roadmap execution record is HISTORY, is
correctly frozen, and is not tagged. The distinction is tense: present tense is
a claim, past tense is a record.*

**The mechanism is narrower than "every number in every document" and the name
says so.** It cannot read prose; it checks the numbers somebody tagged. An
untagged number is not covered — that is the honest limit, and it is why the
marker is ugly enough to notice in review. 18 numbers are tagged today against
16 measured denominators.

**Where a number could be DERIVED instead of tagged, it now is**, which is
strictly better: `run.py`'s "fail N ways" reads `selfcheck.PLANTED_CASES`, the
self-check's plant counts read `len(PLANTED)`, and the fixture count in the
plants themselves is `1 + len(LAYERS)` rather than a typed 7.

**D1's repair is an assertion and not a minimum.** A magic "at least 7" goes
stale the moment a directory is added. The rule the sentence was really about is
*every layer B-17 names holds at least one module*, so `check_layering` now
checks its diagram's **nodes** as well as its edges — and a deleted placeholder
is a named failure rather than a smaller denominator. It is planted separately
from `PLANTED`, because the fault is a file that is NOT there and no row of that
table can express one.

**And it caught its own documentation on the first run**: the comment explaining
why the self-check must not spell a tag out spelled one out.

*Alternatives declined:*

- **Stop writing derived numbers in prose.** The numbers are what make the prose
  worth reading; `50 = 1 + 27 + 3 + 19` is an argument, not decoration.
- **Generate the numbers into the documents.** A generated document is one
  nobody edits, and these paragraphs are edited.
- **A check that reads the numbers out of prose untagged.** Eleven sites, eight
  spellings, two of them spelled in words. It would be wrong in both directions
  and no reader could predict it.

---

### TM-143 — a specification known to be wrong is amended in the SPECIFICATION, not in a roadmap file and not in a source comment
**2026-09-06, cycle 0.0.6. Amends `SAFETY.md` S-17c and S-18c's blockquote,
reorders S-18c/S-18d, corrects `VERIFICATION.md`'s `Vec<T>` row and `BUILD.md`
B-15. From the pre-close audit, findings D3, F2, F4, F5 and F6.**

**Four instances of one habit.** `CLAUDE.md` says a wrong specification *"is
amended by a decision recorded in `meta/DECISIONS.md`, in the same commit —
never by editing the text and moving on, and never by a comment."* The audit
found the second half broken four ways:

- **D3 — `SAFETY.md` contradicted itself about O-N17, fifty lines apart.**
  S-18d (line 543) said *"O-N17 is fixed at pin `aaffb87` — all five
  reproduction cases link and run"*; S-18c's blockquote said *"the remedy is
  not available generically today … O-N17"*. **Both were live rules in the
  authority document** and the second was false at the pin. The correct current
  statement is TM-136's: the generic remedy is unavailable for a DIFFERENT
  reason, `NITPICK-MOVE-001` on the hoisted-slice loop.
- **F6 — and S-18d was placed ABOVE S-18c**, which is why the two paragraphs
  read as one argument and their disagreement was invisible. Cosmetic, and it is
  the cosmetic finding that made D3 possible. They are now in order.
- **F2 — S-17c's code block read `// over `count`, never over `cap`` and three
  sites in the library lay the slice over `cap`** (`vec_push`, `bytes_push`,
  `bytes_extend`), each arguing the exception in a source comment. S-17c now
  states the rule in full: over `count` for a READ or an OVERWRITE, over `cap`
  for an APPEND, because the valid index there is `count` itself. S-18c already
  carved `vec_push` out for the drop obligation on the same argument, so the two
  carve-outs are now one.
- **F4 — `VERIFICATION.md`'s `Vec<T>` `at`/`set` row stated `index < count`**,
  which `SAFETY.md` S-17b already said was incomplete, with the correction
  recorded in `0.0.4.md` — **a roadmap execution record, which is not the
  specification**. The row now carries `0 <= i && i < count`.
- **F5 — `BUILD.md` B-15's prefix list was `cal_`, `span_`, `zone_`, `fmt_`,
  `host_`**, one per directory that existed when it was written, and
  `src/core/` then shipped `vec_*`, `bytes_*` and `NTIME_*` and no `core_`.
  The rule is amended to say the prefix is the **module's**, not the
  directory's, which makes `vec_`/`bytes_` correct rather than exceptions.

**The decision.** *Amend the specification, in the specification, in the commit
that finds the error, and record the amendment here. A roadmap file is where a
correction is EXPLAINED; it is not where a rule lives. A source comment
arguing an exception to a stated rule is an unrecorded amendment.*

**The general shape, which is why these are one decision rather than five.**
Each was a document that had been superseded in a session's head and in a
neighbouring file, and in every case the superseding statement existed and was
correct — TM-136, `0.0.4.md` §2, three source comments. **Nothing was unknown;
the knowledge had simply not been written where the rule was.** That is the
cheapest class of defect to prevent and the hardest to notice, because every
individual session was right.

**B-15 is not checked and that is stated rather than implied.** A
`check_public_prefix` is cycle 0.1's, when `src/cal/` gives it a second
directory to be right about. A rule with no mechanism is not a rule this
repository trusts, and saying so is the difference between a gap and a lie.

---

### TM-144 — `check_raw_index` enumerated the KNOWN bare pointers by field name; it did not find bare pointers, and the evasion is one line
> **SUPERSEDED IN PART by TM-201 (2026-09-26).** Its deferral of the
> `#wild_slice` length check to "Cycle 0.1, with `src/cal/` beside it": cycle
> 0.1 did not build it, and its second subject never arrived — `src/cal/` lays
> no slice. Re-homed by TM-201, with the units that guard the length today.

**2026-09-06, cycle 0.0.6. Widens `harness/checks.py` `check_raw_index` and
adds a plant. From the pre-close audit, finding B1 — the answer to the brief's
class question, "what else can the gates not see".**

**What the check was.** Two literal substrings:

```python
RAW_INDEX_OWNERS = {".items[": "src/core/vec.npk", ".ptr[": "src/core/bytes.npk"}
```

**The evasion, built and run at pin `aaffb87`:**

```
wild int64->:p = v.items;
int64:x = p[v.count + 4i64];
```

`npkc` 0, `llc` 0, `ld` 0, run **13** — the program's own "the value read is
not 10", four elements past the live prefix, read, no trap. And on that
spelling `check_raw_index` reported *"0 raw-index site(s) over 2 file(s) in
src/, 2 owner(s) allowed"*.

**It was never a live defect** — the library contains no such alias, and
`check_raw_index` genuinely reports 0 because there are 0. It is the answer to
*"what would this miss"*, which is the question a check of this shape has to
survive: **it enumerates the bare pointers it was told about, by field name. It
does not find bare pointers.** A new `wild X->` field at cycle 0.5 called
anything else is uncovered by construction, and nothing notices a bare pointer
with no entry.

**The decision.** *Collect every `wild T->:name` binding in a `src/` file —
declaration, field or parameter — and fail on `name[` in the same file. Keep
the field half beside it. The plant is the evasion itself, and its control is
the SAME binding not indexed, because `wild T->` locals are ordinary in
`vec.npk` (`mem`, `fresh`) and a check that fired on the binding rather than on
the index would fail this repository's own code.*

**THE LIMIT IS STATED RATHER THAN IMPLIED, which is the point of the whole
audit finding.** The new half is lexical and per-file. **A bare pointer passed
to another function and indexed there under a different name is still not
covered.** The widening is cycle 0.5's, when `src/zone/` gives it a second
subject; until then the ceiling on the damage is that `src/` has exactly two
bare pointers and both live in the file that owns them, which
`check_no_owning_fields` can now actually see (TM-138).

**And the second, smaller instance in the same family, DEFERRED with its
cycle.** `SAFETY.md` S-17c says the slice goes over `count` and nothing checks
the length argument of `#wild_slice`. A future accessor laying the slice over
`cap` gets a guard that accepts allocated-but-dead space — the distinction
`probe13b` exists to make, and `probe13b` is a probe about the language rather
than a check over `src/`. There are three legitimate `cap` sites today (the
appending ones, S-17c as amended by TM-143), so the check would need to know
which functions append, and inventing that rule at a close is how a check comes
out narrower than its name. **Cycle 0.1**, with `src/cal/` beside it.

---

### TM-145 — a WHOLE-FILE exemption cannot expire, so there is none; and a stale exemption FAILS the run rather than reporting
> **SUPERSEDED IN PART by TM-201 (2026-09-26).** Its deferral of
> `check_check_registry` to cycle 0.1 (`TESTING.md` V-14e): cycle 0.1 did not
> build it, and it is re-homed by TM-201 to the next subcycle that moves the
> check family.

**2026-09-06, cycle 0.0.6. Amends `harness/checks.py` `CITATION_EXEMPT` and
`check_specs_current`, and `harness/selfcheck.py`'s fixtures. From the
pre-close audit, finding B3.**

**The audit swept every list in this repository with `EXPECT_EXEMPT`'s shape —
six named tables over 79 tracked files — and read all six.** Four are clean and
one, `selfcheck.CALIBRATION`, is called exemplary because its three numbers are
re-measured against `NITPICK-REACH-003` every run. `CITATION_EXEMPT` had two
problems.

**One: the whole-file entry could never expire.** `checks.py`'s loop reads

```python
if (rel, None) in exempt:
    excused.add((rel, None)); continue
```

so `("harness/selfcheck.py", None)` was marked excused **as long as the file
existed**. Its reason — *"it contains DELIBERATELY dangling citations"* — was
never re-derived. **That is TM-137's shape exactly, inside the mechanism
written to prevent it**: the check verified that the file was there, not that
its reason still held. It also silently un-checked the eleven REAL citations in
that file (V-14, V-15, D-179, D-237, TM-107, TM-112, TM-120, TM-126, S-1,
S-4b, B-10) — and the same table's own text argues against exactly this one
entry up, for `checks.py`: *"Exempting the whole file would stop the dozen REAL
citations in it being checked."*

**The fix is not a better exemption; it is not needing one.** The fixtures are
assembled from pieces — `"TM-" + "999"` — so nothing in the file matches the
scanner, the exemption is deleted, and that file's real citations are checked
like everybody else's. **Reach for that shape first.** It is the same move
`check_denominators`' plants use (TM-142), and both caught the comment
explaining them, which spelled the fixture out to say it must not be spelled
out.

**Two: the close was about to break two entries in silence.** `CITATION_EXEMPT`
is keyed on repository-relative **paths**, two of its keys were
`meta/roadmap/done/0.0/0.0.0.md` and `meta/roadmap/done/0.0/0.0.3.md`, and this
subcycle's step 7 moves that directory to `meta/roadmap/done/0.0/`. After the
move both keys name nothing — and `check_specs_current` **reported and never
failed**, so the run would have stayed green with two exemptions excusing
files that no longer exist at those paths.

**The decision.** *`check_specs_current` keeps REPORTING an unresolved citation
— a renumbering is not a reason to stop a build, which is why it was written
that way — and FAILS on a stale exemption. Those are different animals: a
stale exemption is V-1c's both-directions rule, which is a failure everywhere
else in this harness, and it is the one thing here that a green run would
otherwise hide. The message names the archive case, because a cycle close is
when it will fire.*

**And there is no whole-file entry in the table any more, as a rule.** A
per-rule exemption states what it excuses and stops excusing it when the thing
is gone; a whole-file one is a hole with no expiry condition at all.

**Not adopted, and named so it is not re-proposed as new:** a check diffing
`checks.PENDING` against `TESTING.md` §2's pending table, and §2's rows against
`checks.LIVE`. It is the right instrument and it needs §2 to have a
machine-readable shape, which is a change to that document's form. `TESTING.md`
V-14e carries it as **cycle 0.1's**, with V-1a's arithmetic as the belt until
then — that arithmetic is what caught the missing row (C2).

---

### TM-146 — CI's FIRST RUN found two defects nothing on this machine could: the whole-tree walk enters the compiler checkout, and the log capture never ran
**2026-09-06, cycle 0.0.6, after the close commit was pushed. Amends
`harness/checks.py`'s walk, `.github/workflows/ci.yml`'s harness step, and adds
a self-check case. Not from the audit — from the run.**

**The push that closes cycle 0.0 was this repository's first CI run**, run
[`34014136095`](https://github.com/alternative-intelligence-cp/nitpick-time/actions/runs/34014136095)
on `f950ae4`. **It went red**, and that is the finding rather than a failure of
the close: the acceptance item had said *"written and validated locally, NOT
YET SEEN GREEN"* since cycle 0.0.1, and TM-140 had just fixed two things that
could only bite there. Two more were waiting.

**Defect 1 — a nested repository is not this tree, and every sweep walked one.**
`.github/workflows/ci.yml` checks the pinned compiler out at
`<workspace>/.nitpick`, because `actions/checkout` cannot place a `path:`
outside the workspace. `WALK_SKIP` was `{.git, .internal, build, __pycache__}`,
so **every whole-tree sweep in this harness then walked the entire compiler**:
`check_expect_headers` reports hundreds of *"unowned .npk"*, `check_denominators`
is wrong by hundreds, and `run_parse` puts the compiler's own source in front of
`npkc` one file at a time. Reproduced here by creating `.nitpick/` with two
`.npk` in it: `all_npk` went 78 → 80 and `check_denominators` reported four
problems.

**The rule is by SHAPE and not only by name**, because the next tool checked out
beside it will not be called `.nitpick`: **a directory holding a `.git` entry is
a separate repository and is not this tree.** `.nitpick` is named as well, so a
checkout made without `.git` — an export, a tarball — is caught too.

**And the pruning is never silent.** `nested_repos()` returns what was pruned
and the step-4 line prints it beside the denominator, because *"78 files, 1
nested repository pruned"* and *"78 files"* are different statements and only
the first can be checked (V-1b). A skip nobody can see is the shape this whole
cycle is about.

**Defect 2 — the log capture had never run, and its comment said it had.**
The harness step opens `set -uo pipefail` under a comment reading *"NOT
`set -e`: the runner's exit status is CAPTURED"*. **GitHub's default shell for a
`run:` block is `/usr/bin/bash -e {0}`** — `-e` is already on when the script
starts and `set -uo pipefail` does not clear it. So when the harness exited 1,
the shell died on that line: `status=$?` never ran, `cat "$log"` never ran, and
the step reported **exit 1 with no output at all**. Diagnosing defect 1 needed
the log the mechanism existed to print. `set +e` is now explicit.

**Both are the class this cycle has been finding all day — a mechanism whose
description is wider than its behaviour — and NEITHER was reachable from this
machine.** The audit swept 165 files and could not have found them; the harness
is green here and stays green. **They are what a first CI run buys**, and they
are the argument for the ecosystem's rule that a cycle pushes at its close
rather than at its convenience: the two defects had been sitting in a workflow
that had been "written and validated locally" for five subcycles.

*Alternatives declined:*

- **Check the compiler out outside the workspace.** `actions/checkout` refuses a
  `path:` outside `$GITHUB_WORKSPACE`; a hand-rolled `git clone` into
  `$RUNNER_TEMP` would work and would move the pin assertion off the action
  that guarantees it. The tree should be robust to a vendored checkout anyway —
  a developer with the compiler cloned beside their work has the same problem.
- **Add `.nitpick` to `.gitignore` and walk `git ls-files`.** It IS effectively
  ignored, and the walk is deliberately not `git ls-files`: the sweep's whole
  value is that it finds a `.npk` nobody committed, which is how the
  `tests/probe/defect/missing_failsafe/` files were found with no marker at all
  (TM-115).

---

# Cycle 0.1.0 — ratified 2026-09-06

### TM-147 — an `error:` identity cannot carry a payload, so C-5's "`ETimeValue` with a `ValueFault`" is amended and the delivery mechanism is left open

**2026-09-06, measured at pin `aaffb87`.** `CALENDAR.md` C-5 said *"a range
violation is `ETimeValue` with a `ValueFault`"*. Read the way a reader coming
from an exception language or from Rust's `enum Error` reads it — as an error
**payload** — that sentence describes something this language cannot express.
C-5b is the amendment; the fault is a value the library computes.

*The measurement, and both halves matter:*

- `pub error:ETimeValue(ValueFault);` is refused `NITPICK-PARSE-001` at exit 1
  with **no `.ll` written**. Committed as
  `tests/probe/probe14_error_payload_refused.npk`, so the harness re-derives
  the verdict on every run rather than a transcript recording it once — which
  is TM-137's rule applied to a language fact instead of to an exemption.
  The compiler's own `AST_REFERENCE.md` agrees, read at the pin with
  `git show aaffb87:…` rather than in its working tree: *"`ErrorDecl` |
  `name`, `code: Expr?` — **`error:Name;`** (D-179) … The explicit-code form
  (`error:Name = 4102i32;`) is the prelude's alone"*.
- And there is nowhere for a payload to live in any case: `Result<T>` is
  `{ T value, tbb32 err }`, so the error half of every return in this language
  is a **code**. Confirming the declaration form would not have settled it;
  the second half is what makes the conclusion about the language rather than
  about one spelling.

*What is NOT decided, deliberately:* how a refusing constructor hands the
`ValueFault` back. That is **O-X8**. Nothing in cycle 0.1 needs it —
`civil_date` and `civil_time` refuse every row of their table correctly and
completely without it — and every candidate adds a public name, which by
TM-013 is a thing a MAJOR version is needed to take away. **A name added to
settle a question nobody has asked is a commitment taken by default**, and this
repository's own umbrella exists to make that moment deliberate. The
recommendation is recorded in O-X8 so a later session inherits an input rather
than a rediscovery.

*Alternatives declined:*

- **Declare one `error:` per fault class.** Refused by the budget: three
  identities is a ceiling (TM-017, S-2) and each is a mandatory `failsafe` arm
  in every consumer. Ten `ValueFault` variants would be ten arms.
- **Encode the fault in the `Result`'s value slot** on the failure path, using
  the explicit `return Result{err: …, value: …}` form. It is spellable, and it
  would mean a `CivilDate` existed carrying a fault code in its fields — the
  exact opposite of C-8, and unreadable at every call site.
- **Settle O-X8 now with the companion classifier.** It is the recommendation
  and it is still not this subcycle's to take: the plan's scope and the cycle
  README's checklist both ask for `ValueFault` **declared**, and a public name
  chosen without a caller is a name chosen without a requirement.

### TM-148 — the struct literal is an unchecked constructor the language will not let us remove, so C-8's guarantee is about the values this library PRODUCES
> **SUPERSEDED IN PART by TM-157 (2026-09-25).** Its measurement stays true of
> pin `aaffb87`. Its premise — *"there is no mechanism to prevent it"*, the
> language having no per-field visibility — is false at compiler `c3bdae2`,
> where a field may be `sealed` (the compiler's D-313): every field of
> `CivilDate` and `CivilTime` is, the literal below is `NITPICK-TYPE-079` in
> every module but `cal`, and `CALENDAR.md` C-8c narrows C-8b. The check it
> introduced, `check_civil_literal`, is retired by TM-158. The text below is
> left exactly as written.

**2026-09-06, measured at pin `aaffb87`.** `CALENDAR.md` C-8 said *"There is no
unchecked constructor: a `CivilDate` that exists is a date that exists, which
is what lets everything downstream skip the question."* The first clause is
true of this module and the second is not true of the type.

*The measurement.* A consumer that imports `cal` and writes

```nitpick
CivilDate:fake = CivilDate{ year: 32000i32, month: 99u8, day: 99u8 };
```

gets `npkc` exit 0 with the `.ll` written, `llc` exit 0, `ld.lld` exit 0, and a
program that **runs at exit 0** with `fake.month == 99`. Every status was paired
with the artefact it should have produced, and the whole four-step recipe was
run, because `npkc` exit 0 is not well-formedness (TM-112).

**COMMITTED AS `tests/probe/probe15_civil_literal_bypass.npk`, so the harness
re-runs it every invocation rather than a decision quoting four exit codes
nobody re-derives.** A prose summary of a transcript is not evidence — this
repository had its emission claims failed by its own verifier at 0.0.0 for
exactly that — and the first draft of this decision was that summary, with the
measurement living only in gitignored scratch. **That left the more important
of this subcycle's two findings with weaker evidence than the lesser one**,
which is backwards: TM-147 had a committed probe from the start.
`expect-exit: 0` on that file means *the bypass still works*, and its header
says so at length, because the day it goes red is the day C-8b can be narrowed.
It carries its control — the same values through `civil_date`, refused — since
a file showing only the bypass half is consistent with the constructor being
broken too (TM-139's lesson).

*And there is no mechanism to prevent it.* Visibility in this language is
per-declaration (`pub`, `MODULE_REFERENCE.md` §3) and there is no per-field
form; `opaque struct:Name = { … };` is refused `NITPICK-PARSE-001`, the
bodyless `opaque struct:Name;` being the extern-driver declaration (D-149) and
nothing else. So this is **the language as specified, not a compiler defect** —
nothing is raised upstream and nothing is worked around.

*Why it is a decision rather than a note.* C-8's last clause is the stated
reason every later cycle may skip the validity question, and cycle 0.1.1's
`date_to_days` is the first thing that would rely on it. Understating the
extent is the dangerous direction and it fails silently: read as the strong
guarantee, C-8 licenses an algorithm written as though its input could not be
February 30th. **Extent, with its denominator: four live sites carried the
strong reading, over 177 tracked files** with the archived cycle 0.0 excluded —
C-8 itself, `meta/roadmap/0.1/README.md`, `meta/roadmap/0.1/0.1.0.md`, and
`src/cal/cal.npk`'s header as it was first written in this subcycle. Only one
of the four is a specification.

*What was done about the half that is fixable.* `check_civil_literal` fails the
run on a `CivilDate{` or `CivilTime{` literal anywhere in `src/` outside
`src/cal/cal.npk`, and it is **commissioned** rather than merely written
(TM-126): two planted violations, each with a clean control, and one of the
controls is the banned form written **in a comment** — because `src/lib.npk`'s
own header spells the fake-date literal out in prose to document this rule, so
a grep-shaped check would fail the repository on the paragraph arguing for it.
That is `check_purity`'s first-run failure (TM-138's family) met in advance
rather than discovered.

*What it cannot do, said plainly rather than left to be over-read:* it cannot
reach a consumer. The library's guarantee to a caller is "nothing `ntime`
returns is an unreal date", and that is a real and useful guarantee — it is
simply not the one C-8 claimed.

*Alternatives declined:*

- **Wrap the fields in a nominal wrapper** — `struct:CivilDate = { Inner:v; }`
  with `Inner` unexported. The umbrella is hand-written, so `Inner` would
  simply not be re-exported; but a consumer imports `src/cal/cal.npk` directly
  in every test in this repository, `Inner` is `pub` there, and the wrapper
  buys an indirection at every field read for a guarantee it does not deliver.
- **Say nothing and rely on the constructors.** That is what C-8 already did,
  and it is how a later cycle comes to write an algorithm against a promise
  nothing keeps. The two use-after-frees cycle 0.0 shipped were both this
  shape.
- **Treat it as a compiler request for private fields.** It may be one, and it
  is not this repository's to raise on a design preference: the language's
  visibility model is a settled compiler decision, not a gap, and O-N ids are
  for gaps. If a sibling library meets the same wall the case is stronger made
  once, jointly.

---

# Cycle 0.1.0b — the adoption to compiler `c3bdae2`, ratified 2026-09-25

Seven decisions, each drafted at planning (`meta/roadmap/0.1/0.1.0b.md` §8,
PD-1 … PD-7, in that order) and recorded here by the worker in the commit that
makes the change it describes. Every measurement below was taken at compiler
`c3bdae2`, the close of its cycle 1.5, unless it names another pin.

### TM-149 — `uint64`'s maximum is `~0u64`

**2026-09-25, cycle 0.1.0b (PD-1). Supersedes TM-134 in part.** The compiler's
D-310 folds an integer `+ - *` whose operands are compile-time constants and
refuses one whose value does not fit, `NITPICK-TYPE-076`; D-311 makes `uint64`'s
upper half a bit operation, which never overflows, and changes D-148's example
to `~0u64`. **Measured:** `fixed uint64:U64_MAX = 0u64 - 1u64;` — the spelling
TM-134 settled — is refused `NITPICK-TYPE-076` at both of this tree's sites
(`tests/unit/bytes_put_int.npk`, `tests/unit/limits_named.npk`), **even as the
`fixed` initialiser TM-134 said was the one place it worked**; `~0u64` compiles
and both tests pass, `limits_named` counting twenty digits off the constant and
`bytes_put_int` formatting it.

*The decision:* this library's `uint64` maximum is `fixed uint64:U64_MAX =
~0u64;`. **TM-134's lesson stands** — the value is a named constant, declared
once and never an expression re-typed in a function body — and its spelling
does not.

*Alternatives declined:* `(1u64 << 63u64) | ((1u64 << 63u64) - 1u64)` — D-311
admits it, and it is a longer spelling of the same value that a reader has to
verify; `0u64 -% 1u64` — a wrapping operator where nothing wraps by design hides
what the constant is.

### TM-150 — `vec_reserve<T>` relocates with `ralloc`, and TM-132's restriction now stands on the element drops alone

> **SUPERSEDED IN PART by TM-214 (2026-10-01).** The restriction it left
> resting on the four element drops is stated at the type, `Vec<T: Copy>`,
> and the compiler refuses an owning `T` wherever it is written. Its
> `ralloc` row stands, and so do its measurements — the churn pair TM-196
> committed for them retires with the `T` it measured. The text below is
> left exactly as written.

**2026-09-25, cycle 0.1.0b (PD-2). Supersedes TM-136 in part.** The compiler's
D-264 makes a bare type parameter move-only in the body that names it, because
a generic body is checked once for every type it is instantiated at. It refused
`vec_reserve<T>`'s element copy, `into[i] = from[i]`, `NITPICK-TYPE-046` at
`src/core/vec.npk:167`. A relocation is a bitwise move of the whole block, and
`ralloc` is that operation: it grows in place where it can, else allocates,
copies the old block's bytes and frees it — correct at any `T`, with no element
copy for D-264 to refuse and no loop to carry a measure. `vec.npk` now holds no
loop, compiles with no diagnostic, and **its row is correct at an owning `T` by
construction where the loop was correct by accident** (TM-136's extent table).

**TM-136's reason 2 is false at `c3bdae2`** — `NITPICK-TYPE-046` does fire
inside a generic body — and reason 1, the element-drop loop refused
`NITPICK-MOVE-001` in this file's spelling, is unchanged (measured again: the
hoisted-slice `move(from[i])` loop and a generic dropping `vec_set` over one
slice are both `MOVE-001`). **So `Vec<T>` stays restricted to a non-owning `T`,
and the restriction rests on the element drops alone:** at an owning `T`,
`vec_set`, `vec_clear`, `vec_truncate` and `vec_free` each discard elements they
do not drop — a leak `exit 0` cannot see (TM-106).

**Four, not five — the plan's draft named `vec_pop` among them and the
measurement removed it.** `vec.npk`'s header and this decision's draft both said
five operations owe a drop, `vec_pop` included; that list descends from TM-132's
five rows, which were the rows *built on the move-out primitive*, and a row
built on a move is not a row that owes a drop. `vec_pop`'s `move` hands the
element to the caller. Measured at `T = string`: two million push-then-pop
cycles end with `NPK_HEAP_STATS`'s `peak_live` at **120** bytes, and the same
cycles with `vec_clear` in place of the pop end with **48 000 096** retained,
both at exit 0. The decision is unchanged by the correction; its extent is
stated as measured.

*Consequences, measured:* a push after `vec_free` still traps `Unreachable`,
exit 95 — the freed block now reaches the allocator's check in `ralloc` instead
of `dalloc`; `ralloc(p, 0)` cannot happen, since past the early return
`want > cap >= 0` and so `n >= want >= 1`; and `vec_pop`'s `move`, written at
cycle 0.0.5, is still the right spelling — the same body without it is refused
`NITPICK-TYPE-046`.

*Alternatives, measured and declined:* `into[i] = move(from[i])` over the
hoisted slices — `NITPICK-MOVE-001`; the slices re-made inside the loop with
`move` — compiles, and spends a loop, a measure and a `DecreasesViolated` arm to
express a bitwise copy; a byte-wise copy over `uint8` slices — re-implements
`ralloc`.

### TM-151 — every loop states the measure a reader can defend, and the reading is a committed record

**2026-09-25, cycle 0.1.0b (PD-3).** The compiler's D-304 refuses a `while` or
`when` that states neither `decreases E` nor `unbounded` (`NITPICK-TYPE-072`),
checks the measure at the loop's head in every build and traps
`DecreasesViolated` when it fails to shrink. **Measured before the sweep:** 49
loops refused, 7 in `src/core/` and 42 in `tests/`; `vec_reserve`'s went with
TM-150, leaving 48. The compiler's own sweep tool (`decreases_sweep.py`, with the
loop dump built from the pinned compiler's source) wrote **29** in the shape it
proves monotone and listed **19** for a reader. The reading is
`meta/roadmap/0.1/decreases_read.txt`, applied by the tool: 29 written, 19 read,
0 listed, 0 stale, 0 errors — and **none `unbounded`**, so `VERIFICATION.md`
P-9's claim is now the language's check.

*Two readings that are not the obvious one, and why:*

- `bytes_reserve`'s copy loop is bounded by `b.len`, read through a pointer. A
  `decreases b.len - i` row stays `open` whatever the proof effort (the
  compiler's DEF-14 frame problem), so the bound is **hoisted** into a local
  `live` first; the body never writes `b.len`, so nothing changes at run time.
- `bytes_put_int`'s negative loop runs `x` from a negative value toward zero.
  The obvious measure, `0i64 - x`, **overflows at `int64` MIN** — the one input
  the function exists to get right — and a measure's own arithmetic is checked,
  so it would trap `IntOverflow` there. `decreases 0i128 - (x => int128)` widens
  with the checked cast and cannot overflow; a loop's measure may be wider than
  64 bits (TYPE-073 limits only a function's). The unit test's `int64` MIN case
  passes.

**And the clause's two words are reserved now.** D-304 added `decreases` and
`unbounded` to the compiler's `VerificationKeyword` production, so each is
refused as a local name at `c3bdae2` — measured, `int64:decreases = 1i64;` and
`int64:unbounded = 1i64;` are each `NITPICK-PARSE-002` at the declaration, while
the same program naming the local `measure` compiles. `BUILD.md` B-18's "ten"
is twelve at this pin, and §7's table gains both — beside `sealed` and
`hidden`, the field qualifiers of the compiler's D-313 and D-314, measured the
same way and refused the same way, which cycle 0.1.0c is the first here to
write.

*Alternatives declined:* `decreases b.len - i` for the pointer bound — `open`
under DEF-14 forever; `NTIME_DIGITS_MAX - n` for the digit loop — a trip budget,
which D-304 refuses as a measure because it is not why the loop ends;
`(0i64 -% x) =>! uint64` — correct, and relies on wrapping at exactly MIN, which
reads as a trick.

### TM-152 — the arm codes are the same in every repository, and a test's answer never equals one

**2026-09-25, cycle 0.1.0b (PD-4).** The four identities the compiler's cycle 1.5
added get one code each, chosen by the orchestrator for every library so that
two streams cannot choose differently: **`StackExhausted` 106, `MachineFault`
107, `DecreasesViolated` 108, `LimitViolated` 109** (the last used from cycle
0.1.0c). They extend the uniform run 91–96 rather than forking it; the board
found every code 80…99 already in use somewhere in the six work repositories,
and 97, 89 and 90 meaning different things in different ones.

**The collision rule: no test's expected exit equals an arm code unless the test
asserts that trap.** The five tests expecting 94 assert `OutOfBounds`, which is
the exception the rule names. `tests/probe/defect/derive_payload_enum/case3_hash_and_clone.npk`
expected **107** as its *computed* answer, `(same_hash * 100) + payload`, and
once its `failsafe` named `(MachineFault) { exit 107i32; }` a hardware-fault trap
and the measured answer were the same exit code — the planning dry run's
`ok … exit 107` could not say which it saw. It answers `(same_hash * 10) +
payload` now, expecting **17**. Checked with `git grep -hE '^// expect-exit:
[0-9]+' -- tests`: `0` ×43, `94` ×5, `11`, `17`, `121` — none an arm code it does
not assert.

*Alternatives declined:* a different `MachineFault` code in this repository —
the point of the codes is that they are the same everywhere, and the collision
was a test's encoding, not the code; leaving 107 — a verdict that cannot tell a
trap from the answer is not a verdict.

### TM-153 — the undefined-symbol scan still never FLAGS a syscall; at `c3bdae2` it SEES one
> **SUPERSEDED IN PART by TM-250 (2026-10-08, cycle 0.3.1)**: its *"`check_purity`
> (S-10b) is still the only thing here that answers"* — one of two since then;
> and its declined alternative, the IR call-edge scan, is built: BESIDE the
> symbol scan, which it does not replace, and beside `check_purity`. The text
> below is left exactly as written.

**2026-09-25, cycle 0.1.0b (PD-5). Supersedes TM-118 and TM-126 in part.** Both
said a module that issues a raw syscall has an **identical** undefined set to one
that does not — `nitpick-regex`'s RX-120, 29 symbols each way, "reproduced
here". **Measured** (`npkc`, `llc -O0 -filetype=obj -relocation-model=static`,
`nm -u`, on a floor-only program and the same program calling `sys(39)`):

| pin | floor-only | + `sys(39)` | the difference |
|---|---:|---:|---|
| `c3bdae2` | 5 | 8 | `npk_chain_push`, `npk_raise`, `npk_sys6` |
| `aaffb87` | 2 | 5 | `npk_chain_push`, `npk_sys6`, `npk_trap` |

So the sentence was false at this repository's previous pin as well: it held at
pins that emitted the whole prelude into every program, and the compiler's 1.5.2d
prelude trim — already in `aaffb87` — ended that. **What stays true, and is the
claim that matters:** `npk_sys6` is defined by `npkrt.o`, so it is in the
allowlist, and the scan never FLAGS a syscall. It is still not a purity result,
and `check_purity` (S-10b) is still the only thing here that answers "did this
module touch the kernel". The five live sites that carried the evidence are
corrected, each with the measurement and its pin (`harness/checks.py` twice,
`harness/elf.py`, `BUILD.md` B-2c, `SAFETY.md` S-10b), and the five that said
the scan "cannot see" a syscall now say it cannot **flag** one, which is true at
every pin. The plan listed three of those five; `harness/build.py`'s `scan`
docstring and `TESTING.md` §2's `check_purity` row were found by the sweep.

*Alternative declined:* replace the scan with the IR call-edge scan now — outside
an adoption, and with nothing yet to find; `../OPEN_QUESTIONS.md` O-X9 holds it,
with its reason for waiting.

### TM-154 — O-N18 and O-N19 have landed, and the corpus asserts it

**2026-09-25, cycle 0.1.0b (PD-6).** At `c3bdae2`, `check_exemptions_live`
reported three recorded verdicts moved — the mechanism TM-137 built, working as
designed: `fixed_array_len/case1_local_array_len.npk` from `npkc` to `run:0`
(O-N18, the compiler's DEF-22), and `generic_owning_copy`'s `case1` and `case4`
from `run:0` and `run:170` to `npkc` (O-N19, fixed by the compiler's D-264).

*The decision:* each file carries the marker that is now true of it —
`case1_local_array_len` `// expect-exit: 0`; `case1_generic_bare_copy` and
`case4_use_after_free` `// expect-error: NITPICK-TYPE-046` — and the three
`EXPECT_EXEMPT` entries are deleted, leaving only the three support modules.
**`case3_generic_scalar`, the scalar control, takes `// expect-error:
NITPICK-TYPE-046` too**: D-264 checks the generic body once for every
instantiation rather than at the scalar it happens to be called with, and the
diagnostic says so. The corpus arithmetic is now `24 = 0 exempt + 24 asserted
(13 run, 11 refusal)`.

*The controls* are the pre-adoption text at the kept `aaffb87` pin, re-run at
0.1.0b: `npkc` exit 1 with `NITPICK-EMIT-002` for `case1_local_array_len`, and
`run:0`, `run:0`, `run:170` for `case1`, `case3`, `case4` — the verdicts the
exemptions had recorded, exactly. The pair, accepted at one pin and refused at
the next, is what makes each file a test of the fix and not of the file. (The
adopted `case4` could not be its own control: its loop carries a `decreases`
clause, which `aaffb87` does not parse — measured, `NITPICK-PARSE-001`.)

*Alternative declined:* leave the files exempt with updated verdicts — an
exemption exists for a file no marker can describe, and a marker now can.

### TM-155 — the harness's floor is six, the umbrella is a generated row, and a `decreases` clause arms `DecreasesViolated`

**2026-09-25, cycle 0.1.0b (PD-7).** Three changes to `harness/arms.py`, each
forced by what the compiler's `NITPICK-REACH-002` lines said over every root:

1. **`FLOOR` names six.** `StackExhausted` (D-305: every emitted function checks
   its stack) and `MachineFault` (D-307: a hardware fault reaches `failsafe`)
   were demanded by all 61 roots that reach the reachability analysis. The
   self-check's calibration moves with it: `probe11_silent_lib` **6**,
   `probe11_arms_lib` **7**, `probe11_calc_lib` **10** — each 4 / 5 / 8 plus the
   same two — and the overstatement fixture's `real` set gains them, so
   `NotAnArm` stays the only overstatement it plants.
2. **A `decreases` clause in a module's code text arms `DecreasesViolated`**
   (`MEASURE_ARM`), beside S-4b's three arithmetic rules; `unbounded` arms
   nothing. Measured over the tree: `DecreasesViolated` was demanded by 20 of
   the 61 roots, every one reaching one of this tree's own measured loops — no
   prelude call this library makes arms it.
3. **`src/lib.npk` is a row.** `public_modules` excluded the umbrella *"until
   there is anything to re-export"*, and there has been since cycle 0.0.4; it
   is the import a consumer writes. Its bill is **12** (`DecreasesViolated`,
   `DivByZero`, `DivOverflow`, `HeapBadRequest`, `HeapOom`, `IntOverflow`,
   `MachineFault`, `OutOfBounds`, `StackExhausted`, `Unreachable`, `WildLeak`,
   `cal.ETimeValue`), and it is the row that **calibrates rule 2 on real code**:
   without the rule it is short by exactly `DecreasesViolated`, because only the
   umbrella reaches `src/core/bytes.npk`'s loops. `check_failsafe_arms` reports
   seven public modules and seven rows — `cal` 11, the umbrella 12, the five
   others 6 — each diffed against `NITPICK-REACH-003` in both directions.

*Alternatives declined:* keep excluding the umbrella — it is the import
consumers write, and its own exclusion named the condition for including it; a
support specimen for rule 2 instead of the row — redundant, since the row is
real code and fails without the rule.

---

# Cycle 0.1.0c — the access properties, ratified 2026-09-25

Five decisions. The first four were drafted at planning
(`meta/roadmap/0.1/0.1.0c.md` §5, PD-8 … PD-11, in that order); the fifth was
asked for by the dispatch, which carried O-N8's discharge from the workbench
registry. Each is recorded by the worker in the commit that makes the change it
describes. Every measurement is at compiler `c3bdae2` unless it names another
pin, and each is a program run in the subcycle's scratch, recorded with its
command in `0.1.0c.md`'s execution record.

### TM-156 — `Vec<T>` and `Bytes` carry the access properties: `items` hidden, the lengths sealed under `ListLen`
> **SUPERSEDED IN PART by TM-193 and TM-195 (2026-09-26).** Its "What it
> does NOT do" is answered — a whole-struct copy of a `Vec` is refused
> `NITPICK-TYPE-046` since the marker (TM-193), and a write through
> `Bytes.body`'s pointer is `NITPICK-TYPE-080` since `body` is hidden
> (TM-195) — and the alternative it declined, `body` hidden, is taken. The
> qualifiers it chose stand. The text below is left exactly as written.

**2026-09-25, cycle 0.1.0c (PD-8).** The workbench board's re-pin worklist
item 13, decided on safety by the compiler seat with the author (*"keep our
`Vec` and give it the three properties"*), using the compiler's D-314
(`hidden`), D-313 (`sealed`) and D-308 (a field's own `limit`):

```nitpick
pub struct:Vec<T> = { hidden wild T->:items; sealed limit<ListLen> int64:count; sealed limit<ListLen> int64:cap; };
pub struct:Bytes = { sealed buffer:body; sealed limit<ListLen> int64:len; };
```

*Measured, each a consumer program importing the one module:* `v.count = 3i64`
and `v.cap = 64i64` — `NITPICK-TYPE-079`, once each; `v.items[0i64]` —
`NITPICK-TYPE-080`; `b.len = 2i64` and `b.body = buffer_new(8i64)` —
`TYPE-079`; a consumer's `Vec{ count: 0i64, cap: 0i64 }` — `TYPE-079` twice and
`TYPE-027` for the field it cannot name; and `v.count`, `v.cap`, `b.len` and
`b.body.cap` read — compiles, runs, exit 0. `probe16`, `probe16b`, `probe16c`
and `probe16e` assert four of these on every run.

*The qualifier order is measured, not read:* `sealed limit<ListLen> int64:f`
parses; `limit<ListLen> sealed int64:f` is `NITPICK-PARSE-001` "expected a
type" at the column of `sealed` — although the compiler's `TYPE_REFERENCE.md`
§9.1.2 example at the pin writes that order. `VERIFICATION_REFERENCE.md` §2.1
writes the order that parses. A finding for the compiler side, not a defect
this library stops for.

*The bill, from `NITPICK-REACH-003`:* a program importing `src/core/vec.npk`
owes **8 → 9**, `src/core/bytes.npk` **11 → 12**, the umbrella **12 → 13** —
each the same set plus `LimitViolated`; `cal` stays **11**. The compile sweep
names `LimitViolated` in exactly nine roots, every one a consumer of `vec` or
`bytes`, and each now names it with this ecosystem's code, 109 (TM-152).

*What it does NOT do, measured and handed on rather than decided here.* The
workbench's question 9, raised by `nitpick-regex`'s planner, holds for this
library: `sealed` keeps a field's own bytes, and D-313 lets a write THROUGH a
sealed pointer field pass, so a consumer's `b.body.ptr[0i64] = 65u8` compiles,
links and runs — `bytes_view` then reads 65 where the sink wrote 97 — and a
write at `b.body.cap`, one byte past the allocation, runs at exit 0 with no
trap. And a WHOLE-STRUCT copy of a `Vec` names no field at all:
`Vec<int64>:w = v;` compiles, and after `vec_free(@v)`, `vec_at(@w, 0i64)`
reads the allocator's `0xAA` poison (exit 170); `v = u;` compiles too. `Bytes`
has no such door — `Bytes:c = b;` is `NITPICK-TYPE-046`, its `buffer` making
it move-only. Both gaps are written into `src/core/bytes.npk`'s and
`src/core/vec.npk`'s headers, and the question is the author's.

*Alternatives declined:* a `VecLen` rule of our own — the prelude's `ListLen`
is the bound the compiler's own length facts use, and a second copy is a second
place to disagree; `$ > 0` — `NITPICK-TYPE-077`, a field's rule must admit the
vacant value 0; `count`/`cap` hidden — they are read across modules and by
tests; `items` merely sealed — a read of the bare pointer outside `vec` IS the
unchecked index TM-108 closed by convention, and `hidden` makes it a compile
error; `body` hidden now, which question 9 recommends — it refuses the reads
tests and consumers make of `b.body.cap` until an accessor replaces them, and
the dispatch said to land item 13 as this subcycle's plan decides and record
the gap.

### TM-157 — `CivilDate` and `CivilTime` seal every field, and `CALENDAR.md` gains C-8c

**2026-09-25, cycle 0.1.0c (PD-9). Supersedes TM-148 in part.** TM-148's
measurement — a consumer's `CivilDate{ year: 32000i32, month: 99u8, day: 99u8 }`
compiling, linking and running at `aaffb87` — stays true of that pin. Its
premise, that the language has no per-field visibility, is false at
`c3bdae2`: D-313's `sealed` is read anywhere and written only by the declaring
module. Every field of both types is sealed:

```nitpick
pub struct:CivilDate = { sealed int32:year; sealed uint8:month; sealed uint8:day; };
pub struct:CivilTime = { sealed uint8:hour; sealed uint8:minute; sealed uint8:second; sealed uint32:nanos; };
```

*Measured:* `probe15`'s unchanged body is `NITPICK-TYPE-079` ×3, one per field
named, which is the day its header was written to announce; `a.month = 13u8`
on a constructed date — `TYPE-079` (`probe16d`); a `CivilTime{ hour: 24u8, … }`
literal — `TYPE-079` ×4; `dt.date.month = 13u8` through an unsealed
`CivilDateTime` — `TYPE-079`, a write reaching a sealed field through a path;
`CivilDate:v;` then `v.month` — `NITPICK-ASSIGN-001` (D-010); every field read,
`d.clone()`, `d.cmp(e)` and a `CivilDateTime` literal of two constructed values
— compile and run. **The one route left is `wild` storage reinterpreted by
`=>!`:** eight bytes from `alloc`, written through a `uint8` slice and read as
a `wild CivilDate->`, give month 99 at exit 0 — the author's opt-out, as for
every checked property, stated in C-8c rather than hidden.

*So C-8 holds of the TYPE again for every module but `cal`* — C-8c, which
narrows C-8b and leaves its text as the record. C-8b's second bullet stands
(write downstream functions total), because it costs nothing and the opt-out
exists; its first bullet goes with its check (TM-158). `CALENDAR.md` §3's code
block carries the qualifiers, with a dated note, because `src/cal/cal.npk`
copies that block verbatim. `CivilDateTime` is not sealed: its members can
only have come from the constructors, and the seals hold through it.

*And one site TM-148's count missed.* It found four live sites carrying the
strong reading of C-8 over 177 tracked files. `civil_date`'s own comment was a
fifth — *"skips the question … BECAUSE `CivilDate` CANNOT HOLD AN UNREAL ONE"*
— false of a consumer from cycle 0.1.0 to 0.1.0b. The seal makes it true with
two stated exceptions, `cal` itself and the `wild` opt-out, and the comment now
says so beside the original sentence.

*Alternatives declined:* `hidden` — the fields are read everywhere, and
`tests/unit/civil_construct.npk` reads all seven; not sealing and keeping C-8b —
it leaves unenforced a guarantee the language can now enforce, the
house-rule-over-compiler shape this ecosystem refuses; a `limit` on `month` or
`day` — `NITPICK-TYPE-077` requires the rule to admit 0, so `$ >= 1` cannot be
written, and a rule that half-states C-4 is `VERIFICATION.md` P-7's warning.

### TM-158 — `check_civil_literal` retires

**2026-09-25, cycle 0.1.0c (PD-10).** Its property — no `CivilDate{` or
`CivilTime{` literal in `src/` outside `src/cal/cal.npk` — is `NITPICK-TYPE-079`'s
for every module but `cal`, consumers included, which is strictly more than the
check could reach. Removed: the function and its section in
`harness/checks.py`, its entry in `checks.LIVE`, its two planted violations
and two controls in `harness/selfcheck.py` — the self-check now reads **16**
planted and 16 controls, read from the run — and its row in `TESTING.md` §2,
whose text V-1a's dated note quotes.

*The search, with its denominator* (`git grep -n 'check_civil_literal' HEAD --
':!meta/roadmap/done' ':!meta/roadmap/0.1/0.1.0b.md' ':!meta/roadmap/0.1/0.1.0c.md'
':!meta/roadmap/0.1/0.1.1.md'`): **25 lines in 9 files** — the plan's 23 predates
the two cycle-README lines its own commit added. **15 edited** (7 removed with
the code, the `TESTING.md` row, the three live prose sites in `CALENDAR.md`
C-8b, `src/lib.npk` and `probe15` — each kept as dated history beside its
correction — and two in the cycle README), **9 history left as written**
(TM-148, five in `0.1.0.md`, three of the cycle README's 0.1.0 lines), and **1**
the cycle README's own 0.1.0c row, which describes this retirement.

*Two counts were stale because of this check, and are true again because of
its retirement:* `CLAUDE.md`'s "thirteen today" and `TESTING.md` V-1a's "17
rows, 13 live" said so through cycles 0.1.0 and 0.1.0b while the family was
fourteen. Each carries a dated note with the re-derivation — the run's `[5/9]`
line reads `10 live`, and `run.py` drives three more outside step 5.

*Alternative declined:* keep it as a belt — a tree check duplicating a compiler
rule is a second statement of the rule that can be wrong on its own, and the
probes that pin the rule (`probe15`, `probe16d`) are the stronger instrument
because they run the compiler.

### TM-159 — `limit<` in a module's code text arms `LimitViolated` in the S-6 generator

**2026-09-25, cycle 0.1.0c (PD-11).** A fifth rule in `harness/arms.py`'s
`_arith_arms` (`LIMIT_ARM`), beside TM-155's `decreases` rule: the compiler's
D-308 checks a limited field after every write and traps `LimitViolated`, so a
module whose code text carries `limit<` arms it in every consumer. **Calibrated
by the umbrella row, measured both ways** by calling the generator's own
`diff_bill` with and without the rule: with it, `src/lib.npk` computes 13 and
`NITPICK-REACH-003` lists 13; without it the row is **SHORT by exactly
`LimitViolated`**, and the six other rows are unchanged. `SAFETY.md` S-4b's
machinery table gains the `limit` row and S-4's umbrella row reads 13.

*An over-approximation in one direction only:* the compiler arms the identity
at the WRITES, so a `limit<` on a field its module never writes would make the
computed bill overstate — which `check_failsafe_arms` reports in both
directions, so it cannot drift in silence.

*Alternative declined:* no rule, and the umbrella row excluded again — for
TM-155's reasons: it is the import a consumer writes, and it is the row that
fails without the rule.

### TM-160 — O-N8 is discharged: fixed since pin `94874ce` by the compiler's D-248

**2026-09-25, cycle 0.1.0c.** O-N8 — a root file whose `mod:` name mismatched
its basename, with a sibling carrying that name, compiled at exit 0 into IR with
two `define i32 @main` — was raised at cycle 0.0.0 and accepted as the
compiler's DEF-2. Cycle 0.1.0b found its six-line recipe refused at `c3bdae2`
and did not strike it, because striking is a decision. **Measured here, the
recipe at every pin this workbench keeps** (`npkc beta.npk`, the sibling
present, each status beside its artefact):

| Pin | Verdict |
|---|---|
| `950bb1d` — cycle 0.0.0, where it was found | exit 0, `.ll` written, **two** `define i32 @main` — the defect |
| `94874ce`, `0dfddac`, `aaffb87`, `3d15ac9`, `c3bdae2` | exit 1, no `.ll`, **`NITPICK-RESOLVE-012`** — *"a file's header names the file"* |

At `c3bdae2` the refusal is the same without the sibling, and the
matching-header control compiles. So the ask was met by **D-248**, which landed
at the compiler's 1.5.1b step 1 and reached this repository with the
`94874ce` re-pin on 2026-09-04 — and this repository went on describing O-N8
as live at every pin it has used since: four of its five, `94874ce`, `0dfddac`,
`aaffb87` and `c3bdae2`. (`3d15ac9` was never this repository's pin; it is in
the table because the workbench keeps it.) The workbench registry struck it on
2026-09-25.

*The decision:* O-N8 is struck through in `OPEN_QUESTIONS.md` with this number
and its text kept; `tests/probe/defect/README.md`'s table row and section say
since when, and the table gains a dated note that every defect it lists has
since been discharged, with the three later corpus directories it never listed.

*Alternatives declined:* commit the pair as an asserted regression case — the
compiler's own suite pins the refusal (`tests/modules/rejection/header_mismatch.npk`
at `c3bdae2`), nothing in this library was ever shaped around the defect, and
two files with deliberately mismatched headers would add a test of the
compiler's resolver to a subcycle whose unit count was planned; wait for the
compiler to announce it — the measurement is the discharge, as it was for
O-N4.

---

# Cycle 0.1.1 — the algorithms, ratified 2026-09-25

Four decisions, drafted at planning (`meta/roadmap/0.1/0.1.1.md` §9, PD-12 …
PD-15, in that order) and recorded here by the worker in the commit that makes
the change each describes. Every measurement is at compiler `c3bdae2` and is
recorded with its command in `0.1.1.md`'s execution record.

### TM-161 — the range's first day is −4 371 587, so the range holds 7 304 484 days and its first second is −377 705 116 800

**2026-09-25, cycle 0.1.1 (PD-12). It supersedes TM-014 in part (its bounds),
and TM-026 and TM-122 in part (their count).** `NTIME_DAY_MIN` is **−4 371 587**,
the day number of −9999-01-01; the range holds **7 304 484** days; and
`NTIME_SECS_MIN` is **−377 705 116 800**. The old −4 371 588 is the day number
of **−10000-12-31** — the day before the range, in a year C-4 refuses — and it
passed every relation written beside it because each relation had been derived
from it: `limits.npk`'s three hand-checked lines and `tests/unit/limits_named.npk`
all held between numbers that were wrong together.

*Measured, four ways, and the fourth was already in the tree:*

- −9999-01-01 to 0001-01-01 is exactly 10 000 years, 25 × 146 097 = 3 652 425
  days, and 0001-01-01 is day −719 162 (Python 3.12.3's `date.toordinal()`), so
  −9999-01-01 is day −4 371 587;
- Hinnant's `days_from_civil(−9999, 1, 1)` is −4 371 587, and `(−10000, 12, 31)`
  is −4 371 588;
- **`tests/unit/range_constants.npk`, written first**, ran against the
  unchanged constant and failed at its first assertion — the harness printed
  `FAIL  tests/unit/range_constants.npk` over `-O0 exited 10; the header
  expects 0` and the same for `opt -O2` — and exits 0 since the constant moved;
- **and `tests/probe/probe07_negative_div.npk` has asserted
  `days_from_civil(-9999, 1, 1) == -4371587` since cycle 0.0.0** (`ef14210`,
  2026-09-03), under the comment *"The ends of CALENDAR.md's supported range"*,
  green on every run since 0.0.2. For three weeks the tree held two values for
  one quantity — one in the specification and the constant, one executed in a
  probe — and nothing compared them.

*Impact, stated plainly:* both constants are public (re-exported by
`src/lib.npk` since cycle 0.0.4), and each named a day the library cannot
represent. With the old value `days_to_date(NTIME_DAY_MIN)` would have passed
its own range check and been refused by `civil_date` — two answers for one
bound — and cycle 0.1.2's gate would have failed on its first element. No
consumer exists yet (`date` is gated on cycle 0.7), so the damage was to
documents.

*Two more range numbers, found in the same sweep and corrected in the same
commit:*

- **the month-length sweep's size**, `TESTING.md` V-2 and the cycle README's
  0.1.2 checklist, read **239 976** — 19 998 years × 12. `[−9999, +9999]` is
  19 999 years: **239 988**. The same shape, a count of the range one short at
  the bottom, in a number no relation checked and that 0.1.2 would have typed
  into a `// sweep-count:`;
- **`TIME_MODEL.md` M-8** said both bounds fit `int64` "with twenty-seven
  orders of magnitude to spare": `int64` holds 9.2 × 10¹⁸ and the larger bound
  is 3.8 × 10¹¹, a ratio of 2.4 × 10⁷ — **seven**.

*The extent, with its denominator.* `git grep -n
'4371588\|4 371 588\|7304485\|7 304 485\|377705203200\|377 705 203 200' --
':!meta/roadmap/0.1/0.1.1.md'` at the commit before this one: **36 lines in 16
files = 25 edited to the corrected value + 2 the cycle README's flag on this
finding, resolved in place + 9 history left as written** (TM-014, TM-026 and
TM-122's settled text — five lines, each decision now carrying the marker — and
four in `meta/roadmap/done/0.0/`). The same command over the working tree
afterwards, `--untracked`, finds 36 lines again, every one of them now a dated
note, a marker or settled text naming the old value as the old value — read,
not counted.

*Alternative declined:* keep −4 371 588 and widen the range by a day — C-4's
range is years −9999 … +9999, the constant names its first day, and a range
whose first day lies in a year the constructor refuses is two ranges.

### TM-162 — `date_to_days` is total and `never fails`; `days_to_date` checks its range first and builds through `civil_date`

**2026-09-25, cycle 0.1.1 (PD-13).** The two functions are `0.1.1.md` §2's text,
checked line by line against Hinnant's page (read 2026-09-25) rather than
against the digest, and they compiled and ran as planned.

- **`date_to_days` is `never fails` and total over every field value.** With
  `year` an `int32` and `month`/`day` `uint8`, widened by the CHECKED `=>`
  (C-12), `|era| ≤ 5.4 × 10⁶` and `|era × 146 097| ≤ 7.9 × 10¹¹`: nothing can
  overflow `int64`, and every divisor is a literal (TM-163), so no input traps.
  After C-8c its argument can only have come from `civil_date`, and the
  totality is C-8b's second bullet, kept because it costs nothing and `wild`
  storage is still an opt-out. *Declined:* a fallible `date_to_days` that
  re-checks validity — the seal already guarantees it, and a second copy of
  the check is a second place to disagree.
- **`days_to_date` checks its range FIRST, before `n + 719468`** (S-12). At
  `int64` MAX that addition traps `IntOverflow`; `tests/unit/days_to_date_refused.npk`
  asserts the refusal arrives through the `Result` at both `int64` extremes,
  and **the same file against a scratch copy with the two range lines deleted
  exits 93** — so the test sees the ORDER, not merely the check.
- **`days_to_date` builds through `relay civil_date(y, m, d)`**, not a struct
  literal. `civil_date` stays the only builder of a `CivilDate` in `src/`; the
  narrowing is validate-then-narrow by construction (TM-105), with no `=>!` in
  `days_to_date`; and an algorithm error becomes a refusal the 0.1.2 sweep sees
  rather than a wrong date it might not. **Measured, not argued:** with the
  negative-year correction deleted from `days_to_date`'s `era` (scratch), the
  algorithm produces day 0 of a month and `civil_date` refuses it —
  `day_number_vectors` exits 33, row 12's backward code, and `range_constants`
  exits 15. *Declined:* the literal — one line shorter, and it moves the
  narrowing back into this function; a private `Ymd` struct returned to a
  wrapper — a second type for one caller.
- **The negative-year corrections are Hinnant's, as given** (C-10): `era`'s
  `y - 399` and `z - 146096`. With `date_to_days`' deleted (scratch),
  `day_number_vectors` exits 32 — row 12, 0000-02-29, the first date whose
  shifted year is negative — while `range_constants` still exits 0, because
  −10000 is a multiple of 400 and truncation and floor agree there. The two
  tests are not redundant, and the mutation is what shows it.
- **`is (c) : a : b`** is the ternary (CONTROL_REFERENCE §1.4), and Hinnant's
  `(m <= 2)` added to an integer is an `if`. The names are his — `era`, `yoe`,
  `mp`, `doy`, `doe` — and the parameter is `cd`.
- **No loop**, so no measure and no `DecreasesViolated`: `check_failsafe_arms`
  reads `cal`'s bill as **11** with the functions in, the same eleven as
  before them. The module header says the first loop would add the arm.
- **`CALENDAR.md` C-12 is amended** by this decision: its figure *"`era *
  146097` at year −9999 is about −4.4 × 10⁶"* was the day number, not the
  product (which is −3 652 425), and its last clause promised `date_to_days` a
  range check it does not have and does not need.

**And a test-writing fact the plan did not have, measured here:** a `Result`'s
`.value` may be read after its `is_error` has been tested on the same path, and
not before (`NITPICK-TAINT-001` otherwise). The three new tests use it so that
a refusal exits with its own assertion's code instead of the anonymous
`ETimeValue` arm, which is what made the mutation codes above readable.

### TM-163 — C-11 states its rule without a list, and `check_literal_divisors` enforces it over `src/cal/`

**2026-09-25, cycle 0.1.1 (PD-14).** C-11 read *"every division in them is by a
nonzero literal (4, 5, 100, 400, 146097)"* — `days_from_civil`'s four divisors
and one of `civil_from_days`' nine, so the list was short by eight the day the
second algorithm arrived. **C-11 now states the rule — every divisor in
`src/cal/` a positive integer literal, nonzero so the divide-by-zero trap is
unreachable and not −1 so `MIN / −1` is too — and names no divisor.** The list
is `check_literal_divisors`', a new live tree check in `harness/checks.py`,
registered in `checks.LIVE` beside `check_constants_named`: at this commit it
reads **17 divisions over 1 file** in `src/cal/`, every one a positive literal.
`SAFETY.md` S-16's closed list and S-4b's prediction of `cal`'s divisors are
amended the same way, and `VERIFICATION.md` §2's discharge sentence with them.

*What the check reads:* the code of every `.npk` under `src/cal/` with comments
AND string bodies blanked — `strip_strings` moves from `harness/arms.py` into
`checks.py`, beside `strip_comments`, so one definition of a string serves the
S-6 generator and this check. **`code_lines` never blanked strings**, although
the retired `check_civil_literal`'s docstring said it did and this subcycle's
plan repeated it; read literally, the plan's check would have failed `cal.npk`
on its own `use "../core/limits.npk"` lines. `+%`, `-%` and `*%` are the
wrapping operators (the compiler's D-312) and not divisions; `/=` and `%=` are.

**Three departures from the plan's text, each measured before it was made:**

1. **The operand rule.** The plan's — *after optional whitespace and optional
   `(`, `[1-9][0-9]*(i|u)(8|16|32|64|128)\b`* — accepts `y / (400i64 + m)`,
   because the literal after the `(` matches and `\b` holds, and
   `y / 256i64 =>! uint8`, whose divisor is 0. The check takes a literal only
   when it stands alone: no `(`, and nothing after it that binds tighter than
   `/` (the compiler's `OP_REFERENCE.md` §0: a cast, a pipeline, a postfix).
   `y / (400i64)` is therefore refused too — the safe direction, and no such
   spelling is in the tree.
2. **The third control.** The plan's, `y +% 1i64` beside a real `/ 4i64`,
   cannot tell a check that reads `+%` correctly from one that reads it as a
   remainder: the second would be dividing by the nonzero literal `1i64` and
   stay silent too. Measured on the fixture: a naive reader is silent on
   `y +% 1i64` and fires on `y +% m`. The control's operand is `m`, and its
   plant is the same text without the `+`.
3. **A fourth row.** The tighter-binding rule is a branch, and a branch never
   seen red is not commissioned (TM-126): `y / 256i64 =>! uint8` against
   `y / 256i64`. The self-check reads **20** planted violations and 20 controls
   — 16 before, and 19 had the plan's three been kept. Every one of the eight
   fixtures carries a `use` path and a comment holding a `/` and a `%`, so each
   silent control is also the proof that the check reads neither; measured
   with the blanking disabled, the same control fires twice on the string and
   five times on the comment.

*Its limits, stated in its docstring rather than implied:* block comments,
character literals, raw strings and templates are not modelled, and `src/cal/`
holds none. In the first two a `/` or `%` reads as a division and fails loud;
a raw string ending in a backslash would be mis-blanked, the one shape that
could hide code.

*Alternative declined:* extend C-11's list — the next function falsifies it
again, and the check is the list that cannot go stale.

### TM-164 — 0.1.1's contracts are comments, per Q-6's recommended answer A′, and nothing arms
> **SUPERSEDED IN PART by TM-244 (2026-10-02, cycle 0.2.4b).** Its *"`answer`
> for `result` (TM-130)"* in contract text: TM-130's `answer` is a word for a
> local, and a live `ensures` takes `result` — `answer` is
> `NITPICK-RESOLVE-002` there, measured at `5fbaf4a` (the cycle audit's C5).
> Its two comments read `result` now, and `days_to_date`'s `prove` is the
> `ensures` it states. The rest stands as decided.

**2026-09-25, cycle 0.1.1 (PD-15).** `meta/OPEN_QUESTIONS.md` Q-6 is still the
author's; the orchestrator's dispatch said to work `0.1.1.md` as written, which
is for the recommendation, A′. So the obligations are comments in the syntax
they would take, `answer` for `result` (TM-130):

```
date_to_days:   // `ensures answer >= NTIME_DAY_MIN && answer <= NTIME_DAY_MAX`
days_to_date:   // `ensures answer.month >= 1 && answer.month <= 12`
                // `prove(date_to_days(answer) == n)`
```

and `VERIFICATION.md` §6's two rows for these functions say they were written
as comments at 0.1.1. **They are evidence of nothing** — a plain build checks
no comment (P-1's dated status).

*The arm cost, measured both ways* (a program importing the module and
declaring no `failsafe`, `NITPICK-REACH-003`'s own list): **as committed, `cal`
11 and the umbrella 13** — unchanged; **with `date_to_days` carrying the live
`ensures` of `0.1.1.md` §6 (a scratch copy), `cal` 12 and the umbrella 14**, the
one extra identity `EnsuresViolated`, exactly as planned. If the author answers
A, that is the switch, and its arm's code in this ecosystem is **117** — the
orchestrator's cross-stream table, 2026-09-25 — not the 110 the plan proposed,
which is an ordinary failure exit in `nitpick-regex`'s `vec_unit.npk`. Taking
it is a new decision, not an edit to this one.

*Alternative declined:* live contracts now, ahead of the author's answer — a
budget cost every consumer would pay, taken by default.

---

# Cycle 0.1.2 — the sweep, ratified 2026-09-25

Four decisions, drafted at planning (`meta/roadmap/0.1/0.1.2.md` §12, PD-16 …
PD-19, in that order) and recorded here by the worker in the commit that makes
the change each describes. Every measurement is at compiler `c3bdae2` and is
recorded with its command in `0.1.2.md`'s execution record; the ones taken at
planning were re-run at execution and matched.

### TM-165 — the weekday cycle, C-17's second rider, is asserted from cycle 0.1.3, where `weekday()` is written; 0.1.2 asserts the `+ 1` chain it rests on

**2026-09-25, cycle 0.1.2 (PD-16).** C-17's second rider — *"the weekday
advances by exactly one, modulo seven, per day"* — is a property of a weekday
FUNCTION, and `src/cal/` has none until cycle 0.1.3: `weekday_number` maps a
`Weekday` to a number, and the weekday OF A DATE is the first item of the cycle
README's 0.1.3 checklist. The original plan put the rider one subcycle before
its subject.

**What 0.1.2 can assert about it, it does.** C-13 derives the weekday from the
day number, and a weekday so derived advances by one per day exactly when
consecutive dates have consecutive day numbers — which is
`tests/unit/sweep/every_civil_date.npk`'s `+ 1` chain, asserted at every one of
the range's 7 304 483 steps, every century and every 400-year boundary among
them (TM-167). The rider joins that walk at 0.1.3, compared against a count
begun at −9999-01-01's **Monday** — re-derived at execution without Hinnant:
Python's `date(1, 1, 1)` and `date(401, 1, 1)` are Mondays, reached from
−9999-01-01 by 25 and 26 whole 400-year cycles, and 146 097 days is exactly
20 871 weeks.

*Cost:* the cycle's gate completes at 0.1.3, not 0.1.2 — `CALENDAR.md` C-16 and
two of C-17's three riders here, the third with the function it asserts.

*Declined:* `weekday()` pulled into 0.1.2 — it would design one derived field
apart from the three it is designed with (C-13, C-14, C-15), and take a public
name (TM-013) a subcycle early; a weekday computed in the test from the day
number — implied by the chain everywhere, so one method and not two, and a
check of test code rather than library code; the rider dropped — C-17 names
it.

### TM-166 — three `sweep` members, one domain each, under a `[[test]] sweep` entry; `for` loops; the print helper inline in each

**2026-09-25, cycle 0.1.2 (PD-17).** `nitpick.toml` gains `[[test]] sweep`,
stage `sweep`, over `tests/unit/sweep/`, after the `unit` entry, and the
directory holds three members, each declaring its own domain in
`// sweep-count:` and printing its own `swept <N>` (TM-122):

| Member | Domain | Asserts |
|---|---|---|
| `every_day_number.npk` | 7 304 484 day numbers | each to its date and back — `CALENDAR.md` C-16's first half |
| `every_civil_date.npk` | 7 304 484 dates, generated by the leap rule and the month table | each to its day number and back — C-16's second half — and each number the previous one's plus one (C-17's first rider, TM-167) |
| `every_month_length.npk` | 239 988 months | `days_in_month` against the distance between consecutive month-firsts — C-17's third rider (TM-167) |

**Each loop is a `for` over a range**: `..` is inclusive at both ends, and a
`for` is bounded by construction and states no measure (the compiler's
CONTROL_REFERENCE §2). So each member owes exactly the eleven identities any
program importing `cal` owes — measured at execution, `NITPICK-REACH-003` on a
copy of each with no `failsafe` lists `cal.ETimeValue` and the ten of
`SAFETY.md` S-4's `cal` row: no `DecreasesViolated`, no `BadStep`. **The print
helper is ten lines, one copy per file** — `int_to_string`, `string_concat`,
`to_cstring`, and `sys` for `write` — and the harness reads what each copy
prints on every run.

*Declined:* one member printing a combined count — V-16 is one `swept` line per
member and a count names a domain, and a combined 14 848 956 could not say
which walk fell short; the month-length rider folded into the civil walk — the
chain fires first on every mutant that breaks a month, so the folded rider
could never be seen to fail; a shared support module for the helper — an
`EXPECT_EXEMPT` entry and a new bucket for ten lines whose every copy the
harness checks on every run; `while` loops — a measure each and
`DecreasesViolated` in every sweep's bill, for nothing a `for` over a range
does not give.

### TM-167 — C-17's riders are stated in the form a wrong implementation fails

**2026-09-25, cycle 0.1.2 (PD-18). Amends `CALENDAR.md` C-17**, whose three
items as first written are quoted verbatim in the dated note beside the new
text. Each of the three, as first written, is passed by a mutant — measured —
so each is restated in the form that mutant fails:

1. **Monotonicity: each date's day number is the previous one's plus one.**
   *"Strictly increasing"* passes a leap rule missing its 400-year day. On that
   mutant (M2 of `0.1.2.md` §5) the civil walk with a `>` chain exits 0 having
   printed `swept 7304435` — the 49 February 29ths of the multiples of 400 from
   −9600 to 9600 were never visited, every date that was still round-trips, and
   the last number is still `NTIME_DAY_MAX` — so only the harness's count would
   have caught it. The `+ 1` chain exits 13.
2. **The weekday cycle: each day's weekday equals a count begun at
   −9999-01-01's Monday and advanced by one per day**, so it is in Monday …
   Sunday on every day of the range — asserted from 0.1.3 (TM-165).
   *"Advances by one, mod seven"* passes a weekday computed as `(n + 3) % 7`
   with the language's truncating `%` and no correction (probe07): re-derived
   at execution in Python over the whole range, that weekday passes the
   advance check on all 7 304 483 steps and fails the count on the range's
   second day; it is wrong on six days in seven before 1969-12-29.
3. **Month lengths: `days_in_month` equals the distance from this month's first
   day to the next month's** (the last month's to `NTIME_DAY_MAX + 1`).
   *"Last less first plus one"* builds the month's last day with the length
   under test and counts to it, and `date_to_days` is total (C-12, TM-162), so a
   February 29th that should not exist gets the next day's number. That
   formulation exits 0 with `swept 239988` on the century-rule, 400-year-rule
   and April-31 mutants (M1, M2, M8); the chosen one exits 12 on all three.

*Declined:* keeping C-17's wording and strengthening only the tests — a rule
weaker than its checks lets the next test be written to the rule; a new rule
beside C-17 — C-17 is where a reader looks.

### TM-168 — a `sweep` member's declared domain is a measured denominator, `domain_<stem>`, and every live statement of it is tagged

**2026-09-25, cycle 0.1.2 (PD-19). Extends `TESTING.md` V-1h.** `harness/checks.py`'s
`denominators()` reads each member of `tests/unit/sweep/` through
`stages.read` — the parser the suite dispatches on — and measures its
`// sweep-count:` as `domain_<stem>`: at this commit `domain_every_day_number`
and `domain_every_civil_date` 7 304 484, `domain_every_month_length` 239 988.
Eleven tags carry them: eight at the live statements of a domain
(`CALENDAR.md` §2's total and C-16's count, `TESTING.md` V-2's two sizes,
`TIME_MODEL.md`'s range row, `src/cal/README.md`, `harness/stages.py`'s
`sweep()` docstring and `src/core/limits.npk`'s header relation) and three
beside the members in `nitpick.toml`'s sweep block. So the specification's
number and the test's are one list, diffed on every run, where TM-161's were
two; and since the `sweep` stage holds each program's printed count to its
header (TM-122), a green run closes the chain *specification = header = what
the program visited* — the civil walk's count being itself a recomputation of
the range's size from the leap rule and the month table.

**Commissioned before it was trusted** (TM-126): `harness/selfcheck.py`'s
`PLANTED` gained a row — a member declaring 10 beside a tag saying 11 —
seen RED before the measurement existed (2 problems: the needle missing, and
the clean control firing) and silent after (0). The self-check reads **21**
planted violations and 21 controls.

*Declined:* a one-time diff at execution only — that is what `limits.npk`'s
three hand-checked relations were, and they held a wrong first day for three
weeks; the harness recomputing the calendar's size in Python on every run — a
third implementation of C-3 inside the harness and a map from file names to
domains, when the civil walk's own count already recomputes the day total from
the leap rule on every run; tagging roadmap files — they are archived at the
cycle's close, and a tag in `done/` would pin history to the present. The
three-method recomputation of `0.1.2.md` §2 is run at execution and recorded;
the tags carry it forward.

---

# Cycle 0.1.3 — the derived fields, ratified 2026-09-25

Eight decisions, drafted at planning (`meta/roadmap/0.1/0.1.3.md` §14, PD-20 …
PD-27, in that order) and recorded here by the worker in the commit that makes
the change each describes. Every measurement is at compiler `c3bdae2` and is
recorded with its command in `0.1.3.md`'s execution record; the ones taken at
planning were re-run at execution and matched.

### TM-169 — `cal` gains seven public names: `weekday`, `day_of_year`, `ordinal_to_date`, `iso_week_year`, `iso_week_number`, `iso_weekday` and `iso_week_to_date`

**2026-09-25, cycle 0.1.3 (PD-20).** Five are `CALENDAR.md` C-13 … C-15's own
names, computed from the day number and never stored, `never fails` and total.
The two constructors exist because `TESTING.md` V-4 requires the reverse of
every representation the library produces, and cycle 0.4's
`parse_iso_week_date` and `parse_iso_ordinal_date` (`FORMAT_MODEL.md` §2) will
call them. They are validating constructors in `days_to_date`'s shape: `int64`
arguments, each checked against its bound before any arithmetic on it (S-12),
and built through `days_to_date` and so through `civil_date`, which stays the
only builder of a `CivilDate` in `src/` (C-8). The umbrella re-exports all
seven, one line each (B-16), so it re-exports 57 names where it re-exported 50.

**The arm bill does not move**, measured at execution rather than argued:
`NITPICK-REACH-003`'s own list names the same eleven identities for a consumer
of `src/cal/cal.npk` and for each of the six new or changed tests, and
`check_failsafe_arms` reads `cal` 11 and the umbrella 13, as before. None of the
seven loops, and the one new trap site, `#unreachable()` (TM-171), arms
`Unreachable`, which is in the floor.

*Declined:* an `IsoWeekDate` struct returned by one function — a fourth public
type, and a literal a consumer could write unchecked unless it were sealed, for
a triple C-14 already names as three functions; `iso_week_to_date` taking a
`Weekday` — then the parser at 0.4 turns a digit into a `Weekday` itself, the
manufactured-tag problem of TM-171 moved into a second module, where an `int64`
and a range check keep it in one; the names `ordinal_date` and `iso_week_date`
— either reads as the field rather than the constructor, and the second sits
beside `FORMAT_MODEL.md`'s `to_iso_week_date`, which means the opposite
direction; `civil_date_from_ordinal` and `civil_date_from_iso_week` — correct,
and long, where `days_to_date` already set the module's pattern; no
constructors at all — V-4 and C-15 require the round trip, and a round trip
with no reverse is not one.

### TM-170 — Hinnant's `days_from_civil(y, m, d)` is a private function of `cal`, and `date_to_days` is its one-line widening from the sealed fields

**2026-09-25, cycle 0.1.3 (PD-21).** The derived fields need the day number of
dates they do not hold — 1 January of a date's year, 4 January of its
week-year — and building one with `civil_date` would put a `Result` inside
functions that cannot fail. So the nine lines of `date_to_days`' body move,
unchanged but for `y` now being the parameter Hinnant's page decrements, into a
private `days_from_civil` over three `int64`s — his own signature — and
`date_to_days` becomes one line that widens the three sealed fields and calls
it. The module holds one copy of the formula. C-12's bounds hold of every call:
each caller passes a month and a day of 1 … 12 and 1 … 31 or a sealed field's,
and a year within one of an `int32`.

*Measured at execution*: every test that feeds on `date_to_days` — both day
walks, `day_number_vectors`, `range_constants`, the three new unit tests and
the two new sweeps — runs against the moved body in `0.1.3.md` §7's control row
and exits 0, every sweep at its full count; and row D16, the one line with
month and day swapped, fails every column that computes a day number, so the
line is load-bearing and tested. `CALENDAR.md` C-10 says where the formula
went. Two comments that said `date_to_days` carries the negative-year
correction — `is_leap_year`'s header and `tests/unit/leap_rule.npk`'s — were
made stale by the move and are corrected, dated, in the same commit.

*Declined:* a second copy of the formula specialised to 1 January — two
statements of it, which is how two functions come to disagree;
`civil_date(y, 1, 1)` with its error handled — a `Result` in a total function,
and a branch no valid input takes; a cumulative table of month offsets for
`day_of_year` — a second statement of the month lengths beside
`MONTH_LENGTH`.

### TM-171 — one weekday computation: a private `weekday_index` applies C-13's correction and then checks `0 ≤ index ≤ 6` with `#unreachable()`; `weekday` manufactures the tag from it with `=>!`; `SAFETY.md` gains S-15c
> **Read with TM-265 (2026-10-22, cycle 0.4.0a) — the table, weighed again
> and declined again.** The `fixed Weekday[7]` table this decision declined as
> not spellable is spellable since compiler `2e1cb4a`: a payload-less variant
> is a constant there, as an array's member too (the compiler's D-356, landing
> 123), and `weekday` read from such a table compiles and passes every test
> that reads a weekday, measured. It stays declined, on this decision's other
> grounds, which hold at the new pin. `weekday_index`'s belt runs first on
> every path, so the table's bounds check would guard an index the belt has
> already held to 0 … 6: with the correction deleted, both spellings stop at
> the belt, `Unreachable`, measured. And the enum stays the one statement of
> C-7's order (`CALENDAR.md` C-13), where the table would be a second, held by
> tests alone. Only with the correction and the belt both deleted do the two
> differ — the weekday sweep stops at the table's index, `OutOfBounds`, where
> the `=>!` hands on a forged tag that its rider reads as a wrong weekday —
> and both are red. Declined with it: the table beside the `=>!` as a second
> guard, two statements of the order for a check the belt already makes. The
> text below is left exactly as written.

**2026-09-25, cycle 0.1.3 (PD-22).** The index has to become a `Weekday`. The
checked cast is refused — `k => Wd` is `NITPICK-TYPE-009`, whose own text reads
*"this manufactures a tag, and nothing checks that the number names a variant
… Write `=>!` to accept that"* (measured at execution) — and `intN =>! Enum`
is permitted and unchecked: the compiler's D-140, *"a forged tag makes every
arm of a proven `pick` miss and the statement fall through"*. It is the exact
inverse of `weekday_number`'s `w =>! int32`, so the enum stays the one
statement of C-7's order. **Measured at execution**, `0.1.3.md` §2.3's
`forge.npk`: in range the manufactured tag is the variant; a tag of −6 reads
back as −5 through a `weekday_number`-shaped function, and an exhaustive
seven-arm `pick` over it matches none of the arms and falls through — exit 0,
at -O0 and under `opt -O2`. *(The compiler's `TYPE_REFERENCE` §9.3 still says
"`intN => enum` is impossible in both spellings (D-140)" at `c3bdae2` — the
first draft D-140 records being overruled. The diagnostic and `forge.npk` are
the pin's behaviour, and this decision rests on them.)*

So the index is range-checked on the same path, and the check's failure is
`#unreachable()` (the compiler's `CONTROL_REFERENCE` §1.2.2): the modulus is
taken in exactly one place, `weekday_index`, which `weekday`, `iso_weekday`
and week 1's Monday (TM-172) all call. The correction leaves every index in
0 … 6, so the check is dead code on every input. **What it buys is the
correction's absence turned from a silent wrong answer into a controlled
stop**, measured at execution on `0.1.3.md` §7's matrix: with the correction
deleted and the check kept (row D1), every test that computes a pre-1970
weekday stops at exit 95, `Unreachable`, while the ordinal member and the
ordinal refusal file, which compute none, stay green; with both deleted (row
D2) the forged tags reach the tests, and the weekday rider exits 17 on the
range's second day.

**`SAFETY.md` S-15c** states the rule: a narrowing of a value the library
itself computed is checked like any other (S-15b), and since there is no
caller to answer — and a `never fails` function has no error to return — its
failure is `#unreachable()`, a controlled stop through the floor's
`Unreachable` and no new arm, rather than an `ETimeValue`. Manufacturing an
enum tag counts as a narrowing.

*Declined:* `=>!` alone — measured to forge; a `fixed Weekday[7]` table, whose
out-of-range index would trap `OutOfBounds` — not spellable, refused
`NITPICK-TYPE-035` at `c3bdae2` (`table.npk`, measured at execution: an enum
variant is not a compile-time constant for a module-level initialiser); a
seven-arm `pick` on the index — C-7's order stated a second time, and a
catch-all that makes a bad index a VALID wrong weekday; a live `ensures` in
place of the belt — the same stop through a paid arm, `EnsuresViolated`, in
every consumer, which Q-6's answer, A′ (the author's, 2026-09-25), admits only
where a numbered decision accepts that arm, and this one would buy nothing the
free belt does not (`0.1.3.md` §11); a separate modulus in each function that
needs one — three corrections, three places to forget one.

### TM-172 — week 1 of a week-year begins on the Monday on or before 4 January, computed by one private function, `iso_week_one`, from which every ISO field is read in both directions; a week-year's length is the distance between two consecutive week-1 Mondays; week 53 of a 52-week year is refused

**2026-09-25, cycle 0.1.3 (PD-23).** ISO 8601-1:2019's clause 3.1.1.23 defines
week 1 as the week including the first Thursday of the year, per
`meta/research/iso-8601-week-date.md`, as of 2026-09-25. The first Thursday is
one of 1 … 7 January, and the Monday-to-Sunday week around it holds 4 January
exactly then, so week 1's Monday is the Monday on or before 4 January:
`days_from_civil(iy, 1, 4)` less 4 January's weekday index. That form is
derived, not quoted, and `CALENDAR.md` C-14 says so.

`iso_week_year` is `y − 1` before `y`'s week-1 Monday, `y + 1` from `y + 1`'s,
and `y` otherwise; `iso_week_number` is whole weeks since the week-year's
week-1 Monday, plus one; a week-year's week count is the distance between two
consecutive week-1 Mondays, over seven — 52 or 53, never tabulated; and
`iso_week_to_date` adds `(w − 1) × 7 + (wd − 1)` to the week-year's week-1
Monday. So forwards and back cannot disagree about where a week-year begins —
**which is exactly why their round trip proves nothing on its own** (TM-174):
with week 1 taken as the week holding 5 January (row D8), both directions move
together.

**The range's two ends, re-derived at execution by three methods that share no
code with `src/cal/`** (`0.1.3.md` §3): −9999-01-01 is a Monday and begins week
1 of −9999, so nothing in the range falls in week-year −10000; 9999-12-31 is a
Friday in week 52 of 9999, whose Saturday and Sunday are 10000-01-01 and -02,
so `iso_week_to_date(9999, 52, 6)` and `(9999, 52, 7)` are refused by
`days_to_date`'s range check, relayed. Week 53 of a 52-week year is refused,
not read as week 1 of the next: one date, one spelling.

*Declined:* the Thursday form in code beside a 4-January form elsewhere — two
statements of one rule, the shape TM-170 removes; a closed-form week count (the
`p(y)` formula) — a third statement of the leap rule; accepting week 53 of a
short year as week 1 of the next — two spellings of one date; tabulating
anything — C-14 says computed.

### TM-173 — `ValueFault` gains `DayOfYear`, `WeekRange`, `WeekOfYear` and `WeekdayRange`, appended

**2026-09-25, cycle 0.1.3 (PD-24).** C-5b's rule is one variant per refusal
row, and the two constructors bring four: a day of the year past the year's
last (`DayOfYear`, beside `DayOfMonth`), a week below 1 (`WeekRange`), a week
past the week-year's last (`WeekOfYear`), and an ISO weekday outside 1 … 7
(`WeekdayRange`). They follow `DayRange` and `DayOfMonth`'s split — a fixed
bound and one the year decides are two variants — and are carried beside each
`fail` as a comment, like the existing ten, since how a refusal hands its fault
back is still `OPEN_QUESTIONS.md` O-X8. `SAFETY.md` S-3's block carries the
fourteen.

**It moves one count, found at execution by a sweep for the enum's size**:
`CALENDAR.md` C-5b's recommendation and O-X8 both said the companion classifier
would need an *eleventh*, "no fault", variant, and O-X8 called the enum *ten
variants*. Both were true until this decision; with fourteen, the "no fault"
variant would be the fifteenth. C-5b and O-X8 are corrected in the same
commit, each with a dated note, and the recommendation itself does not move.

*Declined:* reusing `DayRange` and `DayOfMonth` — a day-of-month fault reported
for a week; leaving the enum for O-X8 to settle — the rule is recorded now and
binds the commit that adds the rows; inserting rather than appending — every
existing variant's tag would move.

### TM-174 — the weekday rider is a count on the civil walk; C-14 and C-15 each get a `sweep` member that compares the forward functions with a walk of the rule, hands the REVERSE the walk's value, and asks it to refuse one past each bound; `TESTING.md` gains V-4b

**2026-09-25, cycle 0.1.3 (PD-25).** C-17's second rider joins
`tests/unit/sweep/every_civil_date.npk`'s walk (TM-165) as a count that is 0 on
−9999-01-01, a Monday, advances by one per date and goes back to 0 after 6 by
comparison rather than by `%`; each date's `weekday_number(weekday(d))` must be
the count plus one. `every_ordinal_date.npk` compares `day_of_year` with a
count of the year's dates, hands `ordinal_to_date` the count, and asks it to
refuse the day after each of the 19 999 years' last; `every_iso_week_date.npk`
carries a week date of its own, advanced by ISO 8601's rule read from each
Monday's month and day, compares the three ISO fields with it, hands
`iso_week_to_date` the walk's three, and asks it to refuse the week after each
of the 19 999 week-years' last. Each new member declares the day range,
7 304 484, as its `sweep-count`, and each declared domain is a tagged
denominator (TM-168).

**Measured at execution** (`0.1.3.md` §7, both tables 0 differences from the
plan): *"advances by one, mod seven"* exits 0 with the full count on a weekday
missing its `%` correction (row D2) and on one a day late everywhere (D3),
where the count exits 17 on both; the round trip
`iso_week_to_date(iso_week_year(d), iso_week_number(d), iso_weekday(d)) == d`
exits 0 with the full count with week 1 taken as the week holding 5 January
(D8) and with week 53 accepted in every year (D9), where the member exits 16 on
both; and `ordinal_to_date(y, day_of_year(d)) == d` exits 0 with the full count
with day 366 accepted in every year (D5), where the member exits 15. **V-4b is
the general rule**: when a function is total, a check that builds its input
from the value under test is fooled — the rule TM-167 applied to three riders,
stated for every round trip, cycle 0.2's and 0.4's included.

*Declined:* the round trips as first worded (the cycle README's *"the ISO week
round trip"*) — fooled, measured; folding the ordinal and ISO checks into
`every_civil_date.npk`, as V-2's old row *"the same sweep"* suggested — the
gate's file would carry two cycles' claims, a failure in either would read as
the gate's, and each check's cost is visible only on its own line; one member
for both — one `swept` line for two claims (TM-166's reason); the weekday rider
in a member of its own — TM-165 settled where it goes.

### TM-175 — C-14's boundary cases are indexed by the shape of the year that ENDS: for each of the fourteen shapes, that year's 1 January, its 31 December and the next 1 January; `tests/unit/derived_field_vectors.npk` carries 41 dates so chosen, derived three ways

**2026-09-25, cycle 0.1.3 (PD-26). Amends `CALENDAR.md` C-14**, whose boundary
sentence as first written is quoted in the dated note beside the new text.
C-14 indexed its fourteen cases by the shape of the year that BEGINS — 1
January on each weekday, leap or common — **but the ISO week 1 January falls in
is decided by the year that ENDS.** Measured at execution with Python 3.12.3's
`isocalendar()` over every year from 2 to 9998 (`0.1.3.md` §1.3's `shapes.py`):
a common year beginning on a Saturday opens in week 52 of the year before when
that year was common (2011 → 2010-W52-6) and in week 53 when it was leap (2005
→ 2004-W53-6), so fourteen cases chosen as C-14 worded them fix thirteen
answers and leave the fourteenth to whichever year was picked. Indexed by the
shape of the year before, no 1 January is ambiguous, and no 31 December is
ambiguous by its own year's shape.

So the vectors take fourteen years, one of each shape — −9999, −101, −4, −1,
0, 1901, 1969, 1970, 2004, 2008, 2011, 2012, 2016 and 2020 — and for each its
1 January, its 31 December and the next 1 January; merged where two coincide,
39 dates, plus the range's last day and 2018-12-31, ISO 8601-1:2019/Amd
1:2022's own example, the Monday of 2019's week 1: **41**. Every row was
generated and never typed, and re-derived at execution three ways that share
no code with `src/cal/` or with each other — Python's `datetime` after a
NON-ZERO shift of whole 400-year cycles, Zeller's congruence with ISO 8601's
Thursday rule, and a count of days from −9999-01-01 with the 4-January rule —
which agree on all 41, and the file states exactly them. The control, 2005-01-01
stated as week 52 of 2004, is red on its one row.

*Declined:* C-14's fourteen as worded — one answer left to the choice of year;
a fifteenth case bolted on — right for the Saturday and silent about why, where
the ending-shape index says it; every year's boundary in the unit test — that
is the ISO member's job, over all 19 999 (TM-174).

### TM-176 — `BUILD.md` B-15 is restated to what the specifications do: a public name is the one its specification gives it, a family of functions over one type shares the type's prefix, and `host_` is the one module prefix; the promised `check_public_prefix` is withdrawn

**2026-09-25, cycle 0.1.3 (PD-27). Amends `BUILD.md` B-15** (its old text quoted
in the dated note beside the new) and `CONTRIBUTING.md`'s *Style* paragraph,
which restated it. B-15 required `cal_`, `span_`, `fmt_` and the rest on every
public name; `cal` had shipped eight unprefixed public functions since 0.1.0,
named as `CALENDAR.md` names them, and three of the six model documents name
their functions for what they compute rather than for their module. The
promised check was never scheduled, and would have failed on its first run
against the specifications it was meant to hold the code to. This subcycle
adds seven names, so B-15 could not stand as it was: a rule a commit records
binds the text the same commit writes.

**Unprefixed names cost a consumer nothing**, measured at execution: a consumer
that imports `weekday` and `day_of_year` from `src/cal/cal.npk` and declares
`int64` locals of the same two names compiles (`npkc` exit 0, `.ll` written),
links and runs at exit 0 — the locals shadow the imported functions.

*Declined:* naming only the seven new functions `cal_*` — one module with two
conventions; renaming all fifteen `cal_*` — a MAJOR-grade change to the whole
surface and to `CALENDAR.md`'s names, for a rule nothing else follows (the
author may still choose it, and it is mechanical: the fifteen `pub func` names,
their `pub use` lines, their callers in `tests/`, and every specification that
names them); writing the check as B-15 stood — red on arrival; a check that
the umbrella's names are the specifications' names — the stronger instrument,
not needed to take this decision, and left to the cycle that wants it.

---

# Cycle 0.1.3b — `check_no_owning_fields`' premise, ratified 2026-09-25

Two decisions, drafted at planning (`meta/roadmap/0.1/0.1.3b.md` §10, PD-28
and PD-29, in that order) and recorded here by the worker in the commit that
makes the change each describes. Every verdict below was taken by the plan's
`transcript.py` at the pins it names, re-run at execution and equal to the
planning run line for line, and is recorded with its command in `0.1.3b.md`'s
execution record.

### TM-177 — `check_no_owning_fields` keeps its rule on a reason that holds: no `fixed` table holds an owning value, as its element or as a field of its element at any depth, because a copy out is refused and a move out compiles and faults; `SAFETY.md` gains S-19b, and the check reads an element's own type, a field's type rather than its name, and nested structs
> **SUPERSEDED IN PART by TM-189 (2026-09-26).** Its last reason, not its
> rule: a move out of `fixed` storage no longer "compiles and faults" — at
> compiler `c970483` it is refused where it is written, `NITPICK-TYPE-084`
> (the compiler's DEF-99; O-N20, landed). A copy out is still refused,
> `NITPICK-TYPE-046`, so a table whose rows own can still be read neither by
> value nor by move, and the rule and the check stand. The text below is left
> exactly as written.

**2026-09-25, cycle 0.1.3b (PD-28). Amends `SAFETY.md` §1's `TYPE-046` row,
adds S-19b, and restates `TESTING.md` §2's row and `CLAUDE.md`'s line**, each
with its old words quoted beside the new. The check rested on its own comment's
premise, *"an owning field is one the language will not let a table hold"* —
the workbench `PLAYBOOK.md` §2 row found false on 2026-09-25. **Measured here
at every pin this repository has kept, `0dfddac` to `c3bdae2`, on both legs**
(`tests/probe/defect/fixed_move_out/TRANSCRIPT.txt`): a `fixed` table holds a
`string` as its element and a struct holding one, and every read that does not
move them runs (`probe17`); a row or an element copied out by value — the read
S-17's accessor pair does — is refused `NITPICK-TYPE-046` (`probe17b`,
`probe17c`); and a move out, explicit or by a plain `pass`, compiles and faults
— `run:107` at -O0 and `run:95` under `opt -O2` at `c3bdae2` for an element,
`run:95` on both legs for a scalar — while the same reads by `.clone()` exit 0
at every pin. So the premise's first clause was false for as long as this
repository has had a pin, and its last — *"read-only data that nothing may move
out of"* — was the compiler's defect stated as the language's rule: O-N20, the
compiler's DEF-99, whose refusal, `NITPICK-TYPE-084`, is its 1.6.0 step 3f and
was at no pin of ours when this was recorded.

**The rule survives on the reason that holds**: a table whose rows own can be
read neither by value nor by move, so the zone tables hold offsets into a name
pool (`ZONE_MODEL.md` Z-7), as they were designed to. **And the check now sees
what the rule says.** Three blind spots, found by re-reading the check against
those facts rather than by any failure, each planted in `selfcheck.py` and seen
red against the check as it stood before it changed: an owning ELEMENT
(`fixed string[2]`) was never looked at, because only struct fields were read —
0 problems on the plant; an owner two structs down (`Row` holds `Name`, `Name`
holds a `string`) was not either; and owners were matched by substring, so a
field NAMED `int64:string_off` read as one — the old check fired on the nested
plant and on its control alike, for that field. After the change every
`check_no_owning_fields` row is red on its plant, naming the reason, and silent
on its control; the self-check plants 23 violations beside 23 controls; and the
tree reads `1 table(s) over 10 file(s) in src/, against 5 struct(s)` — the one
table `MONTH_LENGTH`, an `int64[12]`.

*Declined:* dropping the rule, since the language allows the table — every
read S-17 prescribes is then refused, and the only read left that compiles is a
move that faults; relying on `.clone()` at every read — a house rule standing
where the language's refusal already stands; widening the check to `fixed`
scalars — Z-4's version string is the only one planned, and TM-178 holds it;
keeping the substring match — it reports a field named `string_off` as an
owner, measured on the plant's control.

### TM-178 — `ZONE_MODEL.md` Z-4's `pub fixed string:TZDB_VERSION` and Z-6's `ntime_tzdb_version()` are held until the compiler refuses a move out of `fixed` storage; `OPEN_QUESTIONS.md` O-X10 records it, and cycle 0.5 settles it
> **SUPERSEDED IN PART by TM-191 (2026-09-26).** Its hold ended on its own
> terms — at compiler `c970483` the compiler refuses a move out of `fixed`
> storage and a plain `pass` of it, across an import too — and O-X10 is
> settled then, not at cycle 0.5's planning: Z-4 stands as written, and Z-6
> reads the binding by `.clone()`. The text below is left exactly as written.

**2026-09-25, cycle 0.1.3b (PD-29). Adds a dated note to `ZONE_MODEL.md` Z-6
and opens O-X10.** Z-6's obvious body, `pass TZDB_VERSION`, is the
reproduction's case 2 on a scalar, and Z-4's `pub` binding hands every consumer
case 3's `move`: both compile at `c3bdae2` and stop the program when the moved
string drops — case 3 at `run:95` on both legs, and the scalar `pass`, in case
2's own shape, at `run:95` on both legs too, at every kept pin (measured at
execution; `0.1.3b.md`'s record). The author's standing call is that a compiler defect holds the work
that depends on it rather than being covered by a house rule, and the defect is
raised: O-N20, the compiler's DEF-99. Nothing before cycle 0.5 declares a
version string, so nothing waits on the hold.

*Declined:* Z-4 private and Z-6 returning `.clone()` — correct today, with this
library remembering never to `pass` it as the only guard, which is a house rule
in the defect's place; the version as bytes, built on request — removes the
owner, and is a representation chosen because of a defect; deciding now — cycle
0.5 is several cycles away and the fix may land first. *(Recorded after the
compiler seat confirmed DEF-99, which the plan could not know: as the seat
describes its fix, the move and the `pass` are refused where each is written,
so once a pin carries it the first declined option is the compiler's rule
rather than a house one. O-X10 says so, and cycle 0.5 reads it there.)*

---

# Cycle 0.1.4 — the civil cross-oracle, ratified 2026-09-25

Five decisions, drafted at planning (`meta/roadmap/0.1/0.1.4.md` §14, PD-30 …
PD-34, in that order) and recorded here by the worker in the commit that makes
the change each describes. Every measurement is at compiler `c3bdae2` and is
recorded with its command in `0.1.4.md`'s execution record; the ones taken at
planning were re-run at execution and matched — the mutation matrix's three
tables line for line, and the corpus's `sha256` byte for byte. PD-30 and PD-34
were put to the author at planning and accepted by default.

### TM-179 — the civil cross-oracle is exhaustive over Python's range: every date from 0001-01-01 to 9999-12-31, 3 652 059 of them, compared with Python's `datetime` through a digest per year; `CALENDAR.md` C-18 and `TESTING.md` V-6 are restated with their old text quoted

**2026-09-25, cycle 0.1.4 (PD-30). Restates `CALENDAR.md` C-18 and `TESTING.md`
V-6**, each with its old words quoted in a dated note. C-18 and V-6 said
*sampled*, *"a few hundred thousand"* rows — a cost guess written at cycle 0.0
before anything was measured. Measured at planning: 280 928 explicit rows is
33.7 MB of generated source that `npkc` compiles once in 44.1 s at a 717 MB
peak, and the harness compiles the corpus twice a run; the digest corpus is
1.0 MB — 1 001 690 bytes at execution — and one second. And a sample misses
what falls between its rows: 400 Gregorian years are exactly 20 871 weeks, so a
sample taken every seventh day meets the 24 February 29ths of years 400 … 9600
all or not at all — on Mondays, not at all, and it passes a leap rule that
drops them (re-measured at execution: the member folded on Mondays alone exits
0 with its full count, 521 723, on that mutant, where the member exits 15),
where a random 300 000 misses them with probability about 0.13, computed. So
the property is checked over its whole domain, as TM-026 asks wherever that is
possible, and stays a supplement rather than the gate for TM-026's own reason:
it trusts somebody else's library. **At execution the member agreed with Python
on every date, on both legs, the first time it ran** — `swept 3652059` — and no
library code changed.

*Declined:* C-18's sampled rows as written — weaker and dearer, both measured;
every day as an explicit row — about 440 MB of source and nine minutes of
`npkc`, extrapolated from three measured sizes; the comparison done by the
harness at run time, in Python — a new stage, `datetime` on every run and in
CI, and 3.65 million lines of the member's output per leg through a pipe; the
negative half checked against a proleptic extension of Python's calendar
written here — that is a second implementation of this library's calendar, not
an external oracle, and C-16 already checks the negative half against itself.

### TM-180 — the digest folds nine fields of each day — the year, month and day; the day number; the weekday; the ISO week date's three; the day of the year — in that order, by the FNV-1a step on whole 64-bit values, from 0 at each year's first day; a year that disagrees prints the member's nine fields for each of its days, and the generator's `--year` prints Python's in the same format

**2026-09-25, cycle 0.1.4 (PD-31).** The step is h ← (h XOR v) × 1099511628211
modulo 2⁶⁴. The multiplier is odd, so each step is a bijection of h for a fixed
v: one wrong value anywhere in a year always changes its digest. In the member
it is `(h ^ v) *% 1099511628211i64` — two operations that cannot trap and arm
nothing (the compiler's D-312). The printed rows turn an opaque digest into a
`diff` that names the day and the field, and tell a wrong corpus (no line
differs) from a wrong library — measured at execution and equal to the
planning run (`0.1.4.md` §7's second table): against `--year`, a weekday one
day late differs in fields 5 … 8 on all 365 days of year 1, a day of the year
counted from zero in field 9 alone, an ISO week number counted from zero in
field 7 alone, `date_to_days`' day-of-year rounding in fields 4 … 9 on the 62
days of July and December, and year 2000's digest corrupted in the corpus in
nothing.

*Declined:* a sum per field — linear, so equal and opposite errors cancel, two
days' weekdays swapped among them; a cryptographic hash — SHA-256 written in a
test program is a second implementation to trust, against an adversary nobody
posits; one digest for the whole range — a red run could not say which year; a
digest per month — 119 988 rows, twelve times the corpus, for a localisation
the printed rows already give; printing every day always — 3.65 million lines
per leg into the harness's captured output.

### TM-181 — the corpus is a generated Nitpick module of `fixed` data, `tests/fixtures/civil/civil_oracle.npk`, imported by a `sweep` member and named in `harness/run.py`'s `EXPECT_EXEMPT` at the verdict `none`; its row type is imported by name beside its table; `BUILD.md` §3's and `tests/README.md`'s `fixture` rows are corrected
> **SUPERSEDED IN PART by TM-192 (2026-09-26).** Its reason for importing the
> row type by name, not the import: at compiler `c970483` a `fixed` binding's
> type resolves in its declaring module (the compiler's DEF-105; O-N23,
> landed), so the table imported alone reads correctly and a same-named
> struct in the importer no longer changes its layout. The import stays, a
> belt. The text below is left exactly as written.

**2026-09-25, cycle 0.1.4 (PD-32).** A module is the compiled-in form TM-007
chose for the tzdb, and `probe04` has compiled a larger table than this on
every run since cycle 0.0. It owns nothing — four `int64` fields a row — and
costs the member no arm: measured at execution, the member owes `cal`'s
eleven, read from `NITPICK-REACH-003`'s own list. The `parse` stage roots it
once, and its `none` is re-derived on every run like every exemption's verdict
(TM-137) — `exemption verdicts: 7 of 7` at execution. The row type is imported
by name because of a compiler defect found at planning
(`meta/roadmap/0.1/0.1.4.md` §3, re-run at execution with the same seven
verdicts): a `fixed` binding's declared type resolves in the importer's scope,
so the table is refused `NITPICK-TYPE-001` without its type and would silently
take a same-named struct's layout — which, with the type imported by name, is
refused `NITPICK-RESOLVE-001` instead. `BUILD.md` §3's and `tests/README.md`'s
rows gave `tests/fixtures/` to the `fixture` stage, the compiler's word for a
PROGRAM built and handed to another by path, which this library does not use;
each is corrected with a dated note.

*Declined:* a text corpus read at run time — the verdict would depend on the
working directory and a file read, and the member would carry a hand-written
decimal parser, a second program to test; the `fixture` stage — the compiler's
word for a program built and handed to another by path; the `golden` stage —
the member printing 3.65 million lines against a golden file of about 146 MB;
the tables inside the member — the test's own logic would then be generated
text; a wildcard import — it refuses the collision too (`NITPICK-RESOLVE-008`),
but imports names the member does not use and hides which it does; parallel
`int64` arrays to keep a user type out of the import — a representation chosen
because of a defect, which TM-178 declined for the same reason.

### TM-182 — per year, the member checks the row's position, the year's length against `is_leap_year` and 1 January's day number against `civil_date` and `date_to_days`; per day, it folds the nine fields of the date `days_to_date` returns; it calls neither reverse constructor, and folds `date_to_days` of the date, never its own loop number

**2026-09-25, cycle 0.1.4 (PD-33).** The length check is what sees a validator
accepting too much at a century: measured at planning and again at execution,
without it the member exits 0 with its full count on a leap rule that makes
every century year leap (`M1`), because `days_to_date` never produces the
February 29th that rule admits — where the member exits 15. Every exit code
of the member is reached by a mutant — 10, 11, 12, 13, 14 and 15 — and the
print path's 21 on `/dev/full`; 20 and 22 are belts, as in every sweep member
since cycle 0.1.2.

*Declined:* handing each day's week date and ordinal date to
`iso_week_to_date` and `ordinal_to_date` — their agreement with Python follows
from the forward agreement here and from V-4b's members, which hand each
reverse the walk's values for every date, and it costs 3.4 s → 8.2 s at -O0,
measured at planning, which would bring the stage to about 27 s of its 30;
dropping the length check — fooled by `M1`, measured; folding the loop's own
day number — it is Python's, so that field would compare Python with Python;
checking the corpus's contiguity in the member — a gap or an overlap moves the
harness's count and the fold, and the corpus is checked where it is made, by
`0.1.4.md` §4's second derivation.

### TM-183 — the corpus is regenerated and compared byte for byte by the subcycle that changes its generator; `check_tables_regenerate` stays pending until cycle 0.5.3, its reason restated, and covers the corpus when it goes live; `tools/README.md` says what "checked by regeneration" means until then

**2026-09-25, cycle 0.1.4 (PD-34). Restates `TESTING.md` §2's and V-1a's rows
for `check_tables_regenerate`, the reason `harness/checks.py` prints for it,
and `tools/README.md`, and adds the corpus to cycle 0.5.3's item.** The
pending reason, *"what is missing is a generator and a committed table"*,
stops being true at this subcycle's commit, and a pending reason that is false
is V-1a's failure. The generator takes 10.7 s, measured twice at planning with
the outputs byte-identical, and 10.6 s at execution — a tenth of a full run —
for a file that moves only when its generator does; regenerated at execution
after the documents were written, its output was `cmp`-identical to the
committed corpus.

*Declined:* the check live now — 10.7 s every run, and every run and CI then
depending on the host's Python, with V-14's case 6 to be planted against the
first of two generators before the second exists; never — `tools/README.md`'s
rule, and a hand-edited corpus is exactly the edit a red cross-oracle invites;
a recorded `sha256` checked on every run — it sees an edit to the corpus and
not a generator changed without regenerating, and it is a second statement of
the file's identity to keep in step.

---

# Cycle 0.1.4b — the managed-memory gate, ratified 2026-09-26

Five decisions, drafted at planning (`meta/roadmap/0.1/0.1.4b.md` §14, PD-35 …
PD-39, in that order) and recorded here by the worker in the commit that makes
the change each describes. Every measurement is at compiler `c3bdae2`, taken
at planning and re-derived at execution by the plan's `baseline.py` and
`mut.py` — the facts of `0.1.4b.md` §11 and the matrix of §7, line for line.

### TM-184 — the harness reads the runtime's `NPK_HEAP_STATS` line through a per-file `// heap: FIELD OP N` marker; it sets the variable for a file that carries one and for no other, requires exactly one line on every run of both legs, and prints what it measured in the unit's verdict line; an `env:` marker may not set it

**2026-09-26, cycle 0.1.4b (PD-35). Adds `TESTING.md` §10's V-17 and two markers
to `BUILD.md` B-5.** D-151's exit-0 trap counts `wild` allocations and cannot
see a managed body (TM-106), so until this cycle the harness asserted no
managed memory at all: `meta/roadmap/0.1/0.1.0.md` §8 carried the gate from
cycle 0.0 on the reading that the instrument was not in the pin, and it was —
at `aaffb87` and at `c3bdae2`. Read from the compiler's `runtime/npkrt.ll` at
`c3bdae2` and measured there: with `NPK_HEAP_STATS` in its environment a
program prints one line on fd 2 as it exits, by a clean `exit` or through a
trap's `failsafe` — `heap: allocated=N peak_live=N count=N`, the bytes
requested, the high-water mark of bytes live and the number of allocations,
`wild` and managed alike, at the sizes asked for — and nothing when the
variable is absent. The numbers are the program's own: a program that
allocates nothing prints three zeros, and a 402-character-longer `argv[0]` or
a 20 000-byte variable moves none of them. **The variable is switched on by its
NAME**: `NPK_HEAP_STATS=0` and an empty value both print the line.

*Declined:* the compiler's `cost` stage and its TOML units — a stage and a
unit format for six files, splitting each from the stage its other
expectations live in and from its header, where B-5 puts every expectation;
and its ratio between two programs states neither a leaking twin's floor nor a
remedy's work floor (TM-185); the variable in `BASE_ENV` for every program
— every program's stderr gains a line nobody asserts, and every program's
environment a variable the two `environ()` probes read, a measurement taken
and thrown away; `// env: NPK_HEAP_STATS=1` as the switch beside a bound — two
markers that must agree, a bound without its switch failing for a reason the
header cannot show, and `=0` switching the report ON, so the spelling reads as
a switch it is not; the LAST `heap:` line, as the compiler's harness reads it
— a program printing a line of that shape would be read in the runtime's
place, and requiring exactly one costs nothing; exact equality — the file
becomes a test of the allocator's accounting, which `bytes_view_lifetime.npk`
already argues against for `!=` over `== 170`.

### TM-185 — six files carry bounds: each leaking twin's `peak_live` at least its leak's arithmetic; each remedy's `peak_live` under a ceiling and its `count` over the allocations its loop must make; the two `Bytes` tests' `peak_live` under a ceiling; every ceiling the geometric mean of the correct program's measured peak and a leak mutant's, rounded down to two significant figures
> **Read with TM-263 (2026-10-22, cycle 0.4.0a).** `bytes_view_lifetime`'s
> exit 26, the poison read this decision names as the file's other sight of a
> `bytes_reserve` that keeps its old bodies, left the file at the adoption of
> compiler `2e1cb4a`, where the read is refused. Its ceiling is now the only
> thing in it that sees that mutant, as in `bytes_growth`: measured, the mutant
> peaks at 214 there and exits 0 at both pins. The bound stands; the text below
> is left exactly as written.

**2026-09-26, cycle 0.1.4b (PD-36).** `0.1.0.md` §8 named four: the two twin pairs
and the two `Bytes` tests, six files. Measured at `c3bdae2`, identical on both
legs, and each the arithmetic of its source: `probe06b` 70 000 024 bytes at its
peak — two million 35-byte bodies and the 24-byte block — and `probe06c` 59,
one trip's block and body; `probe12` 70 000 059 and `probe12b` 94;
`bytes_growth` 2 048 636 and `bytes_view_lifetime` 160. The leak mutants
measured: each twin for its remedy; a `bytes_reserve` that keeps every old
body, 3 097 238 and 214. So the ceilings are 64 000, 81 000, 2 500 000 and 180,
and the floors 70 000 000 on both leaking twins. **The work floor is what
makes a remedy's ceiling a gate**: a remedy whose loop was emptied allocates
nothing and so retains nothing — `count=0 peak_live=0`, measured — and passes
a ceiling alone, TM-131's objection to a gate an empty program passes, met again
at the new instrument. **The `Bytes` ceilings are the only thing in their files
that sees a growth keeping its old bodies** where `bytes_growth` exits 0, and
`bytes_view_lifetime` sees it only through the allocator's poison (exit 26).

*Declined:* a ceiling alone on each remedy — fooled by the emptied remedy,
measured; twice the measured peak — it does not separate the `Bytes` tests
from their mutant, 4 097 272 above 3 097 238 and 320 above 214, measured
fooled; the tightest separating bound, the correct peak itself — one
allocation added anywhere, or any change to the accounting, reddens a file
whose subject is not the allocator; one number per pair, the leaking twin's
floor at the same geometric mean — a probe asserts its answer (P-6), and the
answer is every one of two million bodies live, where a floor of 64 000 would
pass a leak of two thousand; bounding only the twin pairs, as TM-131's gate did
— `bytes_growth` would then see nothing of its mutant; leaving
`bytes_view_lifetime` unbounded because its exit 26 already sees the mutant —
exit 26 reads the POISON (D-183), so a runtime that stopped poisoning freed
memory would turn a correct release into a red, and the bound reads the count;
`allocated` as the remedies' work floor — the same verdict on every row, but
it restates the prelude's string size where `count` states the loop's own
arithmetic, one allocation per trip.

### TM-186 — the `ulimit -v` pair is run by the harness as a belt: a `// cap: N KiB, exit C` marker on the two twin pairs, 64 MiB, 92 for the leaking halves and 0 for the remedies, on both legs; its control is the FLOOR PROGRAM built by the same toolchain, run under each cap first, superseding `/bin/true` as TM-131's control

**2026-09-26, cycle 0.1.4b (PD-37). Refines TM-131, whose conclusion stands and
whose control is replaced by measurement.** The pair has been this
repository's managed-memory gate since cycle 0.0.4, measured by hand and never
run by the harness. Measured at `c3bdae2`: under 64 MiB the leaking halves
take HeapOom (92) and the remedies exit 0, on both legs. **And `/bin/true` no
longer controls**: a program that allocates nothing takes HeapOom below about
10.5 MiB — the runtime's own floor, grown since `0dfddac` — while `/bin/true`
runs from 2.75 MiB; at 10 240 KiB and below, the remedies and that floor
program take 92. So between the two, a 92 is the runtime's and not a leak, and a belt
controlled by `/bin/true` would report a correct remedy as leaking (at 8 192
KiB, measured). The control is therefore the floor program, `harness/stages.py`'s
`CAP_CONTROL`, in `tests/probe/probe11d_floor_only.npk`'s shape.

*Declined:* leaving the cap manual — a belt nothing runs is a rule that asks a
reader to remember, and this one had asked since 0.0.4; retiring it — it is
the one instrument that does not read the runtime's accounting, and the
runtime's 10.5 MiB floor is exactly what the count cannot see; `/bin/true` as
the control — measured to call a correct remedy a leak at 8 192 KiB;
`probe11d_floor_only.npk` by path — the self-check's scratch trees have no
such file, and a control that exists in one tree is not the harness's; caps on
the `Bytes` tests — no leaking twin, so no opposite outcomes, and a clean run
alone is a statement the floor program also makes (TM-131).

### TM-187 — V-14 gains a ninth case, this repository's own: a program whose managed memory disagrees with its header, planted five ways in one inner run beside a control held at both bounds of every field

**2026-09-26, cycle 0.1.4b (PD-38). Amends `TESTING.md` V-14 and the self-check's
counts, `V14_CASES` 9 and `PLANTED_CASES` 8.** The plants: a `peak_live`
ceiling one byte under the measurement, a `count` floor one allocation over
it, a run whose report never reaches stderr (fd 2 closed before the exit), a
`cap:` exit the program does not take, and a 1 KiB cap under which the floor
program cannot start. The control holds one 4 096-byte buffer and carries
every field's `<=` and `>=` at exactly its measured value and a 64 MiB cap, so
each comparison is shown inclusive and the reds are the plants'.

*Declined:* commissioning the markers in part D beside the verdict mechanisms
— a marker in a test's header is V-14's subject, and case 7 is this shape for
`sweep-count`; the ceiling alone — the floor, the missing line and the cap are
separate code paths, each a way to be green and wrong; a real low cap for the
machine plant, 2 048 KiB say — what starts there depends on the runtime and
the machine, where under 1 KiB nothing starts anywhere (signal 11, measured).

### TM-188 — `bytes_take` hands back an owned copy, `string_concat` of a `string_from_bytes` view and `""`, and `bytes_growth` asserts that the answer survives a reuse and a growth of its sink; `SAFETY.md` gains S-18f

**2026-09-26, cycle 0.1.4b (PD-39). A library defect found at planning, by this
cycle's instrument.** `bytes_take` was `pass string_from_bytes(b.body.ptr,
b.len);` under a comment saying it copied, from cycle 0.0.4. `string_from_bytes`
wraps bytes as a VIEW — capacity 0, by the compiler's own
`BUILTIN_REFERENCE.md`, at every pin this repository has kept — so the answer
was the sink's body typed as an owned `string`. Measured at `c3bdae2`, both
legs: taken, then the sink cleared and refilled, the answer read the new bytes
(exit 13); taken, then the sink grown, it read freed memory (exit 12).
`bytes_growth` read the answer only before either. **Found by counting**:
`NPK_HEAP_STATS` reported 25 allocations for `bytes_growth` where its source
makes 26. The copy allocates the prefix and is `never fails`; the arm bills do
not move — `bytes.npk` owes 12 identities and the umbrella 13, before and
after, by `NITPICK-REACH-003`'s own list. And the copy does not make
`FORMAT_MODEL.md` F-10's wrapper spellable: a formatter's `pass raw
bytes_take(@sink)` is refused `NITPICK-BORROW-001` whatever the callee does,
while a take that consumes the sink by `move` compiles and is correct on both
legs — cycle 0.4's to choose, carried to its "Watch for".

*Declined:* documenting `bytes_take` as a view — its type says owned, and
`bytes_view` already is the view, typed as a slice the borrow tracker follows;
`view.clone()` or `string_slice` — each returns `Result<string>`
(`NITPICK-TYPE-007`, measured for `clone`), which a `never fails` take would
have to discard; a consuming `bytes_into(move Bytes)` now — the shape F-10's
wrapper will want, but a public name chosen without its caller is a MAJOR
commitment chosen without a requirement (TM-013); removing `bytes_take` —
MAJOR too, and F-10 needs the handover it names; a separate subcycle — the
defect is this cycle's instrument's finding, the fix is two lines, and
`bytes_growth`'s bound would otherwise be derived on a take that allocates
nothing and re-derived a subcycle later.

---

# Cycle 0.1.4c — the adoption to compiler `c970483`, ratified 2026-09-26

Four decisions, drafted at planning (`meta/roadmap/0.1/0.1.4c.md` §2, PD-40 …
PD-43, in that order) and recorded here by the worker in the commit that makes
the change each describes. Every measurement is at compilers `c3bdae2` and
`c970483`, taken at planning and re-derived at execution by the plan's
`facts.py` and `transcript.py` — `0.1.4c.md` §1 and §7, line for line. PD-42
and PD-43 were put to the author at planning and accepted by default.

### TM-189 — O-N20 has landed at compiler `c970483`: `fixed_move_out/`'s three reproductions are asserted refusals, `NITPICK-TYPE-084`, their `c3bdae2` verdicts the control; `SAFETY.md` S-19b is amended, and its rule stands on both refusals

**2026-09-26, cycle 0.1.4c (PD-40). Replaces TM-177's last reason in part — its
heading carries the marker — and amends `SAFETY.md` S-19b with a dated note,
`harness/checks.py`'s comment and messages, and `CLAUDE.md`'s line.** At
compiler `c970483`, the compiler's DEF-99 — its 1.6.0 step 3f — refuses a
`move` out of `fixed` storage, and the implicit move of a plain `pass`, where
each is written: `case1_element_move.npk`, `case2_element_pass.npk` and
`case3_scalar_move.npk` are refused `NITPICK-TYPE-084` at their one move each,
and `check_exemptions_live` reported their verdicts moved from `run:107`,
`run:107` and `run:95` to `npkc`, naming each — the landing arriving as their
`EXPECT_EXEMPT` entries were written to report it (TM-137). **Measured at
planning, at both pins, before anything changed** (`0.1.4c.md` §1): of the
tree's 108 `.npk`, those three and `probe13d` are the only files whose verdict
differs; `case4_clone_control.npk` runs 0 at both pins, and `probe17`,
`probe17b` and `probe17c` do not move. So each of the three carries
`// expect-error: NITPICK-TYPE-084` as its first line, its `EXPECT_EXEMPT`
entry is deleted, and O-N20 is struck. **The controls**: the same texts at the
kept `c3bdae2` pin give `run:107`/`run:95`, `run:107`/`run:95` and
`run:95`/`run:95` on the two legs — the rows cycle 0.1.3b committed, line for
line — appended, not substituted, to the directory's `TRANSCRIPT.txt` beside
the `c970483` rows. The pair is what makes each a test of the fix and not of
the file (TM-154's rule). **S-19b's rule stands**: a copy out is still
`NITPICK-TYPE-046` and a move out is now `NITPICK-TYPE-084`, so a table whose
rows own can be read neither by value — the read S-17's accessor pair does —
nor by move; what changed is that the second half is the compiler's refusal
rather than a fault.

*Declined:* `expect-error-at` beside each code — each case holds exactly one
move out of `fixed` storage, so a `TYPE-084` can come from nowhere else, and
B-7's set equality refuses any other code already; O-N19's files took the code
alone (TM-154), and a position is re-measured on every header edit (B-5d);
keeping the three exempt at their new verdict, `npkc` — an exemption exists for
a file no marker can describe, and a marker now can (TM-154's reason);
retiring `check_no_owning_fields` now that the move is refused — a copy out is
still refused, so a table whose rows own is still one S-17's accessor cannot
read, and the check is what keeps the zone tables' rows offsets; regenerating
`TRANSCRIPT.txt` over every kept pin — its six-pin table is cycle 0.1.3b's
evidence at its pins, and an appended section with the control beside the fix
is the landing's record, as `generic_owning_copy/`'s was.

### TM-190 — `probe13d`'s unguarded accessor names `int64`, because the compiler's DEF-104 refuses a generic pass-out of a `T` place through a pointer; the probe's claim is the pointer's, and it stands

**2026-09-26, cycle 0.1.4c (PD-41). Amends `SAFETY.md` S-17's `probe13d`
paragraph with a dated note, and `probe13b`'s sentence about the twins.** At
compiler `c970483` `tests/probe/probe13d_vec_bare_pointer_unchecked.npk` is
refused `NITPICK-TYPE-047` at `vec_at_unchecked<T>`'s `pass v.items[i]` —
*"`T` is owned by what this pointer reaches, and `pass` would hand the caller
a copy that eventually drops it"* — the compiler's DEF-104, which reaches a
`T` place read out of a pointed-to container as well as a lent `T` parameter,
and asks D-264's predicate of a generic body once, for every `T`: refused
with an instantiation and without one, measured. It was the unchanged tree's
one failure the compiler's notices did not name, and a sweep for lent `T`
parameters could not have found it. **The probe's claim is about the pointer
and not the generic** — `TY_POINTER` indexing emits no bounds guard (TM-108,
S-17b) — so the accessor is written at the one type the probe instantiates:
`func:vec_at_unchecked = int64(Vec<int64>->:v, int64:i)`. Measured at both
pins, both legs: it compiles, reads the planted sentinel from past the end
without trapping, and exits 0; its body is the old instantiation's
instructions, the struct type's name aside. **`src/` is not reached**:
`vec.npk`'s accessors read through a `#wild_slice` they lay over the block,
and `vec_pop` already spells `move`; `vec.npk`, every generic in it, compiles
at `c970483`.

*Declined:* `pass move(v.items[i])`, generic — it compiles at both pins and
exits 0 at `int64`, measured, but it makes the probe's accessor a move-out,
which at an owning `T` writes a vacancy into the slot it read, and a control
for an unguarded READ should read; `// expect-error: NITPICK-TYPE-047` — true
of the file, and the end of TM-108's committed evidence, since nothing else
here runs an out-of-range bare-pointer read; a `Pod`-style bound —
`nitpick-regex`'s answer for its library's `vec_get`, and 0.1.3c's to port,
not a probe's.

### TM-191 — the hold on `ZONE_MODEL.md` Z-4 and Z-6 lifts at compiler `c970483`: a move or a plain `pass` of a `fixed string` is refused there, across an import too, and a lend or `.clone()` reads it; Z-4 stands as written, Z-6 reads it by `.clone()`, and O-X10 is settled

**2026-09-26, cycle 0.1.4c (PD-42). Replaces TM-178 in part — its heading
carries the marker — adds a dated note to `ZONE_MODEL.md` Z-6, and settles
O-X10 and 0.5's held checklist item.** TM-178 held Z-4's `pub fixed
string:TZDB_VERSION` and Z-6's `ntime_tzdb_version()` until the compiler
refused a move out of `fixed` storage, and O-X10's recommended answer was that
hold. At compiler `c970483` it refuses it (TM-189), and **the shape Z-4
actually has was measured at planning, because no reproduction here had it**:
a module that IMPORTS a `pub fixed string` and moves it out is refused
`NITPICK-TYPE-084` at the move; one whose function passes it out plainly —
Z-6's obvious body — is refused at the `pass`; and one that lends it to a
by-value parameter, or reads it by `.clone()` twice, runs 0 on both legs. At
`c3bdae2` the move had exited 95 on both legs. **So Z-4 stands as written,
and Z-6's function reads the binding by `.clone()`** — the one spelling the
compiler admits, and so no longer the house rule TM-178 declined. A `string`'s
`.clone()` may fail — `?! HeapOom` in the measured form, and `HeapOom` is in
every consumer's floor already — and how `ntime_tzdb_version()`'s signature
carries that is cycle 0.5's to write, with the function. **O-X10 is struck
with this decision's number**, and 0.5's checklist item no longer waits.

*Declined:* leaving O-X10 open for cycle 0.5's planning, as TM-178 said — the
question is answered by the compiler's behaviour at the pin, measured, and a
question left open once answered reads as undecided; (b) in full, Z-4 made
private — a consumer's move of the public binding is refused anyway, so
privacy guards nothing and takes away the name Z-4 promises; (c), the version
held as bytes and built on request — TM-178's reason for declining it still
holds, a representation chosen because of a defect, and the defect is gone.

### TM-192 — O-N23 has landed at compiler `c970483`: its reproduction is committed as `tests/probe/defect/fixed_import_scope/`, seven cases asserted at their fixed verdicts with the earlier pins' as the control; TM-181's by-name import stays, a belt

**2026-09-26, cycle 0.1.4c (PD-43). Replaces TM-181's reason in part — its
heading carries the marker — takes the reproduction's commit from cycle
0.1.5's list, and adds a dated note to 0.5's "Watch for".** At compiler
`c970483`, the compiler's DEF-105 — its 1.6.0 step 3h — resolves a `fixed`
binding's declared type in its declaring module, as its D-137 says of every
annotation of a declaration. **Measured at planning with `0.1.4.md` §3's own
seven programs**: the loud form — the table imported without its type,
refused `NITPICK-TYPE-001` at the declaring module's line through `c3bdae2` —
compiles and reads 3; the silent forms — a same-named struct in the importer,
swapped or 8 bytes wider, and a `fixed` scalar beside one — read 3 where they
read the wrong field and exited 10; the control and the function case run 0 as
before; and the by-name import beside a same-named struct is still
`NITPICK-RESOLVE-001`, two declarations of one name. **Committed here, not at
the close**: the pin that carries the fix is this subcycle's, the kept pins
that had the defect are the control, and a landing's reproduction becomes its
regression test in the subcycle that adopts it (TM-154). So the directory
holds `rows.npk`, the declaring module, in `harness/run.py`'s `EXPECT_EXEMPT`
at `none`; seven cases, six `// expect-exit: 0` and case 5
`// expect-error: NITPICK-RESOLVE-001`, each with its `c3bdae2` verdict in
its header and a `failsafe` naming exactly what `NITPICK-REACH-002` asks — the
script's named two more; and `TRANSCRIPT.txt`, generated from these files at
every pin the workbench keeps: the seven old verdicts at the six from
`950bb1d` to `c3bdae2` — so the defect was not a regression — and the fixed
ones at `c970483`. **TM-181's import of `OracleYear` by name stays**: it costs
nothing, and removing it would edit a gate member to change nothing it
asserts; what it guarded against is gone, so it is a belt. O-N23 is struck.

*Declined:* leaving the commit to 0.1.5, where `0.1.4.md` §15 placed it — a
close that adds eight files to the defect corpus moves the totals it exists to
record, and 0.1.3c and the next re-pin would run without the regression test;
committing only the defect's four cases — the reproduction as raised is seven
programs, and cases 4, 5 and 7 are the controls that made it one (the
importer's scope and not the table, a collision and not a shadow, signatures
at home); `importscope.py`'s `failsafe` verbatim — two arms `NITPICK-REACH-002`
does not ask for, and this tree's roots name what it asks and nothing more
(0.1.0b's rule); dropping the by-name import from `every_oracle_date.npk` — a
gate member edited for nothing it checks, and 0.5's tables will import their
row types by name anyway.

---

# Cycle 0.1.3c — `Vec` move-only by construction, ratified 2026-09-26

Six decisions, drafted at planning (`meta/roadmap/0.1/0.1.3c.md` §2, PD-44 …
PD-49, in that order) and recorded here by the worker in the commit that makes
the change each describes. Every measurement is at compiler `c970483` and,
where it says so, at `c3bdae2`, taken at planning and re-derived at execution
by the plan's `facts.py`, `transcript.py` and `mut.py` — `0.1.3c.md` §1 and
§7, line for line. PD-46 was put to the orchestrator at planning as the
planner's judgement under the author's answer to question 9, and PD-49 was
taken at planning on the orchestrator's instruction, when the compiler's D-327
was ratified.

### TM-193 — `Vec<T>` is move-only by construction: its last field is a hidden zero-length array of an owning type, so a copy of a `Vec`, one `Vec` assigned over another, and a copy of a struct holding one are each refused `NITPICK-TYPE-046`

**2026-09-26, cycle 0.1.3c (PD-44) — the author's answer to the workbench's
question 9 (2026-09-25 15:45), which left the shape to the port of
`nitpick-regex`'s design (its RX-161). Replaces TM-156 in part — its "What
it does NOT do", for `Vec` — and adds `SAFETY.md` S-18g.** `struct:Vec<T>`
ends `hidden string[0]:move_only`, and `vec_init` fills it `[]`. The compiler
answers whether an array owns by its element, whatever the length, and marks a
struct owning when any field is (its D-183); an owner is move-only.
**Measured at compiler `c970483`, and the same at `c3bdae2`:** with the marker
alone, a per-file sweep of the 116 tracked `.npk` moves no file;
`#size_of<Vec<int64>>()` is 24, as before; no module's arm bill moves — the
umbrella 13, `cal` 11, the rest 6; a `Vec` never freed still traps
`WildLeak`, 96, because the drop the compiler now generates for one walks the
empty array and frees nothing, so `vec_free` is still the block's release;
`Vec<int64>:w = v;`, `v = u;` and a copy of a struct holding a `Vec` are each
`NITPICK-TYPE-046`, once, at the copy (`probe16f`, `probe16g`, `probe16h`); and
`move(v)`, a struct built by moving a `Vec` in and then moved, a `move
Vec<int64>:v` parameter, and a lent `Vec` read through `vec_at` all run
(`tests/unit/vec_moves.npk`). **Two controls**: against the library before,
the three fixtures compile and read the allocator's free poison through their
second handle, exit 70 on both legs; and with the marker's element `int64` —
`hidden int64[0]:move_only`, which owns nothing — they compile again, so the
element's ownership is the mechanism and not the zero length. `probe18` and
`probe18b` pin that language fact with no library code.

*Alternatives declined* — `nitpick-regex`'s list (its `0.0.4d.md` §1.2
measured each at `c3bdae2`), re-read for this library: **a `string` marker
holding `""`** — the same verdicts and 24 bytes more on every `Vec`; it is the
fallback if a compiler refuses `T[0]`, which `probe18` would show first; **a
`buffer` marker** — 24 bytes, and a runtime call in every constructor; **a
`string?`** — 32 bytes, nothing bought; **an `OwnedFd`** — its drop is a
`close`, a syscall path under every `Vec` in a library whose one impure
module is `host` (TM-018); **the block itself in a managed `buffer`** — its
drop would free the block, `vec_free` would be redundant and D-151's gate would
stop covering a `Vec` (S-18): a redesign; **the prelude's `List<T>`** —
declined when the container question was answered on 2026-09-19 (keep our
`Vec`, give it the properties); **a language marker** — none exists at
`c970483`; **a harness check refusing a `Vec` copy in `src/`** — a house rule
where the compiler can refuse, blind to every consumer, which the author's
standing call on memory safety declines; **accept and document** — declined by
the author on question 9.

### TM-194 — `vec_at` takes `T: Pod` and reads through a loan: `Pod` is `nitpick-regex`'s trait, text for text, which an owning type cannot implement as it is declared, so `vec_at` at an owning `T` is refused `NITPICK-TYPE-017`, and `generic_owning_copy/case5` asserts that refusal

> **SUPERSEDED IN PART by TM-211 (2026-09-27).** Its trait: `vec_at` takes the
> prelude's `Copy` since the adoption of `5fbaf4a` (the compiler's D-327), and
> `Pod` and its nine impls are deleted. The loan, the refusal at an owning `T`
> and `case5`'s assertion stand. The text below is left exactly as written.
>
> **SUPERSEDED IN PART by TM-214 (2026-10-01).** Its declined `struct:Vec<T:
> Pod>` is taken, as `struct:Vec<T: Copy>`: both reasons it gave are gone —
> DEF-116 is `NITPICK-TYPE-014` since the compiler's landing 69, and
> `nitpick-regex` answered its open question with the bound (its RX-188) —
> and the churn pair it would refuse is retired. The loan stands, and
> `case5` asserts six sites.

**2026-09-26, cycle 0.1.3c (PD-45). Replaces TM-136 in part — its "`vec_at<T>`
is destructive" — adds `SAFETY.md` S-18h, and puts `Pod` on the umbrella.**
`pub trait:Pod = { func:pod_copy = Self(Self:self) never fails; };` and its
nine impls — `int8` to `int64`, `uint8` to `uint64` and `bool`, each `pass
self` of a LENT `self` — are `nitpick-regex`'s (its RX-168), the parameter
modes exact, declared in `src/core/vec.npk`. `vec_at` becomes `vec_at<T: Pod>
= T(Vec<T>:v, int64:i)`: the same slice over `count` (TM-129), and `pass raw
s[i].pod_copy();`. **Measured at compiler `c970483`, and the same at
`c3bdae2`:** the umbrella and every `src/` file compile, and no arm bill moves
— `pod_copy` is `never fails` and adds no identity; `impl:string:Pod`, an impl
for a struct holding a `string`, and `impl:Vec<int64>:Pod`, each written as
declared, are each `NITPICK-TYPE-047` (`probe19` asserts the first); a
consumer's struct of integers and a four-variant payload enum each implement
it in one line through the umbrella, and read back twice
(`tests/unit/vec_at_pod.npk`); and the read past `count` and the negative read
still trap `OutOfBounds`, 94. **`case5`** — the library's `vec_at` at `T =
string`, which exited 11 because the read REMOVED the element — is
`NITPICK-TYPE-017` at both of its calls, and asserts it: its marker moves, its
calls read the `Vec` as a loan, its record stays in its header, and
`TRANSCRIPT.txt` gains the three rows that say why — the text and the library
before, 11; this text against a loan `vec_at` WITHOUT the bound, 11; the
library, `NITPICK-TYPE-017`.

**Why a loan, where every other function here takes `Vec<T>->`:** the marker
makes a `Vec` an owner (TM-193), and at `c970483` the address of a lent
owner is `NITPICK-TYPE-085` (the compiler's DEF-102). Measured: a function
handed a `Vec` by loan cannot call a pointer `vec_at` at all, nor can one handed
a struct that holds one, and `@` of another module's `sealed` `Vec` field is
`NITPICK-TYPE-079`. As a loan, `vec_at` reads all three, a local as `vec_at(v,
i)` and a pointer's pointee as `vec_at(<-p, i)`; and it is read-only by the
compiler's rule rather than by its own restraint. Every call in the tree moves
from `@v` to `v`: thirteen, in `vec_boundaries`, `vec_at_past_end` and `case5`.

**The one hole, stated.** An impl declaring `move string:self` where the trait
lends it is accepted at `c970483` — the compiler's DEF-116, raised by
`nitpick-regex` and fixed at no pin of ours — and through `vec_at` it hands
back a second owner of the element: read twice, one body freed twice, 95 on
both legs, measured. No impl here does it. This library adds no second pin of
the shape: `nitpick-regex`'s `probe18_impl_adds_move.npk` pins it, and the
compiler seat measured that pin as the whole of the ecosystem's exposure to
the fix.

*Alternatives declined:* **`vec_at` unchanged** — it compiles at `c970483`,
its slice being local where DEF-104's gate reads a lent or pointed-to
container, and at an owning `T` it goes on removing the element: the language
as specified, and the library saying so to no consumer; **`T: Pod` with
`Vec<T>->` kept** — the reads above, refused; **a loan WITHOUT the bound** —
measured, `case5` then exits 11: a move out of the caller's block through the
loan, the refusal routed around; **`.clone()` under the prelude's `Clone`** —
the prelude declares `clone` MAY FAIL, so in a `never fails` body it is
`Result<T>` (`NITPICK-TYPE-007`, and `NITPICK-TYPE-042` under `raw`, both
measured by `nitpick-regex`), an error channel on every read; **`struct:Vec<T:
Pod>`**, the four drops stated at the type for every verb — it refuses the
churn pair (TM-196) and every owning measurement the restriction rests on,
and it waits on DEF-116, since an impl adding `move` would satisfy it;
`nitpick-regex` holds it open with a recommendation, and this library follows
that answer; **renaming `vec_at` to `vec_get`** — churn at every call site and
on the umbrella for a name, where the name is this library's since cycle 0.0.4
(TM-013); **`Pod` imported from `nitpick-regex`** — this library has no
dependencies (TM-027); **the name `Copy`** — a prelude may declare it, and
D-239 would then refuse ours; **a second pin of DEF-116's shape here** —
above.

### TM-195 — `Bytes.body` is `hidden`, and the capacity is read through `bytes_capacity`

**2026-09-26, cycle 0.1.3c (PD-46) — the author's answer to question 9 let this
ride with `Vec`'s move-only property where the planner judged it cheaper, and
it is. Replaces TM-156 in part — `body` among the sealed fields, and its
declined "`body` hidden now" — and amends `SAFETY.md` S-17b and `BUILD.md`
B-12.** A sealed field admitted a write THROUGH its pointer (D-313): a
consumer's `b.body.ptr[0i64] = 65u8;` compiled and ran, `bytes_view` then read
65 where the sink had written 97, and a write one byte past the allocation ran
at exit 0. `hidden` refuses the member access itself (D-314): the same write is
`NITPICK-TYPE-080`, once (`probe16i`); against the library before, the fixture
compiles and reads the consumer's byte, exit 70. `pub func:bytes_capacity =
int64(Bytes->:b)` reads `b.body.cap`, and the umbrella re-exports it. **The
cost, measured:** sixteen code lines in three test files read `b.body.cap` —
`bytes_growth` 11, `bytes_view_lifetime` 4, `probe16e` 1 — and each reads
`bytes_capacity(@b)` now; nothing in `src/` outside `bytes.npk` read `body`;
the two heap-bounded `Bytes` tests measure what they did, 2 048 636 and 160;
and no arm bill moves. It takes the sink by pointer, as `bytes_len` does.

*Alternatives declined:* **`body` sealed, as TM-156 left it** — a consumer
corrupts a sink's bytes, or writes one past its allocation, with no
diagnostic: the argument that made `Vec.items` hidden; **its own subcycle after
the close** — the same sixteen lines and one accessor, later, and after cycle
0.4's formatters were written against the sealed field; `nitpick-regex` took
the same change in the subcycle of its marker (its RX-163); **a loan,
`bytes_capacity(Bytes:b)`** — every other `Bytes` reader takes `Bytes->`, and
whether they should read loans is cycle 0.4's to shape with a caller in hand
(TM-013).

### TM-196 — TM-150's churn pair is committed: `tests/unit/vec_churn_pop.npk` and `vec_churn_clear.npk`, two million push-then-pop cycles at `T = string` against the same with `vec_clear`, held to the runtime's count by TM-185's rule and under TM-186's cap

> **SUPERSEDED by TM-214 (2026-10-01).** The pair is retired: under
> `Vec<T: Copy>` each half is `NITPICK-TYPE-017` at five sites, because the
> `Vec<string>` it measures cannot be written. Its text is at `db05d8d`, its
> numbers are TM-150's, and the instrument keeps its two known leaks,
> `probe06b` and `probe12` (`TESTING.md` V-17). The text below is left
> exactly as written.

**2026-09-26, cycle 0.1.3c (PD-47), carried here by `0.1.4b.md` §15.** TM-150
measured the pair at cycle 0.1.0b in a scratch directory — `peak_live` 120 for
the pop and 48 000 096 for the clear — and `SAFETY.md` S-18d,
`src/core/vec.npk` and the workbench's playbook quoted it with no program
behind it. **Derived from the source first**: a block of four 24-byte `string`
headers, 96 bytes, never grown; one 24-byte body a cycle; so the pop half peaks
at 96 + 24 = 120, the clear half at 96 + 2 000 000 × 24 = 48 000 096, and each
makes 2 000 001 allocations. **Measured at compiler `c970483` and at
`c3bdae2`, on both legs**: exactly those numbers, and `allocated=48000096` for
both halves. **The bounds, by TM-185's rule**: the leaking half `peak_live >=
48000000`, the leak's arithmetic; the remedy `count >= 2000000`, its work, and
`peak_live <= 75000` — the geometric mean of 120 and 48 000 096, 75 894,
rounded down to two significant figures. **The belt, by TM-186's**: both under
`cap: 65536 KiB`, the remedy exiting 0 and the leak 92, measured — `TESTING.md`
V-17 puts a cap on a pair with opposite outcomes under it, and this is one.
**Every bound was seen red on its mutant** (`0.1.3c.md` §7): the remedy with the
clear in the pop's place, by its ceiling and its cap; the leak with the pop in
the clear's place, by its floor and its cap; the remedy's loop emptied, by its
work floor, where a ceiling alone is fooled; and `vec_pop` without its `count`
decrement, by the remedy's exit and its ceiling.

*Alternatives declined:* **one program running both** — `peak_live` is a
whole-run high-water mark, so the clear's 48 MB would hide the pop's 120;
**in `tests/probe/`** — the pair asserts this library's own `vec_pop` and
`vec_clear`, which is `tests/unit/`'s business; the twin pairs in
`tests/probe/` carry their own look-alike `Vec`s; **no cap** — V-17's rule
admits one here, and then every twin pair carries the same two instruments.

### TM-197 — A′ replaces `VERIFICATION.md` P-1: an obligation is a comment unless a numbered decision accepts the arm its live clause costs every consumer; `prove` stays a comment until the verified build; Q-6 is struck

**2026-09-26, cycle 0.1.3c (PD-48) — the author's answer to Q-6, 2026-09-25
15:56: *"the recommendation on q-6 seems fine to me."* Adds `VERIFICATION.md`
rule P-1b and marks P-1 superseded; restates `meta/roadmap/0.8/README.md`'s
P-1 item.** P-1's argument — every construct it names refuses, so a premature
clause is a build failure — has been false since compiler `c3bdae2` (Q-6's
table): `requires`, `ensures`, `invariant` and `limit` are live and each adds
one identity to every consuming program, and a plain build lowers `prove` to
nothing. **Rule P-1b**: a live contract only where a numbered decision accepts
its arm — today TM-156's `ListLen` alone; every other obligation a comment,
evidence of nothing, stood in for by a property test; `prove` a comment until
cycle 0.8's verified build; `decreases` and `unbounded` always live; a check
that guards something may be code on an arm consumers already owe (S-15c's
`#unreachable()`); and never a `requires` on caller input (S-12), nor on an
accessor whose body already stops. **Measured for that last clause at compiler
`c970483`, and the same at `c3bdae2`**: a live `requires i >= 0i64 && i <
v.count` on `vec_at` adds `RequiresViolated` to a consumer's bill — nine
identities to ten — and the read past the end stops at 116 where the slice
guard stops it at 94. Nothing in `src/` changes but the sentences that cited P-1
or Q-6 as open — two in `vec.npk`, three in `cal.npk`. `nitpick-regex`
records the same answer as its P-1b (its RX-164).

*Alternatives declined* — Q-6's own list: **A, live now** — an arm per
contract kind in every consumer, and a check per call until the verified build
elides it; measured at cycles 0.1.1 to 0.1.3, it adds no evidence the sweeps do
not already give; **B, every obligation a comment until 0.8, `assert_static`
included** — nothing checks a comment's syntax or its truth; **C, everything
live, `prove` included** — a plain build lowers `prove` to nothing, the silent
no-op P-1 was written against.

### TM-198 — `Pod` is ported now, at `c970483`, and the prelude's `Copy` replaces it mechanically at the re-pin that carries the compiler's D-327; nothing in this library is named `Copy`

> **SUPERSEDED IN PART by TM-211 (2026-09-27) — the replacement it scheduled,
> made.** Its interim `Pod`: at the adoption of `5fbaf4a` the block is deleted
> and `vec_at` bounded `T: Copy`, the spellings measured then. The text below
> is left exactly as written.

**2026-09-26, cycle 0.1.3c (PD-49) — taken at planning on the orchestrator's
instruction of 2026-09-26, when the author ratified the copy marker the
compiler seat had put to him, as the compiler's D-327: a PRELUDE marker trait
`Copy`, with impls for every copyable scalar in the generated scalar region, a
derivable form for a struct of copyables, and `List<T: Copy>`'s `list_get`
returning `T` `never fails`; and no `never fails` clone for an owning type. It lands at the compiler's 1.6.1c, after an advance
notice, and makes `Copy` a prelude-owned name (D-239); it is in no pin of
ours.** **The choice**: `vec_at<T: Pod>` now (TM-194), shaped so that the
adoption of the pin carrying D-327 replaces it by edit and not by design —
`Pod` is one block of `src/core/vec.npk` (the trait and its nine impls), one
bound, one `pod_copy()` call, one umbrella line, and three impls in `tests/`
(`vec_at_pod`'s two and `probe19`'s), and it is used nowhere else. **At that
re-pin**, in this library and in `nitpick-regex`, whose `vec_get` has the same
shape: the block is deleted, the bound reads `T: Copy`, the call becomes the
copy D-327 spells, the umbrella's line goes, and the tests' impls take `Copy`'s
form — each measured then, since D-327's spellings are in no pin; and
`SAFETY.md` S-18h is restated for `Copy` by a decision that replaces this one
in part. **What it costs**: thirteen lines of trait and impls that a later
adoption deletes, and one public name taken away — which TM-013 allows while
the library is `0.x`, as it is.

*Alternatives declined:* **defer the bound until `Copy` lands** — `case5`'s
destructive read stays the library's public behaviour for three landings and a
re-pin, and `vec_at` has no good interim shape: after the marker (TM-193) a
pointer reader cannot read a lent `Vec` (`meta/roadmap/0.1/0.1.3c.md` §1.5),
and a loan without the bound moves an owning element out of the CALLER's block
(`case5` against the loan without the bound, 11) — so deferring the bound means
deferring the marker, and question 9's answer with it; **naming the trait `Copy` now**, so
that the replacement is a deletion — at that re-pin it collides with the
prelude-owned name and the tree is red for a reason that is not the re-pin's;
**holding 0.1.3c until D-327 lands** — the orchestrator's order is 0.1.3c and
then 0.1.5, and the cycle's close would wait on three landings and a re-pin;
**a `never fails` clone** — D-327 declines one for owning types, and the
prelude's `Clone` is fallible (TM-194).

---

# Cycle 0.1.5 — the close of cycle 0.1, ratified 2026-09-26

### TM-199 — the harness reads `.npk` source as the compiler's lexer does, through one module, `harness/lexical.py`: `nitpick-regex`'s reader, its code ported statement for statement
> **SUPERSEDED IN PART by TM-202 (2026-09-26, the close's second half).** Its
> part E's second half, *"the pinned compiler, on one program of every form a
> run can observe"*: the program held seven forms, none of them a block, raw,
> escaped or empty string or an interpolation, and the one lexer move between
> the kept pins passed it at both (the cycle audit's C1). The reader and the
> rest of this decision stand; TM-202 is what E2 asks now.
>
> **And SUPERSEDED IN PART by TM-206 as well (2026-09-26).** Its two
> whole-tree scanners read prose one character per byte, and the citation
> scan's `\b` saw no boundary before a multi-byte character; they read the
> same under either decoding now.

**2026-09-26, cycle 0.1.5 (PD-50). Adds `harness/lexical.py`; amends
`harness/build.py`, `arms.py`, `run.py`, `stages.py`, `checks.py` and
`selfcheck.py`; `TESTING.md` V-1k.** Carried to the close by cycle 0.1.4c —
its §1.7: fifteen text-mode `open(…, "r")` sites, no tracked `.npk` holding a
carriage return, and a fix recommended as *"bytes, or `newline=""`, with a
self-check plant"* — **and measured at its full extent at the close's
planning, at compiler `c970483`:**

- **The fifteen sites are seven readers of Nitpick source, two scanners that
  read every kind of file for a line number, and six readers of things that are
  not source** — the manifest, the specification the error budget is read from,
  the declaration sources of the citation check, the emitted IR twice, and the
  verdicts file (`meta/roadmap/0.1/0.1.5.md` §1.5).
- **`newline=""` alone is not the fix**, measured on Python 3.12.3: it keeps a
  carriage return in the text, and then `str.splitlines()` — which two of the
  seven call — and iterating the file — which two more do — split at it
  anyway. Bytes, split at `\n` alone, is the fix.
- **And the carriage return was one shape of eight.** The compiler's lexer, read
  at `c970483` with `git show` (`src/frontend/lexer.npk`: `is_space`,
  `lexer_skip_trivia`, `lexer_next`), ends a `//` comment at byte 10 alone and
  treats byte 13 as whitespace, closes a `/* */` at its first `*/` without
  nesting, reads `'"'` as one character and a template's text as text, and
  resolves a `use` path by its literal's DECODED value. This harness's two
  hand-written scanners knew `//` and `"` and nothing else, and its import
  walk read the literal's text. **Eight shapes, each planted through the
  check it could fool, and each form read by the compiler, a program of its
  own, the same way at `c970483` and at `c3bdae2`: six passed a violation the
  compiler compiles** — a division hidden from `check_literal_divisors` three
  ways, a clock call from `check_purity`, a fourth `error:` from
  `check_error_budget`, an import of `host` from `check_layering` — **and two
  fired where the compiler reads a comment**: a `use` after a lone carriage
  return, read as an import of `host`, and a `pub use` inside a `/* */`,
  counted as a re-export (the plan's §1.3).

**The decision.** *One module is the only way the harness opens a `.npk` file
and the only reading of one as code: `harness/lexical.py`, whose executable
code is `nitpick-regex`'s `harness/lexical.py` at its `fb37391`, statement for
statement — the two syntax trees equal with every docstring removed — and whose
docstrings are this repository's. `build.imports_of`, `arms.code_only`,
`run._verdict`, `stages.read`, `checks.strip_comments`, `checks.blank_code`
(which replaces `strip_strings(strip_comments(…))`), `checks.code_lines`, the
umbrella's re-export count and the two whole-tree scanners all read through it.
The self-check gains eight `PLANTED` rows, each a shape where the old reading
disagreed with the compiler, and a part E that asks both sides: the reader, on
one text of every lexical form written to a file and read back —
`nitpick-regex`'s case 18, text for text — and the pinned compiler, on one
program of every form a run can observe, which must exit 0 while the reader
sees exactly the code that ran.*

**Why port and not write.** The same class met `nitpick-regex` at its cycle 0.0
close — its fourth and fifth audits, and its RX-157 and RX-165 — and the module
it built answers every shape measured here, was read against the compiler's
lexer at `c3bdae2` and again at `c970483`, and has been audited since. One
reader in two libraries is one thing to re-read when the lexer moves.

*Alternatives declined:*
- **`newline=""` at the fifteen sites**, the recommendation as worded —
  measured insufficient above, and it leaves the other seven shapes.
- **Bytes at the seven source sites, the scanners kept** — closes the carriage
  return and nothing else: the `/* // */`, `'"'`, template and escaped-path
  shapes live in the scanners and the walk, not in the read.
- **A reader of this repository's own** — a second answer to a question the
  sibling has answered and had audited, and a second thing to re-read at every
  re-pin.
- **A subcycle of its own before the close** — the close carries the item by
  its README row; a close is where cycle 0.0.6 made its eight instrument
  repairs; and the audit that follows reads the reader as it reads everything
  else. **What it costs:** `lexical.py`'s 368 lines, sixteen edits in five
  modules, eight rows and a part in the self-check, and about a second on a
  full run of two minutes, TM-200 included — measured at planning.

**What it does not claim.** The reader mirrors the lexer's trivia and literals
and the parser's `use`, and no more; its header lists what it does not mirror,
each confined to files the compiler refuses. And it is not the checks: a check
that matched a spelling rather than a token stayed narrower than its name,
which is TM-200.

### TM-200 — every tree check matches TOKENS across the lexer's whitespace, over a file's whole blanked text; never a line

**2026-09-26, cycle 0.1.5 (PD-51). Amends `harness/checks.py` — `check_purity`,
`check_raw_index`, `check_error_budget`, `check_constants_named`,
`check_no_owning_fields` — and `run._verdict`; `TESTING.md` V-1l.** Found at
planning, by the question TM-199's measurement raised: once the reader is
the compiler's, what does each check's PATTERN assume? Measured at `c970483`,
each shape with a program the compiler builds, runs or refuses by what it
reads (the plan's §1.4):

| Shape | The compiler reads | The check, matched per line |
|---|---|---|
| `mono_now ()`; a `(` on the line after `environ` | a call | `check_purity`: silent — it matched `name(` |
| `v.items` then `[0i64]` on the next line; `b.body.ptr [0i64]` | an index | `check_raw_index`: silent — it matched `.items[` |
| `wild int64->` then `:p = …` on the next line, and `p` then `[4i64]` | a binding and its index | `check_raw_index`: silent |
| `error` then `:ETimeOops;` on the next line; `error :ETimeOops;`; a second `error:` after a `;` | a declaration | `check_error_budget`: silent — it matched a line's start |
| `fixed` then `int64:YEAR_MAX` on the next line | a bound | `check_constants_named`: silent |
| `struct` then `:Row = {…}`; `pub fixed string` then `[2]:NAMES` | a struct; a table | `check_no_owning_fields`: silent |
| `func` then `:main = …` | a `main` | `run._verdict`: `none` |

**The decision.** *Every pattern a check matches runs over the file's WHOLE
blanked text — TM-199's reader — and allows the lexer's whitespace,
`[ \t\r\n]`, between any two tokens it names; a declaration is found wherever
it starts, not only at a line's start. A finding names the line its first
token is on. Nine `PLANTED` rows — each a spelling across a line end or a
space, or a second declaration on one line — and a fourth specimen for
`run._verdict`.*

*Alternatives declined:*
- **`check_purity` alone** — the most important check (V-1), and the one
  nothing else backs; but `check_raw_index` guards the one bound a bare pointer
  has (S-17b), and each of the other three is one pattern. One rule for every
  check is simpler to state and to audit than five exceptions.
- **The limit stated in each docstring, the fix deferred** — cycle 0.0.6
  deferred gaps whose fix needed a rule invented; this one needs none, since
  the lexer's whitespace is the rule, and each check's reading is rewritten for
  TM-199 in the same edit.
- **Python's `\s` between tokens** — it also matches VT, FF and 0x1C to 0x1F,
  which the lexer refuses as unexpected characters; the class is the lexer's
  `is_space`, as `lexical._WS` is.

**What it does not claim.** A check still matches only the tokens it names: a
banned call reached through an alias, and a bare pointer indexed under another
name in another function, stay `check_purity`'s and `check_raw_index`'s stated
limits (their docstrings; `../OPEN_QUESTIONS.md` O-X9 for the first).

### TM-201 — the two checks cycle 0.0 deferred to cycle 0.1, which cycle 0.1 did not build, are re-homed with their reasons
> **SUPERSEDED IN PART by TM-207 (2026-09-26, the close's second half).** Its
> *"nothing checks a slice's length argument"*: the compiler checks
> `0 <= len <= 2^47` at every `#wild_slice` call (its D-315); what nothing
> checks is that the length is the live `count` rather than `cap`. And its
> length check's home, *"the hardening cycle's, 0.8"*, was in no checklist of
> cycle 0.8 — it is `meta/roadmap/0.8/README.md`'s 0.8.4 item now. The two
> re-homings stand as decided.

**2026-09-26, cycle 0.1.5 (PD-52). Amends `TESTING.md` V-14e; replaces TM-144's and
TM-145's deferrals in part.** Found at planning by the close's promise sweep —
every live statement that cycle 0.1 would do something (the plan's §1.8): two
checks cycle 0.0's close deferred to this cycle, each with a reason, and
neither built.

- **`check_check_registry`** (TM-145, V-14e): `TESTING.md` §2's table,
  `checks.LIVE`, `checks.PENDING` and the checks `run.py` drives outside step 5
  are four statements of one family and nothing diffs them. Deferred because
  §2's table needed a machine-readable shape. **At this close the four agree**,
  re-read row by row, **and V-1a's arithmetic — the belt — went stale inside
  this cycle**, 17 and 13 against 18 and 14 from cycle 0.1.0 to 0.1.0b: the
  argument for the check got stronger, not weaker.
- **The `#wild_slice` length check** (TM-144): nothing checks a slice's length
  argument, and a read laid over `cap` would accept a dead slot. Deferred to
  *"Cycle 0.1, with `src/cal/` beside it"* — a second subject — **and `src/cal/`
  lays no slice**, so the second subject never arrived. Measured at the close's
  planning, the length is guarded by behaviour where a caller chooses the
  index: over `cap`, `vec_at_past_end` and `vec_set_past_end` each exit 11
  where they assert 94, and `bytes_view` over its capacity reddens
  `bytes_put_int`, `bytes_growth` and `bytes_view_lifetime`; `vec_pop`'s index
  is `count − 1` and cannot reach a dead slot.

**The decision.** *`check_check_registry` is built by the next subcycle that
adds or retires a check — the next time the family moves, which is when a drift
can happen — before it moves it; until then the four statements are re-read at
every close. The `#wild_slice` length check waits for its second subject, the
first accessor over a bare pointer outside `src/core/vec.npk` and `bytes.npk`,
and is the hardening cycle's, 0.8, if none arrives before it; until then the
units above are its guard.*

*Alternatives declined:* **both built at the close** — each adds a live check
and moves V-1a's arithmetic and the self-check's counts at the close whose
totals the audit reads, the registry check reads §2's first column as data —
a change to that document's form — and neither has a subject the close
changes; **both declined** — the registry check's argument got stronger in
this cycle, and the length check's gap is real for the next accessor.

---

# Cycle 0.1.5's second half — the cycle audit's triage, ratified 2026-09-26

### TM-202 — part E's second half asks the pinned compiler about the forms it names, each literal's value asserted, and the adoption that moves the pin re-reads the compiler's lexer whatever part E says
> **SUPERSEDED IN PART by TM-208 (2026-09-27).** Its "and brings `lexical.py` to
> it in both libraries": this repository re-reads and brings its OWN reader;
> `nitpick-regex`'s copy is that repository's, under its own re-read rule since
> its cycle 0.1.0b, its RX-176 (the ecosystem audit's ED1). The rest stands. The text below
> is left exactly as written.

**2026-09-26, cycle 0.1.5's second half, from the cycle audit's C1 (the
workbench's `meta/audits/nitpick-time-0.1-2026-09-26.md`). Amends
`harness/selfcheck.py`'s part E and `harness/lexical.py`'s header;
`TESTING.md` V-1k and V-14c; `CLAUDE.md`. It supersedes TM-199 in part.**

**What was found.** TM-199 made part E's second half *"one program of every
form a run can observe"*, compiled and run by the pinned compiler, *"so a
re-pin that moves the lexer is a red run"*. The program held seven forms —
`_FORMS_EXIT`'s 10 … 16: a lone CR in a `//` comment, a `//` inside a
`/* */`, an unnested `/* */`, `'"'`, a template's text, a call spelled across
whitespace, and an escaped `use` path. It held no block string, raw string,
escaped quote, empty string or interpolation, though `lexical.py` mirrors each
and a run can observe each. **And the one lexer move between the kept pins —
the block string's close, the compiler's DEF-98, which `lexical.py`'s own
header records — passed it**: measured here, the committed part E is green at
`c970483` and at `c3bdae2`. E1 cannot see a move at all: its expectations are
fixed in Python.

**The decision.** *E2's program gains six forms, each with an exit code of its
own and its VALUE asserted by its length: a block string `"""a""b"""` — 4
bytes, closed at its first unescaped three quotes (17); a raw string `r"a\"` —
2 bytes, closed by the next quote, since a raw string has no escapes (18); an
escaped quote `"a\"b"` — 3 bytes (19); the empty string (20); an interpolation
`` `<&{ e }>` `` — 5 bytes, its inside code (21); and an escaped character
`'\''` (22). Its import path decodes `\u{5F}` beside `\x2f` (16). The reader
half requires the statement after each literal to survive the blanking and no
quote to survive inside one. What E2 claims is the forms `_FORMS_EXIT` names
and no more: a form it does not hold — a nested interpolation, an escape
inside a block string, a `\x` or `\u{…}` character — is not asked, so the
adoption that moves the pin re-reads `src/frontend/lexer.npk` at the new pin
whatever part E says, and brings `lexical.py` to it in both libraries.*

**Measured at the two kept pins** (the record of 0.1.5's second half): the new
program runs 0 at `c970483` and is refused at `c3bdae2` — `NITPICK-PARSE-001`
at 21:23, its block string — so DEF-98's move is a red part E now, where the
committed program ran 0 at both. And five reader mutants, each a way
`lexical.py` could read a form wrong — the block string closed at its first
two quotes (`c3bdae2`'s rule), a raw string honouring a backslash, an
interpolation read as template text, a plain string whose backslash escapes
nothing, a character whose escape is one code point — each turn part E red at
`c970483` by a named E2 line; two of them, the raw string and the character,
by E2 alone.

*Alternatives declined:* **the claim restated and the lexer re-read at every
re-pin, and no new forms** (the audit's second remedy) — the forms cost one
program's lines and turn the one known move red; the re-read is kept as well,
because the list is finite. **E1's text compiled as a second program** — it
is `nitpick-regex`'s case 18 text for text and imports files that do not
exist; the forms in it that a run can observe are E2's now. **A change to
`lexical.py`'s code** — none was needed: every new form reads as the compiler
reads it at `c970483`, and the code stays `nitpick-regex`'s statement for
statement (TM-199); only its header's claim moved.

### TM-203 — the error budget counts identities as the compiler does, qualified by their module: a budgeted name declared in two modules, or outside the module `SAFETY.md` S-4 names for it, fails `check_error_budget`

**2026-09-26, cycle 0.1.5's second half, from the cycle audit's C2. Amends
`harness/checks.py` (`check_error_budget`, `budget_from_spec`) and
`harness/selfcheck.py`; `SAFETY.md` S-4; `TESTING.md` §2.**

**What was found.** `check_error_budget` keyed what it counted by the bare
NAME. The compiler names an identity by the module that declares it: two
modules that each declare `pub error:ETimeValue;` and fail with it owe a
consumer `moda.ETimeValue` and `modb.ETimeValue` — `NITPICK-REACH-003` lists
both among 8 identities, measured here at `c970483` and at `c3bdae2`. The
check read that pair as one identity against a budget of three, and
`check_failsafe_arms` agrees with REACH-003 and so cannot catch it either: the
budget's only guard passed a second arm in silence. And the control the first
half added — `pub error:ETimeValue; pub error:ETimeParse;` in `cal` — required
silence for `ETimeParse` in a module S-4 does not give it to, beside a report
saying each identity *"arrives with the module `SAFETY.md` S-4's table names
for it"*. No instance in the tree: `src/` declares `cal.ETimeValue` alone.

**The decision.** *The check keys its count by `(module, name)`, the module
being the declaring file's `mod:` name — its basename, the compiler's D-248 —
and reads S-4's "Declares" column as the module each budgeted identity
belongs to. It fails on an identity §2's table does not name; on a budgeted
name declared in more than one module; on a budgeted name declared outside the
module S-4 names for it; on more qualified identities than the table's count;
and on a budgeted identity S-4 gives no module. Two plants — `ETimeValue` in
`cal` and in `zone`, and `ETimeParse` in `cal` — each red by its named line
beside its control; the first half's control declares `cal`'s `ValueFault`
after its identity instead.*

*Alternatives declined:* **failing only a second declaration of a budgeted
name** — `ETimeParse` alone in `cal` is one declaration, and a consumer would
owe `cal.ETimeParse`, an identity no row names; **the layer as the module** —
REACH qualifies by the file's module name, so two files of one layer declaring
one name are two identities as well; **deferring it to cycle 0.2** — `span`,
S-4's next module, *"raises `cal`'s"*, which is exactly where a second
declaration would be the easy spelling.

### TM-204 — `SAFETY.md` S-22 names its one exemption, a container's accessor over its own storage through a pointer parameter — `bytes_view`, whose lifetime is S-18e's rule — and `check_no_view_returns` is built at cycle 0.2.3, after `check_check_registry`

**2026-09-26, cycle 0.1.5's second half, from the cycle audit's C3. Amends
`SAFETY.md` S-22, cycle 0.2's README and
`tests/probe/defect/view_escape/README.md`. It supersedes TM-109 in part.**

**What was found.** S-22 says *"No function in `src/` returns a `uint8[]`, a
`cstring`, or a struct containing one … `check_no_view_returns` on cycle
0.0.3's harness list is what makes it enforced"*. `pub func:bytes_view =
uint8[] (Bytes->:b)` has stood in `src/core/bytes.npk` since cycle 0.0.4,
re-exported by the umbrella; and the check was never built — it is in neither
`checks.LIVE` nor `checks.PENDING` nor `TESTING.md` §2, the one `check_*` name
in the documents with no decision behind it, and cycle 0.0.0's own record had
said *"It is not on any list"*. No decision exempted `bytes_view`, and S-22
says a loosening takes one. Measured at this close: `src/`'s ten files hold 40
`func` declarations; one declares a view as its result, `bytes_view`; no
struct in `src/` holds a view.

**The decision.** *S-22 keeps its belt and names its exemption: no function in
`src/` returns a `uint8[]`, a `cstring` or a struct containing one, except a
container's own accessor over the container's own storage, reached through a
pointer parameter and named in S-22 beside the rule that governs its lifetime.
One is named: `bytes_view`, whose view roots at a pointer-shaped binding —
S-22's own legal row — and whose hazard is not escape but growth, which S-18e
governs. `check_no_view_returns` is built at cycle 0.2.3, after
`check_check_registry`, live — a planted return red, the named exemption's
function re-derived rather than merely present (TM-137) — and so before cycle
0.4, whose parsers are the first code that could want another.*

**Why not at this close.** TM-201 makes the next subcycle that adds or retires
a check build `check_check_registry` first, because that is when the family's
four statements can drift, and adding this check, live or pending, moves the
family. The two together are a subcycle's work, and cycle 0.2.3 carries the
registry check already. Until then the rule is S-22's sentence and the census
above.

*Alternatives declined:* **changing `bytes_view`** — making it private or
removing it takes away the read path cycle 0.4's formatters are planned
against (`meta/roadmap/0.4/README.md`) and the lifetime tests stand on, and a
copy is `bytes_take`'s job (S-18f); **loosening S-22 to the language's rule**
— the language admits a view of any plain or pointer-shaped parameter, and the
belt's worth is that each such return is a decision; **building both checks at
this close** — each moves the self-check's counts and V-1a's arithmetic at the
close whose totals the audit read, and the registry check reads §2's first
column as data, a change to that document's form: TM-201 declined the same
pair at the same point, for the same reasons.

### TM-205 — every present-tense statement of an arm bill is tagged, and `check_denominators` holds it to the bill `check_failsafe_arms` generates

**2026-09-26, cycle 0.1.5's second half, from the cycle audit's C6. Amends
`harness/checks.py` (`denominators`) and `harness/selfcheck.py`; `SAFETY.md`
S-4; `README.md`, `CLAUDE.md`, `src/lib.npk`, `src/cal/README.md`,
`src/cal/cal.npk` and `meta/roadmap/ROADMAP.md`.**

**What was found.** S-4 says its totals *"cannot go stale in silence"*, and the
public `README.md`, new at the close's first half, that the table is
*"generated and checked against the compiler on every run"*. What is checked is
the GENERATED bill: `check_failsafe_arms` computes it from source and diffs it
with `NITPICK-REACH-003`'s own list. Nothing read the numbers WRITTEN in S-4's
totals column or in the pages that repeat them — none was tagged — so a moved
bill would have left every one of them stale under a green run.

**The decision.** *`check_denominators` measures `arms_<module>` for every
public module — the umbrella's is `arms_lib` — as `arms.compute_bill`'s count,
the bill `check_failsafe_arms` holds to REACH-003 on every full run; and every
present-tense statement of a bill carries its tag: S-4's seven totals, the
public README's two, `CLAUDE.md`'s, `src/lib.npk`'s two, `src/cal/README.md`'s,
`src/cal/cal.npk`'s three and `ROADMAP.md`'s. A statement dated to a cycle or a
pin that is not the present is history and is not tagged (V-1h). One plant: a
tag one above the mini-tree's floor.*

*Alternatives declined:* **rewording the claims** (the audit's second remedy)
— the numbers stay on the pages a reader reads first, untagged; **reading the
totals out of `check_failsafe_arms`' run** — the source computation is pure and
costs nothing, and on a green run `check_failsafe_arms` makes it the
compiler's.

### TM-206 — the two whole-tree scanners match patterns that read the same under either decoding — ASCII look-arounds at a citation's ends, ASCII spaces in a tag — and `TESTING.md` V-1k names the harness's three kinds of read

**2026-09-26, cycle 0.1.5's second half, from the first half's execution
finding 1 and the cycle audit's C11. Amends `harness/checks.py` (`_CITATION`,
`_SWEEP_MARK`) and `harness/selfcheck.py`; `TESTING.md` V-1k. It supersedes
TM-199 in part.**

**What was found.** TM-199 reads the two whole-tree scanners' files —
`check_specs_current`'s and `check_denominators'`, every kind — through
`lexical.read`, one character per byte, so their line numbers are
`git grep -n`'s. Over UTF-8 prose that changes what a pattern means: the lead
byte of a multi-byte character is a latin-1 LETTER — an em dash's 0xE2 is `â`
— so `\b(TM|…)-(\d+[a-z]?)\b` finds no boundary after `TM-107` then an em
dash, or `S-4b` then a curly apostrophe, and the citation is neither counted
nor resolved nor reported; and `_SWEEP_MARK`'s `\s` matches 0x85 and 0xA0,
halves of UTF-8 characters. `TESTING.md` V-1k said the files that are not
Nitpick source are *"read as text"*, which these two scanners do not do.
**Latent**: over the scan's 219 targets at this close, the old pattern over
latin-1, the new one over latin-1 and the old one over UTF-8 each find the
same 6 844 citations at the same lines.

**The decision.** *A citation's ends are ASCII look-arounds,
`(?<![A-Za-z0-9_])` and `(?![A-Za-z0-9_])`, and a tag's spaces are `[ \t]`, so
each pattern reads the same under either decoding, and both scanners keep
TM-199's reading and its line numbers. V-1k names the three kinds of read:
Nitpick source, through `lexical.py`; every kind of file the two scanners
walk, through `lexical.read`, with patterns that read the same under latin-1
and UTF-8; and the files the checks diff against, read as text.
`check_specs_current`'s commissioning plants a dangling citation before an em
dash and one before a curly apostrophe, each required to be reported.*

*Alternatives declined:* **prose read as UTF-8 with `newline=""` and split at
`"\n"`** (the first half's other repair) — the same line numbers, but two
readings where TM-199 made one; **no change, the finding being latent** — the
first document to write `S-4b` before a curly apostrophe would be its first
instance, and invisible.

### TM-207 — TM-201's `#wild_slice` length check is cycle 0.8.4's checklist item, `TESTING.md` V-14e states TM-201's trigger, and what the compiler checks of a slice's length is stated

**2026-09-26, cycle 0.1.5's second half, from the cycle audit's D1 and K3.
Amends `TESTING.md` V-14e and `meta/roadmap/0.8/README.md`. It supersedes
TM-201 in part.**

**What was found.** TM-201 made the length check *"the hardening cycle's, 0.8,
if none arrives before it"*, and cycle 0.8's README had no item for it — no
cycle's checklist named it, the shape of TM-144's deferral that was lost.
`TESTING.md` V-14e narrowed TM-201's trigger for `check_check_registry` — *"the
next subcycle that adds or retires a check"* — to *"cycle 0.2's
`check_int128_sites`, when it goes live"*, which `OPEN_QUESTIONS.md` O-X6 says
waits on a question. And TM-201 said *"nothing checks a slice's length
argument"*: the compiler checks `0 <= len <= 2^47` at every `#wild_slice`
call, trapping `OutOfBounds` outside it (its D-315, at `c970483`); what nothing
checks is that a read's length is the live `count` rather than `cap`.

**The decision.** *Cycle 0.8.4's checklist carries the length check — built,
with a planted read laid over `cap` red and the three appending sites of
`SAFETY.md` S-17c silent, unless its second subject arrives first; V-14e
states TM-201's trigger in TM-201's words; and the gap is stated as D-315
leaves it: whether a read's length is `count`.*

*Alternatives declined:* **the item in cycle 0.5's checklist**, where the zone
tables arrive — they are `fixed` arrays, `T[N]`, which trap on their own and
lay no slice (`SAFETY.md` S-17b), so they are not the second subject.

### TM-209 — the manifest pins the target, `triple` and `datalayout`, and the runner holds the pin to what `opt` derives and every emission to the pin

**2026-09-27, cycle 0.2.0a (the plan's PD-58) — the adoption of compiler
`5fbaf4a`, its landing 71 (E-8, D-322 (5)). Amends `nitpick.toml`,
`harness/manifest.py`, `toolchain.py`, `build.py`, `run.py` and
`selfcheck.py`; `BUILD.md` (B-1a, new); `TESTING.md` V-14 (cases 10, 11).**

**What was found.** At `5fbaf4a` every emission opens with `target datalayout`
and `target triple`, and `npkg` refuses a manifest without `[toolchain]`'s two
rows, by name. `harness/manifest.py` refuses a key its schema lacks — *"a
harness that quietly ignored one would accept a manifest `npkg` will not"* — so
the rows cannot be added without something reading them.

**The decision.** *`nitpick.toml` carries F15's two rows verbatim, and both are
read: `toolchain.check_target` requires the layout to be exactly what the pinned
`opt -S` derives from a module stating only the triple (measured: F15's string;
for `i686-unknown-linux-gnu` another), and `Build.emit` requires every emission's
two `target` lines to be the pinned ones, in order — every emission the harness
makes, the programs', the library's and both repro builds'. Self-check cases 10
and 11 are each one's red, beside the same tree at the real pins as the control.
The compiler's `check_datalayout_pin` and `check_module_header`, by way of
`nitpick-regex`'s port (its RX-176).*

*Alternatives declined:* **the two rows read by nothing** — the schema's own
rule, and a pin nothing holds is the next stale document; **the header belt
without the layout check** — a manifest pinned consistently to a wrong layout
would pass it; **the belt on linked programs only, as regex has it** — `emit`
is this harness's one door to `npkc`, and holding it there costs one read per
emission and covers the library and the repro builds too.

### TM-210 — a refusal names each code once per site it is reported at: the runner counts, as the compiler's runners do since its D-332
> **Read with TM-259 (2026-10-09, cycle 0.3.2a).** Both landings it waited for
> are in compiler `7e91730`: DEF-165 reports `probe15`'s literal once, naming its
> three fields, and DEF-164 reports `probe14`'s declaration once, at its `(` — so
> each header names one site, and `probe14`'s red run came as this decision said
> it would. The rule stands. The text below is left exactly as written.

**2026-09-27, cycle 0.2.0a (the plan's PD-59) — the adoption of compiler
`5fbaf4a`, its landing 82 (D-332) and advance notice F24. Amends
`harness/stages.py` and `selfcheck.py`; `BUILD.md` (B-7c, new, and B-4c's and
B-5's statements of the set); `TESTING.md` V-14 (cases 12, 13); `nitpick.toml`'s
probe-entry comment; and four files' headers.**

**What was found.** Rule B-7 compares SETS: the codes a refusal reports must
equal the codes its header names. A set cannot see a silent site — a code
expected at two places and reported at one passes it, and so does one
reported at four and named once — and the compiler's own `not_constant.npk`
expected a refusal for a month after D-222 had made it legal. So both of the
compiler's runners count sites per code from `5fbaf4a`. Over this tree's 37
files carrying `expect-error`, at both kept pins, four name a code once where
it is reported more often — exactly F24's four: `probe15` (`TYPE-079` ×3, one
per sealed field its literal writes), `probe11c` (`REACH-002` ×4, one per arm
the import adds), `generic_owning_copy/case5` (`TYPE-017` ×2, its two calls)
and `probe14` (`PARSE-001` ×2, the payload's `(` and `)`: the compiler's
DEF-164, registered OPEN). Our runner passed all four.

**The decision.** *`stages.refusal` requires, for every code both named and
reported, as many `expect-error` lines as reported sites, and names the sites
when they differ (`BUILD.md` B-7c). The four headers name each site;
`probe14` pins both of its positions, so DEF-164's landing is a red run that
names it. Self-check cases 12 and 13 are the two directions — a code named
once where it is reported twice, and named three times where it is reported
twice — beside a correct twin. The compiler's `counted_sites` and
`silent_site`, by way of `nitpick-regex`'s port (its RX-178).*

*Alternatives declined:* **the compiler's runners alone** — this runner is the
one that judges this library, and it passed all four; **one line per distinct
position** — `probe15`'s three reports share one position and are three
facts until DEF-165 says otherwise; **counting notes too** — a note is the
compiler's explanation, not a site, and B-7 has never counted them.

### TM-211 — `Pod` retires into the prelude's `Copy`: `vec_at<T: Copy>` copies its element plainly, the trait and its nine impls are deleted, and the umbrella re-exports 58 names
> **Read with TM-263 and TM-265 (2026-10-22, cycle 0.4.0a).** `probe19`'s
> `impl:string:Copy` is `NITPICK-TYPE-099` at compiler `2e1cb4a`, the orphan
> rule (its D-359) asked before the `Copy` judgement: `probe19` asks the
> judgement of `Bytes`, `NITPICK-TYPE-087` at both pins, and `probe19b` keeps
> `string`'s claim, refused by the orphan rule. The bound stands as decided.
> The text below is left exactly as written.

**2026-09-27, cycle 0.2.0a (the plan's PD-60) — the adoption of compiler
`5fbaf4a`, its landing 73 (D-327) and landing 69 (DEF-116). Amends
`src/core/vec.npk`, `src/lib.npk`, `tests/unit/vec_at_pod.npk`,
`tests/probe/probe19_pod_owner_refused.npk` and `SAFETY.md` S-18h, with the
notes in S-17c and S-18 that state the bound. It supersedes TM-194 and TM-198
in part, as TM-198 said the decision at this
re-pin would.**

**What was found**, measured at `5fbaf4a` with the `Pod` block deleted:
`vec_at<T: Copy>` whose body is `pass s[i];` compiles — in a generic body a
`T: Copy` place is copied plainly — and at `T = string` both of
`generic_owning_copy/case5`'s calls are still `NITPICK-TYPE-017`, now *"`string`
does not implement `Copy`"*, at their positions. A consumer's struct of
integers and its four-variant payload enum (`Literal(uint16)`) each claim it
with `impl:X:Copy = { };`, and `vec_at_pod` exits 0 on both legs. An owning
type cannot: `impl:string:Copy = { };` is `NITPICK-TYPE-087` once, at the impl;
so is the impl for a struct holding a `string`, whose `#[derive(Copy)]` is
`NITPICK-DERIVE-006`. The hole S-18h named — an impl declaring `move` on the
`self` its trait lent, DEF-116 — is `NITPICK-TYPE-014` since landing 69, and
`Copy` has no method to declare one on. Nothing in this tree is named `Copy`.

**The decision.** *TM-198's replacement, as it listed it: the trait and its
nine impls deleted from `src/core/vec.npk`; `vec_at<T: Copy>` returning
`s[i]`; the umbrella's `Pod` line gone, 59 → 58 re-exported names; the unit's
two impls `impl:Pt:Copy = { };` and `impl:Part:Copy = { };`; and probe 19 asking
`impl:string:Copy = { };`, refused `NITPICK-TYPE-087`. `SAFETY.md` S-18h is
restated for `Copy`. The two test files keep their names.*

*Alternatives declined:* **`Pod` kept beside `Copy`** — two markers for one
property, and the one the compiler checks is the prelude's; **the unit's types
`#[derive(Copy)]`** — the explicit form is the one a reader of `vec_at`'s
comment is told to write, and a derive of an owning struct is refused at the
declaration (`DERIVE-006`), which probe 19's `TYPE-087` already pins for the
impl; **renaming `vec_at_pod` and `probe19_pod_owner_refused`** — every
citation of either would move for a word.

### TM-212 — CI asserts the compiler's emission, `npkc.ll`, against the pinned commit's row, and prints the binaries, which need not match

**2026-09-27, cycle 0.2.0a (the plan's PD-61) — the ecosystem audit of
2026-09-26's EC6. Amends `.github/workflows/ci.yml`.**

**What was found.** The workflow's digest step printed CI's `npkc` and
`npkrt.o` beside the workbench's and asserted nothing, *"If a run shows them
equal, a later commit may promote these four lines to an assertion"*. The
compiler's D-265 says a version is not a binary and the claim that holds
across machines is its own EMISSION, `npkc.ll`; the compiler seat measured the binary
differing between the workbench and a runner. So the promotion could never
fire, and the one row that can hold was never printed. `nitpick-regex`'s CI
asserts that row since its cycle 0.1.0b (its RX-180); at `c970483` its run
36253106675 printed `d36a7e23…` / 28 188 736 B, the pin record's row, and at
`5fbaf4a` its run 36338559696 printed `5630c2b4…` / 30 232 291 B, notice 82's.

**The decision.** *The step prints every artefact the ladder leaves, size
beside digest — `builder.o`, `builder`, `npkrt.o`, `npkc.ll`, `npkc.o`, `npkc` —
and then fails unless `npkc.ll` is the pinned commit's row, carried in the
workflow as `NPKC_LL_SHA256` and `NPKC_LL_BYTES` and moved with every pin. A
difference is a compiler defect to raise, never a pin to bump. The workbench's
binary digests stay printed, labelled as expected to differ.*

*Alternatives declined:* **assert the binaries** — D-265, and the measurement; **keep the
print and its premise** — EC6: the condition it waited on is one D-265 says
need never arrive; **drop the binary rows** — they are the evidence when
two machines disagree, and printing them costs nothing.

### TM-213 — the budget's rule, stated as the compiler charges it: every identity a reachable `fail` site raises is an arm, public or private, and a declaration nothing raises is none

**2026-09-27, cycle 0.2.0a (the plan's PD-62) — the ecosystem audit of
2026-09-26's EC3, corrected in the workbench's `PLAYBOOK.md` §2 on 2026-09-26
and standing here in three sites. Amends `SAFETY.md` §1's REACH-002 row,
`CONTRIBUTING.md`'s first surprise, `meta/roadmap/ROADMAP.md`'s architecture
line, and the same claim in `CLAUDE.md`, `README.md`, `TESTING.md` §2's
`check_error_budget` row and that check's docstring.**

**What was found**, re-measured at `5fbaf4a` with consumers that declare no
`failsafe`: a module whose PRIVATE `error:EPriv` is raised by a public function
charges its importer `mpriv.EPriv` — `NITPICK-REACH-003` lists 8 identities for
a consumer that relays it as its own `EC`, `cpriv.EC`, `mpriv.EPriv` and the
floor of six — and a module declaring two public identities that nothing
raises charges the floor alone, 6. So *"every public `error:` we declare is an
arm every consuming program owes"* is wrong in both directions. The CHECK was
already right: `check_error_budget` counts `(pub )?error:` keyed by module
since TM-203, and a private `error:EPriv` planted in `src/span/` fails it —
measured at planning.

**The decision.** *Each statement reads as the PLAYBOOK's corrected row does:
every identity a reachable `fail` site raises — public or private, qualified by
the module that declares it — is an arm every consuming program owes, and a
declaration never raised costs nothing. The old words stay struck or quoted
beside a dated note; the budget — three identities, a ceiling (TM-017) — and
every consequence drawn from it are unchanged.*

*Alternatives declined:* **leave the three sites to the next audit** — the
dispatch named them and the record's rule is that a correction seeded by a
template is swept where it was copied; **rewrite the sentences silently** —
the repository's rule is that a correction shows what it corrects.

### TM-208 — the adoption of compiler `5fbaf4a`: the fifteen `cstring` copies read in place or moved, the lexer re-read, and what else the pin moved here

**2026-09-27, cycle 0.2.0a (the plan's PD-57) — landings 67 … 82 over
`c970483`, one re-pin at the author's go. Amends `tests/probe/probe09*.npk`,
six `tests/unit/sweep/` members and `harness/lexical.py`'s header;
`SAFETY.md` §1's move-only row and S-22's view table; `OPEN_QUESTIONS.md`
O-N25. It supersedes
TM-202 in part.**

**What was found.** The unchanged tree's full run at `5fbaf4a` is `RED -- 105
unit(s) of 113 passed`, and the eight failures are exactly the eight files
holding a binding-to-binding `cstring` copy — fifteen of them, each
`NITPICK-TYPE-046`, as the compiler's census said (its landing 78, D-328: a
`cstring` owns what `to_cstring` makes and is move-only). Every other verdict,
exit and heap figure is as at `c970483`. The compiler's lexer moved
(`lexer.npk` +13/−2) in a character literal's WIDTH only, its DEF-145 — one
above U+00FF, or written `\u{…}`, is `char32` — not in what a literal spans;
`escapes.npk`, `LEXICAL_REFERENCE.md` and `p_parse_import` did not move, and
no `.npk` here holds a `\u{…}` or non-ASCII character literal. `NITPICK-BORROW-015`
(the compiler's D-325, landing 67) is in the pin: the owner of a `string_bytes`
view written while it lives is refused at 5:5 of a control that compiles at
`c970483` — and `tests/unit/bytes_view_lifetime.npk` compiles and runs 0,
because `bytes_view`'s answer is a `#wild_slice` over the body's pointer, which
the freeze does not track. And an OWNING `cstring` is no longer a
pointer-shaped root: a view of `to_cstring`'s answer's `.ptr`, returned from
the function that made it, is `NITPICK-BORROW-001` at `5fbaf4a` and compiled
at `c970483`; `SAFETY.md` S-22's table carries it. The compiler's loop defects
this cycle's README held
`for`, `loop` and `till` for (DEF-127 … DEF-130) landed at its 75, an ancestor.

**The decision.** *An `environ()` element is read IN PLACE — `env[k].ptr`,
`env[k].len` — never copied into a local: it owns nothing (its `cap` is 0), and
probes 09 and 09b are about a view of the kernel's bytes. `to_cstring`'s answer
is MOVED out of its `Result` — `cstring:s = move(c.value);` — and dropped at
scope exit, where it leaked before. `harness/lexical.py` does not move; its
header records the re-read at `5fbaf4a`. TM-202's "brings `lexical.py` to it in
both libraries" is this repository's reader only: W-7 gives this repository no
write in `nitpick-regex`, which has had its own re-read rule since its cycle
0.1.0b (its RX-176) — the ecosystem audit's ED1. O-N25 is answered here: the
freeze landed and reaches no file of ours, and S-18e's growth rule still
governs `bytes_view`. The hold on `for`, `loop` and `till` lifts.*

*Alternatives declined:* **`.clone()` each `environ()` element** — an owned
copy per entry, where the probes' question is the view (and at `5fbaf4a`
`.clone()` answers a `Result`, `NITPICK-TYPE-007` unwrapped); **`move` out of
the element** — it would leave the environment block holding a vacancy;
**`lexical.py` changed to type a character literal's width** — the reader
blanks literals and never types them, so no answer of its moves.

---

# Cycle 0.2.0b — `Vec<T: Copy>`, ratified 2026-10-01

### TM-214 — `Vec` is `Vec<T: Copy>`: the bound on the type and on every verb, so the compiler refuses an owning element wherever it is written; TM-150's churn pair retires, `case5` asserts six sites, and no element check is added

**2026-10-01, cycle 0.2.0b (the plan's PD-63) — `nitpick-regex`'s answer to the
same question (its RX-188), which TM-194 said this library would follow.
Amends `src/core/vec.npk`, `tests/probe/defect/generic_owning_copy/case5_vec_at_destructive.npk`,
`SAFETY.md` S-18b, S-18c, S-18d, S-18g, S-18h and §4's note on `List<T>`,
`BUILD.md` B-12 and `TESTING.md` V-17, and retires `tests/unit/vec_churn_pop.npk`
and `vec_churn_clear.npk`. It supersedes TM-196, and TM-194 in part — its
declined `struct:Vec<T: Pod>` — and marks TM-132, TM-136 and TM-150, whose
restriction it states at the type.**

**What was found**, measured at compiler `5fbaf4a` over the tree at `db05d8d`
(`meta/roadmap/0.2/0.2.0b.md` §1). With `pub struct:Vec<T: Copy>` and nothing
else, each of the eight verbs that did not state the bound is
`NITPICK-TYPE-017` at its own definition — *"`T` does not implement `Copy`,
which `Vec`'s parameter `T` requires"* — because a generic body is checked once,
against the bounds it declares; `vec_at` stated it already (TM-211). With every
verb bounded, all 128 `.npk` were compiled before and after: the 89 that compile
both ways emit byte-identical IR, and three verdicts move — the churn pair's two
halves, from compiling to `NITPICK-TYPE-017` at five sites each, and
`generic_owning_copy/case5`, from two sites to six. An owning element is refused
at the type, at the turbofish and at each verb's call — `string`, `Bytes`,
`Vec<int64>` and `cstring` as `T`, and a consumer's struct field, generic
wrapper and parameter. **So is a `T` that owns nothing but is not `Copy`**: a
pointer, a slice, an optional and a fixed array, none of which the prelude
implements `Copy` for, and a struct of scalars that does not claim it. **And a
`#[derive(Copy)]` struct holding a pointer or a slice is a legal element**: the
derive accepts both members, since neither owns.

**The decision.** *`pub struct:Vec<T: Copy>`, and `<T: Copy>` on `vec_init`,
`vec_reserve`, `vec_push`, `vec_set`, `vec_pop`, `vec_truncate`, `vec_clear` and
`vec_free`, beside `vec_at`'s; no field, body or signature otherwise changes.
The restriction TM-132 made — `Vec<T>` is for a non-owning `T` — is the type's:
the four drops S-18d rests it on are owed at no `T` the type admits, and the
compiler says so where an owning `T` is written. The bound is wider than the
restriction, and that is accepted: a `T` that owns nothing without being
`Copy` is held in a struct that claims it. The churn pair is retired with
the `T` it measured; its text is at `db05d8d` and its numbers are TM-150's.
`case5` keeps its name and its record and names six sites. No check is added:
the rule this library states for an element is S-18d's — it drops nothing —
and `Copy` states it whole; a `Copy` element that holds a pointer or a slice
is a view, and S-18e and S-22 govern a view wherever it is held.*

*Alternatives declined:* **the bound on `vec_at` alone, as since TM-194** —
eight verbs then compile at `Vec<string>`, four of them orphaning what they
discard, behind a rule only a reader enforces; **a marker of this library's
own that admits more than `Copy` does** — two markers for one property, which
TM-211 declined, and the checker judges the prelude's alone; **the churn pair
kept as refusals** — two more copies of the refusal `case5` asserts; **the churn pair
re-homed in `tests/probe/` over a `Vec` of its own** — a third copy of the leak
and remedy `probe06b`/`probe06c` and `probe12`/`probe12b` already are, over a
type that no longer ships, where TM-196 put it in `tests/unit/` because it
asserted this library's own verbs, which it no longer can; **a probe calling
every verb at `Vec<string>`** — `case5`'s type site reddens if the struct's
bound goes, and a verb without the bound does not compile while the struct
has it (measured), so every verb is pinned already; **a check that an element
holds no block, as `nitpick-regex` keeps** (its RX-190, for the second half
of its element rule) — this library has no such rule to enforce, and no `Vec` in `src/` to
read yet (the first is cycle 0.4's `Vec<FmtPart>`), so it would examine nothing and
assert a rule nothing states; **`move` dropped from `vec_push`'s and `vec_set`'s
`T`** — at a `Copy` `T` it is a copy either way, and the spelling stays right
for the day a cycle lifts the bound; **waiting for a consumer that needs an
owning element** — none is planned (the zone tables hold offsets, Z-7, and
`FmtPart` and `Instant` own nothing), and a cycle that needs one lifts the bound
by a decision, the compiler's `List<T>` its shape (`vec_at`'s comment).

---

# Cycle 0.2.0 — `Instant`, ratified 2026-10-01

### TM-215 — `Instant` is `{ sealed int64:ns; sealed InstantClock:clock; }`, and `InstantClock` is an enum, `{ Monotonic; Boottime; }`; each derives `Eq`, `Clone`, `Debug` and `Copy`, and neither `Ord`

> **TM-219 (2026-10-01) adds a declined alternative it did not weigh: `hidden`
> for `ns`.** The author's answer to the workbench's question 15 keeps `ns`
> sealed — hiding it would not close the hole it is proposed for, a consumer
> subtracting two clocks' readings by hand, because the floor's `mono_now()`
> hands any program the same raw number, and a readable reading serves
> logging. The text below is left exactly as written.
>
> **And TM-226 (2026-10-01) reads a name in its example:** `wall_clock_ns` is a
> reading of the system's realtime clock in nanoseconds — a point on the UTC
> scale, which `meta/specs/GLOSSARY.md` never calls a wall-clock reading, the
> words it keeps for a civil one; read it as `realtime_ns`. The text below is
> left exactly as written.

**2026-10-01, cycle 0.2.0 (the plan's PD-53). Amends `TIME_MODEL.md` §2 and M-2
and `HOST.md` H-6; implements TM-010's corollary, TM-010.1.**

**What was found** (`meta/roadmap/0.2/0.2.0.md` §1). The specifications
disagreed about what an `Instant` is: `TIME_MODEL.md` §2 declared `{ int64:ns; }`,
*"a reading of `CLOCK_MONOTONIC`"*, while `HOST.md` H-6 and TM-010.1 gave it a
clock field and made `instant_since` refuse a pair from two clocks — and both
cannot be built. Measured at compiler `5fbaf4a`: a derive reaches each field's
own impl, so `#[derive(Eq, Clone, Debug)]` on `Instant` with nothing on the
enum is `NITPICK-TYPE-019` three times, and `Copy` on `Instant` alone is
`NITPICK-TYPE-087`; with the four derives on both, the module compiles. A
consumer's struct literal of an `Instant` with sealed fields is
`NITPICK-TYPE-079` once per field, and a write to one is the same code. And
`Vec<T: Copy>` (TM-214) asks `Copy` at the type: without it, a
`Vec<Instant>` is `NITPICK-TYPE-017` at the type, at its turbofish and at every
verb's call.

**The decision.** *`pub enum:InstantClock = { Monotonic; Boottime; };` and
`pub struct:Instant = { sealed int64:ns; sealed InstantClock:clock; };`, both
`#[derive(Eq, Clone, Debug, Copy)]`, declared in `src/span/span.npk`. The
fields are sealed, so a consumer reads an `Instant` and never builds or edits
one; `instant_of` (TM-216) is the one constructor.*

*Alternatives declined:* **M-2 as written, `{ int64:ns; }`** — no clock, and
TM-010.1 unbuildable; **H-6's `uint8:clock`** — 254 values that are no clock,
and `SAFETY.md` S-15c is this library's measurement that a tag outside its enum
makes an exhaustive `pick` fall through silently; **unsealed fields** —
`Instant{ ns: wall_clock_ns, clock: InstantClock.Monotonic }` would compile,
the type-level half of "a timeout cannot be written against a wall clock" gone;
**`#[derive(Ord)]`** — a derived order compares two clocks' readings as one,
and `instant_cmp` is the comparison, which refuses them; **no `Copy`** — a
`Vec<Instant>` would not be writable at all.

### TM-216 — `Instant`'s operations: `instant_of` builds one, `never fails`; `instant_since` and `instant_cmp` refuse two clocks with `ETimeValue`, `ValueFault.ClockMismatch`; `instant_add` keeps the clock and traps on overflow; the clock is read as the sealed field, and O-X3 is settled without an accessor

> **TM-226 (2026-10-01) reads one phrase of it:** *"a caller who hands it a
> wall-clock reading"* means a reading of the system's realtime clock — a point
> on the UTC scale, what a `Timestamp` holds — and `meta/specs/GLOSSARY.md`
> keeps "a wall-clock reading" for a civil one; read it as *"a reading of the
> realtime clock"*. The text below is left exactly as written.
>
> **And TM-242 (2026-10-02, cycle 0.2.4b) reads two clauses of it:**
> `instant_since`, fallible here, trapped `IntOverflow` on a pair `instant_of`
> builds until TM-242 computed the difference in `int128` and refused one past
> `Duration`'s range (the cycle audit's C6); and *"as `TIME_MODEL.md` §8's
> table has said since cycle 0.0"* is §9's row — §8 has none for an `Instant`
> (S1).

**2026-10-01, cycle 0.2.0 (the plan's PD-54). Amends `TIME_MODEL.md` M-4 and
`SAFETY.md` S-3, appends `ClockMismatch` to `src/cal/cal.npk`'s `ValueFault`,
and strikes `OPEN_QUESTIONS.md` O-X3.**

**What was found.** M-4 gave `instant_since` as `Duration(…)` *"never fails"*,
which it cannot be and also refuse two clocks (TM-010.1), and said nothing of
`instant_cmp` and two clocks, where the same argument applies. A `never fails`
callee is called `raw` from a fallible body: `pass duration_ns(…)` inside
`instant_since` is `NITPICK-TYPE-007`, *"expected `Duration`, found
`Result<Duration>`"*; and `!=` on a payload-free enum compiles. A program
importing `span` owes 11 identities — `cal.ETimeValue`, the floor of six, and
`cal`'s four arithmetic arms — and the umbrella with `span` re-exported still
13: no new identity.

**The decision.** *`instant_of = Instant(int64:ns, InstantClock:clock) never
fails`, public — cycle 0.3's `host` builds its readings through it, and a
module may not write another's sealed field; a caller who hands it a
wall-clock reading has opted out in writing, as `CALENDAR.md` C-8c says a
caller of `=>!` has. `instant_since = Duration(Instant:later,
Instant:earlier)` and `instant_cmp = Ordering(Instant:a, Instant:b)` are
fallible, and each fails `ETimeValue` for a pair from two clocks — detail
`ValueFault.ClockMismatch`, appended to `cal`'s enum so every earlier variant
keeps its tag; how a refusal hands its detail back stays O-X8.
`instant_add = Instant(Instant:t, Duration:d) never fails` keeps `t`'s clock
and traps on overflow, as `TIME_MODEL.md` §8's table has said since cycle 0.0.
The clock is read as the field, `i.clock`: a sealed field is read anywhere and
written only in its module (the compiler's D-313), which is the read-only
exposure O-X3 recommended, and there is no `instant_clock` function.*

*And what it moves besides:* `ValueFault` holds fifteen variants since
`ClockMismatch`, so the two places that count them — `CALENDAR.md` C-5b's
dated note and `OPEN_QUESTIONS.md` O-X8 — move with it, and the "no fault"
variant O-X8 recommends would be the sixteenth; TM-173 moved the same two at
cycle 0.1.3. Found by the executing worker's second sweep
(`meta/roadmap/0.2/0.2.0.md`'s execution record).

*Alternatives declined:* **`instant_since` `never fails`, with a trap for two
clocks** — a stop where the caller can answer; **`instant_cmp` `never fails`,
ordering two clocks by their numbers** — the meaningless comparison TM-010.1
exists to refuse; **an `instant_clock(i)` accessor, O-X3's recommendation as
written** — one public name more (TM-013) beside a field that already reads;
**`ClockMismatch` in an enum of `span`'s own** — `ETimeValue`'s detail enum IS
`ValueFault` (`SAFETY.md` S-3), and a second enum would split one identity's
details across two modules; **`instant_of` private, readings built only in
`host`** — `host` is another module, and a sealed field is written only in its
own.

### TM-217 — the S-6 generator names an identity by the module that DECLARES it, never by the module whose `fail` site raises it; a fourth calibration specimen raises an identity it imports

**2026-10-01, cycle 0.2.0 (the plan's PD-55). Amends `harness/arms.py`'s
`compute_bill`, `harness/selfcheck.py`'s `CALIBRATION` and `SAFETY.md` S-6b
(the specimens' table and a fourth constraint), adds
`tests/probe/support/probe11_relay_lib.npk` and its `EXPECT_EXEMPT` entry, and
restates `TESTING.md` V-14d and §2's `selfcheck.part_c` row for four
specimens.**

**What was found, at planning.** `arms.compute_bill` qualified each `fail X`
site by the module holding the site; the compiler's `NITPICK-REACH-003`
qualifies an identity by the module that DECLARES it. The two agree while every
module raises only its own identity, which was true until `span` raised
`cal`'s `ETimeValue`: over the candidate `span`, `compute_bill` gave 12 — the
compiler's 11 and a `span.ETimeValue` that does not exist — and over the
umbrella 14 against 13. Reproduced without `span`: `probe11_relay_lib.npk`
imports `probe11_arms_lib`'s `EProbeZone` and fails with it; `REACH-003` lists
7 (`probe11_arms_lib.EProbeZone` and the floor), the generator 8. **Seen red
first**: with the fourth calibration row and the old generator, the
self-check's part C reports the generator OVERSTATES by
`probe11_relay_lib.EProbeZone`; with the fix, it is silent.

**The decision.** *For a `fail X` site in module M: M.X if M declares X; else
D.X, D the one module in the imported subgraph that declares X; two declaring
modules, or none, is a `BuildError` naming the site — reported, never
guessed. Declarations are read as `check_error_budget` reads them, by
`checks._ERROR_DECL` over the blanked code. `probe11_relay_lib` is the fourth
`CALIBRATION` row, held to 7 on every run, and a support module at `none`.*

*And the statements of the sets it grows:* the specimens are four and the
support modules four, so the sentences that counted three, or generalised
over them, move too — `harness/arms.py`'s list of the generator's
constraints, `harness/selfcheck.py`'s part C note and its `none` verdict
specimen, `run._verdict`'s comment on the `none` bucket, `SAFETY.md` S-6b's
note under its table, and `tests/probe/README.md` and `support/README.md` on
the module no probe imports. Found by the executing worker's second sweep,
whose phrasings reach across a line break (`meta/roadmap/0.2/0.2.0.md`'s
execution record).

*Alternatives declined:* **reading the qualification out of `REACH-003`** —
`SAFETY.md` S-6b's whole point is that the source computation is the thing
under test, and a bill copied from the oracle cannot disagree with it;
**qualifying by the first declaring module found** — a guess, where two
declarations of one name is already `check_error_budget`'s failure (TM-203);
**the fix without a specimen** — the defect would be calibrated only on
`span`, the code it was found under, and a later edit could re-break it
behind a green run.

### TM-218 — `Instant`'s refusals are two probes dispatched by their own headers: `probe20_instant_literal_refused.npk`, `NITPICK-TYPE-079` named twice, and `probe20b_instant_conversion_refused.npk`, `NITPICK-RESOLVE-002`
> **Read with TM-259 (2026-10-09, cycle 0.3.2a).** `NITPICK-TYPE-079` is named
> ONCE since compiler `7e91730`, whose DEF-165 reports the literal once, naming
> both fields. The text below is left exactly as written.

**2026-10-01, cycle 0.2.0 (the plan's PD-56). Adds the two probes and their
rows in `tests/probe/README.md`; cycle 0.2.1's checklist gains the third.**

**What was found.** A consumer's `Instant{ ns: 1000i64, clock:
InstantClock.Monotonic }` is `NITPICK-TYPE-079`, reported once per sealed field
it writes — two reports at the literal's one position — so under `BUILD.md`
B-7c the header names the code twice; the compiler's DEF-165, registered open,
would make it one. `instant_to_timestamp(a)` is `NITPICK-RESOLVE-002`, *"cannot
find `instant_to_timestamp` in this scope"*. The stronger refusal — an `Instant`
passed where a `Timestamp` is taken — needs `Timestamp`, cycle 0.2.1's.

**The decision.** *Two probes under `tests/probe/`, each refused with exactly
its codes at as many sites as its header names, each importing the module it
asks about, and each with a superset `failsafe`; and 0.2.1's checklist carries
the `Timestamp` refusal, its code measured then.*

*Alternatives declined:* **`tests/rejection/` and its first `[[test]]`
entry** — every refusal this library asserts is a probe of this shape —
`probe15`, `probe16` … `probe16i`, `probe19` — and a `check` entry would put
one kind of file in two directories; worth it the day a refusal is not a
probe's kind; **one probe for both refusals** — a file refused for two reasons
cannot say which reason went away.

---

# Cycle 0.2.1 — `Timestamp`, ratified 2026-10-01

### TM-219 — `Timestamp` is `{ sealed int64:secs; sealed uint32:nanos; }`, declared in `span` beside `Instant`; it derives `Eq`, `Ord`, `Clone`, `Debug` and `Copy`, and the derived `Ord` is its comparison; `hidden` is declined for its fields and for `Instant`'s `ns`

**2026-10-01, cycle 0.2.1 (the plan's PD-64). Implements TM-011, `TIME_MODEL.md`
M-6 and `SAFETY.md` S-14; amends `TIME_MODEL.md` §3's declaration; records the
author's answer to the workbench's question 15, which TM-215's alternatives did
not weigh.**

**What was found** (`meta/roadmap/0.2/0.2.1.md` §1). Measured at compiler
`5fbaf4a`: the type compiles with the five derives. A consumer's struct literal
of it is `NITPICK-TYPE-079` once per sealed field it writes, and a write to
`nanos` the same code once; a read of either field from outside `span`
compiles, and with the fields `hidden` instead it is `NITPICK-TYPE-080` (the
compiler's D-314). The derived `cmp` reads the seconds first — `1 s, 0 ns` is
`Greater` than `0 s, 999 999 999 ns` — and with the two fields declared the
other way round that verdict is the reverse: probe 01's verdict, which it
measured at cycle 0.0.0 on a twin of this shape, holds of the type. Without
`Copy`, a `Vec<Timestamp>` is `NITPICK-TYPE-017` at every site that names it —
the type, its turbofish and each verb's call (TM-214's bound). With the fields
unsealed, as TM-011 wrote them, the literal compiles.
An `Instant` and a `Timestamp` are 16 bytes each. And the floor's `mono_now()`
— the compiler's builtin, `() → int64`, `CLOCK_MONOTONIC` nanoseconds —
compiles in a consumer's program.

**The decision.** *`#[derive(Eq, Ord, Clone, Debug, Copy)] pub
struct:Timestamp = { sealed int64:secs; sealed uint32:nanos; };`, declared in
`src/span/span.npk`. The fields keep TM-011's order — the seconds, then the
nanoseconds — so the derived `Ord` is the comparison M-6 asks for, and there is
no `timestamp_cmp`. Both fields are sealed, by TM-215's reason: a consumer
reads them, and builds a `Timestamp` only through `timestamp_of` (TM-220). And
`Instant`'s `ns` stays sealed and not `hidden`: the author's answer to the
workbench's question 15, 2026-10-01 — "your recommendation is fine for that".*

*And what it moves besides:* the public `README.md` said an `Instant` "has no
epoch and yields only differences". Its `ns` is readable, so a consumer can
subtract two clocks' readings by hand, which only `instant_since` and
`instant_cmp` refuse; the sentence now says what the library does, with a
dated note.

*Alternatives declined:* **TM-011's fields unsealed** —
`Timestamp{ secs: -1i64, nanos: 1500000000u32 }` would compile: a second
spelling of half a second after the epoch, ordered before the first because the
derived order reads the seconds first, and M-7 broken in one line by any
consumer; **`hidden` fields, here and for `Instant`'s `ns`** (question 15) —
hiding would not close the hole it is proposed for, a consumer subtracting two
clocks' readings by hand, because the floor's `mono_now()` hands any program the
same raw number (measured, compiling in a consumer); a readable reading serves
logging; and a hidden `Timestamp` field is unreadable outside `span`, so cycle
0.4's formatter and cycle 0.6's zone lookup would each need an accessor — public
names (TM-013) for what a sealed field already gives; **a hand-written
`timestamp_cmp`** — probe 01's negative branch, and its verdict holds at
`5fbaf4a`; the derive is what M-6 and S-14 chose, and it is one public name
fewer; **no `Copy`** — a `Vec<Timestamp>` would not be writable (TM-214);
**a module of its own** — it would cost every importer the same 11 arms, `cal`'s
identity and arithmetic, and the cycle README puts both types in `src/span/`.

### TM-220 — `timestamp_of(secs, nanos)` is `Timestamp`'s one constructor: it takes `int64`s, refuses a `secs` outside `[NTIME_SECS_MIN, NTIME_SECS_MAX]` (`ValueFault.YearRange`) and a `nanos` outside `[0, NTIME_NANOS_PER_SEC)` (`NanoRange`) with `ETimeValue`, and never normalises; with the seal, it is `VERIFICATION.md` P-4's stand-in until an operation yields a `Timestamp`

**2026-10-01, cycle 0.2.1 (the plan's PD-65). Implements `TIME_MODEL.md` M-7 and
M-8 at the constructor; adds two rows to §9's lattice and dates M-7, M-8, P-4,
`VERIFICATION.md` §6's row and `HOST.md` H-8.**

**What was found.** Measured at `5fbaf4a`, on both legs: over the cross product
of eleven `secs` and twelve `nanos` at and around every bound — `int64`'s two
ends among them — the constructor accepts the 35 pairs inside both ranges and
refuses the 97 others, and each value it accepts hands back exactly what it was
given. A `nanos` checked after the narrowing instead of before accepts 2^32 and
`int64`'s minimum, each narrowed to 0 (`SAFETY.md` S-15b); the cross product
carries both. A negative second's remainder counted toward zero — the
representation got backwards — passes a seconds-first comparison and fails the
eight-value chain `tests/unit/timestamp_order.npk` walks. The bill does not
move: a root importing `span` owes 11 identities and the umbrella 13, by
`NITPICK-REACH-003` and by `arms.compute_bill`.

**The decision.** *`pub func:timestamp_of = Timestamp(int64:secs,
int64:nanos)`, fallible. A `secs` below `NTIME_SECS_MIN` or above
`NTIME_SECS_MAX` fails `ETimeValue`, `ValueFault.YearRange` — `HOST.md` H-8's
variant for the same range, and `days_to_date`'s; a `nanos` below 0 or at or
above `NTIME_NANOS_PER_SEC` fails `ETimeValue`, `NanoRange` — `civil_time`'s.
Every check precedes the one narrowing, `nanos =>! uint32`, and the bounds are
imported by name from `src/core/limits.npk` (S-16). It refuses a pair that would
need carrying rather than carry it: one spelling per instant (M-7). It is
public because cycle 0.3's `host_now_utc` builds its reading through it — H-8's
range check. **`VERIFICATION.md` P-4's stand-in at this cycle** (P-1b) is
`tests/unit/timestamp_construct.npk` — every boundary the constructor decides,
from both sides, and M-7 asserted of every value it returns — with `probe21`
and `probe21b`, which refuse a consumer's literal and write (TM-221): a consumer
holds a `Timestamp` only through this function. Each cycle that adds an
operation yielding a `Timestamp` adds that operation to the stand-in — 0.2.2's
`civil_to_utc` and 0.2.3's `timestamp_add` — and the cycle README's checklists
carry both.*

*Alternatives declined:* **a normalising constructor**, carrying `nanos` into
`secs` — it would accept a second spelling of every instant at the door, and
its carry is arithmetic that can leave the range at either bound, a refusal the
caller must then decode anyway; the arithmetic that normalises is 0.2.3's
`timestamp_add`, whose result M-7 governs; **a `uint32` `nanos`** — it pushes
the range to the caller, `civil_time`'s reason, and a `timespec`'s nanoseconds
are an `int64` (H-4); **a `ValueFault` variant of its own for the seconds** —
`YearRange` already names this range's refusal (H-8, `days_to_date`), and a
variant appended is a change to a public enum; **a `never fails` constructor
that traps** — `SAFETY.md` S-12: a caller's input is answered, not stopped;
**more constructors** — from a count of nanoseconds, of milliseconds, of seconds
alone — no specification names one, a nanosecond count spans ±292 years and is
0.2.3's `Duration` interop, and each would be a public name (TM-013).

### TM-221 — `Timestamp`'s refusals are six probes, one refusal each: `probe20c` and `probe20d`, M-3 at a parameter in both directions (`NITPICK-TYPE-007`); `probe20e` and `probe20f`, M-3 through the unchecked cast in both directions (`NITPICK-TYPE-032`); and `probe21` and `probe21b`, the seal (`NITPICK-TYPE-079`)
> **Read with TM-259 (2026-10-09, cycle 0.3.2a).** `probe21`'s literal is one
> report since compiler `7e91730`, its DEF-165, and its header names the code
> once. The text below is left exactly as written.
>
> **TM-243 (2026-10-02, cycle 0.2.4b) reads one clause of it:** *"M-3's 'in
> either direction, ever' holds against everything a consumer can write but the
> `wild` opt-out"* — a consumer builds an `Instant` from a `Timestamp`'s numbers
> through `instant_of`, and back through `timestamp_of`, with neither: a
> construction in writing, which TM-216 had named and `probe20g` pins (the cycle
> audit's C2).

**2026-10-01, cycle 0.2.1 (the plan's PD-66). Adds the six probes and their rows
in `tests/probe/README.md`, and dates `TIME_MODEL.md` M-3 and §9's lattice;
completes the item TM-218 handed to this cycle, and asks the direction it did
not.**

**What was found.** Measured at `5fbaf4a`, each in a consumer importing `span`:
`t.cmp(a)` — an `Instant` where `Timestamp`'s comparison takes a `Timestamp` —
is `NITPICK-TYPE-007`, *"expected `Timestamp`, found `Instant`"*;
`instant_since(a, t)` is the same code the other way, and a binding of either
type to the other the same. `a =>! Timestamp` and `t =>! Instant` — and the
checked `=>` both ways — are `NITPICK-TYPE-032`, *"there is no conversion from
`Instant` to `Timestamp`: these types have no values in common. `=>!` does not
help — it opts out of a check, not of a meaning"*, though the two types are 16
bytes each. `Timestamp{ secs: -1i64, nanos: 1500000000u32 }` is
`NITPICK-TYPE-079` twice at one position, one report per sealed field (B-7c;
the compiler's DEF-165, registered open, would make it one), and
`t.nanos = 1500000000u32` once. What converts is `wild` storage reinterpreted
through a POINTER cast: a `Boottime` reading of 1 000 ns, written through a
`wild Instant->` and read through a `wild Timestamp->`, is 1 000 s and 1 ns —
the opt-out `CALENDAR.md` C-8c states for every checked property.

**The decision.** *Six probes under `tests/probe/`, each refused with exactly
its codes at as many sites as its header names, each importing `span` and
nothing more, each with a superset `failsafe` — TM-218's shape:
`probe20c_instant_as_timestamp_refused.npk`,
`probe20d_timestamp_as_instant_refused.npk`,
`probe20e_instant_cast_to_timestamp_refused.npk`,
`probe20f_timestamp_cast_to_instant_refused.npk`,
`probe21_timestamp_literal_refused.npk` (the code named twice) and
`probe21b_timestamp_field_write_refused.npk`. M-3's "in either direction,
ever" holds against everything a consumer can write but the `wild` opt-out,
which M-3's dated note states and no probe asserts.*

*Alternatives declined:* **one probe per direction, or per code** — TM-218's
rule: a file refused for two reasons cannot say which went away; **the casts
unasserted** — `=>!` is the language's opt-out, and a later rule that let it
reinterpret one 16-byte struct as another would open M-3 in one token under a
green suite; and the two directions are two questions, because `=>!` narrows an
integer to an enum (the compiler's D-140), which is what `Timestamp` →
`Instant` would do to a clock tag; **the write unasserted, as `probe20` left
`Instant`'s** — P-4 asks that no sequence of operations produce a denormalised
value, and a field write is the one operation a consumer has that is not the
library's; **the `wild` reinterpretation asserted** — it is the language's
stated opt-out and not this library's property, and C-8c's precedent records it
measured and unasserted; **a function of the probe's own as `probe20c`'s
parameter** — `Timestamp`'s `cmp` is the library's surface, and its program the
realistic one: a deadline compared with a timestamp; **`tests/rejection/`
and a `check` entry** — TM-218's reason, unchanged.

# Cycle 0.2.2 — the conversions, ratified 2026-10-01

### TM-222 — `timestamp_to_utc` and `civil_to_utc`, in `span`, over `cal`'s algorithms: `timestamp_to_utc` never fails, its day number a FLOOR division of the seconds and its two unreachable refusals `?| #unreachable()`; `civil_to_utc` fallible, through `timestamp_of`, and so total over every field value
> **TM-245 (2026-10-02, cycle 0.2.4b) reads one clause of it:** the
> `NITPICK-TAINT-001` refusal of `if (r.is_error) { #unreachable(); }` is the
> compiler's defect, O-N34, and not the language's rule; `?| #unreachable()`
> stays the spelling at this pin (the cycle audit's S2).

**2026-10-01, cycle 0.2.2 (the plan's PD-67). Implements `TIME_MODEL.md`
M-11 and §9's two conversion rows as they are written, and dates both; dates
`SAFETY.md` S-15c and S-4's `span` row.**

**What was found** (`meta/roadmap/0.2/0.2.2.md` §1). Measured at compiler
`5fbaf4a`: `/` and `%` truncate toward zero (`probe07`), so `-1 s, 500 000 000
ns` split by them is day 0 and second −1 — which `civil_time` refuses — and
floored it is day −1, second 86 399: 1969-12-31T23:59:59.5. A `never fails`
function may call a fallible one and read its `Result`; but `if (r.is_error) {
#unreachable(); }` leaves `r.value` tainted, `NITPICK-TAINT-001` — the taint
analysis does not count the builtin as leaving the block — while `?|
#unreachable()` compiles, the builtin typed as whatever its position expects,
and traps `Unreachable` through the floor, as `?! Unreachable` does through
`npk_raise`. A division by `NTIME_SECS_PER_DAY`, a `fixed` read from `core`, is
emitted with the compiler's zero check. A `CivilDate` and a `CivilTime` forged
in `wild` storage — year 10 000, a `nanos` of one second — read back field for
field and are refused by a `civil_to_utc` that builds through `timestamp_of`,
never trapped. The bill does not move: a root importing `span` owes 11
identities and the umbrella 13, by `NITPICK-REACH-003` and by
`arms.compute_bill`.

**The decision.** *In `src/span/span.npk`, `pub func:timestamp_to_utc =
CivilDateTime(Timestamp:t) never fails`: the day number is `t.secs` divided by
`NTIME_SECS_PER_DAY` and FLOORED — the truncating `/` and `%` corrected by one
day when the remainder is negative — and the second of the day its
non-negative remainder; the day goes to `days_to_date`, and the second, split
into hour, minute and second by literal divisors, with `t.nanos` to
`civil_time`. Neither callee can refuse a `Timestamp` that `timestamp_of`
built (M-7, M-8), and each refusal is `?| #unreachable()` — `SAFETY.md` S-15c's
stop for a value whose range holds by construction; a `Timestamp` forged
outside it stops there, through the floor's `Unreachable`. And `pub
func:civil_to_utc = Timestamp(CivilDateTime:c)`, fallible: `date_to_days` of
the date, times `NTIME_SECS_PER_DAY`, plus the second of the day, with the
time's `nanos`, relayed through `timestamp_of`, the one constructor. A reading
from the constructors always converts; one forged outside the range, or with a
`nanos` of a second or more, is refused with `ETimeValue` and
`timestamp_of`'s `YearRange` or `NanoRange` — so the function is total over
every field value, `CALENDAR.md` C-8b's second bullet. Both are public, and the
umbrella re-exports them: 68 names. `tests/unit/utc_vectors.npk` holds sixteen
instants to their civil readings both ways, each written beside it and
computed apart from `cal` — `tests/unit/timestamp_order.npk`'s chain among
them.*

*Alternatives declined:* **the conversions in `cal`** — `cal` may not import
`span` (`BUILD.md` B-17), and `Timestamp` is `span`'s; **a module of their
own** — the same 11 arms, and the cycle README puts them in `span`;
**`timestamp_to_utc` fallible** — §9 says it never fails, a `Timestamp` is in
the range by construction, and a `Result` there would cost every formatter and
zone lookup to come a test for a refusal no constructed value reaches; **the
statement form, `if (r.is_error) { #unreachable(); }`** —
`NITPICK-TAINT-001`, measured; **`?! Unreachable`** — the same identity, but
spelled as a program raising a floor identity, where `#unreachable()` says the
point cannot be reached, which is S-15c's word; **`civil_to_utc` `never fails`,
its refusal an `#unreachable()`** — a reading forged through the opt-out would
stop the program where §9 and C-8b say it is answered, and the `Result` costs
a caller nothing it does not pay already: a parser that builds a reading is
fallible anyway; **`civil_to_utc` writing its `Timestamp` as a literal** —
`span` may write its own sealed fields, and a forged `nanos` of one second
would come back denormalised: P-4's stand-in sees it, and nothing else in the
suite does, measured (TM-225); **a truncating split** — the representation's
subtlety, refused at the first negative second by `civil_time`, and seen red on
every member of the gate.

### TM-223 — `check_constants_named`'s owner of 86 400 is `core` alone: the conversions divide by `NTIME_SECS_PER_DAY`, read by name, and `SAFETY.md` S-16 and the map move together, as both said they must
> **SUPERSEDED IN PART by TM-232 (2026-10-01, cycle 0.2.3a).** Its *"1 000 000 000
> stays `cal`'s"*: cycle 0.2.3a gave it to `core` alone, by this decision's own
> reasoning, once `check_constants_named` read a literal in every spelling
> (TM-231). The rest stands as decided.
>
> **And TM-238 (2026-10-02, cycle 0.2.4a) reads one clause of it:** *"spelled
> once, in `src/core/limits.npk`"* — the check held a copy to the module `core`,
> not to that file, so `86400i64` in `src/core/bytes.npk` passed it until TM-238
> held it to the file (the cycle audit's C3).

**2026-10-01, cycle 0.2.2 (the plan's PD-68). Amends `harness/checks.py`'s
`CONSTANT_OWNER` and `harness/selfcheck.py`'s row for it; dates `SAFETY.md`
S-16 and `TESTING.md` §2's row; corrects `src/core/limits.npk`'s comment.**

**What was found.** S-16's note (TM-163) kept 86 400 and 1 000 000 000 in its
list because `check_constants_named`'s owner map cites the rule for them,
*"which `src/cal/` does not divide by yet: they are the conversions to come,
and this rule and that map move together when a second module wants them"*,
and the map's own comment said the same of `span`. The conversions are
`span`'s — `cal` may not import `Timestamp` — so the first code in the library
to divide by 86 400 is `span`'s, and it reads the number by name,
`NTIME_SECS_PER_DAY`; `cal` never spelled it. And `src/core/limits.npk` said
*"a SECOND literal copy in `cal` or `span` is a finding"*, which the map,
giving both numbers to `cal`, made false of `cal`: the self-check's control
for this check planted `86400i64` in `cal` and expected silence.

**The decision.** *`CONSTANT_OWNER["86400"]` is `core`: the number is spelled
once, in `src/core/limits.npk`, and read by name everywhere — so a literal
86 400 anywhere else in `src/`, `span` included, is a finding. The
self-check's row plants `s / 86400i64` in `span`, which the map refuses,
beside the one copy in `core`, which it permits. S-16 is dated: `span` divides
by the name, a `fixed` the compiler checks against zero at run time —
`DivByZero`, which every importer of `span` owes already — and
`tests/unit/limits_named.npk` holds it to 24 × 60 × 60 on every run. 1 000 000 000 stays `cal`'s: cycle 0.2.3's nanosecond
arithmetic is the first that would divide by it, and that subcycle's checklist
carries the question, to be decided by this reasoning.*

*And what it moves besides:* TM-107 and
`tests/probe/probe11c_import_arm_cost.npk`'s header restated S-16's list as it
stood at cycle 0.0 — `cal` *"divides by 4, 100, 400, 146097, 86400 and
1000000000"* — which TM-163 corrected in S-16 at cycle 0.1.1 and left in both:
`cal` has never divided by 86 400 or 1 000 000 000. The probe's header says
what `cal` divides by, its line count kept, and TM-107 gains a marker; its
four arms stand. Found at planning, by the omission sweep's preview.

*Alternatives declined:* **the map as it was** — it would name as 86 400's
owner a module that never used the number, under a rule and a comment that each
said the map moves when a second module wants it; **`span` the owner** — the
module whose arithmetic it is, but owning it would PERMIT `span` a literal: a
second copy beside `core`'s, the copy the check exists to refuse, which the old
map refused `span` and allowed `cal`; **`span` dividing by the literal
`86400i64`** — S-16 visible at the site, and a second copy of a number the
library publishes by name, `NTIME_SECS_PER_DAY` re-exported; **1 000 000 000
moved too** — nothing divides by it yet, and 0.2.1 handed that question to
0.2.3, whose arithmetic is the first that would.

### TM-224 — the gate is two `sweep` members, each direction handed a walk's value: `every_day_boundary.npk`, both sides of every day boundary in the range, and `every_sampled_second.npk`, every second of 512 days a seeded xorshift chooses; the stage stays whole, and `BUILD.md` B-9 is amended to its measured cost

**2026-10-01, cycle 0.2.2 (the plan's PD-69). Restates `TESTING.md` V-2's row
for the round trip and dates V-16; amends `BUILD.md` B-9.**

**What was found** (`0.2.2.md` §1). A day's first instant is a whole number of
days from the epoch, where a truncating split and a flooring one agree, so a
sweep of first instants alone passes a truncating conversion; its last instant,
before the epoch, is where they part. Measured at `5fbaf4a`: with the floor's
correction deleted, `civil_time` is handed a second of −1 on the range's first
day, and every member of the gate stops at 95, `Unreachable`. On a full
invocation, both legs and compile included, the 44 236 800 round trips cost
15.1 s, the boundary member 5.3 s, and the eight sweeps 43.3 s together — over
B-9's 30 s threshold, and under the 60 s line B-9's note of cycle 0.1.5 drew.
The seed 20 261 001, chosen before any run, gives 512 distinct days, 321 of them
before the epoch, from −9875-01-21 to 9915-10-06, as a transcription of the
generator in Python gives too.

**The decision.** *Two members of `tests/unit/sweep/`. `every_day_boundary.npk`:
every date the leap rule and the month table walk, its first instant and its
last, each from a `Timestamp` built from a COUNT of seconds to its civil reading
and from the walk's civil reading back — 7 304 484 dates.
`every_sampled_second.npk`: 512 days, each `NTIME_DAY_MIN + x mod 7 304 484` of
a 64-bit xorshift — `x ^= x << 13; x ^= x >> 7; x ^= x << 17` — begun at the
seed the file commits, and every second of each walked as an hour, a minute
and a second, both ways — 44 236 800 seconds. Each declares its domain and
prints what it visited (`TESTING.md` V-16), each domain is tagged where the
specifications state it (V-1h), and each direction is held to a value neither
conversion computed (V-4b). The `sweep` stage stays whole on both legs (B-3), as
B-9's note made the default under 60 s; B-9 is amended to that cost, and the
next member that would take the stage past 60 s chooses, measured before it
lands, between its −O2 leg over a sample and its domain split across the two
legs.*

*And what it moves besides:* the stage holds eight members, so two more
statements of what it holds move with them — `BUILD.md` §3's `sweep` row,
*"the exhaustive calendar and zone sweeps"*, restated as `tests/README.md`'s
row is; and `tests/unit/sweep/every_oracle_date.npk`'s note on its `swept`
helper, *"the same helper as the other five members'"*, where the others are
seven. Found by the executing worker's second sweep
(`meta/roadmap/0.2/0.2.2.md`'s execution record).

*Alternatives declined:* **the boundaries as first instants alone** — blind to
the truncation, measured; **the 512 days from Python's `random`, committed as a
fixture** — a generator, a corpus and an exemption for what four lines of the
test say, and the seed is what makes a run reproducible, which it does in the
file; **days at a fixed stride** — the checklist asks for days chosen at random,
and a stride beside the calendar's own cycles, seven days and 146 097, meets the
same shapes of day again and again; **the second member's −O2 leg over a
sample, or its domain split across the legs** — B-9's note made either the
choice past 60 s, and the stage is 43.3 s; **a `nanos` per second** — the
boundary member and the vectors hold the nanoseconds at 0, 1, 500 000 000, 789
000 000 and 999 999 999, and the second's split is what this member is for;
**round trips that build their input from the value under test** — V-4b,
TM-174: they pass two functions that are wrong together.

### TM-225 — `VERIFICATION.md` P-4's stand-in extends to `civil_to_utc`: `tests/unit/civil_to_utc_edges.npk`, both sides of every boundary the conversion decides, the refusing side forged through C-8c's opt-out, and M-7 asserted of every value it returns

**2026-10-01, cycle 0.2.2 (the plan's PD-70). Dates `VERIFICATION.md` P-4 and
§6's row; discharges the item TM-220 added to this cycle.**

**What was found.** A civil reading from `civil_date` and `civil_time` always
converts, so a stand-in built from constructed values alone sees neither of
`civil_to_utc`'s refusals — and measured, `utc_vectors.npk` and both members of
the gate pass a `civil_to_utc` that writes its `Timestamp` as a literal, exit 0
at each, though a forged `nanos` of one second comes back from it denormalised.
Forged as `CALENDAR.md` C-8c's opt-out allows — an unsealed struct of the same
fields written through a `wild` pointer and read back through the sealed type
— a `CivilDate` and a `CivilTime` are 8 bytes each and read back exactly.

**The decision.** *The cross product of six dates — the days before and after
the range forged, its first and last days and the two either side of the epoch
built by `civil_date` — and five times — 00:00:00, one nanosecond past it and
23:59:59.999999999 built by `civil_time`, and 23:59:59 with a `nanos` of one
second and of 2^32 − 1 forged: thirty pairs, 12 accepted and 18 refused, every
verdict written; each accepted value its instant to the nanosecond, and M-7
asserted of it apart from the tables; every forged value read back field by
field first. With `tests/unit/timestamp_construct.npk` and the seal's two
probes, it is P-4's stand-in (P-1b) until 0.2.3's `timestamp_add` joins it.*

*Alternatives declined:* **constructed values only** — blind to the literal,
measured; **the forge as `civil_total_edges.npk`'s, through slices over the
bytes** — an unsealed struct of the same fields says what it writes in one
line, and its field order is read back; **its cases inside
`timestamp_construct.npk`** — that file is the constructor's, with its own
exits and imports; **the refusal's detail asserted** — how a refusal hands back
its `ValueFault` is `OPEN_QUESTIONS.md` O-X8, still open.

### TM-226 — a point on the UTC scale is never "a wall-clock reading" or "a wall-clock time": six sites are reworded and TM-215 and TM-216 marked; "the wall clock" for the system's realtime clock itself, the compiler's word, stays

**2026-10-01, cycle 0.2.2 (the plan's PD-71). Corrects text, and amends no
rule; from cycle 0.2.1's verifier.**

**What was found** (`meta/roadmap/0.2/0.2.2.md` §1). `meta/specs/GLOSSARY.md`
keeps "a wall-clock reading" for a civil reading, one with no zone, and lists
*"wall clock" for `Timestamp`* among the words it does not use: *"a `Timestamp`
is UTC and has no wall; a wall reading is civil"*. Cycle 0.2.1's verifier found
five older sites calling a reading of the system's realtime clock — a point on
the UTC scale — "a wall-clock reading" or "time": the public `README.md`'s
status and its paragraph on the clocks, `src/lib.npk`'s `span` paragraph,
`probe20`'s header (two lines of it), and TM-216.
Measured over the live tree by `git grep -i wall` and by the same pattern read
across line breaks, and over `DECISIONS.md` apart: beyond those five,
`probe03`'s *"Uptime is not wall-clock time"* is the same use, and so is
TM-215's example name, `wall_clock_ns`; and `probe20d`'s header keeps *"the
timeout written against a wall clock"* and goes on *"NTP steps the absolute
scale"*, which makes the wall clock the scale a `Timestamp` is on. Every other
hit is a civil reading in the glossary's own sense, the elapsed time of a run,
or the realtime clock itself in the compiler's word — its runtime's *"Wall
clocks are excluded from the deadline path"* (D-176), quoted in `TIME_MODEL.md`
M-3, `src/span/span.npk` and TM-010, and followed by `HOST.md` H-5,
`SAFETY.md` §1, `OPEN_QUESTIONS.md` O-N2 and this repository's *"a timeout
cannot be written against a wall clock"*.

**The decision.** *A reading of the realtime clock — a point on the UTC scale,
what a `Timestamp` holds — is called that, never "a wall-clock reading" or "a
wall-clock time". The README's status says an `Instant` cannot be converted to
a point on the UTC scale; its paragraph on the clocks names that clock's
reading, so it calls the clock the realtime clock, and gives the compiler's
word for it once; `src/lib.npk` and
`probe20`'s header say a reading of the realtime clock; `probe03` says uptime
is not time since the epoch; and `probe20d` says NTP steps the realtime clock a
`Timestamp` is read from, keeping its first phrase. Each probe keeps its line
count, so no refusal's site moves. TM-215 and TM-216 are settled, and each
gains a marker that reads its words, the text left as written. "The wall clock"
for the realtime clock itself stays where the tree quotes or follows the
compiler: it names a clock, not a `Timestamp`.*

*Alternatives declined:* **"the wall clock" renamed everywhere** — it is the
compiler's word for its own deadline argument, quoted and followed in the
places above, and the glossary's row is about a `Timestamp`, not the clock;
**a glossary row for the clock** — the existing row already excludes what the
six sites did, and a second would state it twice; **TM-215's and TM-216's
words left unmarked** — a settled decision is read for years, and its reader
meets its words before any other site's; **`README.md`'s *"add a duration to a
wall-clock reading"*, in the next paragraph, changed too** — there it is a
civil reading, the glossary's own sense.

# Cycle 0.2.3a — the instruments, ratified 2026-10-01

### TM-227 — `check_check_registry` reads the family's four statements from the tree's text and diffs them as one list, built first; V-1a's three numbers are tagged and held to what it reads

**2026-10-01, cycle 0.2.3a (the plan's PD-72). Discharges TM-201's first
deferral; amends `TESTING.md` §2, V-1a, V-14c and V-14e.**

**What was found** (`meta/roadmap/0.2/0.2.3a.md` §1). TM-201 made the next
subcycle that adds or retires a check build `check_check_registry` first, and
cycle 0.2.3a adds two. It was deferred because §2's table "needed a
machine-readable shape", and measured at planning the table has one already:
every row of the family table names its check first, in backticks, and V-1a's
pending table does the same with the cycle beside it. The harness's two lists
can be read without importing them — Python's own parser reads `LIVE`'s names
and `PENDING`'s entries from `harness/checks.py`, and the calls from
`harness/run.py` — so a scratch tree can plant a drift in any statement. Read
so at the planning commit, the four agreed: 18 rows = 10 in `checks.LIVE` + 4
driven by `run.py` (`check_failsafe_arms`, `check_expect_headers`,
`check_exemptions_live`, `run_defect_corpus`) + 4 pending, the pending table's
names and cycles `checks.PENDING`'s.

**The decision.** *`check_check_registry`, in `checks.LIVE`, reads four
statements from the tree it is pointed at: §2's family table and V-1a's pending
table in `TESTING.md`; `LIVE` and `PENDING` from `harness/checks.py`'s text;
and what `run.py` drives outside step 5 — every call in `harness/run.py` to a
function a row names, or that `checks.py`, `arms.py` or `run.py` defines under
a `check_` name. It fails a row nothing runs, a check that runs with no row, a
check in two statements at once, and a pending check whose name or cycle the
two pending lists disagree about. It is built first, in the commit whose later
steps add `check_no_view_returns` and turn `check_int128_sites` on; the
self-check plants six drifts — one in each of the four statements, a check
stated twice, and a pending check the document calls live — each beside the
consistent family. V-1a's three numbers are tagged — `family_rows`,
`family_live` and `family_pending`, measured from the same reading — so
`check_denominators` holds the rule's arithmetic to the family on every run.
What it cannot see is stated beside it in `checks.py`: a check `run.py` drives
under a name that is neither a row nor a `check_` definition.*

*Alternatives declined:* **`LIVE` and `PENDING` imported** — the check would
read the harness that runs it rather than the tree it is pointed at, and the
self-check could plant a drift in neither without a parameter for each;
**`run.py`'s driven checks declared in a list of their own** — a fifth
statement of the family, one more to drift; **a status column in §2's table**
— the pending table already says which, with the cycle, and is read;
**V-1a's numbers left untagged** — they went stale once inside a cycle, which
is TM-201's argument, and a tag is what holds a number to a measurement here
(TM-142); **which plants commission which check (V-14c) read as a fifth
statement** — that is a property of the self-check's own rows, every one of
which runs, red and green, on every full invocation.

### TM-228 — `check_no_view_returns` is live: S-22's view is a slice of any element, a `cstring`, or a type that holds one — a struct's field, a fixed array's element, a type argument — and `bytes_view`'s exemption is re-derived from its reason on every run
> **TM-239 (2026-10-02, cycle 0.2.4a) adds a shape it did not read:** an optional
> holds what it wraps, and `uint8[]?` and `cstring?` passed the check until
> TM-239 read a `T?` as its `T` (the cycle audit's C4).

**2026-10-01, cycle 0.2.3a (the plan's PD-73). Discharges TM-204; dates
`SAFETY.md` S-22; adds `TESTING.md` §2's row and V-14c's.**

**What was found** (`0.2.3a.md` §1). `src/`'s ten files declare 46 functions,
and one declares a view as its result: `bytes_view`, `uint8[]`, its parameter
`Bytes->`. No struct in `src/` holds a slice or a `cstring` — `Bytes` holds a
`buffer`, which owns, and `Vec` a `wild T->` pointer and a zero-length `string`
array. S-22's sentence names `uint8[]`, and the hazard it guards, a view out of
its owner's frame (O-N9), is every slice's, whatever its element. And cycle
0.2.0b left this check a question: a `#[derive(Copy)]` struct holding a slice
is a legal `Vec` element, so a `Vec` of them hands its caller views
(`0.2.0b.md` §1.5).

**The decision.** *`check_no_view_returns`, in `checks.LIVE`, reads every
function's declared result type in `src/` and fails one that is or holds a
view: a slice — `uint8[]` or any `T[]` — a `cstring`, a struct `src/`
declares with such a field at any depth, a fixed array of one, or a type whose
type argument is one (`Vec<uint8[]>`). A type parameter is no view at its
declaration — `vec_at`'s `T` is its callers' to instantiate — and a pointer is
none: S-22's rule is about slices. Its one exemption, `bytes_view`, is named in
a table beside the reason S-22 gives, and the reason is re-derived on every
run, part by part: the function is declared in `src/core/bytes.npk`, returns a
view, takes a pointer to `Bytes`, which that file declares, and S-22's own text
names it; any part false is a stale exemption, and fails. The table applies to
this repository's tree, and the self-check hands it to scratch trees where one
part at a time is false. The self-check plants five view returns, each beside
the same function returning what owns nothing, and five false parts of the
exemption's reason, each beside a control where all hold. S-22 is dated.*

*Alternatives declined:* **`uint8[]` alone, as S-22's sentence lists it** — an
`int64[]` returned out of its owner's frame is the same hazard, and the rule is
a belt; **a type argument not reached** — a `Vec` of slice-holding structs
hands back views as surely as the struct does, and 0.2.0b handed the question
here; **a type parameter read as a view** — every generic accessor in
`src/core/` would fire, and the instantiation that makes one a view is written
at its caller; **the exemption matched by name** — TM-137: an exemption whose
reason is not re-derived excuses whatever is next given the name; **the
exemption applied to every tree** — a scratch tree holds none of its facts,
and every plant of every other row would be red on it.

### TM-229 — O-X6 is answered: `SPAN_MODEL.md` §5's table is the authority on the `int128` sites, in a column of its own, and N-20 states no count; three rows are marked, `bytes_put_int`'s loop measure among them

**2026-10-01, cycle 0.2.3a (the plan's PD-74). Strikes `OPEN_QUESTIONS.md` O-X6;
amends `SPAN_MODEL.md` N-20 and §5's table; dates `VERIFICATION.md` P-5 and
§6's row.**

**What was found** (`0.2.3a.md` §1). N-20 said the `int128` sites "are exactly
three … named above" from the founding specification, and §5's table marked
one, `period_add`'s nanosecond step; O-X6's recommendation, on file since cycle
0.0.0, was to make the table the authority and drop the count. Measured at
planning, `src/` spells `int128` once, at a site no row named: `bytes_put_int`'s
loop measure, `decreases 0i128 - (x => int128)`, widened at cycle 0.1.0b because
`0i64 - x` overflows at `int64`'s minimum, the one input that function exists to
get right (TM-151). A check written against N-20 as it stood would have been red
on its first run, against code nobody had weighed at §5. `TIME_MODEL.md` M-20
already settles `timestamp_since`: its difference in nanoseconds passes
`int64` beyond ±292 years, so it computes in `int128` and narrows once. And
§5's table named the conversion to a civil reading `timestamp_to_civil`, which
is `timestamp_to_utc` since cycle 0.2.2 (TM-222).

**The decision.** *§5's table carries an `int128` column, **yes** or no, and its
marked rows are the `int128` sites, and no other; N-20 says so and states no
count. Three rows are marked: `timestamp_since` (M-20; written at cycle 0.2.3),
`period_add`'s nanosecond step (marked since the founding table; cycle 0.7),
and a new row, `bytes_put_int`'s loop measure (TM-151) — computed in `int128`
and compared, never narrowed. The count comes out three and is dropped anyway.
P-5's `prove` and the runtime range check are owed where a site narrows, which
the measure does not, and §6's row says so. §5's conversion row names
`timestamp_to_utc`.*

*Alternatives declined:* **the count kept, three rows found to fit it** — O-X6's
own warning, a rule invented to make a count come out right; that it comes out
three today is how a number in a rule goes stale in silence; **the sites
enumerated in N-20's own text** — two lists of one thing; **`bytes_put_int`'s
measure rewritten without `int128`** — a `uint64` measure through the wrapping
`-%` would avoid the type and change code measured right since cycle 0.1.0b to
suit a check; **loop measures exempt from the rule** — a wide type is a wide
type, and the measure is a site somebody reasoned about, which is what a row
records; **the mark read from the Answer cell's words** — "computed in
`int128`" is prose, and a column is a fact.

### TM-230 — `check_int128_sites` is live: it reads §5's `int128` column, finds every `int128` in `src/` by the function it is in, and fails in both directions; a marked function not yet written is named on every run
> **TM-240 (2026-10-02, cycle 0.2.4a) reads one clause of it:** *"finds every
> `int128` in `src/`"* — since TM-240 every integer wider than `int64`, fourteen
> types; an `int256` or a `uint128` intermediate passed it (the cycle audit's
> D1).

**2026-10-01, cycle 0.2.3a (the plan's PD-75). Restates `TESTING.md` §2's row;
moves the check from V-1a's pending table to the family's live half.**

**What was found.** `checks.PENDING` and V-1a's pending table held the check
at cycle 0.2 behind O-X6, which TM-229 answers. A lexical check can place an
`int128` inside a function and no closer — `period_add`'s three rows are steps
of one function — so a site is a function: the first backticked name in a
marked row's Site cell.

**The decision.** *`check_int128_sites`, in `checks.LIVE`, reads §5's marked
rows from `SPAN_MODEL.md` and every `int128` in `src/`'s code, comments and
literals blanked, and fails an `int128` outside every function, one in a
function no marked row names, and a marked function `src/` declares that spells
none. A marked function `src/` does not declare yet is named in the headline on
every run, and not failed: §5 is written ahead of the code it governs, and the
row is how the check is live before its subject is. The self-check plants six
faults — an `int128` in an unmarked function, a mark whose function spells
none, a module-level `int128`, a mark neither yes nor no, a mark naming no
function, and a table with no `int128` column — each beside a control. At its
first run: one `int128`, in `bytes_put_int`, against three marked sites, two
not yet written, `period_add` and `timestamp_since`.*

*Alternatives declined:* **the check pending until `timestamp_since` exists** —
an instrument precedes what it guards (`ROADMAP.md`'s ordering notes), and
`bytes_put_int`'s measure is a subject today; **a site as a line of code** — no
lexical reading can say which of a function's statements is §5's step; **an
unwritten marked function failed** — every row §5 writes ahead of its cycle
would be red; **the tests' `int128` read too** — N-20 is about `src/`, and
`probe02` is a probe of the type itself.

### TM-231 — `check_constants_named` reads a literal as the compiler's lexer does — every base, separator and width, a character literal's code point, and a bound after `..` — and holds its VALUE to the owner map; part E asks the pinned compiler about every spelling
> **Read with TM-265 (2026-10-22, cycle 0.4.0a).** Since compiler `2e1cb4a`
> a numeral's digit run ends in a digit (the compiler's DEF-190, landing 135):
> `86400_i64`, one `_` before the width, is `NITPICK-LEX-003` there, so it is no
> spelling of 86 400 and part E's third half no longer holds it. The reader
> still reads it, which only a refused file can hold. The rule stands; the
> text below is left exactly as written.

**2026-10-01, cycle 0.2.3a (the plan's PD-76). Amends `harness/checks.py`'s
`check_constants_named` and `TESTING.md` §2's row; extends `TESTING.md` V-1k's
re-read and V-14c's part E row.**

**What was found** (`0.2.3a.md` §1). The check read a literal with one
pattern — four or more decimal digits not after a letter, a digit, `_` or `.`
— and compared the digits as text. The compiler's lexer reads more
(`LEXICAL_REFERENCE.md` §6.2, and its code at `5fbaf4a`: `lexer.npk`'s
`lexer_next`, `numeric.npk`'s `num_scan`, `num_width.npk`'s `num_width_of`):
one run of letters, digits and `_` from a decimal digit; the longest of
thirty-seven width suffixes; a base suffix, `hex`, `bin`, `oct` and the
balanced `t`, `ter`, `tri` and `n`, `non`; `_` dropped wherever it stands;
and a character literal is a numeric token whose value is its code point.
Measured at `5fbaf4a`, every spelling below compiles, links and runs on both
legs with its value as written — and planted one at a time in
`src/span/span.npk`, sixteen spellings of 86 400 or 1 000 000 000 passed the
check: `86_400i64`, `86__400i64`, `086400i64`, `15180hexi64`,
`10101000110000000bini64`, `250600octi64`, `1111TTTT000ti64`, `142dc0ni64`,
`('\u{15180}' => int64)`, `1_000_000_000i64`, `01000000000i64`,
`3B9ACA00hexi64`, `7346545000octi64`, the binary spelling of 1 000 000 000, and
`86400i64` as a bound after `..` and after `...`. The other way, `86400hexi64`
— 549 888 — and the string `"86400"` were each a finding. A width past `u64`
and a literal left of a comparison — two that `nitpick-regex`'s check of the
same name passed, measured at its own cycle 0.1.4's planning — this one saw.
Read with the new reader, `src/` and `tests/` hold 114 285 numeric literals
and every one is readable.

**The decision.** *The check reads every numeric literal in a file as the
lexer does — a token from a decimal digit through letters, digits and `_`, a
float when a `.` and a digit follow — and an integer's VALUE as `num_scan`
does: the longest width suffix, then the base suffix, `_` dropped, the digits
read in the base, balanced bases with their negative digits; and a character
literal's value as its code point. The owner map is keyed by value: a literal
is a copy of an owned number when its value, or its negation, is one. Comments
and every other literal are blanked first, so a number in a string's text is
nothing, as to the compiler. A float is read by its extent and not evaluated,
and a token the lexer refuses is not evaluated either; each is a finding by
its text, never passed. The self-check plants fifteen rows — each class of
spelling beside the same spelling one higher, the hex and string controls the
other way round, and an unreadable token — and part E's third half compiles one
program of every spelling against the plain decimal it must equal, run to 0 by
the pinned compiler while the reader reads each the same. `TESTING.md` V-1k's
re-read at an adoption takes in `numeric.npk` and `num_width.npk`.*

*Alternatives declined:* **`_` added to the old pattern** — the measured case
alone, leaving the bases, the leading zero, the character literal and the
range bound as blind as before; **the reader in `harness/lexical.py`** — that
module finds the spans that are not code and nothing else, and it is
`nitpick-regex`'s reader ported statement for statement, which one check's
number reading would end; **`nitpick-regex`'s reader as it stands** — it reads
a literal beside a comparison, its check's subject, and this check's subject is
every literal; **floats evaluated by their text** — no float is written here,
none can be compiled at the pin to say what the compiler reads, and reporting
one asks the question when the first is written; **digit strings kept as the
map's keys** — `86400hexi64` is no copy of 86 400, and `15180hexi64` is one;
**Python's `int()` left to drop the separators** — it accepts `1_000_000` and
refuses `86__400`, which the compiler accepts: the row for two together is the
one that sees the difference.

### TM-232 — `check_constants_named`'s owner of 1 000 000 000 is `core` alone, by TM-223's reasoning, once the check reads it in every spelling; `SAFETY.md` S-16 moves with the map
> **TM-238 (2026-10-02, cycle 0.2.4a) reads one clause of it:** *"spelled once, in
> `src/core/limits.npk`"* — the check held it to the module `core` until TM-238
> held it to the file (the cycle audit's C3).

**2026-10-01, cycle 0.2.3a (the plan's PD-77). Amends `harness/checks.py`'s
`CONSTANT_OWNER` and the self-check's row for it; dates `SAFETY.md` S-16 and
`TESTING.md` §2's row; corrects `src/core/limits.npk`'s comment. It supersedes
TM-223 in part.**

**What was found.** TM-223 left 1 000 000 000 `cal`'s, for cycle 0.2.3's
nanosecond arithmetic to decide by TM-223's reasoning. Measured at planning,
`src/` spells it once, in `src/core/limits.npk` (`NTIME_NANOS_PER_SEC`); `cal`
reads it by name, its nanosecond bound `NTIME_NANOS_PER_SEC - 1i64`; and so
does `span`, `timestamp_of`'s `NanoRange` check — so every module reads it by
name, as 86 400 is read since cycle 0.2.2. And until TM-231 a copy spelled
`1_000_000_000i64` would have passed the check in any module.

**The decision.** *`CONSTANT_OWNER[1000000000]` is `core`: the number is
spelled once, in `src/core/limits.npk`, and read by name everywhere, so a
literal 1 000 000 000 anywhere else in `src/` — in any spelling the compiler
reads, since TM-231 — is a finding, `cal` and `span` included. It moves in the
commit after the reader's first step, never before it. The self-check's row
plants `1_000_000_000i64` in `cal`, the old owner, beside the one copy in
`core`. S-16 is dated, and TM-223's clause that kept the number `cal`'s is
marked.*

*Alternatives declined:* **`cal` the owner still** — it would permit `cal` a
second copy beside `core`'s, the copy the check exists to refuse, in a module
that reads the name; **`span` the owner** — its nanosecond arithmetic at cycle
0.2.3 is the most it will hold, and owning the number would permit it a literal,
TM-223's reason against `span` for 86 400; **the owner moved before the reader**
— the move's whole worth is that every copy outside `core` is refused, and
before TM-231 a separated copy passed in any module.

# Cycle 0.2.3 — the `Duration` interop, ratified 2026-10-01

### TM-233 — `ntime`'s four `Duration` constructors are one line each over the prelude's `duration_secs`, `never fails`, the prelude's trap their range check; `duration_days` is exactly 86 400 × 10⁹ nanoseconds and not a calendar day

**2026-10-01, cycle 0.2.3 (the plan's PD-78). Implements `SPAN_MODEL.md` N-2 and
§5's first row as written, and dates N-2.**

**What was found** (`meta/roadmap/0.2/0.2.3.md` §1). Measured at `5fbaf4a`:
`raw duration_secs(n * k)` compiles in a `never fails` function of `span`, and
a root importing it owes `span`'s eleven identities still. Each constructor's
largest argument is `int64`'s maximum nanoseconds over its unit's, truncated
— 153 722 867 minutes, 2 562 047 hours, 106 751 days, 15 250 weeks — and its
smallest the negation; a day one past either end traps `IntOverflow` (exit 93)
on both legs, in the prelude's multiplication by 10⁹. A constructor that wraps
with `*%` where the prelude would trap passes every value inside the range and
fails only a test of the trap; one whose day is a second short fails both.

**The decision.** *`duration_mins(m)`, `duration_hours(h)`, `duration_days(d)`
and `duration_weeks(w)`, in `src/span/span.npk`, public: each `pass raw
duration_secs(...)` of its argument times the unit's seconds — 60, 3 600,
`NTIME_SECS_PER_DAY` read by name, and 7 × that — so every multiplication is
`int64`'s and the trap past `Duration`'s range is the range check, as the
prelude's own constructors' is. `duration_days` is documented where it is
written as exactly 86 400 × 10⁹ nanoseconds and NOT a calendar day.
`tests/unit/duration_ctors.npk` holds every argument the hours', the days' and
the weeks' ranges hold, and every 262nd of the minutes' — a stride that
divides their span, so both ends are visited — to the product computed in
`int128`, and `duration_days_past_max.npk` and `duration_days_past_min.npk`
assert the trap one past a day's two ends.*

*Alternatives declined:* **fallible constructors with a range check of their
own** — N-2 and §5 make them `never fails` with the trap as the check, as the
prelude's are, and a `Result` there would cost every deadline a test; **the
week through `duration_days(w * 7)`** — the same multiplication, one call
deeper; **the literal 604 800** — 86 400 by name and a seven say what a week
is; **a private helper for the four** — one line each is the helper; **a test
of every minute** — 307 445 735 of them, where a stride that divides the span
visits both ends and every factor error shows at all of them; **the trap
asserted for all four** — it is the prelude's multiplication, the same
instruction for each, and two programs assert it at a day's two ends.

### TM-234 — `timestamp_add` splits the `Duration` by the truncating `/` and `%`, re-establishes M-7 with one borrow or one carry, and builds its answer through `timestamp_of`, whose range check it relays: `ETimeValue`, `YearRange`
> **SUPERSEDED IN PART by TM-241 (2026-10-02, cycle 0.2.4b).** Its *"a
> `Timestamp` forged through the opt-out is answered with a `Timestamp` or
> refused, whatever it holds, because `timestamp_of` builds every answer"*: a
> forged `secs` within 292 years of either end of `int64` trapped in the add,
> the borrow or the carry before `timestamp_of` ran (the cycle audit's C1), and
> TM-241's operand check is what makes the sentence true. And its *"nine
> orders of magnitude"*, which is seven for the seconds and none for a forged
> operand (K1). The rest stands as decided.

**2026-10-01, cycle 0.2.3 (the plan's PD-79). Implements `TIME_MODEL.md` §9's
row and dates M-7; dates `SPAN_MODEL.md` §5's second row and `SAFETY.md`
S-12.**

**What was found** (`0.2.3.md` §1). `/` and `%` truncate toward zero at the pin
(`probe07`), so `d.ns % 10⁹` keeps `d`'s sign and lies in (−10⁹, 10⁹); added
to a `nanos` in [0, 10⁹) the sum lies in (−10⁹, 2 × 10⁹), so one borrow or one
carry, never two, puts it back in [0, 10⁹). A `Duration` moves the seconds by
at most 9 223 372 037, so no sum of a constructed `Timestamp`'s seconds can
leave `int64`. And `SPAN_MODEL.md` §5 and `SAFETY.md` S-12 name `Overflow`
for this function's refusal, where the check that refuses is
`timestamp_of`'s, which names a `secs` outside the range `YearRange`.

**The decision.** *`pub func:timestamp_add = Timestamp(Timestamp:t, Duration:d)`,
fallible: `t.secs + d.ns / NTIME_NANOS_PER_SEC` and `t.nanos + d.ns %
NTIME_NANOS_PER_SEC`, then a borrow when the nanoseconds are negative or a
carry when they reach a second, then `relay timestamp_of(secs, nanos)`. The
range check is the constructor's, so a sum outside the range is `ETimeValue`
and the detail it would carry, when `OPEN_QUESTIONS.md` O-X8 delivers one, is
`YearRange` — the range's own name for a `secs` outside it; `Overflow` is
`timestamp_since`'s, where `Duration` cannot hold the answer. §5's row and
S-12's example are dated to say so. A `Timestamp` forged through the opt-out
is answered with a `Timestamp` or refused, whatever it holds, because
`timestamp_of` builds every answer.*

*Alternatives declined:* **a range check of its own before the constructor's**
— two checks, the second dead for every constructed input, and a case guarded
twice cannot be reddened by one edit; **writing its own `Timestamp` literal** —
`span` may, and a forged `nanos` past two seconds would come back denormalised,
behind a range check of its own or not: P-4's stand-in sees it, measured
(TM-235); **the sum in `int128`** — it fits
`int64` by nine orders of magnitude; **saturating at the range's ends** —
S-12: a caller is answered, not clamped; **`never fails`, the trap the check**
— a sum outside the range is a caller's input, S-12's case, not the
constructors' D-210 range; **`Overflow` kept as the detail** — the refusal is
the constructor's, and a detail its own check does not give would be a second
reading of one fact.

### TM-235 — `VERIFICATION.md` P-4's stand-in extends to `timestamp_add`: a seeded sequence of a hundred thousand additions held to an `int128` count of nanoseconds, forged inputs answered with a `Timestamp` or refused, and both sides of every boundary it decides; P-3's sample restated as the function is written
> **SUPERSEDED IN PART by TM-244 (2026-10-02, cycle 0.2.4b).** P-3's restated
> sample's `answer` for `result`: a live `ensures` takes `result`, and `answer`
> is `NITPICK-RESOLVE-002` (the cycle audit's C5). And TM-241 makes its *"the
> function answers whatever it is handed"* true, which it was not of a forged
> `secs` near `int64`'s ends (C1). The rest stands as decided.

**2026-10-01, cycle 0.2.3 (the plan's PD-80). Dates `VERIFICATION.md` P-4 and
§6's row; restates P-3's `timestamp_add` sample; discharges the item TM-220
added to this cycle.**

**What was found** (`0.2.3.md` §1). `timestamp_add` is the first operation
that must re-establish M-7 rather than refuse it. A sequence from the epoch,
its `Duration`s from a 64-bit xorshift begun at 20 261 001 — every odd step
over the whole of `int64`, every even step within a second either way — runs
100 000 steps and, transcribed in Python, answers 99 511 and refuses 489, 206
above the range and 283 below, with 24 896 carries and 24 971 borrows. Each
section of the test sees what the others cannot: the sequence a borrow or a
carry deleted or keeping its second; the forged a `timestamp_add` that checks
the range itself and writes its own literal, or a `timestamp_of` whose `nanos`
check is gone; the written the edges no random step lands on. And P-3's sample
named `SECS_MIN` and
`SECS_MAX`, which `src/core/limits.npk` spells `NTIME_SECS_MIN` and
`NTIME_SECS_MAX` (`BUILD.md` B-15), wrote the reserved `result` (TM-130), and
put a `requires` on `t`.

**The decision.** *`tests/unit/timestamp_add_edges.npk`: the sequence first,
each answer held to the `int128` sum of its nanoseconds and its refusal to that
sum's place outside the range, and the counts and the last `Timestamp` to the
transcription; then four `Timestamp`s forged through `wild` storage — a `nanos`
of a second and a half, one of 2^32 − 1, and a second past the range, moved
back into it and not — each answered, if at all, with a `Timestamp`; then the
written cases, both sides of the range's two edges by a nanosecond, a second
and a `Duration` at its end, and a carry and a borrow each way. M-7 and M-8 are
asked of every answer, apart from every table. With `timestamp_construct.npk`,
`civil_to_utc_edges.npk` and the seal's two probes it is P-4's stand-in (P-1b).
P-3's sample for `timestamp_add` is restated: the limits' names, `answer`, and
no `requires` — P-1b puts none on an argument a caller supplies, and the
function answers whatever it is handed; both `ensures` are comments at the
function.*

*Alternatives declined:* **written cases only** — they cannot ask whether a
sequence keeps M-7, which is P-4's own words; **constructed inputs only** — a
`timestamp_add` that checks the range itself and writes its own literal passes
every constructed input, measured, and only a forged `nanos` past two seconds
shows it; **the forged
cases' verdicts asserted** — what a forged input should give is no rule's; the
rule is that an answer is a `Timestamp`; **a sweep member** — the sequence is a
sample of a space no walk exhausts, and costs well under a second; **P-3's
`requires` kept** — a contract the function does not need, on an argument a
caller supplies.

### TM-236 — `timestamp_since(later, earlier)` computes the difference in `int128`, refuses it past `Duration`'s two ends with `ETimeValue`, and narrows once; the ends are named in `src/core/limits.npk`, `NTIME_DURATION_NS_MAX` and `NTIME_DURATION_NS_MIN`, and the test takes each exactly, from both sides

**2026-10-01, cycle 0.2.3 (the plan's PD-81). Implements `TIME_MODEL.md` M-18 and
M-20 and §9's row; dates M-18 and `VERIFICATION.md` P-5; the umbrella
re-exports the two ends.**

**What was found** (`0.2.3.md` §1). The seconds of two `Timestamp`s differ by
at most 631 107 417 599, and times 10⁹ that is 6.3 × 10²⁰, past `int64`'s
9.2 × 10¹⁸: the difference is computed in `int128` by M-20. At the pin an
`int128` multiplication is inline — `llvm.smul.with.overflow.i128` in the IR,
and no call to `__muloti4`, which `npkrt.o` does not define — and `int128`
holds the difference of any two `int64`s times 10⁹, so even a forged pair
cannot overflow it. `Duration`'s range is `int64`'s: 9 223 372 036 s and
854 775 807 ns above, −9 223 372 037 s and 145 224 192 ns below. Computed in
`int64`, the same difference traps `IntOverflow` at the first pair past ±292
years, measured. `(0i64 - 9223372036854775807i64) - 1i64` is a `fixed` the
compiler folds and holds exactly.

**The decision.** *`pub func:timestamp_since = Duration(Timestamp:later,
Timestamp:earlier)`, fallible: `(later.secs − earlier.secs) × 10⁹ + (later.nanos
− earlier.nanos)` in `int128`, refused with `ETimeValue` — `Overflow`, M-18 —
above `NTIME_DURATION_NS_MAX` or below `NTIME_DURATION_NS_MIN`, then narrowed
once, `=>!`, with P-5's `prove` as a comment before it. The two ends are
`src/core/limits.npk`'s, public as every bound there is, and
`tests/unit/limits_named.npk` holds them to `int64`'s own. The difference is
nominal, the scale's, not elapsed SI time (M-12, `GLOSSARY.md`).
`tests/unit/timestamp_since_edges.npk`: a hundred thousand seeded pairs within
six hundred years of each other, each held to the `int128` difference and
added back by `timestamp_add`; each end, computed from `int64`'s bit pattern,
from four earlier readings, answered exactly and refused a nanosecond further;
and two forged pairs, answered or refused, never trapped.*

*Alternatives declined:* **`int64` arithmetic behind a seconds pre-check** —
M-20 says `int128`, and the pre-check must split the minimum, where the seconds
times 10⁹ overflow on their own; **the seconds compared alone** — wrong by up
to a second at each end, the cycle README's watch-for; **saturating at an end**
— M-18 forbids it; **`never fails`, the trap the check** — S-12: a caller's
input is answered; **the ends spelled in place, `(1i128 << 63i128) - 1i128`** —
every bound this library checks against is named in `limits.npk` with the rule
that set it, and public for a caller checking first; **a `Period` answer past
the range** — that is `timestamp_until`'s question (TM-237).

### TM-237 — `timestamp_until` moves to cycle 0.7.3, beside `date_until`: whole months and years are `Period` addition's clamped steps, and `Period` is cycle 0.7.0's

**2026-10-01, cycle 0.2.3 (the plan's PD-82). Dates `TIME_MODEL.md` M-19 and §9's
row; moves cycle 0.2's README item to cycle 0.7's, and dates `ROADMAP.md`'s
cycle 0.2 paragraph.**

**What was found** (`0.2.3.md` §1). M-19 makes `timestamp_until(a, b, unit)`
the calendar-scale answer in whole days, months or years, and §9 returns a
`Period`. `Period` is cycle 0.7.0's — its fields, its negation, N-5's refusal
to normalise across units — and a whole month between two readings is defined
by `Period` addition's month step, which clamps the day (N-8, N-9), and is
N-15's `until` question, cycle 0.7.3's `date_until`. Written here, the function
would declare `Period` five cycles early and implement a clamped month step
`period_add` would then have to agree with.

**The decision.** *`timestamp_until` is cycle 0.7.3's, an item of its own in
that cycle's checklist beside `date_until` — the same question asked of two
readings in UTC — and no subcycle of cycle 0.2 writes it. M-19 and §9's row are
dated; `ROADMAP.md`'s cycle 0.2 paragraph and cycle 0.2's README record the
move. Until then `timestamp_since`'s refusal past ±292 years points a caller at
a function to come.*

*Alternatives declined:* **written here, with `Period` declared early** — the
type's design is cycle 0.7.0's, and a public name is a major version to take
away (TM-013); **an `int64` count of whole units instead of a `Period`** — not
M-19's answer, and a public name cycle 0.7 would replace; **whole days only,
now** — one function's units split between cycle 0.2 and cycle 0.7.

# Cycle 0.2.4a — the cycle audit's instruments, ratified 2026-10-02

Three decisions, drafted at planning (`meta/roadmap/0.2/0.2.4a.md` §2, PD-83 …
PD-85, in that order) from the cycle audit's C3, C8, C4 and D1 (the workbench's
`meta/audits/nitpick-time-0.2-2026-10-02.md`), each measured at compiler
`5fbaf4a` and each a harness change with its self-check plants. `src/` changes
in three comments: `limits.npk`'s header, `core.npk`'s and one in `bytes.npk`.

### TM-238 — `check_constants_named` holds what its row says: an owned number to its owner's PLACE, `core`'s being `src/core/limits.npk` alone, and every bound that file declares by its VALUE, the small structural values excepted

**2026-10-02, cycle 0.2.4a (the plan's PD-83) — the cycle audit's C3 and C8.
Restates `TESTING.md` §2's row; dates `SAFETY.md` S-16; reads one clause of
TM-223 and of TM-232.**

**What was found** (`0.2.4a.md` §1). Two gaps between the row and the
mechanism, each measured. **The exemption was the MODULE**,
`if mod not in (owner, "core")`, where TM-223, TM-232 and S-16 say the one copy
of 86 400 and of 1 000 000 000 is `src/core/limits.npk`'s: `86400i64` and
`1_000_000_000i64` planted in `src/core/bytes.npk` were 0 findings, the count
of owned occurrences going from 7 to 9, while the same `86400i64` in `span` is
a finding. **And "no bound outside `src/core/limits.npk`" was read as no bound
DECLARED outside**: `timestamp_of` comparing against `253402300799i64` in place
of `NTIME_SECS_MAX` was 0 findings. Measured as well: no literal in `src/`
outside `limits.npk` equals a bound's value today, so the tree does not move.

**The decision.** *The owner map names a PLACE: a `core` number is
`src/core/limits.npk`'s alone, and a `cal` number is `src/cal/`'s; a copy
anywhere else in `src/` is a finding, and for a `core` number the finding names
the name `limits.npk` gives it. And the VALUE of every bound `limits.npk`
declares — its initializer evaluated, so the folded `NTIME_DURATION_NS_MIN` is
−2⁶³ and never the `0` and the `1` it is written with — belongs to that file: a
literal of that value anywhere else in `src/`, negated or not, in any spelling
the compiler's lexer reads (TM-231), is a finding, which names every bound with
that value — `NTIME_YEAR_MIN` and `NTIME_YEAR_MAX` share 9999, and a literal
does not say which it meant; a bound whose initializer
the check cannot evaluate is a finding; and a value in `nitpick-regex`'s
`_SMALL` set (its RX-062) — the small numbers that are structure as often as
policy, a bit width, a byte, an alignment — is not keyed, which today excepts
`NTIME_PARSE_MAX`'s 128 alone, and the headline names it. Six self-check plants,
each red against the check before this decision.*

*Alternatives declined:* **the row restated to "no bound DECLARED outside"** —
the audit's alternative for C8: true, and it protects nothing the declaration
check did not, while a bound written inline is what the row was written
against; **every bound's value keyed, the small ones included** — 128 is a
bound here and structure everywhere else, and a check that fires on every
byte mask is a check that gets switched off; **a small set of this library's
own** — two libraries disagreeing on what "small" means is the C8 finding's own
shape; **comparisons only, as `nitpick-regex`'s check reads** — a bound is spent
at a comparison, and as a loop's limit, and in arithmetic: the value is the
fact wherever it stands; **S-16, TM-223 and TM-232 restated to say "the
module"** — the audit's alternative for C3: `core` holds bytes, vectors and the
limits, and a magic number in `bytes.npk` is the second copy S-16 is about.

### TM-239 — `check_no_view_returns` reads an optional as what it holds: a `T?` is a view when its `T` is

**2026-10-02, cycle 0.2.4a (the plan's PD-84) — the cycle audit's C4. Restates
`TESTING.md` §2's row; dates `SAFETY.md` S-22; reads one clause of TM-228.**

**What was found** (`0.2.4a.md` §1). `func:first_word = uint8[]?(uint8[]:src)
never fails { if (src.len == 0i64) { pass NIL; } pass src; };` compiles in a
consumer at the pin and hands back a view of its parameter when it is not
`NIL`; planted in `src/core/bytes.npk` beside a `uint8[]` twin, the check
reported the twin alone — `_SLICE` anchors on `[]$` and `cstring` is matched
exactly, so `uint8[]?` and `cstring?` both passed. "The rest, or none" is the
result cycle 0.4's parsers are likeliest to want first.

**The decision.** *A result type ending `?` is read as the type it wraps, at any
depth the check already reads — a field, an element, a type argument — so
`uint8[]?`, `cstring?` and `Vec<uint8[]?>` are views and `int64?` is not. Two
plants, `uint8[]?` and `cstring?`, each beside the same function returning
`int64?`.*

*Alternatives declined:* **an optional read as a view whatever it wraps** —
`int64?` owns nothing and points at nothing; **a list of wrapper spellings
(`?`, `Result<…>`, …)** — a `Result<T>` is a type argument, which the check has
read since TM-228, and `?` is the one suffix that wraps; **leaving the check and
naming the gap in S-22** — the parsers that would meet the gap are the next
code this check exists for (TM-204).

### TM-240 — `check_int128_sites` reads every integer wider than `int64`, not `int128` alone; `TESTING.md` V-1 says what the check guards, and what no check does
> **And TM-251 (2026-10-08, cycle 0.3.1) answers what the note below holds
> open:** a second check, `check_wide_types`, reads every wide type in
> `npkc`'s emission, so a wide value no width is spelled for is held to §5's
> sites too.
>
> **TM-246 (2026-10-08, cycle 0.3.0) reads one clause of it:** *"The check reads
> all fourteen"* — by a type's name; since TM-246 a numeric literal whose width
> suffix is one of the fourteen as well, because `(3i256 * 5i256) =>! int64`, a
> computation of literals alone, named no type and passed it (the item cycle
> 0.2's close deferred).
>
> **And corrected 2026-10-08 at cycle 0.3.0, by its verification — a dated
> note, no new decision.** Its *"`check_int128_sites` guards that every wide
> intermediate is at a site §5 states the answer for"* holds of every wide type
> or literal SPELLED in `src/`, and not of a wide value no width is spelled
> for: a call's result, multiplied in a function §5 does not mark, passes the
> check, and passed it when this was decided (TM-246's note has the plant).
> `TESTING.md` V-1 is dated to say so, and `meta/OPEN_QUESTIONS.md` O-X11 holds
> the hole, dormant. The decision stands as decided.

**2026-10-02, cycle 0.2.4a (the plan's PD-85) — the cycle audit's D1. Restates
`TESTING.md` §2's row and V-1; dates `SPAN_MODEL.md` N-20; reads one clause of
TM-230.**

**What was found** (`0.2.4a.md` §1). Two `span` functions appended in a scratch
copy, one computing in `int256` and one in `uint128`, each narrowed by a bare
`=>! int64`: every live tree check was silent on both, and the `int256` one
compiles and runs at the pin; the same function in `int128` is red. N-20's
reason — a wide type used casually is one nobody reasons about — is the reason
for every width past 64 bits, and the language has fourteen (the compiler's
`TYPE_REFERENCE.md` §4 at the pin): `int128` … `int4096`, `uint128` …
`uint4096`, `tbb128` and `tbb256`. And V-1 credits the check with guarding
"that its arithmetic does not silently overflow", which no lexical check of
where a type appears can do: `src/`'s twenty `=>!` are each after a range check
or at a pointer or by construction in range, by reading (`0.2.4a.md` §1), and
nothing checks that they stay so.

**The decision.** *The check reads all fourteen: any of them in `src/` outside a
function §5 marks **yes** is a finding, as `int128` was, and a marked function
that spells none of them is the stale mark it was. §5's column keeps its name —
`int128` is the one width this library computes in — and N-20 is dated to say
the rule is every width past `int64`. V-1 is restated: `check_int128_sites`
guards that every wide intermediate is at a site §5 states the answer for, and
the claim that the library's arithmetic does not silently overflow rests on the
language — a plain `+`, `-` or `*` traps (D-210) — and on S-15b's range check
before every `=>!`, which is review's and the edge tests', not any check's. Two
plants, an `int256` and a `uint128`, each beside the same function marked.*

*Alternatives declined:* **N-20 restated to `int128` alone** — the audit's
alternative: the reason does not stop at 128 bits, and a check narrower than
its rule's reason is the shape this repository keeps finding; **a check that
every `=>!` follows its range check** — the guard is a comparison on the same
path, which a lexical check cannot place, and a check that guessed would be
believed; **a check for the wrapping operators `+%`, `-%` and `*%`** — none is
in `src/`, measured, and none was asked for; V-1 now says what nothing checks,
so the next reader knows where the line is.

# Cycle 0.2.4b — the cycle audit's library findings, ratified 2026-10-02

Five decisions, drafted at planning (`meta/roadmap/0.2/0.2.4b.md` §2, PD-86 …
PD-90, in that order) from the cycle audit's C1, C2, C5, C6, C7, D2 and S2, with
K1 and K6 and the stale S1 (the workbench's
`meta/audits/nitpick-time-0.2-2026-10-02.md`), each measured at compiler
`5fbaf4a`.

### TM-241 — `timestamp_add` checks its operand's seconds against the range before it adds, as `SAFETY.md` S-12 asks, so it answers or refuses whatever it is handed and traps on nothing
> **Corrected 2026-10-02 at cycle 0.2.4, cycle 0.2's close — a dated note, no new
> decision.** Its *"every forged `secs` within 9 223 372 037 seconds of either end
> of `int64` traps for some `Duration`"* reads *"less than 9 223 372 037
> seconds"*. Measured on the code before it, a forged `secs` trapped up to a
> distance of 9 223 372 036 from an end and never at 9 223 372 037, where the add
> and its carry or borrow land on the end itself and `timestamp_of` refuses: the
> cases of `0.2.4b.md` §1.1, 93 at the one distance and refused at the other.
> Found by 0.2.4b's verifier. The decision stands as decided.

**2026-10-02, cycle 0.2.4b (the plan's PD-86) — the cycle audit's C1 and K1. It
supersedes TM-234 in part. Dates `SAFETY.md` S-12, `SPAN_MODEL.md` §5's
`timestamp_add` row and `VERIFICATION.md` P-3's and P-4's notes; extends
`tests/unit/timestamp_add_edges.npk`.**

**What was found** (`0.2.4b.md` §1). TM-234 checked the SUM, through
`timestamp_of`, and never the operand, and said a forged `Timestamp` is
answered or refused *"whatever it holds, because `timestamp_of` builds every
answer"*. Measured on both legs, forged through `wild` storage as the test
forges: `int64`'s largest `secs` plus a second traps `IntOverflow` in the add
(exit 93), the same `secs` with 999 999 999 nanoseconds plus a nanosecond traps
in the carry, and `int64`'s smallest less a nanosecond in the borrow; every
forged `secs` within 9 223 372 037 seconds of either end of `int64` traps for
some `Duration`, and no other `secs` traps for any. The three with a zero
`Duration` are refused. Only `wild` storage makes such a value — a constructed
`Timestamp`'s seconds lie within 3.8 × 10¹¹ of the epoch, and `5i128 =>!
Timestamp` is `NITPICK-TYPE-032` — and the trap is loud. But S-12 already says
*"every arithmetic entry point checks its operands against the supported range
and returns the error; the trap remains as the belt"*, and `CALENDAR.md` C-8c
says to write downstream functions total where they can be. And TM-234's
*"it fits `int64` by nine orders of magnitude"* is the nanoseconds' margin; the
seconds' is seven, and a forged operand's none (K1).

**The decision.** *`timestamp_add` refuses a `t.secs` below `NTIME_SECS_MIN` or
above `NTIME_SECS_MAX` with `ETimeValue` — `YearRange`, `timestamp_of`'s own
answer for that `secs` — before any arithmetic. After those two lines the
seconds stay within 3.9 × 10¹¹ of the epoch through the add, the borrow and the
carry, so the function traps on nothing, whatever it is handed, and `timestamp_of`
still builds every answer and checks the sum. `tests/unit/timestamp_add_edges.npk`
forges the three: each refused, never trapped; with either line deleted, the
test exits 93 on both legs. The forged second past the range, moved back into
it, is refused now where it was answered — either is an answer, which is all
the test asks. TM-234 is superseded in part: its sentence that a forged
`Timestamp` is answered or refused because `timestamp_of` builds every answer,
and its "nine orders of magnitude", which is seven for the seconds and none for
a forged operand; the rest stands as decided.*

*Alternatives declined:* **the claim narrowed instead** — that a forged
`Timestamp` near `int64`'s ends traps — the audit's alternative: S-12 asks for
the operand check, C-8c for totality where it costs nothing, and both siblings
are total over forged input already, `timestamp_since` by its `int128` (TM-236)
and `civil_to_utc` by its narrow operands; **TM-234's declined "range check of
its own"** — that was a second check of the SUM, dead for every input; this one
is the OPERAND's, and one edit reddens it: delete either line and the forged
cases trap; **the arithmetic in `int128`** — a wider sum to make a forged
`secs` fit, where a narrower operand makes every `secs` fit; **a `requires` on
`t`** — P-1b puts none on an argument a caller supplies, and a live one would
trap where S-12 asks for an answer.

### TM-242 — `instant_since` computes the difference in `int128` and refuses it past `Duration`'s range, as M-20 and S-12 ask, and `SPAN_MODEL.md` §5 enumerates every site it says it does

**2026-10-02, cycle 0.2.4b (the plan's PD-87) — the cycle audit's C6, C7 and S1.
Dates `TIME_MODEL.md` M-4 and §9's `instant_since` row, `SAFETY.md` S-12 and
`VERIFICATION.md` §6; adds six rows to `SPAN_MODEL.md` §5; adds
`tests/unit/instant_since_edges.npk`. Reads one clause of TM-216.**

**What was found** (`0.2.4b.md` §1). `instant_since(instant_of(int64 max,
Monotonic), instant_of(-1, Monotonic))` exits 93 on both legs, and the pair
(max, 0) is answered exactly: the subtraction was `int64`'s. M-4's footnote —
*"cannot overflow in practice — the monotonic clock's origin is the boot"* —
was written when `instant_since` was `never fails`; TM-216 made it fallible and
`instant_of` public over any `int64`, and did not revisit the overflow. M-20
already says internal arithmetic that could exceed `int64` nanoseconds computes
in `int128`. And §5 says *"every site is enumerated"* while six sites written in
cycle 0.2 have no row: `instant_since`, `instant_add`, `civil_to_utc`, and
`duration_mins`, `duration_hours` and `duration_weeks` beside the one
`duration_days` row. TM-216 and `span.npk` cite §8 for `instant_add`'s trap,
whose table has no `Instant` row; it is §9's (S1).

**The decision.** *`instant_since` computes `later.ns − earlier.ns` in `int128`,
refuses it above `NTIME_DURATION_NS_MAX` or below `NTIME_DURATION_NS_MIN` with
`ETimeValue` — `Overflow`, as `timestamp_since`'s refusal is — and narrows once,
P-5's `prove` a comment before the narrowing; §5 gains its row, marked `int128`,
which `check_int128_sites` holds it to. `instant_add` stays `never fails`, its
trap the range check: a deadline computed from it needs no test, which is why it
traps and `instant_since`, already fallible, refuses — and S-12 names the
`never fails` arithmetic whose trap is its range check by decision, this one and
the four `Duration` constructors (TM-233), as its exceptions. §5 gains the six
rows, `instant_since`'s marked and five not. `tests/unit/instant_since_edges.npk`
takes `Duration`'s two ends from both sides, from three pairs each, and refuses
the readings furthest apart; computed in `int64` it exits 93.*

*Alternatives declined:* **the trap stated instead** — in M-4, in §9's row and as
an exception to S-12, for symmetry with `instant_add`, the audit's lean: the
symmetry is the wrong one, since `instant_add` is `never fails` and so must trap
while `instant_since` already returns a `Result`, so refusing costs its caller
nothing; **a sign test in `int64` before the subtraction** — correct, and M-20
says `int128`, as TM-236 held for `timestamp_since`; **§5's "every site"
restated instead** — the six rows cost a line each and are what the sentence
promises.

### TM-243 — M-3 claims what the type enforces: no conversion function, no implicit conversion, no cast, no literal, no write; an `Instant` built from numbers is a construction in writing, pinned by a probe, and whether its constructor should say so is the author's
> **TM-248 (2026-10-08, cycle 0.3.0) records the author's answer to the question
> this decision registered:** Q-7 is answered A — `instant_of` keeps its name
> (2026-10-02, the workbench's question 21) — and is struck with TM-248's
> number. This decision's *"whether its constructor should say so is the
> author's"* is answered, and nothing it decided moves.

**2026-10-02, cycle 0.2.4b (the plan's PD-88) — the cycle audit's C2 and K6. Dates
`TIME_MODEL.md` M-3, `CLAUDE.md`'s cycle 0.2.0 paragraph and the cycle README's
0.2.0 row; restates the public `README.md`'s two sentences,
`src/span/span.npk`'s and `src/lib.npk`'s, and `probe20`'s title and its
reason; rewords `GLOSSARY.md`'s *instant*; adds
`tests/probe/probe20g_construction_from_numbers.npk`. Reads one clause of
TM-221. `meta/OPEN_QUESTIONS.md` Q-7 is the author's.**

**What was found** (`0.2.4b.md` §1). A consumer that imports `span` and writes no
`wild` and no `=>!` converts both ways: a `Timestamp`'s two fields, multiplied
out, handed to `instant_of` with `InstantClock.Monotonic`, and the `Instant`'s
`ns`, divided, handed back to `timestamp_of` — exit 0 on both legs, the round
trip exact. TM-221 says M-3 *"holds against everything a consumer can write but
the `wild` opt-out"*, and TM-216 says *"a caller who hands it a wall-clock
reading has opted out in writing"*: both cannot be right. The cycle's own
watch-for says M-3's "there is no conversion" is only true if a program
attempting it fails to compile. And `GLOSSARY.md` defines an instant as *"a
point on the monotonic timeline"*, where since TM-215 an `Instant` is a reading
of one of two clocks (K6).

**The decision.** *M-3 and the sites that restate it say what the type
enforces — no conversion function (`probe20b`), no implicit conversion either
way (`probe20c`, `probe20d`), no `=>!` either way (`probe20e`, `probe20f`), no
literal and no write (`probe20`, `probe21`, `probe21b`) — and name the path that
remains: an `Instant` built by `instant_of` from a number computed from a
`Timestamp`, and the reverse by `timestamp_of`, each a construction that names
in writing the clock it claims (TM-216). `probe20g` compiles and runs that path,
so the claim is checked. The guarantee M-3 exists for — a timeout cannot be
written against the realtime clock BY ACCIDENT — is the type's and holds. Whether
`instant_of`'s name should say it takes a raw reading is an API question before
1.0, registered as Q-7 with its recommendation, and nothing is decided about the
API here: the restated text is true under either answer. The glossary's
*instant* is a reading of one of two clocks.*

*Alternatives declined:* **the README's guarantee kept as written** — no
constructor's name makes it true in both directions, since `ns` is readable
(TM-219) and `timestamp_of` public; **the constructor renamed now** — the author's
question, Q-7, and a public name is his to settle before 1.0 (TM-013); **no
probe, the restatement alone** — a claim the tree does not check is the class
this cycle's audit found four of.

### TM-244 — a contract comment is written in the syntax its live clause takes — `result`, `old`, the widening its operand needs, `raw` before a call — measured so; `VERIFICATION.md` P-3 asks a contract of every constructor and arithmetic entry point that checks a range, and `span`'s two that did not carry one do

**2026-10-02, cycle 0.2.4b (the plan's PD-89) — the cycle audit's C5 and D2. It
supersedes TM-164 and TM-235 in part. Restates `VERIFICATION.md` P-1b's
substitution and its "mechanical" claim, P-3 and its sample, and §6's three
rows; rewrites the contract comments in `src/`.**

**What was found** (`0.2.4b.md` §1). Every contract comment in `src/` made a
live clause, one at a time, in a scratch copy, and put to the pinned compiler:
of forty, thirteen compiled — every one that wrote `answer` for `result` is
`NITPICK-RESOLVE-002`, *"cannot find `answer` in this scope"*, because `result`
is the keyword an `ensures` takes and no binding can shadow it (the compiler's
`VERIFICATION_REFERENCE.md` §3 at the pin), while TM-130's `answer` was a word
for a LOCAL. With `answer` read as `result`, twenty-nine compiled; four more
wanted the widening their operands' types need (`TYPE-007`), one called a `min`
that does not exist, three called a function without `raw` (`TYPE-060`), and
the three `prove`s stood above a function with no statement to become. So
P-1b's *"the switch for any row is mechanical — uncomment the clause"* was false
of most rows. And P-3 asks *"every constructor and every arithmetic entry
point"* to carry its range, which three of `span`'s thirteen functions did
(D2); of the ten, eight check no range — a reading's range is its type's, a
`never fails` constructor's trap is its check — and two check one through
`timestamp_of` or a refusal: `civil_to_utc` and, since TM-242, `instant_since`.

**The decision.** *Every contract comment is written as its live clause would
be: `result` and `old(…)`, which are reserved as locals and are what a clause
takes; the widening an operand's type needs; `raw` before a call; and no
function that does not exist. A `prove` stands where its statement goes, inside
the body, on a local the body names; one that stated the answer is the `ensures`
it is. Measured after it: forty-three contract comments, thirty-nine compile as
live clauses at the pin, and the four that call a function — `date_to_days`,
`day_of_year` and the ISO week readings — need their callee `pure` too
(`TYPE-060`), which the decision that arms one gives it. P-1b's claim is restated
to that measurement. P-3 asks its contract of every constructor and arithmetic
entry point that checks a range; `civil_to_utc` carries its two `ensures` and
`instant_since` P-5's `prove`, and the eight that check none — `instant_of`,
`instant_add`, `timestamp_to_utc` and the four `Duration` constructors, with
`instant_cmp` — carry none, which P-3's note names. TM-164's `answer` for
`result` in contract text, and TM-235's in P-3's restated sample, are superseded;
the rest of each stands as decided.*

*Alternatives declined:* **`answer` kept, and the claim restated to name the
rename** — the audit's alternative: the tree already wrote `old(…)`, so it
substituted one keyword and not the other, and the rename is only one of the
four reasons the switch was not mechanical; **the four callees marked `pure` now**
— one keyword each, and a public commitment the decision that arms a contract
should make with the arm; **every `prove` an `ensures`** — a `prove` costs a
consumer no arm when it goes live and an `ensures` costs one, and P-4's
invariant was a `prove` by choice (TM-220); **P-3's contracts written at all ten**
— a contract that restates a function's whole body, at a function that checks
nothing, is not the range P-3 asks for; **a tree check that compiles every
contract live on every run** — P-1b makes a comment evidence of nothing until a
decision arms it, and cycle 0.8's verified build is where contracts become
checks; the measurement is the plan's, and repeatable.

### TM-245 — the refusal of `if (r.is_error) { #unreachable(); }` is the compiler's defect, O-N34, not the language's rule; `span` keeps `?| #unreachable()` at this pin, and the adoption that moves it re-measures
> **Re-measured by TM-259 (2026-10-09, cycle 0.3.2a).** At compiler `7e91730`,
> whose DEF-225 is our O-N34, the statement form compiles and runs on both legs;
> `span` keeps `?| #unreachable()`, and O-N34 is struck. The text below is left
> exactly as written.

**2026-10-02, cycle 0.2.4b (the plan's PD-90) — the cycle audit's S2. Restates
O-N34 in `meta/OPEN_QUESTIONS.md`; reads one clause of TM-222; dates
`src/span/span.npk`'s note.**

**What was found** (`0.2.4b.md` §1). TM-222 and `span.npk`'s header record the
`NITPICK-TAINT-001` refusal of the statement form as what *"the taint analysis
does not count"* — the language's rule. It is a defect this repository found at
0.2.2's planning and the workbench registry holds as O-N34: the compiler's own
D-121 says an arm that leaves contributes nothing to the merge, and its
`BUILTIN_REFERENCE` that `#unreachable()` produces no value. 0.2.2's REPORT said
`compiler-defect: none`, and this repository's registry section has no entry for
it. At `5fbaf4a` the refusal stands, measured again.

**The decision.** *O-N34 is restated in this repository's `OPEN_QUESTIONS.md`,
open at our pin; TM-222's sentence is read as the defect it records; `span`'s
two refusals keep `?| #unreachable()`, which compiles at every pin; and the
adoption that moves the pin past the compiler's fix re-measures the statement
form there — an item cycle 0.2's close writes into cycle 0.3's README.*

*Alternatives declined:* **the two sites respelled in the statement form now** —
refused at our pin; **the note left as the language's rule** — a defect recorded
as a rule is a rule nobody re-measures.

# Cycle 0.3.0 — the clocks, ratified 2026-10-08

Four decisions, drafted at planning (`meta/roadmap/0.3/0.3.0.md` §2, PD-91 …
PD-94, in that order), accepted by the orchestrator on 2026-10-05 and each
measured at compiler `5fbaf4a`: the first is the instrument cycle 0.2's close
handed on (`meta/roadmap/done/0.2/0.2.4.md`, its item (a) after the audit),
recorded with a commit of its own; the other three are the clocks.

### TM-246 — `check_int128_sites` reads a numeric literal's width suffix as it reads a type's name: a literal of one of the fourteen widths past `int64` is a site of the function it stands in
> **Corrected 2026-10-08 at cycle 0.3.0, by its verification — a dated note, no
> new decision.** Its *"so a computation of literals alone is the whole gap"*
> reads *"so, among spellings, a computation of literals alone is the gap"*. A
> wide value no width is spelled for is not seen by a check that reads
> spellings: in a function §5 does not mark, `((raw wide()) * (raw wide())) =>!
> int64`, `wide` a marked `int256()`, compiles and runs — 49 on both legs —
> while the check reports 0 findings over the tree that holds it, as do the
> nine other tree checks that read `src/`. A runtime value cannot WIDEN
> unnamed, as *"A runtime value cannot widen so"* says; a call's result is wide
> already. The `int128` twin of that plant passed the check as it stood at
> cycle 0.2.3a and at 0.2.4a, so the limit is older than this decision, which
> added the sentence saying the gap was whole. No function in `src/` returns or
> takes a wide type, or calls one that returns one, so nothing in the tree does
> it, and `meta/OPEN_QUESTIONS.md` O-X11 holds the hole for cycle 0.3.1's
> planner. Found by 0.3.0's verifier. The decision stands as decided.
>
> **Answered 2026-10-08 by TM-251 (cycle 0.3.1):** `check_wide_types` reads the
> emission's types, and the plant above is 1 finding to it.

**2026-10-08, cycle 0.3.0 (the plan's PD-91) — the item cycle 0.2's close
deferred, found by cycle 0.2.4a's verifier after the cycle audit. Restates
`TESTING.md` §2's row; dates V-1 and `SPAN_MODEL.md` N-20; reads one clause of
TM-240.**

**What was found** (`0.3.0.md` §1.2). In a consumer, `(3i256 * 5i256) =>!
int64` compiles and runs at the pin, and `(10000000000i256 * 10000000000i256)
=>! int64` is 7 766 279 631 452 241 920 on both legs — 10²⁰ narrowed to its
low 64 bits, a constant wrong in silence. Planted in a copy's `span.npk` as a
function §5 marks no row for, it compiles in `span` and every live check is
silent, `check_int128_sites` among them: TM-240's check read a TYPE's name,
and TESTING.md's row said *"Comments and literals are blanked first"*. A
runtime value cannot widen so — an `int64` beside an `int256` literal is
`NITPICK-TYPE-007`, *"a widening would decide which width this operation
happens in, and that decision must be visible in the source rather than
following from the operands"* — so a computation of literals alone is the
whole gap. `src/`'s 235 numeric literals
hold one wide width, `0i128`, in `bytes_put_int`'s loop measure, a function §5
marks.

**The decision.** *The check reads every numeric literal in `src/` through
`checks.literals`, the reader `check_constants_named` trusts (TM-231), and a
literal whose width suffix is one of the fourteen — `i128` … `i4096`, `u128` …
`u4096`, `tbb128` and `tbb256`, the suffix read as the compiler's
`strip_type_suffix` reads it — counts as a site of the function it stands in,
exactly as the type's name does: outside every function §5 marks it is a
finding, and inside one it keeps the mark live. Comments, strings and
characters are still blanked first, so a width in prose is nothing. TESTING.md
§2's row is restated, with a dated note quoting what it read; V-1 and N-20 are
dated. Two plants: `(3i256 * 5i256) =>! int64` in a function §5 does not mark,
beside the same function marked; and `7u128` at module level, beside `7i64`.
Over the tree the check stays silent, its headline's count one higher — the
`0i128` — and against the check before it both plants pass, and the first's
control, a marked function whose one wide item is a literal, reads as a stale
mark.*

*Alternatives declined:* **V-1 narrowed to intermediates whose type is named**
— a check narrower than its rule's reason, the shape this repository keeps
finding; **the IR's wide arithmetic read instead** — every `i256` operation
the emission holds, but a claim about the lowering and the optimiser, which may
fold a literal product away; **every wide literal a finding** —
`bytes_put_int`'s `0i128` is a marked site's correct literal.

### TM-247 — `BUILD.md` B-17 draws `host` → `span`: `host` imports the readings' types and their constructors, because both types' fields are sealed and only `span` builds them

**2026-10-08, cycle 0.3.0 (the plan's PD-92). Amends `BUILD.md` B-17's diagram;
moves `checks.HOST_MAY_IMPORT`; dates `HOST.md` H-6's and H-8's notes.**

**What was found** (`0.3.0.md` §1.6). `host_now_instant` and `host_now_boot`
return `Instant`s and `host_now_utc` a `Timestamp`; both types' fields are
sealed (TM-215, TM-219), so only `span`'s constructors build them. Over a copy
holding the clocks' module, `check_layering` reports five findings, one per
`use` of `span` — *"`host` may import cal, core, zone and nothing else
(B-17)"* — and B-17 is the authority it reads. H-6's note had said so since
cycle 0.2.0: `host` importing `span` was cycle 0.3's, *"with a `BUILD.md` B-17
arrow it does not have yet"*.

**The decision.** *B-17 draws `host` → `span`, for the readings' types and
their constructors, above `zone`, `cal` and `core`; `checks.HOST_MAY_IMPORT`
gains `span`, its comment with it; `src/host/host.npk`'s "WHAT IT MAY IMPORT"
says so; and a self-check plant holds the rest of the rule — `host` importing
`fmt` red, beside `host` importing `span`. `span` is pure, so the arrow costs
the purity boundary nothing: it still points one way, into `host`'s callees.*

*Alternatives declined:* **`host` writing the readings itself through `wild`
storage** — the library forging its own sealed types, the opt-out C-8c leaves
to consumers; **`host` importing the umbrella** — the umbrella imports `host`,
a `use` cycle (D-086) that B-17 calls a decomposition mistake; **the clocks
moved into `span`** — `span` would turn impure, and S-7 is the property every
other module's testability rests on.

### TM-248 — the clocks, as `HOST.md` H-1 names them: `host_now_utc`, `host_now_instant`, `host_now_boot` and `host_clock_res` over `HostClock`, each reading checked and none trapped; and `instant_of` keeps its name, the author's answer to Q-7

**2026-10-08, cycle 0.3.0 (the plan's PD-93). Declares `HostClock`; dates
`HOST.md` H-1 and H-4 and `SAFETY.md` S-8; measures `SAFETY.md` S-4's `host`
row; records the author's answer to `meta/OPEN_QUESTIONS.md` Q-7, which it
strikes, and reads one clause of TM-243.**

**What was found** (`0.3.0.md` §1.3 … §1.11). H-1 names `host_clock_res =
Duration(HostClock:which)` and no specification declares `HostClock`, and
`span`'s `InstantClock` has no realtime clock and must not gain one:
`instant_of(ns, InstantClock.Realtime)` would build an `Instant` from the wall
clock under the type's own name, M-3's hazard. `SAFETY.md` S-8 calls the
function `host_clock_resolution(which)`, where every other site says
`host_clock_res`; H-4's table says `CLOCK_MONOTONIC` is "not used", and
`host_clock_res` hands it to `clock_getres`. `clock_gettime` is 228 in the
compiler's runtime at the pin, `npk_mono_now`'s call; `clock_getres`, 229, is
in no file of the compiler's tree, and the kernel's own table names it
(`meta/research/CURRENCY.md`), its behaviour measured on both legs: `{0 s,
1 ns}` for clocks 0, 1 and 7 and an errno in the `Result` for 99. The module
compiles; a root importing it alone owes eleven identities, by
`NITPICK-REACH-003` and by `arms.compute_bill` alike — `cal.ETimeValue`, the
floor of six and the four arithmetic arms — and the umbrella with its five new
names owes thirteen, as before. Its IR holds no global that is not `constant`.
**And the author answered Q-7 on 2026-10-02** — the workbench's question 21,
*"go with the recommendations"*: **A, keep `instant_of`**, so the two
`Instant` readings build through it as drafted.

**The decision.** *`host_now_utc = Timestamp()`: `clock_gettime(CLOCK_REALTIME)`
through `sys` into a 16-byte `buffer`, `probe03`'s shape (H-4); the kernel's
errno forwarded verbatim, `fail r.err` (H-7, S-5); the answer `relay
timestamp_of(secs, nanos)`, whose `YearRange` and `NanoRange` refusals are
H-8's range check. `host_now_instant = Instant() never fails`: `raw
instant_of(mono_now(), InstantClock.Monotonic)` (H-5). `host_now_boot =
Instant()`: `clock_gettime(CLOCK_BOOTTIME)`, the errno forwarded, the
`timespec` turned into nanoseconds by a private `timespec_ns` that refuses,
`cal`'s `ETimeValue`, a reading an `int64` of nanoseconds cannot hold — a
negative second, a nanosecond field outside one second, or past
`NTIME_DURATION_NS_MAX` — before it multiplies; the answer `raw
instant_of(ns, InstantClock.Boottime)`. `host_clock_res =
Duration(HostClock:which)`: `clock_getres` (229) on the clock `which` names,
the errno forwarded, the `timespec` through `timespec_ns`, the answer `raw
duration_ns(ns)`. `pub enum:HostClock = { Realtime; Monotonic; Boottime; }`,
deriving `Eq`, `Clone`, `Debug` and `Copy`, declared in `host`. The numbers —
228, 229, and the clock ids 0, 1 and 7 — are private `fixed int64`s in
`host.npk`, each with its source in a comment. The umbrella re-exports the five
public names, and `SAFETY.md` S-4's `host` row is measured, 11. H-1, H-4 and
S-8 are dated, and the cycle README's first item restated. `instant_of` keeps
its name: Q-7 is struck with this decision's number, and TM-243 is marked.*

*Alternatives declined:* **`host_now_boot` `never fails`, its overflow a
trap** — a new S-12 exception for a reading that is already fallible;
**`timespec_ns` in `int128`** — a §5 site for a range a comparison states
exactly; **`InstantClock` for `host_clock_res`** — it has no realtime clock,
and must not gain one; **`clock_gettime` for the monotonic reading too** — H-5:
a second reading of one clock through a second path; **the numbers in
`src/host/sys.npk`** — two numbers read by one module, where a second file is a
second module the layering, the parse sweep and the counts all carry, and
`mod:sys;` beside the builtin compiles (`0.3.0.md` §1.5), so cycle 0.3.2 may
move them if its syscalls make a table worth a file; **a header on this
machine as the numbers' source** — the compiler's runtime at the pin and the
kernel's table are where they are; **Q-7's B, a name that says it takes a raw
reading** — the author's answer is A, and Q-7 records why: no name closes the
reverse direction.

### TM-249 — `tests/unit/host_clocks.npk`, `// stress: 40`: each reading asserted where a test can see it — its clock, its range, and its ADVANCE, H-3's "two calls are two syscalls" made observable — and the four mutants no test can see named where a reader looks
> **Read with TM-261 (2026-10-13, cycle 0.3.3).** The double does not replace
> `host`: it stands beside it, a value a clock-dependent function is handed in
> `host`'s place, so what this decision says of it holds the more — it cannot
> test `host`'s own refusals. The text below is left exactly as written.

**2026-10-08, cycle 0.3.0 (the plan's PD-94). Dates `HOST.md` H-3.**

**What was found** (`0.3.0.md` §1.8 and §1.9). The unit exits 0 on both legs,
forty runs each, under a millisecond a run. Of fourteen one-line mutants of
`src/host/host.npk`, ten are red at the exit each is aimed at, on both legs —
10 … 14, 16, 17 and 19 … 21 — and four exit 0 on both: the boot clock read
through `CLOCK_MONOTONIC` under the `Boottime` tag, `Boottime`'s resolution
asked of `CLOCK_REALTIME`, `host_now_utc`'s errno branch deleted, and
`timespec_ns`'s `secs > top` refusal deleted. `CLOCK_BOOTTIME` and
`CLOCK_MONOTONIC` differ by the time the machine has spent suspended, which a
CI runner never has; every clock's resolution here is 1 ns; and the errno
branch and `timespec_ns`'s refusals need a kernel that breaks its contract.

**The decision.** *One unit, `// stress: 40` (V-11): the realtime second inside
`probe03`'s window; each reading's clock; each reading ADVANCING within a
million reads — a cached or computed reading never advances, so the advance is
the test of the property, not of the clock's speed; the boot reading refused
beside a monotonic one (H-6); and each resolution in (0, 1 s]. Every exit a
mutant of `host` can reach was seen red on one; exits 15 and 18 are belts on
`span`'s own refusal of two clocks, which `tests/unit/instant_ops.npk` sees
red. The four mutants no test can see are named in the unit's header and in a
dated note under H-3, with what holds each — the constant's name at each `sys`
site, the `pick`'s three arms, and `probe03`'s measured errno — so the next
reader does not take a green run for more than it is.*

*Alternatives declined:* **asserting the syscall count** — no counter the
runtime exposes, and `strace` is no instrument of this harness; **a test that
suspends the machine** to tell `BOOTTIME` from `MONOTONIC` — not a unit; **a
double for the kernel's broken answers now** — the double is cycle 0.3.3's, and
it replaces `host`, so it cannot test `host`'s own refusals either; the honest
statement is the note.

# Cycle 0.3.1 — `check_purity`, its second reading and the wide values, ratified 2026-10-08

Four decisions, drafted at planning (`meta/roadmap/0.3/0.3.1.md` §2, PD-95 …
PD-98, in that order), accepted by the orchestrator before the subcycle's
dispatch, and each measured at compiler `5fbaf4a`. The first two answer the
two questions cycle 0.3.0 handed on, `meta/OPEN_QUESTIONS.md` O-X9 and O-X11,
with one reader of the library's emission, and are recorded with a commit of
their own; the other two are the review of the two ban lists the cycle README
names.

### TM-250 — O-X9 answered: `check_call_edges` reads every call a function of `src/` outside `src/host/` makes in `npkc`'s emission of the umbrella, and holds what it reaches to a reviewed allowlist — a second reading of S-7, beside `check_purity` and never instead of it
> **SUPERSEDED IN PART by TM-254 (2026-10-08, cycle 0.3.2)**: its
> *"`check_purity` stays — it reads a generic function nobody instantiates,
> which no emission holds"* is no longer true of what this check reads.
> Every generic function `src/` declares has an instance in
> `tests/unit/generic_instances.npk`'s emission since then, which this check
> reads beside the umbrella's and holds each generic to — one root written for
> the purpose, where the alternative declined below read every test program's.
> `check_purity` stays, for the reason it always had. The text below is left
> exactly as written.

**2026-10-08, cycle 0.3.1 (the plan's PD-95). Strikes `meta/OPEN_QUESTIONS.md`
O-X9; adds `TESTING.md` §2's row and moves V-1a's counts; dates `SAFETY.md`
S-10b, `BUILD.md` B-2c and every sentence that called `check_purity` the only
thing that answers "did this module touch the kernel"; supersedes TM-118,
TM-126 and TM-153 in that clause.**

**What was found** (`0.3.1.md` §1). A function planted in a copy's
`src/cal/cal.npk` calling `hardware_concurrency()`, `read_stdin()`,
`chain_depth()`, `wild_live_count()`, `arena_make()`, `path_exists()` or the
prelude's `std_out()` compiles in the umbrella, and `check_purity` passes each:
none of their names was on its list of six. The umbrella's emission shows each
reaching the runtime's own symbol — `std_out` through `npk.prelude.std_out` and
`npk.prelude.std_dup` to `npk_sys6`, and through its drop glue to
`npk_ofd_close`. Over the tree, the emission defines 90 functions of `src/`'s
modules, 81 outside `src/host/`, and those reach fifteen runtime symbols —
the allocator's `npk_dalloc` and `npk_buffer_new`, the string floor's
`npk_string_concat`, `npk_string_from_bytes` and `npk_int_to_string`, the error
route's `npk_trap`, `npk_chain_push` and `npk_chain_reset`, and seven of
LLVM's overflow intrinsics — while `src/host/`'s reach `npk_mono_now` and
`npk_sys6`. Every function `src/` declares is in the emission but the nine
generic ones of `src/core/vec.npk`, which a module holds only where a caller
instantiates them. No function of the emission calls through a value or holds
inline assembly; `asm<int64>(…)` is `NITPICK-PARSE-002` at the pin; and a
builtin bound to a function-typed local, or passed as an argument, is
`NITPICK-EMIT-002` — the emitter's own words, *"a defect in the compiler rather
than in this program"* — while an ordinary function as a value runs on both
legs.

**The decision.** *`check_call_edges` reads `build/ntime.ll`, the emission
`run.py`'s step 7 writes, before `opt`: every `define`, `declare` and global.
From each function of a module of `src/` outside `src/host/` — named
`npk.<module>.…`, a module's name its file's basename (B-14) — every symbol its
body names is followed, through the prelude, the drop glue and every global,
and never through another function of `src/`, which is a start of its own. A
finding is a runtime symbol reached that `CALL_EDGE_ALLOW` does not hold, a
function of `src/host/` reached (H-2), a call through a value, or inline
assembly, each named with its path. The allowlist is reviewed, row by row: the
allocator at S-18's places, the string floor, the error route and LLVM's
arithmetic intrinsics by family. It is an ALLOW-list — a symbol a re-pin adds is
a finding until a row reviews it — checked both ways (V-1c): a row the
emission does not declare is a finding too. The run holds the reading to the
tree: every non-generic function `src/` declares must be in the emission, and
`src/host/`'s must reach past the allowlist, the reader's own positive control.
`run.py` drives it at step 7; `TESTING.md` §2 gains its row; eight plants, each
an emission's text. `check_purity` stays — it reads a generic function nobody
instantiates, which no emission holds — and the sentences that called it "the
only thing" are dated, not rewritten.*

*Alternatives declined:* **the ban list alone, widened** — a list of names is
read against the names it holds; a prelude function that reaches the kernel, a
builtin a re-pin adds and a call through a value each pass it, and its
completeness cannot be checked by itself (it is widened anyway, by the
decisions after this one, because it reads what no emission holds); **an
allowlist of each function's DIRECT callees** — every prelude function a module
calls a row, and what the prelude reaches unread; **every test program's
emission read too, for the generics** — two hundred roots' emissions, for nine
functions `check_purity` reads as spelled; **the undefined-symbol scan made to
flag `npk_sys6`** — `host` calls it, and an object's undefined set cannot say
which function does (B-2c); **declined until a module other than `host` names
a syscall** — O-X9's own reason for waiting was a scan with nothing to check,
and `host` names two.

### TM-251 — O-X11 answered: `check_wide_types` reads every integer type wider than `i64` in `npkc`'s emission of a function of `src/`, and holds it to §5's sites — a second reading of N-20, beside `check_int128_sites`
> **And TM-254 (2026-10-08, cycle 0.3.2)**: the same reading covers
> `tests/unit/generic_instances.npk`'s emission, where every generic function
> `src/` declares has an instance. The text below is left exactly as written.

**2026-10-08, cycle 0.3.1 (the plan's PD-96). Strikes `meta/OPEN_QUESTIONS.md`
O-X11; adds `TESTING.md` §2's row; dates `TESTING.md` V-1 and `SPAN_MODEL.md`
N-20, whose notes held the question open; marks TM-240 and TM-246.**

**What was found** (`0.3.1.md` §1). O-X11's counter-example — `wide`, a marked
`int256()`, and an unmarked `g` returning `((raw wide()) * (raw wide())) =>!
int64` — appended to a copy's `src/span/span.npk` with a §5 row marking `wide`:
the umbrella compiles, `check_int128_sites` reports 0 findings, and the
emission's `npk.span.g` holds `i256`, the two calls' results multiplied by
`llvm.smul.with.overflow.i256`. Over the tree, three of the emission's 90
functions of `src/`'s modules hold an integer wider than `i64` —
`bytes_put_int`, `instant_since` and `timestamp_since`, the three §5 marks —
and `period_add`, marked, is not written.

**The decision.** *`check_wide_types` reads the same emission through the same
reader, and every integer type wider than `i64` in a function of a module of
`src/` — a value, an operand, a parameter, a result — must stand in a function
§5's table marks, read as `check_int128_sites` reads it; a global of `src/`'s
modules holding one is a finding. A generic's instance is held by its source
name. The spelling check stays, beside it, for TM-246's reason: the emission is
a claim about the lowering, and a literal product a later `npkc` folded at
emission would vanish from it while staying spelled. `run.py` drives it at step
7; `TESTING.md` §2 gains its row; three plants, each an emission's text.*

*Alternatives declined:* **a call to a `src/` function whose declared result is
wide, counted as a site of its caller** — O-X11's own first alternative, lexical
again and blind to the next shape; **V-1 and N-20 restated to what the spelling
check sees** — a check narrower than its rule's reason, which TM-240 and TM-246
each declined; **nothing until a function of `src/` returns or takes a wide
type** — the day the hole opens would be a day the run stays green; **the
optimised IR read instead** — `opt -O2` folds the counter-example's product to
a constant, the workbench `PLAYBOOK.md` §9's rule; **later, at its own
subcycle** — the reader is O-X9's, built here, and the check over it is a few
lines.

### TM-252 — `check_purity`'s ban list, reviewed against the pinned compiler: every bare-name builtin and prelude function that reaches past the program's own memory, matched as a whole name called — forty-three where cycle 0.0.3 guessed six
> **Corrected 2026-10-08 at cycle 0.3.1, by its verification — a dated note, no
> new decision.** Its *"every bare-name builtin and every public prelude
> function at the pin that reaches past the program's own memory"* holds of
> every bare-name builtin and every SYNCHRONOUS public module-level prelude
> function, and not of the asynchronous ones. Three `pub async` prelude
> functions reach `mono_now()` and are not among the forty-three:
> `text_read_line`, which calls it itself, and `text_write_str` and
> `text_write_line`, through the private `tw_write_all`; and two prelude
> methods that reach past the program's own memory are not on the list
> either, `ByteReader.seek`, through `sys(8i64, …)`, and
> `LineBufWriter.flush`, through `tw_write_all`. What a generic reaches
> through its type argument is that argument's: `text_flush` and
> `TextWriter.flush` reach their writer's `flush`, `LineBufWriter.flush` at
> the writer `std_out()` builds, and `list_truncate` its element's drop,
> which closes a descriptor the element owns — a drop calls no name, and
> `check_call_edges` follows the drop glue. **Where the boundary holds, and
> where nothing reads it**: each of the five is callable only from an `async
> func`, a synchronous call being `NITPICK-TYPE-043`, and a non-generic `async
> func` in `src/` turns `check_call_edges` RED by its declared-function rule,
> since the emission names its body `npk.resume.<module>.<name>` — measured,
> one in a copy's `src/cal/` awaiting `text_read_line` passes `check_purity`
> and is `check_call_edges`' one finding, as each of the other four is. But a
> GENERIC function nobody instantiates in the umbrella is in no emission and
> outside that rule, and `check_purity` reads only its spellings: a generic
> `async func` awaiting `text_read_line`, a generic function that lets a
> `ByteReader` die, and one that calls `mono_now` through a function-typed
> local each compile in the umbrella and pass every check, measured. That
> hole is dormant — `src/`'s generic functions are `src/core/vec.npk`'s nine,
> synchronous, calling the allocator alone — and older than this decision;
> what should read it is not decided here. What was found below names eight
> public prelude functions that reach the kernel; the three `pub async` ones
> above are the rest. The forty-three names stay, and no check moves. The
> three were found by 0.3.1's verifier, the rest by the fix it asked for;
> `meta/roadmap/0.3/0.3.1.md`'s addendum has the measurements. The decision
> stands as decided.
>
> **And corrected 2026-10-08 by the verification of that fix — a further dated
> sentence; the note above stands as written.** Its *"each compile in the
> umbrella and pass every check, measured"* was measured with
> `harness/checks.py`'s checks alone, and its *"where nothing reads it"* holds
> of the purity checks only. Each shape was run again in a FULL run over a copy
> of the tree holding it (`meta/roadmap/0.3/0.3.1.md`'s third addendum): a
> generic function that lets a `ByteReader` it takes by `move` die, and one
> that calls `mono_now` through a function-typed local, are GREEN — 134 units,
> every check silent; a generic `async func` awaiting `text_read_line` is RED
> by the arm bill — `check_failsafe_arms`, and `NITPICK-REACH-002` in 34 units
> — because an `await`, or a `drop` spawn, arms `DeadlineExceeded`, which no
> consumer of `src/` owes; and a generic `list_truncate` of a
> `List<ByteReader>` is RED the same way only where its `DecreasesViolated` and
> `LimitViolated` are new to the module's consumers — in `cal` — and GREEN in
> `src/core/bytes.npk`, whose consumers owe both. No purity check reads any of
> them.
>
> **And corrected 2026-10-08 at cycle 0.3.2 — a further dated sentence; the
> notes above stand as written.** Its *"only where its `DecreasesViolated` and
> `LimitViolated` are new to the module's consumers"* reads *any of*: the
> third addendum's own table has the truncation red in `src/core/vec.npk`,
> where only `DecreasesViolated` was new — `NITPICK-REACH-002` in five units,
> naming it alone — as it is in `cal`, where both were. And what the first
> note left undecided is decided: by TM-254, every generic function `src/`
> declares is instantiated in `tests/unit/generic_instances.npk`, whose
> emission `check_call_edges` reads, so each shape above is that check's
> finding in a generic function, and a generic no instance holds is one
> too (`meta/OPEN_QUESTIONS.md` O-X12).

**2026-10-08, cycle 0.3.1 (the plan's PD-97). Supersedes TM-018 in its list of
names; dates `SAFETY.md` S-10 and S-10b; restates `TESTING.md` §2's row; the
cycle README's adoption list gains the list's re-reading.**

**What was found** (`0.3.1.md` §1). The pinned compiler admits fifty-seven
bare-name builtins (`src/frontend/builtins.npk` at `5fbaf4a`, generated from
`BUILTIN_REFERENCE.md`'s marked rows), and its prelude, in scope in every
module, offers public functions that reach the kernel through them —
`std_in`, `std_out` and `std_err` through a private `std_dup` that calls
`sys(72, …)`, `byte_reader_open` and `byte_writer_create` through `open`, and
the asynchronous `sleep`, `io_ready` and `io_ready2`. `check_purity`'s six
names — `sys`, `mono_now`, `environ`, `read_file`, `open`, `write` — passed a
function in a copy's `src/cal/` calling `hardware_concurrency()`,
`read_stdin()`, `chain_depth()`, `wild_live_count()`, `arena_make()`,
`path_exists()` or `std_out()`, each compiling in the umbrella. And its
pattern had no left boundary: a pure function named `reopen`, called in the
same copy, was a finding — *"calls `open`"* — while the emission's reading
had none. `src/` outside `src/host/` calls seven builtins, every one the
allocator's or the string floor's, and two prelude functions,
`duration_ns` and `duration_secs`; of the builtins, `src/host/` calls `sys`,
`mono_now` and `buffer_new`.

**The decision.** *The ban list is every bare-name builtin and every public
prelude function at the pin that reaches past the program's own memory, in
seven classes, each with the rule that bans it: the kernel, the clock and the
machine — `sys`, `mono_now`, `environ`, `hardware_concurrency` (S-7);
descriptors and files — `open`, `close`, `read`, `write`, `read_file`,
`write_file`, `read_stdin`, `path_exists`, `own_fd`, `release_fd` (S-7, S-20);
the executor and what threads share — `io_watch`, `io_unwatch`, `suspend_io`,
`suspend_until`, `channel`, `mutex`, `rwlock`, `condvar`, `barrier` (S-21);
processes and executable memory — `clone_exec`, `driver_retire`,
`wildx_alloc`, `wildx_seal`, `wildx_call`, `wildx_free` (S-21, S-7); state no
argument names — `wild_live_count`, `wild_release_all`, `chain_depth`,
`chain_site` (S-7's "a pure function of its arguments"); arenas —
`arena_make`, `shared_arena_make` (S-18 places none); and the prelude's —
`std_in`, `std_out`, `std_err`, `byte_reader_open`, `byte_writer_create`,
`sleep`, `io_ready`, `io_ready2`. What it leaves answers from its arguments
and what they point at: the allocator, the string floor, `buffer_new`,
`to_cstring`, `atomic_from_ptr` and the site tables' `site_line` and
`site_path`. Each name is matched as a call with no identifier character on
its left — `reopen(` is no call of `open`, and `w.read(`, a method of a banned
name, is read as the call it may be. Five plants: three of the new classes,
the boundary and a method. And the cycle README's `mono_now()`, appended to
`src/cal/cal.npk` in a copy, makes a full run RED, naming it. The adoption
that moves the pin re-reads the builtin table and the prelude against the
list, and `check_call_edges`' allowlist beside it, in its own commit.*

*Alternatives declined:* **the six kept, the emission's reading trusted for the
rest** — the emission holds no generic function nobody instantiates, and those
are read by this check alone; **the list derived at each run from the
compiler's tree** — the harness reads the pinned binaries and never the
compiler's tree, which moves ahead of the pin (TM-118's reason, and B-10's);
**every builtin the compiler's own `Pure` column marks `effect`** — that
column marks every allocation `effect`, and S-7 permits an allocation that
depends on its inputs alone, so `src/core/` would be red on its own `alloc`;
**an allow-list of names at the source** — every call `src/` makes, its own
functions' and its methods' included, held to a list, where the emission's
reading already holds the calls to one.

### TM-253 — `check_host_isolation` reads every name `src/host/` makes public, beside the `host_` prefix: `HostClock`, public since cycle 0.3.0, passed it

**2026-10-08, cycle 0.3.1 (the plan's PD-98). Restates `TESTING.md` §2's row;
dates `HOST.md` H-2.**

**What was found** (`0.3.1.md` §1). The check reads `\bhost_[A-Za-z0-9_]*`,
which holds H-1's five functions, and `src/host/` declares a sixth public
name, `HostClock`, the argument `host_clock_res` takes (TM-248). A function in
a copy's `src/cal/` taking a `HostClock` is silent to the check. It does not
compile without an import of `host`, which `check_layering` refuses — so the
gap is the second reading's and not the rule's — and `check_call_edges` reads
a call into `src/host/` from the emission (TM-250).

**The decision.** *The check reads `src/host/`'s own code for every name it
declares `pub` — a function, an enum, a struct, a trait, an error or a `fixed`
binding — and holds each, as a whole name, to the rule the prefix is held to:
no module outside `src/host/` and `src/lib.npk` names it. `SystemZone` and
`ZoneSource`, cycle 0.3.2's, are held the day they are written. Its headline
names the public names it read. One plant, `HostClock` named in `cal`, beside a
name that only begins with it; and the cycle README's `host_now_utc()`,
appended to `src/fmt/fmt.npk` in the same copy, is named by the same RED run.*

*Alternatives declined:* **the prefix kept, `HostClock` renamed `host_clock`** —
a type named for a check, against the library's naming of types, and the next
public type of `host` would need the same; **a list of `host`'s names written
in the check** — a list that goes stale the day 0.3.2 adds two; **the check
retired, `check_layering` and `check_call_edges` standing for it** — a third
reading of B-17's boundary costs nothing, and it is the one that reads a file
the umbrella does not reach, such as `src/fmt/fmt.npk` today.

# Cycle 0.3.2 — every generic function read, a unit's own `/etc`, and the system zone, ratified 2026-10-08

Four decisions, drafted at planning (`meta/roadmap/0.3/0.3.2.md` §2, PD-99 …
PD-102, in that order), accepted by the orchestrator before the subcycle's
dispatch, and each measured at compiler `5fbaf4a`. The first answers the
question cycle 0.3.1's fix raised, `meta/OPEN_QUESTIONS.md` O-X12, in a
commit of its own; the second is the instrument the system zone's tests stand
on, in a commit of its own because CI meets it there first; the other two are
the system zone and its tests.

### TM-254 — O-X12 answered: every generic function `src/` declares is instantiated in `tests/unit/generic_instances.npk`, whose emission `check_call_edges` and `check_wide_types` read beside the umbrella's — and a generic function no instance holds is a finding

**2026-10-08, cycle 0.3.2 (the plan's PD-99). Strikes `meta/OPEN_QUESTIONS.md`
O-X12; supersedes TM-250 in its clause on what reads a generic function, and
widens TM-251's reading; dates `TESTING.md` §2's three rows, V-1 and V-14c,
`SAFETY.md` S-10 and S-10b and `SPAN_MODEL.md` N-20; and gives TM-252's note a
further dated sentence, which reads its "and" as "any of".**

**What was found** (`0.3.2.md` §1). A generic function is emitted only where a
caller instantiates it, and the umbrella instantiates none, so the two
readings of the emission read no generic function of `src/`, and
`check_purity` reads its spellings alone. Four shapes, each a generic function
appended to a copy's `src/cal/cal.npk`: one that lets a `ByteReader` it takes
by `move` die, one that truncates a `List<ByteReader>`, one that calls
`mono_now` through a function-typed local, and one that awaits
`text_read_line`. Cycle 0.3.1's fix measured them in full runs — the first and
third GREEN, the others red only by the arm bill (`0.3.1.md`'s third
addendum). With a unit that instantiates every generic function `src/`
declares, emitted beside the umbrella, and the declared-function rule held to
the generic ones, each is a finding of `check_call_edges`: with no instance,
as a generic no emission holds; with one, the drop and the truncation reach
`npk_ofd_close` through the drop glue, the alias is refused where it is
instantiated (`NITPICK-EMIT-002`), and the `await` can be written in no
synchronous root (`NITPICK-TYPE-043`). Over the tree the nine functions of
`src/core/vec.npk`, each instantiated at `int64`, reach the allocator, the
error route and LLVM's arithmetic — `npk_alloc`, `npk_ralloc`, `npk_dalloc`,
`npk_trap`, `npk_chain_reset` and three overflow intrinsics, every one in the
allowlist — and hold no integer wider than `i64`.

**The decision.** *`tests/unit/generic_instances.npk` calls every generic
function `src/` declares, each at a type its bounds admit — `vec.npk`'s nine
at `int64` today — and runs as a unit. `run.py`'s step 7 emits it beside the
umbrella, to `build/generic_instances.ll`, and `check_call_edges` and
`check_wide_types` read each instance of a function of `src/` in it as they
read the umbrella's functions. `check_call_edges`' declared-function rule holds
every generic function `src/` declares to an instance in an emission it reads:
one with none is a finding, and so is no instances' emission where `src/`
declares one. What an instance shows is what the generic's own text reaches at
that type; what it reaches through its type argument is that argument's
(TM-252's reading). Four plants, each an emission's text. And TM-252's note
gains a further dated sentence: its "the `DecreasesViolated` and
`LimitViolated` it arms are new" reads "any of" — in `src/core/vec.npk` only
`DecreasesViolated` was new, and the run was red — as `check_purity`'s
docstring does, corrected where it stands.*

*Alternatives declined:* **the three token checks** the 0.3.1 fix recommended,
each plantable — no `async` in `src/` outside `src/host/`, no function-typed
local in `src/`, no descriptor-owning prelude type (`ByteReader`,
`ByteWriter`, `OwnedFd`, `TextReader`, `TextWriter`, `LineBufWriter`) named in
`src/` outside `src/host/` — the third weighed against this subcycle's own
code and compatible with it, since the system zone's one descriptor is
`src/host/`'s; declined because each reads the shape it names, and a list of
shapes is a list of names as 0.3.1 measured them — a shape nobody listed would
still be read by spelling alone, where an emission holds every call the code
makes; **every test program's emission read** — TM-250's declined
alternative, a hundred roots' emissions for nine functions, and a generic no
test instantiates still unread; **no generic function outside
`src/core/vec.npk`** — a rule about where code may live, where the question is
what reads it; **instances generated by the harness from the signatures** — a
generator of programs the harness would have to get right for every bound,
where a unit states each call once.

### TM-255 — a unit that must set what `src/host/` reads makes its own machine: a user and a mount namespace of its own and an empty `tmpfs` over `/etc`, by syscalls in its own text; and CI lifts Ubuntu 24.04's restriction on them
> **The author's decision too (2026-10-09, cycle 0.3.2a).** PD-100 went to the
> author with PD-101 as the workbench's question 26, and his answer, at
> 2026-10-08 16:05, accepted both as recommended — *"i read the
> recommendations. they look fine."* — this decision's CI step among them, the
> lift of AppArmor's restriction on a one-job runner with the release notes'
> warning beside it. TM-256 records the same answer for PD-101; this text did
> not name it. The text below is left exactly as written.

**2026-10-08, cycle 0.3.2 (the plan's PD-100). Adds `TESTING.md` V-1m and
`tests/probe/probe22_private_etc.npk`; `tests/probe/README.md` gains its row,
`meta/research/` the digest `user-namespaces.md` and two rows of
`CURRENCY.md`'s.**

**What was found** (`0.3.2.md` §1). The cycle README asks for each of
`HOST.md` H-15's facts as a test, and for the not-found answer "on a machine
with none of the three" — and no machine this suite runs on is one: the
workbench's `/etc/localtime` names `America/New_York`, and the runner's is a
link too. The harness builds a program's environment (V-1e), so `$TZ` is set
per unit; `/etc` is the machine's. Measured at the pin, on both legs: a program
that calls `unshare` (272) with `CLONE_NEWUSER | CLONE_NEWNS`, writes `deny` to
its `setgroups` and its uid and gid to its maps, and mounts a `tmpfs` over
`/etc` (`mount`, 165) runs in an `/etc` of its own, empty; a link it makes
there (`symlink`, 88) reads back whole, and a file reads back; the kernel
refuses a link target of 4 096 bytes and holds one of 4 095, so a `readlink`
into `NTIME_PATH_MAX` bytes is never truncated by a link the kernel made; and
the machine's `/etc/localtime` is unchanged after. Ubuntu 24.04 lets an
unprivileged process create the namespace and denies it the capabilities
inside, by an AppArmor restriction its release notes describe, with the
sysctl that lifts it (`meta/research/user-namespaces.md`); the workbench's is
lifted.

**The decision.** *A unit that must set what `src/host/` reads from the
machine enters a user and a mount namespace of its own and mounts an empty
`tmpfs` over `/etc`, by syscalls in its own text, then writes each case there
before it asks. Nothing in the harness changes. A refusal is the
precondition's, with codes no assertion uses (V-1d): 20 `unshare`, 21 … 23 the
maps, 24 the mount. `tests/probe/probe22_private_etc.npk` measures the shape
and the kernel's longest link. CI lifts the restriction in a step before the
harness, on a runner that lives for one job — the value printed before and
after, and a namespace with a mount made once by `unshare`, so a refusal is
that step's and never a unit's — and the release notes' warning is written
beside it. `TESTING.md` gains V-1m.*

*Alternatives declined:* **a harness marker** — `// etc:` and fixtures, the
runner wrapping the program in `unshare(1)` — machinery in the runner and a
small language for the fixtures, where a unit's own syscalls state each case
beside its assertion and a probe tests the shape; **fixtures committed as
links and files under `tests/fixtures/`** — a 4 095-byte link in git, and
links into `/usr/share/zoneinfo` every tree walk would meet; **`bwrap`** — a
tool the runner does not have, on the same kernel feature; **the cases held by
reading**, as cycle 0.3.0's four mutants were — the cycle README asks for them
as tests, and the machine can be made to show them; **the paths a parameter of
`host`'s private functions, or read from the environment** — a function no
test can call, or a switch in the shipped module, H-10's objection to a
second code path; **`sudo` in the harness** — it runs as the user, on the
workbench and in CI alike, and a step of CI's own lifts what the runner
restricts.

### TM-256 — the system zone: `host_system_zone = SystemZone() never fails` answers the zone's NAME and the mechanism that gave it — `SystemZone = { string:name; ZoneSource:source; bool:found; }`, `ZoneSource = { TzEnvironment; EtcLocaltime; EtcTimezone; NotFound; }` — by H-13's four steps, each made exact, and the lookup is the caller's
> **Read with TM-261 (2026-10-13, cycle 0.3.3).** The double reproduces H-1's five
> signatures as the five methods of its seam, `HostReadings`, each with H-1's
> result and `never fails` where H-1 says it, the receiver the one parameter
> added: a function of no parameters cannot read a double the language lets
> live nowhere but in its caller. The text below is left exactly as written.

**2026-10-08, cycle 0.3.2 (the plan's PD-101) — the author's decision: his answer
to the workbench's question 26, 2026-10-08 — "i read the recommendations. they
look fine." Amends `HOST.md` H-1 and H-12, and H-13.1: its refusal of a
POSIX rule string moves to cycle 0.6's lookup, `zone_by_name`, and here the
string is reported verbatim. Dates H-13 … H-16, `SAFETY.md` S-8, S-18, S-20
and §2's "`ETimeZone` (0.3)", and `BUILD.md` B-17's `zone` arrow; restates the
cycle README's 0.3.2 items; and notes cycle 0.6's `zone_by_name` item.**

**What was found** (`0.3.2.md` §1). H-12's `SystemZone` holds a `ZoneId`, and
H-13's first step looks a name up "in the compiled table" — and `ZoneId` is
declared nowhere, the table is cycle 0.5's and its lookup, `zone_by_name`,
cycle 0.6's, while cycle 0.3 is gated on 0.2 alone (`ROADMAP.md`). H-12's
third variant, `TzDirLink`, names no mechanism H-13 has: step 3 reads a
one-line text file, through no link and no `TZDIR`. H-13 says nothing of an
empty `$TZ`, of which `zoneinfo/` a link with two names, or of what step 3
takes from its file. POSIX leaves what follows a leading `:` in `TZ` to the
implementation, and the GNU C library strips the `:` and reads an empty `TZ`
as UTC (`meta/research/tz-environment.md`). Measured at the pin: the module
compiles as a root and in the umbrella, and a root that imports `host` alone
owes eleven identities, as before, the umbrella thirteen — the steps' loops are
`for` loops, which state no measure, so `DecreasesViolated` stays out of
`host`'s bill, where one `while` puts it, twelve; `check_host_isolation`
reads `SystemZone` and `ZoneSource` among the names `src/host/` makes public;
and `check_call_edges` reads `src/host/` reaching `npk_environ`,
`npk_mono_now`, `npk_ofd_close`, `npk_open`, `npk_read` and `npk_sys6`.

**The decision.** *`pub enum:ZoneSource = { TzEnvironment; EtcLocaltime;
EtcTimezone; NotFound; }`, deriving `Eq`, `Clone`, `Debug` and `Copy` — H-12's,
its third variant `/etc/timezone`'s. `pub struct:SystemZone = { string:name;
ZoneSource:source; bool:found; }` — H-12's, its `zone` the NAME the mechanism
gave: a program turns it into a zone with `zone_by_name` (cycle 0.6), whose
`ETimeZone`/`Unknown` refuses a name the table lacks, a POSIX rule string and
the empty `$TZ` among them, so `host` imports nothing from `zone` and raises
nothing. `pub func:host_system_zone = SystemZone() never fails` — the four
steps in order, stopping at the first that answers, each a private function:
(1) `$TZ` — the first entry of `environ()` that begins `TZ=`, read in place,
one leading `:` stripped, the rest the name verbatim, the empty value
included: a set `TZ` answers, and a POSIX rule string is reported as its text
— H-13.1's refusal of it is the lookup's, at cycle 0.6, and not this step's;
(2) `/etc/localtime` — `readlink` (89) into
`NTIME_PATH_MAX` bytes, the target and never the file, its length the
syscall's answer and no NUL looked for, a result that fills the buffer not an
answer, the name the tail after the last `zoneinfo/` that begins the target or
follows a `/`, and no such `zoneinfo/` or an empty tail not an answer; (3)
`/etc/timezone` — opened `O_RDONLY | O_NONBLOCK | O_CLOEXEC`, an `OwnedFd` at
once, whose drop closes it on every path out, one read of up to
`NTIME_PATH_MAX` bytes, a read that fills the buffer not an answer, the name
the bytes before the first newline, every other byte as the file holds it,
and an empty first line not an answer; (4) `{ "", NotFound, false }` — not
UTC. In every step, an error is that step's not answering, so nothing is
forwarded and nothing is left to fail but a trap. `SYS_READLINK` is a private
`fixed int64` beside the clocks' numbers, its source the kernel's table. The
umbrella re-exports the three names, 84 in all. H-1 and H-12 amended; H-13 …
H-16, S-8, S-18, S-20, §2's sentence and B-17 dated; the cycle README's
items restated at planning and ticked; cycle 0.6's `zone_by_name` item noted.*

*Alternatives declined:* **`ZoneId` declared now, holding a name** — a type
whose promise, a zone the table holds, no value of it could keep until cycle
0.6, and whose shape that cycle would change; **the system zone moved after
cycle 0.6** — `host`'s syscall shapes are measured while the library is small,
the cycle README's reason for the cycle's place, and the double of 0.3.3
reproduces all five of H-1's signatures; **`ETimeZone` declared in `zone` now,
and `host` refusing a rule string by its shape** — every program that reads a
clock, importing `host`, would owe a zone arm, which TM-017's decomposition
exists to spare it, and a shape test would be a second judge of a name beside
the table; **an errno forwarded, `EACCES` or `EIO`** — which errno means
"absent" is a list to keep, and a caller can do nothing with `EIO` it cannot do
with `NotFound`; **an empty `TZ` read as unset** — the GNU C library reads it
as UTC, so moving on to `/etc/localtime` would answer, in silence, a question
the environment did not ask; reported, the lookup refuses it and the program
decides (TM-019); **the first `zoneinfo/`, or any**, not one at a component's
start — a target that holds two names the second, and `myzoneinfo/` is no
directory of zones; **`posix/` stripped from a tail** — a rewrite of what the
machine says, where the lookup is the one judge of a name; **the whole of
`/etc/timezone`, or its first line trimmed of white space** — a byte the file
holds is reported, not interpreted; **`read_file` for `/etc/timezone`** —
unbounded: a link to `/dev/zero` is read until memory runs out; **a `close`
on each path, the verdict observed** — a careless path is a leaked descriptor,
and a read-only descriptor's close carries nothing the answer could use;
**`O_NOCTTY`** — the prelude's own stream open passes the three flags above,
and a terminal at `/etc/timezone` is a machine past what this library guards;
**H-1's fallible signature kept** — nothing in it can fail, and `never fails`
says so where it is called; **`while` loops for the steps' scans** — each
`while … decreases` arms `DecreasesViolated` in every program that imports
`host`, which owes twelve arms where a `for` over a range leaves it eleven
(`0.3.2.md` §1.7).

### TM-257 — the system zone's tests: one unit in a namespace of its own, thirty machines in one run and the lowest free descriptor held across every call; five units of `$TZ`, and one that makes by `execve` the environments the harness cannot; every exit but the belts seen red on a mutant of `host`; every single-site mutant of the system zone's section run, and each that exits 0 named with why

**2026-10-08, cycle 0.3.2 (the plan's PD-102). Dates `HOST.md` H-3, H-13,
H-14, H-15 and H-16 and `SAFETY.md` S-21; extends `TESTING.md` V-1m to an
environment.**

**What was found** (`0.3.2.md` §1). In a namespace of its own (TM-255),
`tests/unit/system_zone_etc.npk` asks `host_system_zone` thirty times, `/etc`
written between each, with no `TZ` and seven variables a careless step 1
would read as one: each case's source, name and `found`, and the lowest free
descriptor — what `open` hands out next — the same after the call as before
it. Five units set `TZ` through the harness (V-1e): a POSIX rule string, a
name behind a `:`, a `:` alone, a path, and the empty value; and
`tests/unit/system_zone_tz_raw.npk` makes, by `execve` of itself, the two
environments no harness line can — `TZ` the first entry and a second `TZ=`
after it, and entries of no, one and two bytes before the first `TZ=`. All
exit 0 on both legs, forty runs a leg. **Every single-site mutant of the
section was run**: 293, fourteen operators at every site each matches (the
plan's `mutate.py`). The compiler refuses 28; 237 are red on both legs; and
28 exit 0, none of which a unit here can tell from the section. Twenty are
equivalent — the same answer for every input, as `n == NTIME_PATH_MAX` beside
`n >= NTIME_PATH_MAX`, where no syscall returns more than it was asked for.
Six differ only on a link target of 4 096 bytes or more, which the kernel
refuses to make (`probe22`): the truncation refusal deleted or weakened,
three, and step 2's buffer or `readlink`'s cap a byte off, three. And two no
exit shows: step 3's `O_CLOEXEC` dropped, which only an `exec` during the
call could see, and step 3's buffer a byte short of its read, whose one-byte
overrun on a read of 4 096 bytes lands in the allocator's rounding, short of
its guard — measured. Of thirty-five named shapes of a careless
implementation, thirty-two are red and three exit 0: the truncation refusal
deleted, the target's length read by a scan for a NUL — the buffer is born
zeroed, so the scan stops where the syscall's answer does — and `O_CLOEXEC`
dropped. *(The plan's first draft claimed every case a careless
implementation gets wrong was a machine the unit writes, and named four
mutants no test could see; its verifier generated the section's single-site
mutants, and found ones a machine kills unseen, and one of the four,
`O_NONBLOCK` dropped, seen by a FIFO under an alarm. This decision's machines
are the ones that enumeration asked for.)*

**The decision.** *`tests/unit/system_zone_etc.npk`, `// stress: 40`, in a
user and a mount namespace of its own with an empty `/etc` (TM-255): nothing;
`/etc/timezone` alone; a link beside it — step 2 before step 3; a relative
link; a dangling link — the target, never the file; `zoneinfo/` not at a
component's start; two, the last; an empty tail; a regular file; the mark at
the target's start; a link of 4 095 bytes; `/etc/timezone` with no newline,
two lines, a CR before the newline, an empty first line, empty, a link to
`/dev/zero`, a directory, and 4 096 bytes; six more shapes of the mark — two,
the last ending the target; `.zoneinfo/`; `xzoneinfo/`, the mark at the
second byte; `Zoneinfo/`; `zoneinfo-leaps/`; `zoneinfo2/` — and five more of
step 3 — one byte; 4 095 bytes; a tab before the newline; a FIFO nothing
writes, under the unit's own `alarm` of five seconds, so an open that blocks
ends the process by `SIGALRM`, which the harness reads as red; and a
read-only `/etc` — each its exit, and each with the lowest free descriptor
held. Its environment holds seven names that a step 1 comparing a byte of
`TZ=` by anything but equality, or looking past an entry's start, reads as
`TZ`. `tests/unit/system_zone_tz.npk`, `system_zone_tz_colon.npk`,
`system_zone_tz_colon_bare.npk`, `system_zone_tz_path.npk` and
`system_zone_tz_empty.npk`, `// stress: 40`, each a `TZ` the harness sets; and
`tests/unit/system_zone_tz_raw.npk`, `// stress: 40`, its two environments by
`execve` (V-1m). Every exit was seen red on a mutant of `host` but the belts:
47, a directory, whose failed read is an empty file's path, which a mutant
reddens at 45 first; 48, a file of 4 096 bytes, passed by as `/dev/zero` is,
which a mutant reddens at 46 first; 58, the FIFO's answer, which the mutant it
is there for never reaches, the alarm ending the process first; each `$TZ`
unit's 11, the raw unit's too, not found beside `TzEnvironment`, which no single
site writes; and the raw unit's 14 and 15, whose misreadings a mutant makes in
its first image first, at 12. Every mutant that exits 0 is named with why in
the plan's §1.9; the six of the kernel's limit and the two no exit shows, in
dated notes under H-15 and H-16, with what holds each.*

*Alternatives declined:* **one unit per machine** — thirty files and thirty
namespaces for what one process asks in sequence, and the descriptor held
across all of them; **the cases built by the harness** — TM-255's declined
marker; **a timeout in the harness, to see the FIFO's hang** — machinery in the
runner, where the unit's own `alarm` turns a hang into a signal the runner
already reports; **a marker for an environment the harness cannot make** — a
second spelling, in the runner, of what `execve` takes in one call;
**asserting the close's verdict** — `OwnedFd`'s drop does not report it, and
the lowest free descriptor is what a leak moves; **no `// stress:`** — V-11
counts `host`'s five functions, and forty runs a leg cost the namespace unit
about 11 s of a full run.

# Cycle 0.3.2a — the adoption of compiler `7e91730`, ratified 2026-10-09

Two decisions, drafted at planning (`meta/roadmap/0.3/0.3.2a.md` §2, PD-105 and
PD-106, in that order), accepted by the orchestrator at the plan's
verification, and each measured at both compilers, the one this repository
leaves, `5fbaf4a`, and the one it adopts, `7e91730` — the libraries' one re-pin,
by the author's word of 2026-10-08. The first is the re-spelling the new
compiler requires, made at the OLD pin first, so that the old compiler testifies
it changed no answer; the second moves the pin.

### TM-258 — the read-only view: every slot a string's bytes reach is `fixed uint8[]` — forty-four in sixteen files, each one the new compiler refuses plain — and a parser takes one
> **Read with TM-264 (2026-10-22, cycle 0.4.0a).** The alternative declined
> below as one the compiler's D-341 would reopen — `bytes_view`'s result
> read-only, the slots that bind it, and `bytes_reserve`'s `from` — is taken
> at the re-pin that carries D-341's build: each is `fixed uint8[]`. The four
> slots written through stay plain. The text below is left exactly as written.

**2026-10-09, cycle 0.3.2a (the plan's PD-105) — the adoption of compiler
`7e91730`, its landing 103 (the compiler's D-348 step (ii), D-350, D-351).
Re-spells `src/core/bytes.npk`'s `bytes_extend` and `src/host/host.npk`'s four
readers, and thirty-four slots in fourteen test files; dates `SAFETY.md` S-22
and its example, `FORMAT_MODEL.md` F-16, cycle 0.4's README, and the comments
in `bytes.npk`, `limits.npk` and `probe10` that state a plain slice; and words
`check_no_view_returns`' message as S-22's note does. Five return types are
the batch's second decision's, written once the pin has moved.**

**What was found** (`0.3.2a.md` §1). At `7e91730` `string_bytes` returns
`fixed uint8[]`, the read-only view: a plain `uint8[]` converts to it, nothing
converts it back (`NITPICK-TYPE-007`), and a write through one is
`NITPICK-TYPE-086`. The unchanged tree is refused there at 32 distinct sites in
16 files, 85 when a site is counted once per root that reaches it, over 31
roots — the compiler side's list, which counts per root and was taken before
cycle 0.3.2's code, said 35 over 21 — and five of them are `src/`'s:
`bytes_extend_str`'s argument, and the four locals cycle 0.3.2 gave the system
zone's steps. Every one is a reader. Each re-spelling exposes the next — a local
made `fixed` hands its view to a helper's plain parameter — and letting the
compiler name each next slot until none was left finds 44: 39 parameters,
locals and fields, spellable at both pins, and five return types, which
`5fbaf4a` reads as meaning nothing (the compiler's DEF-247) and which the
batch's second decision writes. Each of the 44, undone alone, is
`NITPICK-TYPE-007` at `7e91730`, and none is written through: a write through
one and a `fixed` parameter reassigned, which `5fbaf4a` compiles in silence
(DEF-230, DEF-248), are `NITPICK-TYPE-086` and `NITPICK-ASSIGN-002` at
`7e91730`, and the tree holds neither. With the 39 re-spelled every file gives
`5fbaf4a` the codes and sites it gave before, and the full run is green there.

**The decision.** *Every slot a string's bytes reach is `fixed uint8[]` — the
locals that bind `string_bytes`'s view, the parameters it flows into
(`bytes_extend`'s source among them, a public function a writable buffer's view
still converts to), and the two test structs' fields that hold it; a function
that writes through its slice keeps `uint8[]`. A parser takes `fixed uint8[]`:
S-22 and F-16 say so in dated notes, and so does `check_no_view_returns`'
message, which quoted S-22's sentence, and cycle 0.4's README, whose parsers
meet it. Twelve slots stay plain, each written
through or reached by no string's bytes: `bytes.npk`'s `into` and two `room`s
and `civil_total_edges.npk`'s `bw`, written; `bytes_view`'s result, the six
test locals that bind it, and `bytes_reserve`'s `from`, each a view of a
`Bytes`' body.*

*Alternatives declined:* **every slot no write passes through, as
`nitpick-regex`'s RX-230 has it** — eight more: `bytes_view`'s result read-only,
its six readers and `from`. `bytes_view` is public, and a read-only result is
an API change of its own — a consumer's write through its answer reaches the
sink's `hidden` body, at both pins, measured — which the compiler's D-341,
`buffer`'s checked indexing, settled and not built at `7e91730` and naming
`bytes.npk` its consumer, will reopen; and nothing the new compiler requires
moves it. **A copy at each call** — an allocation for bytes nothing writes.
**The grouped `(fixed uint8[]):v`** — a re-pointable binding nothing here
re-points, and a spelling `5fbaf4a` cannot parse. **`string` parameters** — a
writable buffer's view would need a copy into a `string` first. **The five
returns at this step** — `5fbaf4a` would read each as meaning nothing, the
silent shape a re-pin does not write where the old compiler reads it.

### TM-259 — the adoption of compiler `7e91730`: LLVM 20.1.8; five returns of the read-only view; the self-check's cases 2 and 3 on a refusal of two codes; one report where the compiler's DEF-165 and DEF-164 made one; the lexer re-read; the statement form of `#unreachable()` compiles and `?|` stays; and the rest of the adoption list, each measured

**2026-10-09, cycle 0.3.2a (the plan's PD-106) — the adoption of compiler
`7e91730`, carrying its landings 83 … 103 over `5fbaf4a`: the libraries' one
re-pin, by the author's word of 2026-10-08. Moves `nitpick.toml`'s `llvm`;
amends `harness/selfcheck.py` (cases 2 and 3) and five headers; re-spells five
return types; strikes `meta/OPEN_QUESTIONS.md` O-N34; dates `lexical.py`,
`toolchain.py`, `stages.py`, three readings in `checks.py`, `BUILD.md`'s parse
counts, `CALENDAR.md`'s seal table, `VERIFICATION.md`'s literal, `span.npk`'s
and `cal.npk`'s notes and two rows of `tests/probe/README.md`; and marks TM-210,
TM-218, TM-221 and TM-245.**

**What was found** (`0.3.2a.md` §1). With TM-258's re-spelling the tree compiles
at `7e91730` as it did at `5fbaf4a`, every file's codes and sites the same, but
for what the pin itself moves. **LLVM**: `nitpick.toml` pins 20.1.2, the
compiler's pin is 20.1.8 (its D-349), and the runner refuses any other release
than its manifest's — at its self-check first, whose scratch trees copy the
manifest's row, so every case of the unchanged tree stops at its own toolchain
check, and one row moves both. **With the row moved, the self-check** fails
two cases: the wide literal its cases 2 and 3 read
reports `NITPICK-LEX-004` alone at `7e91730`, the compiler's DEF-164 keeping a
refused literal a token, so no `NITPICK-PARSE-002` follows — and a case about two
codes needs two. A checked narrowing of a non-constant, `NITPICK-TYPE-009`, beside
a mismatch, `NITPICK-TYPE-007`, is two codes at both pins. **Five functions
return a string's bytes** — `probe10`'s `view_of_param`, and the four refused
views of `view_escape/case3` and `case5`, `probe10b` and `probe10c` — and their
result is `fixed uint8[]`, a position `5fbaf4a` reads as meaning nothing (the
compiler's DEF-247): plain, each is `NITPICK-TYPE-007` at its `pass`, standing in
front of the four refusals' `NITPICK-BORROW-001` and `-012`, which return once it
is spelled. **Five headers' counts**: DEF-165 reports a struct literal writing
several sealed fields once (`probe15`, `probe20`, `probe21`), and DEF-164 reports
`probe14`'s payload once, at its `(`, and `probe02d`'s literal without its
`PARSE-002`. **The cycle README's adoption list**, each item measured at both
pins: the statement form of `#unreachable()` compiles at `7e91730` — its
DEF-225, our O-N34 — and is `NITPICK-TAINT-001` at `5fbaf4a`; `timestamp_since`'s
and `instant_since`'s `int128` arithmetic is inline at both legs under each pin's
LLVM, no object naming a symbol `npkrt.o` does not define; the compiler's lexer,
re-read (TM-202), moved a float's scan and a refused integer literal's token
and no span `lexical.py` finds, and part E is green at both; the builtin table
and the prelude name the same fifty-seven builtins and sixty-three public
functions at both pins, so `check_purity`'s list stands, and `check_call_edges`
reaches no symbol outside its allowlist; the emission's names are
`npk.<module>.<name>` as before; and `src/`'s `#wild_slice` sites wait, the
compiler's D-341 being settled and not built at `7e91730`. **The emission**
moves in text and in nothing a check reads: a type id by one for every type
interned after the prelude's `Writer` (landing 103), the site table by the
prelude's six frac sites (landing 97), and the derived `Debug` bodies by their
template's drops (landing 95); `check_call_edges`, `check_wide_types` and
`check_purity` read the same at both pins, function by function.

**The decision.** *Adopt `7e91730`. `nitpick.toml`'s `llvm` is 20.1.8, and the
self-check's trees follow it. Self-check cases 2 and 3 read `TWO_CODES`, a
refusal of `NITPICK-TYPE-009` and `NITPICK-TYPE-007`; the wide literal stays the
verdict mechanism's `npkc` specimen, which one code serves. The five functions
return `fixed uint8[]`, written once the pin has moved. The five headers name
what the compiler reports, each with a dated note: `probe15`, `probe20` and
`probe21` one `NITPICK-TYPE-079`, `probe14` one `NITPICK-PARSE-001` at its `(`,
and `probe02d` `NITPICK-LEX-004` alone, its `expect-error-at` following the
note's lines. `span` keeps `r ?| #unreachable()` — the spelling both compilers
accept — and O-N34 is struck. The lexer's re-read is recorded in
`lexical.py`'s header, and every reading this list makes is recorded where its
statement stands.*

*Alternatives declined:* **20.1.2 kept, through the libraries' private copy** —
no package source serves it, the compiler's D-349 moved for that reason, and CI
would pin a release nobody can install; **cases 2 and 3 kept on the wide literal**
— red at `7e91730` for a reason neither case is about; **one code in case 3's
fixture** — the case is a header that omits one of two reported codes, and one
code leaves nothing to omit; **`span`'s two sites respelled as the statement form**
— nothing gained, and a spelling the old compiler refuses, in the subcycle whose
first step is judged there; **the five returns at TM-258's step** — `5fbaf4a`
would read each as meaning nothing (DEF-247), the silent shape a re-pin does not
write where the old compiler reads it; **the headers' old counts kept, the
runner excusing them** — a header names what the compiler reports, or B-7c is
not a rule.

# Cycle 0.3.3 — the double, ratified 2026-10-13

Three decisions, drafted at planning (`meta/roadmap/0.3/0.3.3.md` §2, PD-110 …
PD-112, in that order), accepted by the orchestrator at the plan's
verification, and each measured at compiler `7e91730`. The first is the
instrument the double stands under, in a commit of its own: the rule two of
this cycle's plans handed on for it. The second is the double, which the
language makes a value; the third, its tests.

> **Dated 2026-10-15 at cycle 0.3.4, cycle 0.3's close — the acceptance's
> path, a note and no decision.** For this batch, *"accepted by the
> orchestrator at the plan's verification"* reads: accepted at the plan
> verifier's PASS by the Team seat's manager, which ran the subcycle's chain
> in the orchestrator's role under the orchestrator's delegation, and confirmed
> by the orchestrator at its review of the chain on 2026-10-13, before the
> merge (the workbench's `RECORD.md`, that date). The paragraph is left as
> written.

### TM-260 — `check_layering` reads the double's imports as it reads `host`'s: every `.npk` under `tests/double/` imports what B-17 lets `host` import, `host` itself, or another file of the double, and nothing else

**2026-10-13, cycle 0.3.3 (the plan's PD-110). Dates `BUILD.md` B-17 and
`TESTING.md` §2's `check_layering` row.**

**What was found** (`0.3.3.md` §1). Cycles 0.3.0 and 0.3.2 each handed the
double on with the same rule — "`check_layering` reads its imports as it
reads `host`'s" (`0.3.0.md` §7, `0.3.2.md` §7) — and the check reads `src/`
alone: three files under `tests/double/`, importing `fmt`, the umbrella and a
unit, each pass it as it stands.

**The decision.** *`check_layering` reads every `.npk` under `tests/double/`
by the walk it reads `src/` with, and holds each `use` to what B-17's row lets
`host` import — `span`, `zone`, `cal` and `core` — to `host` itself, whose
types the double's readings return and whose functions its machine side
calls, or to another file of the double; anything else is a finding, the
umbrella and every file of `tests/` outside the directory among them. Its
headline counts the double's edges and files beside `src/`'s. It is the one
directory of `tests/` the check reads. Three plants, each unseen by the check
before it: the double importing `fmt`, beside a control importing `zone`,
which B-17 draws for `host`; the umbrella, beside `host`; and a unit, beside
another file of the double.*

*Alternatives declined:* **a check of its own** — a twenty-third row in
`TESTING.md` §2 for one directory, where the rule is B-17's and the walk this
check's; **every file of `tests/` read** — a unit imports what it tests, the
umbrella among them, and has no layer; **`zone` refused to the double** — its
rule is `host`'s, and B-17 draws that arrow for `host`, which takes none
(TM-256), as the double takes none; **the double's imports held by review** —
two plans handed the check on, and three plants show what review would have to
see.

### TM-261 — the double is a value, and the substitution a type: `tests/double/host_double.npk` declares `HostReadings`, H-1's five readings as a trait, the machine's `host` behind it and `FakeHost` beside it; H-9's setters take the double they set, and a clock-dependent function is generic over the seam
> **Read with TM-265 (2026-10-22, cycle 0.4.0a).** A module binding with NO
> initialiser, which this decision measured as a read-only zero whose plain
> write the legs disagreed on, is `NITPICK-TYPE-055` at the declaration since
> compiler `2e1cb4a` — the candidate raised at this decision's planning, fixed
> as the compiler's DEF-250 (landing 114). No form makes module storage
> writable, as before, so the decision stands; the text below is left exactly
> as written.
>
> **Corrected 2026-10-15 at cycle 0.3.4, cycle 0.3's close — a dated note, no
> new decision.** The words it gives as *"the compiler's D-211"* — *"module
> state is `fixed` … keep mutable process state in `main`'s scope where it
> flows through the calls that need it"* — are `NITPICK-TYPE-055`'s message at
> the pin, which cites D-211 (the compiler's `src/frontend/type_stmt.npk` at
> `7e91730`); D-211's own are *"mutable process state lives in `main`'s scope
> and flows explicitly"* (its `meta/specs/DECISIONS.md` at the pin). The
> refusal is D-211's, as the sentence says. Found by the cycle's documents
> audit, TA-10. The decision stands as decided.
>
> **The author's decision too (2026-10-15, cycle 0.3.4).** Its amendment of
> `HOST.md` H-9 and H-10 went to the author as the workbench's question 28, and
> his answer, at 2026-10-13 20:53, accepted it as recommended — *"i'm fine with
> those recommendations for questions 27-29."* — so H-9 and H-10 stand as
> amended, and whether the library exports the seam waits for cycle 1.0. The
> text below is left exactly as written.

**2026-10-13, cycle 0.3.3 (the plan's PD-111). Amends `HOST.md` H-9 and H-10
by dated notes; marks TM-249 and TM-256, the two decisions that named the
double; answers cycle 0.3.2's question whether the double needs a setter for
the zone (`0.3.2.md` §7): it does, `fake_set_zone`.**

**What was found** (`0.3.3.md` §1), at compiler `7e91730`. (1) H-9's three
setters — `fake_set_utc = NIL(Timestamp:t) never fails` and its two siblings
— set a reading a later call reads back, and nothing a module declares keeps
one between two calls: no form measured (`0.3.3.md` §1.2 names each) makes
module storage writable. Among them, a plain module-level binding with an
initialiser is `NITPICK-TYPE-055` (the compiler's D-211: *"module state is
`fixed` … keep mutable process state in `main`'s scope where it flows through
the calls that need it"*), a write into a part of a `fixed` one
`NITPICK-TYPE-086` (D-287), an initialiser that calls `NITPICK-TYPE-035`
(D-165), and a `fixed atomic<int64>` takes no initialiser at all —
`NITPICK-ASSIGN-001` with none, `NITPICK-TYPE-007` with a literal. A binding
with NO initialiser is not refused: it is emitted as a read-only constant
zero, and a plain write to it ends the program at -O0 and is dropped at -O2,
the legs disagreeing — a compiler-defect candidate raised to the compiler's
seat at this planning, on which nothing here relies. The compiler's own double
that needs state, its schedule explorer's shim, is hand-written IR for that
reason (D-298: *"the language will not gain mutable module state for a test
harness's sake"*). (2) H-10's *"the harness
links whichever `host` object it was told to"*: there is no `host` object.
`npkc` compiles the whole graph a root reaches (TM-117), and takes one root
and no flag that maps a path or a root to another file — its usage line at the
pin, and an unknown flag exits 2 — so a `use` line names one file, always.
(3) What does compile and run, both legs: a trait whose five methods are H-1's
readings, implemented by a struct whose methods call `host`'s and by a struct
that holds readings; a function bounded by the trait, instantiated with both
in one program; setters taking the struct by pointer. A root importing it owes
`host`'s eleven identities and no more. (4) The double as first drafted gave
a caller of the seam fewer answers than `host` gives one — no kernel errno,
which `host_now_utc`, `host_now_boot` and `host_clock_res` forward (S-5); no
refusal of a boot reading or a resolution, which `timespec_ns` makes; no
nanosecond field outside one second, which `timestamp_of` refuses
(`NanoRange`); no resolution but 1 ns; and no reading that moves between two
readings of one call — against the cycle README's *"every clock-dependent
behaviour reproducible"*, the plan's second verification found. What compiles
and runs, both legs: an `Error?` field a reading fails with, a dynamic
operand that arms nothing; and a struct holding a pointer to the double, whose
readings, taking that struct by loan, write the double through it.

**The decision.** *The double is a value, and the substitution a type.
`tests/double/host_double.npk`, `mod:host_double`, declares the seam,
`pub trait:HostReadings` — H-1's five readings, each named without its
`host_` prefix: `now_utc = Timestamp(Self:self)`, `now_instant =
Instant(Self:self) never fails`, `now_boot = Instant(Self:self)`, `clock_res =
Duration(Self:self, HostClock:which)` and `system_zone = SystemZone(Self:self)
never fails`, H-1's results and `never fails` where H-1 says it, the receiver
the one parameter added, and `host`'s own `HostClock`, `SystemZone` and
`ZoneSource`; `MachineHost` and `machine_host()`, the machine's host behind
it, each method one call of `host`'s; and `FakeHost` and `fake_host()`, the
double — its fields `hidden`, so a test reads it through the seam, as it reads
the machine: the realtime clock as the kernel hands it, seconds and
nanoseconds, the monotonic and boot readings, and the zone's name and source;
its start the epoch, both instants at 0 ns and no zone. H-9's three setters
take the double they set — `fake_set_utc = NIL(FakeHost->:h, Timestamp:t)
never fails`; `fake_set_instant = NIL(FakeHost->:h, Instant:i) never fails`,
which sets the clock `i` names and no other; `fake_advance = NIL(FakeHost->:h,
Duration:d) never fails`, which moves every clock by `d`, the instants by
`instant_add` and the realtime pair by `d`'s seconds and remainder and one
borrow or carry — and `fake_set_zone = NIL(FakeHost->:h, string:name,
ZoneSource:source) never fails` sets the fifth reading, a copy of the name.
**Every other answer `host` gives a caller is a setter's too**:
`fake_set_utc_raw = NIL(FakeHost->:h, int64:secs, int64:nanos) never fails`,
the realtime as the kernel would hand it, unchecked, so a second outside the
range or a nanosecond field outside one second is refused where it is read,
`YearRange` or `NanoRange`, as `host_now_utc` refuses the kernel's;
`fake_set_res = NIL(FakeHost->:h, HostClock:which, Duration:d) never fails`,
each clock's resolution, 1 ns at the start, the machine's for all three (H-4's
note); and `fake_refuse_utc` and `fake_refuse_boot`, `NIL(FakeHost->:h,
Error:e) never fails`, and `fake_refuse_res = NIL(FakeHost->:h,
HostClock:which, Error:e) never fails`, each fallible reading refused with
`e` from then on, forwarded verbatim as `host` forwards the kernel's errno
(S-5) and relays `ETimeValue` — a prelude errno a test names, or
`ETimeValue` for `timespec_ns`'s refusals — until that reading is set again;
time passing sets nothing, and the monotonic reading, `never fails`, has no
refusal. **And a reading that changes per call**: `SteppedHost<S: FakeStep>`,
made by `stepped_host = SteppedHost<S>(FakeHost->:h, move S:step) never
fails`, holds a pointer to a `FakeHost` the test owns and answers each of the
five readings as that double answers it, then runs `S`'s `between = NIL(Self:self,
FakeHost->:h) never fails` on it — `FakeTick`, an advance per reading, or a
step the test writes — so between any two readings of one call the double
moves however a test sets it, a suspend, a refusal or a step back among them.
`FakeHost`'s readings are built as `host` builds its own: a refusal it was
handed first, as `host`'s forwarded errno comes before its reading; the
realtime through `timestamp_of`, so a reading past the range is `ETimeValue`,
H-8's refusal, where its caller reads it; the zone found unless its source is
`NotFound`, whose name is then empty — H-12's invariant, kept by the reading —
its name a copy moved into the answer; and each clock's resolution its own.
So every answer H-1's five signatures let a caller meet is one a test sets
(`0.3.3.md` §1.4b). A clock-dependent function takes
`<H: HostReadings>`, and is instantiated with `MachineHost` in a program and
`FakeHost` in a test: a build-time substitution, statically dispatched, and no
runtime flag. Nothing in `src/` changes; H-1's five functions and H-11 stand
as written. What the double cannot do is test `host` (TM-249): it stands
beside `host`, not in it.*

*Alternatives declined:* **H-9's setters as drafted** — nowhere to keep a
reading (finding 1); **the readings kept in the kernel** — a memory file at a
descriptor number the double reserves, or the environment — D-211's mutable
process state through another door, and syscalls in a double whose point is
to need none; **a second module named `host`, the five signatures exactly** —
its setters have nowhere to write either, and no flag or root swaps it in
(finding 2); **a harness marker that rewrites a test's `use` path** —
machinery in the runner and a small language, TM-255's declined alternative
for the same reasons, and the module it swaps in still has nowhere to keep a
reading; **the seam in `src/host/`** — public names, each a major version to
take away (`src/lib.npk`), beside H-1's *"nothing else"*, for a consumer no
cycle before 1.0 has; **`dyn HostReadings`** — dynamic dispatch where static
suffices, and the compiler's own advice against it on a path where
verification matters (its `TRAITS_REFERENCE.md` §5.2); **hand-written IR, as
the compiler's explorer is** — the compiler's form for what Nitpick cannot
express, and here Nitpick can, by passing the state; **`fake_advance`
refusing a negative span** — a machine's monotonic clock never moves back, and
a test that asks for one has written so, as `fake_set_instant` lets it write a
reading back in time; **the reach left as first drafted, its gap named** — the
acceptance, *"every clock-dependent behaviour reproducible"*, is the author's,
and every answer the double could not give is one a caller of `host` can
meet; **`timespec_ns`'s checks copied into the double**, a boot reading and a
resolution held as a `timespec` — a copy of a private helper of `host`'s,
where a caller meets `ETimeValue` with no detail whichever check refused it
(`meta/OPEN_QUESTIONS.md` O-X8), which `fake_refuse_boot` and
`fake_refuse_res` answer; **a reading that writes its double, the seam's
receivers `Self->`** — every host taken by pointer, the machine's too, for one
double's sake, where the pointer a `SteppedHost` holds does the same and the
seam keeps H-1's shape; **an advance per reading alone** — between two
readings a test may need any move, a suspend or a refusal or a step back, and
a step of its own gives each. *(Declined at first, and taken at the plan's
second verification: **a setter for the resolution** — "no reading a consumer
computes with, and every clock's here is 1 ns"; a consumer may compute with
it, and another machine's clock may be coarser.)*

### TM-262 — the double's tests: the double alone, the substitution under `// stress: 40`, and a fixed transcript as the `golden` stage's first member; every single-site mutant of the double run; and V-11 reads "every test of a `src/host/` function"

**2026-10-13, cycle 0.3.3 (the plan's PD-112). Amends `TESTING.md` V-11 —
the documents audit's TA-4 — and `CONTRIBUTING.md`'s line that restates it;
gives `nitpick.toml` a `golden` entry; dates `tests/README.md`'s `golden/` row
and the manifest's note on the stage.**

**What was found** (`0.3.3.md` §1). The `golden` stage is implemented and
exercised by the self-check alone, case 4: `tests/golden/` is empty and has
no entry. V-11 says *"`// stress: 40` on everything that reads a clock"*, its
second sentence scopes it to `src/host/`'s five functions, and
`tests/probe/probe03_timespec_sys.npk` reads two clocks through `sys`, once
(the documents audit's TA-4).

**The decision.** *Three test files. `tests/unit/double_readings.npk`, the
double alone, through the seam: its start; each setter, what it moves and what
it does not; `fake_advance`'s borrow and carry; the realtime at the range's
last nanosecond and one past it, refused, while both instants answer, and
before its first; the zone, the empty name of a set `TZ`, and `NotFound`'s
empty name; every reading the same twice; two doubles apart — and every other
answer a caller of `host` can meet: each clock's resolution set, and refused
with an identity; the realtime handed as the kernel would, refused by
`NanoRange` and by `YearRange`; the realtime and the boot clock refused with
an errno or `ETimeValue`, verbatim, held while time passes and the other
clock is set, and lifted when the reading is set again; and a reading that
changes per call — a `SteppedHost` under a step of the test's own, a suspend
between two readings of one call, and under `FakeTick`, each reading what its
double answers, the double a tick on after each, a refusal forwarded through
it and a refused reading stepped too.
`tests/unit/double_substitution.npk`, `// stress: 40`: one generic function
reads all five readings, instantiated with `FakeHost` — exactly what was set,
values no machine gives — and with `MachineHost` — the machine's: the
realtime second inside `probe03`'s window, each instant on its clock, each
resolution in (0, 1 s], a zone found only with a source — and the double read
again after the machine, unchanged. `tests/golden/double_transcript.npk`, the
`golden` stage's first member, and its `double_transcript.txt`: a consumer's
line — the civil time in UTC, the time since it started by each instant's
clock, the zone — after each step of a fixed sequence on a fresh double: the
start, asked twice; 1.5 s passing; `TZ` set; the wall clock stepped back an
hour while the monotonic clock runs on; a suspend of a minute the boot clock
counts and the monotonic does not; 0.25 s more; the realtime at the range's
last nanosecond, and one past it, refused; and the sequence on a second double
writes the same bytes. Every line of the golden is re-derived with Python's
`datetime`, never copied from the run. `nitpick.toml` gains a `golden` entry
over `tests/golden/`. Every single-site mutant of the double is generated and
run against the three; each is refused by the compiler, red, or named with
why; and named mutants reach each exit no single-site mutant reaches first, so
every exit is seen red but the belts each header names.
V-11 reads "`// stress: 40` on every test of a `src/host/` function" — so
`probe03`, which asks `sys` the `timespec`'s shape, and the double's two tests
that read no clock carry none, and the substitution, which reads the machine
through the seam, carries it.*

*Alternatives declined:* **the transcript held by a literal inside the
program** — the expected text's home would be the program that prints it,
where the `golden` stage holds the bytes to a committed file and both legs to
each other; **`// stress: 40` on the transcript** — the harness holds the
first run's bytes of a leg to the golden and the other thirty-nine by their
exit alone, so the forty would add a claim it does not check; **a heap bound
on the double** — its one owner, the zone's name, is replaced by assignment,
measured flat over a hundred thousand settings, and test infrastructure is not
what `heap:` was built to hold; **V-11 left to read "everything that reads a
clock", and `probe03` given `// stress: 40`** — the probe asks the
`timespec`'s shape, which forty runs ask forty times.

# Cycle 0.4.0a — the adoption of compiler `2e1cb4a`, ratified 2026-10-22

Three decisions, drafted at planning (`meta/roadmap/0.4/0.4.0a.md` §2,
PD-201 … PD-203, in that order), accepted by the orchestrator at the plan's
verification, and each measured at both compilers: the one this repository
leaves, `7e91730`, its landing 103, and the one it adopts, `2e1cb4a`, its
landing 140 — the libraries' one re-pin, by the author's word of 2026-10-22,
two pins on, since this repository did not take the adoption of `c9baa9e`
(landing 118). The first two are made at the OLD pin, so that the old compiler
testifies they changed no answer; the third moves the pin.

### TM-263 — the view's freeze met: `bytes_reserve`'s two views are a block of their own, ended before its overwrite; `bytes_view_lifetime.npk` holds no view across a push; and `probe19` asks the `Copy` judgement of `Bytes`, an owning type of this library's own

**2026-10-22, cycle 0.4.0a (the plan's PD-201) — the adoption of compiler
`2e1cb4a`, its landings 128 (the compiler's D-341) and 124 (D-359). Re-spells
`src/core/bytes.npk`'s `bytes_reserve`, `tests/unit/bytes_view_lifetime.npk`
and `tests/probe/probe19_pod_owner_refused.npk`, each a spelling both compilers
accept; dates `SAFETY.md` S-18e and S-18h and the probe README's row; and
marks TM-185.**

**What was found** (`0.4.0a.md` §1). Every file compiled as a root reports at
`2e1cb4a` the codes and sites it reports at `7e91730` but nine. Eight reach
`bytes.npk`'s line 140, `b.body = move(fresh);`, which is `NITPICK-BORROW-015`
twice — the write to `b.body` under `from`'s view of `b.body.ptr`, and the move
of `fresh` under `into`'s view of `fresh.ptr` — since a `#wild_slice` over a
managed header's pointer is a view of its owner (D-341), held to the end of the
block that declares it (the compiler's D-325). Both views are dead after the
copy, so this is the freeze's lexical reach, not a use-after-free of the
library's own. `bytes_view_lifetime` is refused twice more, at the push that
follows each held view, 77:63 and 107:63: §2's is the use-after-free the file
was written to show — its last read gives the allocator's poison, 170 on both
legs at `7e91730` — and §1's, which grows nothing, is refused the same way,
since what the compiler reads is the call, which can grow the sink. Measured
call by call: while a view lives, the six calls that can grow a sink are
refused at their argument, and the five that cannot are not. And `probe19`'s
`impl:string:Copy` is `NITPICK-TYPE-099` at `2e1cb4a` where it was
`NITPICK-TYPE-087`, the orphan rule asked first: `string` is a builtin and
`Copy` the prelude's.

**The decision.** *The copy in `bytes_reserve` and its two views are a block of
their own, ended before the overwrite — D-341's own words for this file; the old
compiler emits the same code for it but the site table's lines. Every view
`bytes_view_lifetime` takes is a block of its own, ended before the next push;
§1 takes its view again after its pushes and reads the bytes the first view
read; §2's last read leaves the file, its refusal asserted by the batch's third
decision. `probe19` claims `Copy` for `Bytes`, declared in this tree and owning
a `buffer`: the orphan rule admits the impl and the judgement refuses it,
`NITPICK-TYPE-087`, at both compilers.*

*Alternatives declined:* **the checked spellings D-341 builds — `fresh[i] =
b.body[i]`, and no view at all** — a spelling the old compiler refuses, since a
`buffer` has no checked index there, so it cannot be made at the old pin; and
each slice's guard is the compiler's already (S-17c). The batch's second
decision reads every site where it stands. **The views' declarations moved
below the overwrite** — they are the copy's source and target, which the
overwrite ends. **`bytes_view_lifetime`'s §1 retired with its stale read** — it
is the control TM-139 asks for: a sink that does not grow, whose bytes a later
view reads. **`probe19` re-headed to `NITPICK-TYPE-099`** — it would assert the
orphan rule and no longer S-18h's claim. **A struct declared in the probe** —
admitted and refused alike, measured; `Bytes` is the library's own owning type,
which a consumer's `Vec<Bytes>` would make the element.

### TM-264 — `bytes_view` returns the read-only view: its answer, every slot that binds it and `bytes_reserve`'s `from` are `fixed uint8[]`; and `src/`'s nine `#wild_slice` sites stand where they are, each measured at the pin that builds the compiler's D-341
> **Read with TM-266 (2026-12-17, cycle 0.4.0b, step 6b).** *`src/`'s nine
> `#wild_slice` sites stand where they are* was true at `2e1cb4a` and is forced
> at `84f79d41`: the compiler's `wild` door (D-223) refuses a managed header's
> `.ptr` counted by anything but its own `.len`, and `bytes.npk`'s six sites
> (`NITPICK-BORROW-011`) are re-spelt on the buffer's own checked access, so
> `bytes.npk` holds none of the nine now and `vec.npk`'s four remain. The
> alternative declined below, *`bytes.npk`'s other sites on the checked index*,
> with its "a later subcycle that wants a check the slices do not give may take
> it then", is taken, in the subcycle the pin forced (0.4.0a's PD-202 named it
> a later one). The text below is left exactly as written.


**2026-10-22, cycle 0.4.0a (the plan's PD-202) — the cycle README's adoption
list, its first item, owed at a pin that builds D-341 (landing 128): the nine
`#wild_slice` sites of `src/` and `bytes_view`'s result. Re-spells
`src/core/bytes.npk`'s `bytes_view` and `bytes_reserve`'s `from`, and the seven
test locals that bind `bytes_view`'s answer; dates `SAFETY.md` S-22's
exemption, the comments in `bytes.npk` and `src/lib.npk` that state the sink's
seal, and the cycle README's hand-on; and marks TM-258.**

**What was found** (`0.4.0a.md` §1). `bytes_view`'s answer was a writable view
of the sink's `hidden` body at both compilers: a consumer's write through it
read back 65 where the sink had written 97. Returned as `fixed uint8[]`, the
write is `NITPICK-TYPE-086` where it is written, and a plain slot binding the
answer `NITPICK-TYPE-007`, at both compilers — so the re-spelling is made at
the old pin, as TM-263's is. Seven test locals bind the answer, none written
through, and `bytes_extend`'s source takes it as it is. And D-341 reaches
`src/`'s nine sites as its notice said, each measured where it stands: the
four of `vec.npk` lay a slice over a `Vec`'s `wild` pointer, which the belt
roots at the pointee, so they freeze nothing; `bytes_push`'s and
`bytes_extend`'s `room` views are written through, and the writes land in the
view and in `b.len`, a field the view does not reach; `bytes_view`'s travels
up to its caller, so a caller holding its answer across a growing call is
refused at that call; and `bytes_reserve`'s two are TM-263's block.

**The decision.** *`bytes_view` returns `fixed uint8[]`, the read-only view:
no byte of a `Bytes` is a consumer's to write but through the sink's own
functions. The slots that bind its answer, and `bytes_reserve`'s `from`, which
the copy only reads, are `fixed uint8[]`; the four slots written through —
`bytes_reserve`'s `into`, the two `room`s and `civil_total_edges.npk`'s `bw` —
stay plain. The nine `#wild_slice` sites stand where they are: each view is
tied to its owner by D-341's belt or roots at a `wild` pointee, and each
slice's guard is the compiler's (S-17c).*

*Alternatives declined:* **the plain result kept** — a write path into a
`hidden` body for no caller, the one place the seal did not reach. **The
checked byte view D-341 builds, `b.body[0i64...b.len]`, as the body** — the
same view of the same bytes, held the same way, and a spelling the old
compiler refuses, in a subcycle whose re-spellings are judged there first.
**`bytes.npk`'s other sites on the checked index, `b.body[i]`** — the slices
are held to their owner by the belt and checked by the compiler's guard
already, so the spelling would move every site and change no answer; nothing
the new compiler requires moves them, and a later subcycle that wants a check
the slices do not give may take it then. **`bytes_view` removed** — a consumer
of a sink reads its bytes without a copy through it, and `bytes_take` copies.

### TM-265 — the adoption of compiler `2e1cb4a`: part E's third half without the numeral the compiler refuses; a view held across a growing call and an orphan impl, each a refusal a probe asserts; the lexer re-read; the reserved words and a module binding with no initialiser re-measured; the rest of the adoption list, each measured; and CI pinned, its LLVM asset's digest checked before the asset is unpacked

**2026-10-22, cycle 0.4.0a (the plan's PD-203) — the adoption of compiler
`2e1cb4a`, carrying its landings 104 … 140 over `7e91730`: the libraries' one
re-pin, by the author's word of 2026-10-22. Amends `harness/selfcheck.py`'s
part E; adds `tests/probe/probe10d_view_held_across_growth_refused.npk` and
`tests/probe/probe19b_orphan_copy_refused.npk`; dates `lexical.py`, three
readings of `checks.py`, `BUILD.md` §7 and its parse counts, the counts beside
five tags, `TESTING.md`'s literal reader, `SAFETY.md` S-18e and S-18h,
`HOST.md`'s module storage, the double's header, the view notes of `bytes.npk`,
`core.npk` and `src/lib.npk`, `vec.npk`'s note on `Copy` and
`OPEN_QUESTIONS.md` O-N25; marks TM-139, TM-171, TM-211, TM-231 and TM-261;
and moves CI to the pin, in a commit of its own after this one.**

**What was found** (`0.4.0a.md` §1). With TM-263's and TM-264's re-spellings
every file compiles at `2e1cb4a` as it does at `7e91730`, its codes and sites
the same, and the full run there is red at its self-check alone: part E's
third half asks the compiler to read 22 spellings of a number, and one,
`86400_i64`, is `NITPICK-LEX-003` there — a numeral's digit run ends in a digit
since landing 135 (the compiler's DEF-190) — so the program holding them builds
nothing. Every other spelling reads as before at both pins, the literal reader
reads each the same, and no span `harness/lexical.py` finds moved. The compiler
now refuses two things this library wrote down as hazards: a view `bytes_view`
hands back, held across a call that can grow its sink, is `NITPICK-BORROW-015`
at the call (D-341, landing 128), where at `7e91730` its read returned the
allocator's poison, 170; and `impl:string:Copy` is `NITPICK-TYPE-099`, the
orphan rule (D-359, landing 124), asked before the judgement — in this tree,
and in a consumer's of its own for `impl:Bytes:Copy`. Two readings this
repository recorded moved: a local declared `T:keyword` is `NITPICK-PARSE-001`
at the name, naming the keyword, where it was `NITPICK-PARSE-002` at the
declaration (DEF-258, DEF-259, landing 136), `result` alone keeping the old
report; and a module binding with no initialiser is `NITPICK-TYPE-055` at the
declaration (DEF-250, landing 114), where it compiled as a read-only zero whose
write the legs disagreed on — the candidate this repository raised. The
emission moves in text, by landing 115's attribute on every define, 126's site
table trimmed to the sites a program holds, and 105's drops in two programs,
and in nothing `check_call_edges`, `check_wide_types` or `check_purity` reads.
And TM-171's `fixed Weekday[7]` table, declined as not spellable, is spellable
since landing 123 (D-356). The adoption list, each item measured: the `int128` arithmetic is inline at
both pins, no object naming a symbol `npkrt.o` lacks; the builtin table and the
prelude name the same functions, so `check_purity`'s list stands; the
instances' unit compiles; and the nine `#wild_slice` sites are TM-264's.

**The decision.** *Part E's third half holds the 21 spellings the compiler
accepts, and names `86400_i64` beside them as the one it refuses; the literal
reader keeps reading it, which only a refused file can hold. `probe10d`
asserts the held view's refusal, its control the old compiler's 170, and
`probe19b` the orphan impl's, `probe19`'s question as it stood. `lexical.py`,
`checks.py`'s literal reader, builtin list and glue names, `BUILD.md` §7, the
double's header, `HOST.md` and O-N25 say what the new compiler does, each in a
dated note, and TM-139, TM-171, TM-211, TM-231 and TM-261 are marked —
TM-171's table, spellable now, weighed again and declined again. CI pins
`2e1cb4a`, its emission held to notice 140's `npkc.ll` row, and holds the LLVM
release asset it installs to a digest pinned in the workflow: downloaded to a
file and checked with `sha256sum -c` before it is unpacked, the cache keyed on
the digest as well as the version — the digest measured from the asset and
equal to the one the LLVM project's release attests.*

*Alternatives declined:* **TM-171's table taken, `weekday` read from a `fixed
Weekday[7]`** — its bounds check would guard an index the belt has already
held, and C-7's order would be stated twice (TM-171's marker has the
measurement). **`86400_i64` kept, and part E taught to expect its
refusal** — the third half asks whether the reader reads every number the
compiler reads, and a refused spelling is no number. **The literal reader
taught to refuse a trailing `_`** — it would decide nothing, since a file
holding one never compiles, and the reader would restate the lexer for a case
no shipped file can hold. **The stale read retired, with no probe** — the
refusal is the safety fix the compiler now makes, and a probe is what reddens
if a compiler stops making it. **No `probe19b`** — S-18h's note says a consumer
can claim `Copy` for no type it does not declare, and a claim no probe holds is
held by nothing. **The asset checked against GitHub's API digest at run time**
— a second service asked on every run, where a pin in the workflow is read by
review and moves only by a commit. **The cache left keyed on the version
alone** — it restores whatever was cached first, so a check that runs only
when the cache misses would guard nothing a hit restores. **Provenance
verified by `gh attestation verify` or `cosign`** — a tool and a trust root CI
does not have, for a check the pinned digest already makes.

# Cycle 0.4.0b — the adoption of compiler `84f79d41`, ratified 2026-12-17

Five decisions, drafted at planning (`meta/roadmap/0.4/0.4.0b.md` §2, PD-204 …
PD-208, in that order), accepted by the dispatching seat at the plan verifier's
PASS (`s2-ntime-0.4.0b-pv-0349`, on `c87e8c6`) and renumbered here in PD order,
each made true in the step named: the adoption of the compiler's landing 177d2v,
carrying its landings 141 … 177d2v over `2e1cb4a` (W-31), under the live rules
`MANAGEMENT/briefs/libs-live-rules-84f79d41-2026-12-15.md`, appended to only
during the cycle (Addenda G, H and I). **The compiler's `wild` door** (its D-223)
admits a managed header's `.ptr` into a `wild` slot uncast only at a builtin's
slot with that header's own `.len` as the count, and refuses `#ptr_add` on a
header's `.ptr` (`NITPICK-BORROW-011`); the unchanged tree was refused at 15
sites of `src/` (`bytes.npk` six, `host.npk` nine) and at 29 more in 12 test
files, the census 85 files compiling of 165 against 118 at `2e1cb4a` (`step0.txt`).
The first four spell, the fifth orders; the figures at the end are step 7's, as
run, and `meta/roadmap/0.4/0.4.0b.md`'s execution record is their source.

### TM-266 — `bytes.npk`'s six refused sites take the buffer's own checked access: the range `b.body[0i64...b.len]` for the views and the copy's target, the index `b.body[b.len]` and `b.body[b.len + i]` for the two appending writes, and the view's own `.ptr` and `.len` for `bytes_take` — and no `wild` crossing

**2026-12-17, cycle 0.4.0b (the plan's PD-204; step 2, `f91125a`, made at the
OLD pin first; `tests/unit/bytes_range_traps.npk` at step 3, `ff46a35`).
Re-spells `src/core/bytes.npk`'s `bytes_reserve`, `bytes_push`,
`bytes_extend`, `bytes_view` and `bytes_take`; adds the unit; supersedes
nothing — TM-264's *"`src/`'s nine `#wild_slice` sites stand where they are"*
stays as written under a dated note, the pin having forced them.**

**What was found** (`0.4.0b.md` §1, step 0). Six sites of `bytes.npk` — lines
141, 142, 165, 177, 411 and 451 at the unchanged tree — are
`NITPICK-BORROW-011`: each is `#wild_slice<uint8>(b.body.ptr, …)` or a pointer
read of a header's `.ptr`, counted by `b.len` of the sink (`Bytes.len`, the live
prefix) and not by the header's own `.len` (the buffer's capacity). The two
lengths are unequal by design, so no re-aim of the slice at the header's `.len`
is the same view.

**The decision.** *Each site is the buffer's own access, the first road of the
live rules' TYPE-085 (read in place, `x[i]` on a `buffer`) and TYPE-106 (write
`x[i]`, the header's own element access): `bytes_reserve`'s copy reads
`b.body[0i64...b.len]` into `fresh[0i64...b.len]`, `bytes_push` writes
`b.body[b.len] = x`, `bytes_extend` writes `b.body[b.len + i] = src[i]`,
`bytes_view` passes `b.body[0i64...b.len]`, and `bytes_take` binds that range
and reads its own `.ptr` and `.len`. TM-129's rule — the compiler's guard is the
bound (`SAFETY.md` S-17c) — stands: the slice is now over the buffer, one level
in, and the guard is the same compare. There is no `=>!` to assert, so nothing
for Addendum E's four conditions to carry, nothing for a `SAFETY.md` row to
promise and a unit to defend but the guard itself, and no assertion a fault in
`Bytes.len` could make false. The guards trap `OutOfBounds`, exit 94, as the
old slices' did (M1f, measured at both pins); the arm bills did not move, and
`bytes_range_traps` asserts that exit at the library's own sites, at `-O0` and
`-O2`, both pins, its mutant — the corruption removed — exiting 0.*

*Alternatives declined:* **Addendum E's crossing under a check at all six** —
`nitpick-regex`'s 0.3.0a shape: right but heavier, six crossings, six checks,
three or more units reaching a corrupted `Bytes` by `Mirror`, the arm bill
measured for each trap, and `bytes_extend`'s loop head between the check and the
use forcing the crossing into the loop; it is the fallback per site (step 3x),
which no site needed. **Keeping the `#wild_slice` and re-aiming it at `.len` of
the header** — the header's `.len` is the capacity, the sink's `len` the live
prefix, so the slice would show the uninitialised tail. **A `#wild_slice` over
a `wild` local made by `alloc`** — a second owner of the same bytes. And, at the
question this decision turns on, **Q-B4 (management's reading of Addendum E):
does a fix with no `wild` crossing satisfy "binds time's 15 sites the same
way"?** — **YES**, with two terms: each fix fails closed on a bad range (the
unit, exit 94) and the units' right-input results are unchanged (`q3_units.tsv`:
136 of 150 equal, the 14 as expected); ruled by `top_15`, 2026-12-16
(`r84L/t15_qb54.txt`). *Made true by:* `f91125a` (the six sites, at both pins),
`ff46a35` (the unit).

### TM-267 — `host.npk`'s three zone readers take the buffer's own checked range, read through its own `.ptr` and `.len`, and `read`'s count is the header's `.len`

**2026-12-17, cycle 0.4.0b (the plan's PD-205; step 2, `f91125a`, at the OLD pin
first). Re-spells `src/host/host.npk`'s `zone_from_localtime` and
`zone_from_timezone`, three sites (rows 13–15: `string_from_bytes(b.ptr, n)`
twice and `read(d.value, b.ptr, NTIME_PATH_MAX)`).**

*The decision.* *The answer's bytes are `fixed uint8[]:rv = b[0i64...n];`,
`string_from_bytes(rv.ptr, rv.len)`, and `read`'s count is `b.len`. `n` is the
kernel's returned length, already refused when `<= 0` or `>= NTIME_PATH_MAX`
(`HOST.md` H-15's four facts); the range makes it a checked prefix of the buffer
at the one statement that needs it, and `b.len == NTIME_PATH_MAX` by
`buffer_new`'s own contract.*

*Alternatives declined:* **`b.ptr =>! wild uint8->` with `n`, under a check** — a
crossing and a unit for a bound the compiler already holds. **`NTIME_PATH_MAX`
kept as `read`'s count** — it is the constant the buffer was made with, and the
door asks for the header's own `.len`. *Made true by:* `f91125a`.

### TM-268 — `host.npk`'s six `timespec` reads are read in place from a local `int64[2]` the kernel fills, `a[0i64]` and `a[1i64]` — Branch E, no crossing

**2026-12-17, cycle 0.4.0b (the plan's PD-206; step 3, `ff46a35`; Q-B1 ruled
(a)). Re-spells `src/host/host.npk`'s `host_now_utc`, `host_now_boot` and
`host_clock_res`, six sites (rows 7–12), each the two reads of one `timespec`.**

**What was found.** A `timespec` is two `int64` read at width 8 through
`#ptr_add<int64>(ts.ptr, k)`, which the door refuses on a header's `.ptr`
(`NITPICK-BORROW-011`) and which has no count slot, so the uncast road does not
exist for it: the fix is no pointer arithmetic or a crossing. Step 1's M3 measured
`a.ptr` on an `int64[2]` as `NITPICK-TYPE-019`, "has no member `ptr`", at both
pins, and `@a` accepted at both.

**The decision.** *`int64[2]:a = [0i64, 0i64];` is the local the kernel fills —
`sys(<SYS_CLOCK_GETTIME or SYS_CLOCK_GETRES>, clk, @a[0i64])` — and the reads are
`a[0i64]` and `a[1i64]`, the array's own checked index: no crossing, none of
Addendum E's four conditions to carry, `HOST.md` H-1's five public names
untouched.* **Q-B1 was a STOP for these six rows until answered**: ruled (a),
Branch E, by `top_15` 2026-12-16 23:48 (`r84L/t15_qb54.txt`) and by
`management_171`'s cell `qb1_elem` (exit 67 on all four legs,
`t16_qb1ans55.txt`). *Made true by:* `ff46a35`; `probe03` keeps the crossed shape
as the fixture of the compiler's question, test-held (below, TM-269).

*Alternatives declined:* **Branch X, one helper in `src/core/` holding the one
`=>! wild int64->` under its check** (Q-B1 (b)) — a public name and a core module
for a read the host performs, each changing `SAFETY.md` S-4's arm bill and the
umbrella's 84 names. **Branch X, the helper in `host.npk`** (Q-B1 (c)) — a sixth
public name is a specification change (`HOST.md` H-1's "five functions", and
`check_host_isolation` reads every public name `host` makes, TM-253). **Six
inline crossings under constant-true checks** (Q-B1 (d)) — `ts` is a local, so a
check can never fail and no unit can drive its failing branch (Addendum E's fourth
condition). **Byte assembly** (Q-B1 (e)) — eight `ts[i]` reads shifted into an
`int64` reinterpret the sign bit by a narrowing no S-15b range check can precede
for a negative `tv_sec`.

### TM-269 — the probes: each of the 29 sites is read SUBJECT or INCIDENTAL; a SUBJECT the compiler's reference now retires is re-baselined with its new claim a row of its own, an INCIDENTAL one re-spelt by the rulings' spellings

**2026-12-17, cycle 0.4.0b (the plan's PD-207; step 2 `f91125a` for the
spellings both pins accept — `probe03`, `probe08`, `probe22`; step 4 `f81df6f`;
step 4b `e44f30d`). Re-baselines `tests/probe/defect/generic_element_move/` case1,
case2, case4, case5 and the three `generic_owning_copy` cases; adds `probe03b`
and `case1b`, `case2b`, `case4b`, `case5b`; re-spells `probe06`, `probe06c`,
`probe12`, `probe12b` and `probe10`.**

**The decision.** *Rule 177(b), as Addendum D amends it, applied by analogy (this
repository's probes are not the fuzz corpus's generated files, so there is no
generator to edit and the program is edited in place): a SUBJECT whose claim a
line of the compiler's reference at `84f79d41` retires keeps its program, its
header's expectation becomes the reference's — the code and the site, the line
quoted, the old expectation kept and dated — and a new row tests what the
reference now says, its expectation written before its first run. An INCIDENTAL
site is re-spelt and the probe keeps its outcome. A SUBJECT no reference line
retires is a possible compiler fault: stop that row and send it to the compiler
manager.* So: `case1` and `case5` assert `NITPICK-TYPE-107` (at 112:31 and
100:19), `case2` `NITPICK-TYPE-097`, `case4` `-097` twice and `-104` once, and
each has its `b` row compiling; `probe03` keeps its crossings, test-held by `top_16`'s
ruling of 05:29 (a probe's fixture ships nothing; `r84L/t16_probe03_56.txt`), and
`probe03b` is the uncrossed twin, `NITPICK-BORROW-011` at 33:39.

**The questions the rows raised, and their rulings.** **Q-B2** (the spelling of
an owning element moved or read out of a `wild T->` field of a hand-rolled
`Vec<string>`; probe06, 06c, 12, 12b): **(a)**, `management_171`'s three
spellings — `move(v.items[i]) =>! string`; `b.items[k] =>! string` read; the
helper `vec_take` called `raw vec_take(@b, 0i64)` (relayed by `top_16`,
`libs55-relay-171.md`); each probe keeps its claim, its outcome and its `heap:`
figures. **Q-B3** (`probe10`'s `drop_view`): **(a)**, the block back by a `wild
int8->->` out-parameter, held at `f81df6f` where it met `BORROW-011` and
`BORROW-015` under it, then **(a′)** by `management_172`: `(@vblk) =>! wild
int8->->` at the call, an `exit 18` check that `v.ptr` is the block, and
`tail_view(vblk, …)`, at `e44f30d` (mutant A, the `drop_view` removed, 96 of 96;
`t17_m172_57.txt`). **TYPE-107's spelling** (found by this cycle's step 4):
the live rules' first spelling, `pass ((<-(#ptr_add<T>(…))) =>! T);`, is
`NITPICK-TYPE-046` at an unbounded `T`, so **Addendum I**
(`management_172`, 10:42:52): `pass move(<-(#ptr_add<T>(…))) =>! T;` or
`move(v.items[i]) =>! T` — `case1b` and `case5b`, `e44f30d`.

*Alternatives declined:* **re-spelling every probe to pass** — it would assert
the old claim with a construct the compiler now refuses, and a green suite would
say a thing about a program that no longer is that program. **Deleting the
refused probes** — they are the library's record of what the language did
(`defect/` is an index of compiler questions, TM-141, TM-142). And, for Q-B2: **a
refusal row per file (b)** — those four files are INCIDENTAL (they measure heap),
so a refusal row would assert nothing about the bound; **retiring the four (c)** —
`Vec<T: Copy>` refuses an owning element since 0.2.0b (TM-214), but `probe12`
is the leak twin the instrument keeps and the spelling was named in one line,
so (a). For Q-B3: **re-baselining the file to the refusal rows (b)**, which
loses what the pairing proved.

### TM-270 — the adoption's order: the old pin first, then the pin moves with the spellings only the new pin accepts, then CI, then the prose, then the suites' counts and the old-pin leg

**2026-12-17, cycle 0.4.0b (the plan's PD-208; steps 2, 3, 4, 4b, 5, 7 and 6b —
`f91125a`, `ff46a35`, `f81df6f`, `e44f30d`, `1900bff`, the record `a1f02ed`,
and this commit).**

**The decision.** *0.4.0a's discipline: the old compiler can say a re-spelling
changes no answer. Step 2 made the probes' spellings both pins accept and the
`src/` spellings step 1's M1 showed both pins accept (M1a–M1e, M2), each with the
old pin's own full run (`RED -- 146 unit(s) of 148 passed`, the namespace two
alone; the census at `2e1cb4a` 165 files, 0 differ); steps 3 and 4 moved the pin
with the spellings only the new pin accepts; step 5 pinned CI — the commit, LLVM
20.1.8 and the asset's digest `1ead36b3…`, the emission row `f31c741f…` /
40,468,808 B — in a commit of its own; step 7 ran the suites at both pins; this
commit is the prose. Where a spelling is a one-way door (`nitpick-regex` 0.3.0a
§1.3: `b.buf[i]` was `NITPICK-TYPE-007` at the old pin) the order does not exist
and the plan says so; here every `src/` spelling was accepted at both pins, and
only the timespec's `int64[2]` read and the probes the pin re-baselined are the
new pin's.*

*Alternatives declined:* **One commit** — a failed step would lose the evidence
each commit carries.

**The figures, as step 7 ran them** (`0.4.0b.md`'s record §3, `r7_new` and
`r7_old`): at `84f79d41`, **`RED -- 152 unit(s) of 154 passed`** — the two units
that enter a user namespace and exit 20 here, `probe22_private_etc` and
`system_zone_etc` (this machine's `max_user_namespaces 0`; CI's runner lifts it);
at `2e1cb4a`, step 2's tree, `RED -- 146 unit(s) of 148 passed`, the same two. 171
`.npk` (10 `src/` + 161 `tests/`); the census 171 files, 119 compile, 52 refused;
`refusals.py` 52 pass, 0 fail at `84f79d41` and 47 and 0 at `2e1cb4a`; `BORROW-011`
at one site, `probe03b`'s, and none in `src/`. **Q-B5 and Q-B6 were not raised**:
the self-check was GREEN at `84f79d41` (step 0: 12 of V-14's 13 cases, 119 planted
violations) and every touched file greps 0 for a lock, a spawn, a thread or an
`await` at every step.

### TM-271 — `check_no_format_string` is live, and reads what a function does with a text it is given: a copy, or its length, and nothing else

**2026-12-31, cycle 0.4.0 (the plan's PD-149; step 1).**

**The decision.** *Every function of `src/` outside `src/host/` that takes a text
parameter uses it only as an argument of a copy — `bytes_extend_str(<sink>, p)`,
`bytes_extend(<sink>, p)`, `bytes_extend(<sink>, string_bytes(p))` — or as its
length, `string_bytes(p).len` or `p.len`. A text is a `string`, a `cstring` or a
byte slice, `fixed` or not, a pointer to one or an optional of one. Any other use
is a finding that names the function, the parameter and the line: an index, a
slice, a comparison, a `pick`, a second binding, a pass to another function.
`bytes_extend`, the copier itself, is excused by name, and why is re-derived on
every run (TM-137): declared in `src/core/bytes.npk`, returning `NIL`, a
`Bytes->` its first parameter.*

It is `FORMAT_MODEL.md` F-5's guard, a `PENDING` name until now because a rule
over signatures cannot tell `bytes_extend_str` from a `layout_from_pattern`.
The uses can: a copy decides on no byte and a length reads none, while
interpreting a pattern needs its bytes' values. So it needs no interpreter to be
written against, and it is live one step before the first `fmt` function that
takes text.

**Seen red before it was trusted** (V-14): four plants and three for the
exemption, all seven uncaught with the rule absent and caught with it, each
control silent. Over the tree it reads two text parameters, `bytes_extend`'s,
excused, and `bytes_extend_str`'s, a copy.

**What it does not see**, each run over a planted function and silent, with a byte
read of the parameter itself the control, caught: the text copied by
`bytes_extend_str` and the copy then read through `bytes_view`; a `Bytes`
parameter that is read; a `char8` slice that is indexed; a struct parameter that
carries the text. And a pattern that is no parameter, held in a `fixed` table. So
it stops the direct way to write an interpreter and not every way, and the rest is
review's, as F-1's tables are. **And its widening for the parsers**, whose text
is their input, is a decision of its own, taken before 0.4.2 is worked.

*Alternatives declined:* **live at 0.4.1 with `format_with`** — `layout_lit`, the
first `fmt` function that takes text, would stand unread for a subcycle.
**Signatures alone, with an exemption per function that takes text** — it fires on
every copy, and a list that grows with every function is TM-137's shape. **A ban on
names** (`strftime`, `pattern`) — the name is not the property, and a renamed
interpreter passes.

*(Widened at cycle 0.4.2: TM-286.)*

**Beside it, in the same step**, `check_constants_named` holds `NTIME_PARSE_MAX` to
the two narrowings a layout's pool rests on, 255 and 65 535. The decision that
owes it is the pool's encoding, recorded with the layout type; the check is here
because an instrument goes first. Two plants at 256, one for each finding, beside
255.

### TM-272 — `Layout`'s fields are `hidden`, and it has a third, `refused`

**2026-12-31, cycle 0.4.0 (the plan's PD-150; step 2).** Amends `FORMAT_MODEL.md` F-4.

**The decision.** *`pub struct:Layout = { hidden Vec<FmtPart>:parts; hidden
Bytes:pool; hidden bool:refused; };`. A consumer reads, writes and builds none of
the three, and moves or lends a layout, never copies one.*

The pool's offsets are an invariant between two fields, and a write to either from
outside breaks it: every `Literal` would then read the wrong bytes. `refused` is
where a step that a layout could not take is kept (TM-274). Measured at compiler
`374cc0bb`: a consumer's read is `NITPICK-TYPE-080`, and its struct literal the
same, once per field; a copy is `NITPICK-TYPE-046`. `probe23` and `probe23b` assert
the copy and the read.

*Alternatives declined:* **`sealed`, a consumer reading `parts`** — nothing asks to,
and `hidden` widens to it later without a major version, where the reverse is one
(TM-013). **F-4's plain fields** — a consumer's `l.pool = …` compiles. **The
refusal kept outside the layout** — a builder that never fails has nowhere else to
put it.

### TM-273 — a `Literal` holds the byte offset of its entry in the pool, and an entry is its length, one byte, then its bytes; the bound that keeps both narrowings is checked by the harness, and the offset's by the code too

**2026-12-31, cycle 0.4.0 (the plan's PD-151, accepted with a term; steps 1 and
2).** Dates `FORMAT_MODEL.md` F-4's *"index into the layout's own text pool"*, which
did not say which index.

**The decision.** *`Literal(off)`'s `off` is the byte offset of its entry in
`pool`. An entry is one length byte, 1 to `NTIME_PARSE_MAX`, and then that many
bytes. A layout holds at most `NTIME_PARSE_MAX` parts, so the pool ends by
128 × 129 = 16 512 bytes: every offset fits `uint16` and every length `uint8`.*
No new bound: `NTIME_PARSE_MAX` is F-16's *"no time text is longer"*, and neither
is a parsable layout's literal, or its count of parts.

**The term, and how it is met.** `=>!` truncates in silence (TM-105), so the
invariant is checked mechanically and not only stated. `check_constants_named`
holds the constant to the two limits, `N <= 255` and `N * (N + 1) <= 65535`, seen
red on a planted 256 with 255 its control (TM-271's step). The harness check was
chosen over a guard alone because it covers the length as well as the offset, and
because it can be seen red: at 128 a guard is a branch no unit reaches.

**And the code checks the offset besides**, `off > 65535i64` among
`layout_lit`'s refusals, because the rule for library code at this compiler is to
check a plain integer's range before a `=>!` (the compiler's DEF-701). Seen in a
scratch copy with the constant at 300 and 300 literals of 300 bytes: with the
guard the layout answers false, without it true.

*Alternatives declined:* **an entry number** — a walk of every entry before it on
each read. **A side table of offsets and lengths** — a fourth field kept in step
with two others. **A two-field payload** — it changes `FmtPart`'s shape, which F-4
gives and `probe05` measured. **A terminator byte** — a literal may hold any byte.
**A bound of the pool's own** — a constant to own for a limit the parts' bound
already implies.

### TM-274 — building a layout never fails: a step it cannot take is recorded, and whoever reads the layout must refuse it

**2026-12-31, cycle 0.4.0 (the plan's PD-152, accepted with a term; step 2).**
Dates `FORMAT_MODEL.md` F-4.

**The decision.** *`layout_new`, `layout_push` and `layout_lit` never fail.
`layout_push` appends nothing and sets `refused` for a `Literal` pushed by hand,
which would name no entry, and for a part past `NTIME_PARSE_MAX`. `layout_lit`
copies its text into the pool and appends its `Literal`, and appends nothing and
sets `refused` for an empty text, one longer than `NTIME_PARSE_MAX` bytes, and
one past the parts' bound. `refused` is never cleared. `fmt` raises nothing.*

F-4's own example calls both by `drop`, and `drop` is licensed only by a callee
that never fails (the compiler's D-163), so the example stands as written.

**The term: a recorded refusal is only as safe as the code that reads it.** *Cycle
0.4.1's formatter must refuse, failing closed, a layout whose `refused` is set;
cycle 0.4.2's parser must refuse one for which `layout_validate` answers false.
Each has a unit test of that failing branch, seen red on a mutant that ignores
it.* Nothing formats or parses a layout at 0.4.0, so nothing reads `refused` yet
but `layout_validate`. A layout holding `NanosAuto` is not refused by the first
rule: it formats, and does not parse.

*Alternatives declined:* **fallible builders, the example amended to `relay`** —
every consumer's construction becomes error handling, for an identity that would
arrive a subcycle before any parser. **A trap** — for a consumer's ordinary
mistake. **Truncating the literal** — a layout that prints other text than it was
given, in silence.

### TM-275 — `layout_validate` answers, as F-7 says: a predicate, false for a refused layout, for `NanosAuto`, and for two variable-width numbers with only digits between them

**2026-12-31, cycle 0.4.0 (the plan's PD-153, step 2; its rule widened at the
review, the same day).** Amends `FORMAT_MODEL.md` F-7.

**The decision.** *`layout_validate = bool(Layout->:l) never fails`. It answers false
when a step was refused, when `NanosAuto` is among the parts, and when two
variable-width numbers, `YearExpanded` or `UnixSecs`, stand with only
digit-matching parts between them, or with nothing. A number of a fixed width
matches digits, `DaySpace2` with them, and so does a literal made only of digits.
A literal with any other byte ends such a run, and so do the ten parts that are no
number. A part the code does not name is taken to match digits. The code that
builds a layout to parse with asks once, when it is built. The answer stops nothing
by itself: the parser refuses a layout it is false for, asked or not, by TM-274's
term.* F-7 said "refused at construction rather than at every use" until
2026-12-31, and building never fails (TM-274).

**Why.** `UnixSecs`, `Month2`, `UnixSecs` over `1111111` is 1, 11, 1111 and is 11,
11, 111. A layout that reads two
ways would hand its parser a wrong value with no error. PD-153 as first accepted
asked about neighbours alone and let these through; nothing parses yet, so refusing
them now takes nothing from anybody.

**One such number in a run reads one way, whatever digits stand before or after
it**, so `UnixSecs` followed by the literal `0`, or with one at the layout's end,
is not refused: every other width in the run is known, and the number's is what
they leave. Enumerated besides, outside the library: all 5 425 layouts of one to
five parts that hold such a number, drawn from it, a one-digit and a two-digit
number, the literals `1`, `12` and `-`. The rule refused each one for which a text
with two readings was found, and none was found for any other. Its numbers were
digits alone. **So the rule can refuse more than it must.** For one, if `YearExpanded`
always prints its sign, the sign separates it from the number before it, and
`UnixSecs`, `YearExpanded` over `1+2026` reads one way. It is refused still, as
PD-153 had it; whether the sign is always there is 0.4.1's. **And this is a whole
text's reading.** A `_prefix` parser (F-18) has no end to measure from, for a
layout that ends in `UnixSecs` with or without a digit after it: how far it reads
is cycle 0.4.2's.

**What it does not cover**: a part that is no number and has no fixed width.
`ZoneAbbr` can print `-03`, and `ZoneName` `Etc/GMT+1`, so a number right after one
can read two ways. Those parts are 0.4.2's to settle, handed on in `0.4.0.md` §7.
*(Settled at cycle 0.4.2, and the question widened to whether the layout can be read by at
all: TM-285.)*

**The layout is lent by pointer, where PD-153 lent it by value.** Which bytes a
literal holds is read from the pool, by `bytes_view(@l.pool)`, and the compiler
refuses that address of a layout lent by value, `NITPICK-TYPE-085`. Nothing is
written through it.

*Alternatives declined at the review:* **a mark kept in the layout as each literal
is added** — a fourth field, held in step with the pool, for what the pool already
says. **The parts that match digits named, and every other let through** — a part
added later would be let through until somebody noticed.

*Alternatives declined:* **fallible, raising `ETimeParse`** — an arm in every
consumer of the umbrella for a check the builder can ask. **Two predicates, one to
format and one to parse** — F-7 names one, and the second would be `refused`
alone. **A `parsing` flag** — F-14's rule: two functions, never a flag. **A second
type that a validated layout becomes** — it amends F-4 and F-6 further than any
measurement asks.

### TM-276 — `layout_free` takes its layout by `move` and releases it; a second free, or any use after one, does not compile

**2026-12-31, cycle 0.4.0 (the plan's PD-154, step 2; its parameter changed at the
review, the same day).** Dates `FORMAT_MODEL.md` F-4, which names no release.

**The decision.** *`layout_free = NIL(move Layout:l) never fails` frees the parts'
block by `vec_free`; the pool is reclaimed by its own drop. The caller writes
`layout_free(move(l))`, and the name is spent. A layout never freed exits 96,
`WildLeak`, and with `parts` hidden only `fmt` can free it.* Seven public names in
all — `FmtPart`, `Layout` and the five functions — one line of `src/lib.npk` each,
each a MAJOR version to take away (TM-013).

**Measured at compiler `374cc0bb`:**

| The program | The answer |
|---|---|
| a layout freed twice (`probe23d`) | `NITPICK-MOVE-001`, at the second free |
| a part pushed, and `layout_validate` asked, after a free (`probe23e`) | `NITPICK-MOVE-001`, at each |
| the control, both before one free (`layout_free_once.npk`) | exits 0 on both legs |
| the control over a `layout_free` that frees nothing | exits 96 on both legs, `WildLeak` |

**Why not by pointer, as PD-154 had it.** Then the type allowed both misuses and the
runtime was what stopped them: each exited 95 at both legs, measured with nothing
allocated in between. The runtime's trap is a mark on a free block, so once the
block has been handed out again it is live and there is nothing to trap on; the
runtime's own note on its quarantine says that detection otherwise depends on reuse
timing. (By reading; no program was written for it.) A refusal where the misuse is
written does not depend on that. `func:f = R(move T:p)` is a parameter form of the
compiler's own, and the name was not public yet.

**No other function of `src/` takes ownership of a `Layout` or a `Bytes`**: by a
search for `move` parameters over its 68 functions, `vec_push` and `vec_set` alone
have one, an element. `vec_free` releases a `Vec` through a pointer, as `layout_free`
did; it is `core`'s, and unchanged.

*Alternatives declined:* **a release in the language** — there is none for `wild`
storage. **`parts` left reachable for `vec_free`** — TM-272. **A layout with no
`Vec`** — a fixed array would make the parts' bound a type's, and amend F-4's
`Layout`.

### TM-277 — a layout is written by two functions, one for a reading with no offset and one for a reading whose offset is known

**2027-01-01, cycle 0.4.1.** Takes `FORMAT_MODEL.md` F-6's `format_with(dt, layout)`, which
names no offset, and F-10's sink.

**The decision.** *`format_with = NIL(CivilDateTime:c, Layout->:l, Bytes->:sink)` writes a
wall reading and has no offset to give: a layout that asks for one, or for `UnixSecs`, is
refused. `format_with_offset = NIL(CivilDateTime:c, int64:offset_secs, Layout->:l,
Bytes->:sink)` writes the reading a clock `offset_secs` ahead of UTC shows, and can write
every part but the two zone ones. An offset outside eighteen hours is refused whether or
not the layout writes it.*

**Why.** A `CivilDateTime` is not a point in time (`TIME_MODEL.md` M-9). One function that
took no offset and wrote `+00:00` would make a claim nobody made. The pair is `Parsed`'s own
shape, a reading and an offset that may be absent (F-13), and it is F-14's rule: two names,
so which was called is visible where it is called.

*Alternatives declined:* **one function with a flag and an offset** — a flag at a call site
says nothing to a reader, and the offset beside a false one would be read by somebody.
**A `Timestamp` and an offset** — the commonest custom layout is a date alone, whose caller
has no instant. **A record holding both** — a public type for two arguments, and `Parsed` is
the parser's, with flags a printer has no use for. **Two functions until `ZonedDateTime`
exists**, at cycle 0.6, is no reason to wait: that type will call the second.

*(Since cycle 0.6 there are three: `format_zoned` writes a reading in a zone, and the two zone parts
with it, TM-296.)*

### TM-278 — a refused call writes nothing, and what is refused is refused before the first byte

**2027-01-01, cycle 0.4.1.** Dates F-3, which says an emitter refuses and not what the sink
holds then.

**The decision.** *Every emitter asks everything it can refuse before it writes, so after
`ETimeValue` the sink holds exactly what it held. `format_with` walks its layout twice: once
to ask `part_fits` of every part, once to write. A layout whose `refused` is set is refused
first (TM-274). `ValueFault` gains two variants at its end, `LayoutRefused` and
`PartAbsent`.*

**What a part is refused for:**

| The part | Refused when |
|---|---|
| `Year4`, `YearShort2` | the year is outside 0 … 9999 |
| `IsoWeekYear4` | the **week-year** is: 1 January of year 0 is in week 52 of year −1 |
| `OffsetColon`, `OffsetCompact`, `OffsetOrZ` | there is no offset, or it has seconds |
| `UnixSecs` | there is no offset, or the reading and its offset name a second outside the calendar's range |
| `ZoneAbbr`, `ZoneName` | always, until cycle 0.6: no reading here knows its zone |

**Why.** F-10's case is one sink filled with many rows. A row refused half way through would
leave half a row in it, and the caller has no way back to where it started: no function
shortens a `Bytes` but `bytes_clear`. Asking first costs a second walk of at most 128 parts.

**Measured at `374cc0bb`**: a mutant that writes while it asks exits 11 at
`formats_layout.npk`; `format_refused.npk` hands each refusal a sink holding one byte and
reads that byte alone afterwards.

*Alternatives declined:* **truncate the sink on a refusal** — a new function of `core`, for a
state that need not arise. **Say in the documentation that the sink may hold a part of a
row** — every caller would have to remember it. **An absent part printed as nothing, or a
zone as `-00:00`** — F-3's invented spelling. **A zone part refused when the layout is
built** — a layout is a value that does not know what will be printed with it.

### TM-279 — the spellings a layout's parts are written in where F-2 to F-12 leave a choice

**2027-01-01, cycle 0.4.1.**

- **`YearExpanded` is a sign, always, and six digits**: `+002026`, `-000044`. F-3's own
  example is `+012026`. ISO 8601 has the parties agree how many digits are added; two is what
  this library and the other ends of its round trip agree on. Every `CivilDate` has this
  spelling, so `to_iso_date_expanded` never fails.
- **`NanosAuto` is the decimal point and the digits, or nothing at all**: `.123`, `.123456`,
  `.000000001`, and no byte for a whole second. Whether there is a point depends on the
  value, so it cannot be the layout's literal. `Nanos3`, `Nanos6` and `Nanos9` are digits
  alone, and their point is a literal.
- **An offset is written to the minute, and one with seconds is refused.** Local mean times
  have them (`ZONE_MODEL.md` Z-19's range holds `+05:53:28`), and no format here has a place
  for them. Rounded, the text would name another instant.
- **A known offset of zero is `+00:00`, and `+0000` in a compact one. `-00:00` is never
  written.** `OffsetOrZ` writes `Z` at zero.
- **`to_rfc3339` ends in `Z`, and `to_rfc3339_offset(t, 0i64, sink)` in `+00:00`.** RFC 9557
  §2.2 has `Z` say that the time in UTC is known and the local offset is not. That is all a
  `Timestamp` can say. A caller that knows the offset is zero says so by the other name.
- **RFC 5322's date and an HTTP-date are refused before the year 1900**, where F-3 named RFC
  3339's range alone. RFC 5322 §3.3 says the year is *"1900 or later"*, in words and not in
  its grammar, and RFC 9110 §5.6.7 gives its own year the same meaning. Their text and
  Unix seconds have no fraction, and it is cut.
- **An HTTP-date is IMF-fixdate and nothing else**, which RFC 9110 §5.6.7 requires of a
  sender.

*Alternatives declined:* **the shortest signed year**, `+2026` beside `+12026` — two widths,
and a parser of `+20260903` would have two answers. **`NanosAuto` without its point** — a
layout would print `14:05:00.` for a whole second. **An offset's seconds printed when there
are some** — no standard here reads them, and a compact `+055328` before a number reads two
ways (TM-275's hand-on). **`to_rfc5322` and `to_http_date` down to year 0** — the grammars would
take the text, and both documents say what its year means.

### TM-280 — `check_emitters_allocate_nothing` holds F-11 in the library's emission

**2027-01-01, cycle 0.4.1**, the plan's *"verified by reading the IR for allocator calls"*,
made a check that runs every time rather than a reading somebody did once.

**The decision.** *From every function of `fmt` that `npkc`'s emission of the umbrella
defines, every symbol its body names is followed — through the library's own functions, the
prelude, the glue and every global — and the walk stops at one place, `bytes_reserve`, where
a `Bytes` grows. Reaching the allocator or the string floor any other way is a finding, and so
is a function `src/fmt/` declares that the emission lacks. The layout's three builders are
excused by their symbols, `layout_new`, `layout_push` and `layout_lit`, and each must
allocate, or its reason is gone (TM-137). `run.py` drives it at step 7, beside
`check_call_edges`.* What hands back new memory is that check's allow-list, its allocation
and string rows, less the release, the three `mem*` and the comparison; an arena, or a call
through a value, is outside that list and `check_call_edges`' own finding.

**Two controls on every run:** `bytes_reserve` itself reaches an allocator, or the walk stops
in the wrong place; and where there are functions to read, one of them reaches it, or the
reader reads no calls. Seven plants, each beside its control.

**What it cannot read: which `Bytes` grew.** A function that appended to a layout's own pool
would pass as one that appends to the sink does. A buffer of its own would not: `bytes_init`
allocates.

**Why the emission's own list of functions.** The first draft read the declarations with a
`Bytes->` parameter, and one handed its sink as an optional, as a field or by `move` passed.
The second read every declaration and looked its name up, and a trait's method that shared a
name with a function was read as that function. The separate checks of this step found both.
The emission names every body once. Three of those shapes, the optional, the `move` and the
method, were written into a scratch copy afterwards, and each is a finding.

**Measured at `374cc0bb`**: 37 functions read, none allocating outside `bytes_reserve`, and the
three builders.

*Alternatives declined:* **counting allocations at run time** (`NPK_HEAP_STATS`) — it counts
the paths a test took. **Reading the source for `string_concat`** — an allocation through a
prelude function is not spelled in `src/`. **Its own list of allocators** — a second list to
keep beside the one a re-pin already reviews.

### TM-281 — no emitter hands back a `string`; a caller that wants one writes it in three lines

**2027-01-01, cycle 0.4.1.** Dates F-10, *"the `string`-returning form is a thin wrapper over
it"*, which promised a form nobody had been able to write.

**The decision.** *The library has the `Bytes` form of each emitter and no other. A caller
that wants a `string` fills a local sink and ends `pass raw bytes_take(@sink);`.*

**Measured.** At compiler `c3bdae2` that line was refused, `NITPICK-BORROW-001` (TM-188). At `374cc0bb` it compiles, bound to a local first or not, and the text is right after
eight more sinks are filled and released: `tests/unit/format_as_string.npk`, both legs.

**Why not the thirteen wrappers.** Each would be a public name a MAJOR version is needed to
take away (TM-013), and adding one later needs only a MINOR. Each allocates twice, the sink
and the copy, which is the shape F-10 exists to avoid. No consumer has asked.

*Alternatives declined:* **the thirteen now**, and **a take that consumes its sink**, `string(move
Bytes:b)` — it would save the copy, and it is `core`'s to gain, a change this cycle does not
make. Both stay open for the cycle's last gate.

### TM-282 — a `Parsed` says which halves its text held, and whether the local offset was known

**2027-01-01, cycle 0.4.2.** Adds three fields to F-13's record.

**The decision.** *`Parsed` is `civil`, `has_date`, `has_time`, `has_offset`, `offset_secs`,
`offset_unknown`, `folded_leap`, `folded_hour24` and `consumed`. Every field is `sealed`.
With `has_date` false the date in `civil` is 1970-01-01, and with `has_time` false the time is
00:00:00. `offset_unknown` is set for `Z`, for `-00:00` and `-0000`, for a zone of one
letter, for an HTTP-date and for Unix seconds.*

**Why.** F-13 gives one record for every parser, and `parse_iso_time` has no date to put in
it. Without the two flags a caller that read a time would hold a midnight of 1970 it never
saw. RFC 9557 §2.2 reads `Z` and `-00:00` as *the time in UTC is known, the local offset is
not*, and `+00:00` as a known offset of zero. F-13's record could not tell the two apart, so a
text that came in as `Z` would have gone out as `+00:00`.

**No function turns a `Parsed` into a `Timestamp`.** It is `civil_to_utc(p.civil)` less
`p.offset_secs`, and only where the three flags are set. The library can gain it with a MINOR
version, and could not lose it without a MAJOR one. It is on the cycle's list for the last
gate.

*(Since cycle 0.7.4 the library has it: `parsed_timestamp`, TM-307.)*

*Alternatives declined:* **one record for a date, one for a time, one for both** — three
types for one scan, and `parse_with` cannot know which until it has run. **`CivilDate?` and
`CivilTime?` in place of `civil`** — every caller of `parse_rfc3339` would unwrap two
values that are always there. **Fields left open** — a consumer could build one that no text
said.

### TM-283 — where a text went wrong goes through a pointer the caller lends

**2027-01-01, cycle 0.4.2.** Gives F-15 a way to hand its detail back.

**The decision.** *Every parser takes `ParseError->:why` last. A text that does not read
fails `ETimeParse`, and `why` is written first: the byte, and what was
expected there. A text that reads leaves it alone. `ParseExpect` is `Digit`, `Separator`,
`TimeDesignator`, `Sign`, `MonthName`, `WeekdayName`, `AmPm`, `Literal`, `EndOfInput` and
`Value`. `parse_error_text(e, sink)` writes the sentence, into a `Bytes` like every emitter
(F-10).*

**Why a pointer.** An `error:` cannot carry a payload (`cal`'s header; `NITPICK-PARSE-001`), so
the detail needs a way of its own. A parser already has both numbers when it stops, and
costs the caller one local to put them in.

**Why not one the caller may leave out.** The first draft took `ParseError->?:why`, and `NIL`
for a caller that wants no detail. The compiler's open defects DEF-671 and DEF-725 make a
store through an unwrapped Optional pointer parameter a thing not to write, and the rules
this library keeps say so: *"take a plain pointer parameter"*. It could become optional once
they close, and no call would have to change.

**What changed in F-15's list.** `OffsetSign` is `Sign`, because an expanded year has one
too. `AmPm` is new, for the part. `Value` is new: the digits were
there, and name no month, no day or no hour. `Extra` is gone: it stood for bytes past the
end, and what was *expected* there is `EndOfInput`.

**What is reported is the first fault from the left**, of those one field can have: a byte
that does not fit, or a number outside its field, is refused as it is read. What takes two
fields to see is asked later, and `at` goes back to it: a day its month has not got, a
weekday that is not the date's, two parts of a layout that deny each other. An email's date
is asked when its year is read; an HTTP date's and a layout's when the whole text is. So
with one of those and another fault after it, the other may be the one named. Two parts of
a layout that say the same thing, a month's number and its name, are held together as the
second is read, and the second is named. Of parts that deny each other any other way, the
one named goes by a fixed order, a fraction's first, then the date's, then the time's, and
not by where they stand.

**The bill.** `ETimeParse` is the second of the three identities S-1 allows, declared in
`fmt`. Every importer of the umbrella owes it an arm: **14**, where 13 were owed. This
repository's tests give it 86.

*(Since cycle 0.7.4 `ParseExpect` has two more, `Agreement` and `Length`, TM-311: two parts that deny each other,
a weekday and the date among them, are `Agreement` and no longer `Value`. A day its month has not got is `Value` still.)*

*Alternatives declined:* **a second function that reads the text again and answers the
`ParseError`**, the shape `OPEN_QUESTIONS.md` O-X8 recommends for a constructor's
`ValueFault` — right there, where the arguments are three numbers; here it is a second scan
of a hostile text, and one more public name for each of fourteen parsers. **A result that
holds a `Parsed` or a `ParseError` and never fails** — the caller could read the one that is not
there, where a `Result` is refused before it is checked. **The last error kept in the
module** — there is no mutable state here to keep it in, and two threads would share it.

### TM-284 — what each parser reads where F-2 to F-18 leave a choice

**2027-01-01, cycle 0.4.2.** Each choice below refuses more than it might, where there was
one to make: a refusal can be lifted later without breaking a caller.

- **`parse_rfc3339` takes a small `t` and `z`.** RFC 3339 §5.6 says of its own grammar that
  they may be. F-14 called that a lenient departure, and it is none. The same section lets an
  application put a space for the `T`, *"for the sake of readability"*, in a note and not in the
  grammar: that is lenient. So `parse_rfc3339_lenient` departs twice, a space, and no offset,
  and lists both.
- **A digit past the ninth of a fraction has to be 0.** RFC 3339 sets no limit, and no value
  here holds less than a nanosecond. Cut, the text and the value would be two times, and
  nothing would say so.
- **An offset past eighteen hours is refused**, `ZONE_MODEL.md` Z-19's range. RFC 3339's
  grammar goes to 23:59 and RFC 5322's to 99:59.
- **ISO 8601's parsers read the form their emitter writes**: extended, at full length. They
  also take a fraction of any width, a comma for its point, and `24:00:00`. The standard's
  shorter and its compact forms are other formats, and a layout reads them.
- **`parse_rfc5322` reads what that RFC says a reader must**: §3.3, and §4.3's obsolete
  forms. Comments and folded lines stand between the parts, a year may have two digits or
  three, and a zone may have a name. One letter but `J` is `-0000`. **Any other name is
  refused**, `UTC` and `CET` with it: §4.3 says such a name *should* be read as `-0000`, and
  for `CET` that is an hour off, without a word. The RFC's own text has no `UTC` in its list.
  **A control character in a comment is refused** too, but for a tab and a folded line's
  end, though §4 would have even those
  read: none belongs in a date, and a program that prints the text it was sent should not
  be handed one this library called good.
- **`parse_http_date` reads the three forms RFC 9110 §5.6.7 says a recipient must**, and takes
  `now`: the second form has two digits for a year, and the RFC reads them by the present. The
  year is the latest one with those digits that is not more than fifty years after `now`. The
  library reads no clock for a caller, so the caller hands it one.
- **A weekday that is not the date's is refused**, everywhere one can be written. RFC 5322
  §3.3 says it must be the date's.
- **`from_unix_secs` reads what `to_unix_secs` writes**: no zero in front, no `-0`, no `+`. It
  hands back a `Parsed`, as F-13 says of every parser.
- **Two parsers leave what follows alone**, `parse_rfc3339_prefix` and `parse_with_prefix`
  (F-18). A layout is any format, so the second covers the rest. Each reads at most the first
  128 bytes, and refuses a text that used them all and has more, whose last number may be
  half there.

*Alternatives declined:* **a fraction cut at nine digits with a flag for it** — one more field
for a text nobody has shown; the refusal can become that. **`parse_rfc5322` and a second
function for the old forms** — the RFC leaves a reader no choice, so the strict one would be a
function that fails mail. **The year a two-digit date means as a parameter of its own**, a
pivot — the RFC's rule goes by the day and the second, not the year alone.

### TM-285 — a layout is read by when it says a whole date or none, a whole time or none, and every part agrees

**2027-01-01, cycle 0.4.2.** Settles what `0.4.0.md` §7 handed on, and amends F-7.

**The decision.** *`layout_validate` answers one question, whether `parse_with` can read by the
layout, and `parse_with` and `parse_with_prefix` ask it on every call. Where it is false they
fail `ETimeValue`, before they look at the text: the layout is at fault, not the text.
`why` is not written.*

It is false for a layout that refused a step, one that reads two ways (TM-275), one with
`NanosAuto`, and, since this cycle, three more:

- **one that says part of a date or part of a time.** A date is a year, a month and a day; a
  year and a day of it; or a week-year, a week and a weekday. A time is an hour, and an hour
  of twelve needs its `AmPm`. Minutes, seconds and a fraction may follow, each after the one
  before it, and what is not there is zero. `UnixSecs` is both. A layout of neither is fine.
- **one with `ZoneAbbr` or `ZoneName`**, until cycle 0.6. That answers the hand-on about a
  number right after a zone's name that ends in digits: no such layout is read by.
- **one where `DaySpace2` follows `UnixSecs` in a run of digits.** `112 5` could begin with
  112 or with 1.

**Every part is held to the answer.** The date and the time are made from as few parts as it
takes. Each other part then has to be what the printer would write of them: a weekday, a
two-digit year, an hour of twelve beside one of twenty-four, Unix seconds beside a date. The
text is refused at the part that denies the answer, `Value`. Nothing that was read is
ignored. Two offsets have to be the same number of seconds; `+00:00` and `Z` are, though
they differ on whether the local offset is known, and there the later one is believed. They
cannot be refused: a layout with both writes both.

**`UnixSecs` takes every digit of its run but those the parts after it need**, which F-7 already
let stand: *"its width is what they leave"*. At the end of a layout read by
`parse_with_prefix`, it takes every digit there is.

**Why ask on every call.** It is one walk of at most 128 parts. A mark kept in the layout would
have to be cleared by every step, and a layout would need to be lent for writing to be
read by.

*(Since cycle 0.7.4: the part that denies the answer is refused as `Agreement`, TM-311; either of the two
am/pm parts serves an hour of twelve; and the rule about `DaySpace2` after `UnixSecs` holds after each of the four parts with
no zero in front too, TM-310. No layout is read by a zone's name, at cycle 0.6 or since: TM-296.)*

**What changed for a caller of 0.4.0's `layout_validate`:** it was true of a layout of a year
and a month. Nothing read by a layout then. `layout_build` and `layout_free_once` ask it of
a whole date now, and `tests/unit/layout_enough.npk` holds the rest.

*Alternatives declined:* **read part of a date, and say so in the record** — a flag for each
field, for a layout that can name what it lacks. **The first part wins where two disagree** — a
text that says Friday and a Thursday's date would be read as if it had said nothing of the
kind. **`YearShort2` read by a pivot** — whose? RFC 5322's and RFC 9110's are two different
ones.

### TM-286 — a parser's text is `fixed uint8[]:src`, and a function that reads one writes nothing and builds no layout

**2027-01-01, cycle 0.4.2.** Widens `check_no_format_string` (TM-271), which said that a
parser's text would be a decision of its own.

**The decision.** *In `src/fmt/fmt.npk`, a function may read its text when the text is
`fixed uint8[]` and is called `src`; when it takes no `Bytes`; when it answers `NIL`, `bool`,
`int64`, `uint8`, or one of `fmt`'s own `Number`, `Offset`, `Clock`, `CivilDate` and
`Parsed`; and when it calls no builder of a layout, a `Bytes` or a `Vec`. Every other text
parameter, in it or anywhere, is copied or measured as before.*

**Why it still keeps a format string out.** A format string is a text that says how another
value is written or read. A writer by pattern needs a sink, and has none here. A
`layout_from_pattern` needs a layout, and can neither answer one nor fill one. A reader by
pattern needs two texts, and the second is not called `src`. Six plants, one for each part of
that missing, each beside the function that has them all.

**What it cannot see**, beyond TM-271's own list: a pattern handed to a function as its `src`,
whose answer, a number or a `bool`, somebody else then acts on.

*Alternatives declined:* **the parsers excused by name** — forty-five names, and the next helper
added to the list without a thought. **The whole file excused** — the printer is in it.

### TM-287 — the round trip is two sweeps with no exception, and a unit that holds the two

**2027-01-01, cycle 0.4.3.** Cycle 0.4's gate, `FORMAT_MODEL.md` F-19 and F-20.

**The decision.** *The value-first direction, `parse(format(v)) == v`, is two members of the
`sweep` stage and has no exception. The text-first one, `format(parse(t)) == t`, is a unit,
over texts Python writes, and has the two of TM-029, listed in a file of two rows that the
test requires to be two.*

- **`every_format_reads_back`**: forty dates, nine times of day and 145 offsets, each with each,
  by the eleven named formats and twelve layouts. What is read is compared with the reading it
  was written from, and then written again. A reading a format cannot spell has to be refused,
  by a rule on its year that the test states. The count is worked out a second time, in Python.
- **`every_sampled_layout`**: 200 000 layouts put together by a committed seed. Each is refused by
  `layout_validate` and by `parse_with`, or reads back what it writes. How many are read back is
  held to a number, since what may be read by is the library's own answer.
- **`format_folds`**: which texts change is worked out from the list, and then asked of the
  library.

**Why random layouts.** A list of layouts is what its author thought of. What a layout can get
wrong is two parts side by side, and there are some nine hundred pairs of those before a third.

**What it cannot see.** A fault both halves share comes back right: with March's and May's names
changed about in the table both read, all three pass. The goldens, whose text is Python's, see
it. That was run (`0.4.3_tools/mutants.py`).

**Why the corpus is three tables and not their product.** The product is 52 200 rows. The sweep
makes it in three loops.

*Alternatives declined:* **the exceptions as a list of texts** — a list of two numbers says what
is true of every format, and says it once. **The DST transitions of V-5** — there is no zone to
take them from before cycle 0.6.

### TM-288 — the standards' examples are one table, and each row says where it was printed

**2027-01-01, cycle 0.4.4.** `TESTING.md` V-8.

**The decision.** *`tests/fixtures/fmt/standards.npk` holds 43 texts of RFC 3339, RFC 5322, RFC
9110 and ISO 8601, as printed, each with its document and section, what it says field by field,
and what the library writes for it. Where a document gives one time in two ways, or one day in
three, the rows say so, and the test holds them to the same answer.*

**One field is not the documents'.** `Z` and `GMT` are read as leaving the local offset unknown,
which is RFC 9557's rule of 2024. RFC 3339's own §4.3 took `Z` for what `+00:00` means, and that
is the sentence RFC 9557 replaced.

**Which ISO 8601.** ISO sells its text. The Bureau of Indian Standards publishes the same text as
an Indian Standard, IS/ISO 8601-1:2019, and the examples of a date, an ordinal date, a week date
and a time shift are from there. The copy that could be read breaks off before the time of day,
so those examples are the 1988 edition's, as FIPS PUB 4-1 reprints it. Of these, the 2019
edition's amendment of 2022 has `24:00:00` too, and that it begins the next day (`CALENDAR.md`
C-9's note in `research/format-standards.md`); the others were not compared.

*Alternatives declined:* **a file for each document**, as the cycle's plan had it — four structs or
a fifth file for the one, and a row's own citation says more than a header. **More examples from
secondary pages** — they would be somebody's examples of a standard.

### TM-289 — the release is 2026f, in its one-file text form, committed, with each zone's own history before 1970

**2027-01-01, cycle 0.5.** Settles which release TM-100 means, and what is read.

**The decision.** *The tables are made from `tools/tzdata/tzdata.zi`, which the release's own
Makefile makes, in its `rearguard` form, with `backzone` for the zones of `zone.tab`, and with
Ubuntu's patch that lets a link name a link. The file is committed. `zic` compiles it into a directory of the generator's own. The machine's
`/usr/share/zoneinfo` is not read.*

**Why a committed text.** The tables are made again on every full run, on machines that have
other releases installed. TZif files are what the plan names, and the generator still reads them,
but they are 440 binary files and no review can read their diff. One text of 114 282 bytes can be
read, and a newer release shows in it as the lines that changed.

**Why `rearguard`.** Z-12's row has daylight time ahead of standard time. In the `main` form
Ireland's is behind, and the footer would be one the generator refuses. Measured, at every change
of every zone: no offset and no abbreviation differs between the two, and the daylight flag does
for seven names.

**Why `backzone`.** Without it, a zone that agrees with another since 1970 loses its own history
before: Oslo has Berlin's war years. Measured: 110 names differ, all before 1970 alone. It is how
Ubuntu builds its own, and what the size was measured from at cycle 0.0.5 (TM-135). Against it,
IANA's word for that data: outside its scope, and often wrong; and that AlmaLinux takes the
default. To change it is two words in a command, and a minor version.

**Why the patch.** The release's Makefile, asked for both, links fifteen second names past the zone
that came back: `Iceland` to Abidjan, `Arctic/Longyearbyen` to Berlin. A reader of these documents
found it. With the patch every name reaches the zone it does in the release's `vanguard` form,
which was compared.

*Alternatives declined:* **the machine's tables**, as the size spike did: two machines would make
two libraries. **A reader of the text form in Python, and no `zic`**: a second `zic` to keep right;
the separate checker wrote one, to check this, and it agreed at 262 756 points. **Ubuntu's own
text**: another of its patches gives seven old names tables of their own, `EST` among them, that
the release has as links.

### TM-290 — a zone's transitions are the shortest list that says what the release says

**2027-01-01, cycle 0.5.** `ZONE_MODEL.md` Z-7 and Z-11. Amends TM-135's number.

**The decision.** *The generator asks `zic` for every transition, and keeps those that are needed:
none that goes to the type already in force, and none at the end that the zone's rule makes by
itself. From its last transition on, a zone's rule is the whole answer. Where the rule does not
agree with the last transition left, one more row says the type in force again, at the first
second the rule gives it too. Then every transition `zic` listed, and the second before each, is
asked of the short form.*

**What it saves.** 18 673 transitions, where `zic` lists 26 617. The tables
are 343 129 bytes, 335 KiB, read off the object with `nm -S`. The spike measured 489 310.

**Why not the short form `zic` has.** At 2.39 it is wrong for three zones. America/Ojinaga's ends a
week before its rule is right, so that week in 2022 is an hour off. Asia/Gaza's and Asia/Hebron's
end in 2072, and the release lists them to 2086.

**What it costs.** A time of today is past most zones' last transition, so cycle 0.6's lookup
works out a year's two dates where it might have found a row. The benchmark at 0.8 weighs it. A
table with every transition is one line of the generator.

*Alternatives declined:* **every transition until 2037**: a second statement of what the rule says,
in most of the rows, which ends in a year nobody chose. **Shortening by what `zic` says alone**,
with no proof after: three zones are why.

### TM-291 — one name is public, and the rows have a file of their own

**2027-01-01, cycle 0.5.** Z-4, Z-6, Z-7, and S-17.

**The decision.** *`src/zone/` holds `tzdb.npk` and `version.npk`, which the generator writes, and
`rows.npk` and `zone.npk`, which it does not. The umbrella re-exports `ntime_tzdb_version` and
nothing else of them.* The row types can stand in neither the generated file, where a comment on
a field would be a string in a Python program, nor `zone.npk`, which will import the tables.

The function answers a copy, `TZDB_VERSION.clone()` (TM-191), so it can fail `HeapOom`. The
umbrella's bill does not move. And no table costs a program anything until the lookup imports them.

*Alternatives declined:* **the version as a `pub fixed string` alone**: O-X10 and TM-191 have the
hazard, and Z-6 asks for a function.

### TM-292 — a generated file is compared on every run, and a generated table is data to the checks

**2027-01-01, cycle 0.5.** `TESTING.md` §2; V-14's case 6; P-19's list is empty.

**The decision.** *`check_tables_regenerate` runs the three generators on every full run and
compares the five files byte for byte. `check_table_invariants` reads the zone tables' text, by a
reader of its own, and holds what a lookup relies on. `check_constants_named` does not read a file
the first check holds.*

- **What only the first can see**: a wrong number that is in range. Of fifteen edits the separate
  checker made, seven pass the second check, a transition a minute late among them, and none the
  first.
- **What the second is for**: the generator being wrong. It works out for itself what each zone's
  rule gives at its last transition, and holds two names that share a transition or a type to
  sharing them all. It cannot tell that an alias is of the wrong zone.
- **Why the third steps back**: a zone's rule can begin 86 400 seconds after a midnight, and a name
  can be twenty bytes long. Those are the release's numbers and not copies of a bound. A file is
  passed over only while its generator is in the tree.

**What neither sees**: an error of `zic`'s. Cycle 0.6's cross-oracle reads the same TZif files, so
it will not either. What was done about it once is TM-289's second reader.

### TM-293 — a zone is a row of the table or an offset, and nothing else is one

**2027-01-01, cycle 0.6.** `ZONE_MODEL.md` Z-9, Z-13, Z-19, Z-20; S-17.

**The decision.** *`ZoneId` is two sealed numbers, a row of `ZONES` or a fixed offset.
`zone_by_name` and `zone_fixed` make one, and `ZONE_UTC` is the offset of zero. Three functions ask
a zone about a moment, and none of them can fail: `zone_offset_at`, `zone_is_dst_at` and
`zone_abbr_at`. `zone_name` writes its name.*

- **Two are equal when the name is the same, or the offset.** A zone and its alias are two, and so
  are the zone named `UTC` and `ZONE_UTC`. Whether two zones answer alike is another question, and
  its answer changes with a release.
- **A fixed offset has no name**, so `zone_name` and `zone_abbr_at` write `UTC` for zero, and
  otherwise the offset, `+05:30`, with its seconds if it has any. `zone_by_name` reads none of
  these but `UTC`, and gives the table's zone of that name.
- **A name is matched by its bytes**, in the case IANA writes it. `europe/london` is refused.
- **Before a zone's first change** the answer is its first type, and nothing says so to the caller
  (Z-13).

*Alternatives declined:* **one row in the table for each fixed offset**: 129 601 of them. **Case
set aside in names**, which `zoneinfo` does not do either, and which could be added later.

### TM-294 — `ZonedDateTime`'s moment is its field `timestamp`

**2027-01-01, cycle 0.6.** `TIME_MODEL.md` §6, M-14. Settles the field's name, which
`GLOSSARY.md`'s note of cycle 0.2.4 left to this cycle.

**The decision.** *The four fields are `timestamp`, `civil`, `offset_secs` and `zone`, each sealed.*
The specification had `instant`. `Instant` is the type that holds a reading of a clock and is no
point in time, so the field of that name would have held the one thing an `Instant` is not.

**M-14 holds because nothing else can be built.** `zone_at` is the one place a `ZonedDateTime` is
made, from a moment and a zone, and the other three fields are worked out there. The four functions
of Z-16 find a moment and call it. No operation changes one before cycle 0.7.

### TM-295 — what the four functions answer, said exactly

**2027-01-01, cycle 0.6.** Z-14 to Z-16, M-15.

**The decision.** *Every moment whose reading is the one asked for is looked for, in the 36 hours it
could be in. With one, all four give it. With more, `zoned_earlier` and `zoned_compatible` give the
first and `zoned_later` the last. With none because clocks went past it, there is a moment by the
clock before the gap and one by the clock after: `zoned_earlier` gives the second of these, which is
before the gap, and `zoned_later` and `zoned_compatible` the first, which is after it.*

- **So in a gap `zoned_earlier` moves the reading back by the gap's width**, as `zoned_compatible`
  moves it forward. Z-16 said "the instant before the gap", which could also be read as the last
  second before it. This is what Temporal's `earlier` and Python's `fold=1` do.
- **A reading whose moment is outside the calendar fails `ETimeValue`**, and never `ETimeZone`: the
  zone had nothing to do with it.
- **`zoned_strict` says which through a pointer**, as a parser does (TM-283): `ZoneFault.Ambiguous`
  or `Nonexistent`. `zone_by_name` has the one fault and says it by failing.

*Alternatives declined:* **one function with the choice as an argument**: F-14's reason, and TM-020's.
**The nearest change alone looked at**: it needs a rule for which is nearest, and looking at every
one in the 36 hours does not. In release 2026f no zone has two that change anything within them: the
closest are 95 hours 40 minutes apart (the separate checker's measurement), and it was the checker's
tables, made up with changes a second apart, that tried this.

### TM-296 — a layout can write a zone's name, and no layout reads one

**2027-01-01, cycle 0.6.** `FORMAT_MODEL.md` F-3, F-6, F-7.

**The decision.** *`format_zoned(ZonedDateTime, Layout->, Bytes->)` writes by a layout, `ZoneAbbr`
and `ZoneName` with the rest. `layout_validate` stays false of a layout that has either.*

- **An abbreviation is not read because it names no zone**: `IST` is India's time, Israel's and
  Ireland's.
- **A name is not read because `Parsed` has nowhere to put it.** A program that has a name beside a
  time cuts it off and asks `zone_by_name`. A field for it can be added later.
- **It has a walk of its own, and the other two functions call nothing of `zone`'s.**
- **Every program that imports the library carries the tables, whatever it calls.** The emitted
  module has them, and `llc` and `ld.lld` as `nitpick.toml` runs them drop nothing. Measured on
  `tests/conformance/import.npk`, which calls nothing: 153 304 bytes at cycle 0.5 and 514 520 now,
  at `-O2`. With `--function-sections`, `--data-sections` and `--gc-sections` the separate checker's
  program that only writes dates was 68 640 bytes and had no table. Those flags are the program's
  to choose, and this library's own build has not been moved to them.

### TM-297 — the check on text lets a zone's name be held to the table's

**2027-01-01, cycle 0.6.** F-5; amends TM-271 and TM-286.

**The decision.** *In `src/zone/zone.npk` a text may be handed whole to `name_against`, and there a
byte of it may be asked whether it is below or above `b`, which has to be `NAME_POOL[at + i]`, bound
once and never written again. `name_against` takes the name and a row's number and nothing else, and
answers a number.* A byte held to a literal is a finding there as anywhere. Ten plants in the
self-check each miss one part of that. The first form of the rule let `b` be changed by `-=` and a
sink stand beside the name, and the separate checker wrote a pattern reader that it passed.

### TM-298 — cycle 0.6's gate is three sweeps and a corpus

**2027-01-01, cycle 0.6.** Z-21 to Z-23; V-5, V-7.

**The decision.** *`every_zone_row` asks the lookup for every row of the tables and for every change
of a rule from 2020 to 2100 that is past its zone's last row. `every_zone_hour` takes each hour from 1970 to 2040 in eight zones to its reading
and back. `every_zone_change` asks it what Python's `zoneinfo` says, of every name.*

- **The corpus is every change the release's files list**, which is to 2037 or later, and each
  rule's own in sixteen years after that, the last 9998: 30 457 seconds in 440 zones, at 171 of
  which nothing changes, for a file lists those too. With 7 040 other moments it is a megabyte of
  source, and `check_tables_regenerate` compares it.
- **The edges are held to Python too.** The generator asks `zoneinfo` for both its moments of four
  readings around each change, and refuses to write a corpus where they are not the ones the sweep
  will ask for.
- **Each of them is written and read back in RFC 3339** where the offset has no seconds, which is what V-5 asked of cycle 0.4 and
  TM-287 left to this one.
- **What none of them sees** is a fault of `zic`'s (TM-289).

### TM-299 — a `Period`'s fields are open, and three functions add one, each named for what it adds to

**2027-01-01, cycle 0.7.** `SPAN_MODEL.md` N-4 to N-9; renames what §5 and `VERIFICATION.md` called
`period_add`; amends TM-229's marks.

**The decision.** *`Period`'s four fields are plain: every value of each is a span, so there is
nothing for a constructor to refuse. `date_add`, `civil_add` and `zoned_add` add one to a
`CivilDate`, a `CivilDateTime` and a `ZonedDateTime`.* One name cannot serve three types here, and
`timestamp_add` already says first what it adds to.

- **Each step's answer is a date of the calendar before the next starts**, so a year past 9999
  followed by twelve months back is refused, and not worked out to a date a later step would reach.
- **`date_add` refuses a span with a time in it.** A date has nowhere to put it, and dropping it
  would answer another question.
- **The nanosecond step has no wide integer in it.** The span's nanoseconds are divided into days
  and a remainder before anything is added, as `timestamp_add` does, so no sum comes near an
  `int64`'s ends and nothing is narrowed. TM-229 marked that row; the mark is taken off.
- **`period_neg` and `period_normalise` can fail**: the least `int32` has no opposite, and the
  most years have no room for one more.

### TM-300 — what "whole units between" means where a month is clamped

**2027-01-01, cycle 0.7.** N-15, M-19.

**The decision.** *`date_until` answers as many whole units as can be added to the first date
without passing the second, and then days. `timestamp_until` is the same of two readings in UTC,
and then the time. Both never fail, no part goes the other way from the rest, and adding the answer
to the first is the second, exactly.*

- **`period_between` is years, then months, then days, and has at most eleven months.** From 29
  February 2024 to 28 February 2028 three years end on 28 February 2027, and twelve months more
  fit, which is a year by another name. It answers 3 years, 11 months and 31 days.
- **There is no `civil_until`**: `timestamp_until` of two `civil_to_utc`s is it. One can be added.

### TM-301 — a month is counted in and not rounded to, and the compiler says so

**2027-01-01, cycle 0.7.** N-16, N-17, N-19.

**The decision.** *Two enums: `DateUnit`, days, months and years, is what a distance is counted in,
and `TimeUnit`, a nanosecond to a day, is what a reading is rounded to. Rounding to a month does not
compile.* `probe26c` holds it. A refusal when the program runs would have been a fourth thing to
handle for a mistake nobody makes on purpose.

- **`HalfUp` goes to the later.** N-17 said half away from zero. A reading has no sign: taken from
  1970, half a second before it would round back and half a second after it on. Every count is from
  the start of the reading's own day.
- **`Trunc` is `Floor`, for the same reason**, and both are kept, because N-17 lists both and a
  reader looks for either.

### TM-302 — adding to a reading in a zone asks for a choice, and only where there is one

**2027-01-01, cycle 0.7.** N-13, N-14.

**The decision.** *`zoned_add(z, p, how, why)` takes one of `ZoneChoice`'s four, `Strict`, `Earlier`,
`Later` and `Compatible`, with no default. The years, months and days move the wall reading, which
is made a moment as `how` says; the nanoseconds are then added to the moment.* `zoned_by` is the
four functions of Z-16 behind one argument, for a program that passes the choice along.

- **A span with no years, months or days never asks.** The moment is known. Asking again would take
  the second half past one to the first, and a program that adds nothing would go back an hour.

### TM-303 — a reading in a zone is rounded to a moment when its clocks read a whole unit

**2027-01-01, cycle 0.7.** N-16, N-18.

**The decision.** *What is behind a reading is the last moment, not after it, when its zone's clocks
read the whole unit the reading is in, or went forward past it. What is ahead is the first moment
after it when they read any whole unit, or went forward past one. Rounding goes to the nearer of
the two in time.*

- **A day is the day on the wall**, 23 hours or 25, and turns half way through what it has. One
  with no midnight starts when its clocks passed it: Toronto's 31 March 1919 at 00:30.
- **Ahead is any whole unit, because the next one by the reading can be further than one read
  again.** At ten to two on the night clocks go back to one, one o'clock again is ten minutes off,
  and two o'clock seventy.
- **It asks nobody for a choice.** Of two moments with one reading it has the one nearest, and
  where there is none it has the change.
- **Near the calendar's ends only what is chosen has to be in it.**

*(Cycle 1.0, TM-324: of a day, what is behind is the first such moment and not the last.)*

### TM-304 — how a span is written, and what else is read

**2027-01-01, cycle 0.7.** F-2, F-3, F-14.

**The decision.** *`period_to_iso` writes each part that is not zero, and `PT0S` for none. A span
whose parts all go back has one minus, before the `P`; one that goes both ways has a minus at each
part that goes back. It never fails. `period_parse_iso` reads what that writes, and weeks, zeros in
front and a comma.*

- **The minus is ISO 8601-2's.** ISO 8601 itself gives a duration no sign. One minus in front is
  also XML Schema's, so a span that goes one way is read by both.
- **Weeks are read and never written**: a `Period` has no weeks, and `P2W` is fourteen days. ISO
  8601 has them alone; beside other parts they are its part 2's.
- **A fraction is read at the seconds alone.** ISO 8601 lets the last part have one, and a tenth of
  a month is no number of anything. Half an hour could be added.
- **A minus in front and one inside is refused.** ISO 8601-2 gives it a meaning, the one in front
  turning every part round, and a person reading it has to do that sum.
- **`period_parse_iso` answers a `Period`**, so `check_no_format_string` has that among a parser's
  answers (TM-286).

### TM-305 — cycle 0.7's gate is every worked example and five sweeps

**2027-01-01, cycle 0.7.** V-3, V-7.

**The decision.** *Every row of `SPAN_MODEL.md` §3's tables is a line of
`tests/unit/period_examples.npk`, its surprises too. `every_month_step` walks a calendar of its own
a month at a time; `every_distance` holds N-15's three promises; `every_span_reads_back` is the
text's round trip; and `every_zone_step` and `every_zone_rounding` ask the zoned half of every
change in the zone cross-oracle's corpus.* The last two want what the corpus says, which is
Python's, and use nothing of the library's tables. What they do not see is a fault of `zic`'s
(TM-289).

### TM-306 — what the first two programs lacked is added where it could make a date wrong, and ten names

**2027-01-01, cycle 0.7.4.** Q-4, TM-103, TM-104.

**The decision.** *Two programs were written with the library by somebody who had not worked on it: a
`date` command and a scheduler, with only what `src/lib.npk` exports, and without changing it. They
noted 29 awkward things. What could lead a careful person to a wrong date is put right now; what is
only longer to write waits.* The list, and what was done with each, is `roadmap/0.7/0.7.4.md` §2.

- **Ten names**: `parsed_timestamp`, `zoned_until`, `civil_until`, `period_years`, `period_months`,
  `period_days`, `period_from_duration`, `period_times`, `month_name`, `weekday_name`.
- **No new stop**: an importer owes fifteen arms, as before.
- **The programs belong in `nitpick-posix`** (TM-103) and are handed on, not committed here.

### TM-307 — a parsed text's point in time has a function

**2027-01-01, cycle 0.7.4.** F-13.

**The decision.** *`parsed_timestamp(p)` is the point in time, and fails `ETimeValue` for a text with no
date, no time or no offset.* The step was the caller's, in a comment; and the wrong step,
`civil_to_utc(p.civil)`, compiles and is an hour off in London's summer. The program's writer wrote
the right one twice.

- **It assumes no zone.** A text with no offset names no point in time, and UTC would be a guess.

### TM-308 — how far apart two readings in a zone are is counted by its clocks

**2027-01-01, cycle 0.7.4.** N-15.

**The decision.** *`zoned_until(a, b, unit)` counts, by the clocks of `a`'s zone, as many units as can
be added to `a` without passing `b`'s moment, then as many days, and then the time that passes.
`zoned_add` of the answer to `a` by `ZoneChoice.Compatible` is `b`'s moment. `civil_until` is the same
of two readings with no zone.* `timestamp_until` counts UTC's days, so from one midnight in London to
the same a month on it says 30 days and 23 hours in March.

- **Moments are compared, not readings.** Counting readings would say a whole day where the day leads
  to a reading the clocks skipped, and leave a time with the other sign.
- **It always uses `Compatible`** and has no choice to ask for: the promise is about that one.
- **The first reading's zone is the one asked**, where the two are in two.

### TM-309 — one part of a span, and a span so many times over

**2027-01-01, cycle 0.7.4.** N-4, N-10.

**The decision.** *`period_years`, `period_months` and `period_days` take an `int32` and never fail;
`period_from_duration` takes an exact span; `period_times(p, n)` takes a span `n` times, and fails
`ETimeValue` where a part does not fit.* The last is there because a series made from its last answer
drifts: monthly from the 31st goes 31, 28, 28. `SPAN_MODEL.md` N-10 says so now, which no page did.

- **`times_within` is the one that computes in `int128`**, and §5's table marks it.
- **Nothing of a `Duration` becomes a day.** 24 hours stay hours, because a day may be 23.

### TM-310 — five layout parts with no zero in front, and a small `pm`

**2027-01-01, cycle 0.7.4.** F-4, F-7.

**The decision.** *`Month`, `Day`, `Hour24`, `Hour12` and `AmPmSmall`. `3 September 2026, 2:05 pm`
could not be written, and a great many dates are.* The four numbers are written as they come. Their
names are `Month2`'s and its fellows' without the width.

- **Read back, each of the four takes one digit or two and no zero in front**, so that one reading has
  one text.
- **The four count among F-7's numbers of no fixed width**, so no two may meet, and `DaySpace2` may not
  follow one with only digits between. That refuses a few layouts that could be read one way, such as
  `Month` and `DaySpace2` alone; a literal between the two is what to write. A finer rule could be
  added later and would refuse nothing that is read now.
- **Added at the enum's end**, after `UnixSecs`.

### TM-311 — a parse failure says when a text denies itself, and when it is too long

**2027-01-01, cycle 0.7.4.** F-15, F-2.

**The decision.** *`ParseExpect` has `Agreement` and `Length` too. `Value` had been said of a weekday
that is not the date's as it is of a month 13, and `EndOfInput` of a text past 128 bytes.* A program
that shows the message to somebody had to name every cause there could be. And `period_parse_iso` reads a plus in
front of a span, as it did a minus: ISO 8601-2 has both.

- **A `pick` over `ParseExpect` that names every kind and has no `(*)` has two more to name.** Before
  1.0 that costs nobody; after it, it would be a major version (TM-013).

### TM-312 — the README has a whole program, and it is a test

**2027-01-01, cycle 0.7.4.**

**The decision.** *The README shows one program, with every arm its `failsafe` owes, and what it
prints. `tools/gen_readme_program.py` takes both out of the page as a `golden` of the suite, and
`check_tables_regenerate` holds the two to the page.* The page had no line of code, and the arms were in
no list that could be copied. A program on a page that nobody runs is wrong within a few compilers.

### TM-313 — the calendar's types, a reading in a zone and a parsed text are `Copy`

**2027-01-01, cycle 0.7.4.** C-8c, M-5.

**The decision.** *`CivilDate`, `CivilTime`, `CivilDateTime`, `Weekday`, `Month`, `ZonedDateTime`,
`Parsed`, `ParseError` and `ParseExpect` claim `Copy`, as `Timestamp`, `Period` and `ZoneId` do.* Each
is a few numbers and owns nothing, and without it the library's own `Vec` could not hold the library's
own dates. A consumer cannot add it, since the impl is the type's module's to write. The last three
have `Eq` and `Clone` as well, and not `Debug`: a derived `debug` builds texts of its own, and
`check_emitters_allocate_nothing` counts it among `fmt`'s functions, none of which may (F-11).
`parse_error_text` is what shows one.

### TM-314 — every parser is given random texts, a million on every full run and a hundred million by hand

**2027-01-01, cycle 0.8.0.** Says how V-9 is built.

**The decision.** *`tests/fixtures/fuzz/fuzz.npk` makes each text from a seed and says what a parser owes
it. Two programs use it: the sweep `every_fuzzed_text`, a million texts on every full run, and
`fuzz_many.npk`, which `tools/fuzz_parse.py` builds and runs side by side, a hundred million unless told
otherwise.* A text is, mostly, a good one of the parser's own format, changed up to five times; one in
sixteen is a committed text, one is another format's, and one is bytes from anywhere. What is owed is V-9's four, and more: a refusal is `ETimeParse` and points
inside the text, a success leaves the caller's `why` alone, what was read is a date and a time there are, and a prefix
parser and the whole one agree. `fuzz.npk`'s header has the list.

**Why the library makes its own texts, and not Python.** A program that reads its inputs from a file
measures the file. A hundred million texts take about a minute of one processor here, and every one can be
had again from a seed and a number.

**What it found.** Nothing: 100 000 000 texts, of which 16 924 158 were read. And what it cannot find was
asked another way, once: 24 million more, made the same way, were read by a second reader, written in
Python, and the two agreed on every one.

*Alternatives declined:* **a fuzzer guided by coverage** — it is somebody else's instrumented compiler,
and a parser with no state that survives a byte has few paths to be guided to. **The hundred million on
every full run** — both legs of it, one not optimised, would be longer than all the rest, for a domain nobody can
call whole.

### TM-315 — the library's speed is two numbers, and only the one that no machine changes is on every run

**2027-01-01, cycle 0.8.2.** Settles O-X4; V-12, V-13.

**The decision.** *`harness/bench.py` times seven pieces of work and is run by hand. A time is held to the
newest baseline only on the machine that wrote it, and a piece past 20% is measured twice more before
it is believed. How often each asks for memory is held on any machine; and
`tests/unit/work_allocates.npk` holds the six that ask for none on every full run.*

**O-X4's answer: no buffer is kept between calls.** Writing RFC 3339 into the caller's `Bytes` asks for
no memory. Writing it and taking it as a `string` asks twice, for the buffer and for the copy, and takes about 1.8 times as
long, 274 ns against 150 on the machine of `meta/bench/2027-01-01.txt`. A buffer kept in the module would save the first of the two, and would be
state in a module that has none (TM-018). A caller to whom it matters keeps its own `Bytes`, which is
what F-10 says.

*Alternatives declined:* **the times as a part of the full run** — it runs beside other work, and a time
taken then is the machine's and not the library's.

### TM-316 — steps that lead back to the same date are no steps

**2027-01-01, cycle 0.8.4.** Amends N-14 and Z-17, and TM-302's first rule.

**The decision.** *`zoned_add` asks the zone's choice again only where its calendar steps come to another
date.* It asked wherever the span had a step. A year less twelve months is no distance, and from the
second 01:30 in London on 25 October 2026, the one an hour after the first, adding it moved the moment
back an hour by the choices `Earlier` and `Compatible`, and by `Strict` was refused.

**Why it was not seen.** Every span the tests added that came to nothing had nothing in it. The
specification said "a span with no steps", and the reader who compared the two asked what a span is whose
steps cancel. `period_examples` asks now, and fails with 69 without the change.

*Alternatives declined:* **balancing the span first** — a year less twelve months balances and a month
less thirty-one days does not, and both come back to the same day from there.

### TM-317 — what the checks did not see is checked, and what nothing would do is refused

**2027-01-01, cycle 0.8.4.** From reading `BUILD.md` and `TESTING.md` against the harness.

**The decision.** *Each of these had a rule and nothing that held it, and has a check:*

- `src/host/`'s public functions are the five H-1 names, what it asks the kernel for and which builtins it calls are the
  ones it may, and every test that calls one of its functions says `// stress: 40` or more (V-11);
- the tables of a zone's rows are indexed in one place each (S-17), and the sizes the specifications
  give are measured;
- the slice laid over a `Vec`'s pointer is given that `Vec`'s own count, and in `vec_push`, which appends, its room (S-17c, TM-201);
- `tools/tzdata/tzdata.zi` is the file its page names, by SHA-256 (Z-4);
- a document the specification's index lists is there, and H and K rules resolve as the others do;
- a marker that its stage does not read, and a manifest's `kind` that no stage has, are refused by name.

**And the sweeps' threshold is 180 seconds, not sixty** (B-9). It was passed at cycle 0.7 and nobody
noticed, since nothing said so. The run prints the sum beside it now. The stage stays whole: what a threshold
was for is a run nobody skips, and no run may.

*Alternatives declined:* **moving the slow sweeps to a run of their own** — a gate that not every run asks is
a gate that one day nobody asked.

### TM-318 — a number made smaller is checked, tested, or plainly small

**2027-01-01, cycle 0.8.4.** Amends S-15b and N-20b, which asked a `prove` and a test of each.

**The decision.** *A narrowing whose bound can be read off its own line or the few above it needs no test at the
bound, and says its bound in a comment where it stands. One whose bound comes of arithmetic keeps its check, or its `prove` where
nothing can reach it, and its test at both ends.* About a dozen
sites had neither a test nor a reason: a table's index, a count of months under twelve, an offset a
check just above has bounded, a fraction under a second.

*Alternatives declined:* **a test for each** — there no input reaches the bound, so the test could
only repeat the line.

### TM-319 — a page holds no code of its own

**2027-01-01, cycle 1.0.** Amends B-4c's list of suites. TM-312's reason, for the whole guide.

**The decision.** *Every block of code or output in `docs/` is taken from a file of `examples/` and names it, and
each of those programs is a member of the suite.* The `golden` stage compiles each, runs both legs and holds
what it prints to the `.txt` beside it; the four that read the machine's clock or its zone are run forty times and
held to their exit code. `check_guide` holds the page to the files, every link to a file, and every example to a page.

**What no check sees** is whether a sentence is true. Two separate readers asked that, one who knew only the guide and built
programs from it, and one who took each statement to the code.

*Alternatives declined:* **compiling the blocks out of the pages** — a block is a few lines of a program, and
what has to be added round it is the part a reader copies wrongly. **Generating the pages** — a page
is written for a reader, and a generator's output is not edited by the next person who finds a better sentence.

### TM-320 — every public name is on one page, as it is declared

**2027-01-01, cycle 1.0.**

**The decision.** *`docs/functions.md` has each name that `src/lib.npk` exports, once, with its declaration on one
line as the library spells it and a sentence of what it does.* `check_guide` compares the two both ways. A field's
`sealed` and its limit are left out, since they say what nobody outside may do, and a `hidden` field with them.

### TM-321 — the table of arms is on a page, and is the measured one

**2027-01-01, cycle 1.0.** K-8, S-6.

**The decision.** *The table of `docs/failsafe.md` is what `arms.published` makes of the bills that
`check_failsafe_arms` measures, and a run where the two differ is red.* It counts the language's own errors with
the library's, since a program has to name both, and the page says which parts a program has to import beside it to write a date.

### TM-322 — a test uses every public name

**2027-01-01, cycle 1.0.** 1.0.0's checklist.

**The decision.** *`tests/conformance/every_name.npk` uses each of the 176 names, and `check_guide` holds it to the
umbrella.* A name taken away or renamed stops it compiling. It asks little of each: what they answer is asked elsewhere.

### TM-323 — every rule of the runner has been seen red

**2027-01-01, cycle 1.0.** Settles V-14c's list, TM-317's remainder.

**The decision.** *The self-check's part G drives nine rules of the harness that no run had ever seen fail, each beside a
control that must pass*: the symbol scan, the two builds compared, the exact LLVM version, a test's environment, the repeats
of `stress:`, `expect-error-at`, a golden's two legs, an entry that selects no file, and a sweep that declares no
domain. Where the rule is the stage's and not the compiler's, a script stands in for the program, so the fault is in exactly
one place.

### TM-324 — a day begins once

**2027-01-01, cycle 1.0.** Amends TM-303. N-18.

**The decision.** *A day in a zone begins at the first moment when its clocks read its midnight or went forward past it, and
every reading of that date is cut to it.* TM-303 took the last such moment behind the reading. Where clocks go
back over midnight those are two: on 25 October 2026 in the Azores, half past midnight the first time
was cut to the first midnight, and every later reading to the second, an hour after. A program that groups by day had two
days of one date. 206 dates of 2000 to 2027 had it, by asking each zone.

- **Ahead of a reading is when the next date began.** Where the clocks have gone back from that one already, as St
  John's did at a minute past midnight until 2011, it is the next midnight they read.
- **A day rounded forward is not always a day begun.** That next midnight is such a case: St John's half past eleven the second time on 6 November 2010 goes on to the second midnight of the 7th, and cutting the answer goes back to the first.
- **An hour and a minute keep TM-303's rule.** An hour that comes twice is two hours, and a reading is in one of them.

**Why it was not seen.** The sweep that asks every change had TM-303's rule in its own words, so it and the library agreed. It was
found by writing the sentence "`zoned_truncate_to(z, TimeUnit.Day)` is when its day began" and having a reader take it to
the code. The sweep asks the new rule now, and fails without the change, as `rounding` does, with 1.

*Alternatives declined:* **the midnight nearest the reading** — it is what there was. **The second midnight for every reading** —
then the first hour is before the day it is in began.
