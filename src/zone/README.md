# `src/zone/` — time zones

The IANA time zone database, compiled in (TM-007). A build needs the compiler and nothing
else: no Python, no network, and never `/usr/share/zoneinfo`.

| File | What | Written by |
|---|---|---|
| `tzdb.npk` | the four tables and the two pools | `tools/gen_tzdb.py`; never edited |
| `version.npk` | the release's name, in the one place it is written | the same |
| `rows.npk` | what a row of each table holds | hand |
| `zone.npk` | `ntime_tzdb_version()`; and since cycle 0.6 the lookup, a moment in a zone, and a wall reading's one moment, or two, or none; and since cycle 0.7 a span added to a reading in a zone, one rounded, and how far it is from one to another | hand |

Governed by `meta/specs/ZONE_MODEL.md`. What the tables are made from, and how to take a newer
release, is `tools/tzdata/README.md`.
