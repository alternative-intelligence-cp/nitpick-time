# `src/zone/` — time zones

The IANA time zone database, compiled in (TM-007). A build needs the compiler and nothing
else: no Python, no network, and never `/usr/share/zoneinfo`.

| File | What | Written by |
|---|---|---|
| `tzdb.npk` | the four tables and the two pools | `tools/gen_tzdb.py`; never edited |
| `version.npk` | the release's name, in the one place it is written | the same |
| `rows.npk` | what a row of each table holds | hand |
| `zone.npk` | `ntime_tzdb_version()`; from cycle 0.6 the lookup and the two edges | hand |

Governed by `meta/specs/ZONE_MODEL.md`. What the tables are made from, and how to take a newer
release, is `tools/tzdata/README.md`.
