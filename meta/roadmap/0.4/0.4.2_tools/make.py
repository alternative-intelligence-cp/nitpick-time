#!/usr/bin/env python3
"""0.4.2 -- the parsers' three golden pairs: the programs, and what they must print.

    python3 -I -B make.py

writes, in the repository it stands in, `tests/golden/parse_named`, `parse_layout` and
`parse_damaged`, each a `.npk` and its `.txt`. The cases are this file's; every answer is
`model.py`'s, a second reading of each format that never saw the library's (TM-262).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model                                        # noqa: E402

NOW = 1798761600                                    # 2027-01-01T00:00:00Z
NINES = "9" * 128

# (parser, text[, now])
NAMED = [("rfc3339", t) for t in (
    "2026-09-03T14:05:00.123Z", "1985-04-12t23:20:50.52z", "1996-12-19T16:39:57-08:00",
    "0000-01-01T00:00:00Z", "9999-12-31T23:59:59.999999999+18:00",
    "9999-12-31T23:59:59-18:00", "2026-09-03T14:05:00+00:00", "2026-09-03T14:05:00-00:00",
    "1990-12-31T23:59:60Z", "1990-12-31T15:59:60.5-08:00", "2000-02-29T00:00:00.000000001Z",
    "2026-09-03T14:05:00.1Z", "2026-09-03T14:05:00.1234567890000Z",
    "2026-09-03T14:05:00.1234567891Z", "2026-09-03T14:05:00.0000000000Z",
    "2026-09-03T14:05:00." + "0" * 107 + "Z", "2026-09-03T14:05:00." + "0" * 108 + "Z",
    "", "2", "2026", "2026-", "2026-0", "2026-09-03", "2026-09-03T", "2026-09-03T14:05",
    "2026-09-03T14:05:00", "2026-09-03T14:05:00.", "2026-09-03T14:05:00.Z",
    "2026-09-03T14:05:00+", "2026-09-03T14:05:00+05", "2026-09-03T14:05:00+05:",
    "2026-09-03T14:05:00+05:3", "2026-09-03T14:05:00+0530", "2026-09-03T14:05:00+05:60",
    "2026-09-03T14:05:00+18:01", "2026-09-03T14:05:00-18:01", "2026-09-03T14:05:00+19:00",
    "2026-09-03T14:05:00Z ", "2026-09-03T14:05:00ZZ", " 2026-09-03T14:05:00Z",
    "2026-09-03 14:05:00Z", "2026-09-03_14:05:00Z", "2026/09/03T14:05:00Z",
    "2026-09/03T14:05:00Z", "20260903T140500Z", "26-09-03T14:05:00Z",
    "+2026-09-03T14:05:00Z", "-2026-09-03T14:05:00Z", "12026-09-03T14:05:00Z",
    "2026-00-03T14:05:00Z", "2026-13-03T14:05:00Z", "2026-09-00T14:05:00Z",
    "2026-09-31T14:05:00Z", "2026-02-29T14:05:00Z", "1900-02-29T14:05:00Z",
    "2026-09-03T24:00:00Z", "2026-09-03T23:60:00Z", "2026-09-03T23:59:61Z",
    "2026-09-03T14-05:00Z", "2026-09-03T14:05.00Z", "2026-09-03T14:05:00,5Z",
    "2026-09-03T14:05:00\u00e9", "2026-09-0\u0663T14:05:00Z", "2026-09-03T14:05:00+\u0665",
    "2026-09-03T14:05:00.00000000001Z", "2026-09-03T14:05:00.000000000000000000001Z",
    "2026-02-30T14:05:61Z",
)] + [("rfc3339_lenient", t) for t in (
    "2026-09-03T14:05:00.123Z", "2026-09-03 14:05:00Z", "2026-09-03 14:05:00+05:30",
    "2026-09-03 14:05:00", "2026-09-03T14:05:00.5", "2026-09-03t14:05:00z",
    "2026-09-03T14:05:00 ", "2026-09-03T14:05:00 Z", "2026-09-03  14:05:00",
    "2026-09-03\t14:05:00", "2026-09-03T14:05:00+05", "2026-09-03T24:00:00",
    "2026-09-03", "2026-09-03T14:05", "2026-09-03T14:05:00+0530",
)] + [("rfc3339_prefix", t) for t in (
    "2026-09-03T14:05:00.123Z", "2026-09-03T14:05:00Z GET /index", "2026-09-03T14:05:00+05:301",
    "2026-09-03T14:05:00ZZ", "2026-09-03T14:05:00", "2026-09-03 14:05:00Z",
    "2026-09-03T14:05:00Z" + "x" * 200, "2026-09-03T14:05:00." + "0" * 107 + "Zx",
    "2026-09-03T14:05:00." + "0" * 107 + "Z", "2026-09-03T14:05:00." + "0" * 300,
)] + [("iso_date", t) for t in (
    "2026-09-03", "0000-02-29", "9999-12-31", "2026-9-3", "2026-09", "20260903",
    "2026-09-03T", "2026-04-31", "2100-02-29", "2000-02-30", "2026-W36-4", "-001-09-03",
)] + [("iso_date_expanded", t) for t in (
    "+002026-09-03", "-009999-01-01", "+009999-12-31", "+000000-01-01", "-000001-12-31",
    "-000004-02-29", "-000001-02-29", "-000000-01-01", "+010000-01-01", "-010000-12-31",
    "2026-09-03", "+2026-09-03", "+002026-09-0", "+002026-09-031", "+00202a-09-03",
)] + [("iso_time", t) for t in (
    "14:05:00.123", "14:05:00,123", "00:00:00", "23:59:59.999999999", "24:00:00",
    "24:00:00.000", "24:00:00.001", "24:00:01", "24:01:00", "25:00:00", "23:59:60",
    "24:00:60", "14:05", "140500", "14:05:00Z", "1:05:00", "14:05:00.", "14:05:00;5",
    "T14:05:00",
)] + [("iso_datetime", t) for t in (
    "2026-09-03T14:05:00", "2026-09-03T14:05:00,5", "2026-12-31T24:00:00",
    "2024-02-28T24:00:00", "9999-12-31T24:00:00", "0000-01-01T24:00:00",
    "2026-06-30T23:59:60", "2026-09-03t14:05:00", "2026-09-03 14:05:00",
    "2026-09-03T14:05:00Z", "2026-09-03T14:05:00+00:00",
)] + [("iso_week_date", t) for t in (
    "2026-W36-4", "2026-W53-7", "2026-W01-1", "2020-W53-5", "2025-W53-1", "9999-W52-5",
    "9999-W52-6", "0000-W01-1", "2026-W00-1", "2026-W54-1", "2026-W36-0", "2026-W36-8",
    "2026-W36", "2026-W54x1", "2026W364", "2026-w36-4", "2026-W36-45", "2026-36-4",
)] + [("iso_ordinal_date", t) for t in (
    "2026-246", "2026-001", "2026-365", "2026-366", "2024-366", "2024-367", "2026-000",
    "2026-999", "2026-24", "2026-2466", "2026246",
)] + [("rfc5322", t) for t in (
    "Thu, 03 Sep 2026 14:05:00 +0000", "Fri, 21 Nov 1997 09:55:06 -0600",
    "21 Nov 1997 09:55 -0600", "21 Nov 97 09:55:06 GMT",
    "Fri, 21 Nov 1997 09(comment):   55  :  06 -0600",
    "Thu,\r\n      13\r\n        Feb\r\n          1969\r\n      23:32\r\n"
    "               -0330 (Newfoundland Time)",
    "Tue, 1 Jul 2003 10:52:37 +0200", "THU, 3 SEP 2026 14:05:00 +0000",
    "thu, 3 sep 2026 14:05:00 gmt", "Fri, 3 Sep 2026 14:05:00 +0000",
    "1 Jan 49 00:00 UT", "1 Jan 50 00:00 UT", "1 Jan 00 00:00 UT", "1 Jan 99 00:00 UT",
    "1 Jan 100 00:00 UT", "1 Jan 999 00:00 UT", "1 Jan 1900 00:00 UT", "1 Jan 1899 00:00 UT",
    "1 Jan 02026 00:00 UT", "1 Jan 9999 00:00 UT", "1 Jan 10000 00:00 UT", "1 Jan " + "9" * 60 + " 00:00 UT",
    "1 Jan 2 00:00 UT", "1 Jan 2026 00:00 EST", "1 Jan 2026 00:00 EDT",
    "1 Jan 2026 00:00 CST", "1 Jan 2026 00:00 CDT", "1 Jan 2026 00:00 MST",
    "1 Jan 2026 00:00 MDT", "1 Jan 2026 00:00 PST", "1 Jan 2026 00:00 pdt",
    "1 Jan 2026 00:00 A", "1 Jan 2026 00:00 z", "1 Jan 2026 00:00 J", "1 Jan 2026 00:00 j",
    "1 Jan 2026 00:00 CET", "1 Jan 2026 00:00 UTC", "1 Jan 2026 00:00 GXT",
    "1 Jan 2026 00:00 EXT", "1 Jan 2026 00:00 ESX", "1 Jan 2026 00:00 U",
    "1 Jan 2026 00:00 UX", "1 Jan 2026 00:00 XT", "1 Jan 2026 00:00 GDT",
    "1 Jan 2026 00:00 XDT", "1 Jan 2026 00:00 XST", "1 Jan 2026 00:00 ESTT",
    "1 Jan 2026 00:00", "1 Jan 2026 00:00 -0000", "1 Jan 2026 00:00-0600",
    "1 Jan 2026 00:00\t-0600", "1 Jan 2026 00:00(x)-0600", "1 Jan 2026 00:00 +06:00",
    "1 Jan 2026 00:00 +0660", "1 Jan 2026 00:00 +1801", "1 Jan 2026 00:00 +1800",
    "1 Jan 2026 24:00 +0000", "31 Dec 1998 23:59:60 +0000", "1 Jan 2026 00:00:61 +0000",
    "1 Jan 2026 0:00 +0000", "32 Jan 2026 00:00 +0000", "0 Jan 2026 00:00 +0000",
    "30 Feb 2026 00:00 +0000", "001 Jan 2026 00:00 +0000", "1Jan2026(a(b)\\)c)00:00 GMT",
    "1 Jan 2026 00:00 GMT (unended", "1 Jan 2026 00:00 GMT (a\\", "1 Jan 2026 00:00 GMT (\u00e9)",
    "1 Jan 2026 00:00 GMT )", "1 Jan 2026 00:00 GMT (a(b)", "1 Jan 2026 00:00 GMT (\\ \\\t)",
    "1 Jan 2026 00:00 GMT (a\x01)", "1 Jan 2026 00:00 GMT (\\\x01)", "1 Jan 2026 00:00 GMT\r\n",
    "1 Jan 2026 00:00 GMT\r\n ", "1 Jan 2026 00:00 GMT\n ", "1 Jan 2026 00:00 GMT (~!)",
    "1 Jan 2026 00:00 GMT (\x7f)", " \t(x) Thu (y) , 1 Jan 2026 00:00 GMT",
    "Thu 1 Jan 2026 00:00 GMT", "Thursday, 1 Jan 2026 00:00 GMT", "1 January 2026 00:00 GMT",
    "1 Jan 2026 00.00 GMT", "(a(b(c(d)e)f)g) 1 Jan 2026 00:00 +0000",
    "1 Jan 2026 00:00 GMT (((((((((())))))))))", "1 Jan 2026 00:00 GMT (((((((((()))))))))",
    "32 Foo 2026 00:00 +0000", "0 Jan x", "31 Foo", "Wed, 32 Jan 2026 25:00 +0000", "", "x",
)] + [("http_date", t) for t in (
    "Sun, 06 Nov 1994 08:49:37 GMT", "Sunday, 06-Nov-94 08:49:37 GMT",
    "Sun Nov  6 08:49:37 1994", "Sun Nov 06 08:49:37 1994", "Wed Nov 16 08:49:37 1994",
    "Tue Nov 01 08:49:37 1994", "Mon Oct 31 08:49:37 1994",
    "Mon, 06 Nov 1994 08:49:37 GMT", "Mon Nov  6 08:49:37 1994", "Sun Nov  0 08:49:37 1994",
    "sun, 06 Nov 1994 08:49:37 GMT", "Sun, 06 nov 1994 08:49:37 GMT",
    "Sun, 6 Nov 1994 08:49:37 GMT", "Sun,  06 Nov 1994 08:49:37 GMT",
    "Sun, 06 Nov 1994 08:49:37 UTC", "Sun, 06 Nov 1994 08:49:37 gmt",
    "Sun, 06 Nov 1994 08:49:37 +0000", "Sun, 06 Nov 1994 08:49:37", "Sun, 06 Nov 1994 08:49 GMT",
    "Sun, 06 Nov 1994 08:49:37 GMT ", "Sun, 06 Nov 94 08:49:37 GMT",
    "Sun, 06-Nov-1994 08:49:37 GMT", "Sunday, 06 Nov 94 08:49:37 GMT",
    "Sunday, 06-Nov-1994 08:49:37 GMT", "Sunday, 06-Nov 94 08:49:37 GMT",
    "Sunday 06-Nov-94 08:49:37 GMT", "Sundax, 06-Nov-94 08:49:37 GMT",
    "Sat, 31 Dec 1899 23:59:59 GMT", "Mon, 01 Jan 1900 00:00:00 GMT",
    "Fri, 31 Dec 9999 23:59:59 GMT", "Sat, 31 Dec 2016 23:59:60 GMT",
    "Thu, 31 Nov 1994 08:49:37 GMT", "Thu, 32 Dec 1994 08:49:37 GMT",
    "Thu, 00 Dec 1994 08:49:37 GMT", "Sun, 06 Nov 1994 24:00:00 GMT",
    "Sun Nov 6 08:49:37 1994", "Sun Nov  6 08:49:37 94", "Sun Nov  6 08:49:37 1994 GMT",
    "Sun, 06 Nov 1994 08:49:37GMT", "S", "", "Thursday, 31-Dec-76 23:59:59 GMT",
    "Friday, 01-Jan-77 00:00:00 GMT", "Saturday, 01-Jan-77 00:00:01 GMT",
    "Friday, 31-Dec-99 00:00:00 GMT", "Saturday, 01-Jan-00 00:00:00 GMT",
    "Tuesday, 29-Feb-00 12:00:00 GMT", "Wednesday, 01-Jan-77 00:00:00 GMT",
    "Saturday, 01-Jan-77 00:00:00 GMT", "Monday, 02-Jan-77 00:00:00 GMT",
    "Sunday, 02-Jan-77 00:00:00 GMT",
    "Sun, 06 Nov 1894 99:49:37 GMT", "Sun, 06 Nov 1894 08:49:37 GMX",
    "Sun Nov 32x08:49:37 1994", "Sun, 32 Xxx 1994 08:49:37 GMT", "Sun Nov  6 08:49:37 1899x",
    "Mon Jan  1 00:00:00 1900", "Thu, 31 Nov 2026 99:00:00 GMT",
)] + [("http_date",) + c for c in (
    ("Thursday, 01-Jan-26 00:00:00 GMT", 4102444799),       # 2099-12-31: 2126
    ("Tuesday, 01-Jan-26 00:00:00 GMT", 4102444799),
    ("Saturday, 01-Jan-49 00:00:00 GMT", 4102444799),
    ("Wednesday, 01-Jan-49 00:00:00 GMT", 4102444799),
    ("Friday, 01-Jan-00 00:00:00 GMT", 4102444799),
    ("Monday, 01-Jan-00 00:00:00 GMT", -2208988800),        # 1900-01-01
    ("Saturday, 01-Jan-98 00:00:00 GMT", -2208988800),      # 1898: refused
    ("Sunday, 29-Feb-76 00:00:01 GMT", 1772323200),         # 2026-03-01
    ("Saturday, 29-Feb-76 00:00:01 GMT", 1772323200),
    ("Sunday, 29-Feb-76 00:00:01 GMT", 1772236800),         # 2026-02-28
    ("Saturday, 01-Jan-00 00:00:00 GMT", -62167219201),     # year -1
    ("Saturday, 01-Jan-00 00:00:00 GMT", 253402300799),     # year 9999: 10000
    ("Friday, 01-Jan-99 00:00:00 GMT", 253402300799),
    ("Saturday, 01-Jan-05 00:00:00 GMT", 100666627200),     # year 5160: 5205
    ("Sunday, 01-Jan-05 00:00:00 GMT", 252139996800),     # year 9960: 10005
    ("Saturday, 01-Jan-78 00:00:00 GMT", 1798761600),       # a year past fifty
    ("Sunday, 01-Jan-78 00:00:00 GMT", 1798761600),
    ("Sunday, 02-May-77 12:34:55 GMT", 1809261296),         # 2027-05-02T12:34:56
    ("Sunday, 02-May-77 12:34:56 GMT", 1809261296),
    ("Monday, 02-May-77 12:34:57 GMT", 1809261296),
    ("Monday, 02-May-77 12:35:00 GMT", 1809261296),
    ("Sunday, 02-May-77 12:33:59 GMT", 1809261296),
    ("Sunday, 02-May-77 11:59:59 GMT", 1809261296),
    ("Monday, 02-May-77 13:00:00 GMT", 1809261296),
    ("Saturday, 01-May-77 23:59:59 GMT", 1809261296),
    ("Tuesday, 03-May-77 00:00:00 GMT", 1809261296),
    ("Friday, 30-Apr-77 23:59:59 GMT", 1809261296),
    ("Wednesday, 01-Jun-77 00:00:00 GMT", 1809261296),
)] + [(f, t + "x" * (129 - len(t))) for f, t in (
    ("rfc3339_lenient", "2026-09-03 14:05:00"), ("iso_date", "2026-09-03"),
    ("iso_date_expanded", "+002026-09-03"), ("iso_time", "14:05:00"),
    ("iso_datetime", "2026-09-03T14:05:00"), ("iso_week_date", "2026-W36-4"),
    ("iso_ordinal_date", "2026-246"), ("rfc5322", "1 Jan 2026 00:00 GMT ("),
    ("http_date", "Sun, 06 Nov 1994 08:49:37 GMT"),
)] + [("unix_secs", t) for t in (
    "0", "1", "-1", "1788444300", "253402300799", "253402300800", "-377705116800",
    "-377705116801", "999999999999", "1000000000000", NINES, "9" * 129, "00", "01", "-0",
    "-01", "", "-", "+1", " 1", "1 ", "1.5", "0x10", "--1", "12a", "86399", "-86401",
)]

# The layouts, each a list of parts, `=text` a literal; and the texts read by it.
# A text that begins with `>` is read by `parse_with_prefix`, without the `>`.
LAYOUTS = [
    (["Year4", "=-", "Month2", "=-", "Day2", "=T", "Hour24_2", "=:", "Minute2", "=:",
      "Second2", "=.", "Nanos9", "OffsetColon"],
     ["2026-09-03T14:05:00.123456789+05:30", "2026-09-03T14:05:60.123456789-00:00",
      "2026-12-31T24:00:00.000000000+00:00", "2026-12-31T24:00:00.000000001+00:00",
      "2026-12-31T24:00:60.000000000+00:00", "9999-12-31T24:00:00.000000000+00:00",
      "2026-09-03T14:05:00.12345678+05:30", "2026-09-03T14:05:00.123456789",
      "2026-09-03T14:05:00.123456789+05:30x", ">2026-09-03T14:05:00.123456789+05:30x",
      "2026-13-03T14:05:00.123456789+05:30", "2026-09-32T14:05:00.123456789+05:30",
      "2026-02-30T14:05:00.123456789+05:30", "2026-09-03T25:05:00.123456789+05:30",
      "2026-09-03T14:60:00.123456789+05:30", "2026-09-03T14:05:61.123456789+05:30", ""]),
    (["YearExpanded", "Month2", "DaySpace2", "Hour24_2", "Minute2", "OffsetCompact"],
     ["+00202609 31405+0530", "-00000409291405-1800", "+00202609031405+0000",
      "+0020260900", "+00202609 01405+0530", "-00000001011405+0000", "+01000001011405+0000"]),
    (["WeekdayName", "=, ", "DaySpace2", "= ", "MonthName", "= ", "Year4", "= ", "Hour12_2",
      "=:", "Minute2", "= ", "AmPm"],
     ["Thursday,  3 September 2026 02:05 PM", "Thursday,  3 September 2026 12:05 AM",
      "Friday, 1 May 2026 12:05 PM", "Friday,  1 May 2026 12:05 PM",
      "Friday,  3 September 2026 02:05 PM", "Thursday,  3 September 2026 00:05 PM",
      "Thursday,  3 September 2026 13:05 PM", "Thursday,  3 September 2026 02:05 pm",
      "Thursday,  3 September 2026 02:05 PX", "Thursday,  3 September 2026 02:05 XM",
      "thursday,  3 September 2026 02:05 PM", "Thursday,  3 Sep 2026 02:05 PM",
      "Thu,  3 September 2026 02:05 PM", "Thursday,  3 September 2026 02:05 A"]),
    (["WeekdayAbbr", "= ", "MonthAbbr", "= ", "Day2", "= ", "Year4"],
     ["Thu Sep 03 2026", "Sun Feb 29 2004", "Thu Sep 03 2026 ", "Thu sep 03 2026",
      "Mon Sep 03 2026", "Thu Sep  3 2026"]),
    (["IsoWeekYear4", "=-W", "IsoWeek2", "=-", "WeekdayIsoNum", "= ", "Hour24_2"],
     ["2026-W36-4 14", "2026-W54x4 14", "2025-W53-1 14", "2026-W53-7 24", "2026-W00-1 14", "2026-W36-8 14",
      "2026-W36-9 14", "2026-W01-1 14", "2026-X36-4 14", "9999-W52-5 24", "9999-W52-6 00"]),
    (["Year4", "DayOfYear3"], ["2026246", "2026366", "2024366", "2026000", "2026367", "202624"]),
    (["Hour24_2", "Hour12_2", "AmPm", "Minute2", "Second2", "Nanos3", "Nanos6", "Nanos9"],
     ["1402PM0500123123456123456789", "0012AM0500123123456123456789",
      "1212PM0500123123456123456789", "1403PM0500123123456123456789",
      "1402AM0500123123456123456789", "1402PM0500124123456123456789",
      "1402PM0500123123457123456789", "2412AM0000000000000000000000",
      "2412PM0000000000000000000000", "2412AM0000000000000000000001"]),
    (["Hour24_2", "Minute2", "Second2", "Nanos3", "Nanos6"],
     ["140500123123456", "140500123124456", "140560999999999"]),
    (["Hour24_2", "Minute2", "Second2", "Nanos3"], ["140500007", "14050000"]),
    (["Year4", "YearShort2", "Month2", "MonthName", "MonthAbbr", "Day2", "DaySpace2",
      "DayOfYear3", "WeekdayAbbr", "WeekdayName", "WeekdayIsoNum", "IsoWeekYear4", "IsoWeek2"],
     ["20262609SeptemberSep03 3246ThuThursday4202636",
      "20262709SeptemberSep03 3246ThuThursday4202636",
      "20262610SeptemberSep03 3246ThuThursday4202636",
      "20262609SeptemberOct03 3246ThuThursday4202636",
      "20262609SeptemberSep03 4246ThuThursday4202636",
      "20262609SeptemberSep03 3247ThuThursday4202636",
      "20262609SeptemberSep03 3246FriThursday4202636",
      "20262609SeptemberSep03 3246ThuThursday5202636",
      "20262609SeptemberSep03 3246FriFriday5202636",
      "20262609SeptemberSep03 3246ThuThursday4202536",
      "20262609SeptemberSep03 3246ThuThursday4202637"]),
    (["YearExpanded", "YearShort2", "DayOfYear3"],
     ["+00202626246", "+00202627246", "-00000101001", "-00000199001"]),
    (["UnixSecs"], ["1788444300", "-1", "0", "-0", "007", "253402300799", "253402300800",
                    ">1788444300 GET", ">1788444300", ">" + NINES + "9", ">-", ">x", "1x"]),
    (["UnixSecs", "=.", "Nanos9"], ["-1.999999999", "1788444300.123456789", "1788444300."]),
    (["UnixSecs", "Month2", "=0", "Second2", "=7-"],
     ["17884443000900007-", "-31120597-", "1112059", "1120597-", "1788444300090007-",
      "17884443000900107-", "7884443000900007-", "0120007-"]),
    (["UnixSecs", "= ", "OffsetColon", "= ", "Year4", "=-", "Month2", "=-", "Day2", "= ",
      "Hour24_2", "=:", "Minute2", "=:", "Second2"],
     ["0 +01:00 1970-01-01 01:00:00", "0 -01:00 1969-12-31 23:00:00",
      "0 +00:00 1970-01-01 01:00:00", "0 +01:00 1970-01-02 01:00:00",
      "-1 +00:00 1969-12-31 23:59:60", "-1 +00:00 1969-12-31 23:59:59",
      "-2 +00:00 1969-12-31 23:59:60", "0 +00:00 1969-12-31 24:00:00",
      "253402300799 +00:01 9999-12-31 23:59:59", "-377705116800 -00:01 0000-01-01 00:00:00"]),
    (["UnixSecs", "= ", "UnixSecs"], ["5 5", "5 6", "-5 -5"]),
    (["UnixSecs", "YearShort2"], ["-6213559680101", "086470", "-6216721920199"]),
    (["OffsetOrZ", "= ", "Hour24_2"], ["Z 14", "+00:00 14", "-00:00 14", "+05:30 14", "z 14",
                                       "+0530 14", "-18:00 24"]),
    (["OffsetOrZ", "OffsetCompact"], ["Z+0000", "+05:30+0530", "+05:30-0530", "Z-0000"]),
    (["=at ", "Hour24_2"], ["at 14", "At 14", "at14", "at", "at 24", ">at 14 and more"]),
    (["=only"], ["only", "onlyx", ">onlyx", "onl", ""]),
    ([], ["", "x", ">x"]),
    (["Day2", "=.", "Month2", "=.", "YearExpanded"],
     ["29.02.-000004", "29.02.-000001", "31.04.+002026", "00.02.+002026"]),
    (["=" + "k" * 125, "Hour24_2"], ["k" * 125 + "14", ">" + "k" * 125 + "145",
                                    ">" + "k" * 125 + "1456", "k" * 124 + "14"]),
    (["=" + "k" * 126, "Hour24_2"], ["k" * 126 + "14", "k" * 126 + "145",
                                     ">" + "k" * 126 + "145", ">" + "k" * 126 + "14"]),
    (["UnixSecs", "Year4", "Month2", "Day2", "Hour24_2", "Hour12_2", "Minute2", "Second2",
      "Nanos3", "Nanos6", "Nanos9", "WeekdayIsoNum", "DayOfYear3", "IsoWeekYear4", "IsoWeek2",
      "YearShort2", "=9Z9"],
     ["178844430020260903140205001231234561234567894246202636269Z9",
      "178844430020260903140205001231234561234567894246202636268Z9",
      "0202609031402050012312345612345678942462026" "36269Z9"]),
    (["UnixSecs", "OffsetColon", "UnixSecs", "AmPm"],
     ["5+00:005AM", "50400+00:0050400PM", "5+00:005PM"]),
    (["UnixSecs", "=12", "=" + "k" * 49], ["512" + "k" * 49, "512k", "12" + "k" * 49]),
    (["Year4", "Month2", "DayOfYear3"], ["202609246", "202610246", "202609366"]),
    (["DayOfYear3", "Day2", "Year4"], ["246032026", "246042026"]),
    (["Day2", "=-", "Month2", "=-", "Year4"], ["32-13-2026", "31-13-2026", "03-09-2026"]),
    (["Hour12_2", "AmPm"], ["13XM", "12XM", "12AM"]),
    (["DayOfYear3", "= ", "Year4"], ["367x2026", "366x2026", "366 2024"]),
    (["IsoWeekYear4", "IsoWeek2", "WeekdayIsoNum"], ["2026549", "2026539", "2026364"]),
    (["WeekdayAbbr", "= ", "UnixSecs", "= ", "Month2"], ["Mon 1788444300 01", "Thu 1788444300 01"]),
    (["OffsetColon", "OffsetOrZ"], ["+00:00Z", "-00:00+00:00", "Z+00:00"]),
    (["Day", "= ", "MonthName", "= ", "Year4", "=, ", "Hour12", "=:", "Minute2", "= ", "AmPmSmall"],
     ["3 September 2026, 2:05 pm", "31 December 2026, 12:00 am", "13 May 2026, 11:59 am",
      "03 September 2026, 2:05 pm", "3 September 2026, 02:05 pm", "3 September 2026, 2:05 PM",
      "3 September 2026, 0:05 pm", "3 September 2026, 13:05 pm", "32 May 2026, 1:00 pm",
      "0 May 2026, 1:00 pm", "00 May 2026, 1:00 pm", "311 May 2026, 1:00 pm", " 3 May 2026, 1:00 pm",
      "May", "31 April 2026, 1:00 pm", "3 May 2026, :05 pm", "3 May 2026, 2:05 xm",
      "3 May 2026, 2:05 pn", "32 Xay", "0 Xay", "3 May 2026, 2:05 p", "3 May 2026, 2:05 Pm", ">3 May 2026, 2:05 pm."]),
    (["Month", "=/", "Day", "=/", "Year4", "= ", "Hour24", "=:", "Minute2"],
     ["9/3/2026 14:05", "12/31/2026 0:00", "1/1/2026 9:30", "12/31/2026 24:00", "13/1/2026 0:00",
      "0/1/2026 0:00", "09/3/2026 0:00", "9/3/2026 00:00", "9/3/2026 25:00", "9/3/2026 24:01",
      "/3/2026 0:00", "9//2026 0:00", "2/30/2026 0:00", "123/1/2026 0:00"]),
    (["Year4", "Month", "Day2"], ["2026903", "20261003", "20261303", "2026003", "202603", "20260903",
                                  "202612031", "2026123"]),
    (["Day", "Month2", "Year4"], ["3092026", "31122026", "092026", "2026", "311122026", "03092026"]),
    (["Hour24", "Minute2"], ["905", "1405", "2400", "005", "05", "14055", "2505", "0905"]),
    (["Hour12", "Minute2", "AmPm"], ["205PM", "1205AM", "1305PM", "0205PM", "05PM"]),
    (["Hour24"], ["0", "9", "24", "10", "25", "00", "", "x", ">123", ">9:", ">24x"]),
    (["Day", "= ", "Day2", "= ", "DaySpace2", "= ", "Month", "= ", "Month2", "= ", "Year4", "= ",
      "Hour24", "= ", "Hour12", "= ", "AmPm", "= ", "AmPmSmall"],
     ["3 03  3 9 09 2026 14 2 PM pm", "3 04  3 9 09 2026 14 2 PM pm", "3 03  3 9 10 2026 14 2 PM pm",
      "3 03  3 9 09 2026 14 3 PM pm", "3 03  3 9 09 2026 14 2 PM am", "3 03  3 9 09 2026 2 2 AM am",
      "3 03  3 9 09 2026 12 12 PM pm", "3 03  3 9 09 2026 0 12 AM am"]),
    (["Hour24_2"], ["14" + "x" * 127, "14" + "x" * 126, ">14" + "x" * 127]),
]

# One good text of each format, damaged every way one byte can be.
DAMAGED = [
    ("rfc3339", "2024-02-29T23:59:60.120Z"), ("rfc3339", "1996-12-19T16:39:57-00:30"),
    ("rfc3339_lenient", "2024-02-29 20:19:10"), ("rfc3339_prefix", "1999-12-31T23:59:59.9+17:59"),
    ("iso_date", "2023-12-31"), ("iso_date_expanded", "-000400-02-29"),
    ("iso_time", "24:00:00,000"), ("iso_datetime", "9999-12-31T20:10:30.000000001"),
    ("iso_week_date", "2020-W53-7"), ("iso_ordinal_date", "2024-366"),
    ("rfc5322", "Sat, 29 Feb 2020 (a) 19:59:10 +0130"), ("rfc5322", "1 Mar 49 10:00 (b)EST"),
    ("http_date", "Sun, 06 Nov 1994 08:49:37 GMT"), ("http_date", "Sunday, 06-Nov-94 08:49:37 GMT"),
    ("http_date", "Sun Nov  6 08:49:37 1994"), ("unix_secs", "-377705116800"),
    ("unix_secs", "253402300799"),
    (0, "2026-12-31T24:00:00.000000000+05:30"), (1, "+00202609 31405+0530"),
    (2, "Thursday,  3 September 2026 12:05 PM"), (4, "2026-W53-7 23"),
    (6, "1402PM0500123123456123456789"), (9, "20262609SeptemberSep03 3246ThuThursday4202636"),
    (13, "17884443000900007-"), (14, "-1 +00:00 1969-12-31 23:59:60"), (17, "-00:00 14"),
    (36, "3 September 2026, 2:05 pm"), (37, "10/9/2026 24:00"), (38, "2026903"),
]
ORDER = ["rfc3339", "rfc3339_lenient", "rfc3339_prefix", "iso_date", "iso_date_expanded",
         "iso_time", "iso_datetime", "iso_week_date", "iso_ordinal_date", "rfc5322",
         "http_date", "unix_secs"]
CALL = {n: "parse_" + n for n in ORDER}
CALL["unix_secs"] = "from_unix_secs"
EXPECT = ["Digit", "Separator", "TimeDesignator", "Sign", "MonthName", "WeekdayName", "AmPm",
          "Literal", "EndOfInput", "Value", "Agreement", "Length"]


def shown(b):
    return "".join(chr(c) if 32 <= c < 127 else "<%02x>" % c for c in b)


def line_of(p):
    """A `Parsed`, every field."""
    y = p["y"]
    return "%s%06d-%02d-%02d %02d:%02d:%02d.%09d%s%s%s%s%s%s, %d read" % (
        "-" if y < 0 else "+", abs(y), p["m"], p["d"], p["h"], p["mi"], p["s"], p["n"],
        " date" if p["has_date"] else "", " time" if p["has_time"] else "",
        " offset %d" % p["off"] if p["has_offset"] else "",
        " unknown" if p["unknown"] else "", " leap" if p["leap"] else "",
        " hour24" if p["next"] else "", p["consumed"])


def outcome(f, *a):
    try:
        return f(*a)
    except model.Bad as b:
        return b


def told(r):
    return "at %d, %s" % (r.at, r.expected) if isinstance(r, model.Bad) else line_of(r)


def now_of(secs):
    return secs // 86400, secs % 86400


def with_layout(i, text):
    prefix = text[:1] == b">"
    return outcome(model.read_layout, LAYOUTS[i][0], text[1:] if prefix else text, prefix)


def golden_named():
    out = []
    for c in NAMED:
        t = c[1].encode()
        now = c[2] if len(c) > 2 else NOW
        out.append("%s [%s]\n    %s\n" % (c[0], shown(t), told(outcome(model.read, c[0], t, now_of(now)))))
    return "".join(out)


def golden_layout():
    out = []
    for i, (_parts, texts) in enumerate(LAYOUTS):
        for t in texts:
            b = t.encode()
            out.append("%d [%s]\n    %s\n" % (i, shown(b), told(with_layout(i, b))))
    return "".join(out)


MOD = 1000000007


def mixed(h, r):
    if isinstance(r, model.Bad):
        for v in (1, r.at, EXPECT.index(r.expected)):
            h = (h * 131 + v) % MOD
        return h
    flags = sum(1 << k for k, n in enumerate(("has_date", "has_time", "has_offset", "unknown",
                                              "leap", "next")) if r[n])
    for v in (2, r["y"] + 10000, r["m"] * 32 + r["d"], r["h"] * 3600 + r["mi"] * 60 + r["s"],
              r["n"], r["off"] + 64800, flags, r["consumed"]):
        h = (h * 131 + v) % MOD
    return h


def damages(t):
    """Every text one step from `t`: each byte any of the 256, each byte gone, a byte
    of six put in anywhere, and every front of it."""
    for k in range(len(t)):
        for b in range(256):
            yield t[:k] + bytes([b]) + t[k + 1:]
    for k in range(len(t)):
        yield t[:k] + t[k + 1:]
    for k in range(len(t) + 1):
        for b in b"0 -:+Z":
            yield t[:k] + bytes([b]) + t[k:]
    for k in range(len(t)):
        yield t[:k]


def golden_damaged():
    out = []
    for which, text in DAMAGED:
        good = h = n = 0
        for t in damages(text.encode()):
            if isinstance(which, int):
                r = outcome(model.read_layout, LAYOUTS[which][0], t, False)
            else:
                r = outcome(model.read, which, t, now_of(NOW))
            n += 1
            good += not isinstance(r, model.Bad)
            h = mixed(h, r)
        out.append("%s [%s]\n    %d tried, %d read, mixed %d\n" % (which, text, n, good, h))
    return "".join(out)


# ---- the programs

def quoted(text):
    out = []
    for ch in text:
        out.append({"\\": "\\\\", '"': '\\"', "\n": "\\n", "\r": "\\r", "\t": "\\t"}.get(
            ch, ch if 32 <= ord(ch) < 127 else "\\u{%x}" % ord(ch)))
    return '"%s"' % "".join(out)


def table(name, rows, doc):
    """A function of the row's number that answers its text."""
    body = "".join("        (%di64) { pass %s; },\n" % (i, quoted(r)) for i, r in enumerate(rows))
    return """%s
func:%s = string(int64:i) never fails {
    pick (i) {
%s        (*) { #unreachable(); }
    }
    #unreachable();
};
""" % (doc, name, body)


