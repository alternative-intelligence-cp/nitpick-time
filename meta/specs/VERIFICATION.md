# Verification obligations

The compiler's cycle 1.5 makes `prove`, `requires`/`ensures`, `limit<Rules>`
and Z3 real. Its orchestration rules say that **every branch records its own
verification obligations and the orchestrator merges them** (R9), because
obligations discovered in a branch and never collected are the cheapest way to
lose the campaign.

This document is `ntime`'s list. It is written **before** the code, kept
current as the code lands, and is what `ntime` hands to the compiler's
obligation manifest when the verified build reaches libraries.

`ntime` is a good candidate for this: it is almost entirely integer arithmetic
over a stated range, which is the shape Z3 is best at.

---

## 1. Where this stands

| Compiler subcycle | What it gives us | Our state |
|---|---|---|
| 1.5.0 (done) | the SMT writer, z3 under a pinned profile, the obligation manifest, `llvm.assume` elision | §3's division and bounds obligations are already decidable |
| 1.5.1 | `limit<R>` names resolve, `Rules` bodies type, contracts type | §5's `limit` types become writable |
| 1.5.2 | `limit<Rules>` live | §5 lands |
| 1.5.3 | contracts live | §4's `ensures` clauses land |
| 1.5.4 | `prove` / `assert_static` | §6's inline proofs land |

*(Cycle 0.8.3: every construct in the table is live in the compiler since `c3bdae2`, and what this
library writes live is P-1b's to say. The list this document asks for, entry by entry with what
stands in for each, is [`../OBLIGATIONS.md`](../OBLIGATIONS.md).)*

> **SUPERSEDED by rule P-1b below (TM-197, cycle 0.1.3c)** — its safety
> argument, that every construct it names refuses, is false at every pin since
> `c3bdae2`. Kept as written, with its dated status note: how the premise
> failed is part of the record.

**Rule P-1.** Until a construct is live, its obligation is stated **as a
comment beside the code in the exact syntax it will take**, and is enforced by
a property test. The switch is then deleting a comment marker rather than
inventing the clause. The compiler's rungs refuse the constructs by name today,
so a premature `ensures` is a build failure, not a silent no-op.

> **Status at compiler `c3bdae2` (cycle 0.1.0b): P-1's premise is false and its
> replacement is `../OPEN_QUESTIONS.md` Q-6.** Every construct this rule names is
> live and none refuses. Measured: a live `requires`, `ensures`, `invariant` or
> `limit<R>` adds one trap identity to every consuming program's `failsafe`
> (`RequiresViolated`, `EnsuresViolated`, `InvariantViolated`, `LimitViolated`);
> `prove` and `assert_static` add none, and a plain build lowers `prove` to
> nothing. Until Q-6 is answered, no comment-form obligation in `src/` becomes a
> live clause, and **no comment-form obligation is evidence of anything** — it is
> checked by nothing, at any pin.

**Rule P-1b (TM-197, cycle 0.1.3c) — A′: an obligation is a comment unless a
numbered decision accepts the arm its live clause costs every consumer.** The
author's answer to `../OPEN_QUESTIONS.md` Q-6, 2026-09-25: *"the
recommendation on q-6 seems fine to me."* A `requires`, `ensures`,
`invariant` or `limit` is written LIVE only where a numbered decision says the
check earns the one `failsafe` identity it adds to every consuming program —
today that is TM-156's `ListLen` on the containers' lengths alone, which costs
every consumer of `core` `LimitViolated`. Every other obligation stays a
comment in the syntax it would take — `result` and `old(…)` as a live clause
takes them, the widening an operand's type needs, `raw` before a call (TM-244)
— is **evidence of nothing**, and is stood in for by a property
test — the sweeps of cycle 0.1, which check every day of the range, stand in
for `cal`'s. And:

