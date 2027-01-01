# Cycle 0.5 — The zone table

**0.5.0 to 0.5.3 DONE 2027-01-01, in one pass: [`0.5.0.md`](0.5.0.md) is the record of all four.
0.5.4, the close, is next.** Made on `team/time-0.5.0`, on top of cycle 0.4's branch, while that
one is read.

**`tools/gen_tzdb.py` and the committed tables.** The generator runs at
development time; the build needs only the compiler.

## Decisions in

TM-007 (the database is compiled in from a pinned release), TM-028 (reading the
system database is post-1.0). Both settled.

**Open questions to settle:** Q-1 — the tzdata release to pin. O-X2 — the real
emitted size, which cycle 0.0.5's spike has already measured once; this cycle
records the number for the *real* generator.

## Decisions this cycle inherits from 0.0.5

The size spike (0.0.5) ran the generator's core loop and measured the emitted
object. **If it came in above ~1 MiB, O-Z1 was reopened and answered before
cycle 0.1 started**, and this cycle implements whatever that answer was. If it
came in as estimated, this cycle is the estimate made real.

## Subcycles

| # | Topic | Ends with |
|---|---|---|
| 0.5.0 | **The TZif reader** — in Python, at generation time, never at run time | the release read correctly |
| 0.5.1 | **The POSIX rule parser** — also at generation time, emitting structured rows | extrapolation past the last transition |
| 0.5.2 | **The emitter** — the four tables, the name pool, the version file | committed Nitpick source |
| 0.5.3 | **The checks** — regeneration and the table invariants | a hand-edited table is caught |
| 0.5.4 | **Close** | `done/0.5/`, `0.6.0.md` written |

## Checklist

### 0.5.0 — the TZif reader
- [x] Q-1 answered: the release pinned, recorded in `src/zone/version.npk` as `pub fixed string:TZDB_VERSION`, and named in every generated file's header — ~~**⚠ HELD since cycle 0.1.3b (TM-178)**: at pin `c3bdae2` a `move` or a plain `pass` of a `fixed string` compiles and faults (O-N20, the compiler's DEF-99), and Z-6's `ntime_tzdb_version()` written the obvious way is exactly that, so read `../../OPEN_QUESTIONS.md` O-X10 before planning this item~~ — **the hold LIFTED at cycle 0.1.4c (TM-191)**: at compiler `c970483` the move and the `pass` are refused where written, `NITPICK-TYPE-084`, in the declaring module and across an import, so Z-4 is written as specified and Z-6's `ntime_tzdb_version()` reads the binding by `.clone()`; a `string`'s clone may fail (`HeapOom`), and the function's signature carries that — O-X10 is settled, and its entry says what was measured — *2026f, TM-289; `ntime_tzdb_version()` reads it by `.clone()`, TM-291*
- [x] the v2+ block read (64-bit transitions), not the v1 block — *`read_tzif`*
- [x] canonical zones only: symlinks resolved as links (Z-10), the `posix/` and `right/` trees excluded — `right/` is the leap-second variant and TM-006 does not model leap seconds — *the zones and the links are read from the release's own text, `Z` and `L` lines; no `right/` is made, and a file that counts leap seconds is refused*
- [x] the generator **hard-fails** on a zone it cannot read, naming it, rather than emitting a row it cannot honour — *and writes nothing*
- [x] the source release's own name and checksum recorded beside the tables — *`tools/tzdata/README.md`*

### 0.5.1 — the POSIX rule parser
- [x] the footer string parsed **by the generator** (Z-12), emitting a `PosixRule` row — *`read_footer`*
- [x] the `Mm.w.d/time` form, which is what modern tzdata emits — *94 distinct rules, 30 of them with daylight time*
- [x] the forms it does **not** handle — `Jn`, bare `n`, negative-DST oddities — cause a **named refusal**, not a silent `-1` — *both planted in the self-check; `rearguard` is the form with no negative daylight time, TM-289*
- [x] a zone with no DST gets `has_dst: 0` and a single offset, not a rule — *`has_dst: 0`*
- [x] `posix_rule: -1` only where the release genuinely has no footer — *2026f has a footer for every zone, so no row is -1*

