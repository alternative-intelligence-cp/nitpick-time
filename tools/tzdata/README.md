# `tools/tzdata/` — the release the zone tables are made from

`tzdata.zi` is the IANA time zone database, release **2026f** of 2026-10-27, in the one-file
text form its own Makefile makes. It is in the public domain. `../gen_tzdb.py` reads it and
no other data, so the tables can be made again on any machine that has `zic`. And
`../gen_zone_oracle.py` reads it, for the corpus the tables' lookup is held to.

## Where it came from

| | |
|---|---|
| The release | `tzdata2026f.tar.gz`, 483 310 bytes, as Ubuntu's archive carries it unchanged: `tzdata_2026f.orig.tar.gz` |
| Its SHA-256 | `01b4a91cec5167ed48c11e8ab78f2048cead78ce94b0cafcad0ae8c5a3044d3d` |
| Its signature | good, by the key `7E37 92A9 D8AC F7D6 33BC 1588 ED97 E90E 62AA 7E34`, Paul Eggert's, which Ubuntu's packaging names as the release's |
| One patch | `Correct-timezone-symlinks-when-using-BACKWARD-backward-PA.patch`, from Ubuntu's `tzdata_2026f-0ubuntu0.24.04.1.debian.tar.xz`, SHA-256 `3973acaee3f6dd2364f762dcd1d06e3264f75975efe550a5a7f7d1557df8c232` |
| The file itself | `tzdata.zi`, SHA-256 `6470bfc56dba74d9e210edf5b7c18df1b755229f2ae0e898b573b85928e9d4d5`, which the harness compares on every run |
| Made by | `patch -p1` with it, and then `make VERSION_DEPS= DATAFORM=rearguard PACKRATDATA=backzone PACKRATLIST=zone.tab tzdata.zi`, in the unpacked release |

## The choices in that line (TM-289)

- **`rearguard`**: a zone's daylight time is always ahead of its standard time, which is what a
  POSIX rule row can say. Ireland's law has it the other way round, and the `main` form follows
  the law: there its winter is the daylight time. Measured against `main`: no offset and no
  abbreviation differs at any change of any zone, and the daylight flag does for seven names.
- **`backzone`, for the zones of `zone.tab`**: each of those zones has its own history before 1970.
  By default the release gives Oslo Berlin's. Ubuntu builds its own in the same way; AlmaLinux's
  packaging takes the default. Measured against the default: 110 names differ, every one of them
  before 1970 alone. IANA says of this part that it is outside its scope and often wrong.
- **The patch**: without it, fifteen second names keep the default's zone when the first name has
  its own history back: `Iceland` is Abidjan's, and `Atlantic/Reykjavik` is not. It lets a link
  name a link, which the release's own `vanguard` form does. Measured: every name then reaches
  the same zone as in that form.

Ubuntu's own file differs for eleven more names, by its other patches. `CET`, `EET`, `EST`, `HST`,
`MET`, `MST` and `WET` have tables of their own there, and are links in the release and here:
measured, another offset, last in 1996, and `MET` another abbreviation still. And `CST6CDT`,
`EST5EDT`, `MST7MDT` and `PST8PDT` have the war's abbreviations there, `EPT` and the like, until 1945.

## To take a newer release

It is a decision and not a refresh (`ZONE_MODEL.md` Z-5), and a minor version (`COMPAT.md` K-4).
Check the signature, make the file by the line above, run
`python3 tools/gen_tzdb.py src/zone`, and read which zones changed, and when. Then run
`python3 tools/gen_zone_oracle.py tests/fixtures/zone/zone_oracle.npk`, and put the counts its
`--count` prints in the headers of `every_zone_change` and `every_zone_hour`.
