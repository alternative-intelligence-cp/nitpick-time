# Cycle 0.6 — Zoned time

**`src/zone/`'s lookup, `ZonedDateTime`, and the two edges every DST zone
has.** The cycle where a date library is usually wrong.

## Decisions in

TM-020 (four resolution modes, no default), TM-007 (the compiled table). Both
settled.

## Subcycles

| # | Topic | Ends with |
|---|---|---|
| 0.6.0 | **The lookup** — the binary search, the accessors, fixed offsets | an offset for any instant in any zone |
| 0.6.1 | **Extrapolation** — the POSIX rule applied past the last transition | correct answers past 2037 |
| 0.6.2 | **`ZonedDateTime`** — the type, its invariant, and the instant as source of truth | civil fields that cannot disagree with the instant |
| 0.6.3 | **The edges** — the four resolution modes | ambiguity and gaps answered explicitly |
| 0.6.4 | **The sweeps** — transitions, the per-zone round trip, the cross-oracle | the cycle's gate |
| 0.6.5 | **Close** | `done/0.6/`, `0.7.0.md` written |

## Checklist

### 0.6.0 — the lookup
- [x] `zone_by_name` — binary search over the sorted name index (Z-9); an unknown name is `ETimeZone`/`Unknown` — *and it is how a program turns `host_system_zone`'s name into a zone: a POSIX rule string `$TZ` held, and the empty `$TZ`, are names no table holds, refused here and nowhere earlier (cycle 0.3.2, TM-256)* — *`tests/unit/zone_lookup.npk`, and every name in `every_zone_row`*
- [x] `zone_offset_at(zone, instant)` — binary search over the zone's transition slice (Z-8) — *with `zone_is_dst_at` and `zone_abbr_at`, TM-293*
- [x] **one accessor pair guards the slice bound** (S-17), and nothing outside `src/zone/` indexes the raw tables — *`zone_trans_at` and `zone_type_at`; S-17 says what reads the rest*
- [x] the search's invariant and termination as `prove`-shaped comments (`VERIFICATION.md` §6) — *and both loops have a measure that is checked as they run*
- [x] **before the first transition**, the zone's first type (Z-13) — usually LMT, and the documentation says so — *London's is 75 seconds behind UTC*
- [x] `zone_fixed(offset_secs)` in `[−64 800, +64 800]` (Z-19), taking the same code path with a one-element type table — *a `ZoneId` is a row or an offset, TM-293*
- [x] `ZONE_UTC` as `zone_fixed(0)` with a stable identity (Z-20) — *and not the table's zone named `UTC`, TM-293*
- [x] **nothing assumes an hour, a direction, or that a transition is DST** (Z-18) — a test over Lord Howe (30 minutes) and Samoa's 2011 date-line crossing — *`zone_lookup` and `zone_edges`*

### 0.6.1 — extrapolation
- [x] the `PosixRule` applied past the last explicit transition (Z-11)
  *(From cycle 0.5, TM-290: **at** the last transition and after it, and it is how most of today's times are answered. A zone's own first second under its rule is its last row's.)*
- [x] a test at a date past 2037 in a DST zone, against the cross-oracle — **this is the case that is silently wrong without the rule** — *sixteen years of every rule past 2037, in `every_zone_change`*
- [x] a zone with `posix_rule: -1` extrapolates as its last type, constantly, and the documentation says so — *no zone of 2026f is one, so no test has it*
- [x] the rule's own week-of-month arithmetic (`Mm.w.d`) tested at `w == 5`, which means "last", not "fifth" — *by `every_zone_row`, which counts a month's days*

### 0.6.2 — `ZonedDateTime`
- [x] the type with the instant as **source of truth** and the civil fields as a cache (M-14) — *and every field sealed, TM-294, `probe25b_zoned_built_refused.npk`*
- [x] **the field's name** — `ZonedDateTime`'s `instant` (`TIME_MODEL.md` §6, M-14) holds a `Timestamp`, while `meta/specs/GLOSSARY.md` gives *instant* to the `Instant` type, and in prose to a point on the UTC timeline — its note from cycle 0.2's close, the workbench's question 22: the field is named here, where the type is written — `instant` kept, or a name no reader takes for the type — by a decision that records the glossary's note with it *(handed on by cycle 0.2's close, `done/0.2/0.2.4.md`)* — *`timestamp`, TM-294*
- [x] every operation that could make them disagree recomputes them — *no operation changes one before cycle 0.7; `zone_at` builds them all*
- [x] a property test asserting the invariant after **every** operation the type has — *`every_zone_change` after `zone_at`, `zone_edges` after each of the four*
- [x] `zone_at(timestamp, zone)` — the always-unique direction