def numbers(name, rows, doc):
    """The same, of a number, with the commonest one last."""
    most = max(set(rows), key=rows.count)
    body = "".join("        (%di64) { pass %di64; },\n" % (i, r)
                   for i, r in enumerate(rows) if r != most)
    return """%s
func:%s = int64(int64:i) never fails {
    pick (i) {
%s        (*) { pass %di64; }
    }
    pass %di64;
};
""" % (doc, name, body, most, most)


HEAD = """// expect-exit: 0
// expect-golden: %s
//
%s//
// WHAT IT SHOULD PRINT IS WORKED OUT BY A SECOND READING OF EVERY FORMAT, in Python
// (`meta/roadmap/0.4/0.4.2_tools/model.py`), which shares no code with `fmt` and
// takes every calendar fact from `datetime`. `make.py` beside it writes this file
// and its golden.
mod:%s;

use "../../src/lib.npk".*;
"""

SAY = """
// The page on stdout, in one `write`, as `formats_named.npk` prints.
func:say = int32(Bytes->:page) never fails {
    string:text = raw bytes_take(page);
    Result<cstring>:c = to_cstring(text);
    if (c.is_error) { pass 20i32; }
    cstring:s = move(c.value);
    Result<int64>:w = sys(1i64, 1i64, s.ptr, s.len);
    if (w.is_error) { pass 21i32; }
    if (w.value != s.len) { pass 22i32; }
    pass 0i32;
};
"""

