# Every public name

All of them, by what they are for. `src/lib.npk` exports these and no others.

Each function is written as the language writes it: `name = Answer(type:name, type:name)`.
`never fails` means that it has no error to give you, and you call it with `raw`. A few of those
stop the program for a number that is out of range, and say so here. Any other can fail, and is
called with `relay` or looked at. `NIL` is no answer. `T->:x` is lent by you with `@x`, and the
function may write to it.

Unless it says something else, a function that can fail does so with `ETimeValue`, for a date or
time that does not exist or is outside the calendar, or for a span or an offset that does not fit.

## The calendar

- `CivilDate = { int32:year; uint8:month; uint8:day; }`\
  A day of the calendar. The fields are read and not written.
- `CivilTime = { uint8:hour; uint8:minute; uint8:second; uint32:nanos; }`\
  A time of day, to the nanosecond.
- `CivilDateTime = { CivilDate:date; CivilTime:time; }`\
  A day and a time: what a clock and a calendar show. You write one from its two halves,
  `CivilDateTime{ date: d, time: t }`.
- `Weekday = { Monday; Tuesday; Wednesday; Thursday; Friday; Saturday; Sunday; }`\
  The day of the week.
- `Month = { January; February; March; April; May; June; July; August; September; October; November; December; }`\
  The months by name. No function takes or answers one: months are numbers here, 1 to 12.
- `civil_date = CivilDate(int64:y, int64:m, int64:d)`\
  The date, if there is one.
- `civil_time = CivilTime(int64:h, int64:mi, int64:s, int64:n)`\
  The time: hour 0 to 23, minute and second 0 to 59, and the nanoseconds.
- `is_leap_year = bool(int64:y) never fails`\
  Whether the year has a 29 February. For any year at all, in or out of the calendar.
- `days_in_month = int64(int64:y, int64:m)`\
  28 to 31. Fails for a month outside 1 to 12.
- `date_to_days = int64(CivilDate:cd) never fails`\
  The day's number, counted from 1 January 1970, which is 0. Subtract two for the days between.
- `days_to_date = CivilDate(int64:n)`\
  The date of a day's number.
- `weekday = Weekday(CivilDate:cd) never fails`\
  The day of the week.
- `weekday_number = int64(Weekday:w) never fails`\
  1 for Monday to 7 for Sunday.
- `weekday_number_sunday_first = int64(Weekday:w) never fails`\
  0 for Sunday to 6 for Saturday.
- `iso_weekday = int64(CivilDate:cd) never fails`\
  1 for Monday to 7 for Sunday.
- `day_of_year = int64(CivilDate:cd) never fails`\
  1 to 366.
- `ordinal_to_date = CivilDate(int64:y, int64:doy)`\
  The date of a year and a day of it.
- `iso_week_number = int64(CivilDate:cd) never fails`\
  The ISO 8601 week, 1 to 53.
- `iso_week_year = int64(CivilDate:cd) never fails`\
  The year that week belongs to, which near 1 January can be the one before or after.
- `iso_week_to_date = CivilDate(int64:iy, int64:w, int64:wd)`\
  The date of an ISO year, week and weekday. Week 53 of a year that has 52 is refused.

## Points in time

- `Timestamp = { int64:secs; uint32:nanos; }`\
  A point in time: seconds since 1970 in UTC, and nanoseconds. `nanos` is never below 0, also before
  1970.
- `timestamp_of = Timestamp(int64:secs, int64:nanos)`\
  The point that many seconds and nanoseconds after the start of 1970. The nanoseconds are 0 to 999
  999 999.
- `timestamp_to_utc = CivilDateTime(Timestamp:t) never fails`\
  What a clock in UTC shows.
- `civil_to_utc = Timestamp(CivilDateTime:c)`\
  The point in time of a reading in UTC. For a text with an offset it is the wrong one:
  `parsed_timestamp`.
- `timestamp_add = Timestamp(Timestamp:t, Duration:d)`\
  That much later, or earlier.
- `timestamp_since = Duration(Timestamp:later, Timestamp:earlier)`\
  The time between: the later first. Fails past 292 years, which is all a `Duration` holds.
- `timestamp_until = Period(Timestamp:a, Timestamp:b, DateUnit:by) never fails`\
  From the first to the second, in whole days, months or years of UTC's calendar, then days, then
  time.

