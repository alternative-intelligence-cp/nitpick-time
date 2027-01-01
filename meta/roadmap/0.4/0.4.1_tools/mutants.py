#!/usr/bin/env python3
"""0.4.1 -- each rule of the printer, broken alone, against its three tests.

    python3 -I -B mutants.py TREE TOOLCHAIN      # needs llc and ld.lld on PATH

TREE is copied; TOOLCHAIN holds `npkc` and `npkrt.o`. Each row is a text of
`src/fmt/fmt.npk` that stands there exactly once, and what replaces it. A mutant
is CAUGHT when one of the three tests -- the two goldens and `format_refused` --
exits other than it declares or writes other than its golden, at -O0. The
unmutated tree is run first and must pass all three.
"""
import os
import shutil
import subprocess
import sys
import tempfile

ROWS = (
    ("a refused layout is written", "    if (l.refused) { fail ETimeValue; }", "    if (false) { fail ETimeValue; }"),
    ("parts are written before all are asked", "            fail ETimeValue;                        // `part_fits` says which\n        }\n        i = i + 1i64;",
     "            fail ETimeValue;                        // `part_fits` says which\n        }\n        drop put_part(sink, l, c, offset_secs, raw vec_at(l.parts, i));\n        i = i + 1i64;"),
    ("format_with_offset takes any offset", "    if (!(raw offset_in_range(offset_secs))) { fail ETimeValue; }   // OffsetRange\n    relay write_layout", "    relay write_layout"),
    ("format_with has an offset of zero", "relay write_layout(c, false, 0i64, l, sink);", "relay write_layout(c, true, 0i64, l, sink);"),
    ("the offset's lower end", "(offset_secs >= NTIME_OFFSET_MIN)", "(offset_secs > NTIME_OFFSET_MIN)"),
    ("the offset's upper end", "(offset_secs <= NTIME_OFFSET_MAX)", "(offset_secs < NTIME_OFFSET_MAX)"),
    ("no lower end", "(offset_secs >= NTIME_OFFSET_MIN) && ", ""),
    ("no upper end", " && (offset_secs <= NTIME_OFFSET_MAX)", ""),
    ("an offset's seconds are cut", " && ((offset_secs % 60i64) == 0i64)", ""),
    ("the offset is taken away, not added", "t.secs + offset_secs", "t.secs - offset_secs"),
    ("a negative offset's sign", "        drop bytes_push(sink, 45u8);\n        mins = 0i64 - mins;", "        drop bytes_push(sink, 43u8);\n        mins = 0i64 - mins;"),
    ("unix seconds keep the offset", "+ sod) - offset_secs;", "+ sod);"),
    ("unix seconds past the range", "(s >= NTIME_SECS_MIN) && (s <= NTIME_SECS_MAX)", "true"),
    ("unix seconds before the range", "(s >= NTIME_SECS_MIN) && ", ""),
    ("Year4 takes any year", "(FmtPart.Year4)         { pass raw year_in_four(c.date.year => int64); }", "(FmtPart.Year4)         { pass true; }"),
    ("YearShort2 takes any year", "(FmtPart.YearShort2)    { pass raw year_in_four(c.date.year => int64); }", "(FmtPart.YearShort2)    { pass true; }"),
    ("IsoWeekYear4 asks the date's year", "pass raw year_in_four(raw iso_week_year(c.date));", "pass raw year_in_four(c.date.year => int64);"),
    ("IsoWeekYear4 writes the date's year", "drop put_digits(sink, raw iso_week_year(c.date), 4i64);", "drop put_digits(sink, y, 4i64);"),
    ("OffsetCompact with no offset", "(FmtPart.OffsetCompact) { pass (has_offset && (raw offset_in_minutes(offset_secs))); }", "(FmtPart.OffsetCompact) { pass raw offset_in_minutes(offset_secs); }"),
    ("OffsetOrZ with no offset", "(FmtPart.OffsetOrZ)     { pass (has_offset && (raw offset_in_minutes(offset_secs))); }", "(FmtPart.OffsetOrZ)     { pass raw offset_in_minutes(offset_secs); }"),
    ("OffsetColon with no offset", "(FmtPart.OffsetColon)   { pass (has_offset && (raw offset_in_minutes(offset_secs))); }", "(FmtPart.OffsetColon)   { pass raw offset_in_minutes(offset_secs); }"),
    ("UnixSecs with no offset", "            if (!has_offset) { pass false; }\n", ""),
    ("twelve is zero", "    if (r == 0i64) { pass 12i64; }\n", ""),
    ("noon is AM", "if (h < 12i64) { drop bytes_extend_str(sink, \"AM\"); }", "if (h < 13i64) { drop bytes_extend_str(sink, \"AM\"); }"),
    ("DaySpace2 pads with a zero", "drop bytes_push(sink, 32u8);        // ' '", "drop bytes_push(sink, 48u8);        // '0'"),
    ("Nanos3 rounds", "put_digits(sink, n / 1000000i64, 3i64); }", "put_digits(sink, (n + 500000i64) / 1000000i64, 3i64); }"),
    ("Nanos6 rounds", "put_digits(sink, n / 1000i64, 6i64); }", "put_digits(sink, (n + 500i64) / 1000i64, 6i64); }"),
    ("the auto fraction never takes three", "(nanos % 1000000i64) == 0i64", "false"),
    ("the auto fraction never takes six", "(nanos % 1000i64) == 0i64", "false"),
    ("the auto fraction writes a zero", "    if (nanos == 0i64) { pass NIL; }\n", ""),
    ("the auto fraction has no point", "    drop bytes_push(sink, 46u8);                    // '.'\n", ""),
    ("OffsetOrZ never writes Z", "if (offset_secs == 0i64) { drop bytes_push(sink, 90u8); }   // 'Z'", "if (false) { drop bytes_push(sink, 90u8); }   // 'Z'"),
    ("a literal is one byte long", "v[(at + 1i64)...(at + 1i64 + len)]", "v[(at + 1i64)...(at + 2i64)]"),
    ("a literal starts at its length", "v[(at + 1i64)...(at + 1i64 + len)]", "v[at...(at + len)]"),
    ("a literal is the pool's first", "int64:at = off => int64;", "int64:at = 0i64;"),
    ("mail takes a year before 1900", "    if (c.date.year < 1900i32) { fail ETimeValue; }                   // YearRange\n", ""),
    ("mail refuses 1900", "(c.date.year < 1900i32) { fail ETimeValue; }                   //", "(c.date.year <= 1900i32) { fail ETimeValue; }                   //"),
    ("HTTP refuses 1900", "(c.date.year < 1900i32) { fail ETimeValue; }                       //", "(c.date.year <= 1900i32) { fail ETimeValue; }                       //"),
    ("a literal's offset in one byte", "int64:at = off => int64;", "int64:at = (off => int64) % 256i64;"),
    ("only sixteen parts asked", "    while (i < n) decreases n - i {\n        if (!(raw part_fits", "    while ((i < n) && (i < 16i64)) decreases n - i {\n        if (!(raw part_fits"),
    ("only sixteen parts written", "    while (j < n) decreases n - j {\n        drop put_part", "    while ((j < n) && (j < 16i64)) decreases n - j {\n        drop put_part"),
    ("the UTC year asked beside the local one", "    CivilDateTime:c = relay local_reading(t, offset_secs);\n    relay to_iso_datetime", "    CivilDateTime:u = raw timestamp_to_utc(t);\n    if (!(raw year_in_four(u.date.year => int64))) { fail ETimeValue; }\n    CivilDateTime:c = relay local_reading(t, offset_secs);\n    relay to_iso_datetime"),
    ("the tenth is padded", "            if (d < 10i64) {", "            if (d < 11i64) {"),
    ("ten at night is eleven", "    int64:r = h % 12i64;", "    int64:r = (h + (h / 22i64)) % 12i64;"),
    ("mail asks the UTC year too", "    if (c.date.year < 1900i32) { fail ETimeValue; }                   //", "    CivilDateTime:u = raw timestamp_to_utc(t);\n    if ((c.date.year < 1900i32) && (u.date.year < 1900i32)) { fail ETimeValue; }                   //"),
    ("the ninth is not padded", "            if (d < 10i64) {", "            if (d < 9i64) {"),
    ("HTTP takes a year before 1900", "    if (c.date.year < 1900i32) { fail ETimeValue; }                       // YearRange\n", ""),
    ("the week date asks the date's year", "    if (!(raw year_in_four(wy))) { fail ETimeValue; }", "    if (!(raw year_in_four(cd.year => int64))) { fail ETimeValue; }"),
    ("RFC 3339 with no Z", "    drop bytes_push(sink, 90u8);                    // 'Z'\n", ""),
    ("four digits start at year 1", "(y >= 0i64)", "(y >= 1i64)"),
    ("four digits end at 9998", "(y <= NTIME_YEAR_MAX)", "(y < NTIME_YEAR_MAX)"),
) + tuple(
    ("the name %s" % n, 'pass "%s";' % n, 'pass "%s";' % (n[:-1] + "x"))
    for n in ("January", "February", "March", "April", "May", "June", "July",
              "August", "September", "October", "November", "December", "Monday",
              "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"))
