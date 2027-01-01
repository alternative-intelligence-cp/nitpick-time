# Time zones

The defining decision of this library, the table it produces, and what happens
at the two edges every zone has.

---

## 1. The decision: the database is compiled in

**Rule Z-1 (TM-007).** `ntime` carries the IANA time-zone database **generated
from a named release and committed as Nitpick source**. It does not read
`/usr/share/zoneinfo`, it does not parse TZif at run time, and it does not
consult `$TZ` unless a program asks it to (`HOST.md` §4).

The argument, in the order the reasons matter:

1. **A TZif reader is an untrusted-input binary parser** inside a library whose
   claim is that it has none. The files are system-owned, but "system-owned" is
   not "trusted" in a language whose selling point is that a bad input is a
   controlled stop rather than a surprise.
2. **Its answers depend on machine state.** The same program on two machines
   would disagree about what time it is, which takes the whole library out of
   `SAFETY.md` §3's purity rule and makes every zoned test a test of the
   machine it ran on.
3. **The ecosystem has already answered the analogous question twice.** The
   compiler generates its builtin signature table and its flag tables and
   commits them; the sibling TUI library refused terminfo (T-003) and generates
   its Unicode tables (T-021) for exactly these reasons. A third answer here
   would be an inconsistency, not a nuance.
4. **The size objection does not survive measurement.** §3.

**Rule Z-2 — the cost is stated rather than argued away.** The tzdb changes
several times a year, usually because a government changed its mind at short
notice. **A program built with release *R* believes *R* until it is rebuilt.**
For most software that is fine and is what a static binary means. For software
where it is not — a long-running server that must track the current database —
the answer is Z-3, and the answer is *not* to make everybody's build
non-deterministic.

**Rule Z-3 (TM-028) — reading the system database is post-1.0, opt-in, and
never the default.** Cycle 1.1 adds `ntime/tzif.npk`: a TZif reader with its own bounds,
its own fuzzer and its own error, which a program must import on purpose and
call on purpose. It does not replace the compiled table; what it makes names a row
of a *separate*, runtime-built table, so a program using both can
say which answered. *(Two things to settle before it is written, found at cycle 0.8.4: a
`ZoneId` is a row of the compiled table or an offset (TM-293), so it cannot name such a row as
it is; and an error of its own is a fourth identity, which `COMPAT.md` K-9 makes a major
version.)* It is deferred to 1.1 rather than shipped at 1.0 because
1.0 should not ship a binary parser nobody has needed yet.

---

## 2. The pinned release

**Rule Z-4.** The release name lives in exactly one file,
`src/zone/version.npk`, as `pub fixed string:TZDB_VERSION` — `"2026c"`, or
whatever cycle 0.5 pins — and appears in the header comment of every generated
file. *(Since cycle 0.5 it is `"2026f"`, the latest at that cycle, TM-100. The release is read in
its one-file text form, `tools/tzdata/tzdata.zi`, which is committed, with where it came from and
its checksum beside it. It is the form in which daylight time is always ahead of standard time,
and it has each zone's own history before 1970: TM-289. The name is in the header of every file
made from it: the two tables' here and the zone corpus's.)*

**Rule Z-5 — upgrading is a recorded decision**, not a routine refresh. It
regenerates every table, re-runs the zones' sweeps, and the diff is reviewed
as *which zones changed and when*. A tzdb bump that silently moves an offset is
exactly the change a review should see.

**Rule Z-6 — `ntime_tzdb_version()` is public**, so a program can log what it
believes, and `COMPAT.md` §3 states the policy: a release bump is a **minor**
version of `ntime`, never a patch, because it changes computed answers.

*(Cycle 0.1.3b, measured: a `fixed string` is read safely by lending it or by
`.clone()`, and a `move` or a plain `pass` of it compiles and stops the program
when the moved string is dropped — `Unreachable`, the allocator asked to free
read-only bytes — the compiler defect in `tests/probe/defect/fixed_move_out/`,
case 3: O-N20, the compiler's DEF-99, whose fix refuses the move as
`NITPICK-TYPE-084` at its 1.6.0 step 3f, at no pin of ours when this was
written. So Z-6's function written the obvious way, `pass TZDB_VERSION`, is that
defect, and Z-4's `pub` binding hands every consumer the same `move`. How the
version string is held is `../OPEN_QUESTIONS.md` O-X10, and cycle 0.5 writes
neither shape while the defect is open (TM-178).)*