## Exact spans

`Duration` is the language's own, and so are `duration_ns`, `duration_ms` and `duration_secs`. Each
takes an `int64` and never fails, as the four below. A `Duration` holds 292 years, and all of them
stop the program with `IntOverflow` for more.

- `duration_mins = Duration(int64:m) never fails`\
  Minutes.
- `duration_hours = Duration(int64:h) never fails`\
  Hours.
- `duration_days = Duration(int64:d) never fails`\
  Days of 24 hours.
- `duration_weeks = Duration(int64:w) never fails`\
  Weeks of seven such days.

## Calendar spans

- `Period = { int32:years; int32:months; int32:days; int64:ns; }`\
  Years, months, days and nanoseconds. Any part can be below 0. You may write one yourself.
- `period_years = Period(int32:n) never fails`\
  Years alone.
- `period_months = Period(int32:n) never fails`\
  Months alone.
- `period_days = Period(int32:n) never fails`\
  Days alone.
- `period_from_duration = Period(Duration:d) never fails`\
  An exact span as the time of one. 24 hours stay 24 hours.
- `period_neg = Period(Period:p)`\
  The same span the other way.
- `period_times = Period(Period:p, int64:n)`\
  The span that many times over. The way to count a series from its first date.
- `period_normalise = Period(Period:p)`\
  Each twelve months as a year. It can land on another day than the span it came from.
- `date_add = CivilDate(CivilDate:cd, Period:p)`\
  The date a span later: the years, then the months, then the days. Fails for a span with time in
  it.
- `civil_add = CivilDateTime(CivilDateTime:c, Period:p)`\
  The same for a reading, and then the time. Every day has 24 hours to it.
- `DateUnit = { Days; Months; Years; }`\
  What the `_until` functions count in.
- `date_until = Period(CivilDate:a, CivilDate:b, DateUnit:by) never fails`\
  Whole units from the first date to the second, and the days left.
- `civil_until = Period(CivilDateTime:from, CivilDateTime:to, DateUnit:by) never fails`\
  The same for two readings, and the time left.
- `period_between = Period(CivilDate:a, CivilDate:b) never fails`\
  Years, then months, then days from the first date to the second. [Dates and spans](dates.md) says
  how it differs from `date_until`.

## Rounding

- `TimeUnit = { Nanosecond; Microsecond; Millisecond; Second; Minute; Hour; Day; }`\
  What can be rounded to.
- `RoundMode = { HalfUp; HalfEven; Floor; Ceil; Trunc; }`\
  How. `HalfUp` and `HalfEven` go to the nearest, and from half way to the later and to the even
  one. `Floor` and `Trunc` go back, and `Ceil` forward.
- `civil_truncate_to = CivilDateTime(CivilDateTime:c, TimeUnit:by) never fails`\
  Cut to the unit.
- `civil_round_to = CivilDateTime(CivilDateTime:c, TimeUnit:by)`\
  To the nearest, and half way to the later.
- `civil_round_by = CivilDateTime(CivilDateTime:c, TimeUnit:by, RoundMode:mode)`\
  By the rule you name.
- `timestamp_truncate_to = Timestamp(Timestamp:t, TimeUnit:by) never fails`\
  The same three for a point in time, by what UTC's clocks show.
- `timestamp_round_to = Timestamp(Timestamp:t, TimeUnit:by)`\
  To the nearest, and half way to the later.
- `timestamp_round_by = Timestamp(Timestamp:t, TimeUnit:by, RoundMode:mode)`\
  By the rule you name.

## Time zones

- `ZoneId = { int32:row; int32:offset_secs; }`\
  A zone: a name of the database, or an offset. Two are equal when they are the same name or the
  same offset.
- `ZoneId:ZONE_UTC = ZoneId{ row: -1i32, offset_secs: 0i32 }`\
  UTC.
- `zone_by_name = ZoneId(string:name)`\
  The zone of an IANA name, letter for letter. Fails with `ETimeZone`.
- `zone_fixed = ZoneId(int64:offset_secs)`\
  Always that many seconds ahead of UTC, up to 18 hours either way.
- `zone_name = NIL(ZoneId:z, Bytes->:sink) never fails`\
  Adds the zone's name. For an offset, the offset, or `UTC`.
