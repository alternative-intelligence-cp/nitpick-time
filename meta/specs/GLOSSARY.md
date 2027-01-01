# Glossary

One word per concept, one concept per word. Where the time world uses a word
two ways, this table says which one `ntime` means and what the other is called
instead.

| Term | Means, in `ntime` |
|---|---|
| **instant** | a reading of one of two clocks, the monotonic or the boot-time, each a timeline with no epoch. The type is `Instant`. Never a wall-clock reading. |
| **timestamp** | a point on the absolute UTC timeline. The type is `Timestamp`. Never monotonic. |
| **civil** | a wall-clock reading with no zone — what a clock on a wall says. `CivilDate`, `CivilTime`, `CivilDateTime`. |
| **zoned** | a civil reading plus the zone that makes it an instant. `ZonedDateTime`. |
| **offset** | the signed seconds a zone is ahead of UTC *at a moment*. Not a zone: `+01:00` is an offset, `Europe/London` is a zone. |
| **zone** | a named rule set from the IANA database, with a history of offsets. A `ZoneId` may hold a fixed offset in its place, which a program then uses as a zone that never changes (Z-19). |
| **duration** | an exact count of nanoseconds. **The prelude's `Duration`.** Never a calendar span. |
| **period** | a calendar span — years, months, days, and an exact sub-day part. `Period`. Never convertible to a duration without a starting point. |
| **transition** | the moment a zone's offset changes. |
| **ambiguous** | a civil reading that occurs twice, at a fall-back transition. |
| **nonexistent** | a civil reading that never occurs, in a spring-forward gap. |
| **day number** | days since 1970-01-01, the integer the calendar algorithms work in. |
| **weekday** | the day of the week of a date — `Weekday.Monday` … `Weekday.Sunday`, Monday first (C-7). Its *number* is 1 … 7 (`weekday_number`, `iso_weekday`); its *index*, 0 … 6, is internal to `cal` (C-13). |
| **ordinal date** | a year and a day of that year, 1 … 366 — `2026-268`. `day_of_year`, and `ordinal_to_date` back (C-15). |
| **week date** | ISO 8601's week-year, week and weekday — `2026-W39-5`. `iso_week_year`, `iso_week_number` and `iso_weekday`, and `iso_week_to_date` back (C-14). |
| **week-year** | the year a date's ISO week belongs to. It differs from the calendar year for up to three days at either end of a year: 1 January 2021 is in week 53 of 2020. |
| **epoch** | 1970-01-01T00:00:00Z, and only that. An `Instant` has no epoch (M-2). |
| **the range** | `year ∈ [−9999, +9999]` — `CALENDAR.md` §2, checked at every constructor. |
| **layout** | a typed list of `FmtPart`s describing a format. Never a string. |
| **the host** | `src/host/`, the one impure module. |
| **the table** | the generated zone data in `src/zone/`. |
| **the sweep** | a test over a whole domain, or over a sample of one from a committed seed, that prints how many cases it visited and is held to the number (V-16). |
| **the budget** | the three public error identities, and the rule that there are three. |
| **arm** | one `pick` case in a consuming program's `failsafe`. |

*(Cycle 0.2.4b, TM-243 — the cycle audit's K6: *instant* read "a point on the
monotonic timeline, with no epoch" until then. Since TM-215 an `Instant` is a
reading of one of two clocks, `Monotonic` or `Boottime`, and a reading of one
is no point on the other's timeline.)*

*(Cycle 0.2.4, cycle 0.2's close — the workbench's question 22, its
recommendation applied while the author has not answered otherwise. The
*instant* row gives the word to the type, and the specifications use it, as the
time world does, for a point on the UTC timeline: the *zoned* row's "the zone
that makes it an instant", `TIME_MODEL.md` M-9, M-14 and M-15 among its rules,
and `ZonedDateTime`'s field `instant`. So **`Instant`**, the type, is a reading
of one of two clocks; and **an instant**, in prose, is a point on the UTC
timeline — what a `Timestamp` holds. The field's name is cycle 0.6's, which
builds `ZonedDateTime`, and its README carries it. No decision records this
note yet: the decision that names the field records it with the name.)* *(Cycle 0.6,
TM-294: the field is `timestamp`, the type of what it holds.)*

## Words deliberately not used

| Not used | Because |
|---|---|
| "date" alone as a type name | ambiguous between a civil date, a zoned date and an instant; `CivilDate` says which |
| "datetime" as a type name | same reason; `CivilDateTime` and `ZonedDateTime` say which |
| "UTC offset" for a zone | a zone has many offsets over its history; the word for the current one is "offset" |
| "local time" without a zone | there is no implicit local zone (S-11); the phrase is always "local time in *zone*" |
| "wall clock" for `Timestamp` | a `Timestamp` is UTC and has no wall; a wall reading is civil |
| "elapsed" for a `Timestamp` difference | elapsed time is an `Instant` difference; a `Timestamp` difference is a nominal one, which leap seconds make different (M-12) |
| "naive" for a civil time | Python's word. "Civil" is the term the standards and the literature use and it is not pejorative |
| "aware" for a zoned time | same |
| "timezone" as one word | the IANA term is "time zone"; the type is `ZoneId` |
| "format string" | there is none (F-1); the word is "layout" and it is a value |
| "ISO year" | it reads as the calendar year, and the thing meant is the week-year, which is not always the same year |
