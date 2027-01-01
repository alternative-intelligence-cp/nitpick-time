# The model

Most mistakes with dates come from one thing: keeping two different kinds of time in one type.
`ntime` has a type for each kind, and the compiler stops you mixing them. This page is about which
one you want.

## Three kinds of time

| The question | The type | For example |
|---|---|---|
| Which point in time was it? | `Timestamp` | when a message was sent |
| What did a clock or a calendar show? | `CivilDateTime`, `CivilDate`, `CivilTime` | a birthday, an opening hour |
| How long ago did I start this? | `Instant` | a timeout, a stopwatch |

**A `Timestamp` is a point in time.** It is the same point for everybody: seconds and nanoseconds
since the start of 1970 in UTC, and it belongs to no place. Keep one for anything that happened.

**A civil date or time is what somebody reads off a wall or a calendar.** It says nothing about
where. Christmas Day is a `CivilDate`, and it starts at a different point in time in Tokyo and in
New York. Keep one for anything people agree on by the calendar.

**An `Instant` is a reading of a clock that only goes forward.** It does not know what day it is. It
is good for one thing, the time between two readings, and for that it is the right one: nobody can
set it back.

## Turning one into another

- **A point in time to a reading** needs a place. `zone_at(t, zone)` is the reading in a zone, and
  `timestamp_to_utc(t)` the one in UTC. There is always exactly one.
- **A reading to a point in time** needs a place too, and a decision. In most places that change
  their clocks, one hour a year happens twice and one does not happen at all. [Time zones](zones.md)
  shows the four answers you can ask for. For a reading in UTC there is nothing to decide, and it is
  `civil_to_utc(c)`.
- **An `Instant` to a `Timestamp`, or back, is not there.** It does not compile. The machine's date
  can be set, and a network time service moves it. A timeout measured against a clock that can go
  back an hour can last an hour too long, so the library gives you no way to write one by accident.

A `ZonedDateTime` holds a point in time together with its reading in a zone: `z.timestamp`,
`z.civil`, `z.offset_secs` and `z.zone`. The point in time is the truth, and the rest is worked out
from it.

## Two kinds of span

| The question | The type | For example |
|---|---|---|
| How much time? | `Duration` | 90 minutes, 250 milliseconds |
| How far along the calendar? | `Period` | one month, two years and a day |

**A `Duration` is a number of nanoseconds.** It is the language's own type. An hour is always an
hour, so it can be added to a `Timestamp` or to an `Instant`.

**A `Period` is years, months, days and some time.** A month is not a number of nanoseconds: it is
28 to 31 days, and which depends on where you start. So a `Period` can be added to a date, to a
reading, and to a reading in a zone, and adding one to a `Timestamp` does not compile. To add a
month to a point in time, say whose calendar: `zone_at` first, then `zoned_add`.

They differ for a day too. Here is noon in London on the day before its clocks go forward, then a
day later, then 24 hours later ([`examples/tomorrow.npk`](../examples/tomorrow.npk)):

<!-- from examples/tomorrow.npk -->
```nitpick
ZonedDateTime:here = relay zoned_compatible(noon, london);
relay show(here, page);

// A day is what the clocks say: noon again, 23 hours later.
ZoneFault:why = ZoneFault.Unknown;
Period:a_day = raw period_days(1i32);
relay show(relay zoned_add(here, a_day, ZoneChoice.Compatible, @why), page);

// 24 hours are 24 hours, and the clocks show one o'clock.
Period:hours = raw period_from_duration(raw duration_hours(24i64));
relay show(relay zoned_add(here, hours, ZoneChoice.Compatible, @why), page);
```

<!-- from examples/tomorrow.txt -->
```text
2026-03-28T12:00:00+00:00
2026-03-29T12:00:00+01:00
2026-03-29T13:00:00+01:00
```

A day later the clocks show noon again, and 23 hours have passed. After 24 hours they show one
o'clock. Both are right, and they answer two questions. "Remind me at the same time tomorrow" is a
`Period`. "This lasts 24 hours" is a `Duration`.

## Which one do I keep?

- **Something that happened**: a `Timestamp`. Log lines, messages, payments.
- **A day**: a `CivilDate`. Birthdays, holidays, due dates.
- **Something that will happen at a place, by its clocks**: the `CivilDateTime` **and** the zone's
  name, and work out the point in time when you need it. Governments change their clocks at short
  notice. A meeting at nine in Madrid stays at nine when they do, and a point in time worked out
  beforehand does not.
- **How long something takes**: two `Instant`s, and the `Duration` between them.

## How far it goes

The calendar is the Gregorian one, for every year from -9999 to 9999, the same rules all the way.
Year 0 is there, and it is 1 BC. A date outside that, or one that does not exist, is refused when
you try to make it, so a `CivilDate` you hold is always a real date.

Every day has 86 400 seconds: leap seconds are not counted, which is how the machine's own clock has
it. [What is not here](not-here.md) says what follows from that.