- `zone_offset_at = int64(ZoneId:z, Timestamp:t) never fails`\
  How many seconds ahead of UTC the zone is at that moment. Below 0 to the west.
- `zone_is_dst_at = bool(ZoneId:z, Timestamp:t) never fails`\
  Whether it is on summer time then.
- `zone_abbr_at = NIL(ZoneId:z, Timestamp:t, Bytes->:sink) never fails`\
  Adds what the time is called there then, such as `BST`.
- `ZonedDateTime = { Timestamp:timestamp; CivilDateTime:civil; int32:offset_secs; ZoneId:zone; }`\
  A point in time and its reading in a zone. Read, and never written.
- `zone_at = ZonedDateTime(Timestamp:t, ZoneId:z)`\
  What the zone's clocks show at that moment.
- `ZoneFault = { Unknown; Ambiguous; Nonexistent; }`\
  What was wrong, for the functions that take one.
- `ZoneChoice = { Strict; Earlier; Later; Compatible; }`\
  Which of the next four functions decides.
- `zoned_strict = ZonedDateTime(CivilDateTime:c, ZoneId:z, ZoneFault->:why)`\
  The moment of a reading, if there was exactly one. Fails with `ETimeZone` and fills `why` if it
  happened twice or never.
- `zoned_earlier = ZonedDateTime(CivilDateTime:c, ZoneId:z)`\
  The first of two. One that never happened is moved back.
- `zoned_later = ZonedDateTime(CivilDateTime:c, ZoneId:z)`\
  The second of two. One that never happened is moved forward.
- `zoned_compatible = ZonedDateTime(CivilDateTime:c, ZoneId:z)`\
  The first of two. One that never happened is moved forward.
- `zoned_by = ZonedDateTime(CivilDateTime:c, ZoneId:z, ZoneChoice:how, ZoneFault->:why)`\
  The one of the four that `how` names.
- `zoned_add = ZonedDateTime(ZonedDateTime:z, Period:p, ZoneChoice:how, ZoneFault->:why)`\
  A span later: the date by the calendar of the place, then the time as it passes. `how` decides
  where the date leads to a reading that happens twice or never, and `Strict` then fails with
  `ETimeZone`.
- `zoned_until = Period(ZonedDateTime:a, ZonedDateTime:b, DateUnit:by)`\
  Whole units from the first to the second by the clocks of the first one's zone, then days, then
  time.
- `zoned_truncate_to = ZonedDateTime(ZonedDateTime:z, TimeUnit:by)`\
  Cut to the unit, by the zone's clocks. To a day, it is when the day began.
- `zoned_round_to = ZonedDateTime(ZonedDateTime:z, TimeUnit:by)`\
  To the nearest, and half way to the later.
- `zoned_round_by = ZonedDateTime(ZonedDateTime:z, TimeUnit:by, RoundMode:mode)`\
  By the rule you name.
- `ntime_tzdb_version = string()`\
  The name of the database's release, such as `2026f`. Fails with the language's `HeapOom` when
  there is no memory for it.

## Writing text

Each adds to the `Bytes` you lend it. One that fails has added nothing. Where it takes an offset,
that is in seconds ahead of UTC, in whole minutes, up to 18 hours.

- `to_rfc3339 = NIL(Timestamp:t, Bytes->:sink)`\
  `2026-09-03T14:05:00Z`, with 3, 6 or 9 digits of a fraction if there is one. Years 0 to 9999.
- `to_rfc3339_offset = NIL(Timestamp:t, int64:offset_secs, Bytes->:sink)`\
  The same with the reading and the offset of a place.
- `to_iso_date = NIL(CivilDate:cd, Bytes->:sink)`\
  `2026-09-03`. Years 0 to 9999.
- `to_iso_date_expanded = NIL(CivilDate:cd, Bytes->:sink) never fails`\
  `+002026-09-03`. Every year.
- `to_iso_time = NIL(CivilTime:ct, Bytes->:sink) never fails`\
  `14:05:00`, with a fraction if there is one.
- `to_iso_datetime = NIL(CivilDateTime:c, Bytes->:sink)`\
  `2026-09-03T14:05:00`. It has no offset, so it does not say where. Years 0 to 9999.
