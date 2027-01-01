#!/usr/bin/env python3
"""0.4.1 -- the two printer goldens, derived from Python's standard library and
integer arithmetic, never from the library's output (TM-262).

    python3 -I -B oracle.py named     # tests/golden/formats_named.txt
    python3 -I -B oracle.py layout    # tests/golden/formats_layout.txt

What is somebody else's: `datetime`'s calendar, weekday, day of the year,
`isocalendar` and `isoformat`; `email.utils`' RFC 5322 and HTTP dates; `%B`,
`%b`, `%A`, `%a`, `%I`, `%p` and `%j` of `strftime` in the C locale. What is
written here: the fraction's three widths, the expanded year, and the refusals,
each from `FORMAT_MODEL.md`.

`datetime` holds years 1 ... 9999. A year outside them is read from the year a
whole number of 400-year cycles later: the Gregorian calendar repeats exactly
every 400 years, 146 097 days, which is a whole number of weeks, so the month,
day, weekday, day of the year and ISO week are the same, and only the year
number and the week-year are shifted back.
"""
import datetime
import email.utils
import sys

DAY = 86400
CYCLE = 146097 * DAY
SECS_MIN, SECS_MAX = -377705116800, 253402300799
EPOCH = datetime.datetime(1970, 1, 1)

# (label, seconds, nanoseconds, offset) -- the order and the numbers of the two
# programs' own tables.
VALUES = (
    ("the first instant", SECS_MIN, 0, 64800),
    ("the last instant", SECS_MAX, 999999999, -64800),
    ("the last instant, pushed past", SECS_MAX, 0, 60),
    ("the first instant, pushed before", SECS_MIN, 0, -60),
    ("the epoch", 0, 0, 0),
    ("a nanosecond before it", -1, 999999999, 0),
    ("F-2's example", 1788444300, 123000000, 19800),
    ("a leap day", 1709210096, 500, -12600),
    ("the last second of year -1", -62167219201, 1, 0),
    ("the first second of year 0", -62167219200, 120000, 0),
    ("the first second of year 1", -62135596800, 999999000, 0),
    ("the last second before 1900", -2208988801, 1000000, 0),
    ("1900", -2208988800, 0, 0),
    ("1900 in UTC, 1899 an hour west", -2208988800, 0, -3600),
    ("the last second of 1899 in UTC, 1900 an hour east", -2208988801, 0, 3600),
    ("noon, in week 53 of the year before", 1609502400, 1, -64740),
    ("in week 1 of the year after", 1356912000, 100000000, 64740),
    ("midnight, a minute west", 951782400, 10000000, -60),
    ("noon, an hour east", 1709204400, 0, 3600),
    ("the last second of year -1 in UTC, year 0 an hour east", -62167219201, 0, 3600),
    ("9 March", 1741525200, 7000000, 0),
    ("April", 1775433600, 0, 900),
    ("May", 1715000000, 0, -900),
    ("June", 1750000000, 250000000, 45900),
    ("July", 1784000000, 0, -43200),
    ("August", 1755000000, 0, 50400),
    ("October", 1571000000, 0, 20700),
    ("November", 1700000000, 0, -34200),
    ("a local mean time, 5:53:28 east", -3000000000, 0, 21208),
)


def civil(secs):
    """`(datetime, shift)`: the reading, moved `shift` cycles into range."""
    shift = 0
    while secs < -62135596800:
        secs += CYCLE
        shift += 1
    return EPOCH + datetime.timedelta(seconds=secs), shift


def year(d, shift):
    return d.year - 400 * shift


def fraction(n):
    if n == 0:
        return ""
    text = "%09d" % n
    while text.endswith("000"):
        text = text[:-3]
    return "." + text


