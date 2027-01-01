"""0.4.2 -- a second reading of every format the parsers take, in Python.

Written from `FORMAT_MODEL.md` §6 and the standards (RFC 3339 §5.6, RFC 5322 §3.3
and §4.3, RFC 9110 §5.6.7, ISO 8601-1's calendar, week and ordinal dates), with
regular expressions, and Python's `datetime` for every calendar fact. It shares no
code with the library and no shape with it.

`read(name, text, now)` and `read_layout(parts, text)` answer a dictionary of what
`Parsed` holds, or raise `Bad(at, expected)`.
"""
import datetime
import re

DAY = 86400
SECS_MIN, SECS_MAX = -377705116800, 253402300799
MONTHS = ("January February March April May June July August September October "
          "November December").split()
DAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()
MAX = 128


class Bad(Exception):
    def __init__(self, at, expected):
        super().__init__(at, expected)
        self.at, self.expected = at, expected


class Refused(Exception):
    """A layout no text is read by: `ETimeValue`, not the text's fault."""


# ---- the calendar, `datetime`'s, for years it has no room for too: the Gregorian
# calendar repeats every 400 years, a whole number of weeks.

def _shift(y):
    k = (y - 2000) // 400
    return y - 400 * k, k


def day_number(y, m, d):
    """Days since 1970-01-01, or ValueError."""
    if not -9999 <= y <= 9999:
        raise ValueError(y)
    base, k = _shift(y)
    return (datetime.date(base, m, d) - datetime.date(1970, 1, 1)).days + k * 146097


def date_at(n):
    k = (n - 10957) // 146097                       # 10957: 2000-01-01
    d = datetime.date(1970, 1, 1) + datetime.timedelta(days=n - k * 146097)
    y = d.year + 400 * k
    if not -9999 <= y <= 9999:
        raise ValueError(n)
    iso = d.isocalendar()
    return {"y": y, "m": d.month, "d": d.day, "wd": iso[2], "yday": d.timetuple().tm_yday,
            "iy": iso[0] + 400 * k, "iw": iso[1]}


def from_week(y, w, wd):
    base, k = _shift(y)
    d = datetime.date.fromisocalendar(base, w, wd)
    n = (d - datetime.date(1970, 1, 1)).days + k * 146097
    date_at(n)
    return n


def from_ordinal(y, n):
    first = day_number(y, 1, 1)
    last = day_number(y, 12, 31)
    if not 1 <= n <= last - first + 1:
        raise ValueError(n)
    return first + n - 1


# ---- small readers over bytes

def byte(t, k):
    return t[k:k + 1]


def need(t, k, chars, expected):
    if byte(t, k) == b"" or byte(t, k) not in chars:
        raise Bad(k, expected)
    return k + 1


def number(t, k, width, lo=None, hi=None):
    got = re.compile(rb"[0-9]*").match(t, k).group()[:width]
    if len(got) < width:
        raise Bad(k + len(got), "Digit")
    v = int(got)
    if lo is not None and not lo <= v <= hi:
        raise Bad(k, "Value")
    return v


def name(t, k, months, full, fold):
    words = MONTHS if months else DAYS
    for i, w in enumerate(words):
        w = w if full else w[:3]
        have = t[k:k + len(w)]
        if have == w.encode() or (fold and have.lower() == w.lower().encode()
                                  and have.isalpha()):
            return i + 1, k + len(w)
    raise Bad(k, "MonthName" if months else "WeekdayName")


def ymd(y, m, d, at):
    try:
        return day_number(y, m, d)
    except ValueError:
        raise Bad(at, "Value")


def iso_date(t, k, year=None):
    if year is None:
        year, k = number(t, k, 4), k + 4
    k = need(t, k, b"-", "Separator")
    m = number(t, k, 2, 1, 12)
    k = need(t, k + 2, b"-", "Separator")
    return ymd(year, m, number(t, k, 2), k), k + 2


def clock(t, k, last, fraction):
    """(hour, minute, second, nanos), and the position after them. `fraction` is
    the characters that may begin one."""
    start = k
    h = number(t, k, 2, 0, last)
    k = need(t, k + 2, b":", "Separator")
    mi = number(t, k, 2, 0, 59)
    k = need(t, k + 2, b":", "Separator")
    s = number(t, k, 2, 0, 60)
    k += 2
    n = 0
    if fraction and byte(t, k) != b"" and byte(t, k) in fraction:
        got = re.compile(rb"[0-9]*").match(t, k + 1).group()
        if not got:
            raise Bad(k + 1, "Digit")
        lost = re.search(rb"[1-9]", got[9:])
        if lost:
            raise Bad(k + 1 + 9 + lost.start(), "Value")
        n = int((got + b"0" * 9)[:9])
        k += 1 + len(got)
    if h == 24 and (mi, s, n) != (0, 0, 0):
        raise Bad(start, "Value")
    return (h, mi, s, n), k


