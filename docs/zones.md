# Time zones

## What the clocks show in a place

`zone_by_name` finds a zone by its name in the IANA database, such as `Europe/London`, and
`zone_at(t, zone)` is what its clocks show at a point in time. From
[`examples/zones.npk`](../examples/zones.npk):

<!-- from examples/zones.npk -->
```nitpick
func:one = NIL(Timestamp:t, string:name, Bytes->:page) {
    ZoneId:z = relay zone_by_name(name);
    ZonedDateTime:here = relay zone_at(t, z);
    relay to_rfc3339_offset(t, here.offset_secs => int64, page);
    drop bytes_extend_str(page, " ");
    drop zone_abbr_at(z, t, page);
    drop bytes_extend_str(page, " ");
    drop zone_name(z, page);
    if (raw zone_is_dst_at(z, t)) { drop bytes_extend_str(page, ", summer time"); }
    drop bytes_extend_str(page, "\n");
    pass NIL;
};
```

<!-- from examples/zones.txt -->
```text
2026-09-03T09:05:07-04:00 EDT America/New_York, summer time
2026-09-03T14:05:07+01:00 BST Europe/London, summer time
2026-09-03T18:50:07+05:45 +0545 Asia/Kathmandu
no zone is called europe/london
```

- **A name has to be right letter for letter**, capitals included. One that is not in the database
  fails with `ETimeZone`. Old names such as `US/Eastern` are there too.
- **`EDT` and `BST` are not names of zones.** They say what the time is called, and `IST` is what it
  is called in three countries. The library writes them, and reads only the few that old mail has,
  in `parse_rfc5322`. Keep the zone's name.
- **An offset is not a zone either**, but you can have one: `zone_fixed(3600i64)` is always an hour
  ahead of UTC, and `ZONE_UTC` is UTC. Offsets are in seconds and go to 18 hours each way.
- `zone_offset_at` and `zone_is_dst_at` answer about a zone at any moment.

## From a reading to a point in time

In most places, when the clocks change, one hour is skipped and another comes twice. In New York in
2026 the clocks go from 01:59 to 03:00 on 8 March, and from 01:59 back to 01:00 on 1 November. So
half past two on that March night does not happen, and half past one in November happens twice.

You say what you want by the function you call, or by a `ZoneChoice` where a function takes one:

| Function | `ZoneChoice` | A reading that happens twice | A reading that does not happen |
|---|---|---|---|
| `zoned_strict` | `Strict` | fails, and says so | fails, and says so |
| `zoned_earlier` | `Earlier` | the first | moved back by the time skipped |
| `zoned_later` | `Later` | the second | moved forward by the time skipped |
| `zoned_compatible` | `Compatible` | the first | moved forward by the time skipped |

[`examples/clock_changes.npk`](../examples/clock_changes.npk) asks all four about both nights:

<!-- from examples/clock_changes.txt -->
```text
2026-03-08T02:30:00
  Strict      refused: it does not happen
  Earlier     2026-03-08T01:30:00-05:00
  Later       2026-03-08T03:30:00-04:00
  Compatible  2026-03-08T03:30:00-04:00
2026-11-01T01:30:00
  Strict      refused: it happens twice
  Earlier     2026-11-01T01:30:00-04:00
  Later       2026-11-01T01:30:00-05:00
  Compatible  2026-11-01T01:30:00-04:00
```

- **If a person typed the time**, `zoned_strict` lets you ask them which they meant.
- **If a program has to go on**, `zoned_compatible` is what most calendars do. There is no default
  here, because it is a choice about an hour of somebody's day.

`zoned_strict` and the two functions that take a `ZoneChoice`, `zoned_by` and `zoned_add`, take a
`ZoneFault` to fill. It says which of the two it was, `Ambiguous` or `Nonexistent`. It is written
only when the function fails with `ETimeZone`, so look at the error first. They can also fail with
`ETimeValue`, near the calendar's ends.

Clocks do not always change by an hour, nor only for summer. Lord Howe Island changes by half an
hour, and Samoa skipped a whole day in 2011. Ask the library and do not add an hour yourself.

## Adding in a zone

`zoned_add(z, period, choice, @why)` adds the years, months and days by the calendar of the place,
and then the time as it passes. [The model](model.md) has the example, a day against 24 hours.

It takes a `ZoneChoice` since a day later can be a reading that does not happen. **A daily event is
counted from its first time**, as a monthly one is: `n` days from the first, and never a day from
the last. Otherwise the one night that moved 02:30 to 03:30 moves every night after it.

`zoned_until(from, to, unit)` is how long between two readings by the clocks of the first one's
place. `zoned_truncate_to(z, TimeUnit.Day)` is when its day began. That is the first midnight where
the clocks showed two, and where they skipped midnight, the moment they did.

## The tables are in your program

The zone database is compiled in. Your program reads no file and gives the same answer on every
machine. The tables are about a third of a megabyte, and every program that imports the whole
library has them. One that imports only the calendar does not.

It also means that **your program knows what was known when the library was released**. Some
government changes its clocks in most years, often at short notice. `ntime_tzdb_version()` answers
which release it has, such as `2026f`, and a program that cares should log it. To know of a later
change, build again with a later version of the library. [Versions](versions.md) says which that is.

Before a zone's first recorded change, the answer is the oldest offset the database has. That is
most often the sun's time at that place, to the second, and nobody's record of what a clock there
showed. For the last part of 9999 and the first of -9999, a zone's reading can be outside the
calendar, and `zone_at` fails with `ETimeValue`.
