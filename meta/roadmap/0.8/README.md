# Cycle 0.8 — Hardening

**The fuzz sweep, the stress sweep, the verification reconciliation, and the
audit.** Everything the plan deferred to "before release", collected.

## Decisions in

TM-030 (no recursion), and `specs/VERIFICATION.md` in full.

**Open questions to settle:** O-X4 — whether the formatters need a scratch
buffer, decided here against the benchmark rather than in advance. *(Settled: none, TM-315.)*

*(2027-01-01: 0.8.0 to 0.8.4 are done, on `team/time-0.8.0`, and their record is
[`0.8.0.md`](0.8.0.md): TM-314 … TM-318. 0.8.5, the close, is not started.)*

## Subcycles

| # | Topic | Ends with |
|---|---|---|
| 0.8.0 | **The fuzz sweep** — every parser, to exhaustion | a hundred million inputs clean |
| 0.8.1 | **The stress sweep** — `// stress: 40` on everything that reads a clock *(on every test of a `src/host/` function, as `TESTING.md` V-11 reads since cycle 0.3.3, TM-262)* | forty runs, the same answer |
| 0.8.2 | **Benchmarks** — the six, with committed baselines and the regression gate | numbers, and O-X4 decided |
| 0.8.3 | **The verification reconciliation** — the obligation list against the code | an obligation list that is true |
| 0.8.4 | **The audit** — every specification rule against its implementation | a findings list, and the specs corrected |
| 0.8.5 | **Close** | `done/0.8/`, `1.0.0.md` written |

## Checklist

### 0.8.0 — fuzz
- [x] `tools/fuzz_parse.py` over every named parser and `parse_with` with generated layouts
- [x] random bytes, and structured mutations of the 0.4 corpus: truncations, byte flips, digit runs, extreme offsets, embedded NULs, non-ASCII
- [x] the four invariants (V-9): never traps; always terminates; `consumed` never exceeds the input length; **anything that parses round-trips**
- [x] a hundred million inputs clean — *and 24 million of them read the same by a second reader, in Python*
- [x] every input that found something committed permanently under `tests/fixtures/fuzz/` — *none found anything*
- [x] the ISO 8601 duration parser fuzzed too — it has the most structure and therefore the most states

### 0.8.1 — stress
- [x] `// stress: 40` on every test in `src/host/`'s suite — *they had it, and `check_host_isolation` holds it now*
- [x] a red under stress is a **stop sign, never a retry** — the compiler's R5, and its reason is that every timing-shaped defect it found looked like flakiness first

### 0.8.2 — benchmarks
- [x] `harness/bench.py` writing to `meta/bench/<date>.txt`
- [x] the six: civil ↔ timestamp; zone lookup at a transition; zone lookup far from one; RFC 3339 format; RFC 3339 parse; `Period` addition across a DST boundary
- [x] each reports wall time **and** allocation count — the second is machine-independent and is the number that matters for a formatter
- [x] the committed baseline and the 20% regression gate on the same machine (V-12)
- [x] **O-X4 decided against the measurement**: if the `string`-returning formatters' allocation is material, the answer is documentation pointing at the `Bytes` form, not hidden state

### 0.8.3 — the verification reconciliation
*(From cycle 0.3's close — `meta/roadmap/done/0.3/0.3.0.md` §7:
`src/host/host.npk`'s `timespec_ns` gains its range as a contract comment
(`VERIFICATION.md` P-3), in the syntax a live clause takes (TM-244).)*
- [x] `specs/VERIFICATION.md`'s obligation list read against the code, entry by entry
- [x] every obligation the code generates that the list does not name, added — *most of the containers' and the calendar's numbers*
- [x] every obligation the list names that the code does not generate, removed or scheduled
- [x] ~~the contracts written as comments (P-1) checked to be syntactically what they will be, by pasting one into a scratch file and confirming the compiler's rung refuses it **by name** rather than parsing it as something else~~ **restated at cycle 0.1.3c (TM-197)**: every construct is live since compiler `c3bdae2` and none refuses, so each comment-form obligation (`specs/VERIFICATION.md` P-1b) is checked by UNCOMMENTING it in a scratch copy and building — it must compile, and the one arm it adds must be the one P-1b's decision names — *48 of 52 compile, and the four that call a function that is not `pure` are P-1b's known four; the arm was measured once of each kind, and `OBLIGATIONS.md` has what it is*
- [x] the property tests standing in for each, present and green
- [x] the whole list handed forward as `meta/OBLIGATIONS.md`, ready for the compiler's verified build (P-11)

