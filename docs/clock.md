# The machine's clock

Everything else in this library gives the same answer to the same question. These five functions ask
the machine, and each has `host_` in its name so that you can find them in a program. Call them at
the edge, and hand what they answer to the rest as an argument. Then the rest can be tested with any
date you like.

## What time is it?

`host_now_utc` is the time now. From [`examples/live/now.npk`](../examples/live/now.npk):

<!-- from examples/live/now.npk -->
```nitpick
Timestamp:now = relay host_now_utc();
relay to_rfc3339(now, page);
drop bytes_extend_str(page, "\n");

ZonedDateTime:here = relay zone_at(now, relay zone_by_name("Asia/Tokyo"));
relay to_rfc3339_offset(now, here.offset_secs => int64, page);
drop bytes_extend_str(page, "\n");

// Today's date is a zone's to say: it is already tomorrow somewhere.
relay to_iso_date(here.civil.date, page);
```

**Today's date depends on where you ask.** There is no function for "today": read the time, choose
the zone, and take the date of the reading.

## How long did it take?

`host_now_instant` reads a clock that only goes forward. From
[`examples/live/stopwatch.npk`](../examples/live/stopwatch.npk):

<!-- from examples/live/stopwatch.npk -->
```nitpick
Instant:start = raw host_now_instant();
int64:answer = raw work();
Duration:took = relay instant_since(raw host_now_instant(), start);
```

`took.ns` is nanoseconds. Do not time things with `host_now_utc`: somebody can set that clock while
you wait.

A time limit is the same thing the other way round. `instant_add` says when to stop, and
`instant_cmp` whether that has come. From
[`examples/live/timeout.npk`](../examples/live/timeout.npk):

<!-- from examples/live/timeout.npk -->
```nitpick
Instant:stop_at = raw instant_add(raw host_now_instant(), raw duration_ms(5i64));
int64:tries = 0i64;
while ((relay instant_cmp(raw host_now_instant(), stop_at)) == Ordering.Less) unbounded {
    tries = tries + 1i64;               // here goes what is tried
}
```

For no limit, leave the limit out. Adding the longest `Duration` there is to a reading stops the
program with `IntOverflow`.

That clock does not count the time a machine spends asleep. `host_now_boot` does. An `Instant`
remembers which of the two it came from, and taking one from the other fails with `ETimeValue`.

`host_clock_res` is the smallest step a clock takes.

## Which zone is the machine in?

`host_system_zone` asks the machine, in this order: the `TZ` variable, where `/etc/localtime` leads,
and `/etc/timezone`. From [`examples/live/here.npk`](../examples/live/here.npk):

<!-- from examples/live/here.npk -->
```nitpick
SystemZone:here = raw host_system_zone();
if (!here.found) {
    drop bytes_extend_str(page, "this machine does not say\n");
    pass NIL;
}
drop bytes_extend_str(page, here.name);

// What the machine calls it is a name, and the table may not have it.
Result<ZoneId>:z = zone_by_name(here.name);
if (z.is_error) { drop bytes_extend_str(page, ", which the table does not have\n"); pass NIL; }
```

It answers a name, and that is all it is: the library's own tables have to have it, so
`zone_by_name` comes next. `here.source` says which of the three it was, and `here.found` is false
when none of them said.

A `TZ` that is set is the answer, whatever is in it, and nothing else is asked. It can be empty, a
path, or a rule such as `GMT0BST`, and `zone_by_name` refuses each of those. A server often says
`Etc/UTC`, or nothing. Ask your user where they are if it matters.

## When the machine refuses

`host_now_utc`, `host_now_boot` and `host_clock_res` can fail with the system's own error, which is
none of this library's three. `host_now_utc` fails with `ETimeValue` where the machine's date is
outside the calendar.