FAIL = """
func:failsafe = int32(Error:e) {
    pick (e) {
        (ETimeValue)        { exit 87i32; },
        (ETimeParse)        { exit 86i32; },
        (ETimeZone)         { exit 85i32; },
        (HeapBadRequest)    { exit 91i32; },
        (HeapOom)           { exit 92i32; },
        (IntOverflow)       { exit 93i32; },
        (OutOfBounds)       { exit 94i32; },
        (Unreachable)       { exit 95i32; },
        (WildLeak)          { exit 96i32; },
        (DivByZero)         { exit 97i32; },
        (DivOverflow)       { exit 98i32; },
        (StackExhausted)    { exit 106i32; },
        (MachineFault)      { exit 107i32; },
        (DecreasesViolated) { exit 108i32; },
        (LimitViolated)     { exit 109i32; },
        (*)                 { exit 99i32; }
    }
    exit 9i32;
};
"""

SHOW = """
// A text, each byte that is no printable ASCII as `<hh>`.
func:put_shown = NIL(Bytes->:b, fixed uint8[]:t) never fails {
    for (int64:i in 0i64...t.len) {
        uint8:c = t[i];
        if ((c >= 32u8) && (c < 127u8)) { drop bytes_push(b, c); }
        else {
            drop bytes_push(b, 60u8);
            drop put_hex(b, c / 16u8);
            drop put_hex(b, c % 16u8);
            drop bytes_push(b, 62u8);
        }
    }
    pass NIL;
};

func:put_hex = NIL(Bytes->:b, uint8:v) never fails {
    if (v < 10u8) { drop bytes_push(b, 48u8 + v); }
    else          { drop bytes_push(b, 87u8 + v); }
    pass NIL;
};

func:put_expect = NIL(Bytes->:b, ParseExpect:e) never fails {
    pick (e) {
        (ParseExpect.Digit)          { drop bytes_extend_str(b, "Digit"); },
        (ParseExpect.Separator)      { drop bytes_extend_str(b, "Separator"); },
        (ParseExpect.TimeDesignator) { drop bytes_extend_str(b, "TimeDesignator"); },
        (ParseExpect.Sign)           { drop bytes_extend_str(b, "Sign"); },
        (ParseExpect.MonthName)      { drop bytes_extend_str(b, "MonthName"); },
        (ParseExpect.WeekdayName)    { drop bytes_extend_str(b, "WeekdayName"); },
        (ParseExpect.AmPm)           { drop bytes_extend_str(b, "AmPm"); },
        (ParseExpect.Literal)        { drop bytes_extend_str(b, "Literal"); },
        (ParseExpect.EndOfInput)     { drop bytes_extend_str(b, "EndOfInput"); },
        (ParseExpect.Value)          { drop bytes_extend_str(b, "Value"); },
        (ParseExpect.Agreement)      { drop bytes_extend_str(b, "Agreement"); },
        (ParseExpect.Length)         { drop bytes_extend_str(b, "Length"); }
    }
    pass NIL;
};

func:put_two = NIL(Bytes->:b, int64:v) never fails {
    if (v < 10i64) { drop bytes_push(b, 48u8); }
    drop bytes_put_int(b, v);
    pass NIL;
};

// Every field of a `Parsed`, or where the reading stopped and for what.
func:put_answer = NIL(Bytes->:b, Result<Parsed>:r, ParseError:w) never fails {
    drop bytes_extend_str(b, "    ");
    if (r.is_error) {
        drop bytes_extend_str(b, "at ");
        drop bytes_put_int(b, w.at);
        drop bytes_extend_str(b, ", ");
        drop put_expect(b, w.expected);
        drop bytes_push(b, 10u8);
        pass NIL;
    }
    Parsed:p = r.value;
    drop to_iso_date_expanded(p.civil.date, b);
    drop bytes_push(b, 32u8);
    drop put_two(b, p.civil.time.hour => int64);
    drop bytes_push(b, 58u8);
    drop put_two(b, p.civil.time.minute => int64);
    drop bytes_push(b, 58u8);
    drop put_two(b, p.civil.time.second => int64);
    drop bytes_push(b, 46u8);
    int64:scale = 100000000i64;
    while (scale > 0i64) decreases scale {
        drop bytes_put_int(b, ((p.civil.time.nanos => int64) / scale) % 10i64);
        scale = scale / 10i64;
    }
    if (p.has_date)       { drop bytes_extend_str(b, " date"); }
    if (p.has_time)       { drop bytes_extend_str(b, " time"); }
    if (p.has_offset)     {
        drop bytes_extend_str(b, " offset ");
        drop bytes_put_int(b, p.offset_secs => int64);
    }
    if (p.offset_unknown) { drop bytes_extend_str(b, " unknown"); }
    if (p.folded_leap)    { drop bytes_extend_str(b, " leap"); }
    if (p.folded_hour24)  { drop bytes_extend_str(b, " hour24"); }
    drop bytes_extend_str(b, ", ");
    drop bytes_put_int(b, p.consumed);
    drop bytes_extend_str(b, " read\\n");
    pass NIL;
};
"""


