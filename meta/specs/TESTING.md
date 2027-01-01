# Testing

The instruments. The compiler project's recurring finding is that **the checks
that diff two lists found the holes and the tests did not**, and that a suite
which only ever agrees with what it is handed reports green while checking
nothing. This document is `ntime`'s answer to both.

`ntime` is unusually lucky: it is almost entirely pure arithmetic over a small
domain, so several of its properties can be checked **exhaustively** rather
than sampled. Where that is possible it is the gate, and §3 says where.

---

## 1. The stages

[`BUILD.md`](BUILD.md) §3 lists them; this is what each is *for*.

| Stage | Answers |
|---|---|
| `parse` | every source in the tree is readable by the real parser — the grammar is never quietly made partial. **A whole-tree stage, not a `[[test]]` entry**, and it asks `$NPKC` rather than the compiler's `tools/parse_check`: TM-123 has the measurement and the reason. Its value here is the **44 files of 255 that no other stage roots** <!-- [[sweep: npk_total=255]] --> *(since cycle 1.0, whose twenty-two examples and `every_name` the suite roots: 255 - 12 - 187 - 3 - 1 - 1 - 4 - 1 - 2 = 44; 44 of 232 at cycle 0.8, whose sweep and unit the suite roots, and the modules the two read with them, and whose two programs of `tests/fixtures/` no stage runs: 232 - 12 - 164 - 3 - 1 - 1 - 4 - 1 - 2 = 44; 42 of 226 at cycle 0.7.4, which added three units, a sweep and a golden, each rooted by the suite; 42 of 221 at cycle 0.7, which added three units, five sweeps and three probes, each rooted by the suite; 42 of 210 at cycle 0.6, which added three units, three sweeps, two probes and the corpus one of them reads, and whose lookup brings `rows.npk` and `tzdb.npk` into the library build: 210 - 12 - 146 - 3 - 1 - 1 - 4 - 1 = 42; 42 of 201 at cycle 0.5, which added one unit, two files it reads, `rows.npk` and `tzdb.npk`, and `version.npk`, which the library build reaches now with `zone.npk`, until then a file nothing else rooted: 201 - 10 - 138 - 3 - 1 - 1 - 4 - 2 = 42; 43 of 197 since cycles 0.4.3 and 0.4.4, which added two sweeps and two units, each rooted by the suite, and four data modules, each reached from one: 197 - 8 - 137 - 3 - 1 - 1 - 4 = 43; 43 of 189 at cycle 0.4.2, which added three goldens, two units and a probe, each rooted by the suite: 189 - 8 - 133 - 3 - 1 - 1 = 43; 43 of 183 at cycle 0.4.1, which added two goldens and two units; 43 of 179 at cycle 0.4.0, which added three units and five probes, each rooted by the suite, and whose library build reaches `src/fmt/fmt.npk`: 179 - 8 - 123 - 3 - 1 - 1 = 43; 44 of 171 until then: the 171 since cycle 0.4.0b's step 4b wrote `case1b` and `case5b`, 169 until then; the 44 is step 6b's, 2026-12-17, from step 7's parse stage by `harness/run.py`'s own formula: 171 - 7 - 115 - 3 - 1 - 1 = 44; 40 of 169 was the figure before it was re-counted, and 40 of 166 until cycle 0.4.0b's step 4 added `probe03b` and two crossed defect rows; 40 of 165 until cycle 0.4.0b added a unit, rooted by the suite; 40 of 163 until cycle 0.4.0a added two probes, each rooted by the suite; 40 of 159 until cycle 0.3.3 added the double and its three tests, each rooted or reached by the suite; 40 of 152 until cycle 0.3.2's third step added seven units, of 151 until its second added a probe, and of 150 until its first added a unit; 41 of 149 until cycle 0.3.0, when the library build began to reach `src/host/host.npk`)* |
| `compile` | **the public API is importable, and the program that imports it RUNS** — `tests/conformance/`, held to `kind = "positive"`, judged on the run's exit code. It is not `accept`: see `BUILD.md` B-4b and TM-114 for why "accepted in silence" is the shape a program with no `failsafe` walks through |
| `accept` | *(the stage exists upstream; this library does not use it — TM-114)* |
| `check` | every documented refusal actually refuses, with exactly its code |
| `program` | the library does what it says, judged by exit code, at -O0 and under `opt -O2`. **Membership is per file, on its own header** (`BUILD.md` B-4c, TM-119): `expect-error:` makes it a refusal member, `expect-exit:` a run member, and neither is a failure rather than a skip |
| `golden` | formatted output is exactly the bytes it is supposed to be; and what `docs/` says a program prints is what it prints (`examples/`, TM-319) |
| `sweep` | the exhaustive properties, run in full |

---

## 2. What the harness checks about the tree

Not tests. Checks that diff the library against the documents describing it,
run on every full invocation, in the compiler's tradition where every one of
them found something on its first run.

