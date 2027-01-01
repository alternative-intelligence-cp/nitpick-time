# Dates and spans

None of this needs a clock or a zone. The same question always has the same answer.

## Questions about one date

`civil_date(year, month, day)` makes a date, and refuses one that does not exist. From
[`examples/calendar.npk`](../examples/calendar.npk):

<!-- from examples/calendar.npk -->
```nitpick
CivilDate:cd = relay civil_date(2026i64, 12i64, 31i64);

drop weekday_name(raw weekday(cd), page);
drop bytes_extend_str(page, "\n");
drop say("day of the year: ", raw day_of_year(cd), page);
drop say("ISO week: ", raw iso_week_number(cd), page);
drop say("of the ISO year: ", raw iso_week_year(cd), page);
drop say("days in February 2028: ", relay days_in_month(2028i64, 2i64), page);

// A date is a day number too, so the days between two are a subtraction.
CivilDate:from = relay civil_date(2026i64, 9i64, 3i64);
drop say("days from 3 September: ", (raw date_to_days(cd)) - (raw date_to_days(from)), page);

// A date there is none of is refused where it would be made.
if (civil_date(2026i64, 2i64, 29i64).is_error) {
    drop bytes_extend_str(page, "2026 has no 29 February\n");
```

<!-- from examples/calendar.txt -->
```text
Thursday
day of the year: 365
ISO week: 53
of the ISO year: 2026
days in February 2028: 29
days from 3 September: 119
2026 has no 29 February
```

`say` is a few lines of the example that write a name and a number. The questions are the calendar's
own. The writing is not, so this program imports the whole library, as every example does.

- **Weekdays** are an enum, `Weekday.Monday` to `Weekday.Sunday`. As numbers, `weekday_number` of a
  `Weekday` and `iso_weekday` of a date are both 1 for Monday to 7 for Sunday.
  `weekday_number_sunday_first` is 0 for Sunday to 6 for Saturday.
- **The ISO week's year is not always the date's.** 31 December 2012 is in week 1 of 2013. Print the
  week beside `iso_week_year`, and never beside `cd.year`.
- **The fields can be read**: `cd.year`, `cd.month`, `cd.day`. They cannot be written, since a date
  with its month changed may not exist. Make a new one.

## Adding

`date_add(date, period)` adds the years, then the months, then the days, and is on a real date after
each. From [`examples/months.npk`](../examples/months.npk):

<!-- from examples/months.npk -->
```nitpick
CivilDate:first = relay civil_date(2026i64, 1i64, 31i64);
Period:month = raw period_months(1i32);

// From the first date: n months, and not n times a month.
int64:n = 0i64;
while (n < 4i64) decreases 4i64 - n {
    relay to_iso_date(relay date_add(first, relay period_times(month, n)), page);
    drop bytes_extend_str(page, " ");
    n = n + 1i64;
}
drop bytes_extend_str(page, "\n");

// From the one before: February's 28 is remembered ever after. This is the mistake.
CivilDate:cd = first;
n = 0i64;
while (n < 4i64) decreases 4i64 - n {
    relay to_iso_date(cd, page);
    drop bytes_extend_str(page, " ");
    cd = relay date_add(cd, month);
    n = n + 1i64;
}
drop bytes_extend_str(page, "\n");

// And a month back from where a month led is not always where it started.
relay to_iso_date(relay date_add(relay date_add(first, month), relay period_neg(month)), page);
```

<!-- from examples/months.txt -->
```text
2026-01-31 2026-02-28 2026-03-31 2026-04-30 
2026-01-31 2026-02-28 2026-03-28 2026-04-28 
2026-01-28
```

Three rules are at work here. They surprise people in every library that has dates, so it is better
to meet them on this page:

1. **Where a month has no such day, its last day is taken.** 31 January and a month is 28 February,
   or 29 in a leap year. So is somebody's birthday who was born on 29 February: 28 February in most
   years. Where the law or the person says 1 March, your program has to.
2. **So adding a month twice is not adding two months.** The second line above goes wrong in March
   and stays wrong. Count a monthly series from its first date: the first and `n` months, which is
   what `period_times` is for.
3. **And taking a month away does not always undo adding one.** 31 January and a month is 28
   February. A month before that is 28 January.

A day is always a whole day, and adding days never does any of this.

Make a span with `period_years`, `period_months` and `period_days`, or write its parts:
`Period{ years: 1i32, months: 6i32, days: 0i32, ns: 0i64 }`. `ns` is time in nanoseconds, and
`period_from_duration` makes a span of it. A date has no time of day to add that to, so `date_add`
refuses a span with time in it. `civil_add` takes a reading and adds all of it.

**Adding time to a point in time** is `timestamp_add(t, duration)`, with a `Duration` from
`duration_mins`, `duration_hours`, `duration_days` or `duration_weeks`, or from the language's own
`duration_ms` and `duration_ns`. There, a day is 24 hours.