def dispatch():
    rows = ""
    for i, n in enumerate(ORDER):
        call = "%s(t, now, why)" % CALL[n] if n == "http_date" else "%s(t, why)" % CALL[n]
        rows += "    if (which == %di64) { pass relay %s; }\n" % (i, call)
    names = "".join('        (%di64) { pass "%s"; },\n' % (i, n) for i, n in enumerate(ORDER))
    return """
// THE PARSERS, by number.
func:parser_name = string(int64:which) never fails {
    pick (which) {
%s        (*) { #unreachable(); }
    }
    #unreachable();
};

func:read_named = Parsed(int64:which, fixed uint8[]:t, Timestamp:now, ParseError->:why) {
%s    #unreachable();
};
""" % (names, rows)


def build_layout(wanted):
    """`layout_of(i)`, for the layouts asked for."""
    rows = ""
    for i in wanted:
        rows += "        (%di64) {\n" % i
        for p in LAYOUTS[i][0]:
            if p[:1] == "=":
                rows += "            drop layout_lit(l, %s);\n" % quoted(p[1:])
            else:
                rows += "            drop layout_push(l, FmtPart.%s);\n" % p
        rows += "        },\n"
    return """
// THE LAYOUTS, by number: `i`'s parts put in `l`.
func:fill_layout = NIL(Layout->:l, int64:i) never fails {
    pick (i) {
%s        (*) { #unreachable(); }
    }
    pass NIL;
};
""" % rows


