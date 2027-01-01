# Formatting and parsing

How a time becomes text and back. The shape of this is decided by a language
decision rather than by taste, and the decision is worth reading before the
API: **there is no format-specifier language in this ecosystem, and `strftime`
is not merely absent but against the grain.**

---

## 1. Why there is no `%Y-%m-%d`

D-053 removed `printf`, `scanf` and every relative from the language. Its
reasoning transfers to `strftime` exactly:

> A format string fuses three things into one literal. `"%-8.2f"` is at once
> the output text, the layout instruction, and a type assertion about an
> argument sitting elsewhere in the call. Every format defect found while
> porting `libn` is that fusion coming apart.

D-053 went further and explicitly **rejected adding format specifiers to
string interpolation** (`&{x:>8.2}`) — "it would reintroduce a second
mini-language, with its own grammar, its own diagnostics, and its own
conformance surface … purely to save characters."

**Rule F-1 (TM-009).** `ntime` offers no format string, no `strftime`, no
`strptime`, and no function that takes a pattern as text and interprets it at
run time. A reader arriving from C or Python will look for one; §2 and §3 are
what they get instead, and this section is why.

---

## 2. Named functions for the named formats

**Rule F-2.** Every format with a standard gets a named function, in both
directions. These cover essentially all real use and none of them needs a
pattern:

| Format | Emit | Parse |
|---|---|---|
| RFC 3339 (`2026-09-03T14:05:00.123Z`) | `to_rfc3339`, `to_rfc3339_offset` | `parse_rfc3339`, `parse_rfc3339_lenient`, `parse_rfc3339_prefix` |
| ISO 8601 date (`2026-09-03`) | `to_iso_date` | `parse_iso_date` |
| ISO 8601 expanded date (`+002026-09-03`) | `to_iso_date_expanded` | `parse_iso_date_expanded` |
| ISO 8601 time (`14:05:00.123`) | `to_iso_time` | `parse_iso_time` |
| ISO 8601 datetime | `to_iso_datetime` | `parse_iso_datetime` |
| ISO 8601 week date (`2026-W36-4`) | `to_iso_week_date` | `parse_iso_week_date` |
| ISO 8601 ordinal date (`2026-246`) | `to_iso_ordinal_date` | `parse_iso_ordinal_date` |
| RFC 5322 email (`Thu, 03 Sep 2026 14:05:00 +0000`) | `to_rfc5322` | `parse_rfc5322` |
| HTTP-date / IMF-fixdate (RFC 9110) | `to_http_date` | `parse_http_date` |
| Unix seconds | `to_unix_secs` | `from_unix_secs` |
| ISO 8601 duration (`P1Y2M3DT4H5M6S`) | `period_to_iso` | `period_parse_iso` |

An emitter takes the value, then the offset where it has one, then the sink, `Bytes->`. A
parser takes the text, `fixed uint8[]`, and last `ParseError->` (F-15), and answers a `Parsed`
(F-13); `parse_http_date` takes between them a `Timestamp` for now, to place a year of two digits.
`period_parse_iso` answers a `Period`.

**Each named parser but `parse_rfc5322` asks for a time at full length: its seconds are not left out.** ISO 8601 lets
a writer stop at the minutes, and a form in a browser sends `2026-09-03T14:05`. A layout of five
parts and the marks between them reads that (F-7: what is not there is zero).

**Rule F-3 — each emitter is total over the values its format can express, and
refuses the rest.** RFC 3339 has no spelling for a negative year or a year
above 9999, so `to_rfc3339` on one fails `ETimeValue` rather than
inventing `-0001-...`. The expanded form (`+002026-09-03`) has a function of its
own, `to_iso_date_expanded`, and `to_iso_date` never writes it,
because ISO 8601 says that form requires agreement between the parties and a
function name is where that agreement is recorded.

**A call that refuses has written nothing** (TM-278): whatever can be refused is
asked before the first byte, so a sink that was being filled with many rows never
holds half of one.

