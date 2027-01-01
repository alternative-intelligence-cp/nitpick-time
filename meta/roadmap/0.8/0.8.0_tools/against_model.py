#!/usr/bin/env python3
"""0.8.0 -- what the library reads in random texts, against a second reading in Python.

    python3 -I -B against_model.py TREE TOOLCHAIN [COUNT [SEED [JOBS]]]     # opt, llc and ld.lld on PATH

`fuzz.npk`'s texts, which the fuzz sweep holds to the library's own round trip, held here to
`0.4/0.4.2_tools/model.py`, which shares no code with the library: every field of what was read, or the
byte a text was refused at and the reason. For a span, which that model has none of, the reading is
`span` below, and where a text is refused only that it is. COUNT texts to a job.

Prints each text the two differ on, twenty at most, and how many were compared.
"""
import concurrent.futures
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "0.4", "0.4.2_tools"))
import model  # noqa: E402

NAMES = ("rfc3339", "rfc3339_lenient", "rfc3339_prefix", "iso_date", "iso_date_expanded", "iso_time",
         "iso_datetime", "iso_week_date", "iso_ordinal_date", "rfc5322", "http_date", "unix_secs")
EXPECT = ("Digit Separator TimeDesignator Sign MonthName WeekdayName AmPm Literal EndOfInput Value "
          "Agreement Length").split()
# `add`'s list in `fuzz.npk`, by number.
PARTS = ("Year4 YearExpanded YearShort2 Month2 MonthName MonthAbbr Day2 DaySpace2 Hour24_2 Hour12_2 AmPm "
         "Minute2 Second2 Nanos3 Nanos6 Nanos9 WeekdayName WeekdayAbbr WeekdayIsoNum DayOfYear3 "
         "IsoWeekYear4 IsoWeek2 OffsetColon OffsetCompact OffsetOrZ UnixSecs").split() + \
        ["=0", "=12", "=-", "=:", "= ", "=+", "=5x", "=x5", "=Mon", "=-0"] + \
        "Month Day Hour24 Hour12 AmPmSmall".split()