- **`prove` stays a comment until the harness runs the verified build** (cycle
  0.8 — *which did not, since the compiler's `npkg verify` does not reach a library yet: it is the roadmap's
  1.4*), because a plain build lowers it to nothing (`../OPEN_QUESTIONS.md`
  Q-6's table, measured at `c3bdae2`).
- **`decreases` and `unbounded` are the language's and always live** (D-304,
  P-9's note); `assert_static` is live wherever it helps, at no arm cost.
- **A check that guards something may be CODE on an arm every consumer already
  owes** — `weekday_index`'s `#unreachable()` belt (`SAFETY.md` S-15c) — which
  is not a contract and needs no decision.
- **Never a `requires` on an argument a caller supplies**: `SAFETY.md` S-12
  answers caller input with a `Result`, not a trap. **Nor on an accessor whose
  body already stops**: `vec_at`'s slice traps `OutOfBounds` (94) on an index
  out of range, and a live `requires` there would stop it first, as
  `RequiresViolated` (116), and add that arm to every consumer — measured at
  compiler `c970483`, cycle 0.1.3c's planning.

The switch for any row is mechanical — uncomment the clause, and record the
decision that accepts its arm — which is what P-1 promised and still delivers;
and a clause that calls a function needs that function `never fails` and
`pure` (the compiler's `NITPICK-TYPE-060`), which the same decision gives it.

*(Amended at cycle 0.2.4b, TM-244 — the cycle audit's C5. The comments wrote
`answer` and `outgoing` for `result` and `old` — TM-130's words for LOCALS —
and the claim above was false of most rows: made live one at a time, in a
scratch copy at compiler `5fbaf4a`, thirteen of `src/`'s forty contract
comments compiled, `answer` being `NITPICK-RESOLVE-002` where `result` is the
keyword an `ensures` takes; read as `result`, twenty-nine, the rest wanting a
widening, a `raw`, a function that exists, or a body for a `prove` to stand
in. Rewritten in the syntax a clause takes, all forty-three compile as live
clauses but the four that call a function, whose callee needs `pure` as well —
`days_to_date`'s, `ordinal_to_date`'s and `iso_week_to_date`'s two —
`meta/roadmap/done/0.2/0.2.4b.md` §1.)*
`nitpick-regex` records the same answer as its rule P-1b (its RX-164).

---

## 2. What the language discharges for free

- **Every index into a type that carries a length — a slice, a fixed array, a
  `simd` lane — is bounds-checked and traps** (D-070). The question is only
  whether a *reachable* index is out of bounds — §3. **An index through a bare
  pointer is not checked at all**, and `Vec<T>.items` is one *(and `Bytes`' body was until cycle
  0.4.0b, TM-266)*: that residue is not discharged for free — it is
  `SAFETY.md` S-17b's obligation, carried by S-17c's accessor pair, and §3's
  `Vec<T>` row is its proof obligation. *(Amended at cycle 0.1.5's second
  half, the cycle audit's C4. This bullet read "Every index is bounds-checked
  and traps (D-070)", while D-070's own title is "bounds live in the array
  type, not the pointer type", the compiler's emitter at `c970483` guards a
  slice's, an array's and a `simd` lane's index and says of its pointer branch
  that pointers "carry nothing to check", and
  `tests/probe/probe13d_vec_bare_pointer_unchecked.npk` reads a planted
  sentinel past the end at that pin. `SAFETY.md` §1's row was narrowed to the
  same scope at cycle 0.0.4, TM-108; this one was missed.)*
- **Every plain integer `+ - *` traps on overflow** (D-210). Calendar
  arithmetic cannot silently produce a wrong year.
- **Division by zero and `MIN / −1` trap** (D-007), and `CALENDAR.md` C-11
  makes every divisor in `src/cal/` a positive integer literal — nonzero, and
  not −1 — so both are discharged by inspection, and `check_literal_divisors`
  holds the tree to it. *(Until cycle 0.1.1, TM-163: "every divisor in the
  calendar algorithms a nonzero literal", which discharges the zero and not,
  on its own, the −1.)*
- **`Result<T>` everywhere** with no unchecked unwrap outside a `never fails`
  callee (D-163).
- **Owning values are move-only** and borrows cannot escape, so no table is
  aliased.

The obligations below are the residue: where a trap is a crash we would rather
prove cannot happen, and where the property is `ntime`'s own rather than the
language's.

---

## 3. Bounds

**Rule P-2 — the zone tables are the largest class**, and every access to the two where a zone
has a slice goes through one accessor pair (`SAFETY.md` S-17), which `check_table_invariants`
holds since cycle 0.8.4. The other four, `ZONES`, `POSIX_RULES` and the two pools, are `fixed`
arrays indexed where they are read, under the language's own bound. As the plan had it:

```nitpick
func:zone_trans_at = ZoneTransition(ZoneEntry:z, int64:i)
    requires (i < z.trans_count)
    ensures  (result_index >= 0i64 && result_index < TRANSITIONS_COUNT)
    never fails { … };
```

*(Written at cycle 0.6 as code, not as a contract: each of the two stops with `#unreachable()` for
a row that is not the zone's own, and a `prove` comment says what that leaves. `requires` would
add an arm to every consumer, P-1b, and there is no `result_index` to speak of.)* Discharging it makes **every transition access in the library** safe by
construction and elides the runtime check — the D-218.9 payoff, on the inner
loop of the binary search.

| Site | Obligation | How discharged |
|---|---|---|
| `zone_trans_at` | slice index in range | contract, Z3 |
| `zone_type_at` | type index in range | contract, Z3 |
| name-pool and abbreviation-pool read | `offset + len <= POOL_LEN`, and an abbreviation ends before its pool does | the tables' own invariants, `check_table_invariants`; the language's bound behind it |
| `Vec<T>` `at`/`set` | **`0 <= i && i < count`** — both ends, and the negative half is not redundant: an index derived from a narrower signed field can be negative (F4) | contract, Z3 |
| transition binary search | `lo <= hi` maintained; terminates | invariant + variant, Z3 |
| zone-name binary search | the same | invariant + variant, Z3 |
| format writer | a fixed-width number fits its width | `put_digits`' `requires`, a comment; the sink grows as it is written, so no capacity is owed |
| parser cursor | `at <= src.len` at every step | invariant, Z3 |

---

## 4. Range — the class this library is really about

**Rule P-3.** Every constructor and every arithmetic entry point that checks a
range carries that range as a contract, so that `SAFETY.md` S-12's "checked
before the trap" is proven rather than reviewed:

```nitpick
pub func:civil_date = CivilDate(int32:year, uint8:month, uint8:day)
    ensures (result.year >= YEAR_MIN && result.year <= YEAR_MAX)
    ensures (result.month >= 1u8 && result.month <= 12u8)
    ensures (result.day >= 1u8 && result.day <= days_in_month(result.year, result.month))
{ … };

pub func:timestamp_add = Timestamp(Timestamp:t, Duration:d)
    ensures  (result.secs >= NTIME_SECS_MIN && result.secs <= NTIME_SECS_MAX)
    ensures  ((result.nanos => int64) < NTIME_NANOS_PER_SEC)
{ … };
```

*(Restated at cycle 0.2.3, TM-235, when `timestamp_add` was written. Its
sample read `requires (t.nanos < 1000000000u32)`, `ensures (result.secs >=
SECS_MIN && result.secs <= SECS_MAX)` and `ensures (result.nanos <
1000000000u32)`: `src/core/limits.npk` spells the bounds `NTIME_SECS_MIN` and
`NTIME_SECS_MAX` (`BUILD.md` B-15), `result` is reserved and this library
writes `answer` (TM-130), and the `requires` goes — P-1b puts none on an
argument a caller supplies, and the function answers whatever it is handed.
Both `ensures` are comments at the function, by P-1b. `civil_date`'s sample
above keeps cycle 0.0's notation; its contract as written is the comments
beside it in `src/cal/cal.npk`.)*

*(Amended at cycle 0.2.4b, TM-244 — the cycle audit's C5 and D2. The rule
read "Every constructor and every arithmetic entry point carries its range as
a contract", and three of `span`'s thirteen functions did. Of the ten without
one, eight check no range and carry none: `instant_of`, whose reading ranges
over its type; `instant_add` and the four `Duration` constructors, `never
fails`, each trap its range check (`SAFETY.md` S-12's named exceptions);
`timestamp_to_utc`, whose two refusals are S-15c's stops; and `instant_cmp`, a
comparison. Two check one, and carry it now: `civil_to_utc` its two `ensures`,
as `timestamp_add`'s, and `instant_since` P-5's `prove`. And the
`timestamp_add` sample above wrote `answer`, TM-130's word for a local, where
a live `ensures` takes `result` — restored. The 0.2.3 note's *"the function
answers whatever it is handed"* was not true of a forged `secs` near
`int64`'s ends until `timestamp_add` checked its operand, TM-241 — the cycle
audit's C1.)*

*(Cycle 0.8.3: a contract is written where an answer carries a number whose range is the point of
the call. Most of what cycles 0.4 to 0.7 added answers with a date, a time or a timestamp, alone or in a record, and
no module but the type's own can write one of their fields, which their seals hold. So the range
is the constructor's above, and no clause repeats it. A `Period`'s numbers have no range but their type's. Two public functions
answer with a number of their own: `zone_offset_at`, which carries its range as a comment, and
`time_unit_nanos`, which answers one of seven constants.)*

**Rule P-4 — the normalisation invariant is the one to prove first.**
`nanos < 1_000_000_000` on every `Timestamp` that exists. It is a precondition
of comparison being correct, of formatting being correct, and of every
arithmetic result being canonical — one fact that a dozen other proofs lean on.
*(Cycle 0.2.1, TM-220: written as a comment at `timestamp_of`, the one
constructor, and stood in for by `tests/unit/timestamp_construct.npk` — every
boundary the constructor decides, from both sides — with `probe21` and
`probe21b`, which refuse a consumer's literal and write. Cycles 0.2.2 and 0.2.3
add the operations that yield a `Timestamp` to the stand-in.)* *(Cycle 0.2.2,
TM-225: and `civil_to_utc`, the first of them, by
`tests/unit/civil_to_utc_edges.npk` — both sides of every boundary the
conversion decides, the refusing side forged through `CALENDAR.md` C-8c's
opt-out, and M-7 asserted of every value it returns. 0.2.3's `timestamp_add`
is the other.)* *(Cycle 0.2.3, TM-235: and `timestamp_add`, the first
operation that must re-establish M-7 rather than refuse it, by
`tests/unit/timestamp_add_edges.npk` — a hundred thousand seeded additions
held to an `int128` count of nanoseconds, `Timestamp`s forged denormalised
and past the range answered with a `Timestamp` or refused, and both sides of
every boundary it decides. It sees a `timestamp_add` writing its own
`Timestamp` literal, behind a range check of its own or not, measured.)*
*(Cycle 0.2.4b, TM-241: and every forged `secs`, `int64`'s two ends among
them, which trapped `IntOverflow` in the add, the borrow or the carry until
`timestamp_add` checked its operand first — the cycle audit's C1. The note
above was true of the four forgeries the test made, and general in its
words.)*

**Rule P-5 — the `int128` sites** (`SPAN_MODEL.md` §5, N-20, N-20b) each carry
a `prove` that the narrowing `=>!` cannot lose, **beside** the runtime range
check S-15b makes mandatory — not instead of it:

```nitpick
// a sum of two nanosecond counts, as `tests/probe/probe02_int128.npk` has it
fixed int128:I64_MAX = 9223372036854775807i128;
fixed int128:I64_MIN = (0i128 - 9223372036854775807i128) - 1i128;

int128:total = (a => int128) + (b => int128);       // WIDENING: the checked cast
if (total > I64_MAX) { fail ETimeValue; }           // S-15b: the check is ours
if (total < I64_MIN) { fail ETimeValue; }           // with Overflow as S-3's detail
prove(total >= I64_MIN && total <= I64_MAX);
int64:ns = total =>! int64;                          // the ONE unchecked cast
```

Three things in that sample are corrections made at cycle 0.0.0 by
`tests/probe/probe02_int128.npk` and its three twins, and each was wrong in a
way that reads as fine:

- **The widenings are `=>`, not `=>!`.** The checked cast is legal in the
  widening direction, and spelling it leaves exactly **one** `=>!` in the
  function — the dangerous one. Writing all three the same way hides which is
  which, and this document is where a reader learns the idiom.
- **`int64`'s minimum cannot be spelled as a literal**, in any width. This
  sample previously wrote `-9223372036854775808i128`, which is refused
  `NITPICK-LEX-004`: *"this literal is outside the 64-bit literal envelope
  (D-148); a type's outermost values are constructed arithmetically, not
  spelled"* — and then `NITPICK-PARSE-002`, because the refused token leaves
  no expression. The **maximum** is fine, so a bound pair written by symmetry
  from a working upper bound is exactly what stops compiling. *(`LEX-004`
  alone since compiler `7e91730`: its DEF-164 keeps the refused literal a
  token, so the parser says nothing more — cycle 0.3.2a, TM-259.)*
  `tests/probe/probe02d_wide_literal_refused.npk` pins it.
- **`uint64`'s maximum is spelled `~0u64`** (the compiler's D-311, TM-149). The
  `0u64 - 1u64` that D-148 gave as the example is refused `NITPICK-TYPE-076` at
  compiler `c3bdae2` even as a `fixed` initialiser — D-310 folds a constant
  `+ - *` and refuses one whose value does not fit — and written in a function
  body it was always an `IntOverflow` trap (TM-134). A bit operation cannot
  overflow; a named constant keeps the spelling in one place.
- **The `prove` does not stand alone.** `=>!` does not check at run time and
  `=>` at a narrowing is refused at compile time (TM-105), so a `prove` that is
  a comment until the compiler's cycle 1.5 would be the *only* thing between a
  caller and a silently wrong answer. The runtime check goes in first; the
  `prove` records why it can never fire on a caller who kept the precondition.

This remains the single most valuable proof in the library: it is exactly the
place a silent wrong answer would live, and it is exactly the shape Z3
discharges without effort. What changed is that it is a proof about code that
checks, rather than a proof standing in for the check.

*(Cycle 0.2.3a, TM-229: the sites are `SPAN_MODEL.md` §5's marked rows, and
N-20 states no count. The `prove` and the range check are owed where a site
NARROWS — `timestamp_since` and, until cycle 0.7 wrote it with nothing wide (TM-299), the nanosecond step of a span's addition;
`bytes_put_int`'s loop measure, the third marked row, computes in `int128` and
compares, and narrows nothing.)* *(Cycle 0.2.3, TM-236: `timestamp_since`'s is
written, a comment before its one narrowing, beside its two checks.)* *(Cycle
0.2.4b, TM-242: and `instant_since`'s, the fourth marked row, which narrows
after its two checks — a comment there too, where the statement goes.)*

---

## 5. `limit<Rules>` — the component types

**Rule P-6.** *(As planned at cycle 0.0, and superseded by P-1b: a `limit` adds the arm
`LimitViolated` to every consumer, so none of these nine is written. The constructors check each
range and the fields are sealed.)* When 1.5.2 lands, the component types become `limit`ed and the
checks inject at initialisation, at every assignment, and at parameter entry:

```nitpick
Rules:Year      = { $ >= -9999i32; $ <= 9999i32; };
Rules:MonthNum  = { $ >= 1u8;  $ <= 12u8; };
Rules:DayNum    = { $ >= 1u8;  $ <= 31u8; };
Rules:Hour      = { $ <= 23u8; };
Rules:Minute    = { $ <= 59u8; };
Rules:Second    = { $ <= 59u8; };
Rules:Nanos     = { $ <= 999999999u32; };
Rules:OffsetSec = { $ >= -64800i32; $ <= 64800i32; };
Rules:DayNumber = { $ >= -4371587i64; $ <= 2932896i64; };
```

*(Amended at cycle 0.1.1, TM-161: `DayNumber`'s lower bound read
`-4371588i64`, the day number of −10000-12-31 — `CALENDAR.md` §2's first day,
one day early. As a `limit` it would have admitted one day `days_to_date`
refuses.)*

The payoff is that a `limit`ed parameter's precondition is discharged **at the
caller** where the caller's own knowledge proves it, and retained as a runtime
check only where it cannot be — and the manifest records which is which, per
site. For this library that is most of the checking it does.

**Rule P-7 — `DayNum` is deliberately weaker than the real rule.** The type
cannot express "≤ the number of days in *this* month", so it bounds at 31 and
`civil_date`'s contract (P-3) carries the exact rule. A `limit` that half-states
a rule is worse than useless if it lets a reader think it states all of it, so
the gap is written down here.

---

## 6. `prove` sites

| Site | Proof |
|---|---|
| after `days_to_date` | the result is in the supported range, and `date_to_days` of it returns the input — **written as comments at 0.1.1 (Q-6, TM-164)**: `prove(date_to_days(answer) == n)`, and the range half as an `ensures` comment, since the result is `civil_date`'s. *(Since cycle 0.2.4b, TM-244: `ensures raw date_to_days(result) == n` — a statement about the answer, which a `prove` cannot name; its callee needs `pure` when it arms.)* **Stood in for, over the whole range, by `tests/unit/sweep/every_day_number.npk` and `every_civil_date.npk` since cycle 0.1.2** (TM-166) — P-1's property test, and the row P-11 hands over |
| after `date_to_days` | the result is in `[DAY_MIN, DAY_MAX]` — **written as a comment at 0.1.1 (Q-6, TM-164)**: `ensures answer >= NTIME_DAY_MIN && answer <= NTIME_DAY_MAX` — `result` since cycle 0.2.4b (TM-244). **Stood in for, over the whole range, by `tests/unit/sweep/every_day_number.npk` and `every_civil_date.npk` since cycle 0.1.2** (TM-166) — P-1's property test, and the row P-11 hands over |
| after every `Timestamp` construction | `nanos < 1_000_000_000` (P-4) — **written as a comment at 0.2.1 (TM-220)** at `timestamp_of`: `prove((answer.nanos => int64) < NTIME_NANOS_PER_SEC)` — since cycle 0.2.4b `prove(nanos >= 0i64 && nanos < NTIME_NANOS_PER_SEC);` in the body, before the narrowing, where a `prove` can stand (TM-244). **Stood in for by `tests/unit/timestamp_construct.npk` since cycle 0.2.1**, with the seal's two probes, **by `tests/unit/civil_to_utc_edges.npk` since 0.2.2** for `civil_to_utc`'s (TM-225), and **by `tests/unit/timestamp_add_edges.npk` since 0.2.3** for `timestamp_add`'s (TM-235) |
| in the transition binary search | every row before `lo` is at or before the moment asked, and every row from `hi` on is after it — **a comment at the loop since cycle 0.6**, with the bounds of `lo` and `hi`; stood in for by `tests/unit/sweep/every_zone_change.npk` and `every_zone_row.npk` *(until cycle 0.8.3 this row had `trans[hi]`, which at the slice's end is no row)* |
| in the zone-name binary search | every name before `lo` is below the one asked, and every one from `hi` on is above it — a comment at the loop; stood in for by `every_zone_change.npk` and `every_zone_row.npk`, which look up every name there is, and `tests/unit/zone_lookup.npk`, which looks up names no table holds |
| after an offset lookup | `|offset| <= 64_800` — **a comment at `zone_offset_at` since cycle 0.8.3**: of the tables' rows `check_table_invariants` holds it, and of a fixed offset `zone_fixed` |
| after each `int128` narrowing — `timestamp_since`'s, `instant_since`'s since cycle 0.2.4b (TM-242): the rows of `SPAN_MODEL.md` §5's `int128` column that narrow ("the three `int128` narrowings" until cycle 0.2.3a, TM-229) | the value fits (P-5) |
| after weekday computation | the result is `0 … 6` — **written as a comment at 0.1.3 (Q-6, TM-164), and ALSO CHECKED IN CODE**: `weekday_index`'s `#unreachable()` belt stops the program on an index outside it, because `weekday` manufactures a `Weekday` tag from it (`SAFETY.md` S-15c). **Stood in for over the whole range by `tests/unit/sweep/every_civil_date.npk`'s weekday rider since cycle 0.1.3** |
| after ISO week computation | the week is `1 … 53` and the week-year is within one of the calendar year — **written as comments at 0.1.3 (Q-6, TM-164)**; **stood in for over the whole range by `tests/unit/sweep/every_iso_week_date.npk` since cycle 0.1.3**, which compares every week and week-year with a walk of ISO 8601's rule |
| in every parser loop | `at` strictly increases, so the loop terminates |

**Rule P-8 — the parser's "strictly increases" is the one worth naming.** It is
the property a hand-written scanner loses when somebody adds a branch that can
consume zero bytes, and losing it turns a malformed input into a hang. A
`prove` there turns that into a compile error.

*(Cycle 0.4.2.)* **Live since the parsers arrived, as a check each loop makes while it
runs**: a loop that goes on until the text says stop has the bytes that are left as its
measure, `decreases src.len - k`, and the others count a width, a name's letters, the names, a
literal's bytes or a layout's parts. So a turn that consumes nothing stops the program, exit 108, and
does not hang it. The `prove` that would say so at compile time waits for the verified build
(P-1b), and so does `prove(at <= src.len)`, which `src/fmt/fmt.npk` states in its header.
**Stood in for by `tests/golden/parse_damaged.npk`**, every text one step from a good one.

---

## 7. Termination

**Rule P-9.** Every loop in `ntime` is bounded by a value that decreases, and
the bound is stated:

| Loop | Variant |
|---|---|
| transition binary search | `hi − lo`, halving |
| zone-name binary search | `hi − lo`, halving |
| every parser | bytes remaining (P-8) |
| the decimal writer | the value, divided by ten each step |
| `Period` normalisation | none: one division (it said four steps until cycle 0.7 wrote it) |
| the walks over a zone's changes near a moment | the seconds to the last moment asked, or to the calendar's end |
| the count of whole months or days to another reading, `most_steps` | the count still to try, one less each time |
| a zone's name against the one asked, and an abbreviation's bytes | the bytes that are left |
| a layout's parts, written and read | the parts that are left |
| the exhaustive sweeps (tests) | the day range — a `for` over it, bounded by construction (the compiler's CONTROL_REFERENCE §2) |

`ntime` has **no unbounded loop and no recursion at all**. That is worth
stating as a property rather than an accident: the calendar algorithms are
closed-form, the searches are logarithmic, and the parsers are linear scans.

> **Status at compiler `c3bdae2` (cycle 0.1.0b): P-9 is now the language's rule,
> and this tree meets it mechanically.** The compiler's D-304 refuses a `while`
> or `when` that states neither `decreases E` nor `unbounded`
> (`NITPICK-TYPE-072`), checks the measure at the loop's head in every build,
> and traps `DecreasesViolated` when it fails to shrink. Every one of this
> tree's **48** loops carries `decreases` — six in `src/core/bytes.npk`, the rest
> in `tests/` — 29 written by the compiler's sweep tool in its own proven shape
> and 19 by the committed reading `../roadmap/done/0.1/decreases_read.txt`, and
> **none is `unbounded`** (TM-151). So the property this rule claimed is
> executed rather than stated. The table above is still the plan for the loops
> later cycles write; each will carry its variant as the clause.
>
> *(Cycle 0.1.2: **the 48 are this tree's `while` loops**, and the sentence
> said "loops" — found at the 0.1.2 planning. A `for` over a range states no
> measure: it is bounded by construction, and D-304 asks the clause of `while`
> and `when` alone. The tree has held one `for` since cycle 0.0.0, in
> `tests/probe/probe10_view_edges.npk` (`36f0e0f`), and 0.1.2's three sweeps add
> six — seven, none of which states or needs a measure, and 48 `while`, every
> one with `decreases`, re-counted at 0.1.2.)*
>
> *(Cycle 0.1.3: its two sweep members add six more `for` — thirteen, none
> with a measure — and the derived fields add no loop at all: every one is
> closed-form. The `while` count stays 48.)*
>
> *(Cycle 0.1.5's second half, the cycle audit's S1: the counts above are
> each dated to their cycle, and moved after the last of them. Re-counted at
> that close over the tree's 128 `.npk`, comments and literals blanked by the
> harness's reader: **52 `while`**, the four new ones cycle 0.1.3c's
> (`probe18`, `vec_churn_clear`, `vec_churn_pop`, `vec_moves`), **52
> `decreases`**, **0 `unbounded`**, and **16 `for`**, the three new ones cycle
> 0.1.4's `every_oracle_date`; no `loop`, `till` or `when`. The property this
> rule claims holds at every one; the numbers are a record of that close,
> not a claim about the tree after it.)*

---

## 8. What cannot be proven, and is stated instead

**Rule P-10 — the honest claim**, following the compiler's TCB doctrine
(`TCB.md`, D-218.11: *verified middle-end plus validated floor*). `ntime`'s
verification claim covers **its own arithmetic and its own bounds**, and does
not cover:

- **the kernel.** `clock_gettime` returns what the kernel says the time is, and
  the kernel's clock may be wrong, unset, or being stepped by NTP as it is read.
- **the tzdb.** The transition tables are IANA's data. Their *invariants* are
  checked (sorted, in range, every index valid) and their *contents* are the
  database's — if IANA is wrong about when Chile changes its clocks, so are we,
  and the cross-oracle (`TESTING.md` V-7) only proves we read it correctly.
- **the leap-second approximation.** M-12 states the residue: up to 27 seconds
  of divergence from true SI elapsed time across the whole era, by design.
- **`llc` and `ld.lld`**, which the compiler names as trusted components.

The residue is enumerated rather than mitigated, which is the seL4 precedent
the compiler cites and the only honest shape for a claim of this kind.

---

## 9. The handoff

**Rule P-11.** When the compiler's verified build reaches libraries, `ntime`
hands over: this document's obligation list, the `nitpick.obligations` rows its
own build produces, and the property tests that stood in for each unproven row.
Cycle 0.8 owns that handoff, and R9 is why it is a deliverable rather than a
hope.
