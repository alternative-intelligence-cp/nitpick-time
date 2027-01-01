# Formats

There is a function for each of these standard formats, and a layout of typed parts for everything
else. There are no format strings like `%Y-%m-%d`. [What is not here](not-here.md) says why.

| Format | Looks like | Write | Read |
|---|---|---|---|
| RFC 3339 | `2026-09-03T14:05:00.123Z` | `to_rfc3339`, `to_rfc3339_offset` | `parse_rfc3339`, `parse_rfc3339_lenient` |
| ISO 8601 date | `2026-09-03` | `to_iso_date` | `parse_iso_date` |
| ISO 8601 time | `14:05:00` | `to_iso_time` | `parse_iso_time` |
| ISO 8601 date and time | `2026-09-03T14:05:00` | `to_iso_datetime` | `parse_iso_datetime` |
| ISO 8601 week date | `2026-W36-4` | `to_iso_week_date` | `parse_iso_week_date` |
| ISO 8601 day of the year | `2026-246` | `to_iso_ordinal_date` | `parse_iso_ordinal_date` |
| ISO 8601 expanded date | `+002026-09-03` | `to_iso_date_expanded` | `parse_iso_date_expanded` |
| Email, RFC 5322 | `Thu, 03 Sep 2026 14:05:00 +0000` | `to_rfc5322` | `parse_rfc5322` |
| HTTP | `Thu, 03 Sep 2026 14:05:00 GMT` | `to_http_date` | `parse_http_date` |
| Seconds since 1970 | `1788444300` | `to_unix_secs` | `from_unix_secs` |
| ISO 8601 span | `P1Y2M10DT2H30M` | `period_to_iso` | `period_parse_iso` |

If nobody has told you which to use, use RFC 3339 for a point in time and the ISO 8601 date for a
day.

## Writing

Each one takes the value and the `Bytes` to add to. One that cannot write a value fails and adds
nothing, so a page that is half filled never has half a date in it. For most, that is a year below
0, which has no four digits. Email and HTTP refuse years before 1900.

`to_rfc3339` writes UTC. `to_rfc3339_offset` writes what the clocks somewhere show, and takes how
far they are ahead of UTC in seconds. With a `ZonedDateTime` that is
`to_rfc3339_offset(z.timestamp, z.offset_secs => int64, page)`. The format has no place for the
seconds of an offset, and it fails for a zone that had some, as most did before they kept a standard
time, and Monrovia until 1972. Write such a moment in UTC.

## Reading

A parser takes the bytes of a text, which `string_bytes` gives, and a `ParseError` to fill. It
answers a `Parsed`:

- `p.civil` is the reading, a `CivilDateTime`. `p.has_date` and `p.has_time` say which halves the
  text had.
- `p.has_offset` and `p.offset_secs` are how far ahead of UTC that reading was. For a `Z` or a
  `-00:00`, `p.offset_unknown` is true as well: the point in time is known, and where the writer was
  is not.
- `p.consumed` is how many bytes were read.
- **`parsed_timestamp(p)` is the point in time.** Use it, and not `civil_to_utc(p.civil)`: that one
  compiles, forgets the offset, and is wrong by hours.

From [`examples/rfc3339.npk`](../examples/rfc3339.npk):

<!-- from examples/rfc3339.npk -->
```nitpick
ParseError:why = ParseError{ at: 0i64, expected: ParseExpect.Digit };
Parsed:p = relay parse_rfc3339(string_bytes("2026-09-03T14:05:07.25+01:00"), @why);

// The point in time it names, written in UTC.
Timestamp:t = relay parsed_timestamp(p);
relay to_rfc3339(t, page);
drop bytes_extend_str(page, "\n");

// The same point, as a clock nine hours ahead of UTC shows it.
relay to_rfc3339_offset(t, 9i64 * 3600i64, page);
drop bytes_extend_str(page, "\n");

// A space where the `T` stands: `parse_rfc3339` refuses it, and this one does not.
Parsed:loose = relay parse_rfc3339_lenient(string_bytes("2026-09-03 13:05:07Z"), @why);
relay to_rfc3339(relay parsed_timestamp(loose), page);
```

