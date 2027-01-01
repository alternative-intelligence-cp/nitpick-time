# What is left to prove

Every statement about its own code that `ntime` would have a verifier prove, with the test that stands in for it until
then. It is the list `specs/VERIFICATION.md` P-11 hands to the compiler's verified build, and was written at cycle 0.8.3
by reading that document and `src/` against each other, entry by entry.

**None of these is evidence.** Each clause is a comment in `src/`, checked by nobody at any compiler, and the tests named beside
it are what holds today (P-1b). Each is written as its live clause would be. To check that it still is, run
[`roadmap/0.8/0.8.3_tools/contracts.py`](roadmap/0.8/0.8.3_tools/contracts.py), which makes each live in a copy, alone,
and compiles it: **52 clauses, of which 48 compile as they stand**, at compiler `374cc0bb`. The other four, marked ¶, call
a function, which has to be `pure` first (`NITPICK-TYPE-060`).

**What making one live costs.** A `requires`, an `ensures` or an `invariant` adds one stop to what every consumer's
`failsafe` names: `RequiresViolated`, `EnsuresViolated` or `InvariantViolated`. A `prove` adds none, and a plain build
makes nothing of it. So each waits for a decision of its own, and `limit<ListLen>` on a container's length is the one
live today (TM-156).

## The calendar, `src/cal/cal.npk`

| Function | Clause | What stands in for it |
|---|---|---|
| `days_in_month` | `ensures` 28 to 31 | `sweep/every_month_length` |
| `days_in_month` | `requires` a month of 1 to 12 | never to be made live: an argument a caller supplies (P-1b) |
| `date_to_days` | `ensures` a day number in the calendar's range | `sweep/every_day_number`, `sweep/every_civil_date` |
| `days_to_date` | `ensures` a month of 1 to 12 and a day of 1 to 31 | the same two |
| `days_to_date` ¶ | `ensures` `date_to_days` of the answer is the number given | the same two |
| `civil_date` | `ensures` the three numbers are the ones given | `civil_construct`, `sweep/every_civil_date` |
| `civil_time` | two `ensures`: the four numbers are the ones given | `civil_construct` |
| `weekday_number`, `iso_weekday` | `ensures` 1 to 7 | `sweep/every_civil_date`, `sweep/every_iso_week_date` |
| `weekday_number_sunday_first` | `ensures` 0 to 6 | `civil_order`, `sweep/every_zone_row` |
| `weekday_index` | `ensures` 0 to 6 | `sweep/every_civil_date`; and a stop in the code |
| `day_of_year` | `ensures` 1 to 366 | `sweep/every_ordinal_date` |
| `ordinal_to_date` ¶ | `ensures` `day_of_year` of the answer is the number given | `sweep/every_ordinal_date` |
| `iso_week_year` | `ensures` within one of the date's own year | `sweep/every_iso_week_date` |
| `iso_week_number` | `ensures` 1 to 53 | `sweep/every_iso_week_date` |
| `iso_week_to_date` ¶¶ | two `ensures`: week-year, week and weekday of the answer are those given | `sweep/every_iso_week_date` |

## Points in time and spans, `src/span/span.npk`

| Function | Clause | What stands in for it |
|---|---|---|
| `timestamp_of` | `ensures` the two numbers are the ones given; `prove` the nanoseconds are under a second | `timestamp_construct` |
| `civil_to_utc` | two `ensures`: in the range, and the nanoseconds kept | `civil_to_utc_edges`, `sweep/every_day_boundary` |
| `timestamp_add` | two `ensures`: in the range, and the nanoseconds under a second | `timestamp_add_edges` |
| `timestamp_since`, `instant_since` | `prove` the difference fits before it is narrowed | `timestamp_since_edges`, `instant_since_edges` |
| `times_within` | `prove` the product fits before it is narrowed | `period_series`, both ends of each part |
| `whole_steps` | `requires` a step above 0 | the 1 and the 12 of its four calls, by reading |

## Zones, `src/zone/zone.npk`

| Function | Clause | What stands in for it |
|---|---|---|
| `zone_trans_at`, `zone_type_at` | `prove` the row is the zone's own | a stop in the code, one reader of each table (`check_table_invariants`), `sweep/every_zone_change`, `sweep/every_zone_row` |
| `trans_through`'s loop | `invariant` the two ends stay in the slice, in order | the same two sweeps |
| `zone_offset_at` | `ensures` within 18 hours | `check_table_invariants` of every row; `zone_lookup` of a fixed offset |
| `put_two` | `requires` 0 to 99 | its callers' remainders, by reading; `zone_lookup` |
| `down_to` | `requires` a unit above 0 | its callers' units, by reading; `sweep/every_zone_rounding` |

## Formats, `src/fmt/fmt.npk`

| Function | Clause | What stands in for it |
|---|---|---|
| `put_digits` | `requires` a number not below 0 and a width of 1 to 9 | `golden/formats_named`, `golden/formats_layout`; and a width past the nine places of the array it fills is a stop, as any array's index is |
| every parser's loop | no clause: `decreases` is live, and stops a turn that reads nothing (P-8) | `golden/parse_damaged`, `sweep/every_fuzzed_text` |
| every parser | `at <= src.len`, said in words in the file's header | `sweep/every_fuzzed_text`: `consumed`, and where a refusal points |

## The containers, `src/core/`

| Function | Clause | What stands in for it |
|---|---|---|
| `vec_init`, `vec_reserve`, `vec_push`, `vec_truncate`, `vec_clear`, `vec_free` | `ensures` of each: the count after it, or the room, or both | `vec_boundaries` |
| `vec_at`, `vec_set`, `vec_pop` | `requires` an index that is there | never to be made live: each stops already, `OutOfBounds`, and a second stop would be another arm (P-1b); `vec_at_past_end`, `vec_set_past_end`, `vec_pop_empty` |
| `bytes_init`, `bytes_reserve`, `bytes_push`, `bytes_extend`, `bytes_extend_str`, `bytes_len`, `bytes_capacity`, `bytes_clear` | `ensures` of each: the length after it, or the room, or both | `bytes_growth`, `bytes_view_lifetime` |

## What no clause says, and a test does

- A reading and its point in time go both ways: `sweep/every_day_boundary`, `sweep/every_sampled_second`, and in a zone
  `sweep/every_zone_hour`.
- A span from one date to another, added back, is the other: `sweep/every_distance`, `sweep/every_zone_distance`.
- What is written reads back the same: `sweep/every_format_reads_back`, `sweep/every_sampled_layout`,
  `sweep/every_span_reads_back`.

## What cannot be proven here

`specs/VERIFICATION.md` P-10 has it: the kernel's clock, the database's contents, leap seconds, and the tools that build it.

## Not written yet, and why

- **`host`'s `timespec_ns`** was to have its range as a contract (cycle 0.3's close handed it on). `src/host/` is not
  changed without its own ruling, so it is on `roadmap/0.8/README.md`'s list for the last gate.
