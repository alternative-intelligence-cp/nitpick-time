# `src/fmt/` — formatting and parsing

Named functions for RFC 3339, ISO 8601, RFC 5322 and HTTP-date, plus the
**typed layout** — a `Vec<FmtPart>`, never a string — that drives both
directions. There is no `strftime` and there will never be a
`layout_from_pattern` (TM-009, TM-023).

Every parser is a bounded, non-recursive scan over ASCII, allocates nothing, and
says at which byte a text went wrong. Governed by
`meta/specs/FORMAT_MODEL.md`. Built in cycle 0.4, whose gate is a round-trip
fixed point with exactly two documented exceptions. Since cycle 0.7 a `Period` is written and
read as ISO 8601's duration too. `parsed_timestamp` is the point in time a text named.
