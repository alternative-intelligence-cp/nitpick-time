# Cycle 1.0 — Release

**Documentation, the API freeze, the `failsafe` arm contract, and versioning.**

## Decisions in

TM-013 (versioning, and adding an error identity is a major version). Settled;
this cycle **publishes** it rather than deciding it.

## Subcycles

| # | Topic | Ends with |
|---|---|---|
| 1.0.0 | **The API freeze** — the public surface enumerated and reviewed name by name | `src/lib.npk` as the contract |
| 1.0.1 | **The `failsafe` contract** — the generated per-import arm list, published | a consumer knows exactly what importing costs |
| 1.0.2 | **The guide** — `docs/` | a person can build a program from the documentation alone |
| 1.0.3 | **Examples** — one per format, plus the two consumers | every example built and run by the harness |
| 1.0.4 | **Versioning** — TM-013 published where a consumer will read it | a stated policy |
| 1.0.5 | **Close** | `done/1.0/`, the post-1.0 map reviewed |

## Checklist

### 1.0.0 — the API freeze
*(From cycle 0.3's close — `meta/roadmap/done/0.3/0.3.3.md` §7: whether the
library exports the test seam, `HostReadings` and the machine's
implementation, `MachineHost` — in `tests/double/host_double.npk` since cycle
0.3.3 (TM-261) — so that a consumer's clock-dependent code can be written
against it and tested with a double of its own. Recommendation: not before a
consumer asks; each public name is a major version to take away (TM-013). It
waits for a consumer: the author's before this cycle if one asks, and this
subcycle's review of the surface otherwise.)*
- [x] `src/lib.npk` lists every public name, one per line, grouped by module
      — *176 of them, and `check_guide` holds `docs/functions.md` to it (TM-320)*
- [x] each reviewed: is it needed, is it named right, does it belong at this layer?
      — *by what a page had to say of each. Four that no consumer needs are in "For the last gate", 1*
*(The box "anything not needed removed" stands under 1.0.5 since 2027-01-01: nothing was removed here, and which names go is the author's to say before the release.)*
- [x] a conformance test that imports the umbrella and touches every name, so a removal breaks a test rather than a user
      — *`tests/conformance/every_name.npk` (TM-322)*
- [x] the four refusals confirmed to still be refusals, with rejection tests:
      `Instant ↔ Timestamp`, `Period + Timestamp`, `layout_from_pattern`, and a
      `failsafe` missing an arm
      — *`probe20c` and `probe20d`, `probe26`, `probe23c`, and `probe11b`*

### 1.0.1 — the `failsafe` contract
- [x] the per-import arm table (`COMPAT.md` §6) generated, not written (S-6)
      — *`arms.published`, on `docs/failsafe.md` (TM-321)*
- [x] `check_failsafe_arms` proving the published table is what a program actually owes
      — *it compares the page with the bills it measures, and part G has seen it red*
- [x] the budget of three stated as part of the contract, with TM-013's
      major-version rule beside it
      — *`docs/failsafe.md` and `docs/versions.md`*
- [x] the one-arm case for `cal`-only consumers stated prominently — it is the
      library's best answer to "what does importing this cost me"
      — *the table's first rows: one of the library's, eleven with the language's own*

### 1.0.2 — the guide
- [x] getting started: a working program in under thirty lines
      — *`examples/first.npk`, twenty-nine lines*
- [x] **the model, first and at length**: the three scales, why `Instant` and
      `Timestamp` do not convert, and why `Period` and `Duration` are different
      types. A reader who understands only this will use the library correctly
      — *`docs/model.md`*
- [x] every format, with examples generated **by the golden suite**, so the
      documentation cannot show output the library does not produce
      — *`examples/` is a golden entry (TM-319), `docs/formats.md`*
- [x] the calendar-arithmetic rules with `SPAN_MODEL.md` §3's worked examples,
      including the non-associativity — a user who meets it in production
      should find it documented, not discover it
      — *`docs/dates.md`, `docs/zones.md`*
- [x] the tzdb version policy (`COMPAT.md` §3) and how to read
      `ntime_tzdb_version()`
      — *`docs/versions.md`*
- [x] a page on what `ntime` deliberately does not do, and why: no leap
      seconds, no non-Gregorian calendars, no locale, no format strings, no
      system tzdb at 1.0
      — *`docs/not-here.md`*

### 1.0.3 — examples
*(Dated at cycle 0.3.3, the early ecosystem audit's E2-6: the two consumers
are `nitpick-posix`'s programs, TM-103, and not this repository's examples;
"the two consumers" below, and this subcycle's row, are its planner's to
restate.)*
- [x] one per format, minimal
      — *eighteen, and four that read the machine*
- [ ] the two consumers from 0.7.4, tidied *(`nitpick-posix`'s, TM-103; written at 0.7.4 and handed on)*
- [x] an example of the DST-edge resolution modes, because it is the API most
      likely to be used wrongly
      — *`examples/clock_changes.npk`, `examples/tomorrow.npk`*
- [x] every example built **and run** by the harness, so a broken example is a
      red run
      — *the `examples` and `live` entries*

### 1.0.4 — versioning
- [ ] TM-013 written into `docs/` and the release notes *(`docs/versions.md`; the notes are written with the release)*
- [x] **adding an error identity is a major version** stated prominently — the
      one thing about this ecosystem a consumer most needs to know
      — *`docs/versions.md`'s table, and `docs/failsafe.md`*
- [x] **a tzdb bump is a minor version** stated beside it
      — *`docs/versions.md`*
- [x] the current error identity count (three) published, so a consumer can see
      the budget rather than infer it
      — *`docs/failsafe.md`*

### 1.0.5 — the close
- [ ] anything not needed removed **now** — removing a public name after 1.0 is a major version
      — *"For the last gate", 1, has the names*

### From cycle 0.8
- [x] a plant for each part of the harness that none commissions, which `TESTING.md` V-14c lists: the symbol
      scan, the two builds compared, the exact LLVM version, a test's environment, `stress:`'s repeats,
      `expect-error-at`, a golden's two legs, an entry that selects no file, a sweep with no count
      — *part G (TM-323)*

## Gate

A person who has not seen the code can build a working program from `docs/`
alone, and every example is green in the harness. *(Met on 2027-01-01: a reader given the pages and not the
code built six programs from them, and what stopped them on the way is on the pages now.)*

## After

The post-1.0 map in `ROADMAP.md`: the system tzdb reader (1.1, a major version
for its fourth error identity), `aarch64` (1.2), intervals and possibly
recurrence (1.3), the verified build (1.4), and the `nparse` dependency once
O-N1 closes (1.5).

## For the last gate

Choices made on the way that a reviewer may want to confirm or change, kept as cycle 0.8's are.

1. **Names to take away before 1.0, since after it each is a major version.** `Month` and `ValueFault` are taken and
   answered by no function; `NTIME_DIGITS_MAX` and `NTIME_PATH_MAX` are of use inside the library alone. `Vec` and
   `Bytes` are public, and every program that writes a date needs the second. All are kept as they are until
   somebody decides.
2. **The version number is still `0.0.0`.** TM-013 keeps it below 1.0 until the compiler has its own 1.0 and a program that is not ours
   uses the library. The pages say what 1.0 will promise.
3. **`docs/versions.md` promises what TM-013 and K-4 did, and adds to them**: a new choice in an enum a program has to go
   through is a major version; and four things are not promised: a name that `src/lib.npk` does not list, which of two
   mistakes is found first, the words of `parse_error_text`, and speed and memory.
4. **A day begins at the first of two midnights** (TM-324), where cycle 0.7 took the one nearest the reading.
5. **The test seam is not exported** (`HostReadings`, `MachineHost`), since no consumer has asked.
6. **Two programs for a person to run are `nitpick-posix`'s** and not in `examples/`.
7. **The code of 1.0.0 to 1.0.4 is one commit**, as the cycles' before it.
