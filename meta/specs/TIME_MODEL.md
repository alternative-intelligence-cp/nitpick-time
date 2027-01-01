# The time model

The type set, and why each distinction exists. **This is the document that
decides every other one.** Almost every bad idea in a date library is a type
distinction it declined to make, and almost every good one is a conversion it
refused to perform implicitly.

---

## 1. Three scales, and they are not the same kind of thing

| Scale | Question it answers | Type |
|---|---|---|
| **monotonic** | how much time has passed since some earlier reading? | `Instant` |
| **absolute** | which point on the UTC timeline is this? | `Timestamp` |
| **civil** | what would a clock on a wall say? | `CivilDateTime` |

**Rule M-1 (TM-010) — these are three types and there is no implicit conversion
between any pair of them.** Every conversion that is possible at all is a named
function that takes whatever extra information it needs, and the conversions
that are *not* possible do not exist:

```
Instant   ──✗──►  Timestamp        no epoch, and no relationship to one (M-3)
Timestamp ──✗──►  Instant          the same refusal, the other way (M-3)
Timestamp ──✓──►  CivilDateTime    given a zone, or as UTC
CivilDateTime ──►  Timestamp       given a zone, AND an answer for §6's edge cases
```

*(Cycle 0.2.1, TM-221: the second line is new. M-3 refuses both directions,
and the diagram drew one.)*

---

## 2. `Instant` — the monotonic scale

```nitpick
#[derive(Eq, Clone, Debug, Copy)]
pub enum:InstantClock = { Monotonic; Boottime; };

#[derive(Eq, Clone, Debug, Copy)]
pub struct:Instant = { sealed int64:ns; sealed InstantClock:clock; };   // the origin is arbitrary
```