def offset(t, k, colon):
    start = k
    k = need(t, k, b"+-", "Sign")
    h = number(t, k, 2)
    k += 2
    if colon:
        k = need(t, k, b":", "Separator")
    secs = h * 3600 + number(t, k, 2, 0, 59) * 60
    if secs > 64800:
        raise Bad(start, "Value")
    minus = byte(t, start) == b"-"
    return (-secs if minus else secs, minus and secs == 0), k + 2


def answer(day, time, off, stop, dat=0):
    """`off` is None, or (seconds, unknown)."""
    leap = next_day = False
    h = mi = s = n = 0
    if time is not None:
        h, mi, s, n = time
        if s == 60:
            leap, s = True, 59
        if h == 24:
            next_day, h = True, 0
            if day is not None:
                try:
                    date_at(day + 1)
                except ValueError:
                    raise Bad(dat, "Value")
                day += 1
    d = date_at(day if day is not None else 0)
    return {"y": d["y"], "m": d["m"], "d": d["d"], "h": h, "mi": mi, "s": s, "n": n,
            "has_date": day is not None, "has_time": time is not None,
            "has_offset": off is not None, "off": off[0] if off else 0,
            "unknown": off[1] if off else False,
            "leap": leap, "next": next_day, "consumed": stop}


def end(t, k):
    if k != len(t):
        raise Bad(k, "EndOfInput")


# ---- the named formats

def rfc3339(t, lenient):
    day, k = iso_date(t, 0)
    k = need(t, k, b"Tt " if lenient else b"Tt", "TimeDesignator")
    time, k = clock(t, k, 23, b".")
    if byte(t, k) in (b"Z", b"z"):
        return answer(day, time, (0, True), k + 1)
    if lenient and byte(t, k) not in (b"+", b"-"):
        return answer(day, time, None, k)
    off, k = offset(t, k, True)
    return answer(day, time, off, k)


FOLD = re.compile(rb"[ \t]|\r\n(?=[ \t])")


def cfws(t, k):
    """RFC 5322's white space and comments, a comment's own ones with them."""
    depth = 0
    while True:
        m = FOLD.match(t, k)
        if m:
            k = m.end()
        elif byte(t, k) == b"(":
            depth, k = depth + 1, k + 1
        elif not depth:
            return k
        elif byte(t, k) == b")":
            depth, k = depth - 1, k + 1
        else:
            if byte(t, k) == b"\\":
                k += 1
                if not re.compile(rb"[ -~\t]").match(t, k):
                    raise Bad(k, "Literal")
            elif not re.compile(rb"[!-~]").match(t, k):
                raise Bad(k, "Literal")
            k += 1


NAMED = {"UT": 0, "GMT": 0, "EST": -5, "EDT": -4, "CST": -6, "CDT": -5, "MST": -7,
         "MDT": -6, "PST": -8, "PDT": -7}


def rfc5322(t):
    k = wat = cfws(t, 0)
    wd = None
    if not re.compile(rb"[0-9]").match(t, k):
        wd, k = name(t, k, False, False, True)
        k = cfws(t, need(t, cfws(t, k), b",", "Separator"))
    dat = k
    d = re.compile(rb"[0-9]{1,2}").match(t, k)
    if not d:
        raise Bad(k, "Digit")
    if not 1 <= int(d.group()) <= 31:
        raise Bad(k, "Value")
    k = cfws(t, d.end())
    m, k = name(t, k, True, False, True)
    k = cfws(t, k)
    y = re.compile(rb"[0-9]*").match(t, k).group()
    if len(y) < 2:
        raise Bad(k + len(y), "Digit")
    year = int(y) + (0 if len(y) > 3 else 1900 if len(y) == 3 or int(y) > 49 else 2000)
    if not 1900 <= year <= 9999:
        raise Bad(k, "Value")
    day = ymd(year, m, int(d.group()), dat)
    if wd is not None and date_at(day)["wd"] != wd:
        raise Bad(wat, "Agreement")
    k = cfws(t, k + len(y))
    h = number(t, k, 2, 0, 23)
    k = cfws(t, need(t, cfws(t, k + 2), b":", "Separator"))
    mi = number(t, k, 2, 0, 59)
    k = cfws(t, k + 2)
    s = 0
    if byte(t, k) == b":":
        k = cfws(t, k + 1)
        s = number(t, k, 2, 0, 60)
        k = cfws(t, k + 2)
    if byte(t, k) in (b"+", b"-"):
        if byte(t, k - 1) not in (b" ", b"\t"):
            raise Bad(k, "Separator")
        off, k = offset(t, k, False)
    else:
        z = re.compile(rb"[A-Za-z]*").match(t, k).group().decode().upper()
        if z in NAMED:
            off = (NAMED[z] * 3600, False)
        elif len(z) == 1 and z != "J":
            off = (0, True)
        else:
            raise Bad(k, "Sign")
        k += len(z)
    k = cfws(t, k)
    end(t, k)
    return answer(day, (h, mi, s, 0), off, k, dat)