def offset(o, colon):
    sign, o = ("-", -o) if o < 0 else ("+", o)
    return "%s%02d%s%02d" % (sign, o // 3600, ":" if colon else "", o // 60 % 60)


NO = None                                     # refused, and nothing written


def in_four(y):
    return 0 <= y <= 9999


def date_text(d, s):
    return "%04d-%02d-%02d" % (year(d, s), d.month, d.day) if in_four(year(d, s)) else NO


def iso_time(d, n):
    return d.time().isoformat() + fraction(n)


def expanded(y):
    return "%s%06d" % ("-" if y < 0 else "+", abs(y))


def local(secs, off):
    """The reading an offset gives, or None outside the range."""
    if not SECS_MIN <= secs + off <= SECS_MAX:
        return None
    return civil(secs + off)


def named(secs, n, off):
    d, s = civil(secs)
    y = year(d, s)
    iso = d.isocalendar()
    wy = iso[0] - 400 * s
    full = date_text(d, s)
    dt = NO if full is NO else full + "T" + iso_time(d, n)
    there = local(secs, off) if off % 60 == 0 else None
    rfc3339_off = mail = NO
    if there is not None:
        ld, ls = there
        day = date_text(ld, ls)
        if day is not NO:
            rfc3339_off = day + "T" + iso_time(ld, n) + offset(off, True)
        if year(ld, ls) >= 1900:
            zone = datetime.timezone(datetime.timedelta(seconds=off))
            mail = email.utils.format_datetime(ld.replace(tzinfo=zone))
    http = NO
    if y >= 1900:                             # RFC 9110 5.6.7: RFC 5322's year
        # `email.utils` writes the shifted year; the year alone is put back.
        t = email.utils.format_datetime(d.replace(tzinfo=datetime.timezone.utc), usegmt=True)
        http = t.replace(" %04d " % d.year, " %04d " % y)
    return (
        ("to_rfc3339", NO if dt is NO else dt + "Z"),
        ("to_rfc3339_offset", rfc3339_off),
        ("to_iso_date", full),
        ("to_iso_date_expanded", "%s-%02d-%02d" % (expanded(y), d.month, d.day)),
        ("to_iso_time", iso_time(d, n)),
        ("to_iso_datetime", dt),
        ("to_iso_week_date", "%04d-W%02d-%d" % (wy, iso[1], iso[2]) if in_four(wy) else NO),
        ("to_iso_ordinal_date", "%04d-%s" % (y, d.strftime("%j")) if in_four(y) else NO),
        ("to_rfc5322", mail),
        ("to_http_date", http),
        ("to_unix_secs", str(secs)),
    )


def parts(d, s, n, off):
    """Every part of `FmtPart` but `Literal`, in its order, for a local reading."""
    y = year(d, s)
    iso = d.isocalendar()
    wy = iso[0] - 400 * s
    mins = off is not None and off % 60 == 0
    here = (d - EPOCH) // datetime.timedelta(seconds=1) - s * CYCLE
    unix = NO if off is None or not SECS_MIN <= here - off <= SECS_MAX else str(here - off)
    return (
        ("Year4", "%04d" % y if in_four(y) else NO),
        ("YearExpanded", expanded(y)),
        ("YearShort2", "%02d" % (y % 100) if in_four(y) else NO),
        ("Month2", d.strftime("%m")),
        ("MonthName", d.strftime("%B")),
        ("MonthAbbr", d.strftime("%b")),
        ("Day2", d.strftime("%d")),
        ("DaySpace2", "%2d" % d.day),
        ("Hour24_2", d.strftime("%H")),
        ("Hour12_2", d.strftime("%I")),
        ("AmPm", d.strftime("%p")),
        ("Minute2", d.strftime("%M")),
        ("Second2", d.strftime("%S")),
        ("Nanos3", ("%09d" % n)[:3]),
        ("Nanos6", ("%09d" % n)[:6]),
        ("Nanos9", "%09d" % n),
        ("NanosAuto", fraction(n)),
        ("WeekdayName", d.strftime("%A")),
        ("WeekdayAbbr", d.strftime("%a")),
        ("WeekdayIsoNum", str(d.isoweekday())),
        ("DayOfYear3", d.strftime("%j")),
        ("IsoWeekYear4", "%04d" % wy if in_four(wy) else NO),
        ("IsoWeek2", "%02d" % iso[1]),
        ("OffsetColon", offset(off, True) if mins else NO),
        ("OffsetCompact", offset(off, False) if mins else NO),
        ("OffsetOrZ", ("Z" if off == 0 else offset(off, True)) if mins else NO),
        ("ZoneAbbr", NO),
        ("ZoneName", NO),
        ("UnixSecs", unix),
        ("Month", str(d.month)),
        ("Day", str(d.day)),
        ("Hour24", str(d.hour)),
        ("Hour12", d.strftime("%I").lstrip("0")),
        ("AmPmSmall", d.strftime("%p").lower()),
    )


# The six whose text an offset decides.
DECIDED = ("OffsetColon", "OffsetCompact", "OffsetOrZ", "ZoneAbbr", "ZoneName", "UnixSecs")


def show(rows):
    for name, text in rows:
        print("%s: %s" % (name, "refused" if text is NO else "[%s]" % text))


def main():
    which = sys.argv[1]
    for label, secs, n, off in VALUES:
        print("== %s" % label)
        if which == "named":
            show(named(secs, n, off))
            continue
        there = local(secs, off)
        if there is None:
            print("no reading")
            continue
        d, s = there
        print("-- its offset known")
        show(parts(d, s, n, off))
        print("-- and not")
        show([p for p in parts(d, s, n, None) if p[0] in DECIDED])
        y = year(d, s)
        ok = in_four(y)
        print("literals: %s" % (
            "[%s of %s, %s, day %03d; %s o'clock 42]" % (
                d.strftime("%d"), d.strftime("%B"), "%04d" % y, int(d.strftime("%j")),
                d.strftime("%I")) if ok else "refused"))
    if which == "layout":
        # Every hour of one day, and every day of one month.
        print("== the hours of a day")
        for h in range(24):
            d = EPOCH + datetime.timedelta(seconds=1783728000 + h * 3600)
            print(d.strftime("[%H is %I %p") + ", %d is %s]" % (h, d.strftime("%I %p").lstrip("0").lower()))
        print("== the days of a month")
        for k in range(31):
            d = EPOCH + datetime.timedelta(seconds=1782864000 + k * DAY)
            print("[%02d is %2d is %d]" % (d.day, d.day, d.day))
        print("== the months of a year")
        for m in range(1, 13):
            print("[%02d is %d]" % (m, m))


main()
