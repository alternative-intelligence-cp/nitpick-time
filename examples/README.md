# Examples

Small programs to read, run and copy from. Each is compiled and run by the library's tests, and what it
prints is the `.txt` beside it. The [guide](../docs/README.md) explains them.

[Getting started](../docs/getting-started.md) says how to build one. `list.npk`, for instance, from the top
of this repository:

```sh
npkc examples/list.npk -o build/list.ll
```

and then `llc` and `ld.lld` as there.

| Program | What it shows |
|---|---|
| [`first.npk`](first.npk) | read a date, and print the date a month later |
| [`arguments.npk`](arguments.npk) | dates from the command line, with a bad one reported |
| **Dates** | |
| [`calendar.npk`](calendar.npk) | the weekday, the week, the day of the year, the days between |
| [`between.npk`](between.npk) | how long from one date to another |
| [`months.npk`](months.npk) | adding months, and a list of monthly dates |
| [`period_text.npk`](period_text.npk) | a span as text, such as `P1M` |
| [`rounding.npk`](rounding.npk) | cutting and rounding |
| [`list.npk`](list.npk) | a list of dates, sorted |
| **Formats** | |
| [`rfc3339.npk`](rfc3339.npk) | RFC 3339, for logs and JSON |
| [`iso8601.npk`](iso8601.npk) | ISO 8601: a date, a time, both, a week date, a day of the year |
| [`rfc5322.npk`](rfc5322.npk) | email |
| [`http_date.npk`](http_date.npk) | HTTP |
| [`unix_seconds.npk`](unix_seconds.npk) | seconds since 1970 |
| [`layout.npk`](layout.npk) | a format of your own |
| [`parse_errors.npk`](parse_errors.npk) | what a text that cannot be read says about itself |
| **Zones** | |
| [`zones.npk`](zones.npk) | one moment in three places |
| [`clock_changes.npk`](clock_changes.npk) | a reading that came never, or twice |
| [`tomorrow.npk`](tomorrow.npk) | the same time tomorrow, and 24 hours from now |
| **The machine's clock**, with no `.txt`, since each run prints something else | |
| [`live/now.npk`](live/now.npk) | what time it is |
| [`live/stopwatch.npk`](live/stopwatch.npk) | how long something took |
| [`live/timeout.npk`](live/timeout.npk) | trying until a time limit |
| [`live/here.npk`](live/here.npk) | which zone this machine is in |
