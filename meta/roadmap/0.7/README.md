# Cycle 0.7 — Calendar arithmetic

> **Where the consumer lives (TM-103):** `date` **and** `crontab`/`at`, in [`nitpick-posix`](https://github.com/alternative-intelligence-cp/nitpick-posix) — **not** in this repository's
> `examples/`. A consumer is a real program with its own lifetime, and
> `examples/` would make one that outgrows this library move, and one that
> consumes several pick a parent. The import is by relative path until the
> compiler's dependency resolution lands, and the repository's GitHub
> description and topics are set in the same pass that creates it.

**`Period` addition, the clamping rules, `until`, rounding — and the dogfood
consumers.** The cycle where the library meets somebody using it.

## Decisions in

TM-012 (`Period` cannot be added to an instant), TM-021 (clamping, and neither
associative nor invertible), TM-022 (wall versus instant on a zoned value). All
settled.

**Open questions to settle:** Q-4 — the dogfood consumers. Recommendation on
file: a `date`-equivalent CLI **and** a small scheduler, because the CLI
exercises formatting breadth and the scheduler exercises DST edges, which is
where a date library is actually wrong. *(Settled 2026-09-03 as recommended,
TM-103 and TM-104 — the programs in `nitpick-posix`, as the note at this
file's head says; dated at cycle 0.3.3, beside E2-6.)*

## Subcycles

| # | Topic | Ends with |
|---|---|---|
| 0.7.0 | **`Period`** — the type, negation, `period_normalise`, the ISO 8601 duration format | a calendar span that is not a duration |
| 0.7.1 | **Addition** — the four steps, the clamping, the worked examples as tests | every example in `SPAN_MODEL.md` §3 |
| 0.7.2 | **Zoned addition** — wall for calendar steps, instant for nanoseconds | the 23- and 25-hour days |
| 0.7.3 | **`until` and rounding** — the inverse question, and truncation | `a + (b until a) == b` |
| 0.7.4 | **The consumers** — the CLI and the scheduler, written as consumers | a triaged findings list |
| 0.7.5 | **Close** | `done/0.7/`, `0.8.0.md` written |

## Checklist

### 0.7.0 — `Period`
- [x] `Period { years, months, days, ns }` with mixed signs legal (N-6) — *open fields, TM-299*
- [x] **not normalised across unit boundaries** (N-5); `period_normalise` exists and nothing calls it implicitly — *months to years alone*
- [x] the `ns` part normalised, because it is exact and has nothing to disagree with — *it is one number, so there is nothing to do*
- [x] `period_to_iso` / `period_parse_iso` for `P1Y2M3DT4H5M6S` — *TM-304*
- [x] **`Period + Timestamp` and `Period + Instant` do not exist** (TM-012) — rejection tests assert the programs do not compile — *`probe26` and `probe26b`*

### 0.7.1 — addition
*(From cycle 0.3's close — `meta/roadmap/done/0.3/0.3.1.md` §7: `period_add`'s
nanosecond step is `SPAN_MODEL.md` §5's fourth marked `int128` site, and both
wide checks read it the day it is written — `check_int128_sites` its
spelling and `check_wide_types` its emission (TM-246, TM-251).)*
- [x] the order: years, months, days, nanoseconds, each clamped before the next (N-8) — *`stepped`*
- [x] the year and month steps clamp the day to the last of the target month (N-9); the day step is exact and never clamps (N-11) — *`every_month_step`*
- [x] **every row of `SPAN_MODEL.md` §3's worked-example tables is a test**, by name — *`period_examples.npk`, each with its exit code*
- [x] N-10's non-associativity and N-12's non-invertibility as **explicit tests that assert the surprising answer** — so that a later "fix" is a red run — *exits 15 to 19*
- [x] the arithmetic's range checks return `ETimeValue`/`Overflow` before D-210's trap (S-12) — *and the nanosecond step needs none, TM-299*

### 0.7.2 — zoned addition
- [x] calendar steps move the **wall clock**; the nanosecond step moves the **instant** (N-13, TM-022) — *`zoned_add`, TM-302*
- [x] the three rows of N-13's table as named tests, over a real zone and real transition dates — *exits 50 to 52, and `every_zone_step` at every change*
- [x] a wall step landing in a gap or an ambiguity takes the resolution mode as a **parameter** (N-14); there is no default — *`ZoneChoice`*
- [x] the `ZonedDateTime` invariant (M-14) re-checked after every addition — *`zone_at` builds every answer, and the sweep reads it back*

### 0.7.3 — `until` and rounding
- [x] `date_until(a, b, unit)` yielding whole units and a remainder, defined so `a + result == b` **exactly** (N-15) — and a property test over a generated pair corpus asserting it — *TM-300, `every_distance`*
- [x] `timestamp_until(a, b, unit)` in whole days, months or years — `TIME_MODEL.md` M-19's calendar-scale answer, `date_until`'s question asked of two readings in UTC *(moved here from cycle 0.2.3, TM-237: whole months and years are `Period` addition's clamped steps, and `Period` is 0.7.0's)*
- [x] `period_between` as the largest-unit-first decomposition, documented as **not** round-tripping through `period_normalise` (N-15) — *at most eleven months, TM-300; so normalising never changes it, and what it need not match is `date_until`'s months*
- [x] `truncate_to` and `round_to` over nanosecond … day (N-16) — *`rounding.npk`*
- [x] `RoundMode` with `HalfUp` as the plain `round_to`'s (N-17), and each mode tested at a tie — *TM-301*
- [x] truncating a `ZonedDateTime` to a day truncates the **wall** day (N-18) — *TM-303, `every_zone_rounding`*
- [x] **units above `day` refused for rounding** (N-19), with a rejection test — *`probe26c`: it does not compile*

### 0.7.4 — the consumers
*(2027-01-01: done, [`0.7.4.md`](0.7.4.md). The programs belong in `nitpick-posix` (TM-103), which is
not this workstream's to write in, so they are handed on and not committed here.)*

- [x] Q-4 decided and recorded — *TM-103, TM-104*
- [x] a `date`-equivalent CLI: parse and format in every supported format, convert between zones, arithmetic on the command line — *as handed on*
- [x] a small scheduler: "the next N occurrences of this rule in this zone", which is the program that meets every DST edge in anger — *as handed on; 18 000 of its commands agree with Python*
- [x] **written without changing the library**, so every friction is recorded rather than smoothed over as it appears — *and by a session that had not worked on it*
- [x] every awkwardness written down as it is met, numbered, with the line that caused it — *29*
- [x] each finding triaged: **defect** (the library is wrong), **gap** (a consumer reasonably needs something absent), or **cost** (the library is right and this is what the design costs) — *`0.7.4.md` §2*
- [x] every `cost` written into the documentation, because an accepted cost nobody warned about is a defect in the documentation
- [x] the defects fixed with regression tests; the gaps either closed here or recorded as post-1.0 — *TM-306 … TM-313; O-X13 and O-X8 have the rest*

## Gate

Every worked example in `SPAN_MODEL.md` §3 is a passing test, `a + (b until a)
== b` holds over a generated corpus, and the two consumers run — with a triaged
findings list.

## Watch for

- **The temptation to make the arithmetic associative.** N-10 and N-12 record
  that it is not, and that every alternative trades one surprise for a worse
  one. The tests assert the surprising answers deliberately.
- **The scheduler is the honest test.** A CLI exercises breadth; a scheduler
  exercises the case where "the same time tomorrow" is 23 hours away, which is
  the one that produces bug reports.
- **Write the consumers as a consumer.** The value of 0.7.4 is the *record* of
  what was awkward, and a friction smoothed over in the moment is a friction
  the next user meets too.

## For the last gate

Choices made on the way that a reviewer may want to confirm or change, kept as cycle 0.4's are.

1. **0.7.4's two programs are written and not committed here.** They belong in `nitpick-posix`, and
   who puts them there and when is for the gate to say. They were written before the library was
   changed for what they found, and still have their own ways round it.
2. **The names**: `date_add`, `civil_add` and `zoned_add`, where the specification had `period_add`
   (TM-299); `DateUnit`, `TimeUnit` and `ZoneChoice`, which it had no names for.
3. **The nanosecond step has no wide integer**, where §5's table had marked one (TM-299).
4. **Half way goes to the later** and not away from zero, and so `Trunc` and `Floor` are one (TM-301).
5. **Rounding in a zone asks for no choice** where the clocks read a unit twice or never (TM-303).
6. **`period_between` stops at eleven months**, and leaves up to 31 days (TM-300).
7. **A span that goes both ways is written with a minus at each part that goes back** (TM-304). Some
   readers of ISO 8601 know only the one in front.
8. **Thirty-five new public names**, ten of them 0.7.4's (TM-306).
9. **The steps 0.7.0 to 0.7.3 are one commit**, as 0.5's and 0.6's were.
10. **Two things that could only be changed before 1.0 were left as they are.** `zone_at(t, z)` has the
    moment first where `zone_offset_at(z, t)` and its two fellows have the zone; the compiler refuses a
    mistake. And `timestamp_since(later, earlier)` is the other way round from every `_until`, which it
    cannot refuse, since the two have one type; `SPAN_MODEL.md` N-15 warns of it (0.7.4's findings 4 and 26).
11. **`ParseExpect` has two more kinds and `FmtPart` five more parts** (TM-310, TM-311), which after
    1.0 would break a `pick` that names them all.
12. **O-X8 is still open**, and is what the first outside program felt most of what is left.