**Which documents are held, and how** *(cycle 0.8.4, TM-317; the audit's own question, "is there a
document nothing diffs against?")*. `SAFETY.md` §2 and S-4, `SPAN_MODEL.md` §5, `HOST.md` H-1, and
this section are read by a check and compared with the code. Every document's rules are resolved
where anything cites them, but `VERIFICATION.md`'s, whose `P-` the plans number their own items with;
and its numbers where they carry a tag. Nothing compares `GLOSSARY.md`'s words with the code. And a document that
[`README.md`](README.md) lists and the tree does not hold fails the run, which until then silenced
every citation of its rules.

| Check | Diffs |
|---|---|
| `check_purity` | `src/` outside `src/host/` against a ban list — since cycle 0.3.1 (TM-252) every bare-name builtin and every synchronous public prelude function at the pin that reaches past the program's own memory: the kernel, the clock and the machine (`sys`, `mono_now`, `environ`, `hardware_concurrency`); descriptors and files (`open`, `close`, `read`, `write`, `read_file`, `write_file`, `read_stdin`, `path_exists`, `own_fd`, `release_fd`); the executor and what threads share (`io_watch`, `io_unwatch`, `suspend_io`, `suspend_until`, `channel`, `mutex`, `rwlock`, `condvar`, `barrier`); processes and executable memory (`clone_exec`, `driver_retire`, `wildx_alloc`, `wildx_seal`, `wildx_call`, `wildx_free`); state no argument names (`wild_live_count`, `wild_release_all`, `chain_depth`, `chain_site`); arenas (`arena_make`, `shared_arena_make`); and the prelude's (`std_in`, `std_out`, `std_err`, `byte_reader_open`, `byte_writer_create`, `sleep`, `io_ready`, `io_ready2`) — each matched as a CALL: the name, with no identifier character on its left, the lexer's whitespace, a newline included, and `(` (V-1l; until cycle 0.1.5 the spelling `name(`, which `mono_now ()` passed). *(Corrected 2026-10-08 by cycle 0.3.1's verification, where the row said "every bare-name builtin and public prelude function": the asynchronous prelude names that reach past the program's own memory and are not on the list — the functions `text_read_line`, `text_write_str`, `text_write_line` and `text_flush`, and the methods `ByteReader.seek` and `LineBufWriter.flush` — are callable only from an `async func` (`NITPICK-TYPE-043` anywhere else), and `check_call_edges` refuses a non-generic `async func` in `src/` by its declared-function rule, while a generic one nobody instantiates is in no emission and read by no purity check — a full run is red by the arm bill instead, its `await` or `drop` spawn arming `DeadlineExceeded`, which no consumer of `src/` owes: `check_failsafe_arms`, and `NITPICK-REACH-002` in the units (until the verification of 0.3.1's fix this said it "passes every check", measured by the checks alone); TM-252's dated note.)* *(And since cycle 0.3.2 a generic one is `check_call_edges`' finding too: it holds every generic function `src/` declares to an instance in `tests/unit/generic_instances.npk`'s emission, and none can be written for an `async` one in a synchronous root — TM-254, `../OPEN_QUESTIONS.md` O-X12.)* *(Until cycle 0.3.1 the list was cycle 0.0.3's six — `sys`, `mono_now`, `environ`, `read_file`, `open`, `write` — which a function calling `hardware_concurrency()`, `read_stdin()`, `chain_depth()`, `arena_make()` or the prelude's `std_out()` passed, measured, and its pattern read `reopen(` as a call of `open`.)* **`SAFETY.md` S-10, and the most important check in the suite.** It is also the **only** one that answers the question: the build's undefined-symbol scan cannot FLAG a syscall, because `npk_sys6` is the runtime's own and is in its allowlist by construction (`BUILD.md` B-2c, TM-118, TM-153, `nitpick-regex`'s RX-120) *(One of two that answer it since cycle 0.3.1: `check_call_edges`, below, reads the calls in the library's emission, TM-250. The row said "the **only** one" until then.)* |
| `check_host_isolation` | no module outside `src/host/` and `src/lib.npk` names a `host_` symbol, or any name `src/host/` makes public — since cycle 0.3.1 (TM-253), read from `src/host/`'s own `pub` declarations, `HostClock`, `SystemZone` and `ZoneSource` today, so a name cycle 0.3.2 adds is held the day it is written *(the row named the prefix alone until then, and `HostClock`, public since cycle 0.3.0, passed it)*. **And `src/host/` is what `HOST.md` H-1 says it is** (since cycle 0.8.4, TM-317): its public functions are that block's, both ways; the calls it makes through `sys` are three, by their names and numbers, and of the other builtins that reach past the program's memory it calls five, `mono_now`, `environ`, `open`, `own_fd` and `read`; and a test that calls one of its functions carries `// stress: 40` or more (V-11) |
| `check_call_edges` (TM-250) | **no function of `src/` outside `src/host/` reaches, in `npkc`'s emission of the umbrella, a runtime symbol the reviewed allowlist does not hold, a function of `src/host/`, a call through a value or inline assembly** — `SAFETY.md` S-7 and `HOST.md` H-2 read from the CALLS the compiler emitted, before `opt`, where `check_purity` reads the source's spellings. From each function every symbol it names is followed, through the prelude, the drop glue and every global; the allowlist is the allocator at S-18's places, the string floor, the error route and LLVM's arithmetic, and it is an ALLOW-list — a symbol a re-pin adds is a finding until a row reviews it, and a row the emission no longer declares is a finding too (V-1c). Every non-generic function `src/` declares must be in the emission, and `src/host/`'s must reach past the allowlist — the reader's own control, on every run. **What it cannot read**: a generic function nobody instantiates in the umbrella — `src/core/vec.npk`'s nine — which `check_purity` reads as spelled. *(Read since cycle 0.3.2, TM-254: `tests/unit/generic_instances.npk` instantiates every generic function `src/` declares, `run.py`'s step 7 emits it beside the umbrella, and this check reads its instances as it reads the umbrella's functions — a generic no instance holds is a finding, and so is no instances' emission where `src/` declares one; `../OPEN_QUESTIONS.md` O-X12. Until then the sentence before this note stood alone.)* `run.py` drives it at step 7, over the library's emission. *(`../OPEN_QUESTIONS.md` O-X9, raised 2026-09-25 and answered at cycle 0.3.1, once `src/host/` named the kernel.)* |
| `check_wide_types` (TM-251) | **every integer type wider than `i64` in `npkc`'s emission of a function of `src/` stands in a function `SPAN_MODEL.md` §5 marks, and in no global of `src/`'s modules** — N-20 read from the TYPES the compiler emitted, before `opt`, beside `check_int128_sites`, which reads spellings: a call's result, wide with no width written, is a finding here (`../OPEN_QUESTIONS.md` O-X11). A generic's instance is held by its source name. **What it cannot read** is `check_call_edges`' limit *(none of `src/`'s since cycle 0.3.2: it reads `tests/unit/generic_instances.npk`'s emission too, where every generic function `src/` declares has an instance — TM-254)*; a mark that outlived its reason is `check_int128_sites`' to fail, and this one names it. `run.py` drives it at step 7. |
| `check_emitters_allocate_nothing` (TM-280) | **no function of `fmt` but a layout's three builders reaches the allocator or the string floor, in `npkc`'s emission of the umbrella, any other way than through `bytes_reserve`, where a `Bytes` grows** — `FORMAT_MODEL.md` F-11, read from the CALLS, before `opt`. From each function of `fmt` the emission defines, a method or an inline module's among them, every symbol it names is followed through the library's own functions, the prelude, the glue and every global; what hands back new memory is `check_call_edges`' own list, its allocation and string rows, less the release, the three `mem*` and the comparison. The builders, `layout_new`, `layout_push` and `layout_lit`, are excused by name, and one that allocates nothing is a finding. **Two controls on every run**: `bytes_reserve` itself reaches an allocator, and where there are functions to read one of them reaches it. **What it cannot read**: which `Bytes` grew, the sink or a layout's own pool; and an arena's allocation or a call through a value, each of which `check_call_edges` refuses. A function `src/fmt/` declares that the emission does not hold is a finding. `run.py` drives it at step 7. |
| `check_tables_regenerate` (TM-292) | every committed generated file against a fresh run of its generator, byte for byte, on every full run since cycle 0.5: the zone tables and the release's name, the civil cross-oracle's corpus (V-6, TM-183), the format round trip's two modules (V-5), since cycle 0.6 the zone cross-oracle's corpus (V-7), and since cycle 0.7.4 the README's program and what it prints, which are a `golden` of the suite (TM-312). A table without its generator, a generator without its tables, and a file of `src/` or `tests/fixtures/` that says it is generated and is not compared are each a finding. The zone tables' generator and the zone corpus's need `zic`. And `tools/tzdata/tzdata.zi`, which both read, has the SHA-256 that the README beside it gives (since cycle 0.8.4) |
| `check_table_invariants` (TM-292) | the zone tables, read from `src/zone/tzdb.npk`'s text by a reader of the check's own: every transition slice sorted and strictly increasing; every type index in range; the names sorted by their bytes, and laid end to end in their pool; every slice inside its table and every row used; two names that share a transition or a type sharing them all, as an alias and its zone do; an abbreviation that starts where one does, and ends; an offset inside ±18:00; a rule's dates real and its daylight time ahead; and the rule giving, at a zone's last transition, the type that transition names (`ZONE_MODEL.md` Z-7 to Z-12). **A wrong number that is in range passes it**: the check above is what sees that. And `src/zone/zone.npk` indexes `TRANSITIONS` in one place and `TYPES` in one, the pair that asks first whose row it is (S-17, since cycle 0.8.4) |
| `check_guide` (TM-319) | **the pages of `docs/` against the programs of `examples/` and the library.** Every block of code or output on a page names the file of `examples/` it is from, and stands there line for line, which the `golden` stage compiles and runs; a block of commands is marked `sh` and is held by nobody. Every link to a file leads to one; every example is on a page, and in `examples/README.md`. `docs/functions.md` has each name `src/lib.npk` exports once, as the library declares it (TM-320); `docs/formats.md` shows each `FmtPart`; and `tests/conformance/every_name.npk` uses each public name, so that one taken away does not compile (TM-322). **What it cannot read**: whether a sentence is true. Since cycle 1.0 |
| `check_error_budget` | the count and names of the `error:` declarations in `src/`, public AND private (*"public"* until 2026-09-27, though the check has counted both since TM-203 — TM-213), against `SAFETY.md` §2's table — each identity QUALIFIED BY ITS DECLARING MODULE, as `NITPICK-REACH-003` counts it, and held to the module S-4's table names for it (TM-203): a budgeted name declared in two modules, or outside its module, is a second arm in every consumer. *(Until cycle 0.1.5's second half the count was keyed by the bare name, and `cal.ETimeValue` beside `zone.ETimeValue` read as one identity — the cycle audit's C2.)* |
| `check_failsafe_arms` | the generated per-module arm list against programs that import each module and compile their `failsafe`; and the table of `docs/failsafe.md` against that list (since cycle 1.0, TM-321) |
| `check_layering` | `BUILD.md` §6's diagram, as `checks.LAYER` and `checks.HOST_MAY_IMPORT` state it, against `src/` — the diagram itself is not read — its **edges** (every `use`) and its **nodes** (every layer the diagram names holds at least one module). The node half is D1's repair: cycle 0.0.1's acceptance claimed `run.py` "asserts the count is at least 7" and no such assertion was in the tree, so *"a directory whose placeholder was deleted rather than replaced is invisible to the sweep"* was live for four subcycles inside a ticked box. *(And since cycle 0.3.3, TM-260, the double's imports: every `.npk` under `tests/double/` imports what `host` may, `host` itself, or another file of the double — the one directory of `tests/` the check reads, because the double stands in for `host`. Until then it read `src/` alone, and the double importing `fmt`, the umbrella or a unit passed it.)* |
| `check_no_owning_fields` | **no `fixed` table's element owns — itself, or through a field at any depth** (`SAFETY.md` S-19b). **It could not see a SINGLE-LINE struct until cycle 0.0.6 and both of this repository's structs are one** (TM-138), so neither type's real fields had ever been examined while the check reported `0 of 0`; the self-check now plants the same violation in both spellings. **And until cycle 0.1.3b it could not see an owning ELEMENT (`fixed string[2]`) or an owner two structs down, and it matched owners by substring**, so a field named `string_off` read as one — all three found by re-measuring the premise the check was written on, which was false (TM-177), and all three planted now |
| `check_int128_sites` (TM-230) | **`int128` — and every other integer wider than `int64`, fourteen types, since cycle 0.2.4a (TM-240) — in `src/` only inside a function `SPAN_MODEL.md` §5's table marks yes in its `int128` column**, and every marked function `src/` declares spells one — N-20, as TM-229 restates it; a marked function not written yet is named on every run, not failed. **A numeric literal of one of those widths — `3i256`, `7u128` — is read as the type's name is, since cycle 0.3.0 (TM-246)**: comments, strings and characters are blanked first, so the type in prose is nothing, and a numeric literal is read for its width suffix. Live since cycle 0.2.3a. *(It read "`int128` appears at exactly the three sites `SPAN_MODEL.md` §5 names, and nowhere else" — a count §5's table did not match, `OPEN_QUESTIONS.md` O-X6, so it could not be written until the question was answered. And until cycle 0.2.4a it read `int128` alone, so an `int256` or a `uint128` intermediate narrowed by a bare `=>!` passed it — the cycle audit's D1. And until cycle 0.3.0 it read "Comments and literals are blanked first, so the type in prose is nothing", and so the check did: a literal's width was never read, and `(3i256 * 5i256) =>! int64` — a computation of literals alone, which widens with no type named — passed it, found by cycle 0.2.4a's verifier and deferred by cycle 0.2's close.)* *(And what it reads is SPELLINGS, as it always has: a wide value no width is spelled for — a call's result — is not seen. `../OPEN_QUESTIONS.md` O-X11, raised by cycle 0.3.0's verification, 2026-10-08; V-1's note below.)* *(Read beside it since cycle 0.3.1: `check_wide_types` reads the emission's types, so such a value is a finding there — TM-251.)* |
| `check_constants_named` | **no bound outside `src/core/limits.npk` — declared there, and spelled nowhere else in `src/` by its value** (TM-238): the value of every bound that file declares, its initializer evaluated, is held to it, but a value in `nitpick-regex`'s `_SMALL` set (its RX-062), which review reads and the headline names — today `NTIME_PARSE_MAX`'s 128, which the check holds to the two narrowings a layout's text pool rests on: at most 255, a literal's length being one `uint8`, and N × (N + 1) at most 65 535, its offset being a `uint16` (cycle 0.4.0); and **no magic 86400, 146097, 719468 or 1000000000 outside its owner's place** — `core`'s is `src/core/limits.npk` alone and `cal`'s is `src/cal/` (TM-238), `core` the owner of 86400 since cycle 0.2.2 (TM-223) and of 1000000000 since 0.2.3a (TM-232), "the algorithm module" for all four until 0.2.2. **A literal is read as the compiler's lexer reads it, and held to the map by its VALUE** (TM-231): every base suffix, `_` wherever it stands, every width, a character literal's code point, a bound after `..` — and a float, or a token the lexer refuses, is reported by its text, never passed. *(Since compiler `2e1cb4a` the lexer refuses a digit run that ends in `_` — `86400_i64` — which this reader reads by its value, a spelling only a refused file holds: cycle 0.4.0a, TM-265.)* *(Until cycle 0.2.3a it read four or more decimal digits as text, and sixteen spellings of the four numbers passed it, measured. And until cycle 0.2.4a it read a bound as a declaration alone, so `253402300799i64` in place of `NTIME_SECS_MAX` passed it, and held a copy to the module `core`, so `86400i64` in `src/core/bytes.npk` passed it — the cycle audit's C8 and C3.)* |
| `check_literal_divisors` (TM-163) | **every `/`, `%`, `/=` and `%=` in `src/cal/` against `CALENDAR.md` C-11**: the divisor must be a positive decimal integer literal with its width suffix, standing alone — nothing after it that binds tighter than `/`, since `256i64 =>! uint8` is 0 — so D-007's divide-by-zero and `MIN / −1` traps are unreachable by construction. It reads code with comments AND strings blanked, because every `use` path in `cal.npk` holds a `/`; `+%`, `-%` and `*%` are the wrapping operators and not divisions. It is C-11's list of divisors, which a list in the rule's text could not be: the one C-11 carried was short by eight the day `civil_from_days` arrived. *(Until cycle 0.1.5 this row said its docstring's limits — block comments, character literals, raw strings and templates "not modelled", `src/cal/` having none — and the docstring called the gap the safe direction. Measured at 0.1.5's planning, a `'"'`, a template's `//` and a lone CR in a `//` comment each HID a division, and a `//` inside a `/* */` hid a clock call and a declaration from the checks beside this one; since then it reads through V-1k's reader, and each shape is planted.)* |
| `check_no_format_string` | no function anywhere takes a pattern `string` and interprets it — `FORMAT_MODEL.md` F-5's rule, made checkable by reading what a function DOES with a text it is given (TM-271). Every use of a text parameter of a function in `src/` outside `src/host/` — a `string`, a `cstring`, a byte slice, `fixed` or not, a pointer to one or an optional of one — is an argument of a copy, `bytes_extend_str(<sink>, p)`, `bytes_extend(<sink>, p)` or `bytes_extend(<sink>, string_bytes(p))`, or its length, `string_bytes(p).len` or `p.len`; anything else is a finding, but for a zone's name held to the table's in `name_against` (cycle 0.6, TM-297) and a parser's text. `bytes_extend`, the copier, is excused by name and why is re-derived on every run. It does not see a copy that is then read back, a text inside a `Bytes` or a struct parameter, a `char8` slice, or a pattern held in a table and not a parameter: those are review's. **A parser's text is read, by a parser** (TM-286, cycle 0.4.2): in `src/fmt/fmt.npk`, a text that is `fixed uint8[]` and called `src`, in a function that takes no `Bytes`, answers one of ten named types, none of them a layout, and builds no layout and fills no buffer. A function that misses one of those is judged as any other. *(Until cycle 0.4.0 this row said "**Pending until cycle 0.4**: nothing enforces F-5 before then, and V-1a's table says why".)* |
| `check_no_view_returns` (TM-228) | **no function in `src/` returns a view** (`SAFETY.md` S-22): a slice — `uint8[]` or any other `T[]` — a `cstring`, or a type that holds one: a struct's field at any depth, a fixed array's element, a type argument (`Vec<uint8[]>`), an optional's value (`uint8[]?`, since cycle 0.2.4a — TM-239; it passed until then, the cycle audit's C4), but no type parameter and no pointer. **But S-22's one named exemption, `bytes_view`, whose reason is re-derived on every run** (TM-137): it is declared in `src/core/bytes.npk`, returns a view, takes a pointer to `Bytes`, which that file declares, and S-22's own text names it — any part false fails the run. Live since cycle 0.2.3a, before cycle 0.4's parsers, the first code that could want another view back (TM-204) |
| `check_raw_index` | **no index through a bare pointer in `src/`, by FIELD or by BINDING.** `Vec<T>.items` is a bare pointer, and `vec.npk` the one file that may index it *(`Bytes`' buffer body was reached as one until cycle 0.4.0b, TM-266)*; the language does not bounds-check one (TM-108, `SAFETY.md` S-17b), so the accessor pair is the only bound there is. It was two literal substrings until cycle 0.0.6 and was **evadable in one line** — bind the pointer to a local and index the local, which was built at `aaffb87`, ran, and read four elements past the live prefix while the check reported `0 sites` (TM-144). Every `wild T->:name` in a file is now watched. **The limit is stated: it is lexical and per-file**, so a bare pointer passed to another function and indexed there is still not covered; cycle 0.5 gets the widening *(it had no need of it: the zone tables are `fixed` arrays, which carry their bound)*. **And since cycle 0.8.4 the length of the slice laid over one**: `x.count`, and `x.cap` in `vec_push` alone (TM-317) |
| `check_expect_headers` | **the tree partitioned three ways, with the denominator printed** (TM-115): every `.npk` is under `src/` (judged by "it compiles"), or under `tests/` with an `expect-` marker of its own or a NAMED exemption, or it is unowned — and unowned is a failure. The exemption list is diffed in both directions, so an exemption naming a file that is gone fails too. **It says a marker is WELL-FORMED and nothing about whether it is TRUE**; that is `check_exemptions_live`'s and `run_defect_corpus`'s job, and the gap between the two readings was TM-141 |
| `check_exemptions_live` (TM-137) | **every exemption's recorded VERDICT, re-derived from the file on every run.** An exemption's reason is a claim about what the compiler does, and the compiler moves. The superseded mechanism checked only that the named file still existed: O-N17 landed, two files went from stopping at `llc` to running clean, the suite stayed green and nothing said a word |
| `run_defect_corpus` (TM-141) | **every `expect-` marker under `tests/probe/defect/`, asserted.** The `probe` entry is non-recursive by design, so the suite selected 0 of these 24 files and 21 committed expectations — the whole regression corpus for four discharged compiler defects — were evaluated by nothing. The inversion was sharp: the 3 files EXEMPT from having an expectation had their verdict re-derived every run, and the 21 that HAD one did not |
| `check_denominators` (TM-142) | **every number TAGGED `[[sweep: name=N]]` against what the tree measures.** The tree went from 50 `.npk` to 78 and eleven sites in six live files still carried the 0.0.3 figures. The harness PRINTS every denominator on every run (V-1b) and no document was diffed against the print. **The mechanism is narrower than "every number": it checks the tagged ones**, and an untagged number is not covered — which is why the marker is ugly enough to notice in review. **And since cycle 0.1.2 it measures what each `sweep` member DECLARES**, as `domain_<stem>`, so a specification's statement of a domain and the test's are one list (TM-161, TM-168). **And since cycle 0.1.5's second half it measures every public module's arm bill as `arms_<module>`** — `arms.compute_bill`'s, which `check_failsafe_arms` holds to `NITPICK-REACH-003` on every run — so the totals `SAFETY.md` S-4 and the summary pages WRITE are held to the bill as well as the bill to the compiler (TM-205; the cycle audit's C6) |
| `check_check_registry` (TM-227) | **the family's four statements as one list** (V-14e): this table, `checks.LIVE`, `checks.PENDING` and the checks `run.py` drives outside step 5 — each read from the tree as text, the harness's files through Python's own parser and never imported, so the self-check plants a drift in any one — and V-1a's pending table against `checks.PENDING`, name and cycle. A row nothing runs, a check that runs with no row, a check stated twice and a pending check the two lists disagree about each fail the run. Built FIRST at cycle 0.2.3a, before that subcycle's two new checks moved the family (TM-201); and V-1a's three numbers are tagged since, so `check_denominators` holds the rule's arithmetic to what this check reads |
| `check_specs_current` | **reports** spec citations that no longer resolve — a renumbering is not a reason to stop a build — and **FAILS on a stale exemption** (TM-145) and, since cycle 0.8.4, on a document that the index lists and the tree does not hold (TM-317). Those are different animals: a stale exemption is V-1c's both-directions rule, a failure everywhere else in this harness, and the one thing here a green run would otherwise hide. It matters at a cycle close, when archiving `meta/roadmap/<cycle>/` moves the paths two of its keys name. **There is no whole-file entry in its table, as a rule**: `checks.py` marks one excused as long as the file EXISTS, so its reason is never re-derived — TM-137's shape inside the mechanism written to prevent it. **It reads every kind of file one character per byte (TM-199), so its citation pattern's ends are ASCII look-arounds** rather than `\b`, which found no boundary before an em dash or a curly apostrophe read that way (TM-206) |

