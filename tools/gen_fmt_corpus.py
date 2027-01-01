#!/usr/bin/env python3
"""The round trip's corpus -- `meta/specs/FORMAT_MODEL.md` F-19 and F-20,
`meta/specs/TESTING.md` V-4 and V-5.

    python3 tools/gen_fmt_corpus.py DIR       write DIR/fmt_corpus.npk and
                                              DIR/fmt_texts.npk
    python3 tools/gen_fmt_corpus.py --count   how many trips the values make

TWO MODULES OF DATA, one for each direction.

`fmt_corpus.npk` HOLDS THE VALUES, for `format` then `parse`: dates, times of day
and offsets, three tables and not their product, since the sweep that reads them
takes every one with every other. The offsets are every quarter of an hour in the
eighteen hours on each side of UTC.

`fmt_texts.npk` HOLDS THE TEXTS, for `parse` then `format`: what each format's
text says when its second is 59 or 60, its hour 0, 12, 23 or 24. Each row is the
format, the hour and the second as the text has them, the text, and the text that
has to be written back. Both texts are written HERE, from the standards' forms and
`datetime`, never by the library.

`--count` is the sweep's `sweep-count`: each format's own rule for the years it has
a spelling for, applied here to every value a second time.

DETERMINISTIC: no clock, no random number, nothing about the interpreter.
"""
import datetime
import os
import sys

FIRST, LAST = -4371587, 2932896                     # -9999-01-01 and 9999-12-31

DATES = [
    (-9999, 1, 1), (-9999, 12, 31), (-400, 2, 29), (-1, 12, 31), (0, 1, 1), (0, 1, 3),
    (0, 2, 29), (0, 12, 31), (1, 1, 1), (1582, 10, 10), (1899, 12, 31), (1900, 1, 1),
    (1900, 2, 28), (1900, 3, 1), (1969, 12, 31), (1970, 1, 1), (2000, 2, 29),
    (2020, 12, 31), (2021, 1, 3), (2024, 2, 28), (2024, 2, 29), (2024, 3, 1),
    (2024, 12, 30), (2024, 12, 31), (2025, 2, 28), (2026, 1, 9), (2026, 2, 10),
    (2026, 3, 31), (2026, 4, 1), (2026, 5, 2), (2026, 6, 30), (2026, 7, 4), (2026, 8, 11),
    (2026, 9, 3), (2026, 10, 25), (2026, 11, 20), (2026, 12, 31), (2100, 2, 28),
    (9999, 1, 1), (9999, 12, 31),
]
TIMES = [
    (0, 0, 0, 0), (0, 0, 0, 1), (1, 2, 3, 120000000), (9, 59, 1, 1000), (11, 59, 59, 999000000),
    (12, 0, 0, 0), (12, 34, 56, 123456000), (13, 5, 10, 10), (23, 59, 59, 999999999),
]
OFFSETS = [60 * m for m in range(-18 * 60, 18 * 60 + 1, 15)]


# ---- the calendar, `datetime`'s, repeated every 400 years for the years it lacks

def shift(y):
    k = (y - 2000) // 400
    return y - 400 * k, k


def number_of(y, m, d):
    base, k = shift(y)
    return (datetime.date(base, m, d) - datetime.date(1970, 1, 1)).days + k * 146097


def date_of(n):
    k = (n - 10957) // 146097                       # 10957: 2000-01-01
    d = datetime.date(1970, 1, 1) + datetime.timedelta(days=n - k * 146097)
    return d.year + 400 * k, d.month, d.day


def week_year(y, m, d):
    base, k = shift(y)
    return datetime.date(base, m, d).isocalendar()[0] + 400 * k


# ---- the count

# The formats in the sweep's order, each a rule: may this be written? `w` is the
# wall reading's year, `u` UTC's or None when that is no day of the calendar, `i`
# the wall reading's week-year.
def four(y):
    return y is not None and 0 <= y <= 9999


