#!/usr/bin/env python3
"""The zone cross-oracle's corpus -- `meta/specs/ZONE_MODEL.md` Z-23, `TESTING.md` V-7.

    python3 tools/gen_zone_oracle.py FILE      write FILE, `zone_oracle.npk`
    python3 tools/gen_zone_oracle.py --count   how many rows it holds, and how many changes
                                               every name has in all, which is the sweep's count;
                                               and the hour sweep's two counts

THE SAME RELEASE, READ BY ANOTHER HAND. `tools/tzdata/tzdata.zi` is what the zone tables are
made from. Here `zic -b fat` turns it into files and Python's `zoneinfo` answers from them.
Nothing of `gen_tzdb.py` is used, and no number of the tables. What both trust is `zic`.

WHAT A ROW IS. From one second on, what the zone's clocks say: the offset, whether it is
daylight time, and the abbreviation. The second before it says what the row above says. Most
rows are changes: every one a file lists, and a rule's own in `RULE_YEARS`, past where a file
stops. The others are `SAMPLES` seconds of each zone where nothing has to happen.

WHAT IS HELD HERE, before a row is written: that the second before a change says what the row
above does, by `zoneinfo`; and that `zoneinfo` gives the wall readings around each change the
moments the sweep works out from the two offsets. Where another change were so near that it
did not, this would refuse the zone by name; in this release no zone has one.

DETERMINISTIC: no clock, no random number (the samples are a congruence), nothing of the
machine's but its `zic`.
"""
import datetime
import io
import os
import struct
import subprocess
import sys
import tempfile
import zoneinfo

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "tzdata", "tzdata.zi")
RULE_YEARS = (2038, 2039, 2040, 2041, 2042, 2043, 2044, 2050, 2099, 2100, 2101, 2399, 2400,
              2401, 9997, 9998)
SAMPLES = 16
# `every_zone_hour.npk`'s zones, and its hours: from 1970 to 2040, by UTC.
HOUR_ZONES = ("Africa/Casablanca", "America/New_York", "Antarctica/Troll", "Asia/Gaza",
              "Asia/Kathmandu", "Australia/Lord_Howe", "Europe/London", "Pacific/Apia")
HOURS = 613608
MARK = 1000                       # added to a row's number where nothing had to happen
UTC = datetime.timezone.utc
EPOCH = datetime.datetime(1970, 1, 1, tzinfo=UTC)
# `datetime` has the years 1 to 9999, and a day is left at each end for the local reading.
FIRST, LAST = -62135596800 + 86400, 253402300799 - 86400


class Refused(Exception):
    pass


def names_of(text):
    """Every name the release's text gives a zone: its `Z` and `L` lines."""
    names = []
    for line in text.splitlines():
        words = line.split()
        if words and words[0] == "Z":
            names.append(words[1])
        elif words and words[0] == "L":
            names.append(words[2])
    return sorted(set(names), key=lambda n: n.encode("ascii"))


def changes_of(buf):
    """The seconds of a TZif file's 64-bit block, and no more of it: what changes at each is
    `zoneinfo`'s to say."""
    isut, isstd, leap, times, types, chars = struct.unpack(">6I", buf[20:44])
    at = 44 + times * 5 + types * 6 + chars + leap * 8 + isstd + isut
    times = struct.unpack(">6I", buf[at + 20:at + 44])[3]
    return struct.unpack(">%dq" % times, buf[at + 44:at + 44 + 8 * times])


def says(zone, t):
    """The offset, daylight time and abbreviation at second `t`."""
    d = (EPOCH + datetime.timedelta(seconds=t)).astimezone(zone)
    return int(d.utcoffset().total_seconds()), int(bool(d.dst())), d.tzname()