def program_named():
    return HEAD % ("parse_named", """// EVERY NAMED FORMAT, READ (cycle 0.4.2; `FORMAT_MODEL.md` §6): %d texts by twelve
// parsers, and for each what the text said, every field of the `Parsed`, or the byte
// where the reading stopped and what was expected there (F-13 ... F-18).
""" % len(NAMED), "parse_named") + dispatch() + "\n" + numbers(
        "which_of", [ORDER.index(c[0]) for c in NAMED], "// Which parser reads case `i`.") \
        + "\n" + table("text_of", [c[1] for c in NAMED], "// And the text.") + "\n" \
        + numbers("now_of", [c[2] if len(c) > 2 else NOW for c in NAMED],
                  "// And the time an old HTTP date's two digits are read by.") + SHOW + SAY + """
func:main = int32(cstring[]:_~argv) {
    Bytes:page = raw bytes_init(0i64);
    for (int64:i in 0i64...%di64) {
        int64:which = raw which_of(i);
        string:s = raw text_of(i);
        ParseError:w = ParseError{ at: -1i64, expected: ParseExpect.Digit };
        Timestamp:now = timestamp_of(raw now_of(i), 0i64) ?| #unreachable();
        drop bytes_extend_str(@page, raw parser_name(which));
        drop bytes_extend_str(@page, " [");
        drop put_shown(@page, string_bytes(s));
        drop bytes_extend_str(@page, "]\\n");
        Result<Parsed>:r = read_named(which, string_bytes(s), now, @w);
        drop put_answer(@page, r, w);
    }
    exit raw say(@page);
};
""" % len(NAMED) + FAIL