RULES = [
    ("to_rfc3339", lambda w, u, i: four(u)),
    ("to_rfc3339_offset", lambda w, u, i: u is not None and four(w)),
    ("to_iso_date", lambda w, u, i: four(w)),
    ("to_iso_date_expanded", lambda w, u, i: True),
    ("to_iso_time", lambda w, u, i: True),
    ("to_iso_datetime", lambda w, u, i: four(w)),
    ("to_iso_week_date", lambda w, u, i: four(i)),
    ("to_iso_ordinal_date", lambda w, u, i: four(w)),
    ("to_rfc5322", lambda w, u, i: u is not None and w >= 1900),
    ("to_http_date", lambda w, u, i: u is not None and u >= 1900),
    ("to_unix_secs", lambda w, u, i: u is not None),
    ("layout 0", lambda w, u, i: four(w)),
    ("layout 1", lambda w, u, i: True),
    ("layout 2", lambda w, u, i: u is not None),
    ("layout 3", lambda w, u, i: True),
    ("layout 4", lambda w, u, i: four(w)),
    ("layout 5", lambda w, u, i: four(i)),
    ("layout 6", lambda w, u, i: True),
    ("layout 7", lambda w, u, i: True),
    ("layout 8", lambda w, u, i: True),
    ("layout 9", lambda w, u, i: u is not None and four(w) and four(i)),
    ("layout 10", lambda w, u, i: True),
    ("layout 11", lambda w, u, i: True),
]


def counts():
    out = [0] * len(RULES)
    for y, m, d in DATES:
        n, i = number_of(y, m, d), week_year(y, m, d)
        for h, mi, s, _ in TIMES:
            for off in OFFSETS:
                un = n + (h * 3600 + mi * 60 + s - off) // 86400
                u = date_of(un)[0] if FIRST <= un <= LAST else None
                for k, (_, rule) in enumerate(RULES):
                    out[k] += rule(y, u, i)
    return out


# ---- the texts

MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
DAYS = "Mon Tue Wed Thu Fri Sat Sun".split()
# (date, hour, minute, second)
CLOCKS = [(12, 30, 59), (12, 30, 60), (0, 0, 0), (23, 59, 59), (23, 59, 60), (0, 0, 60),
          (24, 0, 0)]
TEXT_DATES = [(2026, 9, 3), (2026, 12, 31), (2024, 2, 28), (1969, 12, 31), (2016, 12, 31)]


def ymd(d):
    return "%04d-%02d-%02d" % d


def hms(t):
    return "%02d:%02d:%02d" % t


def mail(d, t):
    return "%s, %02d %s %04d %s" % (DAYS[datetime.date(*d).weekday()], d[2], MONTHS[d[1] - 1],
                                    d[0], hms(t))


def stamp(d, t):
    """Unix seconds of a wall reading 5:30 ahead of UTC; a second 60 is its 59."""
    return (number_of(*d) * 86400 + t[0] * 3600 + t[1] * 60 + min(t[2], 59)) - 19800


# A format's name; whether an hour 24 is read there, which neither RFC has and no
# layout with Unix seconds beside it; whether a fraction may follow; and its text for
# a date, a time of day and a fraction.
TEXTS = [
    ("rfc3339", False, True, lambda d, t, f: ymd(d) + "T" + hms(t) + f + "Z"),
    ("rfc3339_offset", False, True, lambda d, t, f: ymd(d) + "T" + hms(t) + f + "+05:30"),
    ("iso_time", True, True, lambda d, t, f: hms(t) + f),
    ("iso_datetime", True, True, lambda d, t, f: ymd(d) + "T" + hms(t) + f),
    ("rfc5322", False, False, lambda d, t, f: mail(d, t) + " +0530"),
    ("http_date", False, False, lambda d, t, f: mail(d, t) + " GMT"),
    ("layout 0", True, False, lambda d, t, f: ymd(d) + "T" + hms(t) + ".000000000+05:30"),
    ("layout 1", True, False, lambda d, t, f: "+00%04d%02d%02dT%02d%02d%02d000000000+0530"
     % (d + t)),
    ("unix", False, False, lambda d, t, f: "%d +05:30 %s" % (stamp(d, t), ymd(d) + "T" + hms(t))),
]


def texts():
    for k, (name, has24, fraction, write) in enumerate(TEXTS):
        for d in TEXT_DATES[:1] if name == "iso_time" else TEXT_DATES:
            for t in CLOCKS:
                if t[0] == 24 and not has24:
                    continue
                for f in ("", ".125") if fraction and t[0] != 24 else ("",):
                    back_d, back_t = d, (t[0], t[1], min(t[2], 59))
                    if t[0] == 24:
                        back_d, back_t = date_of(number_of(*d) + 1), (0, 0, 0)
                    yield k, t[0], t[2], write(d, t, f), write(back_d, back_t, f)