**Rule V-1.** `check_purity` and `check_int128_sites` are the two that matter
most, because they guard the two claims this library makes that are easy to
break by accident and hard to notice: that it is reproducible, and that every
intermediate wider than `int64` is at a site where `SPAN_MODEL.md` §5 states
what happens at its edges.

*(Restated at cycle 0.2.4a, TM-240 — the cycle audit's D1. The second claim
read "that its arithmetic does not silently overflow", which no check of where
a type appears can guard. That claim rests on the language — a plain `+`, `-`
or `*` traps (D-210) — and on `SAFETY.md` S-15b's range check before every
`=>!`, which is review's and the edge tests', not a tree check's; and the
wrapping operators `+%`, `-%` and `*%` are in no file of `src/`, measured at
0.2.4a's planning, which no check holds either.)*

*(Cycle 0.3.0, TM-246: an intermediate wider than `int64` includes one that a
literal's width makes wide — `(3i256 * 5i256)` — which the check read by a
type's name alone until then, so a computation of literals alone narrowed a
constant in silence and passed it. A runtime value cannot widen without naming
its type: an `int64` beside an `int256` literal is `NITPICK-TYPE-007`.)*

*(Cycle 0.3.0's verification, 2026-10-08 — `../OPEN_QUESTIONS.md` O-X11: what
the check guards is that every wide type or literal SPELLED in `src/` is at
such a site. A wide value no width is spelled for is not seen, and has not
been since the check went live: a call's result — `(raw wide()) * (raw
wide())`, narrowed by `=>! int64` in a function `SPAN_MODEL.md` §5 does not
mark, `wide` a marked `int256()` — multiplies in `int256` and passes it. The note above's "a
runtime value cannot widen without naming its type" is true of a widening, and
a call's result is wide already. No function in `src/` returns or takes a wide
type, or calls one that returns one, so nothing does this today; whether a
check that reads types rather than spellings is in scope, and when, is cycle
0.3.1's planner's.)*

*(Cycle 0.3.1, TM-250 and TM-251: each of the two claims has a second
reading since, from `npkc`'s emission of the umbrella. Beside `check_purity`,
`check_call_edges` reads every call a function outside `src/host/` makes;
beside `check_int128_sites`, `check_wide_types` reads every integer type wider
than `i64` in a function of the emission, spelled or not — O-X11 answered —
so the call's result above is a finding. A generic function nobody
instantiates in the umbrella is read by spelling alone, and `src/` holds none
with a wide type.)* *(Cycle 0.3.2, TM-254 — `../OPEN_QUESTIONS.md` O-X12
answered: no generic function of `src/` is read by spelling alone since. Each
is instantiated in `tests/unit/generic_instances.npk`, whose emission both
second readings read beside the umbrella's.)*

**Rule V-1a (TM-126) — a check runs from the cycle it can be written, and its
pending siblings are PRINTED.** The table above has **23**
<!-- [[sweep: family_rows=24]] --> rows: **all 24 are live**
<!-- [[sweep: family_live=24]] --> as of cycle 1.0 and **none prints as `PEND`**
<!-- [[sweep: family_pending=0]] -->, and the two sum
to the rows. Several of the live ones run over a subject that is currently
empty — which is the right answer, and is what makes the check exist on the
day the first table type is written rather than be invented in the same week
as the thing it guards.

*(Re-read at step 7 of cycle 0.4.0b, 2026-12-17, `r7_new` at `84f79d41`: the three tagged numbers are the run's, unchanged by the adoption — `family_rows=22`, `family_live=19` and `family_pending=3`, with `[5/9]` printing 14 live and 3 pending beside the five checks `run.py` drives outside that step; `check_denominators` reads 103 tagged numbers over 403 files against 36 measured denominators, ok. No check was added or retired at this cycle.)*

*(**The arithmetic did not close until cycle 0.0.6**, and that is C2. This rule
read "nine of the fourteen above are live", against a fourteen-row table with
four pending: `9 + 4 = 13`. The row that fell out of the count was
`check_expect_headers`, which `run.py` runs as step 4 rather than as a tree
check — and it is the same row V-14c was false about. A rule's own arithmetic
is the cheapest place to notice that a family has a member nobody is counting.
The 13 live are `checks.LIVE`'s 9 — including `check_denominators` — plus
`check_failsafe_arms`, `check_expect_headers`, `check_exemptions_live` and
`run_defect_corpus`, the last three of which `run.py` drives outside step 5
because they need a toolchain or a manifest.)*

*(**And it was false again from cycle 0.1.0 to 0.1.0b, and nobody moved it.**
Cycle 0.1.0 added `check_civil_literal` (TM-148) as an eighteenth row and a
fourteenth live check, and this rule went on saying 17 and 13. **Cycle 0.1.0c
retired that check** (TM-158) — `NITPICK-TYPE-079` now refuses a `CivilDate{`
or `CivilTime{` literal in every module but `cal`, consumers included, which
is exactly the property the check held `src/` to — so its row is gone and the
arithmetic above is true again, re-derived rather than inherited: `checks.LIVE`
holds 9, `run.py`'s `[5/9]` line reads `10 live` (the 9 and
`check_failsafe_arms`), and the three driven outside step 5 make 13. The row
read, in part: *"no `CivilDate{` or `CivilTime{` struct literal in `src/`
outside `src/cal/cal.npk` … its clean control is the banned form in a
COMMENT"*.)*

*(**And at cycle 0.1.1 it moved by one, in the same commit as the row.** This
rule said 17 rows and 13 live until `check_literal_divisors` (TM-163) joined
§2's table as its eighteenth row and `checks.LIVE` as its tenth member.
Re-derived from the run: the `[5/9]` line reads `11 live` — `checks.LIVE`'s
10 and `check_failsafe_arms` — and the three `run.py` drives outside step 5
make 14.)*

*(**And at cycle 0.2.3a it moved by three, in the commit that built the check
that holds it.** `check_check_registry` (TM-227) and `check_no_view_returns`
(TM-228) joined §2's table as its nineteenth and twentieth rows and
`checks.LIVE`, and `check_int128_sites` went live (TM-230), its row out of
the pending table below: 18 rows, 14 live and 4 pending became 20, 17 and
3. **From then the three numbers are tagged**, and `check_denominators`
holds them to the family `check_check_registry` reads, so this arithmetic
is a checked statement and no longer V-14e's belt. Re-derived from the run:
the `[5/9]` line reads `14 live` — `checks.LIVE`'s 13 and
`check_failsafe_arms` — and the three `run.py` drives outside step 5 make
17. The sentence above read "**18** rows: **14 are live** as of cycle 0.1.1
and **4 print on every run as `PEND`**, and `14 + 4 = 18` closes".)*

*(**And at cycle 0.3.1 it moved by two**, `check_call_edges` and
`check_wide_types` (TM-250, TM-251), which `run.py` drives at step 7 over the
library's emission: 20 rows and 17 live became 22 and 19. Re-derived from the
run: the `[5/9]` line still reads `14 live` — `checks.LIVE`'s 13 and
`check_failsafe_arms` — and `run.py` drives the other five outside step 5. The
sentence above read "**20** rows: **17 are live** as of cycle 0.2.3a".)*

*(**And at cycle 0.4.0 one moved from the one count to the other**:
`check_no_format_string` went live (TM-271), its row out of the pending table
below, so 19 live and 3 pending became 20 and 2 over the same 22 rows. The
`[5/9]` line reads `15 live` — `checks.LIVE`'s 14 and `check_failsafe_arms` —
and `run.py` drives the other five. The sentence above read "**19 are live** as
of cycle 0.3.1 and **3 print on every run as `PEND`**".)*

*(**And at cycle 0.4.1 one was added**: `check_emitters_allocate_nothing`
(TM-280), which `run.py` drives at step 7 over the library's emission, so 22 rows
and 20 live became 23 and 21. The `[5/9]` line reads `15 live` still, and `run.py`
drives the other six.)*

*(**And at cycle 0.5 the last two went live**, `check_tables_regenerate` and
`check_table_invariants` (TM-292), both in `checks.LIVE`, so 21 and 2 became 23 and none.)*

One that is pending names **the cycle that turns it on and why it cannot run
today**, because a family whose gaps are invisible is a family nobody
completes. None is, since cycle 0.5, and the table stays for the next:

| Pending | Live from | Why not now |
|---|---|---|

**Rule V-1b (TM-115) — every sweep states its denominator, green or red.** A
sweep that matched nothing and a sweep that opened nothing print the same line,
so the count of files opened is part of the result and not part of the
debugging. This is not a style rule: it is how the three
`tests/probe/defect/missing_failsafe/` cases went two days with **no `expect-`
marker at all** — the sweep that would have caught them could not see them, and
its silence was indistinguishable from a pass. A check whose subject is empty
(`0` files under `tests/`) fails rather than passes.

**Rule V-1c (TM-115) — an exemption is NAMED, carries its reason, and is diffed
in both directions.** A pattern exemption silently excuses whatever is later
placed under it. A named one that outlives its file silently excuses the next
file with that name. Both directions are checked.

**Rule V-1d (TM-116) — a test with a precondition states it in its header and
exits a code no substantive assertion in that file uses.** `probe09b` needed
`TZ=Europe/Kyiv` and, run without it, exited **10** — its own "the returned
view is not the entry", which is the one question it exists to ask. An unmet
precondition that arrives as a verdict is worse than a failure, because it is
believed. `probe09` and `probe09b` now share **30** (the variable is absent)
and **39** (present and wrong).

**Rule V-1e (TM-120) — a precondition the runner can HONOUR, and an environment
it constructs.** V-1d gives an unmet precondition a name; it does not stop the
run being red. The `// env: NAME=VALUE` marker (`BUILD.md` B-5c) states the
precondition where the test is, and the harness builds each program's
environment from a **declared base plus that file's markers and nothing else**.
Inheriting would make every `environ()`-reading test's verdict a property of
whoever ran it. **The base is deliberately non-empty**: under an empty
environment `probe09_environ_split` exits 10, a substantive code, so an empty
base would recreate V-1d's defect at the runner instead of the file. *(Since
cycle 0.1.4b one marker adds a variable its file does not spell: `heap:` sets
`NPK_HEAP_STATS`, and no `env:` marker may — V-17.)*

**Rule V-1f (TM-121) — an expectation that does nothing is worse than none.**
The marker block is contiguous from line 1 and a marker-shaped line below it
**fails** rather than being ignored. The case that matters is not the prose
already in this tree; it is the `// stress: 40` somebody adds mid-file next
year, believing it took effect.

**Rule V-1g (TM-141) — EVERY EXPECTATION IN THE TREE IS EVALUATED, and "in a
bucket" is not "evaluated".** V-1f is about a marker in the wrong place; this
is about a marker in the right place that nothing reads. `tests/probe/defect/`
holds 24 `.npk`: 3 are named in `EXPECT_EXEMPT` and have their verdict
re-derived every run, and the other **21 carried an `expect-exit:` or
`expect-error:` marker that no stage asserted** — the entire regression corpus
for O-N9, O-N10, O-N11 and TM-137. `check_expect_headers` checked the markers
were well-formed; the `probe` entry is non-recursive and selected none of them;
`run_parse` compares only the diagnostic's phase family. §1's description of the
coverage — *"under `tests/` with an `expect-` marker of its own or a NAMED
exemption"* — read as coverage and was, for those 21, membership in a bucket
nobody evaluated. **The arithmetic is printed on every run and asserted:
24 = 3 exempt + 21 asserted** — and **24 = 0 exempt + 24 asserted** at compiler
`c3bdae2`, since cycle 0.1.0b, when O-N18 and O-N19 landed and the three
exempt files took `expect-` markers of their own (TM-154) — and **28 = 3
exempt + 25 asserted** since cycle 0.1.3b, whose `fixed_move_out/` (O-N20)
brought three reproductions exempt at their recorded verdicts and one asserted
control (TM-177) — and **36 = 1 exempt + 35 asserted** at compiler
`c970483`, since cycle 0.1.4c, when O-N20's three took `expect-error:`
markers of their own (TM-189) and O-N23's reproduction joined as
`fixed_import_scope/`, seven asserted cases and one exempt declaring module
(TM-192) — and **40 = 1 exempt + 39 asserted** <!-- [[sweep: defect_total=40]] --> since cycle 0.4.0b.

**Rule V-1i (TM-146) — "every `.npk` in the tree" means THIS repository, and
what the walk prunes is PRINTED.** A directory holding a `.git` entry is a
separate repository and is not this tree; so is `.nitpick`, which is where CI
checks the pinned compiler out, because `actions/checkout` cannot place a
`path:` outside the workspace. Until cycle 0.0.6 every whole-tree sweep here
walked it — hundreds of *"unowned .npk"*, a denominator wrong by hundreds, and
the `parse` stage putting the compiler's own source in front of `npkc` one file
at a time. **The pruned list is printed beside the denominator**, because
*"78 files, 1 nested repository pruned"* and *"78 files"* are different
statements and only the first can be checked. **Found by CI's first run and by
nothing on the workbench**, which is the argument for pushing at a cycle's close
rather than at convenience.

**Rule V-1h (TM-142) — a derived number in a document is TAGGED or it is
history.** Eleven sites in six live files carried denominators from cycle 0.0.3
after the tree had grown from 50 `.npk` to 78 — `run.py`'s own docstring,
`stages.py` twice, `BUILD.md`, this document, `nitpick.toml` three times and
`OPEN_QUESTIONS.md`. Every one was reachable from the runner's own printed
output and nothing compared them. A number that describes the tree as it is now
carries `[[sweep: name=N]]` and `check_denominators` diffs it against the sweep;
a number inside a roadmap execution record is **history and is correctly
frozen**, and is not tagged. The distinction is tense: present tense is a claim,
past tense is a record.

*(**Since cycle 0.1.2 (TM-168) the measured side includes what each `sweep`
member DECLARES**: `check_denominators` reads every `tests/unit/sweep/` member's
`// sweep-count:` as `domain_<stem>`, and every live statement of a domain is
tagged with it — `CALENDAR.md` §2 and C-16, this document's V-2, `TIME_MODEL.md`,
`src/cal/README.md`, `harness/stages.py`, `src/core/limits.npk` and
`nitpick.toml`, eleven tags when it landed. So a specification's statement of a
domain and the test's are one list, diffed on every run, where TM-161's were
two lists nobody diffed for three weeks. **Roadmap files are not tagged,
deliberately**: a cycle's folder is archived to `meta/roadmap/done/` at its
close, and a tag there would pin history to the present. The cycle README's
statements of the domains were diffed once, at execution, by
`meta/roadmap/done/0.1/0.1.2.md` §2's three-way recomputation.)*

---

**Rule V-1j (TM-152) — a test's expected exit is never an arm code it does not
assert.** This repository's `failsafe` arms exit 91 `HeapBadRequest`, 92
`HeapOom`, 93 `IntOverflow`, 94 `OutOfBounds`, 95 `Unreachable`, 96 `WildLeak`,
97 `DivByZero`, 98 `DivOverflow`, 99 for the `(*)` arm and 9 for the
fall-through after the `pick`, with 80–90 for a file's own identities; 91–96
are the same in every repository of the ecosystem, and so, by the
orchestrator's cross-stream choice at compiler `c3bdae2`, are 106
`StackExhausted`, 107 `MachineFault`, 108 `DecreasesViolated` and 109
`LimitViolated`. A test whose COMPUTED answer equals one of these cannot tell
its answer from that trap. The exception is a test that
asserts the trap itself: every file that expects 94 asserts `OutOfBounds`, and the two that expect 93,
a count of days past what a `Duration` holds each way, `IntOverflow`. The one
collision this tree had, `derive_payload_enum/case3_hash_and_clone` answering
107 when `MachineFault` took 107, was re-encoded at cycle 0.1.0b rather than the
code moved. Checked whenever codes are assigned, by
`git grep -hE '^// expect-exit: [0-9]+' -- tests | sort | uniq -c` — anchored at
the line's start, because the same words appear in header prose.

**Rule V-1k (TM-199) — the harness reads `.npk` source as the compiler's lexer
does, through ONE module.** `harness/lexical.py` is the only way the harness
opens a `.npk` file and the only reading of one as code: bytes, one character
each, `\n` the only line end and CR whitespace; `//` to the line's end; a
`/* */` unnested; a string closed by `"` and ended by a newline; raw, block and
character literals and a template's text by the lexer's rules; and a `use`
path as its literal's DECODED value. It is `nitpick-regex`'s reader, its code
ported statement for statement, so the two libraries' harnesses read source
one way. **Measured at cycle 0.1.5's planning, compiler `c970483`: before it,
eight shapes made this harness disagree with the compiler, and six passed a
violation silently** — a lone CR in a `//` comment, a `//` inside a `/* */`, a
`'"'`, a `//` in a template's text and an escaped `use` path each hid a
division, a clock call, a fourth `error:` or an import of `host` from the check
built to find it (`meta/roadmap/done/0.1/0.1.5.md` section 1.3). What it mirrors, and
the compiler commit it was read at, is its own header's; **the self-check's
part E asks both sides on every run** — the reader, one text of every form, and
the pinned compiler, one program of every form a run can observe — so a re-pin
that moves the lexer is a red run and not a stale mirror. The files the harness
reads that are NOT Nitpick source — the manifest, the specifications the checks
diff against, the emitted IR, the verdicts file — are read as text, each named
in `0.1.5.md` section 1.5.

*(Amended at cycle 0.1.5's second half — TM-202 and TM-206, from the cycle
audit's C1 and C11. Two sentences above said more than was true.)* **Part E's
second half asks the pinned compiler about the forms its program names, and
no others**: `selfcheck._FORMS_EXIT`'s — the seven the close's first half
wrote, and since its second half a block string, a raw string, an escaped
quote, the empty string, an interpolation and an escaped character, each
literal's VALUE asserted by its length, and a `\u{…}` beside the `\x` in its
path. Measured then, the program runs 0 at `c970483` and is refused at
`c3bdae2`, so the block string's close — the compiler's DEF-98, the one lexer
move between the kept pins, which the seven-form program passed at both — is a
red run now. A form the program does not hold is not asked, so **the adoption
that moves the pin re-reads the compiler's `src/frontend/lexer.npk` whatever
part E says** — and, since cycle 0.2.3a, `numeric.npk` and `num_width.npk`,
whose scan of a numeric literal `check_constants_named`'s reader mirrors and
part E's third half asks the compiler about (TM-231). **And the harness reads
files three ways, not two**: (1)
Nitpick source, through `lexical.py`, as above; (2) EVERY kind of file the two
whole-tree scanners walk — `check_specs_current` and `check_denominators`,
over `.md`, `.py`, `.toml`, `.txt` and `.npk` — through `lexical.read`, one
character per byte, so a line number is `git grep -n`'s, with patterns whose
ends are ASCII look-arounds and whose spaces are ASCII, because a `\b` or a
`\s` reads UTF-8 prose differently one character per byte (an em dash's first
byte is a latin-1 letter); and (3) the files the checks diff against, read as
text, as above.

**Rule V-1l (TM-200) — a check matches TOKENS, not lines.** Every pattern a tree
check matches runs over the file's WHOLE blanked text and allows the lexer's
whitespace — a newline included — between any two tokens it names, because the
compiler does: `mono_now ()` is a call, a `[` on the line after `v.items` is an
index, `error` then `:ETimeOops` on the next line is a declaration, and so is a
second `error:` after a `;` on one line — each measured at `c970483`, and each
passed by the pattern matched against one line that stood here until cycle
0.1.5. A finding still names the line its first token is on. The five checks
whose patterns this rule rewrote — `check_purity`, `check_raw_index`,
`check_error_budget`, `check_constants_named`, `check_no_owning_fields` — and
`run._verdict` are each planted with a spelling across a line end (V-14c).
*(Cycle 0.1.5's second half, the cycle audit's C12: `check_raw_index`'s field
pattern allowed none of that whitespace AFTER the dot — `v.`, a line end,
then `items[0i64]` was silent, where `b .` then `arr [2i64]` on the next line
compiles and reads the element at `c970483`. The `.` is a token of its own,
so it allows the whitespace on both sides now, and a plant spells it across a
line end. No exposure: outside their modules `items` and `body` are `hidden`,
`NITPICK-TYPE-080`.)*

**Rule V-1m (TM-255, TM-257) — what the runner cannot construct, a unit makes:
an `/etc` of its own, and an environment.** V-1e builds each program's environment; `/etc` is the
machine's, and `src/host/` reads it — `/etc/localtime`'s link and
`/etc/timezone` (`HOST.md` H-13) — so a test of what the system zone answers
on a machine with none of the three, a link no distribution ships, or a
`/etc/timezone` that is a directory needs a machine nobody has. A unit that
must set what `src/host/` reads enters a user and a mount namespace of its own
— `unshare` with `CLONE_NEWUSER | CLONE_NEWNS`, its uid and gid mapped to root
inside — mounts an empty `tmpfs` over `/etc`, and writes each case there
before it asks, by syscalls in its own text. The mount is the namespace's: the
machine's `/etc` is never touched. Nothing in the runner changes, and a
refusal is the precondition's, with codes no assertion uses (V-1d) — 20
`unshare`, 21 … 23 the maps, 24 the mount. `tests/probe/probe22_private_etc.npk`
measures the shape, and the kernel's longest link target, 4 095 bytes. **The
machine must allow it**: Ubuntu 24.04 lets an unprivileged process create the
namespace and denies it the capabilities inside unless
`kernel.apparmor_restrict_unprivileged_userns` is 0
(`../research/user-namespaces.md`), and CI lifts the restriction in a step of
its own before the harness, on a runner that lives for one job. **And an
environment** (TM-257): V-1e's are `NAME=VALUE` entries after
`NTIME_HARNESS=1`, each name once, so `TZ` as the first entry, two `TZ=`
entries, or an entry with no `=` comes from no marker. A unit that needs one
`execve`s itself — `/proc/self/exe`, an `argv` naming the image, an `envp` it
lays out — and asks in the image the kernel starts; a refused `execve` is the
precondition's, with a code no assertion uses.

## 3. The exhaustive gates

**Rule V-2 (TM-026) — where a property can be checked over its whole domain, it
is, and that is the gate.** Sampling is what you do when you cannot enumerate.

| Gate | Domain | Size | Cycle |
|---|---|---|---|
| civil ↔ day-number round trip, both directions | every day in `[−9999-01-01, +9999-12-31]` | 7 304 484 × 2 <!-- [[sweep: domain_every_day_number=7304484]] --> | 0.1 |
| `date_to_days` increases by exactly one per day | the same sweep | — | 0.1 |
| each day's weekday equals a count begun at −9999-01-01's Monday | the same sweep | — | 0.1 — asserted at 0.1.3 (TM-165, TM-167) |
| month lengths match the leap rule | every (year, month) in range | 239 988 <!-- [[sweep: domain_every_month_length=239988]] --> | 0.1 |
| ordinal date: `day_of_year` equals a count of the year's days, `ordinal_to_date` of the count is the date, and the day after each year's last is refused | every date in the range | 7 304 484 <!-- [[sweep: domain_every_ordinal_date=7304484]] --> | 0.1 — at 0.1.3 |
| ISO week date: the three fields equal a walk of ISO 8601's rule, `iso_week_to_date` of the walk's three is the date, and the week after each week-year's last is refused | every date in the range | 7 304 484 <!-- [[sweep: domain_every_iso_week_date=7304484]] --> | 0.1 — at 0.1.3 |
| `Timestamp` ↔ civil round trip, both directions | every second would be too many; every **day boundary** in the range from both sides — each date's first instant and its last — plus every second of 512 days a seeded generator chooses | 7 304 484 <!-- [[sweep: domain_every_day_boundary=7304484]] --> + 44 236 800 <!-- [[sweep: domain_every_sampled_second=44236800]] --> | 0.2 — at 0.2.2 (TM-224) |
| zone transition sweep | each name's every transition in the table, and its rule's every change from 2020 to 2100 that is past the last of those, with the second before it | 58 694 <!-- [[sweep: domain_every_zone_row=58694]] --> | 0.6 (TM-298) |
| zone round trip | every hour from 1970 to 2040 in eight zones, to its wall reading and back | 4 908 864 <!-- [[sweep: domain_every_zone_hour=4908864]] --> | 0.6 |
| years, months and days added to a date, against a calendar walked a month at a time | each day of eleven years, by −61 … 61 months, and as years where they are whole | 1 639 344 <!-- [[sweep: domain_every_month_step=1639344]] --> | 0.7 (TM-305) |
| what `date_until`, `timestamp_until` and `period_between` say: added to the first it is the second, one more unit passes it, and every part goes one way | each of 790 days with each day at most 800 from it, and 60 000 pairs from anywhere | 5 479 160 <!-- [[sweep: domain_every_distance=5479160]] --> | 0.7 |
| a span to its text and back | fifteen values of each part with every other's, and 200 000 from anywhere | 250 625 <!-- [[sweep: domain_every_span_reads_back=250625]] --> | 0.7 |
| a span added to a reading in a zone, landing round a change, by each choice | every change of the corpus that moves the clocks (V-7) | 2 258 635 <!-- [[sweep: domain_every_zone_step=2258635]] --> | 0.7 |
| a reading in a zone rounded, by each mode | eleven moments round every change of the corpus, to a minute, an hour and a day | 5 025 405 <!-- [[sweep: domain_every_zone_rounding=5025405]] --> | 0.7 |
| what `zoned_until` says: added to the first it is the second's moment, one more unit passes it, and every part goes one way | two readings near each change of the corpus or a month or a year from it, in days, months and years; one pair in four | 1 498 550 <!-- [[sweep: domain_every_zone_distance=1498550]] --> | 0.7 — at 0.7.4 (TM-308) |
| format/parse round trip | every value of a generated corpus by every named format and twelve layouts, where the format has a spelling for it; and 200 000 layouts a seeded generator puts together, one value each | 1 113 466 <!-- [[sweep: domain_every_format_reads_back=1113466]] --> + 200 000 <!-- [[sweep: domain_every_sampled_layout=200000]] --> | 0.4 — at 0.4.3 (TM-287) |

*(Amended at cycle 0.1.1, TM-161: the first row read 7 304 485 × 2 and the
fourth 239 976. The day count was one high, `CALENDAR.md` §2's first day having
been one day early; the month count was twelve low — 19 998 years × 12, when
`[−9999, +9999]` is 19 999 years, so 239 988. Both are the domain a `sweep`
member declares in `// sweep-count:`, where either would have been a red run
at cycle 0.1.2 rather than a quiet one.)*

*(Amended at cycle 0.1.2: the second row read "`date_to_days` strictly
increasing" — which a leap rule missing its 400-year day passes, measured
(TM-167, `CALENDAR.md` C-17) — and the third row's cycle cell read "0.1"; the
weekday cycle is asserted at 0.1.3, where `weekday()` is written (TM-165).)*

*(Amended at cycle 0.1.3. The third row read "weekday advances by one mod
seven" — the form TM-167 declined at 0.1.2, which passes a weekday missing its
`%` correction and one a day late everywhere (measured,
`meta/roadmap/done/0.1/0.1.3.md` §7) — and was left in that form when `CALENDAR.md`
C-17 was restated. The last row read "ISO week/ordinal round trip | the same
sweep | — | 0.1": a round trip that builds its input from the value under test
passes two functions that are wrong together, so each representation is now
checked against a walk of its own rule and has a member, and a declared domain,
of its own (TM-174, V-4b).)*

*(Amended at cycle 0.2.2, TM-224: the round trip's row read "every **day
boundary**, plus every second of 512 randomly chosen days | 7.3 M + 44 M". A
day's first instant alone cannot tell a truncating conversion from a flooring
one — they agree on whole days — so each boundary is taken from both sides; the
sizes are the two members' declared domains, tagged; and the days are chosen by
a generator whose seed the member commits, so every run visits the same ones.)*

**Rule V-3 — the civil sweep is the strongest statement this library makes.**
It is self-evident (a round trip is obviously the right property), it needs no
external corpus to trust, and it covers the negative years that no external
oracle reaches. It runs in seconds. Nothing else in the plan is as cheap for
as much certainty.

---

## 4. The round trips

**Rule V-4 — the general shape**: *if the library produces a representation,
write the reverse and check the fixed point.* `ntime` has five, and each has
a documented exception list rather than a mysterious skip:

1. **civil ↔ days** — no exceptions (V-2).
2. **`Timestamp` ↔ `CivilDateTime`** — no exceptions, by M-11's leap-second
   position: the mapping is a bijection by construction.
3. **format ↔ parse** — **exactly two exceptions**, both named in
   `FORMAT_MODEL.md` F-20: `:60` folds to `:59`, and `24:00:00` folds to the
   next day. They are exceptions for a text in the library's own spelling, and F-20
   says what becomes of another. The exception list is a committed file with two entries, and a
   test asserts the list has exactly two entries — so a third arriving is a
   red run and not a quiet edit. *(Since cycle 0.4.3: the value-first direction is two
   sweeps, `every_format_reads_back` and `every_sampled_layout`, and has no exception;
   the two belong to the text-first one, `tests/unit/format_folds.npk`, and the list is
   `tests/fixtures/fmt/fmt_exceptions.npk`.)*
4. **civil ↔ ordinal date** — no exceptions (`CALENDAR.md` C-15), since
   cycle 0.1.3.
5. **civil ↔ ISO week date** — no exceptions (`CALENDAR.md` C-14), since
   cycle 0.1.3. A week-year that differs from the calendar year at a boundary
   is the representation, not an exception to it.

*(Amended at cycle 0.1.3: this rule said three. The ordinal date and the ISO
week date are representations the library produces from cycle 0.1.3, each with
its reverse.)*

**Rule V-4b (TM-174) — the reverse is handed an INDEPENDENT value, not the
representation under test, wherever one exists.** A round trip that builds its
input from the value under test — `from(to(d)) == d` — shows only that two
functions agree with each other: it passes two that are wrong the same way,
and it passes a reverse that accepts too much, because a real value never asks
for one that does not exist. Measured at cycle 0.1.3: the ISO week round trip
written that way exits 0 with the full count with week 1 taken as the week
that holds 5 January, and with week 53 accepted in every year; the ordinal one
with day 366 accepted in every year (`meta/roadmap/done/0.1/0.1.3.md` §7). So a
sweep carries the representation's own rule as a walk — a count of the year's
days, ISO 8601's rule read from each Monday's month and day — compares the
forward functions with the walk, hands the REVERSE the walk's value, and asks
the reverse to refuse the value one past each bound the walk crosses. It is the
general form of the rule the 0.1.2 riders were restated in (TM-167): when a
function is total, a check that builds its own input from the value under test
is fooled.

**Rule V-5 — the format corpus is generated, not written.** Cycle 0.4 emits
values spanning: both range extremes, the epoch, every month, both leap and
common Februaries, every DST transition in a representative zone set, zero and
maximal nanoseconds, and every offset in ±18:00 at 15-minute granularity.
*(Done at cycle 0.4.3 by `tools/gen_fmt_corpus.py`, but for the DST transitions, which
need a zone table and are cycle 0.6's: a reading beside a transition is a date, a time
and an offset like another until a zone can be named. The offsets are all there. Cycle 0.6's
`every_zone_change` writes and reads back every change in the corpus (V-7), where its offset has
no seconds.)*

---

## 5. The cross-oracles

Three, each trusting something external, each **separate from the gates**
because a gate should not depend on somebody else's library being right.

**Rule V-6 (TM-179) — the civil cross-oracle, over the whole of Python's
range.** `tools/gen_civil_oracle.py` reads Python's `datetime` for every date
it covers and commits one row per year under `tests/fixtures/civil/`: the
year, the day number of its 1 January, its length, and a digest of nine fields
of each of its days (TM-180). `tests/unit/sweep/every_oracle_date.npk` computes
the same from `src/cal/` for every one of those dates — 3 652 059 <!-- [[sweep: domain_every_oracle_date=3652059]] --> — and must
equal every row (`CALENDAR.md` C-18). It covers years 1 … 9999 only, because
that is Python's range; the negative half has V-2's self-consistency and
nothing else, which is stated rather than glossed. **The corpus is generated,
never edited**: the subcycle that changes its generator regenerates it and
compares it byte for byte, and it joins `check_tables_regenerate` when that
check goes live (TM-183). *(It went live at cycle 0.5, TM-292, and compares it on every
full run.)*

*(Amended at cycle 0.1.4, TM-179: this rule read "A Python generator emits a
few hundred thousand `(y, m, d, day_number, weekday, iso_week, day_of_year)`
rows from `datetime`, committed under `tests/fixtures/civil/`" — a sample of a
property that can be enumerated (V-2), and 33.7 MB of source for a few hundred
thousand explicit rows, measured.)*

**Rule V-7 — the zone cross-oracle.** A Python generator emits, from the
**same pinned tzdata release** via `zoneinfo`, `(zone, utc_second, offset,
abbr, is_dst)` rows covering every transition and a sampling between them,
committed under `tests/fixtures/zone/`. This is the check that the *generator*
read the database correctly — which the transition sweep cannot see, because
that only checks the table against itself. *(Since cycle 0.6: `tools/gen_zone_oracle.py`, and
`tests/unit/sweep/every_zone_change.npk` over 56 337 <!-- [[sweep: domain_every_zone_change=56337]] -->
rows, TM-298. `zic` is under both sides, so an error of its own is not seen.)*

**Rule V-8 — the format cross-oracle.** RFC 3339's own examples, the HTTP-date
examples from RFC 9110, and the ISO 8601 examples, committed verbatim as
`(text, expected)` pairs. Small, external, and exactly the cases the standards
authors thought were worth writing down. *(Since cycle 0.4.4, with RFC 5322's:
`tests/fixtures/fmt/standards.npk`, read by `tests/unit/standards_examples.npk`
(TM-288).)*

---

## 6. Fuzzing

**Rule V-9 (TM-030).** The parsers are the only place `ntime` touches bytes it
did not produce, so they are the only place that needs a fuzzer — and they need one
badly, because a date string is a thing programs receive from the network.

`tools/fuzz_parse.py` drives every parser with random bytes and structured
mutations of the corpus. *(Since cycle 0.8.0, TM-314. What makes the texts and holds each parser to
what follows is `tests/fixtures/fuzz/fuzz.npk`, this library's own code. The tool runs it over a hundred
million texts by hand, about a minute of one processor; and
`tests/unit/sweep/every_fuzzed_text.npk` over 1 000 000 <!-- [[sweep: domain_every_fuzzed_text=1000000]] -->
of them on every full run.)* The invariants:

- **never traps** — no arithmetic overflow, no out-of-range index;
- **always terminates** — every parser is a bounded straight-line scan
  (`FORMAT_MODEL.md` F-16), so this is provable and the fuzzer confirms it;
- **`consumed` never exceeds the input length**;
- **a success is round-trippable** — anything that parses, formats and
  re-parses to the same value.

- *(since cycle 0.8.0)* **a refusal is `ETimeParse` and says where**, no further in than the text goes,
  and a success leaves the caller's `why` as it was.

The last but one is the strong invariant, and it is the one that finds the bugs a
crash-only fuzzer misses. What none of them sees is a text read as the wrong date and written back
as that wrong date; the goldens hold what a text means, and the reading of 24 million
more was held once to a second reader's, in Python (`../roadmap/0.8/0.8.0.md`).

**Rule V-10 — anything the fuzzer found is committed as a permanent case**, in
`tests/fixtures/fuzz/`, forever. *(None at cycle 0.8.0: a hundred million texts found nothing.)*

---

## 7. Stress

**Rule V-11 — `// stress: 40` on every test of a `src/host/` function.**
`src/host/`'s five functions are the only place `ntime` can behave differently
on two runs, so they are the only place that needs it — but they need it,
because "the clock went backwards between two calls" is exactly the shape of
defect that hides behind a single green run. *(Since cycle 0.8.4 `check_host_isolation` holds it: a
unit that calls one of them with fewer fails the run.)*

*(Amended at cycle 0.3.3, TM-262 — the documents audit's TA-4. The rule read
"on everything that reads a clock", which its second sentence scoped and
`tests/probe/probe03_timespec_sys.npk` does not meet: it reads two clocks
through `sys`, once, and asks the `timespec`'s shape, not `host`. A test of the
double reads no clock and carries none — forty runs of it are forty copies of
one answer — and `tests/unit/double_substitution.npk`, which reads the machine
through the seam, carries it.)*

---

## 8. Performance

**Rule V-12.** `harness/bench.py` measures each benchmark, and with `--write` puts a line for each
into `meta/bench/<date>.txt`, a baseline. It fails on a regression worse than 20%
against the newest baseline, where that was written on a machine that names itself as this one
does, by its processor and how many of them; on another the times are printed and hold nothing. The benchmarks: civil ↔
timestamp conversion, zone offset lookup at a transition and far from one,
RFC 3339 format and parse, `Period` addition across a DST boundary, and RFC 3339 as a `string` of
the caller's own.

*(Since cycle 0.8.2, TM-315. **It is run by hand, and no full run includes it**: the harness runs
beside other work, and a time measured so holds nothing. Each benchmark is two numbers. Its time
is this machine's. **How many times it asks for memory is every machine's**, and is the number that matters for
what writes text. The first six ask for none, which `tests/unit/work_allocates.npk` holds on every full
run by a `heap:` bound; the last asks twice, which `bench.py` alone holds.)*

**Rule V-13.** A benchmark is not a test and never gates on absolute numbers.

---

## 9. The harness is tested

**Rule V-14 — the self-check.** `harness/selfcheck.py` feeds the harness wrong
expectations and requires it to report every one as a failure:

1. a `program` case whose `expect-exit` is wrong by one;
2. a `check` case expecting a code the compiler does not report;
3. a `check` case reporting a code no expectation names (D-237's rule);
4. a `golden` case whose bytes differ by one byte;
5. a `parse` case that does not parse;
6. a generator whose output differs from the committed table by one line
   — *(pending until cycle 0.5 and planted since, TM-292: the real generator's tables of a
   two-zone database, one line edited by hand. What follows is as it stood)* **pending until cycle
   0.5**, and it prints as pending rather than passing.
   The *mechanism* already exists and has already been red: `repro.py --between`
   runs a generator between two builds and requires the IR unchanged, driven red
   at 0.0.2 against a generator whose rows came out of an unsorted `set`;
7. a `sweep` case that is silently skipped — the harness must notice it did not
   run;
8. **a program whose `failsafe` has been deleted** — this repository's own
   addition, because `npkc` exit 0 is not well-formedness (B-4b, TM-112) and
   V-14's seven do not cover it;
9. **a program whose managed memory disagrees with its header** — this
   repository's own too, since cycle 0.1.4b (TM-187): a `heap:` ceiling one
   byte under the measurement, a floor one allocation over it, a run whose
   report never reaches stderr, a `cap:` exit the program does not take, and a
   cap the floor program cannot start under — beside a control held exactly at
   both bounds of every field and at a cap it starts under (V-17);
10. **a manifest whose layout pin is not what the pinned `opt` derives** —
   one field of the layout dropped — since cycle 0.2.0a (TM-209, `BUILD.md`
   B-1a): the compiler's `check_datalayout_pin`, ported, with the same tree at
   the real pins as its control;
11. **a tree pinned consistently to another target** — `i686-unknown-linux-gnu`
   and the layout the pinned `opt` derives for it — so case 10's check passes
   and only the header belt can see every emission state x86-64 (TM-209): the
   compiler's `check_module_header`, ported;
12. **a `check` case naming a code once where it is reported at two sites** —
   since cycle 0.2.0a (TM-210, `BUILD.md` B-7c): under B-7's set equality it
   passes, and the compiler's D-332 says it must not;
13. **a `check` case naming a code at three sites where it is reported at
   two** — a site the compiler stopped reporting, which neither a set nor
   lines without positions can see: the compiler's own `silent_site` case,
   ported (TM-210).

**SEVEN OF THE EIGHT ARE PLANTED, AND THE RUNNER SAYS SEVEN.** Case 6 is
`PEND` until cycle 0.5, so *"this runner has been shown able to fail eight
ways"* — printed on every run, and repeated in `run.py`'s header, `CLAUDE.md`,
`harness/README.md` and the CI workflow — was an overstatement for three
cycles (C3). `0.0/README.md`'s Gate said **seven** and was the only place that
had it right. *(Eight of nine since cycle 0.1.4b: case 9 is planted, and case
6 is still `PEND`. Twelve of thirteen since cycle 0.2.0a: cases 10 … 13 are
planted, TM-209 and TM-210. **All thirteen since cycle 0.5**: case 6 edits one line of a
table the real zone generator made, and the tree beside it, unedited, is green.)* The number is now derived from `selfcheck.PLANTED_CASES` rather
than typed, in every one of those places that still states it.

**Rule V-14b — every case carries a CONTROL, in the same run.** Each case's
scratch tree holds a correct twin of the faulted file, and the case asserts a
`PASS` for it beside the `FAIL`. Without that, a red proves only that
*something* went wrong — the tree, the manifest, the toolchain — and a
self-check satisfied by a broken harness is worse than none. It is 0.0.2 §5.3's
own argument (*a red that came from the mechanism rather than from the fault
would prove nothing*) made a rule.

**Rule V-14c (TM-126, amended by TM-141) — every LIVE check in §2 is
commissioned, and the exceptions are named here rather than left to be
discovered.** The tree checks are pure functions of a directory, so the
self-check plants one violation per check and requires each to find it, then
runs it over a clean control and requires silence. This costs milliseconds and
no compilation, and it is what makes *"written"* and *"working"* different
words. **A check that has never failed has never been shown to work**, and
"written but not run" is the weakest state an instrument can be in — weaker
than absent, because absence is visible.

**This rule said "every check in §2" and was FALSE when it said it (A5).**
`check_expect_headers` was in §2's table and planted nowhere — the row TM-115
was written to create. `check_exemptions_live`, the mechanism 0.0.5 built to fix
TM-137, was in neither §2 nor the self-check. So of the two instruments that
found cycle 0.0's two worst faults, one was undocumented and neither had ever
been driven. Cycle 0.0.6 made the sentence true rather than softening it:

| Commissioned by | What it drives |
|---|---|
| `selfcheck.PLANTED` | the tree checks of `checks.LIVE` — all seventeen since cycle 1.0, when `check_guide` joined with twenty rows; all sixteen from cycle 0.8.4, when `check_specs_current` began to fail on a missing document; 12 of its 13 since cycle 0.2.3a (`check_check_registry`, `check_no_view_returns` and `check_int128_sites` joined, with six, five and six rows; 9 of 10 since cycle 0.1.1, when `check_literal_divisors` joined with four); and since cycle 0.3.1 the two `run.py` drives over the library's emission, `check_call_edges` with eight rows and `check_wide_types` with three (TM-250, TM-251) — eleven and four since cycle 0.3.2, whose four plant the instances' emission (TM-254); and since cycle 0.4.1 a third, `check_emitters_allocate_nothing`, with seven (TM-280) — each plant an emission's text, never compiled — at least one planted violation and one clean control each |
| `selfcheck.part_b` directly | `check_layering`'s **node** half — the fault is a file that is NOT there, which no `PLANTED` row can express |
| `selfcheck.part_b_specs_current` | `check_specs_current`'s report of a citation, which fails no run, so it is shown REPORTING |
| `selfcheck.part_b_view_exempt` (cycle 0.2.3a) | `check_no_view_returns`' one named exemption, which applies to this repository's tree and to a scratch tree only when handed one: five plants, each falsifying one part of S-22's reason for it — the function gone, no view returned, no pointer to its container, no container, S-22 silent about it — beside a control where every part holds (TM-228) |
| `selfcheck.part_c` (`CALIBRATION`) | `check_failsafe_arms`, against `NITPICK-REACH-003`'s own identity list on four modules with known bills (three until cycle 0.2.0) |
| `selfcheck.part_d` | `run._verdict` on four specimens — the fourth, since cycle 0.1.5, a `main` whose `func` and `:main` stand on two lines (V-1l); `check_exemptions_live` on a MOVED verdict; `run_defect_corpus` on an `expect-exit:` wrong by one; `check_expect_headers` on all three of its branches |
| `selfcheck.part_e` (cycle 0.1.5) | `lexical.py`, the reader every check reads through (V-1k): one text of every lexical form written to a file and read back — `nitpick-regex`'s case 18, text for text — and one program of the forms `_FORMS_EXIT` names, each literal's value asserted, compiled and run by the pinned compiler, which must exit 0 while the reader sees exactly the code that ran (TM-202; it said "every form a run can observe" until the close's second half). And seventeen more `PLANTED` rows: V-1k's eight and V-1l's nine — and four since the second half: `check_error_budget`'s two module-qualified plants (TM-203), `check_raw_index`'s line end after the dot (V-1l's note) and a written arm bill for `check_denominators` (TM-205); `part_b_specs_current` plants two citations before a multi-byte character (TM-206). **And a third half since cycle 0.2.3a**: one program of every spelling of a number `check_constants_named`'s reader reads, each against the plain decimal it must equal, run to 0 by the pinned compiler while the reader reads each the same — with fifteen more `PLANTED` rows, each class of spelling planted alone (TM-231) |
| `selfcheck.part_f` (cycle 0.8.4, TM-317) | what a header and a manifest may say: eleven headers and seven manifests `stages.read` and `manifest.check` refuse by name, and the good one of each read |
| `selfcheck.part_g` (cycle 1.0, TM-323) | the nine rules below, each driven red beside a control, and the arm table of `docs/failsafe.md` with a line changed |

**There has been no `PEND` row since cycle 0.5**, when the zone tables gave the last two something
to be red about; there were two, and three until cycle 0.4.0.

**Until cycle 1.0 nine parts of the harness had never been seen red by a run**, and part G drives each
of them so *(TM-323; found at cycle 0.8.4, when each was
taken out of a copy of the harness, and the self-check still printed all green)*: the
undefined-symbol scan (`BUILD.md` B-2) and the two builds compared (B-4), each of which has been
seen red by hand, at cycle 0.0.2; the exact LLVM version (D-204); the environment a test is given
(V-1e); the repeats of `stress:` (V-11); `expect-error-at`; a `golden`'s two legs held to each other; an
entry that selects no file; and a `sweep` member with no `sweep-count`.

**And the parameters exist for this and for nothing else.** `EXPECT_EXEMPT`,
the defect directory and the exemption list are arguments rather than module
constants, because a check that can only be pointed at a corpus where
everything already passes cannot be shown to fail. The instrument that was
built because a check had never failed had itself never failed.

**Rule V-14d — the S-6 arm generator is commissioned against the compiler.**
`check_failsafe_arms` computes an arm bill from source and diffs it against the
identity list `NITPICK-REACH-003` itself prints. The self-check runs that diff
over three modules whose bills TM-107 measured — `probe11_silent_lib` (declares
an identity and never raises it: **4**, the floor), `probe11_arms_lib` (raises
one: **5**) and `probe11_calc_lib` (declares none and costs **8**, the floor
plus its own arithmetic). Those three are TM-107's three constraints, one each,
and the numbers are re-measured on every run rather than remembered.
*(Six, seven and ten since compiler `c3bdae2`, whose floor is six —
`selfcheck.CALIBRATION`'s numbers, which are what the run measures; this rule
said four, five and eight, `0dfddac`'s, until cycle 0.1.5.)* *(And over FOUR
since cycle 0.2.0: `probe11_relay_lib` raises `probe11_arms_lib`'s identity,
which the compiler names by its declaring module — **7**, the floor and
`probe11_arms_lib.EProbeZone`. The generator named the raising module until
then, and the specimen is the red it was shown in.)*

**Rule V-14e (TM-141) — the specification's list and the harness's list are
one list, or they are two lists that drift.** §2's table, `checks.LIVE`,
`checks.PENDING` and the checks `run.py` drives outside step 5 are four
statements of one family and **nothing diffs them** (D4). They agree today —
re-read row by row at cycle 0.0.6 — and the cost of them disagreeing is
exactly A5: a row can go missing from the count (C2) and a mechanism can exist
with no row (`check_exemptions_live` for a whole subcycle) and the run stays
green either way. **A `check_check_registry` is cycle 0.1's**, deferred and not
declined: it needs `TESTING.md` §2 to have a machine-readable shape, which is a
change to this document's form rather than to its content, and this cycle's
close was not the place to make one. Until then V-1a's arithmetic is the
belt — it is what caught the missing row. *(Cycle 0.1.5, TM-201: cycle 0.1 did
not build it, and V-1a's arithmetic went stale inside the cycle — 0.1.0 to
0.1.0b — which is the argument for building it. It is re-homed to the next
subcycle that adds or retires a check, the next time the family moves: cycle
0.2's `check_int128_sites`, when it goes live, builds `check_check_registry`
first. Until then the four statements of the family are re-read row by row at
every close, and agree at this one.)* *(Cycle 0.1.5's second half, TM-207 —
the cycle audit's D1: "cycle 0.2's `check_int128_sites`" narrowed TM-201's
trigger to one check that `OPEN_QUESTIONS.md` O-X6 says waits on a question.
The trigger is TM-201's own: **the next subcycle that adds or retires a
check**, whichever check it is. The first scheduled is cycle 0.2.3's
`check_no_view_returns` (TM-204), which is why 0.2.3 builds
`check_check_registry` first. The four statements were re-read row by row at
the close's second half as well, and agree: §2's 18 rows, 14 live and 4
pending — `checks.LIVE`'s ten, `check_failsafe_arms`, and the three `run.py`
drives outside step 5.)* *(Cycle 0.2.3a, TM-227: **built, and first** —
before that subcycle's `check_no_view_returns` and `check_int128_sites`
moved the family. `check_check_registry` reads the four statements from the
tree's text on every run, the harness's files through Python's own parser
and never imported, and fails a row nothing runs, a check that runs with no
row, a check stated twice and a pending check the two lists disagree about;
the self-check plants a drift in each of the four statements, and two more.
The machine-readable shape TM-201 waited for was the one §2 already had —
each row names its check first, in backticks — so the document's form did
not change, and a row that breaks it is a finding. The four agreed when it
was built: 18 rows, 14 live and 4 pending.)*

**Rule V-15.** The self-check runs **first** in every full invocation, and its
failure is **fatal** — nothing below it runs. A harness that has not proven it
can fail has not proven anything, so a green suite underneath a red self-check
is a state this ordering makes unreachable rather than merely discouraged. A
self-check that *could not run* — no `$NPKC`, no manifest — is a **failure and
not a skip**, because silence there is indistinguishable from a pass.

**Rule V-16 (TM-122) — a sweep declares its domain and PRINTS what it visited.**
A `sweep` member carries `// sweep-count: N` and writes exactly one line
`swept <N>` to stdout; the harness requires the two to be equal. **An exhaustive
loop that returns after one iteration exits 0 exactly like one that ran to the
end** — no exit code distinguishes them, and neither does wall time on a sweep
that takes seconds. Nothing outside the program can tell the difference, so the
program is made to testify. A `sweep` member with no `sweep-count` is a failure,
and a `sweep-count` on a member of any other stage is a failure too, because
there it is an expectation that does nothing (V-1f).

**`tests/unit/sweep/` holds 20 members** <!-- [[sweep: sweep_members=20]] -->**, one domain each**,
and `nitpick.toml`'s entry lists them. What follows is how they came. **Since cycle 0.1.2 it holds three**
(TM-166): `every_day_number.npk` and `every_civil_date.npk` over V-2's day
range, and `every_month_length.npk` over its (year, month) pairs. Each
declared domain is a tagged denominator (V-1h, TM-168), so on a green run the
specification's number, the header's and what the program visited are one
number. **Since cycle 0.1.3 it holds five**: `every_ordinal_date.npk` and
`every_iso_week_date.npk` over the same day range, each checking one of V-4's
representations against a walk of its rule (V-4b), and each a tagged
denominator too (TM-174). **Since cycle 0.1.4 it holds six**:
`every_oracle_date.npk`, the civil cross-oracle (V-6), over the 3 652 059 dates of years 1 … 9999 <!-- [[sweep: domain_every_oracle_date=3652059]] -->
— a member of this stage because it is exhaustive over its domain and must
prove it ran, and not a gate because it trusts Python (TM-026). What it checks
each year beside the digest, and why it hands no reverse constructor anything,
is TM-182. **Since cycle 0.2.2 it holds eight**: `every_day_boundary.npk` and
`every_sampled_second.npk`, V-2's `Timestamp` ↔ civil round trip, over 7 304 484 dates <!-- [[sweep: domain_every_day_boundary=7304484]] -->
and 44 236 800 seconds <!-- [[sweep: domain_every_sampled_second=44236800]] -->,
each direction handed a walk's value (V-4b), the second's 512 days chosen by a
generator whose seed it commits (TM-224). **Since cycle 0.4.3 it holds ten**:
`every_format_reads_back.npk`, 1 113 466 trips <!-- [[sweep: domain_every_format_reads_back=1113466]] -->
through text and back, a number its corpus's generator works out a second time in
Python; and `every_sampled_layout.npk`, 200 000 layouts <!-- [[sweep: domain_every_sampled_layout=200000]] -->
made from a committed seed (TM-287). Cycle 0.6 added the zones' three, 0.7 the spans' and the zones' six,
and 0.8 the parsers' random texts.

---

## 10. Managed memory

**Rule V-17 (TM-184, TM-185, TM-186) — a test whose managed memory is a claim
bounds it in its header, and the harness holds the runtime's own count to the
bound on both legs.** D-151's exit-0 trap counts `wild` allocations and cannot
see a managed body (TM-106), so until cycle 0.1.4b nothing in the suite
asserted managed memory at all: TM-131's `ulimit -v` pair was measured by hand
at cycle 0.0.4 and never run by the harness.

- **`// heap: FIELD OP N`** — FIELD one of `allocated`, `peak_live`, `count`,
  OP `<=` or `>=`, one bound per line — holds the line the runtime prints on fd
  2 as a process exits, by any route, when `NPK_HEAP_STATS` is in its
  environment: `heap: allocated=N peak_live=N count=N`, the bytes requested,
  the high-water mark of bytes live, and the number of allocations, `wild` and
  managed alike, at the sizes asked for (the compiler's `runtime/npkrt.ll`).
  The harness sets the variable for a file that carries a `heap:` marker and
  for no other, requires **exactly one** such line on every run of both legs
  — none is no measurement, and a second is not the runtime's — and prints the
  measured fields in the unit's verdict line. An `env:` marker may not set the
  variable: any value, `0` included, switches the report on.
- **The numbers are the program's own**, so they are exact and a bound can be
  derived from the source before it is measured: a program that allocates
  nothing reports three zeros, and neither `argv[0]` nor the environment moves
  them (measured at compiler `c3bdae2`). A number that disagrees with its
  derivation is a finding before it is a bound — `SAFETY.md` S-18f is one.
- **A remedy's ceiling travels with a work floor.** `peak_live <= N` alone is
  passed by a copy whose loop was emptied — what allocates nothing retains
  nothing, TM-131's objection to a gate an empty program passes — so each
  remedy also bounds `count` from below by the allocations its loop must make.
  **A leaking twin bounds `peak_live` from below** by its leak's arithmetic,
  which makes it the instrument's known-leaking control on every run.
- **A ceiling sits between the correct program and its leak, by one rule**:
  the geometric mean of the correct program's measured peak and a leak
  mutant's, rounded down to two significant figures, so a drift in the
  accounting and a partial leak are given the same ratio of room.
  `meta/roadmap/done/0.1/0.1.4b.md` §6 holds each file's numbers and §7 each mutant.
- **`peak_live` is a high-water mark.** It sees a leak only if the leaked bytes
  accumulate before the peak, so a program that leaks once, at its end,
  reports what one that frees there reports. A bound belongs on a CHURN — the
  operation under test repeated until a per-repetition leak dominates the
  peak — and nowhere else.
- **`// cap: N KiB, exit C`** runs the program again under an address-space cap
  of N KiB, `ulimit -v N`, where it must exit C: the one instrument here that
  does not read the runtime's own accounting. **Its control is the FLOOR
  PROGRAM** — a `main` that exits 0 and allocates nothing, linked against the
  same runtime — run under each cap first, and a cap it cannot start under fails
  every unit at that cap. TM-131's control was `/bin/true`, which at compiler
  `c3bdae2` no longer controls: the floor program takes HeapOom below about
  10.5 MiB, where `/bin/true` runs from 2.75 MiB. **A cap goes only on a pair
  with opposite outcomes under it**; a clean run alone is a statement the floor
  program also makes.

Seven files carry a bound <!-- [[sweep: heap_bounded=7]] --> and four of them
a cap <!-- [[sweep: cap_belted=4]] --> — `SAFETY.md` S-18b and S-18c name
the two twin pairs, and the two `Bytes` tests say why theirs in their own
headers; the seventh, `work_allocates.npk`, is V-12's. Both counts are measured denominators (TM-142). *(Six and four
until cycle 0.1.3c committed TM-150's churn pair, `tests/unit/vec_churn_pop.npk`
and `vec_churn_clear.npk` — a churn by this rule's own definition, with
opposite outcomes under the cap, 0 and 92 — and eight and six, three pairs,
until cycle 0.2.0b retired it: `Vec<T: Copy>` refuses the `Vec<string>` both
halves are written over, `NITPICK-TYPE-017` at five sites each, and the
instrument keeps its two known leaks, `probe06b` and `probe12` — TM-214.)*