| The emitter | Refuses |
|---|---|
| `to_rfc3339`, `to_iso_date`, `to_iso_datetime`, `to_iso_ordinal_date` | a year outside 0 … 9999 |
| `to_rfc3339_offset` | the same, of the **local** year; an offset outside ±18:00 or with seconds; a local reading outside the calendar's range |
| `to_rfc5322` | the same offsets and readings, and a local year before 1900, which RFC 5322 §3.3 asks for in words |
| `to_http_date` | a year before 1900: RFC 9110 §5.6.7 gives its year RFC 5322's meaning |
| `to_iso_week_date` | a **week-year** outside 0 … 9999 |
| `to_iso_date_expanded`, `to_iso_time`, `to_unix_secs`, `period_to_iso` | nothing: each is total |

**An offset with seconds has no place in a named format or in an offset part.** `zone_name` writes a
fixed zone's, `-04:56:02`, and so do `ZoneName` and `ZoneAbbr` in a layout. New York's clocks were 4 hours 56 minutes and 2 seconds behind until 1883. A
program that has to write such a moment writes it in UTC.

**A span is written as ISO 8601's duration, with a sign where it goes back** (cycle 0.7, TM-304):
`P1Y2M3DT4H5M6S`; `-P1M2D` where every part does, and `P1M-2D` where one does and another does not;
`PT0S` for none. Its time is in hours, minutes and seconds, and the hours go past 24, since a day is
not a number of them. `period_parse_iso` reads each of those, and weeks (`P2W` is fourteen days; beside other parts, as `P1M2W`, they are ISO 8601-2's, as the signs are),
zeros in front of a number, a plus in front of the whole, which changes nothing, and a comma for
the point. A fraction is read at the seconds and at no
other part.

*(Amended at cycle 0.4.1. Until then the rule said that an emitter refuses, and
not what the sink held afterwards, and named RFC 3339's year range alone. F-2's
table gave RFC 5322's example the wrong day of the week, `Wed`.)*

**How the named formats are spelled where their standards leave a choice**
(TM-279). An expanded year is a sign, always, and six digits: `+002026-09-03`. A
local offset known to be zero is `+00:00`, `+0000` in an email's date, and
`-00:00` is never written. **`to_rfc3339` ends in `Z`**, which since RFC 9557 says
that the local offset is not known, and that is all a `Timestamp` can say; a
caller that knows the offset is zero writes `to_rfc3339_offset(t, 0i64, sink)`. An
HTTP-date is IMF-fixdate, the one form RFC 9110 lets a sender write. An email's
date, an HTTP-date and Unix seconds have no place for a fraction, and it is cut.

---

## 3. The typed layout, for everything else

**Rule F-4.** A custom layout is a **value**, not a string:

```nitpick
pub enum:FmtPart = {
    Literal(uint16);        // the byte offset of its entry in the layout's own text pool
    Year4; YearExpanded; YearShort2;
    Month2; MonthName; MonthAbbr;
    Day2; DaySpace2;
    Hour24_2; Hour12_2; AmPm;
    Minute2; Second2;
    Nanos3; Nanos6; Nanos9; NanosAuto;
    WeekdayName; WeekdayAbbr; WeekdayIsoNum;
    DayOfYear3; IsoWeekYear4; IsoWeek2;
    OffsetColon; OffsetCompact; OffsetOrZ;
    ZoneAbbr; ZoneName;
    UnixSecs;
    Month; Day; Hour24; Hour12; AmPmSmall;      // 9, 3, 14, 2, pm: no zero in front
};

pub struct:Layout = { hidden Vec<FmtPart>:parts; hidden Bytes:pool; hidden bool:refused; };
```

Built in code:

```nitpick
Layout:l = raw layout_new();
drop layout_push(@l, FmtPart.Year4);
drop layout_lit(@l, "-");
drop layout_push(@l, FmtPart.Month2);
```

Asked once whether it can parse, `raw layout_validate(@l)` (F-7), and released
once when it is done with, `drop layout_free(move(l));`.

**A function that can leave early releases its layout in a `defer`**, written right after
`layout_new` (cycle 0.7.4):

```nitpick
Layout:l = raw layout_new();
defer { drop layout_free(move(l)); }
```

One `relay` between `layout_new` and a `layout_free` at the end leaves the layout behind when it
fails. The program then stops with 96 although what it printed was right, and only where an input was
bad, so a test with good input does not show it.

**A part whose name ends in 2, 3, 4, 6 or 9 has that width, except that `Hour12` and `Hour24` say
which clock** (TM-310): `Day2` writes `03`, `DaySpace2` a space and a 3, `Hour24_2` two digits.
`Month`, `Day`, `Hour24` and `Hour12` are written as they come, `3`. With them and `AmPmSmall`, `3 September 2026, 2:05 pm` is `Day`, `MonthName`, `Year4`, `Hour12`, `Minute2` and
`AmPmSmall`, with what stands between. Read back, `Month`, `Day`, `Hour24` and `Hour12` take one
digit or two and no zero in front.

- **The three fields are `hidden`** (TM-272). A consumer reads, writes and builds
  none of them, and moves or lends a layout, never copies one.
- **A `Literal` holds a byte offset** (TM-273): of an entry of `pool`, one length
  byte, 1 to `NTIME_PARSE_MAX`, and then the literal's bytes. A layout holds at
  most `NTIME_PARSE_MAX` parts, so the pool ends by 16 512 bytes, and every offset
  fits its `uint16`.
- **Building a layout never fails** (TM-274). A step it cannot take appends
  nothing and is kept in `refused`: a `Literal` pushed by hand, a part or a literal
  past the bound on parts, an empty literal, and one longer than
  `NTIME_PARSE_MAX` bytes. **A layout that refused a step is refused by whoever
  reads it**: the formatter refuses one whose `refused` is set, and the parser one
  for which `layout_validate` answers false, each with a test of that branch.
- **A layout is released by `layout_free`, once** (TM-276). It takes the layout by
  `move`, so a second free, or any use after one, does not compile,
  `NITPICK-MOVE-001`. One never released exits 96, `WildLeak`.

*(Amended at cycle 0.4.0. Until then the fields carried no qualifier and there was
no `refused`, the comment on `Literal` said "index into the layout's own text
pool" and not which index, and nothing here named a release. The example read
`Layout:l = layout_new();`, which the compiler refuses: the call's result is
unwrapped by `raw`.)*

**Rule F-5 (TM-023) — this is not a mini-language, and the distinction is
exact.**
`FmtPart` is an enum the type checker sees; a bad layout is a bad program, not
a bad string. There is **no** `layout_from_pattern("%Y-%m-%d")` and there never
will be — that function is the mini-language, and adding it later would
reintroduce everything F-1 removed.

**Rule F-6 — one layout drives both directions.** `format_with(dt, layout)`
and `parse_with(text, layout)` read the same value, so a format and its parser
cannot drift. This is the round-trip gate's foundation (`TESTING.md` §4).

**Three functions write a layout** (TM-277; two until cycle 0.6), by F-14's rule that a
difference which matters is a name and never a flag:

- `format_with(CivilDateTime, Layout->, Bytes->)` writes a wall reading. It has no
  offset to give, so a layout that asks for one, or for `UnixSecs`, is refused: a
  reading with no offset is not a point in time (`TIME_MODEL.md` M-9).
- `format_with_offset(CivilDateTime, int64:offset_secs, Layout->, Bytes->)` writes
  the reading a clock `offset_secs` ahead of UTC shows. It refuses an offset outside
  ±18:00, whether or not the layout writes one.
- `format_zoned(ZonedDateTime, Layout->, Bytes->)` writes a reading in a zone, and is the one
  that can write `ZoneAbbr` and `ZoneName` (TM-296): `BST` and `Europe/London`. For a fixed
  offset both are the offset, `+05:30`, or `UTC`.

All three refuse a layout that refused a step (F-4), and a part the reading has no
spelling for, before they write anything (F-3): a four-digit or two-digit year, or
a week-year, outside 0 … 9999; an offset part when the offset has seconds;
`UnixSecs` outside the calendar's range; and, in the first two functions, `ZoneAbbr` and
`ZoneName`, since an offset is not a zone. `OffsetOrZ` is `Z` at zero.

**A layout can write less than it takes to read it back.** One with `UnixSecs` beside any
part of a date or a time, and no offset part, writes a reading at any offset and never
says which. With no offset given, Unix seconds are read as UTC, so such a text reads back
when the offset was 0. Otherwise it is refused if a part differs in UTC; and if none does,
it is read as the same instant at offset 0, which is another reading. A layout that is to
go both ways names its offset.

**Rule F-7 — a layout to parse with is checked when it is built, and the parser
refuses one that fails.** `layout_validate`
answers whether the parts can parse unambiguously. **No two variable-width numbers
may stand with only digit-matching parts between them**, or with nothing between
them: a fixed-width number matches digits, and so does a literal made only of
digits. `UnixSecs`, `Month2`, `UnixSecs` over `1111111` is 1, 11, 1111 and is 11,
11, 111. And `NanosAuto` cannot
appear in a parsing layout. The code that builds a layout to parse with asks once,
when its last part is in. The answer stops nothing by itself: **the parser refuses
a layout it is false for**, whether or not anybody asked. The formatter refuses
a layout that refused a step (F-4); failing for its parts alone, as one holding
`NanosAuto` does, is no reason for it to refuse.

**`layout_validate` is the whole question, and the parser asks it on every call**
(TM-285, cycle 0.4.2): whatever it is true of, `parse_with` reads by, as far as a text of 128 bytes
goes (F-16), and where it is
false `parse_with` fails `ETimeValue`, the layout's fault and not the text's. So it is
false, too, for a layout that says **part** of a date or of a time. A date is a year, a
month and a day; a year and a day of it; or a week-year, a week and a weekday. A time
is an hour, with `AmPm` or `AmPmSmall` when it is an hour of twelve; then minutes, seconds and a
fraction may follow, each after the one before it, and what is not there is zero.
`UnixSecs` is both. It is false for a layout with `ZoneAbbr` or `ZoneName`, which are written
and not read: an abbreviation names no one zone, and a program asks `zone_by_name` about a
name itself (TM-296). And it is false for one where `DaySpace2` follows `UnixSecs`, `Month`, `Day`, `Hour24` or `Hour12`
with only digits between them. Some layouts that refuses could be read one way only, as `Month` and
`DaySpace2` alone could: a literal between the two is what to write (TM-310).

**What a part says again has to agree.** A weekday beside a date, a two-digit year
beside a whole one, or Unix seconds beside either is held to the date and time the text
gives, and a text that denies itself is refused.

*(Amended at cycle 0.4.0, TM-275. Until then this rule named only two **adjacent**
variable-width parts "with no literal between them". It ended "refused at
construction rather than at every use" until 2026-12-31. Building a layout never fails (TM-274), so
the refusal is the parser's. `layout_validate = bool(Layout->:l) never fails`. The
variable-width numbers are `YearExpanded` and
`UnixSecs`, and since cycle 0.7.4 `Month`, `Day`, `Hour24` and `Hour12`; `NanosAuto` is a third kind, refused wherever it stands. A literal with any
byte that is no digit separates two of them, and so does a part that is no number.
**One** such number may have digits on either side of it: its width is what they
leave. It answers false for a layout that refused a step too, F-4's `refused`.)*

---

## 4. Locale

**Rule F-8 (TM-024) — `ntime` has no locale, and month and weekday names are
English.**
`MonthName` yields `January`; `WeekdayAbbr` yields `Mon`.

*Reasoning:* localisation is a data problem the size of the tzdb with no
canonical source, it varies by more than language (calendars, numerals,
ordering), and getting it half-right is worse than not having it. A program
that needs localised names supplies its own table and formats the numeric parts
with `ntime`. *(Cycle 0.7.4: `month_name(int64, Bytes->)` and `weekday_name(Weekday, Bytes->)` write
one name and need no layout. `month_name` fails `ETimeValue` outside 1 to 12.)*

**Rule F-9 — the names that appear in the standard formats are not locale.**
RFC 5322 and HTTP-date mandate English abbreviations; those are protocol
constants and are emitted as such.

---

## 5. Emission

**Rule F-10 — every emitter writes into a caller-supplied `Bytes`**, and the
`string`-returning form is a thin wrapper over it. Formatting a million rows
should allocate once, not a million times — the compiler measured exactly the
opposite shape as quadratic in `npkg`'s first full run.

**The wrapper is the caller's to write, and the library has none** (TM-281, cycle
0.4.1). It is three lines: fill a local `Bytes`, call the emitter, and `pass raw
bytes_take(@sink);`, which `tests/unit/format_as_string.npk` runs. The library can
add one later without a major version, and could not take one away.

**Rule F-11 — no emitter allocates per field.** Numbers are written by an
allocation-free decimal writer into a stack array and appended, the same
`bytes_put_uint` that `src/core/bytes.npk` provides. *(Held on every run since cycle
0.4.1, TM-280: `check_emitters_allocate_nothing` follows every call a function of
`fmt` makes in the library's emission, and the one way it finds to new memory,
outside a layout's builders, is the growth of a `Bytes`, `bytes_reserve`. A fixed-width number is written by `fmt`'s own
`put_digits`, the same shape: `bytes_put_uint` writes no leading zeros.)*

**Rule F-12 — fractional seconds:** `NanosAuto` emits the shortest
representation that round-trips — nothing when `nanos == 0`, otherwise 3, 6 or
9 digits, choosing the shortest that loses nothing. `Nanos3`/`6`/`9` emit
exactly that many, truncating rather than rounding, because rounding a
timestamp during *display* would make the printed value a different instant.
*(Cycle 0.4.1, TM-279: `NanosAuto` is the decimal point **and** the digits, and
nothing at all for a whole second; `Nanos3`/`6`/`9` are the digits alone, after
whatever literal the layout puts before them.)*

---

## 6. Parsing

**Rule F-13 — every parser returns a `Parsed` record, not a bare value:**

```nitpick
pub struct:Parsed = {                                // every field `sealed`
    CivilDateTime:civil;
    bool:has_date;   bool:has_time;                  // which halves the text held
    bool:has_offset; int32:offset_secs;
    bool:offset_unknown;   // `Z`, `-00:00`: the local offset is not known
    bool:folded_leap;      // input said :60          (M-13)
    bool:folded_hour24;    // input said 24:00:00     (C-9)
    int64:consumed;        // bytes consumed
};
```

*(`has_date`, `has_time` and `offset_unknown` since cycle 0.4.2, TM-282. Without a date
`civil`'s is 1970-01-01, and without a time it is 00:00:00.)*

**THE POINT IN TIME A TEXT NAMES IS `parsed_timestamp(p)`** (cycle 0.7.4, TM-307), and never
`civil_to_utc(p.civil)`, which compiles, and reads `14:05:00+01:00` as 14:05 in UTC. It fails
`ETimeValue` for a text with no date, no time or no offset, since such a text names no point in
time, and for one whose offset puts the moment outside the calendar's years. A program that knows the zone such a text was written in asks `zoned_strict`, or one of its three fellows.

A time of `24:00:00` **with no date** has no next day to go to: `civil` says 00:00:00, and
`folded_hour24` is what tells the end of a day from its start.

The two `folded_` flags are `SAFETY.md` S-3's detail-field rule: they are
distinctions the *caller* may care about and a `failsafe` does not, so they ride
on the value instead of becoming errors.

**Rule F-14 (TM-025) — strictness is the default and leniency is named.**
`parse_rfc3339` requires exactly RFC 3339. `parse_rfc3339_lenient` accepts two
departures — a space instead of `T`, and no offset at all —
and each departure it accepts is listed in its documentation comment. There is
no leniency *flag*; there are two functions, and which one was called is
visible at the call site.

*(Corrected at cycle 0.4.2, TM-284: this rule counted lowercase `t` and `z` as a third
departure. RFC 3339 §5.6 says its own syntax may have them, so `parse_rfc3339` reads
them. The space is a note's leave to an application and not the grammar's.)*

**What a standard says its reader must take is not leniency.** `parse_rfc5322` reads
§4.3's obsolete forms beside §3.3's, and `parse_http_date` the two old forms beside the
one `to_http_date` writes, because each document says that a reader must. TM-284 lists
what each parser reads where its standard leaves a choice: among them, a fraction's
tenth digit and every one after it must be 0, a weekday must be the date's, and an
email's comments may hold no control character but a tab and a folded line's end.

**Rule F-15 — a parse failure names the byte offset and what was expected:**

```nitpick
pub struct:ParseError = { int64:at; ParseExpect:expected; };
pub enum:ParseExpect = { Digit; Separator; TimeDesignator; Sign; MonthName;
                         WeekdayName; AmPm; Literal; EndOfInput; Value;
                         Agreement; Length; };
```

`at` counts bytes from 0.

`ETimeParse` is the identity; this is the detail. A message is built from it by
`parse_error_text`, which is the library's only prose and lives in one place.

**The detail goes through a pointer the caller lends** (TM-283, cycle 0.4.2):
every parser takes `ParseError->:why` last, writes it before it fails `ETimeParse`, and
leaves it alone on a success. A layout no text can be read by fails `ETimeValue`, which is
not about the text, and leaves it alone too (F-7). An `error:` can carry nothing. `Value` is what was expected where
the digits stand and name nothing real, as a month 13, or are written as the format never writes
them. `Agreement` is where what stands is real and another part of the text denies it, as a weekday
that is not the date's. `Length` is a text of more bytes than any may have, F-16's. *(The list had
`OffsetSign` and `Extra` until cycle 0.4.2, and neither `AmPm` nor `Value`; until cycle 0.7.4, TM-311,
`Value` was said for what denies another part too, and `EndOfInput` for a text too long.)*

**A program that tries several formats in turn shows one complaint**: one that says `Value` or
`Agreement` before any other, since that text had the format's form as far as that field; and of the
rest, the one that got furthest. Furthest alone is wrong: `2026-13-01` gets further as an ordinal date
than as a date. It is a rule of thumb: for `2026-36x`, a mistyped ordinal date, it shows the date's.

**Rule F-16 (TM-030) — parsing is bounded and non-recursive.** Every parser is a
straight-line scan over a `uint8[]` with a stated maximum input length
(`NTIME_PARSE_MAX`, 128 bytes, which everything the named writers write fits in). **A layout can write more**, by its
literals or its many parts; no parser reads such a text, which is refused with `Length`, and
`layout_validate` does not ask. There is no recursion,
so there is no depth to blow, which is the playbook's adversarial-input rule
satisfied by construction rather than by a limit. *(A `fixed uint8[]` since
compiler `7e91730` — the read-only view a string's bytes are, which a
writable buffer's view converts to as well: `SAFETY.md` S-22's note, cycle
0.3.2a, TM-258.)*

**Rule F-17 — parsers consume UTF-8 bytes and never decode.** Every character
in every named format, and of every part of a layout, is ASCII. A layout's literal holds any
bytes and is matched byte for byte, so a layout with `年` in it reads `年`. Any other non-ASCII
byte is a parse error where it stands, or where the name it stands in begins. No Unicode tables, no width question, no dependency on the
sibling library's text layer.

**Rule F-18 — trailing input is an error unless the caller asked otherwise.**
`parse_rfc3339` requires end-of-input; `parse_rfc3339_prefix` returns
`consumed` and lets the caller continue. Two functions again, for F-14's
reason. `parse_with` and `parse_with_prefix` are the same pair for a layout, and there
are no others (TM-284). A prefix parser reads at most the first `NTIME_PARSE_MAX` bytes,
and refuses a text that used them all and goes on.

---

## 7. The round trip

**Rule F-19 — the gate is a fixed point** (`TESTING.md` §4):

> For every value in the generated corpus and every layout in the suite,
> `parse_with(format_with(v, l), l)` equals `v`, exactly.

*(Live since cycle 0.4.3, TM-287, over the named formats too.)* `v` is what the layout
writes of a reading: a part it leaves out is zero, and a fraction it cuts is cut. What is
read back is held to the reading, not to the text, and then written again, to the same
bytes. `tests/unit/sweep/every_format_reads_back.npk` takes 52 200 readings by eleven
named formats and twelve layouts, and `every_sampled_layout.npk` 200 000 layouts put
together at random. A text past 128 bytes is written and not read (F-16), which the second of
them holds.

**Rule F-20 (TM-029) — the two documented exceptions**, and there are exactly
two:

1. `:60` folds to `:59` (M-13), so a *parse-first* round trip
   (`format(parse(t)) == t`) is not the identity for that input.
2. `24:00:00` folds to the next day's `00:00:00` (C-9), likewise.

*(Cycle 0.4.2.)* **Both are said of a text in the spelling the library writes.** A parser
takes other spellings of the same time: a small `t`, more zeros in a fraction or fewer, a
comma for its point, `-00:00`, an email's comments and zone names, HTTP's two old forms
(TM-284). Each is read as the time it names and is written back in the library's own
spelling. Only in the two folds is the *time read* another than the text's digits say, so
only they are exceptions.

Both are flagged on the `Parsed` record, both are named here, and the round-trip
test carries them as an explicit exception list rather than as a mysterious
skip. An exception nobody wrote down is a test that was weakened quietly. *(The list is
`tests/fixtures/fmt/fmt_exceptions.npk`, and `tests/unit/format_folds.npk` holds it to two
rows, each met, and every other text to coming back as it went.)*

---

## 8. Open items

*(None. Every item this document raised is settled in `../DECISIONS.md`.)*