### 0.6.3 — the edges
- [x] `zoned_strict`, `zoned_earlier`, `zoned_later`, `zoned_compatible` (Z-16) — *TM-295*
- [x] **no default**: there is no `zoned(civil, zone)` — a test asserts the four names are the only entry points — *`probe25_zoned_no_default_refused.npk`, and `src/lib.npk` lists the names*
- [x] `zoned_compatible`'s gap behaviour is *shift forward by the gap width*, and its ambiguity behaviour is *the earlier* — each with a test naming a real transition — *London 2026, both*
- [x] `ZoneFault` with `Unknown`, `Ambiguous`, `Nonexistent`
- [x] the worked cases from `ZONE_MODEL.md` §5 — `Europe/London` 2026-03-29 01:30 and 2026-10-25 01:30 — as named tests

### 0.6.4 — the sweeps — THE GATE
- [x] **the transition sweep**: every transition in the table, the second before and the second after, resolving to the offsets the table says (Z-21) *(and the rule's own changes to 2037 at least, which are no rows since cycle 0.5, TM-290)* — *`every_zone_row`, 58 694, TM-298*
- [x] **the per-zone round trip**: for a representative zone set, every hour from 1970 to 2040, `zoned_compatible(civil_of(i, z), z) == i` except where ambiguous (Z-22) — *`every_zone_hour`, eight zones, 4 908 864 hours*
- [x] **the cross-oracle**: `tools/gen_zone_oracle.py` emitting rows from Python's `zoneinfo` at the *same pinned release*, and agreement over every row (Z-23) *(made from `tools/tzdata/tzdata.zi` by `zic -b fat`, as the tables are: the machine's own zone files can be another release, and another choice of history before 1970, TM-289)* — *`every_zone_change`, 56 337 rows*
- [x] the three are separate: the sweep checks the table against itself, the round trip checks the lookup, and the oracle checks that the **generator** read the database correctly

## Gate

All three sweeps green: the table's own claims, the lookup's round trip, and
agreement with `zoneinfo` at the same release.

## Watch for

- **The first and last element of a transition slice** are where a binary
  search is wrong, and the transition sweep hits both for every zone — which is
  why it is the gate rather than a sample.
- **Past 2037 is silently wrong without the POSIX rule**, and it is inside the
  supported range and inside plenty of software's lifetime. 0.6.1's test is not
  optional.
- **`w == 5` means "last", not "fifth"** in a POSIX rule. Getting it wrong
  moves a transition by a week in some years and not others.
- **The cross-oracle must use the same release** the tables were generated
  from, or it will disagree for reasons that are not defects.

## For the last gate

Choices made on the way that a reviewer may want to confirm or change, kept as cycle 0.4's are.

1. **Every program that imports the library carries the zone tables**, 361 216 bytes more on a program
   that calls nothing (TM-296). A linker can be asked to drop them, and this library's build does not
   ask. Another way is for the umbrella not to re-export `zone`, and for a program to import it by name.
2. **The field is `timestamp`**, where the specification had `instant` (TM-294).
3. **In a gap `zoned_earlier` goes back by the gap's width** (TM-295), where the specification said "the
   instant before the gap".
4. **A zone and its alias are not equal**, nor are the zone named `UTC` and `ZONE_UTC` (TM-293).
5. **No layout reads a zone's name or its abbreviation** (TM-296). Reading a name can be added.
6. **Seventeen new public names**, and the fifteenth arm for every importer.
7. **`zone_by_name` tells only one thing by failing**, so `ZoneFault.Unknown` is never written anywhere.
   It is there because S-3 names it.
8. **`check_no_format_string` lets one function hold a name to the table's** (TM-297).
9. **The steps 0.6.0 to 0.6.4 are one commit**, as 0.5's were.