### 0.5.2 — the emitter
- [x] the four tables and the name pool in `ZONE_MODEL.md` §3's shape — *and the abbreviations' pool*
- [x] links (aliases) resolved at generation time into two `ZoneEntry` rows sharing one transition range (Z-10), with the link set recorded for the documentation — *158, listed in the generated file's header*
- [x] the zone-name index **lexicographically sorted**, because Z-9's lookup is a binary search over it — *`ZONES` is the index*
- [x] **deterministic output**: no dictionary iteration order, no `set` iteration, no timestamps in the header — the `repro` check (B-4) is what catches a violation and this is the largest file in the tree — *regenerated on every full run*
- [x] `#size_of` of each row asserted, so §3's arithmetic stays checkable — *`tests/unit/zone_tables.npk`*
- [x] **the real emitted size measured and recorded** in `meta/research/tzdb-size.md`, beside 0.0.5's spike number and §3's estimate — *343 129 bytes, TM-290*
- [x] **every loop the generator emits carries its `decreases` clause, and every `failsafe` it emits names the arms the pin's `NITPICK-REACH-002` demands** (the compiler's D-304; added at cycle 0.1.0b) — the compiler's loop sweep reads `.npk` files and never a Python string, so a template is swept by hand or not at all; `meta/scratch/tzdb_spike/emit.py`'s was, at 0.1.0b (`../done/0.1/0.1.0b.md` step 5) — *it emits no loop and no `failsafe`: tables alone*

### 0.5.3 — the checks
- [x] `check_tables_regenerate` — the committed tables byte-identical to a fresh generator run, and **seen to fail** against a one-character hand edit — **and the civil cross-oracle's corpus with them** (`tests/fixtures/civil/civil_oracle.npk`, cycle 0.1.4; `TESTING.md` V-6): its regeneration took about 11 s at 0.1.4's planning, a cost to weigh here beside the zone generator's own — **and the format round trip's two** (`tests/fixtures/fmt/fmt_corpus.npk` and `fmt_texts.npk`, cycle 0.4.3, by `tools/gen_fmt_corpus.py`), which take less than a second — *the three generators, in about 7 s; red against a hand edit in the self-check, case 6 and eight plants*
- [x] `check_table_invariants` — every transition slice sorted and **strictly** increasing; every `type_index` in its zone's range; every name-pool offset and length in range; the name index sorted — *with 32 plants*
- [x] both run on every full invocation — *`checks.LIVE`*

## Gate

The tables regenerate byte-identically, every invariant holds over the
committed data in one pass, and the real emitted size is a recorded number.

## Watch for

- **Determinism in the generator is not optional.** A Python `set` or an
  unsorted `dict` iteration is enough to make the emitted file differ between
  runs, which breaks `repro` (B-4) in a way that looks like a compiler bug. Sort
  everything, explicitly, and say so in the generator's header.
- **`right/` is the leap-second variant** and must be excluded, or the tables
  will describe a scale TM-006 says the library is not on.
- **A zone the reader cannot parse is a stop, not a skip.** A silently missing
  zone is a lookup that fails for one user in one country, months later.
- **The largest file in the tree lands here**, so read `git diff --stat` before
  committing and make sure the number matches the measurement.
- **Import each generated table's row type by name, beside the table.** At
  every pin this repository has kept through `c3bdae2`, a `fixed` binding's
  declared type resolves in the IMPORTING module's scope: imported without its
  type, a table is refused `NITPICK-TYPE-001` at its own declaration, and in a
  module that declares a struct of the same name it silently takes that
  struct's layout. With the type imported by name, such a declaration is
  refused `NITPICK-RESOLVE-001`. A compiler defect, O-N23, raised at cycle
  0.1.4's planning (`meta/roadmap/done/0.1/0.1.4.md` §3); read the pin's behaviour
  again before this cycle's lookup module is written. **Read at cycle 0.1.4c,
  and FIXED at compiler `c970483`** (the compiler's DEF-105, TM-192): a table's
  row type resolves in its declaring module, so a table imported without its
  type compiles and reads correctly, and a same-named struct in the importer
  no longer changes its layout — `tests/probe/defect/fixed_import_scope/`
  asserts both on every run. Import each row type by name anyway, beside its
  table: it costs nothing, it keeps the imports saying what the module reads,
  and it is TM-181's convention.

## For the last gate

Choices made on the way that a reviewer may want to confirm or change, kept as cycle 0.4's are.

1. **Each zone's own history before 1970** (TM-289), and with it Ubuntu's patch. 110 names would
   answer otherwise before that year by the release's default, which needs no patch, and IANA calls
   the data this takes often wrong. It is two words of the command in `tools/tzdata/README.md`.
2. **Transitions stop where the rule says the same** (TM-290), so most of today's times are answered
   by a rule worked out and not a row found. The other way costs about 127 000 bytes more.
3. **A full run needs `zic`**, which comes with a Linux distribution's C library (TM-289). Without it
   `check_tables_regenerate` is red and says so. A build needs nothing new.
4. **`ntime_tzdb_version` is public** (TM-291), the 124th name, before anything uses the tables.
5. **The three new files beside `zone.npk`**: the umbrella re-exports no name of theirs.
6. **`zic` itself is trusted.** A second reader, written for the separate check and not committed,
   agreed with it at every point asked. Whether to commit one is open.