def http(t, now):
    """`now` is (day number, seconds of the day)."""
    name(t, 0, False, False, False)
    if byte(t, 3) == b" ":
        wd = name(t, 0, False, False, False)[0]
        m, k = name(t, 4, True, False, False)
        k = need(t, k, b" ", "Separator")
        mat, dat, yat = 4, k, 20
        d = number(t, k + 1, 1, 1, 9) if byte(t, k) == b" " else number(t, k, 2, 1, 31)
        k = need(t, k + 2, b" ", "Separator")
        time, k = clock(t, k, 23, b"")
        k = need(t, k, b" ", "Separator")
        y = number(t, k, 4, 1900, 9999)
        k += 4
        two = False
    else:
        two = byte(t, 3) != b","
        wd, k = name(t, 0, False, two, False)
        sep = b"-" if two else b" "
        k = need(t, k, b",", "Separator")
        dat = k = need(t, k, b" ", "Separator")
        d = number(t, k, 2, 1, 31)
        mat = k = need(t, k + 2, sep, "Separator")
        m, k = name(t, k, True, False, False)
        yat = k = need(t, k, sep, "Separator")
        y = number(t, k, 2) if two else number(t, k, 4, 1900, 9999)
        k = need(t, k + (2 if two else 4), b" ", "Separator")
        time, k = clock(t, k, 23, b"")
        k = need(t, k, b" ", "Separator")
        for c in b"GMT":
            k = need(t, k, bytes([c]), "Literal")
    end(t, k)
    if two:
        # The latest year with those digits that is not past the same moment fifty
        # years from now.
        n = date_at(now[0])
        h = (n["y"] + 50, n["m"], n["d"], now[1])
        sod = time[0] * 3600 + time[1] * 60 + time[2]
        y = max(c for c in range(-10099, 10200)
                if c % 100 == y and (c, m, d, sod) <= h)
    if not 1900 <= y <= 9999:
        raise Bad(yat, "Value")
    day = ymd(y, m, d, dat)
    if date_at(day)["wd"] != wd:
        raise Bad(0, "Agreement")
    return answer(day, time, (0, True), k)


def unix(t, k, leave):
    """The number at `k`, but for the last `leave` digits of its run."""
    m = re.compile(rb"-?([0-9]*)").match(t, k)
    digits = m.group(1)
    body = digits[:max(0, len(digits) - leave)]
    if not body:
        raise Bad(m.end(), "Digit")
    sign = m.group()[:1] == b"-"
    v = -int(body) if sign else int(body)
    if str(v).encode() != (b"-" if sign else b"") + body or not SECS_MIN <= v <= SECS_MAX:
        raise Bad(k, "Value")
    return v, m.start(1) + len(body)