- `to_iso_week_date = NIL(CivilDate:cd, Bytes->:sink)`\
  `2026-W36-4`.
- `to_iso_ordinal_date = NIL(CivilDate:cd, Bytes->:sink)`\
  `2026-246`.
- `to_rfc5322 = NIL(Timestamp:t, int64:offset_secs, Bytes->:sink)`\
  A mail's `Date:`. Years from 1900. A fraction is cut.
- `to_http_date = NIL(Timestamp:t, Bytes->:sink)`\
  HTTP's date. Years from 1900. A fraction is cut.
- `to_unix_secs = NIL(Timestamp:t, Bytes->:sink) never fails`\
  Seconds since 1970. A fraction is cut to the earlier second, so half a second before 1970 is `-1`.
- `period_to_iso = NIL(Period:p, Bytes->:sink) never fails`\
  A span, `P1Y2M10DT2H30M`.
- `month_name = NIL(int64:month, Bytes->:sink)`\
  `September`, for 9.
- `weekday_name = NIL(Weekday:w, Bytes->:sink) never fails`\
  `Thursday`.

## Reading text

Each takes the bytes of the text, and fills `why` when it fails with `ETimeParse`. No text may be
longer than 128 bytes, but for the two `_prefix` functions, which read no further than that.

- `Parsed = { CivilDateTime:civil; bool:has_date; bool:has_time; bool:has_offset; int32:offset_secs; bool:offset_unknown; bool:folded_leap; bool:folded_hour24; int64:consumed; }`\
  What a text said. [Formats](formats.md) says what the fields are.
- `ParseError = { int64:at; ParseExpect:expected; }`\
  Where a text went wrong, as a byte counted from 0, and what was expected there.
- `ParseExpect = { Digit; Separator; TimeDesignator; Sign; MonthName; WeekdayName; AmPm; Literal; EndOfInput; Value; Agreement; Length; }`\
  What was expected. `Value` is a number that names nothing real, such as month 13. `Agreement` is a
  part that another part denies, such as the wrong day of the week. `Length` is a text that is too
  long.
- `parse_error_text = NIL(ParseError:e, Bytes->:sink) never fails`\
  Adds it in words.
- `parsed_timestamp = Timestamp(Parsed:p)`\
  The point in time a text named. Fails for a text with no date, no time or no offset.
- `parse_rfc3339 = Parsed(fixed uint8[]:src, ParseError->:why)`\
  RFC 3339 and nothing else.
- `parse_rfc3339_lenient = Parsed(fixed uint8[]:src, ParseError->:why)`\
  The same, and it also reads a space in place of the `T`, and a text with no offset.
- `parse_rfc3339_prefix = Parsed(fixed uint8[]:src, ParseError->:why)`\
  The same as `parse_rfc3339`, with more text after it. `consumed` is where that starts.
- `parse_iso_date = Parsed(fixed uint8[]:src, ParseError->:why)`\
  `2026-09-03`.
- `parse_iso_date_expanded = Parsed(fixed uint8[]:src, ParseError->:why)`\
  `+002026-09-03`.
- `parse_iso_time = Parsed(fixed uint8[]:src, ParseError->:why)`\
  `14:05:00`, with or without a fraction.
- `parse_iso_datetime = Parsed(fixed uint8[]:src, ParseError->:why)`\
  `2026-09-03T14:05:00`, with no offset.
- `parse_iso_week_date = Parsed(fixed uint8[]:src, ParseError->:why)`\
  `2026-W36-4`.
- `parse_iso_ordinal_date = Parsed(fixed uint8[]:src, ParseError->:why)`\
  `2026-246`.
- `parse_rfc5322 = Parsed(fixed uint8[]:src, ParseError->:why)`\
  A mail's date, old forms included.
- `parse_http_date = Parsed(fixed uint8[]:src, Timestamp:now, ParseError->:why)`\
  HTTP's date in its three forms. `now` is for the one whose year has two digits.
- `from_unix_secs = Parsed(fixed uint8[]:src, ParseError->:why)`\
  Whole seconds since 1970.
- `period_parse_iso = Period(fixed uint8[]:src, ParseError->:why)`\
  A span.

## A format of your own