*(Cycle 0.1.4c, TM-191: the hold lifts. At compiler `c970483` a `move` of a
`fixed string`, and a plain `pass` of one, are refused where each is written
— `NITPICK-TYPE-084`, the compiler's DEF-99 — in the declaring module and in
one that imports a `pub fixed string`, and a lend and a `.clone()` of it run
on both legs, measured. So Z-4 stands as written, and Z-6's function reads
the binding by `.clone()`, the one spelling the compiler admits; a
`string`'s clone may fail, `HeapOom`, which cycle 0.5 carries when it writes
the function. O-X10 is settled.)*

---

## 3. The table, and its measured size

**MEASURED, at cycle 0.0.5 (TM-135), against tzdata 2026c**, over the canonical
zones only (symlinks and the `posix/` and `right/` trees excluded). The four
tables and two pools were emitted as real Nitpick source, compiled, linked and
run, and the bytes below were read off the object with `nm -S` rather than
computed:

| | measured | the 0.0.3 estimate |
|---|---|---|
| canonical zones | 447 | 447 |
| transitions, all zones | **27 183** (the v2+ block) | 26 838 (the v1 block) |
| local-time types | **2 513** | 2 484 |
| largest single zone | **`Asia/Hebron`, 310** | `Europe/London`, 242 |
| `#size_of<ZoneTransition>` | **16** | 12 |
| `#size_of<ZoneType>` | 8 | 8 |
| `#size_of<ZoneEntry>` | **28** | 16 |
| `#size_of<PosixRule>` | **32** | — |
| **the four tables and two pools** | **475 006 B = 463.9 KiB** | ≈ 356 119 B |
| **the same, with `POSIX_RULES`** | **489 310 B = 477.8 KiB** | not estimated |

434 928 (`TRANSITIONS`) + 20 104 (`TYPES`) + 12 516 (`ZONES`) + 6 592
(`NAME_POOL`) + 866 (`ABBR_POOL`) = **475 006**, plus 14 304 for 447
`PosixRule` rows.

That is the whole database, every zone, in a static binary — **37% above the
estimate and still inside the budget `0.0.5.md` §3 set in advance**, which is
what a threshold decided before the measurement is for. Four things the
estimate got wrong, all four in the same direction: two row widths derived from
field sums instead of measured, the transition count read from the v1 block
that stops at 2038, and no abbreviation pool at all. TM-135 has each with its
number.

**The real tables, at cycle 0.5 (TM-290), against tzdata 2026f**, read off the object in the same
way. They are smaller than the spike's, because a zone's transitions stop where its rule says the
same:

| | rows | bytes |
|---|---|---|
| `TRANSITIONS` | 18 673 <!-- [[sweep: zone_transitions=18673]] --> | 298 768 |
| `TYPES` | 1 906 <!-- [[sweep: zone_types=1906]] --> | 15 248 |
| `ZONES` | 598 <!-- [[sweep: zone_zones=598]] -->: 440 zones and 158 aliases | 16 744 |
| `POSIX_RULES` | 94 <!-- [[sweep: zone_posix_rules=94]] -->, each row used by every zone that has it | 3 008 |
| `NAME_POOL` | | 8 504 <!-- [[sweep: zone_name_pool=8504]] --> |
| `ABBR_POOL` | | 857 <!-- [[sweep: zone_abbr_pool=857]] --> |
| **all six** | | **343 129 = 335.1 KiB** <!-- [[sweep: zone_bytes=343129]] --> |

The widths are as measured above. Most transitions of one zone: 309, `Asia/Hebron`.

**Rule Z-7b (TM-135) — the margin is part of the answer.** The gap to
`0.0.5.md` §3's next threshold is **22 690 bytes, which is 1 418 transitions**
— about 4.4%. tzdata adds transitions at every release, so cycle 0.5's
regeneration check re-measures this number and `COMPAT.md` carries it, rather
than anyone assuming the headroom is large. *(Since cycle 0.5 the gap is 168 871 bytes, which is
10 554 transitions, and `COMPAT.md` K-3 has the size. The regeneration check compares the tables
and does not measure them; since cycle 0.8.4 `check_denominators` does, from the rows and the widths above.)*

