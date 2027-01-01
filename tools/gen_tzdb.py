#!/usr/bin/env python3
"""The zone tables -- `meta/specs/ZONE_MODEL.md` Z-4 to Z-12.

    python3 tools/gen_tzdb.py DIR            write DIR/tzdb.npk and DIR/version.npk
    python3 tools/gen_tzdb.py --counts       how many rows each table has

WHAT IT READS. `tools/tzdata/tzdata.zi`, the pinned release in the one-file text
form its own Makefile makes, committed here with where it came from beside it
(`tools/tzdata/README.md`). `zic`, the compiler of that form, turns it into TZif
files in a directory of this program's own, and the 64-bit block and the footer of
each are read from there. The machine's own `/usr/share/zoneinfo` is never read:
its release is whatever its owner installed.

`zic` IS ASKED FOR ITS LONG FORM (`-b fat`), every change until 2037, or later where
the source goes on, and then the footer. Each zone is brought to its shortest form here:
a change to the type already in force is dropped, and so is every change at the end that
the footer's rule makes by itself. Where the rule does not agree with the last change
left, a row is ADDED that says the same type again, at the first second the rule gives
it too. Then every change `zic` listed is asked of the short form, and so is the second
before each (`prove`).

WHY NOT `zic`'S OWN SHORT FORM. At `zic` 2.39 it is wrong twice. It stops where the rule
takes over, and is a week early for America/Ojinaga in 2022, which left Mountain time a
week before the rule's winter began: read by the rule, that week is an hour off. And it
stops in 2072 for Asia/Gaza and Asia/Hebron, whose changes the source lists to 2086.

WHAT IT REFUSES, WITH NOTHING WRITTEN, naming the zone wherever it is one zone's fault.
A file it cannot read; a footer in any form but `Mm.w.d` (`Jn` and bare `n` are the
others); daylight time that is not ahead of standard time; a footer that disagrees with
the last change listed; a number its column cannot hold. A zone left out quietly would be
a lookup that fails for one person in one country.

DETERMINISTIC: every list is in an order written here, and nothing of the clock is
written. The one thing of the machine's is its `zic`. Where a zone's line ends in the same
minute as a rule's change, `zic` 2.39 makes the two one change, and the text read by
itself has an hour between them (America/Juneau in 1983). A `zic` that did otherwise
would be red in `check_tables_regenerate`.
"""
import bisect
import os
import re
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "tzdata", "tzdata.zi")
DAY = 86400


class Refused(Exception):
    """One zone, and what is wrong with it."""


# ---- the source: its release, its zones and its links ------------------------

def source_names(text):
    """The release, the zones, and the links as (name, the zone it is)."""
    lines = text.split("\n")
    m = re.fullmatch(r"# version ([0-9]{4}[a-z]+)", lines[0])
    if not m:
        raise Refused("tzdata.zi: its first line names no release: %r" % lines[0])
    zones = [l.split()[1] for l in lines if l.startswith("Z ")]
    target = {}
    for l in lines:
        if l.startswith("L "):
            _, to, name = l.split()
            target[name] = to
    links = []
    for name in sorted(target):
        to, steps = target[name], 0
        while to in target:                         # a link to a link
            to, steps = target[to], steps + 1
            if steps > len(target):
                raise Refused("%s: a link that never reaches a zone" % name)
        if to not in zones:
            raise Refused("%s: a link to %s, which is no zone" % (name, to))
        links.append((name, to))
    both = sorted(zones) + [n for n, _ in links]
    for name in both:
        if both.count(name) != 1 or not re.fullmatch(r"[A-Za-z0-9_+/-]{1,255}", name):
            raise Refused("%s: named twice, or not a zone's name" % name)
    return m.group(1), sorted(zones), links