PROGRAM = '''mod:dump;
use "TREE/src/lib.npk".*;
use "TREE/tests/fixtures/fuzz/fuzz.npk".{make, get, add, below, Text, PARSERS, OF_A_LAYOUT, KINDS};

func:num = NIL(Bytes->:b, int64:v) never fails { drop bytes_push(b, 32u8); drop bytes_put_int(b, v); pass NIL; };

func:bit = int64(bool:b) never fails { if (b) { pass 1i64; } pass 0i64; };

func:kind = int64(ParseExpect:e) never fails {
    pick (e) {
KINDS_HERE
    }
    pass 99i64;
};

func:number = int64(string:text) never fails {
    fixed uint8[]:b = string_bytes(text);
    int64:v = 0i64;
    for (int64:i in 0i64...b.len) { v = (v * 10i64) + ((b[i] - 48u8) => int64); }
    pass v;
};

func:main = int32(cstring[]:argv) {
    uint64:s = (raw number(string_from_bytes(argv[1i64].ptr, argv[1i64].len))) =>! uint64;
    int64:count = raw number(string_from_bytes(argv[2i64].ptr, argv[2i64].len));
    Text:t = Text{ b: [], n: 0i64 };
    Bytes:sink = raw bytes_init(256i64);
    Bytes:out = raw bytes_init(70000i64);
    Timestamp:now = timestamp_of(1798761600i64, 0i64) ?| #unreachable();
    int64:i = 0i64;
    while (i < count) decreases count - i {
        Layout:l = raw layout_new();
        drop bytes_extend_str(@out, "L");
        int64:more = 2i64 + (raw below(@s, 11i64));
        for (int64:_k in 0i64...more) { int64:k = raw below(@s, KINDS); drop add(@l, k); drop num(@out, k); }
        drop bytes_push(@out, 10u8);
        bool:fits = raw layout_validate(@l);
        for (int64:_j in 0i64...64i64) {
            int64:k = raw below(@s, PARSERS);
            if (fits && ((raw below(@s, 2i64)) == 0i64)) { k = OF_A_LAYOUT + (raw below(@s, 2i64)); }
            if (!fits && (k >= OF_A_LAYOUT)) { k = k - OF_A_LAYOUT; }
            drop make(@t, k, @l, @s, @sink);
            drop bytes_extend_str(@out, "T"); drop num(@out, k); drop bytes_push(@out, 32u8);
            fixed uint8[]:hex = string_bytes("0123456789abcdef");
            drop bytes_push(@out, 120u8);
            for (int64:m in 0i64...t.n) {
                drop bytes_push(@out, hex[(t.b[m] >> 4u8) => int64]);
                drop bytes_push(@out, hex[(t.b[m] & 15u8) => int64]);
            }
            ParseError:why = ParseError{ at: -1i64, expected: ParseExpect.Digit };
            if (k == 12i64) {
                Result<Period>:r = period_parse_iso(t.b[0i64...t.n], @why);
                if (r.is_error) { drop bytes_extend_str(@out, " E 0 0"); }
                else {
                    Period:p = r.value;
                    drop bytes_extend_str(@out, " P"); drop num(@out, p.years => int64);
                    drop num(@out, p.months => int64); drop num(@out, p.days => int64); drop num(@out, p.ns);
                }
            } else {
                Result<Parsed>:r = get(k, t.b[0i64...t.n], @l, now, @why);
                if (r.is_error) { drop bytes_extend_str(@out, " E"); drop num(@out, why.at); drop num(@out, raw kind(why.expected)); }
                else {
                    Parsed:p = r.value;
                    drop bytes_extend_str(@out, " P");
                    drop num(@out, p.civil.date.year => int64); drop num(@out, p.civil.date.month => int64);
                    drop num(@out, p.civil.date.day => int64); drop num(@out, p.civil.time.hour => int64);
                    drop num(@out, p.civil.time.minute => int64); drop num(@out, p.civil.time.second => int64);
                    drop num(@out, p.civil.time.nanos => int64);
                    drop num(@out, raw bit(p.has_date)); drop num(@out, raw bit(p.has_time));
                    drop num(@out, raw bit(p.has_offset)); drop num(@out, p.offset_secs => int64);
                    drop num(@out, raw bit(p.offset_unknown)); drop num(@out, raw bit(p.folded_leap));
                    drop num(@out, raw bit(p.folded_hour24)); drop num(@out, p.consumed);
                }
            }
            drop bytes_push(@out, 10u8);
        }
        drop layout_free(move(l));
        i = i + 64i64;
        Result<cstring>:c = to_cstring(raw bytes_take(@out));          // a copy, so
        drop bytes_clear(@out);
        if (c.is_error) { exit 3i32; }
        cstring:z = move(c.value);
        Result<int64>:w = sys(1i64, 1i64, z.ptr, z.len);
        if (w.is_error) { exit 3i32; }
        if (w.value != z.len) { exit 3i32; }
    }
    exit 0i32;
};

'''
SPAN = re.compile(rb"([+-]?)P(?!$|\n)(?:(-?[0-9]+)Y)?(?:(-?[0-9]+)M)?(?:(-?[0-9]+)W)?(?:(-?[0-9]+)D)?"
                  rb"(?:T(?=[-0-9])(?:(-?[0-9]+)H)?(?:(-?[0-9]+)M)?(?:(-?)([0-9]+)(?:[.,]([0-9]+))?S)?)?")