**Rule M-2.** An `Instant` is a reading of `CLOCK_MONOTONIC` or of
`CLOCK_BOOTTIME`, and records which (`HOST.md` H-6). Its origin is whatever the
kernel chose at boot, it is **not** an epoch, and it is not comparable across
processes, across a reboot, or across its two clocks. Both fields are sealed:
a consumer reads them and builds an `Instant` only through `instant_of`.
*(Amended at cycle 0.2.0, TM-215. The block read `pub struct:Instant = {
int64:ns; };`, and this rule "An `Instant` is a reading of `CLOCK_MONOTONIC`"
— no clock, which made TM-010.1's refusal unbuildable while `HOST.md` H-6
already gave the type a clock field. The tag is an enum and not H-6's `uint8`.)*

**Rule M-3 (TM-010) — an `Instant` cannot be converted to a `Timestamp`, in
either direction, ever.** This is the load-bearing refusal of the whole model, and the
compiler's own runtime makes the argument for us, in the floor's source:

> *Wall clocks are excluded from the deadline path: NTP steps them, and a
> deadline that moves with the wall silently voids D-056's containment.*
> — `runtime/npkrt.ll`, the `npk_mono_now` block

*(Cycle 0.2.0: read at compiler `5fbaf4a`, the block is headed "the monotonic
clock (D-176, 1.1.3)" and sits above `npk_chain_reset`, not beside
`npk_mono_now`'s definition; the words are as quoted, and unchanged since
`c970483`. `src/span/span.npk`'s header quotes them from there.)*

A library that offers the conversion offers a caller the ability to write a
timeout against a clock that a network time daemon can move backwards by an
hour. Here that program does not compile.

*(Cycle 0.2.1, TM-221: and it does not compile at the type, in both directions
— an `Instant` where a `Timestamp` is taken, and the reverse, are
`NITPICK-TYPE-007` — nor through the language's unchecked cast, `=>!`, either
way, `NITPICK-TYPE-032`. What converts is `wild` storage reinterpreted through
a pointer cast, the opt-out `CALENDAR.md` C-8c states for every checked
property.)*

*(Cycle 0.2.4b, TM-243 — the cycle audit's C2. "Here that program does not
compile" is true of every CONVERSION and not of a CONSTRUCTION. The library
offers no conversion function (`probe20b`), the types convert neither
implicitly (`probe20c`, `probe20d`) nor through `=>!` (`probe20e`, `probe20f`),
and neither can be written as a literal or edited (`probe20`, `probe21`,
`probe21b`). But `instant_of` takes any `int64`, so a consumer that writes no
`wild` and no `=>!` multiplies out a `Timestamp`'s two fields, hands them to
`instant_of` with `InstantClock.Monotonic`, and divides the `Instant`'s `ns`
back into `timestamp_of` — measured at `5fbaf4a`, exit 0 on both legs, and
pinned by `probe20g`. That is a construction that names, in writing, the clock
it claims to have read (TM-216), and it is what M-3 does not refuse: the
guarantee is that a timeout cannot be written against the realtime clock BY
ACCIDENT. Whether `instant_of`'s name should say it takes a raw reading is
`../OPEN_QUESTIONS.md` Q-7, the author's, before 1.0; this note is true under
either answer.)* *(Answered A on 2026-10-02: `instant_of` keeps its name,
TM-248.)*

**Rule M-4 — the only thing you can do with two `Instant`s is subtract them**,
and the result is a `Duration` — or compare them; and both refuse a pair from
two clocks:

```nitpick
pub func:instant_of    = Instant(int64:ns, InstantClock:clock) never fails;
pub func:instant_since = Duration(Instant:later, Instant:earlier);   // ETimeValue: two clocks; past Duration*
pub func:instant_add   = Instant(Instant:t, Duration:d) never fails;  // keeps t's clock
pub func:instant_cmp   = Ordering(Instant:a, Instant:b);              // ETimeValue: two clocks
```

*(Amended at cycle 0.2.0, TM-216. The block read `instant_since … // never
fails*`, which it cannot be and also refuse two clocks (TM-010.1), had no
constructor, and said nothing of `instant_cmp` and two clocks, where the same
argument applies. The refusal's detail is `ValueFault.ClockMismatch`; how a
refusal hands it back is still `../OPEN_QUESTIONS.md` O-X8.)*

\* `instant_since` cannot overflow in practice — the monotonic clock's origin
is the boot, and `int64` nanoseconds is 292 years of uptime — but D-210 traps
if it somehow did, which is the correct outcome for a machine that has been up
since the Cretaceous.

*(Cycle 0.2.4b, TM-242 — the cycle audit's C6. The footnote is true of two
readings of a clock and of nothing else, and `instant_of` takes any `int64`:
the pair `int64`'s maximum and −1, both `Monotonic`, trapped `IntOverflow` in
`instant_since`, exit 93 on both legs — a pair a caller builds without the
opt-out. Since then `instant_since` computes the difference in `int128`, as
M-20 asks, and refuses it past `Duration`'s range with `ETimeValue`,
`ValueFault.Overflow` — a second refusal beside two clocks — so it answers or
refuses every pair and traps on none. `instant_add` is `never fails` and keeps
the trap, the deadline arithmetic's: `SAFETY.md` S-12 names it among its
exceptions. The block's
comment on `instant_since` read `// ETimeValue: two clocks*` until then.)*

**Rule M-5.** `Instant` is what a timeout, an elapsed measurement, a rate limit
and a benchmark use. `ntime` provides it so that those uses have a type; the
prelude's `Duration` is what they produce.

---

## 3. `Timestamp` — the absolute scale

```nitpick
#[derive(Eq, Ord, Clone, Debug, Copy)]
pub struct:Timestamp = { sealed int64:secs; sealed uint32:nanos; };   // Unix epoch, UTC
```

- `secs` — SI seconds since `1970-01-01T00:00:00Z`, **ignoring leap seconds**
  (§5).
- `nanos` — `0 … 999_999_999`, always non-negative, so that a `Timestamp`
  before the epoch has a negative `secs` and a positive `nanos` and there is
  exactly one representation of every instant.

*(Amended at cycle 0.2.1, TM-219. The block read `pub struct:Timestamp = {
int64:secs; uint32:nanos; };` — the same fields in the same order. Both are
sealed now, so a consumer reads them and builds a `Timestamp` only through
`timestamp_of` (TM-220), and the derives are written out: `Ord` is the
comparison M-6 names, and `Copy` lets a `Vec` hold one.)*

**Rule M-6 (TM-011) — the field order is semantic.** `#[derive(Ord)]` compares in
declaration order (TRAITS_REFERENCE §2.5), so seconds-then-nanoseconds is
exactly the comparison wanted. Reordering the fields silently changes what `<`
means, which is why `SAFETY.md` S-14 makes it a rule rather than a comment.
*(Cycle 0.2.1, TM-219: asserted on the type itself by
`tests/unit/timestamp_order.npk` — the seconds dominating, and a negative
second with a positive remainder between its neighbours.)*

**Rule M-7 — the normalisation invariant.** `nanos < 1_000_000_000` always. It
is established by every constructor and re-established by every arithmetic
operation, and it is the first thing the property tests check, because a
denormalised `Timestamp` compares wrongly and prints wrongly and does so
without ever failing. *(Cycle 0.2.1, TM-220: the one constructor,
`timestamp_of`, establishes it by refusing a `nanos` outside one second rather
than carrying it, and the seal holds it, refusing a consumer's literal and
write (TM-219, TM-221). No arithmetic operation exists yet; 0.2.3's
`timestamp_add` is the first that must re-establish it.)* *(Cycle 0.2.3,
TM-234 and TM-235: it does — one borrow or one carry, the answer built by
`timestamp_of` — and `tests/unit/timestamp_add_edges.npk` holds a hundred
thousand seeded additions to it.)*

**Rule M-8 (TM-014) — the supported range** is the civil range of `CALENDAR.md` §2,
expressed in seconds:

| Bound | Value | Civil |
|---|---|---|
| minimum | `−377705116800` | `−9999-01-01T00:00:00Z` |
| maximum | `253402300799` | `+9999-12-31T23:59:59Z` |

Both fit `int64` with seven orders of magnitude to spare, so the range
is a *policy*, not a representation limit — and it is checked at every
constructor rather than left to the trap. *(Cycle 0.2.1, TM-220:
`timestamp_of` checks it, `ETimeValue` with `ValueFault.YearRange`.)*

*(Amended at cycle 0.1.1, TM-161. The minimum read `−377705203200`, which is
midnight on −10000-12-31 — `CALENDAR.md` §2's first day was one day early and
this bound was derived from it. And the sentence under the table said
"twenty-seven orders of magnitude": `int64` holds 9.2 × 10¹⁸ and the larger
bound is 3.8 × 10¹¹, a ratio of 2.4 × 10⁷ — seven.)*

---

## 4. The civil types

Detailed in [`CALENDAR.md`](CALENDAR.md); named here because the model needs
them:

```nitpick
pub struct:CivilDate     = { sealed int32:year; sealed uint8:month; sealed uint8:day; };
pub struct:CivilTime     = { sealed uint8:hour; sealed uint8:minute; sealed uint8:second; sealed uint32:nanos; };
pub struct:CivilDateTime = { CivilDate:date; CivilTime:time; };
```

*(Amended at cycle 0.3.3 — the documents audit's TA-5 — to what cycle 0.1.0c
made the two validated types, TM-157 and `CALENDAR.md` C-8c, whose block this
one names: every field `sealed`. Until then it read `{ int32:year;
uint8:month; uint8:day; }` and `{ uint8:hour; uint8:minute; uint8:second;
uint32:nanos; }` — the same fields, in the same order.)*

**Rule M-9 — a `CivilDateTime` is not a point in time.** `2026-03-29T01:30:00`
does not exist in `Europe/London`, and `2026-10-25T01:30:00` happens twice
there. It becomes an instant only through a zone, and only with an answer
for §6's cases.

**Rule M-10 — a `CivilDateTime` may be compared and ordered**, and that
ordering is *lexicographic on the fields*, which is the ordering people expect
of a wall reading. It is **not** an ordering of instants, and the documentation
says so where it could mislead: across a spring transition, two readings more
than an hour apart can be one second apart, `00:59:59` and `02:00:00` in London.

---

## 5. Leap seconds — the position, stated

**Rule M-11 — `ntime` uses UTC without leap seconds: every day is exactly
86 400 seconds, and `Timestamp ↔ civil` is a pure bijection** (TM-006).

This is the POSIX `time_t` model. It is chosen because:

- **It is what the machine provides.** `CLOCK_REALTIME` is stepped or smeared
  by NTP; there is no interface through which this library could obtain true
  TAI, so a leap-second table would describe a scale the clock is not on.
- **A leap-second table expires.** Leap seconds are announced about six months
  ahead. A compiled-in table would be a second dataset with a shorter shelf
  life than the tzdb, and a program built today would compute a *wrong* answer
  for a leap second announced tomorrow — worse than the one-second
  approximation it replaces.
- **The alternative breaks the bijection.** With a leap table,
  `Timestamp → civil` stops being a pure function of the timestamp and becomes
  a function of the table's version, which would take the whole library out of
  `SAFETY.md` §3's purity rule.

*(Cycle 0.2.2, TM-222 and TM-224: the bijection is code, and it is the gate.
`timestamp_to_utc` and `civil_to_utc` are `src/span/`'s, and on every full run
both sides of every day boundary in the range, and every second of 512 days a
seeded generator chooses, go each way and back — each direction handed a
walk's value, never the other's answer.)*

**Rule M-12 — the consequence, stated rather than hidden.** A `Duration`
computed between two `Timestamp`s that straddle a leap second is short by one
second against true elapsed SI time. As of this writing 27 leap seconds have
been inserted since 1972, all positive, so the maximum error over the whole era
is 27 seconds. What needs the time that passed uses `Instant`, which no leap
second touches — **which is itself an argument for M-3's split**. It is not exact
either: while NTP runs, the kernel makes both its clocks go a little faster or slower to
keep the right rate, and that is the machine's and not this library's.

**Rule M-13 (TM-029) — `:60` is accepted on input and folded, never emitted.** RFC 3339
permits a `second` value of 60. `ntime` parses it, maps it to the same instant
as `:59` of that minute, as Linux's own clock repeats it, and sets `folded_leap` on the
returned `Parsed` record so a caller who cares can tell. It never *emits* `:60`.
It is read at any minute of any day: the library holds no list of leap seconds, so it
cannot say which minutes had one.

This is one of the two places in the library where the time read is not the one the
text's digits say, beside C-9's `24:00:00` *(it said "the one place where parsing is not
injective" until cycle 0.4.2; F-20 says what that left out)*, and it is
named here and re-stated in `FORMAT_MODEL.md` §6 so that the round-trip gate
(`TESTING.md` §4) can carry it as a documented exception rather than a
mysterious failure.

---

## 6. Zoned time, and the two edge cases

Detailed in [`ZONE_MODEL.md`](ZONE_MODEL.md). The model-level facts:

```nitpick
pub struct:ZonedDateTime = {
    sealed Timestamp:timestamp;      // the answer, and the source of truth
    sealed CivilDateTime:civil;      // the wall reading, cached
    sealed int32:offset_secs;        // civil - UTC, in seconds
    sealed ZoneId:zone;
};
```

**Rule M-14 — the instant is the source of truth** and the civil fields are a
cache of what that instant looks like in that zone. Every operation that could
make them disagree recomputes them. A `ZonedDateTime` whose civil fields do not
match its instant under its zone is an invariant violation, and the property
tests check it after every operation. *(Since cycle 0.6 no other module can write a field, and
`zone_at` is the one function that builds one. The first field was called `instant` here until
then: TM-294.)*

**Rule M-15 (TM-020) — converting `CivilDateTime` → instant has three outcomes**, and
the API makes the caller choose which it wants rather than picking:

| Outcome | When | `zoned_strict` | `zoned_earlier` / `zoned_later` | `zoned_compatible` |
|---|---|---|---|---|
| unique | the ordinary case | the instant | the instant | the instant |
| **ambiguous** | a fall-back transition: the wall reading happens twice | `ETimeZone` / `Ambiguous` | the chosen one | the **earlier** |
| **nonexistent** | a spring-forward gap: the wall reading never happens | `ETimeZone` / `Nonexistent` | the reading moved back by the gap, or forward by it | shifted **forward** by the gap |

`zoned_compatible` is named for the behaviour ICU and Temporal call
"compatible", which is what most software wants and what nobody should get by
accident. **There is no default**: a caller writes one of the four names.

*(Cycle 0.6, TM-295.)* A reading whose one moment is outside the calendar fails `ETimeValue` in all
four. In a gap `zoned_earlier` and `zoned_later` read the clock as the one after the gap and the one
before it, which is the reading moved back and forward by the gap's width; the table said "the
instant either side of the gap" until then.

---

## 7. Spans

Detailed in [`SPAN_MODEL.md`](SPAN_MODEL.md). Two types, and the distinction is
as load-bearing as M-1's:

- **`Duration`** — **the prelude's** `{ int64:ns }` (TM-004). An exact count of
  nanoseconds. Adding it to a `Timestamp` is exact arithmetic.
- **`Period`** — `{ int32:years; int32:months; int32:days; int64:ns }`. A
  calendar span. "One month" is not a number of nanoseconds, and what it means
  depends entirely on where you start.

**Rule M-16 (TM-012) — a `Period` cannot be added to a `Timestamp` or an
`Instant`.**
Only to a `CivilDate`, a `CivilDateTime` or a `ZonedDateTime`, because only
those know where they are on the calendar. This refusal is the type-system
answer to "add one month to an epoch second", which has no meaning and which
every library that allows it answers differently.

**Rule M-17 — `ntime` declares no `Duration` of its own** and never will. The
prelude's is the ecosystem's one span type: the deadline substrate takes it,
every I/O call takes it, and a second one would immediately become the type
everybody converts to and from. Where the prelude's range is insufficient —
§8 — the answer is a different *operation*, not a different span type.

---

## 8. The `Duration` range, and where it bites

**`Duration` is `int64` nanoseconds: ±292.277 years** (the prelude's own
comment says so). The library's civil range is ±9999 years. **These do not
match, and the mismatch is real** — and it is not a defect to be fixed by
widening `Duration`, which would change the deadline substrate's
representation for every consumer in the ecosystem to serve a case that wants
`Period` instead. Recorded as O-N3 so that the "fix" is refused once rather
than proposed repeatedly.

| Span | Nanoseconds | Fits `int64`? |
|---|---|---|
| the full civil range (7 304 484 days <!-- [[sweep: domain_every_day_number=7304484]] --> — 7 304 485 until cycle 0.1.1, TM-161) | 6.31 × 10²⁰ | **no** |
| ±292 years | 9.22 × 10¹⁸ | yes, exactly |

**Rule M-18 — `timestamp_since(a, b) -> Result<Duration>` fails
`ETimeValue`/`Overflow` when the difference exceeds `Duration`'s range.** It
does not trap, it does not saturate, and it does not silently lose precision.
A caller differencing two timestamps 500 years apart is asking a question
`Duration` cannot answer, and the honest response is to say so.
*(Cycle 0.2.3, TM-236: written as stated — `timestamp_since(later,
earlier)`, computed in `int128` (M-20) and refused past `Duration`'s two
ends, which `src/core/limits.npk` names `NTIME_DURATION_NS_MAX` and
`NTIME_DURATION_NS_MIN`; `tests/unit/timestamp_since_edges.npk` takes each
end exactly, from both sides.)*

**Rule M-19 — the calendar-scale answer is `Period`, not a wider `Duration`.**
`timestamp_until(a, b, unit)` yields the difference in whole days, months or
years, which is what a caller asking about a 500-year span actually wanted.
*(Cycle 0.2.3, TM-237: moved to cycle 0.7.3, beside `date_until`. A whole
month between two readings is `Period` addition's clamped month step
(`SPAN_MODEL.md` N-8, N-9, N-15), and `Period` is cycle 0.7.0's. Written at cycle 0.7,
TM-300.)*

**Rule M-20 — internal arithmetic that could exceed `int64` nanoseconds
computes in `int128` and narrows once**, with `=>!` at a point where the value
is proven to fit (the D-210.3 idiom). Every such site is listed in
`SPAN_MODEL.md` §5 and carries a `prove` obligation
(`VERIFICATION.md` §4), because this is the single most likely place for this
library to be quietly wrong.

---

## 9. The conversion lattice, complete

Every conversion the library offers, and every one it refuses. This table is
normative: a conversion not on it does not exist. *(Cycle 0.8.4: a number read off a date, as its weekday or
its week, is no conversion, and is `CALENDAR.md`'s to list; the way back, from numbers to a date, is
here.)*

| From | To | How | Fails? |
|---|---|---|---|
| `Instant` | `Instant` | `+ Duration` | traps on overflow only |
| `Instant`, `Instant` | `Duration` | `instant_since` | `ETimeValue` for two clocks, or past `Duration`'s range (M-4) |
| `int64` ns + `InstantClock` | `Instant` | `instant_of` | no |
| `Instant` | `Timestamp` | **refused** (M-3) | — |
| `Timestamp` | `Instant` | **refused** (M-3) | — |
| `int64` secs + `int64` nanos | `Timestamp` | `timestamp_of` | `ETimeValue` outside range, or `nanos` outside one second |
| `Timestamp` | `Timestamp` | `+ Duration` | `ETimeValue` outside range |
| `Timestamp`, `Timestamp` | `Duration` | `timestamp_since` | `ETimeValue` past ±292 y (M-18) |
| `Timestamp`, `Timestamp` | `Period` | `timestamp_until`, by their readings in UTC | no |
| `CivilDateTime`, `CivilDateTime` | `Period` | `civil_until` | no |
| `ZonedDateTime`, `ZonedDateTime` | `Period` | `zoned_until`, by the clocks of the first's zone | `ETimeValue` where that zone has no reading for the second's moment |
| `Parsed` | `Timestamp` | `parsed_timestamp` | `ETimeValue` for a text with no date, no time or no offset, or outside the range |
| `Duration` | `Period` | `period_from_duration`: its nanoseconds, and no day of them | no |
| `int32` years, months or days | `Period` | `period_years`, `period_months`, `period_days` | no |
| `int64` minutes, hours, days or weeks | `Duration` | `duration_mins`, `duration_hours`, `duration_days` (of 86 400 s), `duration_weeks` | traps on overflow |
| a name | `ZoneId` | `zone_by_name` | `ETimeZone` for a name the release has not |
| `int64` seconds ahead of UTC | `ZoneId` | `zone_fixed` | `ETimeValue` past 18 hours |
| `Timestamp` | `CivilDateTime` | `timestamp_to_utc` | no (in range by construction) |
| `Timestamp` + `ZoneId` | `ZonedDateTime` | `zone_at` | `ETimeValue` where the reading is outside the range *(it said `ETimeZone` until cycle 0.6; an unknown zone is `zone_by_name`'s to refuse)* |
| `CivilDateTime` | `Timestamp` | `civil_to_utc` | `ETimeValue` |
| `CivilDateTime` + `ZoneId` | `ZonedDateTime` | the four of M-15 | `ETimeValue`, `ETimeZone` |
| `CivilDateTime` | `Instant` | **refused** | — |
| `ZonedDateTime` | `Timestamp` | field read | no |
| `ZonedDateTime` | `CivilDateTime` | field read | no |
| `CivilDate` | `int64` days | `date_to_days` | no |
| `int64` days | `CivilDate` | `days_to_date` | `ETimeValue` outside range |
| `Period` + `Instant`/`Timestamp` | — | **refused** (M-16) | — |
| `CivilDate` + `Period` | `CivilDate` | `date_add` | `ETimeValue` where a step leaves the range, or the span has a time in it |
| `CivilDateTime` + `Period` | `CivilDateTime` | `civil_add` | `ETimeValue` where a step leaves the range |
| `CivilDateTime` + `ZoneId` + `ZoneChoice` | `ZonedDateTime` | `zoned_by`, the one of the four its argument names | as the one it names |
| `int64` year + `int64` day of it | `CivilDate` | `ordinal_to_date` | `ETimeValue` |
| `int64` week-year + `int64` week + `int64` weekday | `CivilDate` | `iso_week_to_date` | `ETimeValue` |
| `int64` year, month, day | `CivilDate` | `civil_date` | `ETimeValue` |
| `int64` hour, minute, second, nanosecond | `CivilTime` | `civil_time` | `ETimeValue` |
| `ZonedDateTime` + `Period` | `ZonedDateTime` | `zoned_add` | `ETimeValue` as above; `ETimeZone` where the choice is `Strict` and the days lead to another date, where the reading happened twice or never |
| `CivilDate`, `CivilDate` | `Period` | `date_until`, `period_between` | no |

*(Cycle 0.7, TM-299 and TM-300: the rows of `date_add`, `civil_add`, `zoned_add` and `date_until` are new. Cycle 0.7.4, TM-307 to TM-309: so are
`civil_until`'s, `zoned_until`'s, `parsed_timestamp`'s and `period_from_duration`'s.)*

*(Cycle 0.2.3, TM-234, TM-236 and TM-237: `timestamp_add`'s and
`timestamp_since`'s rows are code, as they are written — `timestamp_add`'s
refusal is `timestamp_of`'s, relayed — and `timestamp_until`'s row is cycle
0.7.3's.)*

*(Cycle 0.2.4b, TM-241 and TM-242: `timestamp_add` refuses a `secs` outside the
range before it adds as well — the same `ETimeValue`, so its row is unchanged —
and `instant_since` refuses a pair whose difference passes `Duration`'s range,
which its row did not say; it read "`ETimeValue` for two clocks (M-4)".)*

*(Amended at cycle 0.2.1, TM-220 and TM-221: the `timestamp_of` row is new;
`Timestamp` → `Instant` is written out, M-3 refusing both directions where the
table named one; and `instant_of`'s row, missing since cycle 0.2.0 added the
function — found at 0.2.1's planning.)*

*(Amended at cycle 0.2.0, TM-216: `instant_since`'s row read "no" — M-4's
"never fails", which TM-010.1's refusal of two clocks makes false.)*

*(Cycle 0.2.2, TM-222: the two conversion rows are code, as they are written.
`timestamp_to_utc` never fails — a `Timestamp` is in the range and normalised by
construction, so the refusals of `days_to_date` and `civil_time` it is built
on cannot meet one, and each ends in `#unreachable()` (`SAFETY.md` S-15c).
`civil_to_utc` fails `ETimeValue`, `timestamp_of`'s refusal relayed — and only
for a reading forged through `CALENDAR.md` C-8c's opt-out, since one from the
constructors always converts.)*

---

## 10. Open items

*(None. Every item this document raised is settled in `../DECISIONS.md`.)*