- `FmtPart`\
  The parts of a layout. [Formats](formats.md) has them in a table. `Literal` is for the library's
  use: write `layout_lit`.
- `Layout`\
  A list of parts. Nothing in it can be read or written from outside.
- `layout_new = Layout() never fails`\
  An empty one. Give it back with `layout_free`.
- `layout_push = NIL(Layout->:l, FmtPart:p) never fails`\
  Adds a part. A layout has at most 128. One more, or a `Literal`, spoils it: it writes and reads
  nothing after that.
- `layout_lit = NIL(Layout->:l, string:src) never fails`\
  Adds text that stands as it is, 1 to 128 bytes. Any other spoils the layout, as above.
- `layout_validate = bool(Layout->:l) never fails`\
  Whether a text can be read by it.
- `layout_free = NIL(move Layout:l) never fails`\
  Gives its memory back. Once, by `layout_free(move(l))`.
- `format_with = NIL(CivilDateTime:c, Layout->:l, Bytes->:sink)`\
  Writes a reading by it.
- `format_with_offset = NIL(CivilDateTime:c, int64:offset_secs, Layout->:l, Bytes->:sink)`\
  Writes a reading whose offset is known.
- `format_zoned = NIL(ZonedDateTime:z, Layout->:l, Bytes->:sink)`\
  Writes a reading in a zone.
- `parse_with = Parsed(fixed uint8[]:src, Layout->:l, ParseError->:why)`\
  Reads a text by it. Fails with `ETimeValue` for a layout that `layout_validate` is false for.
- `parse_with_prefix = Parsed(fixed uint8[]:src, Layout->:l, ParseError->:why)`\
  The same with more text after it.

## Clocks that only go forward

- `InstantClock = { Monotonic; Boottime; }`\
  Which clock: `Boottime` counts the time a machine sleeps, and `Monotonic` does not.
- `Instant = { int64:ns; InstantClock:clock; }`\
  A reading of one.
- `instant_of = Instant(int64:ns, InstantClock:clock) never fails`\
  One made from a number, for a test.
- `instant_since = Duration(Instant:later, Instant:earlier)`\
  The time between: the later first. Fails for readings of two clocks, and past 292 years.
- `instant_add = Instant(Instant:t, Duration:d) never fails`\
  That much later. For a time limit. Stops the program with `IntOverflow` past the end of an
  `int64`.
- `instant_cmp = Ordering(Instant:a, Instant:b)`\
  Which is later. Fails for readings of two clocks.

## The machine

- `host_now_utc = Timestamp()`\
  The time now. Can also fail with the system's own error, and so can `host_now_boot` and
  `host_clock_res`.
- `host_now_instant = Instant() never fails`\
  A reading of the `Monotonic` clock.
- `host_now_boot = Instant()`\
  A reading of the `Boottime` clock.
- `HostClock = { Realtime; Monotonic; Boottime; }`\
  The clocks `host_clock_res` knows.
- `host_clock_res = Duration(HostClock:which)`\
  The smallest step a clock takes.
- `SystemZone = { string:name; ZoneSource:source; bool:found; }`\
  What the machine said about its zone.
- `ZoneSource = { TzEnvironment; EtcLocaltime; EtcTimezone; NotFound; }`\
  Where it said it.
- `host_system_zone = SystemZone() never fails`\
  Asks it. `found` is false when it does not say.

## The errors

- `ETimeValue`\
  No such date or time, or outside the calendar.
- `ETimeParse`\
  A text that is not in its format.
- `ETimeZone`\
  No such zone, or a reading its clocks did not show exactly once.
- `ValueFault = { YearRange; MonthRange; DayRange; HourRange; MinuteRange; SecondRange; NanoRange; OffsetRange; DayOfMonth; Overflow; DayOfYear; WeekRange; WeekOfYear; WeekdayRange; ClockMismatch; LayoutRefused; PartAbsent; }`\
  A name for each reason an `ETimeValue` has. No function hands one out yet.

## Text being built

- `Bytes = { int64:len; }`\
  What the writing functions add to. Its memory goes when it does.
- `bytes_init = Bytes(int64:cap) never fails`\
  An empty one, with room for that many bytes. It grows as it needs.
- `bytes_reserve = NIL(Bytes->:b, int64:need) never fails`\
  Makes room for that many more.