TESTS = ("tests/golden/formats_named", "tests/golden/formats_layout",
         "tests/unit/format_refused")


def verdict(tree, tc, out):
    for t in TESTS:
        base = os.path.join(out, os.path.basename(t))
        r = subprocess.run([os.path.join(tc, "npkc"), t + ".npk", "-o", base + ".ll"],
                           cwd=tree, capture_output=True, text=True)
        if r.returncode:
            return "REFUSED BY npkc: " + (r.stdout + r.stderr).splitlines()[0]
        subprocess.run(["llc", "-O0", "-filetype=obj", "-relocation-model=static",
                        base + ".ll", "-o", base + ".o"], check=True)
        subprocess.run(["ld.lld", "-static", base + ".o", os.path.join(tc, "npkrt.o"),
                        "-o", base], check=True)
        r = subprocess.run([base], capture_output=True, timeout=60)
        name = os.path.basename(t)
        if r.returncode:
            return "caught: %s exit %d" % (name, r.returncode)
        txt = os.path.join(tree, t + ".txt")
        if os.path.exists(txt) and open(txt, "rb").read() != r.stdout:
            return "caught: %s differs" % name
    return "SURVIVED"


def main(tree, tc):
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        work, out = os.path.join(tmp, "tree"), os.path.join(tmp, "out")
        os.makedirs(out)
        for d in ("src", "tests"):
            shutil.copytree(os.path.join(tree, d), os.path.join(work, d))
        path = os.path.join(work, "src/fmt/fmt.npk")
        text = open(path).read()
        first = verdict(work, tc, out)
        print("%-44s %s" % ("the tree as it is", first))
        bad += first != "SURVIVED"
        for label, old, new in ROWS:
            if text.count(old) != 1:
                print("%-44s STANDS %d TIMES" % (label, text.count(old)))
                bad += 1
                continue
            open(path, "w").write(text.replace(old, new))
            v = verdict(work, tc, out)
            print("%-44s %s" % (label, v), flush=True)
            bad += not v.startswith("caught")
    print("%d mutant(s), %d not caught" % (len(ROWS), bad))
    return bad != 0


sys.exit(main(os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])))