def program_layout():
    texts = [(i, t) for i, (_p, ts) in enumerate(LAYOUTS) for t in ts]
    return HEAD % ("parse_layout", """// A LAYOUT, READ (cycle 0.4.2; `FORMAT_MODEL.md` F-7, F-13 ... F-18; TM-285): %d
// texts by %d layouts, and for each what the text said or where it stopped. A text
// written here with `>` in front is read by `parse_with_prefix`, without the `>`.
""" % (len(texts), len(LAYOUTS)), "parse_layout") + build_layout(range(len(LAYOUTS))) + "\n" \
        + numbers("layout_no", [i for i, _t in texts], "// Which layout reads case `i`.") + "\n" \
        + table("text_of", [t for _i, t in texts], "// And the text.") + SHOW + SAY + """
func:main = int32(cstring[]:_~argv) {
    Bytes:page = raw bytes_init(0i64);
    for (int64:i in 0i64...%di64) {
        int64:no = raw layout_no(i);
        string:s = raw text_of(i);
        ParseError:w = ParseError{ at: -1i64, expected: ParseExpect.Digit };
        Layout:l = raw layout_new();
        drop fill_layout(@l, no);
        if (!(raw layout_validate(@l))) { exit 30i32; }
        drop bytes_put_int(@page, no);
        drop bytes_extend_str(@page, " [");
        drop put_shown(@page, string_bytes(s));
        drop bytes_extend_str(@page, "]\\n");
        bool:prefix = false;
        if (string_bytes(s).len > 0i64) { prefix = (string_bytes(s)[0i64] == 62u8); }
        if (prefix) {
            Result<Parsed>:r = parse_with_prefix(string_bytes(s)[1i64...string_bytes(s).len], @l, @w);
            drop put_answer(@page, r, w);
        } else {
            Result<Parsed>:q = parse_with(string_bytes(s), @l, @w);
            drop put_answer(@page, q, w);
        }
        drop layout_free(move(l));
    }
    exit raw say(@page);
};
""" % len(texts) + FAIL


