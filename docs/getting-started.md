# Getting started

## What you need

- Linux on a 64-bit Intel or AMD machine.
- The Nitpick compiler, `npkc`, its runtime object `npkrt.o`, and LLVM 20's `llc` and `ld.lld`, and
  its `opt` for a faster program. The compiler's own
  [`INSTALL.md`](https://github.com/alternative-intelligence-cp/nitpick/blob/main/INSTALL.md) builds
  and installs the first two in a few minutes. This library is tested with one commit of the
  compiler at a time, and the [`README`](../README.md) names it. If yours refuses the library, build
  that one.
- A copy of this repository. There is nothing to install: your program names a file of it.

## The first program

It reads a date and prints the date a month later. It is the whole of
[`examples/first.npk`](../examples/first.npk):

<!-- from examples/first.npk -->
```nitpick
mod:first;
use "../src/lib.npk".*;

func:a_month_later = NIL(string:text, Bytes->:page) {
    ParseError:why = ParseError{ at: 0i64, expected: ParseExpect.Digit };
    Parsed:p = relay parse_iso_date(string_bytes(text), @why);
    relay to_iso_date(relay date_add(p.civil.date, raw period_months(1i32)), page);
    pass NIL;
};

func:main = int32(cstring[]:_~argv) {
    Bytes:page = raw bytes_init(32i64);
    if (a_month_later("2026-01-31", @page).is_error) { exit 1i32; }
    drop bytes_extend_str(@page, "\n");
    string:s = raw bytes_take(@page);
    if (sys(1i64, 1i64, s.ptr, s.len).is_error) { exit 2i32; }
    exit 0i32;
};

func:failsafe = int32(Error:e) {
    pick (e) {
        (ETimeValue)   { exit 80i32; },  (ETimeParse)     { exit 81i32; },
        (ETimeZone)    { exit 82i32; },  (HeapBadRequest) { exit 91i32; },
        (HeapOom)      { exit 92i32; },  (IntOverflow)    { exit 93i32; },
        (OutOfBounds)  { exit 94i32; },  (Unreachable)    { exit 95i32; },
        (WildLeak)     { exit 96i32; },  (DivByZero)      { exit 97i32; },
        (DivOverflow)  { exit 98i32; },  (StackExhausted) { exit 106i32; },
        (MachineFault) { exit 107i32; }, (DecreasesViolated) { exit 108i32; },
        (LimitViolated) { exit 109i32; }, (*) { exit 99i32; }
    }
    exit 99i32;
};
```

Run it from the top of this repository. `npkrt.o` is named here where the compiler's guide puts it.
If yours is somewhere else, name that place:

```sh
mkdir -p build
npkc examples/first.npk -o build/first.ll
llc -O0 -filetype=obj -relocation-model=static build/first.ll -o build/first.o
ld.lld -static -o build/first build/first.o ~/.local/lib/nitpick/npkrt.o
./build/first
```

It prints

<!-- from examples/first.txt -->
```text
2026-02-28
```

since February 2026 has 28 days. [Dates and spans](dates.md) says more about that.

For a faster program, put `opt -O2 -S build/first.ll -o build/first.opt.ll` before `llc`, and give
`llc` that file and `-O2`.

## What is in it

**The library is one import.** `use "../src/lib.npk".*;` brings in every public name. The path goes
from your program's file to this repository's, so a program in a directory beside your copy of the
library writes `use "../nitpick-time/src/lib.npk".*;`. The `mod:` line is the file's own name.

**Text goes into a `Bytes`.** Everything here that writes text adds it to the end of a `Bytes` that
you made with `bytes_init`. One can hold a whole page before you print it. The number is the room to
start with, and it grows. `bytes_take` hands you a copy of the text as a `string`. The `Bytes` keeps
its own, so call `bytes_clear` before you use it for something else.

**A function that reads text says what was wrong with it.** `ParseError` is where it says so. You
make one, lend it with `@`, and look at it only when the function has failed.

**`failsafe` is where your program stops when something goes wrong that it did not deal with.** The
compiler asks for a line for each error that could reach it, and using this library asks for the
fifteen above. Copy them. [When something fails](failsafe.md) says more.

**The words in front of each call** say what is to happen if it fails. `relay` hands the failure on,
`raw` and `drop` are for functions that never fail, and `.is_error` asks. The next page has all of
it.

## Where to go next

[Just enough of the language](language.md) if Nitpick is new to you. Then [The model](model.md),
which is the one page to read before you write anything real. It is about which type to keep a time
in, and that is where most mistakes with dates start.