<!-- from examples/rfc3339.txt -->
```text
2026-09-03T13:05:07.250Z
2026-09-03T22:05:07.250+09:00
2026-09-03T13:05:07Z
```

Parsers are strict: a text is in the format, whole, or it is refused. `parse_rfc3339_lenient` lets
two things pass that people do write: a space where the `T` stands, and no offset at all. With no
offset, `has_offset` is false and `parsed_timestamp` refuses, since nothing says where the clock
was. If you know the zone, give `p.civil` to one of the four functions of [Time zones](zones.md).

The ISO 8601 functions ask for the separators and the seconds, and read no offset. For `20260903`,
or for the `2026-09-03T14:05` that a form in a browser sends, make a layout. RFC 3339 texts are
refused for an offset past 18 hours, and for a fraction finer than a nanosecond, unless what is past
that is 0. Unix seconds are a whole number of seconds and nothing else, so a text in milliseconds
reads as a date far away or is refused.

Two readings are not what the digits say. A second of 60, which a leap second has, reads as 59, and
`p.folded_leap` is true. Nothing checks that there was a leap second then. In ISO 8601 and in a
layout, `24:00:00` reads as the start of the next day, or as `00:00:00` where the text has no date,
and `p.folded_hour24` is true. The other formats refuse it.

## What was wrong with a text

`parse_error_text` puts it in words, and `why.at` is the byte where it was, counted from 0. From
[`examples/parse_errors.npk`](../examples/parse_errors.npk):

<!-- from examples/parse_errors.npk -->
```nitpick
func:one = NIL(string:text, Bytes->:page) {
    drop bytes_extend_str(page, text);
    drop bytes_extend_str(page, ": ");
    ParseError:why = ParseError{ at: 0i64, expected: ParseExpect.Digit };
    Result<Parsed>:r = parse_rfc3339(string_bytes(text), @why);
    if (r.is_error) { drop parse_error_text(why, page); }
    else { drop bytes_extend_str(page, "read"); }
    drop bytes_extend_str(page, "\n");
    pass NIL;
};
```

<!-- from examples/parse_errors.txt -->
```text
2026-09-03T14:05:07Z: read
2026-09-03: expected the T before the time at byte 10
2026-09-31T14:05:07Z: expected a real value at byte 8
2026-09-03T14:05:07: expected a sign or a zone at byte 19
2026/09/03T14:05:07Z: expected a separator at byte 4
```

## The other formats

Each has an example, short enough to copy from:

- **ISO 8601**, [`examples/iso8601.npk`](../examples/iso8601.npk). The expanded form is for years
  below 0. It can write any year, and it is only for where both sides have agreed on it.
- **Email**, [`examples/rfc5322.npk`](../examples/rfc5322.npk). The old forms that mail still has
  are read, such as a year of two digits, and a zone by name, if it is one of the few the standard
  lists: `GMT`, `UT` and the American ones, such as `EST`. Any other is refused, `UTC` and `CET`
  among them.
- **HTTP**, [`examples/http_date.npk`](../examples/http_date.npk). One form is written, and all
  three that the standard has are read. One of them has a year of two digits, and the function takes
  the time now to know which century it means.
- **Seconds since 1970**, [`examples/unix_seconds.npk`](../examples/unix_seconds.npk).
- **Spans**, [`examples/period_text.npk`](../examples/period_text.npk).

## A format of your own

A `Layout` is a list of parts, and the same one writes and reads. From
[`examples/layout.npk`](../examples/layout.npk):