def compile_source(path, into, style):
    p = subprocess.run(["zic", "-b", style, "-d", into, path], capture_output=True,
                       text=True, env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C"})
    if p.returncode != 0 or p.stderr:
        raise Refused("zic: status %d\n%s" % (p.returncode, p.stderr))


# ---- a TZif file (RFC 9636) --------------------------------------------------

def read_tzif(name, buf):
    """The second block: the changes as (second, type), the types as
    (offset, is_dst, abbreviation), and the footer."""
    def bad(why):
        raise Refused("%s: not a TZif file this can read: %s" % (name, why))

    def header(at):
        if len(buf) < at + 44 or buf[at:at + 4] != b"TZif":
            bad("no header at byte %d" % at)
        return buf[at + 4:at + 5], struct.unpack(">6I", buf[at + 20:at + 44])

    version, (isut, isstd, leap, times, types, chars) = header(0)
    if version not in (b"2", b"3", b"4"):
        bad("version %r, and the 64-bit block starts at 2" % version)
    at = 44 + times * 5 + types * 6 + chars + leap * 8 + isstd + isut
    _, (isut, isstd, leap, times, types, chars) = header(at)
    if leap:
        bad("it counts leap seconds (TM-006)")
    if not types:
        bad("no type")
    at += 44
    end = at + times * 9 + types * 6 + chars + isstd + isut
    if len(buf) < end + 2 or buf[end:end + 1] != b"\n" or buf[-1:] != b"\n":
        bad("no footer")
    when = struct.unpack(">%dq" % times, buf[at:at + times * 8])
    at += times * 8
    which = buf[at:at + times]
    at += times
    pool = buf[at + types * 6:at + types * 6 + chars]
    rows = []
    for k in range(types):
        offset, dst, desig = struct.unpack(">ibB", buf[at + 6 * k:at + 6 * k + 6])
        if dst not in (0, 1) or desig >= chars or b"\0" not in pool[desig:]:
            bad("type %d" % k)
        rows.append((offset, dst, pool[desig:pool.index(b"\0", desig)].decode("ascii")))
    if any(a >= b for a, b in zip(when, when[1:])) or any(k >= types for k in which):
        bad("its changes are out of order, or name no type")
    return list(zip(when, which)), rows, buf[end + 1:-1].decode("ascii")


# ---- the footer, a POSIX `TZ` string -----------------------------------------

ABBR = r"(?:<([A-Za-z0-9+-]{3,})>|([A-Za-z]{3,}))"
OFFSET = r"([+-]?)([0-9]{1,2})(?::([0-9]{2}))?(?::([0-9]{2}))?"
WHEN = r"M([0-9]{1,2})\.([1-5])\.([0-6])(?:/([+-]?)([0-9]{1,3})(?::([0-9]{2}))?(?::([0-9]{2}))?)?"


def hms(sign, h, m, s):
    return (-1 if sign == "-" else 1) * (int(h) * 3600 + int(m or 0) * 60 + int(s or 0))


def read_footer(name, text):
    """None where there is no footer; else (std, std_abbr, dst, dst_abbr, start, end)
    with dst None where the zone keeps one time. An offset is seconds EAST of UTC,
    the opposite of POSIX's sign. `start` and `end` are (month, week, weekday,
    seconds after that day's midnight), each on the clock in force before it."""
    def bad(why):
        raise Refused("%s: footer `%s`: %s" % (name, text, why))

    if text == "":
        return None
    m = re.match(ABBR + OFFSET, text)
    if not m:
        bad("no standard time")
    std, std_abbr = -hms(*m.group(3, 4, 5, 6)), m.group(1) or m.group(2)
    rest = text[m.end():]
    if rest == "":
        return (std, std_abbr, None, None, None, None)
    m = re.match(ABBR + "(?:" + OFFSET + ")?,", rest)
    if not m:
        bad("no daylight time and its dates")
    dst = -hms(*m.group(3, 4, 5, 6)) if m.group(4) else std + 3600
    dst_abbr, rest = m.group(1) or m.group(2), rest[m.end():]
    m = re.fullmatch(WHEN + "," + WHEN, rest)
    if not m:
        bad("its dates are not both `Mm.w.d`, the one form this reads (Z-12)")
    g = m.groups()
    ends = []
    for k in (0, 7):
        secs = hms(*g[k + 3:k + 7]) if g[k + 4] else 7200
        month = int(g[k])
        if not 1 <= month <= 12 or abs(secs) > 167 * 3600:
            bad("no such month or hour")
        ends.append((month, int(g[k + 1]), int(g[k + 2]), secs))
    if dst <= std:
        bad("daylight time is not ahead of standard time (Z-12)")
    return (std, std_abbr, dst, dst_abbr, ends[0], ends[1])


def days_of(y, m, d):
    """Days from 1970-01-01, by counting in a year that starts in March."""
    y, m = (y - 1, m + 9) if m < 3 else (y, m - 3)
    return 365 * y + y // 4 - y // 100 + y // 400 + (153 * m + 2) // 5 + d - 1 - 719468


def rule_changes(rule, year):
    """The two seconds of `year` the rule changes at, as (second, is it daylight)."""
    std, _, dst, _, start, end = rule
    out = []
    for (month, week, dow, secs), before, to in ((start, std, 1), (end, dst, 0)):
        first = days_of(year, month, 1)
        last = days_of(year + month // 12, month % 12 + 1, 1) - 1
        day = first + (dow - (first + 4)) % 7 + 7 * (week - 1)
        out.append(((day if day <= last else day - 7) * DAY + secs - before, to))
    return sorted(out)


def rule_type(rule, side):
    return (rule[2], 1, rule[3]) if side else (rule[0], 0, rule[1])


def rule_at(rule, t):
    """The (offset, is_dst, abbreviation) the rule gives at second `t`."""
    if rule[2] is None:
        return rule_type(rule, 0)
    year, side = 1970 + t // 31556952, None
    for y in range(year - 2, year + 3):
        for at, to in rule_changes(rule, y):
            if at <= t:
                side = to
    return rule_type(rule, side)


# ---- one zone, in the one form -----------------------------------------------

def shortest(name, changes, types, footer):
    """The changes with nothing said twice, and the types left, by first use.

    From the last change on the rule is the whole answer, so the last change is one
    the rule agrees with. Where it does not, the type in force is said once more, at the
    first second the rule gives it too. America/Nuuk is one: its standard time moved in
    March 2023 as Europe's summer began, and it had no summer of its own until 2024."""
    rule = read_footer(name, footer)
    said, now = [], types[0]
    for at, k in changes:
        if types[k] != now:
            now = types[k]
            said.append((at, now))
    if rule is not None:
        if (rule_at(rule, changes[-1][0]) if changes else rule_type(rule, 0)) != now \
                or (not changes and rule[2] is not None):
            raise Refused("%s: footer `%s` is not what its last change leaves in force"
                          % (name, footer))

        def after(t, year):
            return [c for y in range(year - 1, year + 3) for c in rule_changes(rule, y)
                    if c[0] > t]

        while len(said) >= 2 and rule[2] is not None:
            # A change goes when it is the next one the rule makes by itself.
            (before, kept), last = said[-2], said[-1]
            turns = [(at, rule_type(rule, to)) for at, to in after(before, 1970 + before // 31556952)]
            if kept not in (rule_type(rule, 0), rule_type(rule, 1)) \
                    or [c for c in turns if c[1] != kept][:1] != [last]:
                break
            said.pop()
        if said and rule_at(rule, said[-1][0]) != said[-1][1]:
            at, kept = said[-1]
            said.append(next((a, kept) for a, to in after(at, 1970 + at // 31556952)
                             if rule_type(rule, to) == kept))
    order = [types[0]]
    for _, t in said:
        if t not in order:
            order.append(t)
    return [(at, order.index(t)) for at, t in said], order, rule


def answer(changes, types, rule, t):
    """The type at second `t`, as the library reads the tables (Z-11, Z-13)."""
    k = bisect.bisect_right(changes, t, key=lambda c: c[0])
    if k == len(changes) and rule is not None:
        return rule_at(rule, t)
    return types[changes[k - 1][1] if k else 0]


def prove(name, changes, types, short):
    """That shortening lost nothing: at every change `zic` lists, and the second before
    it, the short form gives what the long one does."""
    now = types[0]
    for at, k in changes:
        for t, want in ((at - 1, now), (at, types[k])):
            got = answer(*short, t)
            if got != want:
                raise Refused("%s: at second %d the tables say %r and `zic` says %r"
                              % (name, t, got, want))
        now = types[k]


# ---- the tables --------------------------------------------------------------

def build(path=SOURCE, style="fat"):
    with open(path, encoding="ascii", newline="\n") as fh:
        release, zones, links = source_names(fh.read())
    with tempfile.TemporaryDirectory() as into:
        compile_source(path, into, style)
        files = {}
        for name in zones:
            try:
                with open(os.path.join(into, name), "rb") as fh:
                    files[name] = read_tzif(name, fh.read())
            except OSError as err:
                raise Refused("%s: %s" % (name, err))
    return tables(release, zones, links, files)


def tables(release, zones, links, files):
    t = {"release": release, "links": links, "transitions": [], "types": [], "rules": [],
         "entries": [], "names": "", "abbrs": ""}
    abbr_at, rule_at_row, row = {}, {}, {}

    def abbr(a):
        if a not in abbr_at:
            abbr_at[a] = len(t["abbrs"])
            t["abbrs"] += a + "\0"
        return abbr_at[a]

    for name in zones:
        short = changes, types, rule = shortest(name, *files[name])
        prove(name, *files[name][:2], short)
        key = -1
        if rule is not None:
            std, sa, dst, da, start, end = rule
            r = (std, std if dst is None else dst, abbr(sa), abbr(sa if da is None else da),
                 *(start or (0, 0, 0, 0)), *(end or (0, 0, 0, 0)), 0 if dst is None else 1)
            if r not in rule_at_row:
                rule_at_row[r] = len(t["rules"])
                t["rules"].append(r)
            key = rule_at_row[r]
        row[name] = (len(t["transitions"]), len(changes), len(t["types"]), len(types), key)
        t["transitions"] += changes
        t["types"] += [(offset, dst, abbr(a)) for offset, dst, a in types]
    for name, to in links:
        row[name] = row[to]
    for name in sorted(row):
        t["entries"].append((len(t["names"]), len(name)) + row[name])
        t["names"] += name
    for what, rows, widths in (
            ("TRANSITIONS", t["transitions"], ("q", "i")), ("TYPES", t["types"], ("i", "B", "H")),
            ("ZONES", t["entries"], ("I", "H", "I", "H", "I", "H", "i")),
            ("POSIX_RULES", t["rules"], tuple("iiHHBBBiBBBiB"))):
        for k, r in enumerate(rows):
            for v, w in zip(r, widths):
                try:
                    struct.pack(">" + w, v)
                except struct.error:
                    raise Refused("%s[%d]: %d does not fit its column" % (what, k, v))
    return t


# ---- the source files it writes ----------------------------------------------

HEAD = """\
// %s, GENERATED by `tools/gen_tzdb.py` from tzdata %s. Do not edit it:
// `check_tables_regenerate` compares it with a fresh run, byte for byte.
"""

TABLES = """//
// The IANA time zone database, `meta/specs/ZONE_MODEL.md` Z-7's four flat tables and two
// pools, compiled in (TM-007). What a row holds is said where its type is declared, in
// `rows.npk`. `SAFETY.md` S-17 says who may read one: `src/zone/`, by functions that check
// every index first (cycle 0.6), and the tests.
//
// WHAT IS IN IT. %(zones)d zones and %(links)d other names for them, sorted by name as bytes:
// %(transitions)d changes, %(types)d types and %(rules)d rules for after the last change. A zone's
// changes stop where its rule says the same.
//
// THE OTHER NAMES, each with the zone it is (Z-10). A name and its zone have the same rows:
//
%(linked)s
mod:tzdb;

use "./rows.npk".{ZoneTransition, ZoneType, ZoneEntry, PosixRule};
"""


def array(name, kind, rows):
    return "pub fixed %s[%d]:%s = [\n%s\n];\n" % (kind, len(rows), name, ",\n".join(rows))


def pool(name, text):
    """Bytes, twenty to a line."""
    b = ["%du8" % c for c in text.encode("ascii")]
    rows = ["    " + ", ".join(b[k:k + 20]) for k in range(0, len(b), 20)]
    return "pub fixed uint8[%d]:%s = [\n%s\n];\n" % (len(b), name, ",\n".join(rows))


def emit(t):
    parts = [HEAD % ("The zone tables", t["release"]) + TABLES % {
        "zones": len(t["entries"]) - len(t["links"]), "links": len(t["links"]),
        "transitions": len(t["transitions"]), "types": len(t["types"]), "rules": len(t["rules"]),
        "linked": "\n".join("//     %s = %s" % l for l in t["links"])}]
    parts.append(array("TRANSITIONS", "ZoneTransition", [
        "    ZoneTransition{ at_utc: %di64, type_index: %di32 }" % r for r in t["transitions"]]))
    parts.append(array("TYPES", "ZoneType", [
        "    ZoneType{ offset_secs: %di32, is_dst: %du8, abbr_offset: %du16 }" % r
        for r in t["types"]]))
    parts.append(array("ZONES", "ZoneEntry", [
        "    ZoneEntry{ name_offset: %du32, name_len: %du16, trans_first: %du32, "
        "trans_count: %du16, type_first: %du32, type_count: %du16, posix_rule: %di32 }" % r
        for r in t["entries"]]))
    parts.append(array("POSIX_RULES", "PosixRule", [
        "    PosixRule{ std_offset_secs: %di32, dst_offset_secs: %di32, std_abbr_offset: %du16, "
        "dst_abbr_offset: %du16, start_month: %du8, start_week: %du8, start_dow: %du8, "
        "start_secs: %di32, end_month: %du8, end_week: %du8, end_dow: %du8, end_secs: %di32, "
        "has_dst: %du8 }" % r for r in t["rules"]]))
    parts.append(pool("NAME_POOL", t["names"]))
    parts.append(pool("ABBR_POOL", t["abbrs"]))
    version = (HEAD % ("The pinned release", t["release"]) + """//
// The one place its name is written (`meta/specs/ZONE_MODEL.md` Z-4).
mod:version;

pub fixed string:TZDB_VERSION = "%s";
""" % t["release"])
    return {"tzdb.npk": "\n".join(parts), "version.npk": version}


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    try:
        t = build()
    except Refused as err:
        sys.exit("gen_tzdb: %s" % err)
    if sys.argv[1] == "--counts":
        print("release=%s zones=%d links=%d transitions=%d types=%d rules=%d names=%d abbrs=%d"
              % (t["release"], len(t["entries"]) - len(t["links"]), len(t["links"]),
                 len(t["transitions"]), len(t["types"]), len(t["rules"]), len(t["names"]),
                 len(t["abbrs"])))
        return
    for name, text in emit(t).items():
        with open(os.path.join(sys.argv[1], name), "w", encoding="ascii", newline="\n") as fh:
            fh.write(text)


if __name__ == "__main__":
    main()
