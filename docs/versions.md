# Versions

The version is in [`nitpick.toml`](../nitpick.toml). It has three numbers: major, minor, patch.

**While the first number is 0, anything may still change.** It stays 0 until the compiler has
reached its own 1.0 and a real program has used this library for a while. From 1.0 on, the numbers
mean this:

| What changed | The number that moves |
|---|---|
| **a new error** | **major** |
| a public name taken away or renamed, or the types it takes or answers changed | major |
| a new choice in an enum a program has to go through, such as `ParseExpect` | major |
| **a new release of the time-zone tables** | **minor** |
| a new public name | minor |
| a mistake corrected | patch |

**A new error is a major version, and that is the one to know about.** Your `failsafe` names every
error that can reach it, so a new one stops your program from compiling until you add a line. That
is the language working as it should, and it is not something to find in a small update. This
library has three errors: `ETimeValue`, `ETimeParse` and `ETimeZone`. Keeping to three is part of
the promise.

**New time-zone tables are a minor version and never a patch.** They change answers. A country that
moved its clocks gives other times for the dates it covers, with the program unchanged. That is
right, and you should know of it beforehand, so a patch never does it.

## Which tables you have

`ntime_tzdb_version()` answers the name of the IANA release, such as `2026f`. They come with the
library and not from the machine, so the same build gives the same answers everywhere, and a program
that runs for years has the tables it was built with.

They hold each zone's own history from before 1970, as the database keeps it. Many machines' own
tables leave that out, so for 110 names they can give another offset for those years.

## What is not promised

- Names that are public in a module and are not in [`src/lib.npk`](../src/lib.npk). That file is the
  list, also for a program that imports a module alone.
- Which of two things is wrong first, when a text or a date has more than one thing wrong with it.
- The words of `parse_error_text`. Look at the `ParseError` instead.
- Speed, and how much memory anything takes.