<!-- from examples/layout.npk -->
```nitpick
Layout:l = raw layout_new();
defer { drop layout_free(move(l)); }        // on every way out, a failure included
drop layout_push(@l, FmtPart.Day);
drop layout_lit(@l, " ");
drop layout_push(@l, FmtPart.MonthName);
drop layout_lit(@l, " ");
drop layout_push(@l, FmtPart.Year4);
drop layout_lit(@l, ", ");
drop layout_push(@l, FmtPart.Hour12);
drop layout_lit(@l, ":");
drop layout_push(@l, FmtPart.Minute2);
drop layout_lit(@l, " ");
drop layout_push(@l, FmtPart.AmPmSmall);

CivilDateTime:c = CivilDateTime{ date: relay civil_date(2026i64, 9i64, 3i64),
                                 time: relay civil_time(14i64, 5i64, 0i64, 0i64) };
relay format_with(c, @l, page);
drop bytes_extend_str(page, "\n");

ParseError:why = ParseError{ at: 0i64, expected: ParseExpect.Digit };
Parsed:p = relay parse_with(string_bytes("25 December 2026, 12:30 am"), @l, @why);
relay to_iso_datetime(p.civil, page);
```

<!-- from examples/layout.txt -->
```text
3 September 2026, 2:05 pm
2026-12-25T00:30:00
```

`layout_lit` is the text in between. The parts:

| | Parts |
|---|---|
| Year | `Year4`, `YearShort2` (`26`), `YearExpanded` (`+002026`) |
| Month | `Month` (`9`), `Month2` (`09`), `MonthName`, `MonthAbbr` (`Sep`) |
| Day | `Day` (`3`), `Day2` (`03`), `DaySpace2` (a space and a 3) |
| Hour | `Hour24` (`9`), `Hour24_2` (`09`), `Hour12`, `Hour12_2`, `AmPm` (`PM`), `AmPmSmall` (`pm`) |
| Minute, second | `Minute2`, `Second2` |
| Fraction | `Nanos3`, `Nanos6`, `Nanos9`, digits alone, so put a `.` in front. Or `NanosAuto`, which writes the point too, and nothing for a whole second, and is for writing only |
| Weekday | `WeekdayName`, `WeekdayAbbr` (`Thu`), `WeekdayIsoNum` (`4`) |
| Week, day of the year | `IsoWeekYear4`, `IsoWeek2`, `DayOfYear3` |
| Offset | `OffsetColon` (`+01:00`), `OffsetCompact` (`+0100`), `OffsetOrZ` |
| Zone | `ZoneAbbr` (`BST`), `ZoneName` (`Europe/London`), for writing only |
| Seconds since 1970 | `UnixSecs` |

- **Write with** `format_with` for a reading, `format_with_offset` for one whose offset you know,
  and `format_zoned` for one in a zone. A layout with an offset or `UnixSecs` in it needs one of the
  last two, and one with `ZoneAbbr` or `ZoneName` needs the last.
- **In a helper**, take it as `Layout->:l`, call the helper with `@l`, and hand it on inside as `l`.
- **Give it back** with `layout_free`, once. Written in a `defer` right after `layout_new`, it runs
  on every way out. A program that forgets, and would have exited with 0, stops with its `WildLeak`
  code instead, 96 in these examples. One that exits with another code says nothing.
- **Building one never fails, and can spoil it.** An empty text, one of more than 128 bytes, and
  more than 128 parts are not added, and nothing can be written or read by the layout after that.
- **Ask `layout_validate` once** if you mean to read with it. Some layouts can be written and not
  read: one with part of a date, such as a day and a month with no year, or a year of two digits;
  one with part of a time, such as minutes with no hour; `Hour12` with no AM or PM; two numbers that
  have no fixed width with only digits between them, such as `Day` right before `Month`; and any
  part that is for writing only. A time alone can be read. `parse_with` refuses a layout that cannot
  be read with `ETimeValue`, since the text is not at fault.
- **Names are English**, `September` and `Thursday`, and are read with the same capitals.
  `month_name` and `weekday_name` write one alone.