## How long between

From [`examples/between.npk`](../examples/between.npk). Each answer is written as ISO 8601 writes a
span, where `P30M5D` is 30 months and 5 days:

<!-- from examples/between.npk -->
```nitpick
CivilDate:born = relay civil_date(2024i64, 2i64, 29i64);
CivilDate:today = relay civil_date(2026i64, 9i64, 3i64);

// The same stretch three ways, each in the order from, to. The text is ISO 8601's.
drop period_to_iso(raw date_until(born, today, DateUnit.Days), page);
drop bytes_extend_str(page, "\n");
drop period_to_iso(raw date_until(born, today, DateUnit.Months), page);
drop bytes_extend_str(page, "\n");
drop period_to_iso(raw period_between(born, today), page);
drop bytes_extend_str(page, "\n");

// Between two points in time, `timestamp_since` is a subtraction: the later comes first.
Timestamp:a = relay timestamp_of(1788440707i64, 0i64);
Timestamp:b = relay timestamp_add(a, raw duration_mins(90i64));
drop period_to_iso(raw period_from_duration(relay timestamp_since(b, a)), page);
```

<!-- from examples/between.txt -->
```text
P917D
P30M5D
P2Y6M6D
PT1H30M
```

- `date_until(from, to, unit)` counts in the unit you name, and the days left over. What it answers,
  added to the first date, gives the second.
- `period_between(from, to)` is years, then months, then days. From a 29 February, and from no other
  day, it can be a day or a month more than `date_until` in months has, as above, 6 and 5: two years
  after 29 February is 28 February, and the months are counted from there. For an age as most people
  and programs count it, use `DateUnit.Months`, and twelve of them are a year.
- `civil_until` and `timestamp_until` do the same with a time of day, and `zoned_until` by the
  clocks of a place.

**Mind the order.** Every `_until`, and `period_between`, takes from and then to. The two `_since`
functions are a subtraction, and take the later first. The compiler cannot catch a swap, since both
are of one type: a `_since` then answers below zero, and an `_until` a span that goes back.

## Rounding

From [`examples/rounding.npk`](../examples/rounding.npk), starting at 23:45:30:

<!-- from examples/rounding.npk -->
```nitpick
relay to_iso_datetime(relay civil_round_to(c, TimeUnit.Hour), page);
drop bytes_extend_str(page, "\n");
relay to_iso_datetime(raw civil_truncate_to(c, TimeUnit.Hour), page);
drop bytes_extend_str(page, "\n");

// Half way goes to the later. Another rule is `civil_round_by`'s to take.
relay to_iso_datetime(relay civil_round_to(c, TimeUnit.Minute), page);
drop bytes_extend_str(page, "\n");
relay to_iso_datetime(relay civil_round_by(c, TimeUnit.Minute, RoundMode.Floor), page);
```

<!-- from examples/rounding.txt -->
```text
2026-09-04T00:00:00
2026-09-03T23:00:00
2026-09-03T23:46:00
2026-09-03T23:45:00
```

`_truncate_to` cuts, and `_round_to` goes to the nearest, and from half way to the later.
`_round_by` takes the rule as well: `HalfUp` is that one, `HalfEven` goes from half way to the even
one, counted from the start of the day, `Floor` and `Trunc` always go back, and `Ceil` always
forward. Each comes for a reading (`civil_`), a point in time (`timestamp_`, by UTC's clocks) and a
reading in a zone (`zoned_`). The units go from `TimeUnit.Nanosecond` to `TimeUnit.Day`. Rounding to
a month does not compile: months are not one length, so there is no fair half way.

## Keeping many

[`examples/list.npk`](../examples/list.npk) puts dates in a list and sorts them. `Vec` is the
library's list. Its memory is yours to give back, once, with `vec_free`, and a `defer` right after
`vec_init` does it on every way out:

<!-- from examples/list.npk -->
```nitpick
Vec<CivilDate>:days = raw vec_init::<CivilDate>(4i64);
defer { drop vec_free(@days); }             // on every way out, a failure included
relay filled(@days);
relay sorted(@days);

int64:n = days.count;
for (int64:i in 0i64...n) {
    relay to_iso_date(raw vec_at(days, i), page);
    drop bytes_extend_str(page, "\n");
}
pass NIL;
```

Putting one in is `vec_push`, and this is how two are compared and changed round, in a function that
was lent the list:

<!-- from examples/list.npk -->
```nitpick
CivilDate:before = raw vec_at(<-days, j - 1i64);
CivilDate:here = raw vec_at(<-days, j);
if ((relay here.cmp(before)) == Ordering.Less) {
    drop vec_set(days, j - 1i64, here);
    drop vec_set(days, j, before);
```
