# `tools/` — generators and instruments

**Here today:** `gen_civil_oracle.py` (cycle 0.1.4), which writes the civil
cross-oracle's corpus, `tests/fixtures/civil/civil_oracle.npk`, from Python's
`datetime` (`meta/specs/TESTING.md` V-6); and `ir_alloc_scan.py`, an
instrument rather than a generator, here since cycle 0.0.4; and
`gen_fmt_corpus.py` (cycle 0.4.3), which writes the format round trip's values and
texts, `tests/fixtures/fmt/fmt_corpus.npk` and `fmt_texts.npk` (V-5); and
`gen_tzdb.py` (cycle 0.5), which writes the zone tables, `src/zone/tzdb.npk` and
`version.npk`, from the release in `tzdata/`; and
`gen_zone_oracle.py` (cycle 0.6), which writes the zone cross-oracle's corpus,
`tests/fixtures/zone/zone_oracle.npk`, from the same release by Python's `zoneinfo` (V-7); and
`gen_readme_program.py` (cycle 0.7.4), which takes the program and its output out of the
[README](../README.md) as a test, `tests/golden/readme_program.npk` and `.txt`; and
`fuzz_parse.py` (cycle 0.8.0), an instrument, which gives the parsers as many random texts as it is
asked to, on every core (`TESTING.md` V-9). *(Until cycle 0.1.4
this paragraph named the four planned tools, as though present, and not the
one that was.)*

Everything a generator emits is **committed as source** and checked by
regeneration — a hand-edited generated file is the failure that prevents.
`check_tables_regenerate` does it on every full run since cycle 0.5, the five
generators side by side, in about 7 s, most of it the civil corpus's. `gen_tzdb.py` and
`gen_zone_oracle.py` need `zic`, which a Linux distribution's C library package has. The release it reads is
committed in its text form, `tzdata/tzdata.zi`; the release's own archive is not, and is
gitignored.