def span(t):
    """(years, months, days, nanoseconds), or None: `SPAN_MODEL.md` and `FORMAT_MODEL.md` F-2's words."""
    m = SPAN.fullmatch(t)
    if len(t) > 128 or not m:
        return None
    sign, y, mo, w, d, h, mi, back, s, f = m.groups()
    parts = [y, mo, w, d, h, mi]
    if sign and (back or any(p and p[:1] == b"-" for p in parts)):
        return None
    v = [int(p or 0) for p in parts] + [int(s or 0)]
    if max(map(abs, v)) > 99999999999999 or (f and f[9:].strip(b"0")):
        return None
    ns = v[6] * 10 ** 9 + int((f or b"0").ljust(9, b"0")[:9])
    ns = -ns if back else ns
    ns += (v[4] * 3600 + v[5] * 60) * 10 ** 9
    out = (v[0], v[1], v[2] * 7 + v[3], ns)
    if sign == b"-":
        out = tuple(-x for x in out)
    ok = all(-2 ** 31 <= x < 2 ** 31 for x in out[:3]) and -2 ** 63 <= out[3] < 2 ** 63
    return out if ok else None


def want(k, t, parts):
    if k == 12:
        got = span(t)
        return ("E", 0, 0) if got is None else ("P",) + got
    try:
        p = model.read(NAMES[k], t, NOW) if k < 12 else model.read_layout(parts, t, k == 14)
    except model.Bad as e:
        return ("E", e.at, EXPECT.index(e.expected))
    return ("P",) + tuple(int(p[f]) for f in ("y", "m", "d", "h", "mi", "s", "n", "has_date", "has_time",
                                              "has_offset", "off", "unknown", "leap", "next", "consumed"))


NOW = divmod(1798761600, 86400)


def job(exe, seed, count):
    p = subprocess.Popen([exe, str(seed), str(count)], stdout=subprocess.PIPE, text=True)
    parts, n, was_read, bad = [], 0, 0, []
    for line in p.stdout:
        w = line.split(" ")
        if w[0] == "L":
            parts = [PARTS[int(x)] for x in w[1:]]
            continue
        k, t = int(w[1]), bytes.fromhex(w[2][1:])
        got = (w[3],) + tuple(map(int, w[4:]))
        due = want(k, t, parts)
        n += 1
        was_read += got[0] == "P"
        if got != due and len(bad) < 20:
            bad.append("parser %d %r%s: the library %s, the model %s"
                       % (k, t, " by %s" % parts if k > 12 else "", got, due))
    if p.wait():
        bad.append("seed %d: exit %d" % (seed, p.returncode))
    return n, was_read, bad


def main(tree, tc, count=200000, seed=1, jobs=4):
    here = open(os.path.join(tree, "tests", "fixtures", "fuzz", "fuzz_many.npk")).read()
    text = PROGRAM.replace("KINDS_HERE", ",\n".join(
        "        (ParseExpect.%s) { pass %di64; }" % (e, i) for i, e in enumerate(EXPECT)))
    with tempfile.TemporaryDirectory() as out:
        base = os.path.join(out, "dump")
        with open(base + ".npk", "w") as fh:
            fh.write(text.replace("TREE", os.path.relpath(tree, out)) + here[here.index("func:failsafe = "):])
        for argv in (("npkc", base + ".npk", "-o", base + ".ll"), ("opt", "-O2", base + ".ll", "-o", base + ".bc"),
                     ("llc", "-O2", "-filetype=obj", "-relocation-model=static", base + ".bc", "-o", base + ".o"),
                     ("ld.lld", "-static", base + ".o", os.path.join(tc, "npkrt.o"), "-o", base)):
            argv = (os.path.join(tc, argv[0]),) + argv[1:] if argv[0] == "npkc" else argv
            r = subprocess.run(argv, capture_output=True, text=True)
            if r.returncode:
                sys.exit(r.stdout + r.stderr)
        with concurrent.futures.ProcessPoolExecutor(jobs) as pool:
            rows = list(pool.map(job, [base] * jobs, range(seed, seed + jobs), [count] * jobs))
    for _, _, bad in rows:
        for b in bad:
            print(b)
    print("%d texts compared, %d of them read, %s" % (sum(r[0] for r in rows), sum(r[1] for r in rows),
                                                     "DIFFERENT" if any(r[2] for r in rows) else "no difference"))
    return any(r[2] for r in rows)


if __name__ == "__main__":
    sys.exit(main(os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), *map(int, sys.argv[3:])))