- `bytes_push = NIL(Bytes->:b, uint8:x) never fails`\
  Adds a byte.
- `bytes_extend = NIL(Bytes->:b, fixed uint8[]:src) never fails`\
  Adds bytes.
- `bytes_extend_str = NIL(Bytes->:b, string:src) never fails`\
  Adds a text.
- `bytes_put_uint = NIL(Bytes->:b, uint64:v) never fails`\
  Adds a number in decimal.
- `bytes_put_int = NIL(Bytes->:b, int64:v) never fails`\
  Adds a number in decimal, with a minus if it is below 0.
- `bytes_len = int64(Bytes->:b) never fails`\
  How many bytes it has.
- `bytes_capacity = int64(Bytes->:b) never fails`\
  How many it has room for.
- `bytes_view = fixed uint8[] (Bytes->:b) never fails`\
  The bytes, to read, until the next call that adds some.
- `bytes_take = string(Bytes->:b) never fails`\
  A copy of the text, as a `string` of your own. The `Bytes` keeps its text: `bytes_clear` empties
  it.
- `bytes_clear = NIL(Bytes->:b) never fails`\
  Empties it and keeps the room.

## A list

- `Vec<T: Copy> = { int64:count; int64:cap; }`\
  A list of anything that can be copied, which all the dates and times here can. `count` is how many
  it has.
- `vec_init<T: Copy> = Vec<T>(int64:cap) never fails`\
  An empty one with room for that many: `vec_init::<CivilDate>(8i64)`. Give it back with `vec_free`.
- `vec_reserve<T: Copy> = NIL(Vec<T>->:v, int64:need) never fails`\
  Makes room for that many more.
- `vec_push<T: Copy> = NIL(Vec<T>->:v, move T:x) never fails`\
  Adds one at the end.
- `vec_at<T: Copy> = T(Vec<T>:v, int64:i) never fails`\
  The one at a place, counted from 0. A place it does not have stops the program. In a function that
  was lent the list it is `vec_at(<-v, i)`.
- `vec_set<T: Copy> = NIL(Vec<T>->:v, int64:i, move T:x) never fails`\
    Puts one at a place it has. Any other place stops the program.
- `vec_pop<T: Copy> = T(Vec<T>->:v) never fails`\
  Takes the last away and answers it. An empty list stops the program.
- `vec_truncate<T: Copy> = NIL(Vec<T>->:v, int64:n) never fails`\
  Cuts it to that many.
- `vec_clear<T: Copy> = NIL(Vec<T>->:v) never fails`\
  Empties it and keeps the room.
- `vec_free<T: Copy> = NIL(Vec<T>->:v) never fails`\
  Gives its memory back. Once, and the list is not used after it.

## The limits

- `int64:NTIME_YEAR_MIN = -9999i64`\
  The first year.
- `int64:NTIME_YEAR_MAX = 9999i64`\
  The last.
- `int64:NTIME_DAY_MIN = -4371587i64`\
  The first day's number.
- `int64:NTIME_DAY_MAX = 2932896i64`\
  The last day's.
- `int64:NTIME_SECS_MIN = -377705116800i64`\
  The first second of a `Timestamp`.
- `int64:NTIME_SECS_MAX = 253402300799i64`\
  The last.
- `int64:NTIME_OFFSET_MIN = -64800i64`\
  The furthest behind UTC an offset can be.
- `int64:NTIME_OFFSET_MAX = 64800i64`\
  The furthest ahead.
- `int64:NTIME_DURATION_NS_MIN = (0i64 - 9223372036854775807i64) - 1i64`\
  The `Duration` furthest below 0.
- `int64:NTIME_DURATION_NS_MAX = 9223372036854775807i64`\
  The longest.
- `int64:NTIME_SECS_PER_DAY = 86400i64`\
  Every day's.
- `int64:NTIME_NANOS_PER_SEC = 1000000000i64`\
  Every second's.
- `int64:NTIME_PARSE_MAX = 128i64`\
  The most bytes of a text a parser reads.
- `int64:NTIME_PATH_MAX = 4096i64`\
  A path that `host_system_zone` reads is shorter than this.
- `int64:NTIME_DIGITS_MAX = 20i64`\
  The most digits a 64-bit number has.
