# When something fails

## Three errors

What can go wrong here is one of three errors:

| Error | It means | Usually |
|---|---|---|
| `ETimeValue` | there is no such date or time, or the answer is outside the calendar. Also an offset, a span or a layout that cannot be what was asked | a number that came from outside: 31 September, month 13 |
| `ETimeParse` | the text is not in its format | a text that came from outside. The `ParseError` says where and what |
| `ETimeZone` | there is no such zone, or its clocks did not show that reading exactly once | a misspelled name, from `zone_by_name`. Or the night the clocks change, where you asked for `Strict`, and then the `ZoneFault` says whether the reading came twice or never |

A function that writes text and fails has written nothing, so you never have half a date. The three
`host_` functions that can fail may also fail with the system's own error, and `ntime_tzdb_version`
with `HeapOom`, where there is no memory.

Deal with them where you call. `relay` hands one to whoever called you, and somewhere above, a
function looks:

<!-- from examples/clock_changes.npk -->
```nitpick
Result<ZonedDateTime>:r = zoned_by(c, z, how, @why);
if (r.is_error) {
    if (why == ZoneFault.Nonexistent) { drop bytes_extend_str(page, "refused: it does not happen"); }
    else if (why == ZoneFault.Ambiguous) { drop bytes_extend_str(page, "refused: it happens twice"); }
    else { fail r.err; }
```

`ParseError` and `ZoneFault` are written for their own error and for no other. A parser that fails
with `ETimeValue` says that no text can be read with this layout, and nothing about the text.

## What stops the program

A failure has to be looked at, or the program does not compile, so most never get further than your
own code. What stops the program is a fault such as a number too large, or you, by
`f(x) ?! ETimeValue`, which takes the answer or stops with that error. Either way it goes through
your `failsafe`, and the compiler makes you name every error that could arrive there. So an import
has a price, in lines. This is the price, for all of the library or for one part of it:

| You import | This library's | The language's, beside the six | In all |
|---|---|---|---|
| nothing | | | 6: `HeapBadRequest`, `HeapOom`, `MachineFault`, `StackExhausted`, `Unreachable`, `WildLeak` |
| `src/lib.npk` | `ETimeValue`, `ETimeParse`, `ETimeZone` | `DecreasesViolated`, `DivByZero`, `DivOverflow`, `IntOverflow`, `LimitViolated`, `OutOfBounds` | 15 |
| `src/cal/cal.npk` | `ETimeValue` | `DivByZero`, `DivOverflow`, `IntOverflow`, `OutOfBounds` | 11 |
| `src/host/host.npk` | `ETimeValue` | `DivByZero`, `DivOverflow`, `IntOverflow`, `OutOfBounds` | 11 |
| `src/span/span.npk` | `ETimeValue` | `DivByZero`, `DivOverflow`, `IntOverflow`, `OutOfBounds` | 11 |
| `src/zone/zone.npk` | `ETimeValue`, `ETimeZone` | `DecreasesViolated`, `DivByZero`, `DivOverflow`, `IntOverflow`, `LimitViolated`, `OutOfBounds` | 14 |
| `src/fmt/fmt.npk` | `ETimeValue`, `ETimeParse`, `ETimeZone` | `DecreasesViolated`, `DivByZero`, `DivOverflow`, `IntOverflow`, `LimitViolated`, `OutOfBounds` | 15 |

**If all you need is the calendar, import the calendar.** With `src/cal/cal.npk` a program names one
of this library's errors and no other. It makes dates, checks them, and knows weekdays and weeks. It
cannot read or write text.

A module gives you its own names and no other's. With `src/span/span.npk` alone you write
`Timestamp`, and have to import `src/cal/cal.npk` as well before you can write `CivilDate`, or
`ETimeValue` in your `failsafe`. To write words and numbers, import `src/core/bytes.npk` too, which
adds `DecreasesViolated` and `LimitViolated`. Every function that writes or reads a date as text is
in `src/fmt/fmt.npk`, which asks for all fifteen. Most programs are better off with `src/lib.npk`.

The errors that are not this library's are the language's own. A program that does nothing at all
names six of them, and adding two numbers brings `IntOverflow`. They are there for arithmetic and
memory that go wrong. `HeapOom` is a machine with no memory left. If your program stops with
another, it is a mistake in the program, or a number from outside that nobody checked, and two of
them most often have a cause you can look for:

- **`WildLeak`** at the end of a run that would have exited with 0: a `Layout` or a `Vec` was not
  given back. See `layout_free` and `vec_free`.
- **`IntOverflow`** in a `duration_` function or `instant_add`: a span longer than 292 years, which
  a `Duration` cannot hold.

The number after `exit` in each line is yours to choose. These pages use one list throughout, so
that a code means the same thing in each.

## The number of errors is a promise

There are three, and from version 1.0 on there will not be a fourth without a new major version. A
fourth is a line that every program using the library has to add before it compiles again.
[Versions](versions.md) has the rest of what is promised.