HEAD = """\
// GENERATED by `tools/gen_fmt_corpus.py`. Do not edit it: regenerate it, and
// `cmp` the result against this file.
//
"""

CORPUS = HEAD + """\
// THE ROUND TRIP'S VALUES (`FORMAT_MODEL.md` F-19, `TESTING.md` V-5): %d dates, %d
// times of day and %d offsets. `tests/unit/sweep/every_format_reads_back.npk` takes
// every one with every other.
mod:fmt_corpus;

pub struct:FmtDate = { int64:year; int64:month; int64:day; };
pub struct:FmtTime = { int64:hour; int64:minute; int64:second; int64:nanos; };

// Both ends of the calendar, the leap days and the ends of February, the edges of
// years 0, 1, 1900 and 1970, the days where the week-year is not the year, every
// month, and every day of the week.
pub fixed FmtDate[%d]:FMT_DATES = [
%s
];

pub fixed FmtTime[%d]:FMT_TIMES = [
%s
];

// Seconds ahead of UTC.
pub fixed int64[%d]:FMT_OFFSETS = [
%s
];
"""

TEXTFILE = HEAD + """\
// THE ROUND TRIP'S TEXTS (`FORMAT_MODEL.md` F-20): %d of them, in %d formats, in the
// spelling the library writes. `back` is what has to be written when `text` has been
// read: the same, unless `hour` is 24 or `second` is 60.
// `tests/unit/format_folds.npk` reads them.
mod:fmt_texts;

pub struct:FmtText = { int64:format; int64:hour; int64:second; string:text; string:back; };

pub fixed int64:FMT_TEXTS = %di64;

// %s.
pub func:fmt_text = FmtText(int64:i) never fails {
    pick (i) {
%s
        (*) { #unreachable(); }
    }
    #unreachable();
};
"""


def lit(v):
    return "%di64" % v


def rows(items, width=1):
    lines = [items[i:i + width] for i in range(0, len(items), width)]
    return ",\n".join("    " + ", ".join(line) for line in lines)


def write(folder):
    for y, m, d in DATES:                           # a date `datetime` refuses stops this
        assert date_of(number_of(y, m, d)) == (y, m, d)
    assert {datetime.date(shift(y)[0], m, d).weekday() for y, m, d in DATES} == set(range(7))
    assert {m for _, m, _ in DATES} == set(range(1, 13))
    dates = ["FmtDate{ year: %s, month: %s, day: %s }" % tuple(map(lit, r)) for r in DATES]
    times = ["FmtTime{ hour: %s, minute: %s, second: %s, nanos: %s }" % tuple(map(lit, r))
             for r in TIMES]
    corpus = CORPUS % (len(DATES), len(TIMES), len(OFFSETS), len(DATES), rows(dates),
                       len(TIMES), rows(times), len(OFFSETS), rows([lit(v) for v in OFFSETS], 8))
    body = ['        (%di64) { pass FmtText{ format: %di64, hour: %di64, second: %di64,\n'
            '                                text: "%s",\n'
            '                                back: "%s" }; },'
            % ((i,) + r) for i, r in enumerate(texts())]
    names = ", ".join("%d %s" % (k, t[0]) for k, t in enumerate(TEXTS))
    wrapped, line = [], ""
    for word in ("The formats: " + names).split(" "):
        if len(line) + len(word) > 78:
            wrapped.append(line)
            line = ""
        line += (" " if line else "") + word
    text = TEXTFILE % (len(body), len(TEXTS), len(body), "\n// ".join(wrapped + [line]),
                       "\n".join(body))
    for name, data in (("fmt_corpus.npk", corpus), ("fmt_texts.npk", text)):
        path = os.path.join(folder, name)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(data)
        print("wrote %s: %d bytes" % (path, len(data.encode("utf-8"))))


def main(argv):
    if argv == ["--count"]:
        each = counts()
        for (name, _), n in zip(RULES, each):
            print("%-22s %7d" % (name, n))
        print("%-22s %7d" % ("in all", sum(each)))
        return 0
    if len(argv) == 1 and not argv[0].startswith("-"):
        write(argv[0])
        return 0
    sys.stderr.write(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