### 0.8.4 — the audit
- [x] every specification document read against the code that implements it
- [x] every numbered rule either implemented, refused with a reason, or struck by a decision
- [x] the tree checks' coverage reviewed: **is there a document nothing diffs against?** — *`TESTING.md` §2 says which, and how; what nothing commissions yet is on cycle 1.0's list*
- [x] `check_specs_current`'s backlog drained
- [x] **the `#wild_slice` length check** *(built: in `check_raw_index`, TM-317)* (TM-201, TM-207): every slice a READ
      accessor lays over a bare pointer is laid over the live `count`, never
      `cap` — the compiler checks only `0 <= len <= 2^47` (its D-315) — built,
      with a planted read laid over `cap` red and `SAFETY.md` S-17c's three
      appending sites silent; **unless its second subject — the first accessor
      over a bare pointer outside `src/core/vec.npk` and `bytes.npk` — arrived
      first and brought the check with it**, in which case this item names that
      subcycle *(it did not; and `bytes.npk` lays no slice since cycle 0.4.0b, so one site appends, `vec_push`)*. Until built, `vec_at_past_end`, `vec_set_past_end` and the
      `Bytes` tests guard the length by behaviour (TM-201's measurement)
- [x] the `failsafe` arm table (`COMPAT.md` §6) regenerated and checked against real programs

## Gate

Every tree check green, the obligation list true, and a hundred million fuzz
inputs clean.

## Watch for

- **The audit is the cycle's most valuable part and the easiest to shorten.**
  The compiler's cycle 0.6 found every one of its holes this way and none of
  them by a test.
- **A specification rule with no implementation and no refusal** is the failure
  this cycle exists to find — the dormant-rule pattern, which the compiler
  found three times.
- **The fuzzer's round-trip invariant is the strong one.** A crash-only fuzzer
  finds traps; "anything that parses must round-trip" finds *wrong answers*,
  which is the defect class that survives to a release.

## For the last gate

Choices made on the way that a reviewer may want to confirm or change, kept as cycle 0.4's are.

1. **`zoned_add`'s one rare wrong answer is put right** (TM-316), and so it answers a span whose steps cancel
   otherwise than at cycles 0.7 and 0.7.4, neither of which is merged.
2. **The sweeps' threshold is 180 seconds** and the stage stays whole (TM-317).
3. **`host`'s `timespec_ns` has no contract comment yet.** Cycle 0.3's close handed it to this one, and
   `src/host/host.npk` is not changed without its own ruling. It is a comment of one line.
4. **Four `requires` are written that will never be made live** (`vec_at`, `vec_set`, `vec_pop`, and `days_in_month`): P-1b
   says why, and `OBLIGATIONS.md` marks them. Those of `vec.npk` could be reworded; the file is not changed without a ruling.
5. **The times are this machine's** (`meta/bench/2027-01-01.txt`). The machine the library is released from wants a
   baseline of its own.
6. **O-X8 and O-X13 are open**, and are what is left that an outside program felt. Both only add names.
7. **No type has `Hash`**, which no rule asks for, and a program cannot add it to a type that is not its own. So a
   date is no key of a hash table until the library says so, which it can at any MINOR version.
8. **The code of the steps 0.8.0 to 0.8.4 is one commit**, as 0.5's, 0.6's and 0.7's is, with the specifications, the
   README and the record a commit each after it.
