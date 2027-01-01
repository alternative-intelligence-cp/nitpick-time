# ntime

> **⚠ Experimental. Not for production use.** Nitpick is a work in progress and
> will stay unstable for a while. The language, the compiler, what it emits and
> every library built on it, this one included, can change at any time, with no
> compatibility promise. Don't build anything on it that you need to keep
> working, and don't use it anywhere a failure would matter.
>
> **The compiler this library is built with has known open faults,** some of
> them memory-safety faults: a correct program miscompiled, or a wrong one
> accepted. The open ones are listed in the compiler's
> [Issues](https://github.com/alternative-intelligence-cp/nitpick/issues?q=is%3Aopen+label%3Afault)
> and, in full, in its register
> [`meta/roadmap/OPEN_DECISIONS.md`](https://github.com/alternative-intelligence-cp/nitpick/blob/main/meta/roadmap/OPEN_DECISIONS.md).
> Safety is the design goal, not yet a guarantee.

Dates, times and time zones for **[Nitpick](https://github.com/alternative-intelligence-cp/nitpick)** —
the safety-critical systems language. No dependencies, no libc, no
`/usr/share/zoneinfo`, no C anywhere in the artifact. The time-zone database is
compiled in from a pinned IANA release, so the same program gives the same
answer on every machine.

> **Status: cycle 0.3, the host boundary, CLOSED on 2026-10-15, archived at
> [`meta/roadmap/done/0.3/`](meta/roadmap/done/0.3/README.md) — the clocks,
> the purity boundary's instruments, the system zone, the adoption of
> compiler `7e91730` and the double. Cycles 0.4 to 0.7, formatting and parsing,
> the zone tables, zoned time and calendar arithmetic, are built, each with its
> gate, and wait for their close, and so do cycle 0.8's hardening and cycle 1.0's guide and examples.** The compiler is `374cc0bb` since 2026-12-31.
> Before cycle 0.3, cycle 0.2, instants and timestamps, CLOSED on 2026-10-02
> ([`meta/roadmap/done/0.2/`](meta/roadmap/done/0.2/README.md)), and cycle
> 0.1, the civil calendar, on 2026-09-26 ([`meta/roadmap/done/0.1/`](meta/roadmap/done/0.1/README.md))
> — each with its code, its gate and its audit done.
> What exists: `src/core/` — `Vec<T>`, `Bytes` and the named limits — since
> cycle 0.0, its `Vec` holding only `Copy` elements since cycle 0.2.0b; and
> `src/cal/` — `CivilDate`,
> `CivilTime`, `CivilDateTime`, `Weekday`, `Month`, the day-number algorithms,
> the weekday, the day of the year and the ISO week date — whose gate is
> exhaustive: every day of years −9999 … +9999 goes to its day number and back,
> both ways, on every full run, and every date of years 1 … 9999 agrees with
> Python's `datetime`. Since cycle 0.2.0, `src/span/` holds `Instant`, a
> reading of one of two clocks that no function converts to a point on the UTC
> scale, nor the type implicitly, nor the language's cast, and since cycle 0.2.1
> `Timestamp`, such a point, with one spelling per instant. Since cycle 0.2.2
> a `Timestamp` converts to its civil reading in UTC and back, and both
> directions are checked on every full run, over both sides of every day
> boundary in the range and every second of 512 days chosen at random. Since
> cycle 0.2.3 `ntime` adds the minute, the hour, the day and the week to the
> prelude's `Duration` — a day
> exactly 86 400 seconds, not a calendar day — moves a `Timestamp` by one, and
> gives the span between two, refusing one past `Duration`'s ±292 years rather
> than wrapping it. Since cycle 0.3.0 `src/host/`, the one module that touches
> the machine, reads its clocks: the realtime clock as a `Timestamp`,
> range-checked, the monotonic and boot clocks as `Instant`s, and each
> clock's resolution; since cycle 0.3.1 two readings hold the rest of
> the library pure, of its source and of the compiler's own output for it;
> and since cycle 0.3.2 it says which zone the machine names, and by which
> mechanism — `$TZ`, `/etc/localtime`'s link or `/etc/timezone` — or that
> none does, never UTC. Since cycle 0.3.3 it has a double, in `tests/`: a
> clock-dependent function written against the seam the double plugs into
> runs against the machine in a program and against readings a test sets.
> Since cycle 0.4.0 `src/fmt/` holds the layout type: a date's written form as
> a value built part by part in code, never read from a pattern string. Since
> cycle 0.4.1 it writes dates and times: by a layout, or in RFC 3339, the ISO
> 8601 date, time, week-date and ordinal-date forms, an email's date, an
> HTTP date and Unix seconds, each into a buffer the caller hands it, and each
> refusing what its format has no spelling for. Since cycle 0.4.2 it reads the
> same formats back, and by a layout: a text that is not in the format is
> refused, and the caller is told at which byte and what was expected there.
> Since cycle 0.4.3 every full run writes and reads back each date of a generated
> list by every format, and since cycle 0.4.4 reads the standards' own examples.
> Since cycle 0.5 the time-zone database is in the library's source, release 2026f,
> and a program can ask for the release's name. Since cycle 0.6 it answers for a zone: its
> offset at any moment, a moment's wall reading there, and a wall reading's moment, by four
> functions whose names say what to do where the clocks showed that reading twice or never.
> Every change the release lists agrees with Python's `zoneinfo` on every full run. A program
> that imports `ntime` carries the tables, about 340 KB, whether or not it names a zone.
> Since cycle 0.7 it does calendar arithmetic: a span of years, months, days and a time, added to
> a date, a reading, or a reading in a zone, where a day is the same time tomorrow; how far it
> is from one date to another; a reading cut or rounded to a unit; and a span written and read as
> ISO 8601 has it. Two programs, a `date` command and a scheduler, were then written with it from
> outside, and what they found missing that could make a date wrong is here too: the point in
> time a text names, and how far apart two readings are by a zone's clocks. Since cycle 0.8 every full
> run gives its parsers a million random texts, and every rule of its specification has been read against the code. What is left before 1.0 is in [`meta/roadmap/ROADMAP.md`](meta/roadmap/ROADMAP.md). The specification
> set is in [`meta/specs/`](meta/specs/) and the plan in
> [`meta/roadmap/`](meta/roadmap/), written the way the compiler's are — specs
> first, then a cycle map, then execution-grade subcycles, then code — against
> a compiler that is still moving, pinned by commit (`CLAUDE.md` names the pin:
> `374cc0bb` since cycle 0.4.0c, 2026-12-31; `f3143f65` and `934cb5c2` earlier
> that month; `84f79d41` from cycle 0.4.0b; `2e1cb4a` from cycle 0.4.0a, the
> adoption that opened cycle 0.4; `7e91730` from cycle 0.3.2a; `5fbaf4a` from
> cycle 0.2.0a, the adoption that opened cycle 0.2).
>
> *(Until cycle 0.1.5 this block read "Status: planning. No code yet" — false
> since cycle 0.0.4 — and "the compiler itself is at cycle 1.5"; between the
> close's two halves, that cycle 0.1 "is in its close … and the audit that
> closes it is next"; until cycle 0.2.0b, that cycle 0.2 "is next", which
> 0.2.0a had opened; until cycle 0.2.1, that timestamps were placeholders
> too; and until cycle 0.2.2, that an `Instant` could not be "converted to a
> wall-clock time" — a civil reading, in `meta/specs/GLOSSARY.md`'s words,
> where the conversion refused is to a point on the UTC scale, TM-226; and
> until cycle 0.3.0, that cycle 0.3 "is next" and the clocks placeholders;
> and until cycle 0.3.2, that `src/host/` read its clocks and nothing more;
> and until cycle 0.3.3, that its first subcycle alone was done, where the
> block went on to report the next two — the documents audit's TA-1, and the
> early ecosystem audit's E2-10; and until cycle 0.3.4, the close, that
> cycle 0.3 was in progress, its first five subcycles done; and until cycle
> 0.4.0a, that cycle 0.4 was next; and until 2026-12-31, that the pin was
> `2e1cb4a`, which three later moves had left behind; and until cycle 0.4.0,
> that the layout type was next and formats a placeholder; and until cycle 0.4.1,
> that nothing formatted with a layout; and until cycle 0.4.2, that nothing
> read a date back; until cycle 0.5, that zones were a placeholder; until cycle 0.6, that nothing looked one up; until cycle 0.7, that there was no `Period`; and until
> cycle 0.7.4, that cycle 0.4 was in progress, where it went on to report the next three.)*

---

## Why another date library

Because the mistakes date libraries make are the mistakes this language is
built to make unspellable, and because the ones it cannot make unspellable are
worth stating out loud instead of discovering.

**The clocks are different types, so you cannot confuse them.** A reading of
the monotonic clock and a reading of the system's realtime clock are not the
same kind of thing: NTP steps the realtime clock and never the monotonic one,
which is why the compiler's own deadline substrate will not use it at all — its
runtime calls it a wall clock (D-176). `ntime` makes that structural — an
`Instant` has no epoch, and the library measures only the distance between two
readings of one clock; a `Timestamp`, what the realtime clock reads, is an
absolute point on the UTC scale; and **there is no conversion between them**
— no function, no implicit one, not even the language's unchecked cast. A
timeout measured against the realtime clock is a bug you cannot write here by
accident: what you can write is a construction, `instant_of` handed a number
computed from a `Timestamp`, which names in writing the clock it claims to have
read. *(Until cycle 0.2.4b this said an `Instant` "cannot be built from a
number", and that the bug cannot be written at all — the cycle audit's C2,
TM-243; `meta/OPEN_QUESTIONS.md` Q-7 asked whether `instant_of`'s name should
say so, and the author's answer, on 2026-10-02, is that it keeps its name —
TM-248.)* *(Until cycle 0.2.2 this
paragraph called the realtime clock's reading "a wall-clock reading" — the
words `meta/specs/GLOSSARY.md` keeps for a civil reading, which a `Timestamp`
is not — and the clock itself "the wall clock" twice, TM-226.)* *(Until cycle
0.2.1 this said an `Instant` "yields only
differences". Its number is readable — a sealed field — so a program can
subtract two clocks' readings by hand, which the library refuses only in
`instant_since` and `instant_cmp`; and the language's `mono_now()` hands any
program the same number, so hiding it would close nothing — the workbench's
question 15, TM-219.)*

**Wall time and calendar time are also different types.** A `CivilDateTime` —
"2026-03-29 02:30" — is not a point in time until you say where. In most of
Europe that particular one does not exist, and in October the same wall reading
happens twice. `ntime` will not let you add a duration to a wall-clock reading
and pretend the answer is an instant; you convert through a zone, and the zone
tells you when the answer is ambiguous or missing rather than picking one
quietly.

**Exact spans and calendar spans are different types too.** A `Duration` is a
number of nanoseconds and adding it is exact. A `Period` is "one month", which
is not a number of nanoseconds and depends entirely on where you start.
Libraries that fuse them are the reason "add one month to 31 January" is a
famous question. Here the two cannot be added to the same things, and the rules
for what a `Period` does are written down with worked examples rather than
implied by an implementation.

**The zone database is compiled in and version-pinned.** Reading
`/usr/share/zoneinfo` means parsing a binary format from files the program does
not control, and it means the same program on two machines disagrees about what
time it is. `ntime` generates its tables from a named IANA release and commits
them as Nitpick source — the same choice the sibling TUI library made about
terminfo, for the same reasons, and the same one the compiler makes about every
generated table. Reading the system database is a post-1.0, opt-in module that
a program has to import on purpose.

**Overflow traps rather than wrapping.** Adding a century to a timestamp that
cannot hold one is a controlled stop in this language, not a silent journey to
the year 292 billion. The representable range is stated and checked at every
constructor, before the trap: a date outside it is refused, not built. *(This
said, until cycle 0.1.5, that the range would be "enforced by the type system
when the compiler's `limit<Rules>` lands". It landed at the compiler's 1.5.2,
and `ntime` uses it on its containers' lengths — TM-156 — while the calendar's
range stays the constructors' to refuse, `meta/specs/CALENDAR.md` C-8.)*

**Importing it costs a consumer at most three error identities — and one if all
you want is calendar arithmetic.** In this language every error identity a
library's reachable code can raise is a mandatory arm in every consuming
program's shutdown handler *("a library declares" until 2026-09-27: the
ecosystem audit's EC3, TM-213 — a declaration nothing raises costs nothing, and
a private one that is raised costs the arm)*, so the number is an API decision, not an implementation detail.
`ntime`'s is three. **The whole bill is larger**, because the language also
charges an arm for each kind of trap the imported code can reach — a division,
an overflow, an index, a loop's measure, a length's limit — on top of a floor
every program owes: measured at compiler `374cc0bb`, a program importing only
the calendar owes **11** <!-- [[sweep: arms_cal=11]] --> arms, and one importing
the whole library **15** <!-- [[sweep: arms_lib=15]] -->. The table is
`meta/specs/SAFETY.md` S-4, generated and checked against the compiler on
every run — and since the close's second half the two numbers here are held to
it too, so a bill that moves turns this page's run red (TM-205). *(Until cycle 0.1.5 this paragraph said importing
`ntime` "costs a consumer three `failsafe` arms", which counted the identities
and not the bill.)*

---

## Using it

**[The guide](docs/README.md) starts here**: a first program, which type to keep a time in, each format, the
zones, and every function. [`examples/`](examples/README.md) has the programs it shows.

There is no package to install yet: a program names this repository's `src/lib.npk` by its path
from the program's own file. This one stands two directories below this repository's root, as
`readme_program.npk`, the name its first line gives. It reads a time, and says what London's clocks
say a month later. [`meta/specs/BUILD.md`](meta/specs/BUILD.md) has the steps from a source to a
program: `npkc`, then `llc`, then `ld.lld`.

```nitpick
mod:readme_program;

use "../../src/lib.npk".*;

func:a_month_on = NIL(string:text, ParseError->:why, Bytes->:page) {
    Parsed:p = relay parse_rfc3339(string_bytes(text), why);
    Timestamp:t = relay parsed_timestamp(p);
    ZonedDateTime:here = relay zone_at(t, relay zone_by_name("Europe/London"));
    ZoneFault:unused = ZoneFault.Unknown;
    ZonedDateTime:later = relay zoned_add(here, raw period_months(1i32),
                                          ZoneChoice.Compatible, @unused);
    relay to_rfc3339_offset(later.timestamp, later.offset_secs => int64, page);
    pass NIL;
};

func:say = int32(Bytes->:page) never fails {
    Result<cstring>:c = to_cstring(raw bytes_take(page));
    if (c.is_error) { pass 1i32; }
    cstring:s = move(c.value);
    if (sys(1i64, 1i64, s.ptr, s.len).is_error) { pass 1i32; }
    pass 0i32;
};

func:main = int32(cstring[]:_~argv) {
    Bytes:page = raw bytes_init(64i64);
    ParseError:why = ParseError{ at: 0i64, expected: ParseExpect.Digit };
    Result<NIL>:r = a_month_on("2026-03-03T14:05:00Z", @why, @page);
    int32:code = 0i32;
    if (r.is_error) {
        code = 1i32;
        // `why` is written for a text that is not in its format, and for nothing else.
        if (r.err == ETimeParse) { drop parse_error_text(why, @page); }
        else { drop bytes_extend_str(@page, "no such zone, or a time that cannot be written"); }
    }
    drop bytes_push(@page, 10u8);
    exit code | (raw say(@page));
};

// What any program that imports this library has to name, each with the code it stops with.
func:failsafe = int32(Error:e) {
    pick (e) {
        (ETimeValue)        { exit 80i32; },      // a date or a time there is none of
        (ETimeParse)        { exit 81i32; },      // a text that is not in its format
        (ETimeZone)         { exit 82i32; },      // a zone, or a reading in one, there is none of
        (HeapBadRequest)    { exit 91i32; },
        (HeapOom)           { exit 92i32; },
        (IntOverflow)       { exit 93i32; },
        (OutOfBounds)       { exit 94i32; },
        (Unreachable)       { exit 95i32; },
        (WildLeak)          { exit 96i32; },      // a layout or a `Vec` never released
        (DivByZero)         { exit 97i32; },
        (DivOverflow)       { exit 98i32; },
        (StackExhausted)    { exit 106i32; },
        (MachineFault)      { exit 107i32; },
        (DecreasesViolated) { exit 108i32; },
        (LimitViolated)     { exit 109i32; },
        (*)                 { exit 99i32; }
    }
    exit 99i32;
};
```

```text
2026-04-03T14:05:00+01:00
```

The program is compiled and run with the suite. Every public name is a line of
[`src/lib.npk`](src/lib.npk), and what each one does is
above it, or above the group it stands in, in the module that line names.

---

## What it will provide

The **calendar** row exists since cycle 0.1, **instants** and the `Duration`
half of **spans** since cycle 0.2, **host** since cycle 0.3, **formatting**
since cycle 0.4.1, **parsing** since 0.4.2, **zones** since 0.6 and `Period`, the rest of
**spans**, since 0.7. What is left is in [`meta/roadmap/ROADMAP.md`](meta/roadmap/ROADMAP.md). *(It said "every other
row is a later cycle" until cycle 0.3.3 — the documents audit's TA-2.)*

| Layer | Contents |
|---|---|
| **calendar** | `CivilDate`, `CivilTime`, `CivilDateTime`, `Weekday`, `Month`, leap years, ISO week dates, ordinal dates — proleptic Gregorian, exact, and exhaustively tested over the whole supported range |
| **instants** | `Instant` (monotonic, no epoch) and `Timestamp` (absolute UTC, seconds and nanoseconds) |
| **spans** | the prelude's `Duration` for exact nanosecond spans, and `Period` for calendar spans: what adding one does is stated by example, on a date, a reading, and a reading in a zone; whole days, months or years between two dates; and cutting and rounding to a unit, a day at most |
| **zones** | the compiled-in IANA database, offset lookup, DST transitions, and explicit answers for ambiguous and nonexistent local times |
| **formatting** | RFC 3339, ISO 8601 (date, time, week date, ordinal date), RFC 5322, HTTP-date — as named functions, plus a **typed** layout for custom formats. There is no format-specifier language |
| **parsing** | the same formats in reverse, and a typed layout in reverse: strict, with one lenient function that lists what it lets pass, and a failure that says at which byte and what was expected. The round trip is a fixed point: what is written reads back as what it was, checked over 1.1 million trips and 200 000 random layouts on every full run |
| **host** | the one impure module: the realtime and boot clocks through `clock_gettime` and the monotonic one through the floor's `mono_now()` (`meta/specs/HOST.md` H-5), each clock's resolution through `clock_getres`, and the system-zone discovery a program has to ask for — and, in `tests/`, its double *(this row said "`clock_gettime` for the three clocks" until cycle 0.3.3 — the documents audit's TA-2)* |

---

## Layout

```
src/          # THE LIBRARY — Nitpick source only
  core/       #   growable storage, byte building, the named limits
  cal/        #   the civil calendar and its algorithms
  span/       #   Instant, Timestamp, the conversions, the Duration interop, Period and rounding
  zone/       #   the GENERATED time-zone tables and the offset lookup
  fmt/        #   formatting and parsing, and the typed layout
  host/       #   the only module that asks the machine anything
tests/        # probe, conformance, unit, golden, rejection, fixtures, double
examples/     # small programs to run and copy from, each one a member of the suite
harness/      # the Python build and test runner, until `npkg` can build a library
tools/        # generators — the civil cross-oracle's corpus since cycle 0.1.4, the tzdb
              # tables since cycle 0.5; everything they emit is committed
meta/specs/   # the design authority
meta/roadmap/ # the plan, in numbered cycles
docs/         # the guide, and every public name
```

## Specification

[`meta/specs/`](meta/specs/) is the authority on behaviour, and
[`meta/DECISIONS.md`](meta/DECISIONS.md) records every settled design decision
with its reasoning — start there when something looks unusual, because it is
recorded why.

## Plan

[`meta/roadmap/ROADMAP.md`](meta/roadmap/ROADMAP.md) is the cycle map. A cycle
is a folder, a subcycle is a file inside it, and a finished cycle moves to
`meta/roadmap/done/`.

## Requirements

Linux on x86-64, the Nitpick compiler, and LLVM 20.1.8 — the same toolchain the
compiler pins (20.1.2 until cycle 0.3.2a). Nothing else, at build time or at run
time.

## Licence

Apache 2.0. See [`LICENSE`](LICENSE).