def rule_changes(zone, year):
    """The seconds of a year at which the zone's answer changes, by halving each month: one a
    month at most, and not on 31 December. No rule has more, and `rows_of` refuses the zone
    where one was missed."""
    found = []
    marks = [(datetime.datetime(year, m, 1, tzinfo=UTC) - EPOCH) // datetime.timedelta(seconds=1)
             for m in range(1, 13)]
    marks.append((datetime.datetime(year, 12, 31, tzinfo=UTC) - EPOCH)
                 // datetime.timedelta(seconds=1))
    for lo, hi in zip(marks, marks[1:]):
        if says(zone, lo) == says(zone, hi):
            continue
        was = says(zone, lo)
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if says(zone, mid) == was:
                lo = mid
            else:
                hi = mid
        found.append(hi)
    return found


def second_of(zone, wall, fold):
    """`zoneinfo`'s moment of a wall reading, given as its seconds as if it were UTC's."""
    d = (EPOCH + datetime.timedelta(seconds=wall)).replace(tzinfo=zone, fold=fold)
    return wall - int(d.utcoffset().total_seconds())


def hold_edges(name, zone, t, was, now):
    """`zoneinfo`'s two moments of the first and last wall reading a change doubles or skips:
    by the clock before, then by the clock after. And of the readings beside those, which
    have one moment each."""
    low, high = sorted((t + was, t + now))
    for wall, want in ((low - 1, (was, was)), (low, (was, now)),
                       (high - 1, (was, now)), (high, (now, now))):
        got = second_of(zone, wall, 0), second_of(zone, wall, 1)
        if got != (wall - want[0], wall - want[1]):
            raise Refused("%s: at second %d, wall %d is %r" % (name, t, wall, got))


def rows_of(name, zone, seconds, seed):
    """A zone's rows, and how many of them are changes."""
    seconds = {t for t in seconds if FIRST < t < LAST}
    for year in RULE_YEARS:
        seconds.update(rule_changes(zone, year))
    first = says(zone, FIRST)
    rows, before, changes = [(FIRST,) + first + (0,)], first, 0
    marks = set(seconds)
    for k in range(SAMPLES):                          # from 1850 to 2037, where a file lists every change
        seed = (seed * 1103515245 + 12345) % (1 << 31)
        t = -3786825600 + (seed * 5932742400 >> 31)
        if not any(abs(t - s) < 2 for s in seconds):
            marks.add(t)
    for t in sorted(marks):
        was, now = says(zone, t - 1), says(zone, t)
        if was != before:
            raise Refused("%s: before second %d it says %r, and the row above %r"
                          % (name, t, was, before))
        if t in seconds:
            changes += 1
            hold_edges(name, zone, t, was[0], now[0])
        elif was != now:
            raise Refused("%s: second %d is a change no file lists" % (name, t))
        rows.append((t,) + now + (int(t in seconds),))
        before = now
    return rows, changes


def build():
    with open(SOURCE, encoding="ascii") as f:
        text = f.read()
    release = text.split("\n", 1)[0].split()[-1]
    names, seen, zones, where = names_of(text), {}, [], {}
    with tempfile.TemporaryDirectory() as into:
        p = subprocess.run(["zic", "-b", "fat", "-d", into, SOURCE], capture_output=True, text=True)
        if p.returncode:
            raise Refused("zic: status %d\n%s" % (p.returncode, p.stderr))
        for name in names:
            with open(os.path.join(into, name), "rb") as f:
                buf = f.read()
            if buf not in seen:
                zone = zoneinfo.ZoneInfo.from_file(io.BytesIO(buf), key=name)
                seen[buf] = len(zones)
                zones.append(rows_of(name, zone, changes_of(buf), len(zones) + 1))
            where[name] = seen[buf]
    return release, names, zones, where


def second_times(rows):
    """Of the hours the sweep asks for, how many read what the clock has read before: those
    between a change that puts it back and the end of what it goes over again."""
    n = 0
    for (_, was, *_), (t, now, *_) in zip(rows, rows[1:]):
        lo, hi = max(t, 0), min(t + was - now, HOURS * 3600)
        if lo < hi:
            n += (hi - 1) // 3600 - (lo - 1) // 3600
    return n


def write(path):
    release, names, zones, where = build()
    abbrs = sorted({r[3] for rows, _ in zones for r in rows})
    if len(abbrs) > 256:
        raise Refused("%d abbreviations, and a row has a byte for one" % len(abbrs))
    out = ["// What every zone's clocks say, by Python's `zoneinfo`, from IANA release %s: the zone"
           % release,
           "// cross-oracle's corpus (`ZONE_MODEL.md` Z-23).",
           "//",
           "// GENERATED by `tools/gen_zone_oracle.py`, and never edited by hand. That file says what a",
           "// row is, and what it holds itself to before it writes one.",
           "mod:zone_oracle;",
           "",
           "// What a clock can say: seconds ahead of UTC, 1 for daylight time, and a name,",
           "// `oracle_abbr`'s.",
           "pub struct:OracleSays = { int32:offset_secs; uint8:is_dst; uint8:abbr; };",
           "",
           "// A zone's rows: where they begin, and how many.",
           "pub struct:OracleZone = { int32:first; int32:count; };",
           ""]
    flat = [r for rows, _ in zones for r in rows]
    says_all = sorted({r[1:4] for r in flat})
    out.append("pub fixed OracleSays[%d]:ORACLE_SAYS = [" % len(says_all))
    out += ["    OracleSays{ offset_secs: %di32, is_dst: %du8, abbr: %du8 },"
            % (offset, dst, abbrs.index(abbr)) for offset, dst, abbr in says_all]
    out[-1] = out[-1][:-1]
    out += ["];", "",
            "// A row is a second, `ORACLE_AT`, and what the clocks say from it until the next",
            "// row's, `ORACLE_ROW`: a number of `ORACLE_SAYS`, and %d more where nothing had to"
            % MARK,
            "// happen at that second."]
    index = {k: i for i, k in enumerate(says_all)}
    if len(says_all) > MARK:
        raise Refused("%d things a clock can say, and the mark is %d" % (len(says_all), MARK))
    for name, kind, cells in (
            ("ORACLE_AT", "int64", ["%di64" % r[0] for r in flat]),
            ("ORACLE_ROW", "uint16", ["%du16" % (index[r[1:4]] + (0 if r[4] else MARK))
                                      for r in flat])):
        out.append("pub fixed %s[%d]:%s = [" % (kind, len(cells), name))
        out += ["    " + ", ".join(cells[k:k + 6]) + "," for k in range(0, len(cells), 6)]
        out[-1] = out[-1][:-1]
        out += ["];", ""]
    out.append("// The zones in the order of `oracle_name`'s numbers; an alias has its zone's rows.")
    starts, at = [], 0
    for rows, _ in zones:
        starts.append((at, len(rows)))
        at += len(rows)
    out.append("pub fixed OracleZone[%d]:ORACLE_ZONES = [" % len(names))
    out += ["    OracleZone{ first: %di32, count: %di32 }," % starts[where[n]] for n in names]
    out[-1] = out[-1][:-1]
    out.append("];")
    for name, what, texts in (("oracle_name", "The `i`-th name", names),
                              ("oracle_abbr", "The `i`-th abbreviation", abbrs)):
        out += ["", "// %s." % what, "pub func:%s = string(int64:i) never fails {" % name,
                "    pick (i) {"]
        out += ['        (%di64) { pass "%s"; },' % (i, t) for i, t in enumerate(texts)]
        out += ["        (*) { #unreachable(); }", "    }", "    #unreachable();", "};"]
    with open(path, "w", encoding="ascii", newline="\n") as f:
        f.write("\n".join(out) + "\n")


def main(argv):
    try:
        if argv == ["--count"]:
            release, names, zones, where = build()
            each = [len(rows) - 1 for rows, _ in zones]
            print("release %s: %d names, %d zones, %d rows, %d of them changes"
                  % (release, len(names), len(zones), sum(len(r) for r, _ in zones),
                     sum(c for _, c in zones)))
            print("rows after the first, over every name: %d" % sum(each[where[n]] for n in names))
            print("hours of %d zones: %d, and %d of them a second time"
                  % (len(HOUR_ZONES), HOURS * len(HOUR_ZONES),
                     sum(second_times(zones[where[n]][0]) for n in HOUR_ZONES)))
            return 0
        if len(argv) == 1 and not argv[0].startswith("-"):
            write(argv[0])
            return 0
    except Refused as why:
        sys.stderr.write("gen_zone_oracle: %s\n" % why)
        return 1
    sys.stderr.write(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