def read(which, t, now=(0, 0)):
    prefix = which == "rfc3339_prefix"
    if prefix:
        cut = t[:MAX]
        p = rfc3339(cut, False)
        if p["consumed"] == MAX and len(t) > MAX:
            raise Bad(MAX, "Length")
        return p
    if len(t) > MAX:
        raise Bad(MAX, "Length")
    if which in ("rfc3339", "rfc3339_lenient"):
        p = rfc3339(t, which == "rfc3339_lenient")
        end(t, p["consumed"])
        return p
    if which == "iso_date":
        day, k = iso_date(t, 0)
        end(t, k)
        return answer(day, None, None, k)
    if which == "iso_date_expanded":
        need(t, 0, b"+-", "Sign")
        y = number(t, 1, 6)
        if y > 9999 or t[:7] == b"-000000":
            raise Bad(0, "Value")
        day, k = iso_date(t, 7, -y if t[:1] == b"-" else y)
        end(t, k)
        return answer(day, None, None, k)
    if which == "iso_time":
        time, k = clock(t, 0, 24, b".,")
        end(t, k)
        return answer(None, time, None, k)
    if which == "iso_datetime":
        day, k = iso_date(t, 0)
        time, k = clock(t, need(t, k, b"T", "TimeDesignator"), 24, b".,")
        end(t, k)
        return answer(day, time, None, k)
    if which == "iso_week_date":
        y = number(t, 0, 4)
        k = need(t, need(t, 4, b"-", "Separator"), b"W", "Literal")
        w = number(t, k, 2, 1, 53)
        k = need(t, k + 2, b"-", "Separator")
        wd = number(t, k, 1, 1, 7)
        try:
            day = from_week(y, w, wd)
        except ValueError:
            raise Bad(6, "Value")
        end(t, k + 1)
        return answer(day, None, None, k + 1)
    if which == "iso_ordinal_date":
        y = number(t, 0, 4)
        k = need(t, 4, b"-", "Separator")
        n = number(t, k, 3)
        try:
            day = from_ordinal(y, n)
        except ValueError:
            raise Bad(k, "Value")
        end(t, k + 3)
        return answer(day, None, None, k + 3)
    if which == "rfc5322":
        return rfc5322(t)
    if which == "http_date":
        return http(t, now)
    if which == "unix_secs":
        v, k = unix(t, 0, 0)
        end(t, k)
        return answer(v // DAY, (v % DAY // 3600, v % 3600 // 60, v % 60, 0), (0, True), k)
    raise KeyError(which)


# ---- a layout

WIDTH = {"Year4": 4, "YearShort2": 2, "Month2": 2, "Day2": 2, "Hour24_2": 2, "Hour12_2": 2,
         "Minute2": 2, "Second2": 2, "Nanos3": 3, "Nanos6": 6, "Nanos9": 9,
         "WeekdayIsoNum": 1, "DayOfYear3": 3, "IsoWeekYear4": 4, "IsoWeek2": 2}
RANGE = {"Month2": (1, 12), "Day2": (1, 31), "Hour24_2": (0, 24), "Hour12_2": (1, 12),
         "Minute2": (0, 59), "Second2": (0, 60), "WeekdayIsoNum": (1, 7),
         "DayOfYear3": (1, 366), "IsoWeek2": (1, 53)}
SLOT = {"Year4": "y", "YearExpanded": "y", "YearShort2": "y2", "Month2": "m",
        "MonthName": "m", "MonthAbbr": "m", "Day2": "d", "DaySpace2": "d",
        "Hour24_2": "h", "Hour12_2": "h12", "AmPm": "pm", "Minute2": "mi",
        "Second2": "s", "Nanos3": "ms", "Nanos6": "us", "Nanos9": "ns",
        "WeekdayName": "wd", "WeekdayAbbr": "wd", "WeekdayIsoNum": "wd",
        "DayOfYear3": "yday", "IsoWeekYear4": "iy", "IsoWeek2": "iw",
        "OffsetColon": "off", "OffsetCompact": "off", "OffsetOrZ": "off",
        "UnixSecs": "unix", "Month": "m", "Day": "d", "Hour24": "h", "Hour12": "h12",
        "AmPmSmall": "pm"}
# The numbers written as they come, since cycle 0.7.4, and what each can be.
BARE = {"Month": (1, 12), "Day": (1, 31), "Hour24": (0, 24), "Hour12": (1, 12)}


def leave_after(parts, i):
    """How many digits the parts after `i` begin with, up to one that is no digit."""
    n = 0
    for p in parts[i + 1:]:
        if p[:1] == "=":                            # a literal
            lead = re.match(r"[0-9]*", p[1:]).group()
            n += len(lead)
            if len(lead) < len(p) - 1:
                break
        elif p in WIDTH:
            n += WIDTH[p]
        else:
            break
    return n


def read_layout(parts, t, prefix=False):
    """`parts` is a list of `FmtPart` names, and `=text` for a literal. The layout is
    one `layout_validate` is true of."""
    if prefix:
        whole, t = t, t[:MAX]
    elif len(t) > MAX:
        raise Bad(MAX, "Length")
    f, at, k, unknown = {}, {}, 0, False
    for i, p in enumerate(parts):
        start = k
        if p[:1] == "=":
            for c in p[1:].encode():
                k = need(t, k, bytes([c]), "Literal")
            continue
        if p in WIDTH:
            v = number(t, k, WIDTH[p], *RANGE.get(p, (None, None)))
            k += WIDTH[p]
        elif p == "YearExpanded":
            need(t, k, b"+-", "Sign")
            v = number(t, k + 1, 6)
            if v > 9999 or t[k:k + 7] == b"-000000":
                raise Bad(k, "Value")
            v = -v if byte(t, k) == b"-" else v
            k += 7
        elif p in ("MonthName", "MonthAbbr", "WeekdayName", "WeekdayAbbr"):
            v, k = name(t, k, p[:5] == "Month", p[-4:] == "Name", False)
        elif p == "DaySpace2":
            v = number(t, k + 1, 1, 1, 9) if byte(t, k) == b" " else number(t, k, 2, 1, 31)
            k += 2
        elif p == "AmPm":
            need(t, need(t, k, b"AP", "AmPm"), b"M", "AmPm")
            v = int(byte(t, k) == b"P")
            k += 2
        elif p == "AmPmSmall":
            need(t, need(t, k, b"ap", "AmPm"), b"m", "AmPm")
            v = int(byte(t, k) == b"p")
            k += 2
        elif p in BARE:
            run = re.compile(rb"[0-9]*").match(t, k).group()
            own = run[:max(0, len(run) - leave_after(parts, i))][:2]
            if not own:
                raise Bad(k + len(run), "Digit")
            v = int(own)
            if str(v).encode() != own or not BARE[p][0] <= v <= BARE[p][1]:
                raise Bad(k, "Value")
            k += len(own)
        elif p == "UnixSecs":
            v, k = unix(t, k, leave_after(parts, i))
        elif p == "OffsetOrZ" and byte(t, k) == b"Z":
            v, unknown, k = 0, True, k + 1
        else:
            (v, unknown), k = offset(t, k, p != "OffsetCompact")
        s = SLOT[p]
        if s in f and f[s] != v:
            raise Bad(start, "Agreement")
        f[s], at[s] = v, start
    off = (f["off"], unknown) if "off" in f else None
    day = time = None
    n = f["ns"] if "ns" in f else f["us"] * 1000 if "us" in f else f.get("ms", 0) * 10 ** 6
    if "unix" in f:
        off = off or (0, True)
        v = f["unix"] + off[0]
        if not SECS_MIN <= v <= SECS_MAX:
            raise Bad(at["unix"], "Value")
        day, time = v // DAY, (v % DAY // 3600, v % 3600 // 60, v % 60, n)
        if f.get("s") == 60 and time[2] == 59:
            time = time[:2] + (60, n)
    else:
        try:
            if "y" in f and "m" in f and "d" in f:
                blame, day = "d", day_number(f["y"], f["m"], f["d"])
            elif "y" in f and "yday" in f:
                blame, day = "yday", from_ordinal(f["y"], f["yday"])
            elif "iy" in f:
                blame, day = "iw", from_week(f["iy"], f["iw"], f["wd"])
        except ValueError:
            blame = "d" if "y" in f and "m" in f and "d" in f else \
                "yday" if "y" in f and "yday" in f else "iw"
            raise Bad(at[blame], "Value")
        if "h" in f or "h12" in f:
            h = f["h"] if "h" in f else f["h12"] % 12 + 12 * f["pm"]
            time = (h, f.get("mi", 0), f.get("s", 0), n)
    says = {"ms": n // 10 ** 6, "us": n // 1000, "ns": n}
    if day is not None:
        says.update(date_at(day))
        says["y2"] = says["y"] % 100 if 0 <= says["y"] <= 9999 else None
    if time is not None:
        h, mi, s, _ = time
        says.update({"h": h, "h12": (h + 11) % 12 + 1, "pm": int(h % 24 >= 12),
                     "mi": mi, "s": s})
    wrong = [s for s in ORDER if s in f and s in says and f[s] != says[s]]
    if wrong:
        raise Bad(at[wrong[0]], "Agreement")
    if time and time[0] == 24 and time[1:] != (0, 0, 0):
        raise Bad(at["h"], "Value")
    out = answer(day, time, off, k, at.get("y", at.get("iy", 0)))
    if not prefix:
        end(t, k)
    elif k >= MAX and len(whole) > MAX:
        raise Bad(MAX, "Length")
    return out


# Which of two parts that deny the answer is named: the first here.
ORDER = ("us", "ms", "y", "m", "d", "y2", "wd", "yday", "iy", "iw", "h", "h12", "pm", "mi", "s")
