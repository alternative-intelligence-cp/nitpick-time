# Just enough of the language

This page is for somebody who has not written Nitpick before. It is what the other pages use, and no
more. The whole language is in the compiler's own
[`meta/specs/`](https://github.com/alternative-intelligence-cp/nitpick/tree/main/meta/specs).

Here is a small program of the usual kind. It reads dates from the command line and says what day
each was ([`examples/arguments.npk`](../examples/arguments.npk)). Its `failsafe`, at the end of the
file, is the same as in every program:

<!-- from examples/arguments.npk -->
```nitpick
func:day_named = CivilDate(string:text, Bytes->:page) {
    ParseError:why = ParseError{ at: 0i64, expected: ParseExpect.Digit };
    Result<Parsed>:r = parse_iso_date(string_bytes(text), @why);
    if (r.is_error) {
        drop parse_error_text(why, page);
        fail r.err;
    }
    pass r.value.civil.date;
};
```

<!-- from examples/arguments.npk -->
```nitpick
func:main = int32(cstring[]:argv) {
    Bytes:page = raw bytes_init(256i64);
    int32:code = 0i32;

    // `argv[0]` is the program's own name. `...` stops before the last number.
    for (int64:i in 1i64...argv.len) {
        string:text = string_from_bytes(argv[i].ptr, argv[i].len);
        drop bytes_extend_str(@page, text);
        drop bytes_extend_str(@page, ": ");
        Result<CivilDate>:day = day_named(text, @page);
        if (day.is_error) {
            code = 1i32;
        } else {
            drop weekday_name(raw weekday(day.value), @page);
            drop bytes_extend_str(@page, ", day ");
            drop bytes_put_int(@page, raw day_of_year(day.value));
        }
        drop bytes_extend_str(@page, "\n");
    }

    string:s = raw bytes_take(@page);
    if (sys(1i64, 1i64, s.ptr, s.len).is_error) { code = 2i32; }
    exit code;
};
```

Run as `arguments 2026-09-03 2024-02-29 2026-02-29`, it prints this and exits with 1:

<!-- from examples/arguments.txt -->
```text
2026-09-03: Thursday, day 246
2024-02-29: Thursday, day 60
2026-02-29: expected a real value at byte 8
```

## Names and types

The type comes first, then a colon, then the name: `int64:n = 3i64;`. A function is written the same
way, with what it answers and what it takes:
`func:day_named = CivilDate(string:text, Bytes->:page)`.

- **Numbers carry their type**: `12i64`, `12i32`, `12u8`. Most numbers in this library are `int64`.
  The years, months and days of a `Period` are `int32`.
- **A narrower number has to be widened**, by `=> int64`. The fields of a date are narrow, so it is
  `bytes_put_int(@page, cd.day => int64)`.
- **`NIL`** is the type of no answer.
- **Some ordinary words are taken**: `limit`, `end`, `then`, `result`, `old`, `release` and `move`
  among them. The compiler refuses one as a name, most often with `expected an expression` or
  ``expected `(` ``.

## Calling a function

A function either can fail or is declared `never fails`, and you say which you are dealing with:

| You write | When | It means |
|---|---|---|
| `relay f(x)` | it can fail | the answer. If it fails, this function fails too, with the same error |
| `Result<T>:r = f(x);` | it can fail | keep what came of it. `r.is_error` is asked first, and then `r.value` or `r.err` can be read |
| `raw f(x)` | it never fails | the answer |
| `drop f(x);` | it never fails | call it, and leave the answer |

`relay f(x);` can stand alone on a line too, for a function that answers nothing. `relay` cannot be
used in `main`, which has nobody to hand a failure to.

In a function of your own, `pass x;` answers `x`, and `pass NIL;` answers nothing.
`fail ETimeValue;` fails. Only `main` and `failsafe` can `exit`.

**`failsafe` is where the program stops for what went wrong and was not dealt with.** It names each
error that could get there. [When something fails](failsafe.md) has the list.

## Lending

`@page` lends the thing itself, so that a function can add to it. That function's parameter is
written `Bytes->:page`, and inside it you hand the same thing on as `page`, with no `@`. A list or a
layout is lent the same way. To hand a function the value itself out of something you were lent,
write `<-v`, as in `vec_at(<-v, i)`.

`defer { … }` runs when the function is left, whichever way it is left. It is for giving memory
back.

## Comparing

- Numbers: `==`, `!=`, `<`, `<=`. Errors and the choices of an enum: `==` and `!=`. So
  `r.err == ETimeParse`, and `w == Weekday.Friday`.
- Dates, times, zones and `Period`s: `relay a.eq(b)`. Two `Duration`s are compared by their numbers
  of nanoseconds, `a.ns < b.ns`.
- Which comes first: `(relay a.cmp(b)) == Ordering.Less`. The others are `Ordering.Equal` and
  `Ordering.Greater`. `CivilDate`, `CivilTime`, `CivilDateTime`, `Timestamp`, `Weekday` and `Month`
  have it. For an `Instant` it is `instant_cmp(a, b)`, and two readings in zones are compared by
  their `timestamp`.

## Loops

- `for (int64:i in 0i64...n) { … }` goes from 0 up to, and not including, `n`. With two dots,
  `0i64..n`, it includes `n`.
- `while (n > 0i64) decreases n { … }` says what gets smaller on each turn, which is why the loop
  ends.
- `while (…) unbounded { … }` is for a loop that waits for something, and has no such number.

A `while` of your own can ask for `DecreasesViolated` in your `failsafe`, and adding asks for
`IntOverflow`. A program that imports the whole library names both already.

## Text and printing

There is no `print`. Text is put together in a `Bytes`, and then written out at once:

- `bytes_extend_str(@page, "…")` adds a text, `bytes_put_int(@page, n)` a number, and everything in
  this library that writes a date adds it the same way. A number is not turned into text in any
  other way here.
- `raw bytes_take(@page)` is a copy of it as a `string`. The `Bytes` keeps its text. `bytes_clear`
  empties it, before you use it for something else.
- `sys(1i64, 1i64, s.ptr, s.len)` writes the `string` that `s` holds. `s` has to be your function's
  own: a helper that prints what it is given takes it as `move string:s`.

`string_bytes(text)` is the bytes of a text, which is what the parsers read.
`string_from_bytes(argv[i].ptr, argv[i].len)` makes a text of an argument.
