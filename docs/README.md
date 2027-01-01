# The `ntime` guide

`ntime` is dates and times for programs written in Nitpick: the calendar, points in time, spans,
time zones, and the texts they are written as.

Read the first three pages in order, and skip the second if you write Nitpick already. After them,
go to the one you need.

| Page | What it answers |
|---|---|
| [Getting started](getting-started.md) | how to build and run a first program |
| [Just enough of the language](language.md) | what these pages use of Nitpick, if it is new to you |
| [The model](model.md) | which type is the one you want, and why there are so many |
| [Dates and spans](dates.md) | weekdays and weeks, a month from now, how long between two dates, rounding |
| [Formats](formats.md) | writing a date as text, reading one, and a format of your own |
| [Time zones](zones.md) | what the clocks show in a place, and the two hours a year that are not simple |
| [The machine's clock](clock.md) | what time it is, how long something took, where the machine is |
| [When something fails](failsafe.md) | the three errors, and what your `failsafe` has to name |
| [Versions](versions.md) | what a version number promises, and how new the zone tables are |
| [What is not here](not-here.md) | leap seconds, format strings, other calendars, and what to do instead |
| [Every public name](functions.md) | all of them, with what each takes and answers |

Every program on these pages is a file in [`examples/`](../examples/README.md), and what it prints
is what it printed: the library's tests compile and run each one, and compare the two with the page.
The four that ask the machine's clock or its zone print something else each time, and are only run.

The rules behind all this, with the reasons, are the specification in
[`meta/specs/`](../meta/specs/README.md). You do not need it to use the library.