def program_damaged():
    kinds = [100 + k if isinstance(k, int) else ORDER.index(k) for k, _t in DAMAGED]
    wanted = [k for k, _t in DAMAGED if isinstance(k, int)]
    return HEAD % ("parse_damaged", """// EVERY TEXT ONE STEP FROM A GOOD ONE (cycle 0.4.2; `FORMAT_MODEL.md` §6): each of %d
// texts with each byte made each of the 256, with each byte taken out, with one of
// six bytes put in anywhere, and cut short everywhere. What each says, or where it
// stops and for what, is mixed into one number per text, so a parser that answers
// one of them otherwise prints another number. Nothing here may trap.
""" % len(DAMAGED), "parse_damaged") + dispatch() + build_layout(wanted) + "\n" \
        + numbers("kind_of", kinds, "// Which parser reads text `i`, or 100 and a layout's number.") \
        + "\n" + table("text_of", [t for _k, t in DAMAGED], "// And the text.") + SAY + """
fixed int64:NOW = %di64;

struct:Tally = { int64:tried; int64:good; int64:mix; };

func:mix = NIL(Tally->:t, int64:v) never fails {
    t.mix = ((t.mix * 131i64) + v) %% 1000000007i64;
    pass NIL;
};

func:flag = int64(bool:b, int64:v) never fails {
    if (b) { pass v; }
    pass 0i64;
};

func:expect_no = int64(ParseExpect:e) never fails {
    pick (e) {
%s    }
    pass 99i64;
};

func:count = NIL(Tally->:t, Result<Parsed>:r, ParseError:w) never fails {
    t.tried = t.tried + 1i64;
    if (r.is_error) {
        drop mix(t, 1i64);
        drop mix(t, w.at);
        drop mix(t, raw expect_no(w.expected));
        pass NIL;
    }
    Parsed:p = r.value;
    t.good = t.good + 1i64;
    drop mix(t, 2i64);
    drop mix(t, (p.civil.date.year => int64) + 10000i64);
    drop mix(t, ((p.civil.date.month => int64) * 32i64) + (p.civil.date.day => int64));
    drop mix(t, ((p.civil.time.hour => int64) * 3600i64) + ((p.civil.time.minute => int64) * 60i64)
                + (p.civil.time.second => int64));
    drop mix(t, p.civil.time.nanos => int64);
    drop mix(t, (p.offset_secs => int64) + 64800i64);
    drop mix(t, (raw flag(p.has_date, 1i64)) + (raw flag(p.has_time, 2i64))
                + (raw flag(p.has_offset, 4i64)) + (raw flag(p.offset_unknown, 8i64))
                + (raw flag(p.folded_leap, 16i64)) + (raw flag(p.folded_hour24, 32i64)));
    drop mix(t, p.consumed);
    pass NIL;
};

// The text in `b`, read and counted.
func:try = NIL(Tally->:t, int64:kind, Layout->:l, Timestamp:now, Bytes->:b) never fails {
    ParseError:w = ParseError{ at: -1i64, expected: ParseExpect.Digit };
    fixed uint8[]:v = raw bytes_view(b);
    if (kind >= 100i64) {
        Result<Parsed>:r = parse_with(v, l, @w);
        drop count(t, r, w);
    } else {
        Result<Parsed>:q = read_named(kind, v, now, @w);
        drop count(t, q, w);
    }
    pass NIL;
};

// `s` with the bytes from `at` to `at + gone` taken out, and `put` in their place
// when it is not -1.
func:damaged = Bytes(fixed uint8[]:s, int64:at, int64:gone, int64:put) never fails {
    Bytes:b = raw bytes_init(0i64);
    drop bytes_extend(@b, s[0i64...at]);
    if (put >= 0i64) { drop bytes_push(@b, put =>! uint8); }
    drop bytes_extend(@b, s[(at + gone)...s.len]);
    pass move(b);
};

func:main = int32(cstring[]:_~argv) {
    Bytes:page = raw bytes_init(0i64);
    Timestamp:now = timestamp_of(NOW, 0i64) ?| #unreachable();
    string:six = "0 -:+Z";
    for (int64:i in 0i64...%di64) {
        int64:kind = raw kind_of(i);
        string:s = raw text_of(i);
        int64:n = string_bytes(s).len;
        Layout:l = raw layout_new();
        if (kind >= 100i64) { drop fill_layout(@l, kind - 100i64); }
        Tally:t = Tally{ tried: 0i64, good: 0i64, mix: 0i64 };
        for (int64:k in 0i64...n) {
            for (int64:c in 0i64...256i64) {
                Bytes:b = raw damaged(string_bytes(s), k, 1i64, c);
                drop try(@t, kind, @l, now, @b);
            }
        }
        for (int64:k2 in 0i64...n) {
            Bytes:b2 = raw damaged(string_bytes(s), k2, 1i64, -1i64);
            drop try(@t, kind, @l, now, @b2);
        }
        for (int64:k3 in 0i64..n) {
            for (int64:j in 0i64...6i64) {
                Bytes:b3 = raw damaged(string_bytes(s), k3, 0i64, string_bytes(six)[j] => int64);
                drop try(@t, kind, @l, now, @b3);
            }
        }
        for (int64:k4 in 0i64...n) {
            Bytes:b4 = raw damaged(string_bytes(s), k4, n - k4, -1i64);
            drop try(@t, kind, @l, now, @b4);
        }
        drop layout_free(move(l));
        if (kind >= 100i64) { drop bytes_put_int(@page, kind - 100i64); }
        else                { drop bytes_extend_str(@page, raw parser_name(kind)); }
        drop bytes_extend_str(@page, " [");
        drop bytes_extend_str(@page, s);
        drop bytes_extend_str(@page, "]\\n    ");
        drop bytes_put_int(@page, t.tried);
        drop bytes_extend_str(@page, " tried, ");
        drop bytes_put_int(@page, t.good);
        drop bytes_extend_str(@page, " read, mixed ");
        drop bytes_put_int(@page, t.mix);
        drop bytes_push(@page, 10u8);
    }
    exit raw say(@page);
};
""" % (NOW, ",\n".join("        (ParseExpect.%s) { pass %di64; }" % (e, i)
                      for i, e in enumerate(EXPECT)) + "\n", len(DAMAGED)) + FAIL


def main():
    tree = os.path.dirname(os.path.abspath(__file__))
    while not os.path.isfile(os.path.join(tree, "nitpick.toml")):
        if tree == os.path.dirname(tree):
            sys.exit("make.py: no nitpick.toml above this file")
        tree = os.path.dirname(tree)
    at = os.path.join(tree, "tests", "golden")
    for name, program, golden in (("parse_named", program_named, golden_named),
                                  ("parse_layout", program_layout, golden_layout),
                                  ("parse_damaged", program_damaged, golden_damaged)):
        with open(os.path.join(at, name + ".npk"), "w", newline="\n") as fh:
            fh.write(program())
        with open(os.path.join(at, name + ".txt"), "w", newline="\n") as fh:
            fh.write(golden())


if __name__ == "__main__":
    main()