**And there are two pools, not one.** Zone names need no terminator because
`ZoneEntry` carries `name_len`; `ZoneType.abbr_offset` has no length beside it,
so the abbreviation pool is NUL-terminated. 187 distinct abbreviations, 866
bytes *(185 and 857 since cycle 0.5)*.

**Rule Z-7 — the representation is four flat tables plus a name pool**, which
is the shape TZif itself uses and the shape the sibling library's range tables
use, for the same reason: one invariant per table, checkable in one pass.

```nitpick
pub struct:ZoneTransition = { int64:at_utc; int32:type_index; };   // sorted per zone; the zone's own types, from 0
pub struct:ZoneType       = { int32:offset_secs; uint8:is_dst; uint16:abbr_offset; };
pub struct:ZoneEntry      = {
    uint32:name_offset; uint16:name_len;
    uint32:trans_first; uint16:trans_count;
    uint32:type_first;  uint16:type_count;
    int32:posix_rule;                       // index into POSIX_RULES, or -1
};
```

*(Since cycle 0.5 the row types are `src/zone/rows.npk`, by hand, and the tables
`src/zone/tzdb.npk`, generated: TM-291. The name index Z-9 searches is `ZONES` itself, in the order
of its names' bytes.)*

**Rule Z-8 — lookup is a binary search over the zone's transition slice**, and
the slice is `[trans_first, trans_first + trans_count)` of the one flat
transition array. One accessor pair guards the bound (`SAFETY.md` S-17), the
search's termination is a `prove` obligation *(the pair is `zone_trans_at` and `zone_type_at`,
and the search's loop has a checked measure, since cycle 0.6)*, and the "sorted and strictly
increasing" invariant is checked over the committed table in one pass by
`check_table_invariants`.

**Rule Z-9 — zone names are looked up by binary search over a
lexicographically sorted index.** `zone_by_name("Europe/London")` is
`O(log 598)` string comparisons *(447 until cycle 0.5 gave the aliases rows)*. An unknown name is `ETimeZone`/`Unknown`. A name is matched
by its bytes, in the case IANA writes it *(cycle 0.6, TM-293)*.

**Rule Z-10 — links (aliases) are resolved at generation time**, not at run
time. `US/Eastern` and `America/New_York` produce two `ZoneEntry` rows sharing
one transition range, so a lookup of either is one search and neither is a
special case. The generator records which names were links so the documentation
can say so. *(In the generated file's own header, since cycle 0.5: 158 names, each with the zone
it is.)*

---

## 4. Past the last transition

**Rule Z-11 — extrapolation uses the zone's POSIX rule, generated as
structured data.** TZif v2+ files end with a POSIX `TZ` string —
`GMT0BST,M3.5.0/1,M10.5.0` — describing the rule to apply past the last
explicit transition. Without it, every DST zone gives the wrong answer past
about 2037, which is inside the supported range and inside plenty of software's
lifetime.

**From its last transition on, a zone's rule is the whole answer** (TM-290, cycle 0.5): at that
second and at every one after it, the rule gives the type. So it is asked for most times of today,
and not only past 2037. Without it, a zone with daylight time would be wrong from its last row on,
which for London is October 1995. Where the rule does not agree with a zone's last transition, one
more row says the type in force again, at the first second the rule gives it too: 92 zones have
one, and London's is that row, a week after its clocks went back. A zone with no transition has its
rule always, and `check_table_invariants` holds that it is one with no daylight time.

**Rule Z-12 — the string is parsed by the GENERATOR, never at run time.** It
becomes a `PosixRule` row:

```nitpick
pub struct:PosixRule = {
    int32:std_offset_secs;  int32:dst_offset_secs;
    uint16:std_abbr_offset; uint16:dst_abbr_offset;
    // Mm.w.d/time, the only form modern tzdata emits
    uint8:start_month;  uint8:start_week;  uint8:start_dow;  int32:start_secs;
    uint8:end_month;    uint8:end_week;    uint8:end_dow;    int32:end_secs;
    uint8:has_dst;
};
```

A run-time parse of that string would be a second parser on a second input
format for a value that never changes after the build. The generator refuses a
form it does not recognise (`J n`, bare `n`, and the negative-DST oddities) and
says which zone, rather than emitting a row it cannot honour.

*(Cycle 0.5, what a row says, in `rows.npk`.)* A week of 5 is the month's last, and Sunday is 0.
`start_secs` and `end_secs` are seconds after that day's midnight on the clock in force **before**
the change: standard time at the start, daylight time at the end. They can be negative
(America/Nuuk, −1 hour) or past the day's end (Asia/Gaza, 50 hours). Where `has_dst` is 0 the
`dst_` fields repeat the standard ones and the dates are all 0.

**Rule Z-13 — before the first transition**, the offset is the zone's first
type — which for most zones is Local Mean Time, an approximation to the second
that nobody has ever needed. Stated so the answer is not a surprise, and
`COMPAT.md` §3 records that pre-1900 offsets are LMT approximations carried
from the database rather than a claim about history.

---

## 5. The two edges

Every DST zone has two kinds of local time that are not a single instant, and
this is where date libraries differ from each other.

**Rule Z-14 — a fall-back transition makes a wall reading AMBIGUOUS.** In
`Europe/London` on 2026-10-25, `01:30` happens twice: once at UTC 00:30 with
offset +01:00, and once at UTC 01:30 with offset +00:00.

**Rule Z-15 — a spring-forward transition makes a wall reading
NONEXISTENT.** In `Europe/London` on 2026-03-29, `01:30` never happens; the
clock goes from `00:59:59+00:00` to `02:00:00+01:00`.

**Rule Z-16 (TM-020) — the caller chooses, by name, with no default** (M-15):

| Function | Ambiguous | Nonexistent |
|---|---|---|
| `zoned_strict` | `ETimeZone` / `Ambiguous` | `ETimeZone` / `Nonexistent` |
| `zoned_earlier` | the first occurrence | shifted **back** by the gap width, to before it |
| `zoned_later` | the last occurrence | shifted **forward** by the gap width, to after it |
| `zoned_compatible` | the **earlier** | shifted **forward** by the gap width |

```nitpick
pub func:zone_by_name     = ZoneId(string:name);                              // ETimeZone; capitals count (Z-9)
pub func:zone_at          = ZonedDateTime(Timestamp:t, ZoneId:z);
pub func:zone_offset_at   = int64(ZoneId:z, Timestamp:t) never fails;         // seconds ahead of UTC then
pub func:zone_is_dst_at   = bool(ZoneId:z, Timestamp:t) never fails;          // the database's word for it
pub func:zone_abbr_at     = NIL(ZoneId:z, Timestamp:t, Bytes->:sink) never fails;   // `BST`; names no one zone
pub func:zoned_strict     = ZonedDateTime(CivilDateTime:c, ZoneId:z, ZoneFault->:why);
pub func:zoned_earlier    = ZonedDateTime(CivilDateTime:c, ZoneId:z);         // and zoned_later, zoned_compatible
pub func:zoned_by         = ZonedDateTime(CivilDateTime:c, ZoneId:z, ZoneChoice:how, ZoneFault->:why);
pub func:zoned_add        = ZonedDateTime(ZonedDateTime:z, Period:p, ZoneChoice:how, ZoneFault->:why);
pub func:zoned_until      = Period(ZonedDateTime:a, ZonedDateTime:b, DateUnit:by);
```

**`zone_at` can fail for a good moment in a good zone**: `ETimeValue`, where the reading there is
outside the calendar. 23:00 UTC on 31 December 9999 is the year 10000 in Tokyo.

`zoned_compatible` matches what ICU and Temporal call "compatible" and is what
most software wants. *(Cycle 0.6, TM-295: until then the table said "the instant before the gap" and
"after" it, which did not say how far.)* So `01:30` on London's 2026-03-29 is `00:30` to
`zoned_earlier` and `02:30` to the other two. `zoned_compatible` is a name a caller has to type, because a default here
is a silent choice about an hour of somebody's day.

**Rule Z-17 — a `ZonedDateTime` always knows its offset**, so arithmetic on it
never has to re-resolve an ambiguity it already settled. Re-resolution happens
only when the *wall* fields change (N-13's year/month/day steps), and that is
where Z-16's mode is supplied again. *(Since cycle 0.8.4, TM-316, steps that lead back to the same
date change none and re-resolve nothing; until then they took the second of two readings to the
first.)*

**Rule Z-18 — transitions are not always one hour and not always DST.** Lord
Howe Island shifts by 30 minutes; zones have changed their *standard* offset
outright (Samoa crossed the date line in 2011, losing a whole day). Nothing in
the lookup assumes an hour, a direction, or that a transition is
daylight-saving at all — it reads the type table. Stated because "add or
subtract an hour" is the shortcut every implementation reaches for.

---

## 6. Fixed offsets

**Rule Z-19 — a fixed offset is a `ZoneId` too**, produced by
`zone_fixed(offset_secs)`, valid in `[−64 800, +64 800]` (±18:00, which
holds every offset a zone has had; RFC 3339's grammar goes to ±23:59, and this
said until cycle 0.4.2 that it stops at 18). It has no transitions and no POSIX rule.

*(Since cycle 0.6, TM-293: a `ZoneId` is a row of the table or an offset, and the first function
that asks it a question answers for an offset at once. What asks a zone for its offset has one path for both.)*

*Reasoning:* the alternative is a `ZonedDateTime` whose zone is sometimes a
name and sometimes an offset, which is a tagged union in every function that
touches it. One type, one path.

**Rule Z-20 — `UTC` is `zone_fixed(0)` and is also available as the constant
`ZONE_UTC`**, with the same identity, so `z.eq(ZONE_UTC)` answers. *(It said `zone_eq` until
cycle 0.6. The table's own zone named `UTC` is another `ZoneId` that answers alike: TM-293.)*

---

## 7. The gates

**Rule Z-21 — the transition sweep.** For every zone, for every transition in
its table: the second before it and the second after it resolve to the offsets
the table says, and the wall readings either side are what the transition
implies. 26 838 transitions × a handful of probes each is a complete sweep of
the table's own claims, and it runs in seconds. *(18 673 since cycle 0.5, and the rule's own
changes past the last of them have to be swept beside them, since they are no rows: TM-290. Since
cycle 0.6 it is `tests/unit/sweep/every_zone_row.npk`, which asks of each name's rows and of its
rule's changes from 2020 to 2100 that are past them: 58 694 <!-- [[sweep: domain_every_zone_row=58694]] --> in all. The wall readings either side are asked by
`every_zone_change`, at Z-23's corpus.)*

**Rule Z-22 — the round trip, per zone, over a swept range.** For a
representative set of zones and every hour from 1970 to 2040:
`zoned_compatible(civil_of(instant, zone), zone) == instant` except where the
wall reading is ambiguous, where the earlier is required. That is the property
that catches an off-by-one in the search. *(Since cycle 0.6, `every_zone_hour`: eight zones and
4 908 864 <!-- [[sweep: domain_every_zone_hour=4908864]] --> hours, 368 of them the second of two.)*

**Rule Z-23 — the cross-oracle.** A Python generator emits, from the *same*
pinned release via `zoneinfo`, a corpus of `(zone, utc_second, offset, abbr,
is_dst)` rows covering every transition and a sampling between them, committed
under `tests/fixtures/zone/`. The library must agree with every row. This is
the check that the *generator* read the database correctly, which Z-21 cannot
see because it only checks the table against itself. *(Since cycle 0.6, `tools/gen_zone_oracle.py`
and `every_zone_change`: 56 337 <!-- [[sweep: domain_every_zone_change=56337]] --> rows asked of, over
all 598 names, and the four functions of Z-16 at each change, TM-298.)*

---

## 8. Open items

- ~~**O-Z1 — whether to ship every zone or a selectable subset.**~~
  **SETTLED at cycle 0.0.5 by TM-135: ship them all.** §3's measured **477.8
  KiB** is inside the first of `0.0.5.md` §3's three bands, decided before the
  measurement was taken, so the fallbacks it named — dropping the pre-1900 LMT
  transitions (Z-13), delta-encoding the transition times, or a build-time zone
  subset — are not reached. The question stays written here rather than deleted
  because the margin is 4.4% (Z-7b; 33% since cycle 0.5) and a later release could reopen it; it
  reopens against a number, not a fear.
