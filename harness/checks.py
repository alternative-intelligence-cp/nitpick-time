"""The tree checks -- what the harness diffs against the documents. Step 5.

NOT TESTS. `TESTING.md` §2's family: each one diffs the library against a
document describing it, and in the compiler's tradition every one of them found
something on its first run. They run on EVERY full invocation, including the
ones whose subject is currently empty -- P-20, and the reason is the whole
lesson of TM-115: `check_no_owning_fields` over an empty set is the RIGHT
answer, and it is what makes the check exist on the day the first table type is
written rather than be invented under deadline.

EVERY CHECK STATES ITS DENOMINATOR, GREEN OR RED (V-1b). "Swept, no violations"
and "swept nothing" are the same line otherwise. A check whose subject is empty
says so with the number `0` in it, so a reader can tell the two apart without
reading this file.

EVERY CHECK HERE HAS BEEN SEEN TO FAIL. `selfcheck.py` §B plants one violation
per check in a scratch tree and requires the check to find it, then runs the
same check over the clean tree and requires silence. A check that has never
failed has never been shown to work, and the four that went live in this cycle
had never been run at all before it.

WHAT check_purity IS, AND WHAT NOTHING ELSE CAN BE READ AS.

  `check_purity` is a SOURCE-LEVEL check and it is the ONLY thing in this
  repository that answers "did this module touch the kernel". The build's
  undefined-symbol scan CANNOT: `npk_sys6` is the runtime's own syscall
  trampoline and is in the allowlist by construction, so the scan never FLAGS a
  module that issues a raw syscall. It SEES one -- measured at pin `c3bdae2`, a
  floor-only program has 5 undefined symbols and the same program calling
  `sys` has 8, the extra three `npk_chain_push`, `npk_raise` and `npk_sys6` --
  and allows every symbol it sees (`BUILD.md` B-2c, TM-153). Until cycle 0.1.0b
  this paragraph said the two sets were IDENTICAL, after `nitpick-regex`'s
  RX-120 (a symbol diff coming out EMPTY, 29 symbols each way) "reproduced
  here". That was true at pins that emitted the whole prelude into every
  program and has been false here since `aaffb87`, where the two sets are 2
  and 5; the conclusion drawn from it stands. A green symbol scan cited as a
  purity result is the failure mode this paragraph exists to prevent, and it is
  stated again in `elf.py`, `harness/README.md`, `BUILD.md` B-2c and
  `TESTING.md` §2 so that no reader meets one description without the other.

  AND SINCE CYCLE 0.3.1 IT IS ONE OF TWO READINGS (TM-250, `OPEN_QUESTIONS.md`
  O-X9). `check_call_edges` reads the CALLS in `npkc`'s emission of the
  umbrella, so a call through a name no ban list knows -- a prelude function
  that reads the clock -- is a finding there; `check_purity` reads the
  source's spellings, which reach a generic function nobody instantiates,
  where no emission does. The symbol scan still answers neither. The
  paragraph above said "the ONLY thing" until then.

  AND SINCE CYCLE 0.3.2 AN EMISSION HOLDS EVERY GENERIC FUNCTION TOO (TM-254,
  `OPEN_QUESTIONS.md` O-X12): `tests/unit/generic_instances.npk` instantiates
  each one `src/` declares, `run.py`'s step 7 emits it beside the umbrella,
  and both readings of the emission read its instances -- so "where no
  emission does" above is history, and a generic no instance holds is a
  finding of `check_call_edges`.
"""

import hashlib
import os
import re
import sys

import build as build_mod
import lexical
import stages

# This repository's own root, from THIS file rather than from the working
# directory. The named-exemption tables below are statements about THIS tree,
# so the checks apply them only when that is the tree they are pointed at.
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------------------
# reading source the way a checker must: without its comments
# ---------------------------------------------------------------------------

def strip_comments(text):
    """Blank every comment, and nothing else: a literal's body is KEPT.
    `text` is what `lexical.read` returns.

    A CHECK OVER SOURCE MUST NOT READ PROSE, and in this tree that is not a
    hypothetical: `src/host/host.npk`'s header contains the word `mono_now()`
    while explaining the purity rule, and `src/lib.npk`'s contains
    `host_now_utc` while showing the shape a re-export line takes. A naive
    `grep` for either would fail this repository on its own documentation --
    twice, today, on the first run.

    Line structure is preserved (a comment becomes spaces, never disappears) so
    a finding can still cite a line number that matches the file.

    THE SPANS ARE `lexical.py`'s SINCE CYCLE 0.1.5 (TM-199): `//` to byte 10
    alone, `/* */` unnested, and no comment found inside a literal the
    compiler reads -- a character literal and a template's text included. Until
    then this was a scanner of its own that knew `//` and `"` and nothing else,
    so a `//` inside a `/* */` blanked the code after the block on its line,
    and a `'"'` opened a string that never closed (`0.1.5.md` section 1.3).
    """
    return lexical.blank(text, [s for s in lexical.spans(text)
                                if s[0] == "comment"])


def blank_code(text):
    """Blank every comment AND every literal -- a string, a raw or block
    string, a character, and a template's text but never its interpolations,
    which are code -- keeping every newline, so line and column numbers are the
    file's own. `text` is what `lexical.read` returns.

    OPERATOR DETECTION CANNOT READ LITERALS. `use "./cal/cal.npk".*;` contains
    a `/` and a `*` and arms nothing; a scanner that counted them would charge
    every module in the library for a division it does not perform. Blanking
    the body rather than deleting it keeps every line number and column honest.

    (Until cycle 0.1.5 this was `strip_strings(strip_comments(...))`, moved here
    from `arms.py` at cycle 0.1.1 so that the S-6 generator and
    `check_literal_divisors` shared one definition of "what is a string" -- a
    definition that knew `"` and nothing else. Since TM-199 it is
    `lexical.blank`, and the two still share it.)
    """
    return lexical.blank(text)


# THE LEXER'S WHITESPACE, AS A PATTERN (TM-200): space, tab, CR and LF --
# `lexical._WS`, which is the compiler's `is_space`. Since cycle 0.1.5 every
# check's pattern runs over a file's WHOLE blanked text and allows this between
# any two tokens it names, because the compiler does: `mono_now ()`, a `[` on
# the line after `v.items`, and `error` then `:ETimeOops` on the next line are
# a call, an index and a declaration to it (`0.1.5.md` section 1.4), and a
# pattern matched against one LINE saw none of them.
_W = r"[ \t\r\n]"


def _line(text, at):
    """The 1-based line of offset `at` in `text`, `\\n` the only line end."""
    return text.count("\n", 0, at) + 1


def code_lines(path):
    """`[(lineno, code_only_text)]` for a source file, comments blanked.

    COMMENTS ONLY -- a literal's body is kept, whatever `check_civil_literal`'s
    docstring said while it lived (cycle 0.1.0 to 0.1.0c: "blanks comments and
    string bodies"; it never did). A check that must not read literals calls
    `blank_code` itself, as `check_literal_divisors` does. The file is read by
    `lexical.read` and split at `\\n` alone since cycle 0.1.5 (TM-199), where a
    text-mode read and `splitlines()` had split at a lone CR as well.
    """
    return list(enumerate(strip_comments(lexical.read(path)).split("\n"), 1))


def src_files(tree):
    """Every `.npk` under `<tree>/src/`, repo-relative, sorted."""
    root = os.path.join(tree, "src")
    out = []
    for dirpath, dirs, names in os.walk(root):
        dirs[:] = sorted(dirs)
        for n in sorted(names):
            if n.endswith(".npk"):
                out.append(os.path.relpath(os.path.join(dirpath, n), tree)
                           .replace(os.sep, "/"))
    return sorted(out)


def module_of(rel):
    """The layer a `src/` file belongs to: its directory, or `lib` for the root.

    `src/lib.npk` -> `lib`; `src/cal/cal.npk` -> `cal`. B-14 makes a file's
    `mod:` name its basename, but the LAYER is the directory -- `cal/` will hold
    more than one file and they are all in the same layer.
    """
    parts = rel.split("/")
    if len(parts) == 2:
        return "lib"
    return parts[1]


# ---------------------------------------------------------------------------
# the result shape
# ---------------------------------------------------------------------------

class Result:
    """One check's outcome: a headline that always carries a denominator, the
    problems (which fail the run) and the reports (which do not)."""

    def __init__(self, name, headline, problems=None, reports=None):
        self.name = name
        self.headline = headline
        self.problems = list(problems or ())
        self.reports = list(reports or ())

    @property
    def ok(self):
        return not self.problems


# ---------------------------------------------------------------------------
# check_layering -- BUILD.md B-17
# ---------------------------------------------------------------------------

# B-17's diagram as a partial order. `core` is the base; each layer may import
# strictly below itself. `host` is NOT in the chain: it may reach span, zone,
# cal and core -- `span` since cycle 0.3.0 (TM-247), because `Instant`'s and
# `Timestamp`'s fields are sealed and only `span`'s constructors build them --
# and NOTHING may reach IT except `src/lib.npk` -- which is `SAFETY.md`
# §3's purity boundary expressed as a layering rule, and the reason this check
# and `check_host_isolation` are two checks rather than one. They fail on
# different things: an `import` of host, and a mention of a `host_` name.
LAYER = {"core": 0, "cal": 1, "span": 2, "zone": 3, "fmt": 4}
HOST_MAY_IMPORT = {"span", "zone", "cal", "core"}

# THE DOUBLE'S IMPORTS (cycle 0.3.3, TM-260). `tests/double/` holds the test
# host -- the seam a clock-dependent function takes, the machine's `host`
# behind it and the double beside it, `HOST.md` H-9 and H-10 as cycle 0.3.3
# reads them -- and it stands in for `host`, so its imports are read as
# `host`'s are: B-17's `host` row, and `host` itself, whose types the seam's
# readings return and whose functions the machine's side calls. Or another
# file of the double. Nothing else: not `fmt`, not the umbrella, which
# re-exports every layer, and no file of `tests/` outside the directory -- a
# unit or a fixture is no part of the double. Cycles 0.3.0's and 0.3.2's
# hand-on, "`check_layering` reads its imports as it reads `host`'s".
DOUBLE_DIR = "tests/double"
DOUBLE_MAY_IMPORT = HOST_MAY_IMPORT | {"host"}


def double_files(tree):
    """Every `.npk` under `<tree>/tests/double/`, repo-relative, sorted -- the
    test host's (TM-260), which `check_layering` reads beside `src/`."""
    root = os.path.join(tree, *DOUBLE_DIR.split("/"))
    out = []
    for dirpath, dirs, names in os.walk(root):
        dirs[:] = sorted(dirs)
        for n in sorted(names):
            if n.endswith(".npk"):
                out.append(os.path.relpath(os.path.join(dirpath, n), tree)
                           .replace(os.sep, "/"))
    return sorted(out)


def check_layering(tree, **_):
    """`BUILD.md` §6's diagram against `src/` -- its EDGES and its NODES.

    THE WALK IS `build.reachable_sources` AND `build.imports_of`, the ones the
    build already uses. A second walker would diverge from the first, and the
    interesting case is exactly where a naive one goes wrong: a `use` cycle is
    LEGAL in this language (D-086) and is still a decomposition mistake, so the
    walk carries a seen-set rather than assuming a tree.

    THE NODE HALF ARRIVED AT CYCLE 0.0.6 AND IT IS A REPAIR (TM-142). Cycle
    0.0.1's acceptance list carried a TICKED item saying `run.py` "asserts the
    count is at least 7, because a directory whose placeholder was deleted
    rather than replaced is invisible to the sweep". No such assertion was in
    the tree: 0.0.2 replaced `run.py` rather than extending it and the
    minimum went with the old file, so the stated failure mode was live for
    four subcycles inside a ticked box. A magic minimum would have been the
    wrong repair anyway -- it goes stale the moment a directory is added --
    so the rule is the one the sentence was really about: EVERY LAYER B-17
    NAMES HAS AT LEAST ONE MODULE. A deleted placeholder is then a named
    failure and not a smaller denominator.

    AND THE DOUBLE'S IMPORTS, SINCE CYCLE 0.3.3 (TM-260). Every `.npk` under
    `tests/double/` is read by the same walk, and each `use` is held to
    `DOUBLE_MAY_IMPORT` -- what `host` may import, and `host` -- or to another
    file of the double. It is the one directory of `tests/` this check reads,
    because the double is the one module there that stands in for one of
    `src/`'s; a unit imports what it tests, the umbrella among them, and has no
    layer. The directory may be empty, and the headline counts what it read.
    """
    files = src_files(tree)
    problems, edges = [], 0
    for rel in files:
        here = module_of(rel)
        abs_path = os.path.join(tree, rel)
        for imp in build_mod.imports_of(abs_path):
            edges += 1
            target = os.path.normpath(
                os.path.join(os.path.dirname(rel), imp)).replace(os.sep, "/")
            if not target.startswith("src/"):
                problems.append(
                    "%s imports `%s`, which leaves `src/`. `ntime` depends on "
                    "the language, its prelude and nothing else (B-10, "
                    "TM-027); an import that escapes the tree is a dependency "
                    "however it is spelled." % (rel, imp))
                continue
            there = module_of(target)
            if here == there:
                continue                      # within a layer: always fine
            if here == "lib":
                continue                      # the umbrella re-exports anything
            if there == "host":
                problems.append(
                    "%s imports `%s` (layer `host`). NOTHING imports `host` "
                    "except `src/lib.npk` and an application (B-17). That is "
                    "`SAFETY.md` §3's purity boundary written as a layering "
                    "rule: the impure module is a leaf, so a pure module "
                    "cannot acquire a clock by transitive import."
                    % (rel, imp))
                continue
            if here == "host":
                if there not in HOST_MAY_IMPORT:
                    problems.append(
                        "%s imports `%s` (layer `%s`). `host` may import "
                        "%s and nothing else (B-17)."
                        % (rel, imp, there,
                           ", ".join(sorted(HOST_MAY_IMPORT))))
                continue
            if here not in LAYER:
                problems.append(
                    "%s is in layer `%s`, which B-17's diagram does not name. "
                    "A new layer is a decision, not a directory." % (rel, here))
                continue
            if there not in LAYER:
                problems.append(
                    "%s imports `%s`, whose layer `%s` B-17's diagram does not "
                    "name." % (rel, imp, there))
                continue
            if LAYER[there] >= LAYER[here]:
                problems.append(
                    "%s (layer `%s`) imports `%s` (layer `%s`). B-17's arrows "
                    "point one way -- fmt -> zone -> span -> cal -> core -- and "
                    "`ntime`'s layers are acyclic. A `use` cycle is legal in "
                    "the language (D-086) and is still a decomposition mistake."
                    % (rel, here, imp, there))

    # THE NODES. Every layer B-17 names, plus `host`, must hold a module.
    present = set(module_of(rel) for rel in files)
    for layer in sorted(set(LAYER) | {"host"}):
        if layer not in present:
            problems.append(
                "`src/%s/` holds no `.npk`. B-17's diagram names the layer, so "
                "the diagram and the tree disagree -- and a directory whose "
                "placeholder was DELETED rather than replaced is invisible to "
                "every sweep that counts files, which is why this is an "
                "assertion and not a denominator." % layer)

    # THE DOUBLE (TM-260): its imports read as `host`'s, by the same walk.
    doubles, double_edges = double_files(tree), 0
    for rel in doubles:
        for imp in build_mod.imports_of(os.path.join(tree, rel)):
            double_edges += 1
            target = os.path.normpath(
                os.path.join(os.path.dirname(rel), imp)).replace(os.sep, "/")
            if target.startswith(DOUBLE_DIR + "/"):
                continue                      # another file of the double
            there = module_of(target) if target.startswith("src/") else None
            if there not in DOUBLE_MAY_IMPORT:
                problems.append(
                    "%s imports `%s`%s. The double stands in for `host`, so it "
                    "imports what `host` may -- %s -- and `host` itself, and "
                    "nothing else (B-17, TM-260): not `fmt`, not the umbrella, "
                    "and no file of `tests/` outside `%s/`."
                    % (rel, imp,
                       " (layer `%s`)" % there if there else
                       ", which is neither `src/` nor the double",
                       ", ".join(sorted(HOST_MAY_IMPORT)), DOUBLE_DIR))

    # The umbrella's reach, reported rather than asserted. It is 12 since cycle
    # 0.6, whose lookup imports the zone tables and their rows, 10 from cycle 0.5, and was 8 from
    # 0.4.0 -- `src/lib.npk`, the three `src/core/` modules, `src/cal/cal.npk`,
    # `src/span/span.npk`, `src/fmt/fmt.npk` and `src/host/host.npk`; 7 from
    # cycle 0.3.0 until `fmt` had a body, 6 from cycle 0.2.0 until
    # `host` had a body, 5 from cycle 0.1.0 until `span` had one -- and
    # `core.npk`'s layer note (and, until cycle 0.5, `zone`'s placeholder) is
    # reached by no root at all,
    # which is exactly why the `parse` stage roots every file in the tree rather
    # than trusting the module graph. (It said "4 today" and "five remaining"
    # until cycle 0.1.5, cycle 0.0.4's numbers.)
    reached = build_mod.reachable_sources(os.path.join(tree, "src", "lib.npk"))
    headline = ("%d `use` edge(s) over %d file(s) in src/; %d of %d layer(s) "
                "present; the umbrella reaches %d file(s); the double: %d "
                "edge(s) over %d file(s) in %s/"
                % (edges, len(files), len(present & (set(LAYER) | {"host"})),
                   len(set(LAYER) | {"host"}), len(reached), double_edges,
                   len(doubles), DOUBLE_DIR))
    if not files:
        problems.append("check_layering opened 0 files under src/. A check "
                        "with an empty denominator reports green while "
                        "checking nothing (V-1b).")
    return Result("check_layering", headline, problems)


# ---------------------------------------------------------------------------
# check_error_budget -- SAFETY.md §2
# ---------------------------------------------------------------------------

# A declaration, wherever it starts and however it is spaced (TM-200): `error`
# and its `:` may stand on two lines, and a declaration may follow another on
# one. Matched over `blank_code`, so a literal holding `error:` is not one.
_ERROR_DECL = re.compile(r"(?<![A-Za-z0-9_.])(pub%s+)?error%s*:%s*"
                         r"([A-Za-z_][A-Za-z0-9_]*)" % (_W, _W, _W))
# `SAFETY.md` §2's table rows: `| `ETimeValue` | raised when ... |`
_BUDGET_ROW = re.compile(r"^\|\s*`(E[A-Za-z][A-Za-z0-9_]*)`\s*\|")
# And S-4's, in the same section: `| `ntime/cal.npk` | `ETimeValue` | ... |` --
# the module that DECLARES each identity (cycle 0.1.5, TM-203). A row whose
# second cell is not one identity in backticks (`—`, `— (raises `cal`'s)`)
# declares nothing.
_MODULE_ROW = re.compile(r"^\|\s*`ntime/([a-z_]+)\.npk`[^|]*\|\s*"
                         r"`(E[A-Za-z][A-Za-z0-9_]*)`\s*\|")


def budget_from_spec(tree):
    """The identity names `SAFETY.md` §2's table declares. READ, never written.

    The whole point of this family is to diff the library against the document,
    so the document is parsed rather than transcribed. A transcription is the
    next stale copy, and S-2 makes the ceiling a decision -- so the ceiling has
    to come from where the decision is recorded.
    """
    rows = _spec_rows(tree)
    return None if rows is None else rows[0]


def budget_modules_from_spec(tree):
    """`{identity: module}` from S-4's table, the column that says which module
    DECLARES each budgeted identity (TM-203). READ, never written, for the
    reason `budget_from_spec` gives."""
    rows = _spec_rows(tree)
    return None if rows is None else rows[1]


def _spec_rows(tree):
    """`(names, {name: module})` from `SAFETY.md` §2, or None if it is gone."""
    path = os.path.join(tree, "meta", "specs", "SAFETY.md")
    if not os.path.isfile(path):
        # NOT A TRACEBACK. A check whose document is missing has a finding to
        # report -- "the thing I diff against is gone" -- and a stack trace is
        # the one shape that is neither a pass nor a legible failure.
        return None
    names, owners, in_section = [], {}, False
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if line.startswith("## "):
                in_section = line.startswith("## 2.")
                continue
            if not in_section:
                continue
            m = _BUDGET_ROW.match(line)
            if m and m.group(1) not in names:
                names.append(m.group(1))
            m = _MODULE_ROW.match(line)
            if m:
                owners.setdefault(m.group(2), m.group(1))
    return names, owners


def check_error_budget(tree, **_):
    """`error:` declarations, public AND private, against `SAFETY.md` §2's
    table (the pattern has matched both since TM-203; this line said
    "Public" until cycle 0.2.0a, TM-213).

    THE UNIT IS THE COMPILER'S: A MODULE-QUALIFIED IDENTITY (cycle 0.1.5's
    audit, C2; TM-203). `NITPICK-REACH-003` names an identity by the module
    that declares it -- two modules that each declare `pub error:ETimeValue`
    and fail with it owe a consumer `moda.ETimeValue` AND `modb.ETimeValue`,
    two arms, measured at compiler `c970483` and at `c3bdae2`. Until the close's
    second half this check keyed its count by the bare NAME, so that pair read
    as one identity against a budget of three, and the only guard the budget
    has passed a second arm in silence. The module is the file's own name --
    `mod:` is its basename (D-248), which is what REACH qualifies with.

    FOUR ASSERTIONS AND ONE REPORT, and the split is deliberate.

      FAILS on an identity the table does not name; on a budgeted name declared
      in more than one module; on a budgeted name declared in a module other
      than the one S-4's table names for it; and on the count of qualified
      identities exceeding the ceiling. S-2 makes a fourth identity a recorded
      decision AND a major version (TM-013), so it must not be possible to
      acquire one by writing a line of code -- and a second module's copy of a
      budgeted name IS a fourth identity to every consumer.

      REPORTS the identities the table names and the library has not declared
      yet -- none since cycle 0.6 declared `ETimeZone` in `zone` (one from cycle 0.4.2,
      which declared `ETimeParse` in `fmt`; two from cycle 0.1.0, which declared
      `ETimeValue` in `cal`). Failing on it would make the check red until that cycle, and a red
      that means "not written yet" is a red people learn to ignore. (Until cycle
      0.1.5 this said "Today that is all three, because no module computes
      anything", and the report below said "no module raises anything before
      cycle 0.1" on every run since then.)
    """
    named = budget_from_spec(tree)
    owners = budget_modules_from_spec(tree) or {}
    files = src_files(tree)
    if named is None:
        return Result(
            "check_error_budget",
            "not run: meta/specs/SAFETY.md is not in this tree",
            ["`meta/specs/SAFETY.md` is missing, and this check DIFFS AGAINST "
             "IT rather than against a copy of its table. Without the document "
             "there is no budget to hold the tree to, and reporting green "
             "would be reporting that a check ran when it did not."])
    # `(module, name)` -> the sites that declare it.
    declared, problems = {}, []
    for rel in files:
        mod = os.path.basename(rel)[:-4]
        code = blank_code(lexical.read(os.path.join(tree, rel)))
        for m in _ERROR_DECL.finditer(code):
            declared.setdefault((mod, m.group(2)), []).append(
                "%s:%d" % (rel, _line(code, m.start())))
    by_name = {}
    for mod, name in sorted(declared):
        by_name.setdefault(name, []).append(mod)

    for name in sorted(by_name):
        mods = by_name[name]
        sites = [s for mod in mods for s in declared[(mod, name)]]
        if name not in named:
            problems.append(
                "`error:%s` is declared at %s and `SAFETY.md` §2's table does "
                "not name it. The budget is THREE (%s) and three is a ceiling "
                "(S-2): a fourth identity is a new mandatory `failsafe` arm in "
                "every consuming program, which REACH-002 enforces, so it is a "
                "recorded decision and a MAJOR version (TM-013) -- never a "
                "line of code."
                % (name, ", ".join(sites), ", ".join(named)))
        elif len(mods) > 1:
            problems.append(
                "`error:%s` is declared in %d modules -- %s -- at %s. The "
                "compiler counts MODULE-QUALIFIED identities (TM-203): each "
                "copy is its own arm in every consuming program, so a budgeted "
                "name declared twice is a fourth identity reached by a line of "
                "code, which S-2 forbids."
                % (name, len(mods), ", ".join("%s.%s" % (m, name) for m in mods),
                   ", ".join(sites)))
        elif name in owners and mods[0] != owners[name]:
            problems.append(
                "`error:%s` is declared in module `%s` (%s), and `SAFETY.md` "
                "S-4's table names module `%s` for it. A consumer's `failsafe` "
                "names `%s.%s`, so the module IS the identity (TM-203): moving "
                "one is a decision that amends S-4, never a line of code."
                % (name, mods[0], ", ".join(sites), owners[name], owners[name],
                   name))
    if len(declared) > len(named):
        problems.append(
            "%d error identities are declared, each qualified by its module as "
            "the compiler counts them, and `SAFETY.md` §2's table names %d."
            % (len(declared), len(named)))

    missing = [n for n in named if n not in by_name]
    reports = []
    if missing:
        reports.append(
            "%d of %d budgeted identities are not declared yet (%s) -- "
            "expected: each arrives with the module `SAFETY.md` S-4's table "
            "names for it, which this check holds it to."
            % (len(missing), len(named),
               ", ".join("%s.%s" % (owners[n], n) if n in owners else n
                         for n in missing)))
    headline = ("%d identit(y|ies) declared over %d file(s) in src/ (%s), "
                "against a budget of %d"
                % (len(declared), len(files),
                   ", ".join("%s.%s" % k for k in sorted(declared)) or "none",
                   len(named)))
    if not named:
        problems.append("`SAFETY.md` §2's table parsed to 0 identities. The "
                        "check reads the document rather than a copy, so an "
                        "empty parse means the document moved and this check "
                        "is now checking nothing (V-1b).")
    unowned = [n for n in named if n not in owners]
    if unowned:
        problems.append("`SAFETY.md` S-4's table names no module for %s, so "
                        "the module that may declare it is not stated and this "
                        "check cannot hold it to one (TM-203). The table is "
                        "read rather than copied, so a row missing from it is "
                        "the document moving (V-1b)." % ", ".join(unowned))
    return Result("check_error_budget", headline, problems, reports)


# ---------------------------------------------------------------------------
# check_constants_named -- TESTING.md §2
# ---------------------------------------------------------------------------

# THE OWNER MAP IS THE SPECIFICATIONS' AND NOT THIS FILE'S OPINION. `SAFETY.md`
# S-16 names the numbers the calendar algorithms divide by, and `CALENDAR.md` §4
# is where 146097 and 719468 appear in Hinnant's civil-from-days, so those two
# are `cal`'s. 86400 IS `core`'S ALONE SINCE CYCLE 0.2.2 (TM-223), AND
# 1000000000 SINCE CYCLE 0.2.3a (TM-232), by the same reasoning: `cal` reads
# it by name, `NTIME_NANOS_PER_SEC`, and so does `span`, so the one copy is
# `src/core/limits.npk`'s -- and it moved only once this check read a
# literal in every spelling, so that `1_000_000_000i64` is a copy too.
# For 86400:
# `cal` works in days and never spelled it, and the first code to divide by it,
# `span`'s conversions between a `Timestamp` and a civil reading, reads it by
# name, `NTIME_SECS_PER_DAY` -- so the one copy is `src/core/limits.npk`'s, and
# a literal anywhere else in `src/` is a second. S-16 and this map moved
# together, in one commit, as this comment said they must when a second module
# wanted the number: the whole contract of this check family is that it fails
# when the tree and the document disagree, and the fix is whichever of the two
# is wrong. (Until cycle 0.2.2 all four were `cal`'s, "as the documents stand
# TODAY"; until cycle 0.2.3a 1000000000 was, "until cycle 0.2.3's nanosecond
# arithmetic decides where it lives".)
#
# KEYED BY VALUE SINCE CYCLE 0.2.3a (TM-231): a literal is held to the map by
# what the compiler reads it as, never by its digits -- `15180hexi64` is 86 400,
# and `86400hexi64` is 549 888 and no owned number at all. (Until then the keys
# were the decimal digit strings, and `_NUMBER` below read only those.)
CONSTANT_OWNER = {
    146097: "cal",          # days in 400 Gregorian years -- CALENDAR.md §4
    719468: "cal",          # the 0000-03-01 era shift  -- CALENDAR.md §4
    86400: "core",          # seconds per day, read by name -- S-16, TM-223
    1000000000: "core",     # nanoseconds per second, by name -- S-16, TM-232
}

# AN OWNER IS A PLACE, AND `core`'S PLACE IS ONE FILE (cycle 0.2.4a, the cycle
# audit's C3). S-16 and the decisions that moved 86 400 and 1 000 000 000 say
# the one copy is `src/core/limits.npk`'s; the check let a copy stand anywhere
# in `core` -- the module -- so `86400i64` planted in `src/core/bytes.npk` was
# silent while the same literal in `span` was a finding, measured. A `core`
# number is now `limits.npk`'s alone, where it is named; a `cal` number is
# `src/cal/`'s, where Hinnant's algorithm spells it. (Until then:
# `if mod not in (owner, "core")`.)
OWNER_PLACE = {"core": "src/core/limits.npk", "cal": "src/cal/"}

# B-15: constants are SCREAMING_SNAKE. A *bound* is the subset this rule is
# about -- `limits.npk` exists so that every named bound is in one file with the
# specification rule that set it beside it (0.0.4's checklist).
_BOUND_DECL = re.compile(
    r"(?<![A-Za-z0-9_.])(?:pub%s+)?fixed%s+[A-Za-z_][A-Za-z0-9_<>\[\]]*%s*:%s*"
    r"([A-Z][A-Z0-9_]*(?:_MAX|_MIN|_LIMIT|_BOUND))\b" % (_W, _W, _W, _W))

# A BOUND IS ALSO ITS VALUE (cycle 0.2.4a, the cycle audit's C8). `TESTING.md`
# §2 says "no bound outside `src/core/limits.npk`", and until this cycle the
# check read that as "no bound DECLARED outside": `timestamp_of` comparing
# against `253402300799i64` in place of `NTIME_SECS_MAX` was 0 findings,
# measured. So the VALUE of every bound `limits.npk` declares -- its
# initializer, evaluated: the folded `NTIME_DURATION_NS_MIN` is -2^63, never its
# `0` and `1` -- is `limits.npk`'s, and a literal of that value anywhere else in
# `src/`, negated or not, in any spelling the lexer reads, is a finding. BUT
# NOT A SMALL ONE: the values that are structure as often as policy -- a bit
# width, a byte, an alignment -- are `nitpick-regex`'s `_SMALL` set (its
# RX-062), the same list, so the two libraries agree on what "small" means; a
# bound whose value is one of them is read by name by review, and the headline
# names it. Today that is `NTIME_PARSE_MAX`'s 128 alone.
_SMALL = frozenset((0, 1, 2, 3, 4, 7, 8, 15, 16, 24, 31, 32, 63, 64, 100, 127,
                    128, 255, 256))
_BOUND_INIT = re.compile(_W + r"*=([^;]*);")


def _evaluate(expr):
    """The value of a `fixed` initializer of literals, parentheses, `+`, `-`
    and `*` -- the folded shape `limits.npk` writes for `int64`'s minimum,
    which has no literal (the compiler's D-148) -- or None for anything else."""
    import ast
    out, i = [], 0
    for at, tok, value in literals(expr):
        if value is None:
            return None
        out.append(expr[i:at])
        out.append(str(value))
        i = at + len(tok)
    out.append(expr[i:])
    text = "".join(out)
    if re.search(r"[^0-9()+\-* \t\r\n]", text):
        return None
    try:
        tree = ast.parse(text.strip(), mode="eval")
    except SyntaxError:
        return None
    ok = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant, ast.Add,
          ast.Sub, ast.Mult, ast.USub, ast.UAdd)
    if not all(isinstance(n, ok) for n in ast.walk(tree)):
        return None
    return eval(compile(tree, "<bound>", "eval"))


_NAMED_DECL = re.compile(
    r"(?<![A-Za-z0-9_.])(?:pub%s+)?fixed%s+[A-Za-z_][A-Za-z0-9_<>\[\]]*%s*:%s*"
    r"([A-Z][A-Z0-9_]*)\b" % (_W, _W, _W, _W))


def limits_names(tree):
    """`(names, held, small, unread)` for `src/core/limits.npk`: `names` maps
    the absolute value of every named constant it declares to its first name;
    `held` maps the absolute value of each of its BOUNDS (`_BOUND_DECL`) to
    every bound that has it, in the file's order -- `NTIME_YEAR_MIN` and
    `NTIME_YEAR_MAX` share 9999, negated, and a literal 9999 is either -- but
    for those whose value is in `_SMALL`, which `small` lists; `unread` lists
    the bounds whose initializer is not literals joined by `+`, `-`, `*` and
    parentheses. A tree without the file has none of them."""
    path = os.path.join(tree, "src", "core", "limits.npk")
    if not os.path.isfile(path):
        return {}, {}, [], []
    text = lexical.read(path)
    code = blank_code(text)
    bounds = {m.group(1) for m in _BOUND_DECL.finditer(code)}
    names, held, small, unread = {}, {}, [], []
    for m in _NAMED_DECL.finditer(code):
        name = m.group(1)
        init = _BOUND_INIT.match(code, m.end())
        # The initializer's TEXT, literals and all, at the blanked span.
        value = None if init is None else _evaluate(text[init.start(1):init.end(1)])
        if value is None:
            if name in bounds:
                unread.append(name)
            continue
        names.setdefault(abs(value), name)
        if name not in bounds:
            continue
        if abs(value) in _SMALL:
            small.append(name)
        else:
            held.setdefault(abs(value), []).append(name)
    return names, held, small, unread

# A NUMERIC LITERAL AS THE COMPILER'S LEXER READS ONE -- cycle 0.2.3a, TM-231.
# Read at `5fbaf4a` with `git show` -- and again at `7e91730`, cycle 0.3.2a
# (TM-259), where `num_scan` reads the same and `lexer_next`'s integer path
# keeps a refused literal a token: `src/frontend/lexer.npk`'s `lexer_next`,
# `src/frontend/numeric.npk`'s `num_scan`, `src/frontend/num_width.npk`'s
# `num_width_of`, and `LEXICAL_REFERENCE.md` §6.2. A token that begins with a
# decimal digit -- which no identifier does, the compiler's D-147 -- runs on
# through letters, digits and `_`; a `.` with a digit after it makes it a
# float, which runs on through the same, and through one sign. An integer's
# VALUE is `num_scan`'s: the longest width suffix stripped (`num_width_of`'s
# thirty-seven, longest first), then a base suffix (`hex`, `bin`, `oct`, `ter`,
# `tri`, `non`, then `t` and `n`), every `_` dropped wherever it stands -- two
# together, or one before the width -- and the digits read in the base, the
# balanced ones with their negative digits: `T` or `t` for -1 in ternary,
# `a` ... `d` for -1 ... -4 in nonary. A character literal's value is its code
# point, the lexer's `CharLit` payload, and a widening makes it an integer
# (`'\u{15180}' => int64` is 86 400, measured at the pin), so it is read too.
# (AND AGAIN AT `2e1cb4a`, cycle 0.4.0a, TM-265: `num_scan` and `lexer_next`
# refuse a digit run that ends in `_` -- `10_`, `1_i32`, and one before the
# width, `86400_i64` -- `NITPICK-LEX-003`, the compiler's DEF-190, landing
# 135, and read every other spelling as before. This reader still drops such
# a `_`, so it reads a numeral only a refused file can hold; part E's third
# half asks both about every spelling the compiler accepts.)
# (AND AGAIN AT `934cb5c2`, 2026-12-19, the re-pin from `84f79d41`: `lexer.npk`, `numeric.npk`,
# `num_width.npk` and `LEXICAL_REFERENCE.md` are unchanged between `84f79d41` and `934cb5c2`:
# `git --no-optional-locks -C <compiler> diff --stat 84f79d41 934cb5c2 -- src/frontend/lexer.npk
# src/frontend/numeric.npk src/frontend/num_width.npk meta/specs/LEXICAL_REFERENCE.md` prints
# nothing, so this reader reads what it read.)
# (AND AGAIN AT `f3143f65`, 2026-12-24, the re-pin from `934cb5c2`: the same four files are unchanged
# between `934cb5c2` and `f3143f65`: the same `diff --stat` over `934cb5c2 f3143f65` prints nothing.)
# (AND AGAIN AT `374cc0bb`, 2026-12-31, cycle 0.4.0c: the same four files are unchanged between
# `f3143f65` and `374cc0bb`: the same `diff --stat` over `f3143f65 374cc0bb` prints nothing.)
#
# WHY, MEASURED AT CYCLE 0.2.3a's PLANNING. The pattern below the line read a
# literal as four or more DECIMAL digits not after a letter, a digit, `_` or
# `.`, and compared the digits as text. Planted in `src/span/span.npk` one at a
# time, sixteen spellings the pinned compiler reads as 86 400 or 1 000 000 000
# passed it -- `86_400i64` and `1_000_000_000i64`, `86__400i64`, a leading zero,
# hex, binary, octal, both balanced bases, a character literal, and a bound
# after `..` or `...`, which its look-behind on `.` hid -- while `86400hexi64`,
# which is 549 888, and the string `"86400"` were each a finding. The self-check
# plants each class, and part E asks the pinned compiler about every spelling
# in one program, so a re-pin that moves the numeric scan is a red run.
# (`_NUMBER = re.compile(r"(?<![0-9A-Za-z_.])(\d{4,})(?![0-9])")` until then.)
#
# A FLOAT is read by its extent and not evaluated: no float is written in this
# library, and a float's value is the compiler's const evaluator's, from its
# text. One in `src/` is reported by its text, never passed -- a spelling this
# reader cannot read is a spelling it cannot clear -- and so is a token that is
# no literal the lexer accepts (`0xFF` is `NITPICK-LEX-003`, "digit is not valid
# for this base").
_WIDTHS = frozenset((
    "i8", "u8", "f32", "f64", "i16", "i32", "i64", "u16", "u32", "u64", "f128",
    "i128", "i256", "i512", "tbb8", "u128", "u256", "u512", "char8", "i1024",
    "i2048", "i4096", "tbb16", "tbb32", "tbb64", "tfp32", "tfp64", "u1024",
    "u2048", "u4096", "char16", "char32", "dim256", "tbb128", "tbb256",
    "tfp128", "tfp256"))
_BASES = (("hex", 16), ("bin", 2), ("oct", 8), ("ter", 3), ("tri", 3),
          ("non", 9), ("t", 3), ("n", 9))
_IDENT_PART = frozenset("0123456789abcdefghijklmnopqrstuvwxyz"
                        "ABCDEFGHIJKLMNOPQRSTUVWXYZ_")
_DIGIT = {c: i for i, c in enumerate("0123456789abcdef")}
_DIGIT.update({c: i for i, c in enumerate("0123456789ABCDEF")})
_BALANCED = {3: {"0": 0, "1": 1, "T": -1, "t": -1},
             9: {"0": 0, "1": 1, "2": 2, "3": 3, "4": 4, "a": -1, "b": -2,
                 "c": -3, "d": -4, "A": -1, "B": -2, "C": -3, "D": -4}}


def literal_value(tok):
    """The value of the integer literal `tok` as `num_scan` reads it, or None
    for a token the lexer would refuse."""
    width = 0
    for n in range(6, 1, -1):                 # `strip_type_suffix`: longest first,
        if len(tok) > n and tok[-n:] in _WIDTHS:   # and something left before it
            width = n
            break
    body = tok[:len(tok) - width]
    base, digits = 10, body
    for sfx, b in _BASES:                     # `strip_base_suffix`'s order
        if body.endswith(sfx):
            base, digits = b, body[:-len(sfx)]
            break
    value, seen = 0, False
    for c in digits:
        if c == "_":
            continue                          # `_` is ignored wherever it stands
        d = _BALANCED[base].get(c) if base in _BALANCED else _DIGIT.get(c)
        if d is None or (base not in _BALANCED and d >= base):
            return None                       # a bad digit: `NITPICK-LEX-003`
        value, seen = value * base + d, True
    return value if seen else None


def _char_value(text):
    """A character literal's code point, as the lexer reads it -- `'x'`, one
    code point in UTF-8, or one escape -- or None."""
    body = text[1:-1] if len(text) >= 3 and text.endswith("'") else ""
    if body.startswith("\\"):
        r = lexical._escape(body, 0)
        return r[0] if r and r[1] == len(body) else None
    try:
        cp = body.encode("latin-1").decode("utf-8")
    except UnicodeDecodeError:
        return None
    return ord(cp) if len(cp) == 1 else None


def literals(text):
    """Every numeric literal in a file's text as the compiler's lexer reads it:
    `[(offset, token, value)]` in the order they stand, `value` None for one
    this reader does not evaluate -- a float, or a token the lexer refuses.
    `text` is what `lexical.read` returns; comments and every other literal are
    blanked first, so a number in prose or in a string's text is nothing, as it
    is to the compiler."""
    sp = lexical.spans(text)
    code = lexical.blank(text, sp)
    out, n, i = [], len(code), 0
    while i < n:
        c = code[i]
        if c not in _IDENT_PART or (i and code[i - 1] in _IDENT_PART):
            i += 1
            continue
        j = i
        while j < n and code[j] in _IDENT_PART:
            j += 1
        if "0" <= c <= "9":
            if j + 1 < n and code[j] == "." and "0" <= code[j + 1] <= "9":
                j += 1                        # a float: `lexer_next`'s extent
                while j < n and code[j] in _IDENT_PART:
                    j += 1
                if j < n and code[j] in "+-":
                    j += 1
                    while j < n and code[j] in _IDENT_PART:
                        j += 1
                out.append((i, code[i:j], None))
            else:
                out.append((i, code[i:j], literal_value(code[i:j])))
        i = j
    for kind, s, e in sp:
        if kind == "char":
            out.append((s, text[s:e], _char_value(text[s:e])))
    return sorted(out)


# THE LAYOUT POOL'S BOUND IS HELD HERE (cycle 0.4.0). `src/fmt/fmt.npk`'s
# `layout_lit` makes two narrowings, a literal's length to `uint8` and its
# entry's offset in the pool to `uint16`, and `=>!` truncates in silence
# (TM-105). Both are safe only through `NTIME_PARSE_MAX`: a layout holds at
# most that many parts, and an entry is at most that many bytes and one more,
# so the pool ends at or before N * (N + 1). Both limits are written, because
# each names the narrowing it protects; for a whole number N of at least 1
# they are one bound, 255.
POOL_BOUND = "NTIME_PARSE_MAX"
POOL_LENGTH_MAX = 255           # a literal's length is stored as `uint8`
POOL_OFFSET_MAX = 65535         # a `Literal`'s offset is a `uint16`


def limits_value(tree, name):
    """The value `src/core/limits.npk` declares for `name`, or None when it
    declares none or one `_evaluate` cannot read."""
    path = os.path.join(tree, "src", "core", "limits.npk")
    if not os.path.isfile(path):
        return None
    text = lexical.read(path)
    code = blank_code(text)
    for m in _NAMED_DECL.finditer(code):
        if m.group(1) == name:
            init = _BOUND_INIT.match(code, m.end())
            return (None if init is None
                    else _evaluate(text[init.start(1):init.end(1)]))
    return None


def _pool_problems(tree, limits_rel):
    """`(problems, note)`: the pool's bound held to its two narrowings, and
    the headline's words for it."""
    value = limits_value(tree, POOL_BOUND)
    if value is None:
        # An initializer the check cannot read is the caller's finding.
        return [], "no `%s` value to hold the layout pool to" % POOL_BOUND
    problems, ends = [], value * (value + 1)
    if value > POOL_LENGTH_MAX:
        problems.append(
            "%s declares `%s` as %d, and `layout_lit` stores a literal's "
            "length as one `uint8`: past %d the length is truncated in "
            "silence (TM-105). Lower the bound, or widen the pool's length "
            "byte by a decision." % (limits_rel, POOL_BOUND, value,
                                     POOL_LENGTH_MAX))
    if ends > POOL_OFFSET_MAX:
        problems.append(
            "%s declares `%s` as %d, so a layout's pool can end at %d, and a "
            "`Literal`'s offset is a `uint16`: past %d it is truncated in "
            "silence (TM-105). Lower the bound, or widen the offset by a "
            "decision." % (limits_rel, POOL_BOUND, value, ends,
                           POOL_OFFSET_MAX))
    return problems, "the layout pool ends by %d of %d" % (ends, POOL_OFFSET_MAX)


def check_constants_named(tree, **_):
    """No bound outside `src/core/limits.npk` -- declared there, and spelled
    nowhere else by its value; no magic number outside its owner's place.

    The four numbers are the ones a date library gets wrong by copying: 146097
    and 719468 are Hinnant's era constants, 86400 is a day that is not always
    86400 seconds to a caller who has heard of leap seconds, and 1000000000 is
    the one that decides whether a nanosecond field is `uint32`. Each belongs to
    exactly one module, and a second copy is how two modules come to disagree.
    A copy is a literal whose VALUE is one of them, in whatever spelling the
    compiler reads (TM-231), negated or not. And `NTIME_PARSE_MAX` is held to
    the two narrowings a layout's pool rests on (`_pool_problems`).

    A GENERATED TABLE IS DATA AND IS NOT READ (cycle 0.5): a zone's rule can begin
    86 400 seconds after a midnight, and a name can be as long as a bound. It is a file
    `GENERATED` names whose generator is in the tree, so `check_tables_regenerate`
    holds its every byte, and the headline counts it.
    """
    data = {where + "/" + n for tool, where, names in GENERATED for n in names
            if os.path.isfile(os.path.join(tree, tool))}
    every = src_files(tree)
    files = [rel for rel in every if rel not in data]
    problems, hits, bounds, read = [], 0, 0, 0
    limits_rel = "src/core/limits.npk"
    names, held, small, unread = limits_names(tree)
    for name in unread:
        problems.append(
            "%s declares the bound `%s` with an initializer this check cannot "
            "evaluate, so its value cannot be held to the file (TESTING.md "
            "§2). Write it as integer literals joined by `+`, `-`, `*` and "
            "parentheses, as `NTIME_DURATION_NS_MIN` is: a bound the check "
            "cannot read is a bound it cannot clear." % (limits_rel, name))
    for rel in files:
        mod = module_of(rel)
        text = lexical.read(os.path.join(tree, rel))
        decls = blank_code(text)
        for m in _BOUND_DECL.finditer(decls):
            bounds += 1
            if rel != limits_rel:
                problems.append(
                    "%s:%d declares the bound `%s`. Every named bound "
                    "lives in `%s`, with the specification rule that set "
                    "it written beside it -- a bound in the module that "
                    "uses it is a bound nobody can review against the "
                    "range it is supposed to enforce."
                    % (rel, _line(decls, m.start()), m.group(1), limits_rel))
        for at, tok, value in literals(text):
            read += 1
            if value is None:
                problems.append(
                    "%s:%d holds `%s`, a literal this check does not read: a "
                    "float, or a token the compiler's lexer refuses. A "
                    "spelling it cannot read is a spelling it cannot clear "
                    "of being a copy of an owned number (TM-231)."
                    % (rel, _line(text, at), tok))
                continue
            if abs(value) in held and abs(value) not in CONSTANT_OWNER:
                if rel != limits_rel:
                    which = " or ".join("`%s`" % n for n in held[abs(value)])
                    problems.append(
                        "%s:%d spells %d%s, the value of the bound %s that "
                        "`%s` declares (TESTING.md §2: no bound outside it). "
                        "Import %s and read it by name: a bound written "
                        "inline is one nobody can review against the rule "
                        "that set it, and the next change to the range "
                        "misses it."
                        % (rel, _line(text, at), abs(value),
                           "" if tok == str(value) else " as `%s`" % tok,
                           which, limits_rel, which))
                continue
            if abs(value) not in CONSTANT_OWNER:
                continue
            hits += 1
            owner = CONSTANT_OWNER[abs(value)]
            place = OWNER_PLACE[owner]
            if rel == place or (place.endswith("/") and rel.startswith(place)):
                continue
            spelled = "" if tok == str(value) else " as `%s`" % tok
            if owner == "core" and abs(value) in names:
                fix = ("Import `%s` from `%s` and read it by name"
                       % (names[abs(value)], limits_rel))
            elif owner == "core":
                fix = "Name it in `%s` and import the name" % limits_rel
            else:
                fix = ("Do the arithmetic in `%s` and call it there, or move "
                       "the number's owner to `%s` by a decision, as 86 400's "
                       "moved (TM-223), and read it by name"
                       % (place, limits_rel))
            problems.append(
                "%s:%d spells the magic number %d%s, which belongs to module "
                "`%s` and is spelled in `%s` alone (SAFETY.md S-16, "
                "CALENDAR.md §4). %s: a second literal copy is how two "
                "modules come to disagree about a constant neither of them "
                "owns." % (rel, _line(text, at), abs(value), spelled, owner,
                           place, fix))
    pool, pool_note = _pool_problems(tree, limits_rel)
    problems += pool
    headline = ("%d bound declaration(s), %d bound value(s) held to %s "
                "(%d small, read by review%s), and %d owned-constant "
                "occurrence(s) over %d of %d file(s) in src/ (a generated table is "
                "data), %d literal(s) read; %s"
                % (bounds, len(held), limits_rel, len(small),
                   ": " + ", ".join(small) if small else "", hits,
                   len(files), len(every), read, pool_note))
    return Result("check_constants_named", headline, problems)


# ---------------------------------------------------------------------------
# check_literal_divisors -- CALENDAR.md C-11 (TM-163)
# ---------------------------------------------------------------------------

# C-11 is the CALENDAR's rule, so the scope is `src/cal/`. `SAFETY.md` S-16's
# library-wide rule admits a divisor PROVEN nonzero on the same path, which no
# text check can see; C-11 admits only a literal, which one can.
LITERAL_DIVISOR_SCOPE = "src/cal/"

# `/` and `%`, and with a trailing `=` the compound forms, which divide too.
_DIVIDE = re.compile(r"[/%]")
# THE ONE SPELLING C-11 ADMITS: a positive decimal integer with its width
# suffix, `400i64` -- this library's house spelling of every literal. Unsigned
# because a NEGATIVE divisor opens `MIN / -1` (D-007's other trap), and in the
# grammar `-4i64` is not a literal anyway: it is `-` applied to one. Anything
# else -- a name, an expression, `4` bare, `146_097i64`, a hex literal -- is a
# finding, including the legal nonzero spellings: the rule is a spelling a
# reader can check at a glance, and refusing is the safe direction.
_POSITIVE_LITERAL = re.compile(
    r"[1-9][0-9]*[iu](?:8|16|32|64|128)(?![A-Za-z0-9_])")
_ZERO_LITERAL = re.compile(r"0+(?:[iu](?:8|16|32|64|128))?(?![A-Za-z0-9_])")
# AND WHAT MAY NOT FOLLOW IT: an operator that binds TIGHTER than `/` (the
# compiler's `OP_REFERENCE.md` §0) takes the literal as ITS operand, so the
# divisor is no longer the literal. `256i64 =>! uint8` is 0. A cast (`=>!`,
# `=>`), a pipeline (`|>`, `<|`) and the postfix forms (`.`, `?.`, `(`, `[`).
# `=>!` is tried before `=>` so a finding names the operator actually there.
_TIGHTER_THAN_DIVIDE = re.compile(r"=>!|=>|\|>|<\||\?\.|[.(\[]")


def _skip_ws(text, i):
    while i < len(text) and text[i] in " \t\r\n":
        i += 1
    return i


def _operand_text(code, k, limit=40):
    """The divisor as written, for a finding: a balanced `( ... )` group, or
    the token run from `k`, cut at `limit` characters and at the line's end."""
    if k < len(code) and code[k] == "(":
        depth, j = 0, k
        while j < len(code) and j - k < limit and code[j] != "\n":
            if code[j] == "(":
                depth += 1
            elif code[j] == ")":
                depth -= 1
                if depth == 0:
                    return code[k:j + 1]
            j += 1
        return code[k:j].rstrip() + " ..."
    m = re.match(r"[-!~]*[A-Za-z0-9_.]+", code[k:k + limit])
    if m:
        return m.group(0)
    return code[k:k + 12].split("\n")[0].strip() or "nothing"


def check_literal_divisors(tree, **_):
    """Every `/` and `%` in `src/cal/` divides by a positive integer literal.

    `CALENDAR.md` C-11: every divisor in the calendar is a literal, so D-007's
    divide-by-zero trap is unreachable BY CONSTRUCTION and the obligation is
    discharged by inspection -- the kind of claim `VERIFICATION.md` has to be
    able to make. C-11 used to carry a LIST of the divisors, and the list was
    incomplete the day `civil_from_days` arrived with eight more (TM-163). This
    check is the list that cannot go stale: it reads every division in the
    scope on every full run.

    READS CODE, NEVER PROSE, AND NEVER A LITERAL. `blank_code` -- because
    every `use "../core/limits.npk".X;` line in `cal.npk` holds a `/`, and its
    header explains this rule in prose with `/` and `%` in it. `code_lines`
    blanks comments only, whatever the retired `check_civil_literal` said of it
    (0.1.1's record). The clean control in `selfcheck.PLANTED` carries both
    shapes, so the exemption is proven rather than assumed.

    `+%`, `-%` AND `*%` ARE NOT DIVISIONS. They are the wrapping `+ - *`
    (the compiler's D-312), and their `%` is the marker, not the operator.

    WHAT IT DID NOT MODEL UNTIL CYCLE 0.1.5, and this paragraph said the gap
    was safe: *"Block comments, character literals, raw and block strings and
    template literals: `src/cal/` holds none. In a block comment, a character
    literal or a template's text a `/` or `%` reads as a division and fails
    LOUD -- the safe direction."* Measured at 0.1.5's planning, two of those
    shapes HID a division instead: a `'"'` opened a string that blanked the
    rest of the file, and a `//` in a template's text blanked the rest of its
    line -- as did a lone CR in a `//` comment followed by a `"`; and a `//`
    inside a `/* */` blanked the rest of ITS line, which hid a clock call and a
    declaration from the checks beside this one. Since TM-199 the blanking is
    `lexical.py`'s, the compiler lexer's spans, and each shape is planted in
    `selfcheck.PLANTED`.
    """
    files = [f for f in src_files(tree) if f.startswith(LITERAL_DIVISOR_SCOPE)]
    problems, divisions = [], 0
    for rel in files:
        code = blank_code(lexical.read(os.path.join(tree, rel)))
        for m in _DIVIDE.finditer(code):
            i = m.start()
            if code[i] == "%" and i > 0 and code[i - 1] in "+-*":
                continue                  # `+%` `-%` `*%` -- wrapping (D-312)
            divisions += 1
            lineno = code.count("\n", 0, i) + 1
            j = i + 1
            if j < len(code) and code[j] == "=":
                j += 1                    # `/=` and `%=` divide as well
            k = _skip_ws(code, j)
            lit = _POSITIVE_LITERAL.match(code, k)
            if lit:
                after = _skip_ws(code, lit.end())
                tighter = _TIGHTER_THAN_DIVIDE.match(code, after)
                if not tighter:
                    continue
                problems.append(
                    "%s:%d divides by `%s` followed by `%s`, which binds "
                    "tighter than `%s` (the compiler's OP_REFERENCE.md §0): the "
                    "divisor is not the literal but what `%s` makes of it, and "
                    "a narrowing cast can make it zero -- `256i64 =>! uint8` "
                    "is 0. C-11's literal must stand alone."
                    % (rel, lineno, lit.group(0), tighter.group(0), code[i],
                       tighter.group(0)))
                continue
            if _ZERO_LITERAL.match(code, k):
                problems.append(
                    "%s:%d divides by `%s`, a literal zero: D-007's "
                    "divide-by-zero trap is not merely reachable here, it is "
                    "reached on every call (C-11)."
                    % (rel, lineno, _operand_text(code, k)))
                continue
            problems.append(
                "%s:%d divides by `%s`, which is not a nonzero literal in the "
                "one spelling C-11 admits -- a positive decimal integer with "
                "its width suffix, like `400i64` (C-11, TM-163): the "
                "divide-by-zero trap, and `MIN / -1`'s, are no longer "
                "unreachable by construction. A divisor proven nonzero on its "
                "path is S-16's and belongs outside `src/cal/`."
                % (rel, lineno, _operand_text(code, k)))
    headline = ("%d division(s) over %d file(s) in %s, %s"
                % (divisions, len(files), LITERAL_DIVISOR_SCOPE,
                   "every divisor a positive integer literal" if not problems
                   else "%d divisor(s) NOT a positive integer literal"
                   % len(problems)))
    if not files:
        problems.append("check_literal_divisors opened 0 files under %s. An "
                        "empty denominator reports green while checking "
                        "nothing (V-1b)." % LITERAL_DIVISOR_SCOPE)
    return Result("check_literal_divisors", headline, problems)


# ---------------------------------------------------------------------------
# check_no_owning_fields -- SAFETY.md S-19b / TESTING.md §2
# ---------------------------------------------------------------------------

# WHAT IS TRUE, MEASURED at every pin this repository has kept, `0dfddac` to
# `c3bdae2` (cycle 0.1.3b; `tests/probe/probe17*` and
# `tests/probe/defect/fixed_move_out/`): a `fixed` table MAY hold an owning
# value -- a `string` as its element, or a struct holding one -- and every read
# that does not move it works: a scalar field, a lend (a by-value argument),
# `.clone()`. What the language refuses is a COPY of an owning row or element,
# `NITPICK-TYPE-046`, which is the read `SAFETY.md` S-17's accessor pair does;
# and what it did NOT stop, through compiler `c3bdae2`, is a MOVE out of `fixed`
# storage, which compiled and then faulted -- a compiler defect, reproduced in
# `fixed_move_out/` (O-N20, the compiler's DEF-99). At compiler `c970483` the
# move is refused as well, `NITPICK-TYPE-084` (cycle 0.1.4c, TM-189). So a table
# whose rows own can be read neither by value nor by move, and this library's
# tables hold none (S-19b): the zone tables hold OFFSETS into a name pool for
# exactly this reason (`ZONE_MODEL.md` Z-7).
#
# (Until cycle 0.1.3b this comment read: "An owning field is one the language
# will not let a table hold: a `string`, a `buffer`, an owning container, or a
# `wild` pointer. TYPE-046 makes owning values move-only, so a value COPIED out
# of a table cannot have one -- and a `fixed` table is read-only data that
# nothing may move out of." The first sentence was false at every kept pin; a
# `wild` pointer was never among the types the code looked for, and it does
# not make a struct owning -- a whole-`Vec` copy compiled (question 9,
# measured at cycle 0.1.0c; refused `NITPICK-TYPE-046` since cycle 0.1.3c's
# marker, TM-193); and the last clause described the compiler's
# defect as though it were the language's rule.)
#
# An owning TYPE, for this check: `string`, `buffer`, `Bytes`, any `Vec<...>`,
# and a struct with a field of an owning type, at any depth. A field's type is
# the last token before its `:`, after any qualifier (`sealed`, `hidden`,
# `limit<R>`), so a field NAMED `string_off` owns nothing.
_OWNING_TYPES = ("string", "buffer", "Bytes")
_FIXED_TABLE = re.compile(
    r"(?<![A-Za-z0-9_.])(?:pub%s+)?fixed%s+([A-Za-z_][A-Za-z0-9_]*(?:<[^>\[\]]*>)?)"
    r"%s*\[%s*\d*%s*\]%s*:" % (_W, _W, _W, _W, _W, _W))
_STRUCT_DECL = re.compile(r"(?<![A-Za-z0-9_.])(?:pub%s+)?struct%s*:%s*"
                          r"([A-Za-z_][A-Za-z0-9_]*)" % (_W, _W, _W))


def _absorb(out, cur, rel, code, start):
    """Read `code` from `start` -- just past a declaration's `{` -- as struct
    body text: fields separated by `;`, the body ending at the first `}`. One
    function for every spelling, so there is one place that knows what a field
    looks like. A field's text is its tokens joined by single spaces, and its
    line is the line its first token is on (TM-200: a field may span lines).
    """
    close = code.find("}", start)
    end = close if close >= 0 else len(code)
    pos = start
    for field in code[start:end].split(";"):
        text = " ".join(field.split())
        if text and ":" in text:
            lead = len(field) - len(field.lstrip())
            out[cur].append((rel, _line(code, pos + lead), text))
        pos += len(field) + 1


def _structs(tree, files):
    """`{name: [(rel, lineno, field_text), ...]}` for every struct in `src/`.

    BOTH SPELLINGS, AND THE SINGLE-LINE ONE IS WHAT THIS REPOSITORY WRITES
    (TM-138). Until cycle 0.0.6 this function did `continue` after matching a
    declaration line, so the rest of THAT line -- which for a one-liner is
    every field the type has -- was never read, and `cur` was never cleared
    because the closing `};` had been on the same line. The following lines
    were then attributed to the struct as fields until some later line began
    `};`. Measured on this tree, `Vec` "had" four fields, all of them
    `vec_init`'s statements, and `Bytes` two, and neither type's real fields
    (`wild T->:items`, `buffer:body`) had ever been examined.

    The check was still RED on the self-check's plant, because that plant is
    written multi-line. A check that is red on the fixture its author imagined
    and silent on the same fault in the form the tree uses is worse than no
    check, and the plant beside it is now written BOTH ways (`selfcheck.py`
    `PLANTED`).
    """
    out = {}
    for rel in files:
        # THE WHOLE TEXT, NOT A LINE AT A TIME, SINCE CYCLE 0.1.5 (TM-200): the
        # declaration's tokens may stand on separate lines -- `struct` and
        # `:Row = {` compile as a struct, measured -- and the body is read from
        # its `{` to its first `}` wherever the line breaks fall, which is
        # what the single-line spelling above needed as well.
        code = blank_code(lexical.read(os.path.join(tree, rel)))
        for m in _STRUCT_DECL.finditer(code):
            out.setdefault(m.group(1), [])
            brace = code.find("{", m.end())
            if brace >= 0:
                _absorb(out, m.group(1), rel, code, brace + 1)
    return out


def _owning_type(t):
    """`string`, `buffer`, `Bytes` or a `Vec<...>` -- the owning TYPES."""
    return t in _OWNING_TYPES or t.startswith("Vec<")


def _field_type(ftext):
    """A field's type: the last token before its `:`, so that `sealed`,
    `hidden`, `wild` and `limit<R>` are skipped as the qualifiers they are."""
    head = ftext.split(":", 1)[0].split()
    return head[-1] if head else ""


def _owners(structs, name, seen=()):
    """The fields of struct `name` that own, AT ANY DEPTH: a list of
    `(rel, lineno, field_text, via)`, where `via` names the struct a nested
    owner was found through and is None for a field that owns itself."""
    out = []
    for rel, lineno, ftext in structs.get(name, ()):
        ftype = _field_type(ftext)
        if _owning_type(ftype):
            out.append((rel, lineno, ftext, None))
        elif ftype in structs and ftype != name and ftype not in seen:
            if _owners(structs, ftype, seen + (name,)):
                out.append((rel, lineno, ftext, ftype))
    return out


def check_no_owning_fields(tree, **_):
    """No `fixed` table holds an owning value -- neither an owning ELEMENT nor
    a struct with an owning field at any depth (`SAFETY.md` S-19b).

    ONE TABLE TODAY, AND IT IS NOT A ZONE TABLE. `src/cal/cal.npk`'s
    `MONTH_LENGTH` (`int64[12]`) has been the one `fixed` table in `src/` since
    cycle 0.1.0, and the run log's `against 5 struct(s)` counts the types whose
    fields were actually read -- `Vec`, `Bytes`, `CivilDate`, `CivilTime`,
    `CivilDateTime`. Cycle 0.5's zone tables meet an instrument that already
    works. *(Until cycle 0.1.3b this docstring said "`src/` holds two real
    structs ... and no `fixed` table, so this reports `0 table(s) ... against
    2 struct(s)`" -- true at cycle 0.0.4, and two numbers stale for four
    subcycles: a docstring's claim about its own coverage is a list to check.)*

    "0 tables" AND "cannot see the fields" READ THE SAME IN THE HEADLINE, which
    is how `_structs`' single-line blindness survived three cycles (TM-138).
    AND TWO MORE BLIND SPOTS LASTED UNTIL CYCLE 0.1.3b, found by re-measuring
    the premise rather than by a failure: a table whose ELEMENT owns -- `fixed
    string[2]` -- was never looked at, because only struct fields were read;
    and an owner two structs down -- `Row` holds `Name`, `Name` holds a
    `string` -- was not either. Both are planted in `selfcheck.py`, and were
    seen red before this function could see them.
    """
    files = src_files(tree)
    structs = _structs(tree, files)
    problems, tables = [], 0
    for rel in files:
        code = blank_code(lexical.read(os.path.join(tree, rel)))
        for m in _FIXED_TABLE.finditer(code):
            lineno = _line(code, m.start())
            tables += 1
            elem = m.group(1)
            if _owning_type(elem):
                problems.append(
                    "%s:%d stores `%s` in a table: an owning element. A copy "
                    "of it out of the table is refused (TYPE-046), and so is "
                    "a move out of `fixed` storage since compiler c970483 "
                    "(TYPE-084; before it the move compiled and faulted, "
                    "tests/probe/defect/fixed_move_out/), so the table can "
                    "be read by neither (SAFETY.md S-19b)."
                    % (rel, lineno, elem))
                continue
            for frel, flineno, ftext, via in _owners(structs, elem):
                problems.append(
                    "%s:%d stores `%s` in a table, and `%s` has an owning "
                    "field at %s:%d -- `%s`%s. A row copied out of the table "
                    "is refused (TYPE-046) and so is a move out of `fixed` "
                    "storage since compiler c970483 (TYPE-084), so an owning "
                    "row can be read by neither; the "
                    "zone tables hold OFFSETS into a name pool for exactly "
                    "this reason (ZONE_MODEL.md Z-7, SAFETY.md S-19b)."
                    % (rel, lineno, elem, elem, frel, flineno, ftext,
                       "" if via is None else ", which owns through `%s`" % via))
    headline = ("%d table(s) over %d file(s) in src/, against %d struct(s)"
                % (tables, len(files), len(structs)))
    return Result("check_no_owning_fields", headline, problems)


# ---------------------------------------------------------------------------
# check_raw_index -- TM-108 / SAFETY.md S-17b
# ---------------------------------------------------------------------------

RAW_INDEX_OWNERS = {
    ".items[": "src/core/vec.npk",
    ".ptr[": None,                  # `Bytes` indexes its `buffer`, which is checked (TM-266)
}

# A binding whose TYPE is a bare pointer: `wild T->:name`, in a declaration, a
# field or a parameter. The name it binds is then a bare pointer wherever it is
# used, and indexing it is unguarded however it was reached.
_WILD_BINDING = re.compile(r"\bwild%s+[A-Za-z_][A-Za-z0-9_<>]*%s*->%s*:%s*"
                           r"([A-Za-z_][A-Za-z0-9_]*)" % (_W, _W, _W, _W))
# Each owned field's INDEX, however it is spaced (TM-200): `v.items [0i64]`,
# and a `[` on the line after, index the bare pointer exactly as `v.items[` --
# AND SO DO `v.` WITH `items[0i64]` ON THE NEXT LINE, AND `v . items [0i64]`:
# the `.` is a token of its own, so the lexer's whitespace may stand AFTER it as
# well as before the `[`. Until the close's second half the pattern allowed
# none there (the audit's C12): `b .` then ` arr [2i64]` on the next line
# compiles and reads the element at `c970483`, and the check was silent on
# `v.` then `items[0i64]` on the next line, and on `b.body. ptr[0i64]`.
_RAW_INDEX = dict((needle, re.compile(re.escape(needle[0]) + _W + "*"
                                      + re.escape(needle[1:-1]) + _W + "*\\["))
                  for needle in RAW_INDEX_OWNERS)


_WILD_SLICE = re.compile(r"#wild_slice%s*<[^;()]*>%s*\(%s*([A-Za-z_]\w*)%s*\.%s*items%s*,%s*"
                         r"([A-Za-z_]\w*)%s*\.%s*(count|cap)%s*\)" % ((_W,) * 10))


def check_raw_index(tree, **_):
    """No index through a bare pointer in `src/` -- by FIELD or by BINDING.

    `Vec<T>.items` is a `wild T->`, and a `buffer`'s `.ptr`, which `Bytes`
    indexed through until cycle 0.4.0b and no file may now (TM-266), is one
    too -- BOTH are bare pointers to the emitter, and the
    language does not bounds-check a bare pointer (TM-108, S-17b: the check
    attaches to the TYPE, and `ExprIndexExpr` has four branches of which only
    the pointer one omits `emit_bounds_guard`). So the accessor pair is the
    only bound that exists, and this check is what keeps every index inside it.

    THE FIELD HALF WAS THE WHOLE CHECK UNTIL CYCLE 0.0.6, AND IT WAS EVADABLE
    IN ONE LINE (the audit's B1). Two literal substrings, `.items[` and
    `.ptr[`, enumerate the KNOWN bare pointers by field name; they do not find
    bare pointers. Bind one to a local and index the local:

        wild int64->:p = v.items;
        int64:x = p[v.count + 4i64];

    Built at pin `aaffb87` that reads four elements past the live prefix, runs,
    and exits with the wrong value -- and the check reported `0 raw-index
    site(s)`. The library contains no such alias, so it was never a live defect;
    it was the answer to "what would this miss", which is the question a check
    of this shape has to survive.

    So the binding half is here too: every `wild T->:name` in `src/` is
    collected, and `name[` anywhere in the same file is a finding. That is
    lexical and per-file, which is the honest limit -- **a bare pointer passed
    to another function and indexed there under a different name is still not
    covered.** Cycle 0.5 was to get the widening, when `src/zone/` gave it a second
    subject, and it gave none: its tables are `fixed` arrays, whose every index the
    language checks. It waits for a second bare pointer: `src/` has one, `Vec`'s, and
    it is in the file that owns it.

    AND THE LENGTH, since cycle 0.8.4 (TM-201, TM-317; S-17c): a slice laid over a
    bare pointer is only as good a bound as the count it is given, and the
    compiler asks of that count only that it is no longer than a slice may be.
    So every `#wild_slice<...>(x.items, n)` in `src/` must give `x.count`, and
    `vec_push`, which appends, `x.cap`. Any other argument list is refused,
    because nothing here can say that its count is right.
    """
    files = src_files(tree)
    problems, hits, bindings, laid = [], 0, 0, 0
    for rel in files:
        # The whole comment-blanked text (TM-200): a binding, its index and a
        # field's index are each matched however the line breaks fall.
        code = strip_comments(lexical.read(os.path.join(tree, rel)))
        bound = {}
        for m in _WILD_BINDING.finditer(code):
            bound.setdefault(m.group(1), _line(code, m.start()))
        bindings += len(bound)
        for needle, owner in RAW_INDEX_OWNERS.items():
            for m in _RAW_INDEX[needle].finditer(code):
                hits += 1
                if rel != owner:
                    problems.append(
                        "%s:%d indexes `%s` raw. That is a BARE POINTER "
                        "and the language does not bounds-check one "
                        "(TM-108, S-17b) -- an out-of-range index is a "
                        "wrong value, not a crash. Go through the accessor "
                        "in `%s`, which checks `0 <= i` as well as "
                        "`i < count`."
                        % (rel, _line(code, m.start()), needle,
                           owner or "src/core/bytes.npk"))
        for m in re.finditer(r"#wild_slice\b", code):
            laid += 1
            whole = _WILD_SLICE.match(code, m.start())
            owner = re.findall(r"\bfunc:([A-Za-z0-9_]+)", code[:m.start()])
            room = "cap" if owner and owner[-1] == "vec_push" else "count"
            if not whole or whole.group(1) != whole.group(2) or whole.group(3) != room:
                problems.append(
                    "%s:%d lays a `#wild_slice` that is not `(x.items, x.%s)`. The compiler "
                    "holds an index to the length the slice was GIVEN, so a slice over `cap` "
                    "reads room nothing was written to, in range and wrong (S-17c, TM-201)."
                    % (rel, _line(code, m.start()), room))
        for name, at in bound.items():
            for m in re.finditer(r"\b%s%s*\[" % (re.escape(name), _W), code):
                hits += 1
                problems.append(
                    "%s:%d indexes `%s`, which is bound as a BARE POINTER "
                    "at %s:%d (`wild ... ->:%s`). The language does not "
                    "bounds-check one (TM-108, S-17b), so this index is "
                    "UNGUARDED and an out-of-range read is a wrong value "
                    "rather than a crash. Lay a `#wild_slice` over the "
                    "live count and index THAT, which is S-17c and puts "
                    "the compiler's own `emit_bounds_guard` back."
                    % (rel, _line(code, m.start()), name, rel, at, name))
    headline = ("%d raw-index site(s) over %d file(s) in src/, %d owner(s) "
                "allowed, %d bare-pointer binding(s) watched, %d slice(s) over one held to its count"
                % (hits, len(files), sum(1 for o in RAW_INDEX_OWNERS.values() if o), bindings, laid))
    return Result("check_raw_index", headline, problems)


# ---------------------------------------------------------------------------
# check_purity -- SAFETY.md S-10. THE MOST IMPORTANT CHECK IN THE SUITE.
# ---------------------------------------------------------------------------

# S-10's ban list, REVIEWED AT CYCLE 0.3.1 (TM-252). Each is matched
# CALL-SHAPED (`name(`) rather than as a bare word, because `open` and `write`
# are ordinary English and this check reads code, not prose -- see
# `strip_comments` above for the other half of that argument, which this tree
# needed on its first run. The list is every bare-name builtin of the pinned
# compiler -- fifty-seven at `5fbaf4a`, its `src/frontend/builtins.npk`, and the
# same fifty-seven at `7e91730` (cycle 0.3.2a, TM-259: the one row that moved
# is `string_bytes`'s result, the read-only view) and at `2e1cb4a` (cycle
# 0.4.0a, TM-265: the one row of `builtins.npk` that moved is `#wild_slice`'s
# views, D-341's belt, and the prelude did not move at all) --
# generated from `BUILTIN_REFERENCE.md`'s marked rows -- and every SYNCHRONOUS
# public function of its prelude, that reaches past the program's own memory.
# (AND AGAIN AT `934cb5c2`, 2026-12-19, the re-pin from `84f79d41`: `src/frontend/builtins.npk`,
# `BUILTIN_REFERENCE.md`, `src/prelude/` and `src/frontend/prelude_names.npk` and
# `prelude_source.npk` are unchanged between `84f79d41` and `934cb5c2`:
# `git --no-optional-locks -C <compiler> diff --stat 84f79d41 934cb5c2 -- src/frontend/builtins.npk
# meta/specs/BUILTIN_REFERENCE.md src/prelude src/frontend/prelude_names.npk
# src/frontend/prelude_source.npk` prints nothing, so the list is as it was.)
# (AND AGAIN AT `f3143f65`, 2026-12-24, the re-pin from `934cb5c2`: `builtins.npk`, `src/prelude/`,
# `prelude_names.npk` and `prelude_source.npk` are unchanged between `934cb5c2` and `f3143f65`, and
# `BUILTIN_REFERENCE.md` moves in one cell only: `buffer_new`'s description (l.262, a correction at
# landing 177d2v2's record); its name, signature and other cells, and the 76 rows, are as they were,
# so the list is as it was.)
# (AND AGAIN AT `374cc0bb`, 2026-12-31, cycle 0.4.0c: `builtins.npk`, `BUILTIN_REFERENCE.md` and
# `prelude_names.npk` are unchanged between `f3143f65` and `374cc0bb`. `prelude.npk` gains four lines
# in the body of `text_read_line`, which holds a `Reader`'s count to its block (DEF-466), and
# `prelude_source.npk` is generated from it; the prelude's public declarations are the same, so the
# list is as it was.)
# The asynchronous prelude names that do and are not on it are named in
# `check_purity`'s docstring below, with where each is read: a call of one is
# legal only in an `async func`, which `check_call_edges` refuses in `src/`
# unless it is generic, and a generic one the arm bill refuses, its `await`
# or spawn arming `DeadlineExceeded` (TM-252's dated note) -- and since cycle
# 0.3.2 `check_call_edges` too, which holds every generic function `src/`
# declares to an instance and none can be written for an `async` one in a
# synchronous root (TM-254). Until 0.3.1's
# verification this said "every public function of its prelude", which three
# `pub async` ones off the list falsify. What it leaves answers from its
# arguments and what they point at: the allocator, the string floor,
# `buffer_new`, `to_cstring`, `atomic_from_ptr`, and the site tables'
# `site_line` and `site_path`. Until then it was cycle 0.0.3's
# six -- `sys`, `mono_now`, `environ`, `read_file`, `open`, `write` -- and a
# function in a copy's `src/cal/` calling `hardware_concurrency()`,
# `read_stdin()`, `chain_depth()`, `arena_make()` or the prelude's `std_out()`
# compiled and passed it, measured (`meta/roadmap/done/0.3/0.3.1.md` §1).
PURITY_BAN = (
    # the kernel, the clock and the machine (S-7)
    "sys(", "mono_now(", "environ(", "hardware_concurrency(",
    # descriptors and files (S-7, S-20)
    "open(", "close(", "read(", "write(", "read_file(", "write_file(",
    "read_stdin(", "path_exists(", "own_fd(", "release_fd(",
    # the executor -- readiness, suspension -- and what threads share (S-21)
    "io_watch(", "io_unwatch(", "suspend_io(", "suspend_until(", "channel(",
    "mutex(", "rwlock(", "condvar(", "barrier(",
    # processes, and memory the kernel makes executable (S-21, S-7)
    "clone_exec(", "driver_retire(", "wildx_alloc(", "wildx_seal(",
    "wildx_call(", "wildx_free(",
    # state no argument names: the allocator's live count, the in-flight
    # error's chain (S-7: a pure function of its ARGUMENTS)
    "wild_live_count(", "wild_release_all(", "chain_depth(", "chain_site(",
    # arenas: an allocation S-18 does not place
    "arena_make(", "shared_arena_make(",
    # the prelude's: a standard stream, a file, a wait -- each reaching the
    # kernel through the floor, and none by a name above
    "std_in(", "std_out(", "std_err(", "byte_reader_open(",
    "byte_writer_create(", "sleep(", "io_ready(", "io_ready2(",
)
HOST_DIR = "src/host/"
# THE CALL SHAPE IS THE LEXER'S, NOT A SPELLING (TM-200): a banned name, then the
# lexer's whitespace -- a newline included -- then `(`. `mono_now ()`, and a
# `sys` whose `(` begins the next line, are calls to the compiler (measured at
# `c970483`, `0.1.5.md` section 1.4) and neither contains `sys(`; so each entry
# above is matched over the file's WHOLE comment-blanked text, never a line.
# AND A NAME IS A WHOLE NAME (cycle 0.3.1, TM-252): no identifier character
# before it, so `reopen(` is no call of `open` -- it was, for a pure function
# so named, measured -- while a method of a banned name, `w.read(`, is read
# as the call it may be: a `.` is no identifier character.
_PURITY_CALL = re.compile(
    "(?<![A-Za-z0-9_])(%s)%s*\\("
    % ("|".join(re.escape(b[:-1]) for b in PURITY_BAN), _W))


def check_purity(tree, **_):
    """`src/` outside `src/host/` against S-10's ban list. SOURCE-LEVEL.

    AND SOURCE-LEVEL IS THE POINT, NOT A LIMITATION TO APOLOGISE FOR. The
    build's undefined-symbol scan cannot answer this question at all: the
    runtime's own syscall trampoline `npk_sys6` is in its allowlist by
    construction, so a module that issues a raw syscall passes the scan exactly
    as one that does not. Its undefined set GROWS -- 5 symbols to 8 at pin
    `c3bdae2`, `npk_sys6` among the three -- and every one is allowed (TM-153,
    B-2c). Until cycle 0.1.0b this said the two sets were IDENTICAL, after
    `nitpick-regex`'s RX-120 (29 symbols each way) "reproduced here": true at
    pins that emitted the whole prelude into every program, false here since
    `aaffb87`. This check is the only thing in the repository that answers
    "did this module touch the kernel", and a green symbol scan must never be
    cited for it.

    AND SINCE CYCLE 0.3.1 IT IS ONE OF TWO READINGS (TM-250): `check_call_edges`
    reads the calls `npkc` emitted, and this check the spellings `src/` holds.
    The paragraph above said "the only thing in the repository" until then.

    WHAT IT CANNOT SEE, stated so nobody over-reads this one either: a syscall
    reached through a name it does not know -- an alias, or a helper in a file
    it is not scanning. The defence against that is `check_host_isolation` plus
    B-17's layering, which together make `host` a leaf nothing may import.
    Since cycle 0.3.1 the list holds every bare-name builtin and every
    SYNCHRONOUS public module-level prelude function at the pin that reaches
    past the program's own memory (TM-252). The ASYNCHRONOUS prelude names
    that do and are not on the list are the functions `text_read_line`,
    `text_write_str`, `text_write_line` and `text_flush` -- each reaches `mono_now()`, the
    first itself, the next two through the private `tw_write_all`, and the last by the
    writer's own `flush` -- and
    the methods `ByteReader.seek`, through `sys(8i64, ...)`, and
    `LineBufWriter.flush`, through `tw_write_all`. Each is callable only from
    an `async func` (`NITPICK-TYPE-043` anywhere else), whose body
    `check_call_edges` refuses by its declared-function rule: the emission
    names that body `npk.resume.<module>.<name>`, and defines no
    `npk.<module>.<name>`. (Until 0.3.1's verification this said "every
    bare-name builtin and public module-level prelude function", and named
    `ByteReader.seek` alone.) What a generic reaches through its type argument
    is that argument's: `text_flush` and `TextWriter.flush` reach their
    writer's `flush` -- `LineBufWriter.flush` at the writer `std_out()` builds
    -- and `list_truncate` reaches its element's drop, which closes a
    descriptor the element owns; a drop calls no name, and `check_call_edges`
    follows the drop glue. What else is left is a name a later pin adds -- the
    adoption re-reads the builtin table and the prelude against this list --
    and an alias: a banned builtin bound to a function-typed local, or passed
    as an argument, is admitted by the frontend and refused by the emitter at
    the pin, `NITPICK-EMIT-002`, the compiler's own
    "a defect in the compiler"; a function-typed local named after one is
    `NITPICK-RESOLVE-001` (its D-296). Both are `check_call_edges`' to read: it
    follows every call the emission holds, and refuses one through a value.

    AND EACH OF THOSE IS `check_call_edges`' TO READ ONLY WHERE THE EMISSION
    HOLDS THE FUNCTION. A GENERIC function nobody instantiates in the umbrella
    is in no emission and outside its declared-function rule, so this check is
    its one purity reading, and reads spellings. What a FULL run does with one,
    measured in copies at 0.3.1's fix: a generic function that lets a
    `ByteReader` it takes by `move` die, and one that calls `mono_now` through
    a function-typed local, arm nothing, and the run is GREEN (the alias is
    `NITPICK-EMIT-002` only where it is emitted). A generic `async func` that
    calls one of the names above -- by `await`, or by a `drop` spawn -- is
    red, by the ARM BILL and not by a purity reading: each arms
    `DeadlineExceeded`, which no consumer of `src/` owes, so
    `check_failsafe_arms` and REACH-002 in the units refuse the run. A generic
    `list_truncate` of a `List<ByteReader>` is red the same way only where ANY
    of the `DecreasesViolated` and `LimitViolated` it arms is new to its
    module's consumers -- both in `cal`, `DecreasesViolated` alone in
    `src/core/vec.npk`, and neither in `src/core/bytes.npk`, where the run is
    GREEN. Dormant: `src/`'s generic functions are `src/core/vec.npk`'s nine,
    synchronous, calling the allocator alone. (Until the verification of
    0.3.1's fix this said all three "pass every check", from these checks'
    runs alone. And until cycle 0.3.2 it said "only where the
    `DecreasesViolated` and `LimitViolated` it arms are new", which
    `vec.npk`'s red run falsified, only one of the two new there -- 0.3.1's
    verification, corrected 2026-10-08.)

    AND SINCE CYCLE 0.3.2 AN EMISSION HOLDS EVERY GENERIC FUNCTION `src/`
    DECLARES (TM-254, `OPEN_QUESTIONS.md` O-X12): `tests/unit/
    generic_instances.npk` instantiates each, and `check_call_edges` reads its
    emission beside the umbrella's -- so each shape above, in a generic
    function, is that check's finding: with no instance, as a generic no
    emission holds; with one, the drop and the truncation reach
    `npk_ofd_close`, the alias is refused where it is instantiated
    (`NITPICK-EMIT-002`), and the `await` can be written in no synchronous
    root (`NITPICK-TYPE-043`). The paragraph above is what held until then.
    """
    files = [f for f in src_files(tree) if not f.startswith(HOST_DIR)]
    total = len(src_files(tree))
    problems = []
    for rel in files:
        code = strip_comments(lexical.read(os.path.join(tree, rel)))
        for m in _PURITY_CALL.finditer(code):
            problems.append(
                "%s:%d calls `%s` outside `src/host/`. Every function "
                "in `ntime` outside `src/host/` is a pure function of "
                "its arguments (S-7, TM-018): same arguments, same "
                "value, on every machine, forever. That is what makes "
                "this library testable with no double and portable by "
                "rewriting one module -- and it is the claim the "
                "undefined-symbol scan CANNOT check, because "
                "`npk_sys6` is in its allowlist by construction "
                "(B-2c, TM-118, RX-120)."
                % (rel, _line(code, m.start()), m.group(1)))
    headline = ("%d banned form(s) over %d of %d file(s) in src/ (%s exempt); "
                "SOURCE-level -- the symbol scan cannot answer this (B-2c)"
                % (len(problems), len(files), total, HOST_DIR))
    if not files:
        problems.append("check_purity opened 0 files outside `src/host/`. An "
                        "empty denominator reports green while checking "
                        "nothing (V-1b).")
    return Result("check_purity", headline, problems)


_HOST_SYMBOL = re.compile(r"\bhost_[A-Za-z0-9_]*")
HOST_ISOLATION_EXEMPT = ("src/lib.npk",)
# AND EVERY NAME `src/host/` MAKES PUBLIC (cycle 0.3.1, TM-253). The prefix
# reads H-1's five functions, and `host` has declared `HostClock` since cycle
# 0.3.0, which no `host_` pattern reads. So the names are read from
# `src/host/`'s own code -- every `pub` declaration of a function, an enum, a
# struct, a trait, an error or a `fixed` binding -- and a name 0.3.2 adds,
# `SystemZone` or `ZoneSource`, is held the day it is written.
_HOST_PUB = re.compile(
    r"(?<![A-Za-z0-9_.])pub%s+(?:(?:func|enum|struct|trait|error)%s*|fixed%s[^:;]*)"
    r":%s*([A-Za-z_][A-Za-z0-9_]*)" % (_W, _W, _W, _W))


def host_public_names(tree):
    """Every name `src/host/` declares `pub`, read from its code, sorted."""
    names = set()
    for rel in src_files(tree):
        if rel.startswith(HOST_DIR):
            code = blank_code(lexical.read(os.path.join(tree, rel)))
            names |= set(_HOST_PUB.findall(code))
    return sorted(names)


# WHAT `host` MAY BE (cycle 0.8.4, TM-317). H-1 says which functions it makes public,
# `HOST_CALLS` what it asks the kernel for through `sys`, and `HOST_BUILTINS` which of
# `PURITY_BAN`'s names, each of which reaches past the program's memory, it may call at all:
# the floor's clock, the environment, and one file opened, owned and read. Nothing read any of
# the three until then.
HOST_SPEC = "meta/specs/HOST.md"
HOST_TYPES = ("HostClock", "SystemZone", "ZoneSource")
HOST_CALLS = {"SYS_READLINK": 89, "SYS_CLOCK_GETTIME": 228, "SYS_CLOCK_GETRES": 229}
# The whole first argument, and the whole of what each number is declared to be: a sum in
# either place is some other call's number (`SYS_READLINK + 1i64`).
_HOST_SYS = re.compile(r"(?<![A-Za-z0-9_.])sys%s*\(%s*([^,()]*(?:\([^()]*\))?[^,()]*?)%s*[,)]" % (_W, _W, _W))
_HOST_NUMBER = re.compile(r"(?<![A-Za-z0-9_])(SYS_[A-Za-z0-9_]+)%s*=%s*([^;]*?)%s*;" % (_W, _W, _W))
HOST_BUILTINS = ("sys", "mono_now", "environ", "open", "own_fd", "read")
STRESS_LEAST = 40
# A test is one of these; `tests/double/` and `tests/fixtures/` hold what a test imports.
_HOST_TESTS = ("tests/unit/", "tests/golden/", "tests/conformance/", "tests/probe/", "examples/")


def host_shape(tree):
    """`src/host/` against the names in `HOST.md` H-1's block and `HOST_CALLS`, and every test of one of
    its functions against V-11's repeats."""
    spec = os.path.join(tree, *HOST_SPEC.split("/"))
    if not os.path.isfile(spec):
        return []                       # a scratch tree's; `check_specs_current` holds ours
    problems = []
    names = re.findall(r"^pub func:(host_\w+)", lexical.read(spec), re.M)
    have = host_public_names(tree)
    for n in sorted(set(have) - set(names) - set(HOST_TYPES)):
        problems.append("`src/host/` makes `%s` public, and `HOST.md` H-1 lists no such function." % n)
    for n in sorted((set(names) | set(HOST_TYPES)) - set(have)):
        problems.append("`HOST.md` names `%s`, and `src/host/` makes no such name public." % n)
    for rel in src_files(tree):
        if not rel.startswith(HOST_DIR):
            continue
        code = blank_code(lexical.read(os.path.join(tree, rel)))
        for name, number in _HOST_NUMBER.findall(code):
            if number != "%di64" % HOST_CALLS.get(name, -1):
                problems.append("%s gives `%s` the number `%s`; `host` makes the kernel calls %s and "
                                "no other (H-1)." % (rel, name, number, HOST_CALLS))
        for m in _HOST_SYS.finditer(code):
            if m.group(1) not in HOST_CALLS:
                problems.append("%s:%d asks the kernel for `%s`, which is none of %s (H-1)."
                                % (rel, _line(code, m.start()), m.group(1), ", ".join(HOST_CALLS)))
        for m in _PURITY_CALL.finditer(code):
            if m.group(1) not in HOST_BUILTINS:
                problems.append("%s:%d calls `%s`. Of what reaches past the program's memory `host` "
                                "calls %s, and no other (H-1)."
                                % (rel, _line(code, m.start()), m.group(1), ", ".join(HOST_BUILTINS)))
    for rel in all_npk(tree):
        rel = rel.replace(os.sep, "/")
        if not rel.startswith(_HOST_TESTS):
            continue
        code = blank_code(lexical.read(os.path.join(tree, rel)))
        called = sorted({n for n in names if re.search(r"(?<![A-Za-z0-9_.])%s\s*\(" % n, code)})
        said = stages.read(tree, rel) if called else None
        if said and said.is_run and said.stress < STRESS_LEAST:
            problems.append("%s calls `%s` and is run fewer than %d times: a clock's fault can be "
                            "one run in many, so it carries `// stress: %d` (V-11)."
                            % (rel, "`, `".join(called), STRESS_LEAST, STRESS_LEAST))
    return problems


def check_host_isolation(tree, **_):
    """No module outside `src/host/` and `src/lib.npk` names a `host_` symbol,
    or any name `src/host/` makes public (TM-253) -- and, since cycle 0.8.4,
    `src/host/` is what `HOST.md` H-1 says it is (`host_shape`).

    The second half of the purity boundary. `check_purity` catches a module
    that reaches the kernel ITSELF, by a name on its list; this catches one
    that reaches it through `host`. Together with B-17's layering rule --
    `host` is a leaf -- they make the impure module unreachable rather than
    merely discouraged. (What reaches the kernel by no name on the list -- an
    asynchronous prelude name, a drop, an alias -- is `check_call_edges`' to
    read where the emission holds the function; in a generic one nobody
    instantiates, no purity check reads it, and a full run is red only where
    the arm bill meets an identity no consumer owed, as an `await`'s
    `DeadlineExceeded`. `check_purity`'s docstring says which. "By a name on
    its list" was added at 0.3.1's verification. Since cycle 0.3.2 the
    emission holds every generic function `src/` declares, in
    `tests/unit/generic_instances.npk`'s -- TM-254.)

    `src/lib.npk` is exempt because it is the umbrella: it re-exports `host`'s
    public names -- H-1's five functions, four since cycle 0.3.0 and the fifth
    since 0.3.2, and `HostClock`, `SystemZone` and `ZoneSource` -- and is the
    ONE file that may (B-17). (It said "four of H-1's five functions since
    cycle 0.3.0, and `HostClock`" until cycle 0.3.2.) Its exemption is named
    here rather than pattern-matched, per V-1c.
    """
    files = [f for f in src_files(tree)
             if not f.startswith(HOST_DIR) and f not in HOST_ISOLATION_EXEMPT]
    total = len(src_files(tree))
    public = [n for n in host_public_names(tree) if not n.startswith("host_")]
    named = (re.compile(r"(?<![A-Za-z0-9_])(%s)(?![A-Za-z0-9_])"
                        % "|".join(re.escape(n) for n in public))
             if public else None)
    problems = []
    for rel in files:
        for lineno, line in code_lines(os.path.join(tree, rel)):
            for m in (named.finditer(line) if named else ()):
                problems.append(
                    "%s:%d names `%s`, which `src/host/` makes public. Nothing "
                    "outside `src/host/` and `src/lib.npk` may name what `host` "
                    "declares (B-17, H-2): to name it a module imports the one "
                    "impure module, which no pure one may. A function that "
                    "needs \"now\" takes a `Timestamp` as a parameter (S-9)."
                    % (rel, lineno, m.group(1)))
            for m in _HOST_SYMBOL.finditer(line):
                problems.append(
                    "%s:%d names `%s`. Nothing outside `src/host/` and "
                    "`src/lib.npk` may (B-17, S-8): `host` is a LEAF of the "
                    "layering, so a pure module cannot acquire a clock by "
                    "transitive import. A function that needs `now` takes a "
                    "`Timestamp` as a parameter (S-9)."
                    % (rel, lineno, m.group(0)))
    headline = ("%d mention(s) of `src/host/`'s names -- the `host_` prefix, and "
                "%d public name(s) beside it (%s) -- over %d of %d file(s) in "
                "src/ (%s and %s exempt)"
                % (len(problems), len(public), ", ".join(public) or "none",
                   len(files), total, HOST_DIR, ", ".join(HOST_ISOLATION_EXEMPT)))
    return Result("check_host_isolation", headline, problems + host_shape(tree))


# ---------------------------------------------------------------------------
# the library's EMISSION, read -- for `check_call_edges` and `check_wide_types`
# ---------------------------------------------------------------------------

# WHAT THE SOURCE DOES NOT SPELL, THE EMISSION HOLDS (cycle 0.3.1, TM-250 and
# TM-251). The checks above read SPELLINGS, through `lexical.py`; the two below
# read `npkc`'s own emission of the umbrella -- `build/ntime.ll`, written by
# `run.py`'s step 7 -- so a call made through a name no ban list knows, and a
# wide value no width is spelled for, are each seen where the compiler wrote
# them. It is the emission BEFORE `opt`: `opt -O2` folds a call's wide product
# and a literal one alike to a constant (the workbench `PLAYBOOK.md` §9). Read
# as text, V-1k's third way: every `define`, its name and its body to the `}`
# that ends it; every `declare`, which is a runtime symbol or an LLVM intrinsic
# -- the emitter opens every module with the runtime's whole table, so a
# `declare` says nothing about a use; and every global's initializer, which is
# where a vtable names its functions.
#
# A FUNCTION OF A MODULE OF `src/` is named `npk.<module>.<name>` at the pin --
# `npk.cal.weekday`, `npk.vec.vec_push<int64>` for a generic's instance,
# `npk.cal.CivilDate:Ord.cmp` for a derived impl -- and a module's name is its
# file's basename (B-14). The prelude's are `npk.prelude.*`, the drop glue's
# `npk.drop.<n>` and `npk.vacant.<n>` -- `<n>` a type's id, which moved by one
# at `7e91730` for every type interned after the prelude's `Writer`, and
# which nothing here reads (cycle 0.3.2a, TM-259; none moved at `2e1cb4a`,
# cycle 0.4.0a, TM-265). Measured at compiler `5fbaf4a`
# (`meta/roadmap/done/0.3/0.3.1.md` §1): the umbrella's emission defines every
# function `src/` declares but the nine generic ones of `src/core/vec.npk`,
# which a module holds only where a caller instantiates them.
EMISSION = "build/ntime.ll"
# AND EVERY GENERIC FUNCTION `src/` DECLARES, IN AN EMISSION OF ITS OWN (cycle
# 0.3.2, TM-254; `OPEN_QUESTIONS.md` O-X12). The umbrella instantiates no
# generic function, so until then neither reading below read one, and a
# generic function that let a `ByteReader` it took by `move` die, or called
# `mono_now` through a function-typed local, passed a full run
# (`meta/roadmap/done/0.3/0.3.1.md`'s third addendum). `INSTANCES_ROOT` calls every
# generic function `src/` declares, each at a type its bounds admit; `run.py`'s
# step 7 emits it to `INSTANCES` beside the umbrella, and both checks read each
# instance of a function of `src/` there as they read the umbrella's functions.
# What an instance shows is what the generic's own text reaches at that type;
# what it reaches through its type argument is that argument's (TM-252).
INSTANCES_ROOT = "tests/unit/generic_instances.npk"
INSTANCES = "build/generic_instances.ll"
_IR_NAME = r'@("[^"]+"|[A-Za-z0-9_.$]+)'
_IR_DEFINE = re.compile(r"^define [^\n]*?" + _IR_NAME + r"\(.*?^}$", re.S | re.M)
_IR_DECLARE = re.compile(r"^declare [^\n]*?" + _IR_NAME + r"\(", re.M)
_IR_GLOBAL = re.compile(r"^" + _IR_NAME + r" = ([^\n]*)$", re.M)
_IR_REF = re.compile(_IR_NAME)
_IR_MODULE = re.compile(r"npk\.([A-Za-z_][A-Za-z0-9_]*)\.")
# A call whose callee is a VALUE -- `call { i64, i32 } %t3()` -- and inline
# assembly, `call i64 asm sideeffect "..."`: the two calls a reading of names
# cannot follow. A named type in a call's result, `{ %"npk.prelude.Duration",
# i32 }`, is followed by `,` and never by `(`. Every instruction that calls is
# read -- `call`, `invoke` and `callbr` -- though `npkc` emits only the first at
# the pin.
_IR_CALL = r"\b(?:call|invoke|callbr)\b"
_IR_INDIRECT = re.compile(_IR_CALL + r'[^\n]*?%(?:"[^"]+"|[A-Za-z0-9_.$]+)\(')
_IR_ASM = re.compile(_IR_CALL + r'[^@\n]*?\basm\s+(?:[a-z]+\s+)*"')


def read_emission(path):
    """`(defines, declares, globals)` from an emitted `.ll`: `{name: body}`,
    `{name}` and `{name: initializer}` -- or `None` when there is no file."""
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8", errors="replace") as fh:
        ir = fh.read()
    defines = {m.group(1).strip('"'): m.group(0) for m in _IR_DEFINE.finditer(ir)}
    declares = {m.group(1).strip('"') for m in _IR_DECLARE.finditer(ir)}
    globs = {m.group(1).strip('"'): m.group(2) for m in _IR_GLOBAL.finditer(ir)}
    return defines, declares, globs


def _ir_refs(name, text):
    """Every symbol `text` names, but `name` itself."""
    return {r.strip('"') for r in _IR_REF.findall(text)} - {name}


def _ir_module(name):
    m = _IR_MODULE.match(name)
    return m.group(1) if m else None


def _ir_source_name(name):
    """`npk.span.timestamp_since` -> `timestamp_since`; a generic's instance,
    `npk.vec.vec_push<int128>`, -> `vec_push`."""
    return name[len("npk.%s." % _ir_module(name)):].split("<", 1)[0]


def _src_modules(tree):
    """`(modules, host)`: the module names of `src/`'s files, and of
    `src/host/`'s -- each its file's basename (B-14)."""
    files = src_files(tree)
    mods = {os.path.basename(rel)[:-len(".npk")] for rel in files}
    host = {os.path.basename(rel)[:-len(".npk")] for rel in files
            if rel.startswith(HOST_DIR)}
    return mods, host


def _no_emission(name, path):
    return Result(name, "no emission at %s" % path, [
        "%s read no emission at %s. The library's emission is written by "
        "`run.py`'s step 7, and a check that read nothing has checked nothing "
        "(V-1b)." % (name, path)])


# ---------------------------------------------------------------------------
# check_call_edges -- `OPEN_QUESTIONS.md` O-X9, answered (TM-250)
# ---------------------------------------------------------------------------

# THE SECOND READING OF S-7, FROM THE EMISSION. `check_purity` reads SPELLINGS
# and was widened at cycle 0.1.5 for two it missed -- `mono_now ()`, and a call
# after a `//` inside a `/* */`; this reads the CALLS. From every function the
# emission defines in a module of `src/` outside `src/host/`, every symbol its
# body names is followed -- through the prelude, the drop glue and every
# global, never through another function of `src/`, which is read as a start
# of its own -- and each runtime symbol reached is held to the list below.
#
# IT IS AN ALLOW-LIST, so a symbol the runtime gains at a re-pin is a finding
# until a row reviews it, and a row naming a symbol the emission no longer
# declares is a finding too (V-1c). Its rows are what S-7 and S-18 permit a
# pure function: an allocation that depends on its inputs alone, the string
# floor, which makes its answer from its arguments, the error route the
# language imposes (D-142's trap and the origin chain an error carries), and
# LLVM's arithmetic, which is instructions. Everything else the runtime offers
# -- its syscall trampoline, its clock, the environment, descriptors,
# processes, the executor, executable memory, arenas, the allocator's live
# count and the in-flight error's chain -- is `src/host/`'s, or no part of
# `ntime`'s (S-18, S-20, S-21).
CALL_EDGE_ALLOW = {
    # the allocator, at S-18's places: a `string` returned, `Vec`'s block and
    # `Bytes`' buffer; `npk_alloc_managed` is the prelude's `List<T>`'s
    "npk_alloc": "allocation", "npk_aalloc": "allocation",
    "npk_calloc": "allocation", "npk_ralloc": "allocation",
    "npk_dalloc": "allocation", "npk_alloc_managed": "allocation",
    "npk_buffer_new": "allocation", "memcpy": "allocation",
    "memmove": "allocation", "memset": "allocation",
    # the string floor: each answer made from its arguments alone
    "npk_string_concat": "string", "npk_int_to_string": "string",
    "npk_string_slice": "string", "npk_string_equals": "string",
    "npk_string_from_bytes": "string", "npk_to_cstring": "string",
    # the error route
    "npk_trap": "error", "npk_raise": "error",
    "npk_chain_push": "error", "npk_chain_reset": "error",
}
# LLVM's arithmetic, by family. An intrinsic outside these -- a cycle
# counter's, a random number's -- is a finding like any symbol.
CALL_EDGE_INTRINSICS = (r"llvm\.[su](?:add|sub|mul)\.with\.overflow\.i[0-9]+",
                        r"llvm\.assume", r"llvm\.sqrt\.f(?:32|64)")
_INTRINSIC = re.compile("(?:%s)$" % "|".join(CALL_EDGE_INTRINSICS))


def _allowed(sym):
    return sym in CALL_EDGE_ALLOW or bool(_INTRINSIC.match(sym))


def _path(via, name):
    out = [name]
    while via[out[-1]] is not None:
        out.append(via[out[-1]])
    return " -> ".join("`%s`" % n for n in reversed(out))


def _reach(start, defines, declares, globs, mods):
    """`(symbols, src, odd)` reached from `start`, each with its shortest path:
    the runtime symbols, the functions of `src/` it names, and the bodies it
    passes through that hold an indirect call or inline assembly. The walk
    goes through the prelude, the glue and every global, and stops at a
    function of `src/`, which is a start of its own."""
    symbols, src, odd = {}, {}, []
    via = {start: None}
    todo = [start]
    while todo:
        x = todo.pop(0)
        body = defines.get(x)
        if body is not None:
            if _IR_ASM.search(body):
                odd.append((x, "inline assembly"))
            elif _IR_INDIRECT.search(body):
                odd.append((x, "a call through a value"))
            refs = _ir_refs(x, body)
        else:
            refs = _ir_refs(x, globs.get(x, ""))
        for r in sorted(refs):
            if r in via:
                continue
            via[r] = x
            if r in declares:
                symbols[r] = _path(via, r)
            elif _ir_module(r) in mods:
                src[r] = _path(via, r)
            elif r in defines or r in globs:
                todo.append(r)
    return symbols, src, odd


def _declared_functions(tree):
    """`[(rel, module, name, generic)]` for every `func` `src/` declares."""
    out, codes = [], {}
    for f in functions(tree):
        rel, name, start = f[0], f[2], f[5]
        if rel not in codes:
            codes[rel] = blank_code(lexical.read(os.path.join(tree, rel)))
        generic = re.match(r"func%s*:%s*%s%s*<" % (_W, _W, re.escape(name), _W),
                           codes[rel][start:]) is not None
        out.append((rel, os.path.basename(rel)[:-len(".npk")], name, generic))
    return out


def check_call_edges(tree, emission=None, instances=None, **_):
    """No function of `src/` outside `src/host/` reaches, in `npkc`'s emission,
    a runtime symbol the reviewed allowlist does not hold, a function of
    `src/host/`, a call through a value, or inline assembly (S-7, H-2, TM-250).

    WHAT IT READS: the CALLS the compiler emitted for the umbrella, before
    `opt` -- every function of `src/` the umbrella reaches, and the run holds
    that to every function `src/` declares, so a module the umbrella stops
    reaching, or a re-pin that names functions otherwise, is a finding here
    and not a smaller denominator. A call is direct, and followed; or through
    a value, or inline assembly, and refused, since nobody can read what it
    calls. AND EVERY GENERIC FUNCTION `src/` DECLARES, in a second emission
    (cycle 0.3.2, TM-254): `INSTANCES_ROOT` instantiates each, `run.py`'s step
    7 emits it to `INSTANCES`, and each instance of a function of `src/` there
    is read as the umbrella's functions are -- so a generic function no
    emission holds an instance of is a finding, as a non-generic one the
    umbrella does not reach is. (Until cycle 0.3.2 this said "WHAT IT CANNOT
    READ: a generic function nobody instantiates in the umbrella --
    `src/core/vec.npk`'s nine -- which an emission holds only where a caller
    instantiates it, and which `check_purity` reads as spelled", and a generic
    function that let a `ByteReader` die, or aliased `mono_now`, passed a full
    run: `OPEN_QUESTIONS.md` O-X12.) WHAT IT CANNOT READ: what an allowed
    symbol does inside the runtime, which is what its row's review says; and
    what a generic reaches through a type argument no instance names, which is
    that argument's (TM-252). And it reads calls: a read of memory through an
    address made from an integer (`#wild_ptr`, which no file of `src/` writes)
    calls nothing, and is not this check's question.

    AND A POSITIVE CONTROL ON EVERY RUN: where the emission defines a function
    of `src/host/`, one of them reaches a symbol outside the allowlist --
    H-1's clocks read the kernel -- or this reader is not reading the calls."""
    path = emission or os.path.join(tree, EMISSION)
    got = read_emission(path)
    if got is None:
        return _no_emission("check_call_edges", path)
    ipath = instances or os.path.join(tree, INSTANCES)
    inst = read_emission(ipath)
    mods, host = _src_modules(tree)
    problems, reached, host_reach = [], set(), set()
    fns, starts, umbrella = [], [], []
    for defines, declares, globs in [got] + ([inst] if inst is not None else []):
        here = sorted(n for n in defines
                      if _ir_module(n) in mods and n not in fns)
        if not umbrella:
            umbrella = here
        fns += here
        for n in here:
            symbols, src, odd = _reach(n, defines, declares, globs, mods)
            if _ir_module(n) in host:
                host_reach |= {s for s in symbols if not _allowed(s)}
                continue
            starts.append(n)
            for sym in sorted(symbols):
                reached.add(sym)
                if not _allowed(sym):
                    problems.append(
                        "`%s` reaches `%s` outside `src/host/`, and the "
                        "reviewed allowlist does not hold it: %s. Every "
                        "function of `ntime` outside `src/host/` is a pure "
                        "function of its arguments (S-7, TM-018). If `%s` "
                        "touches the kernel, the clock, the environment or a "
                        "descriptor, the call belongs in `src/host/`; if it "
                        "only allocates from its inputs, review it and give it "
                        "a row of `CALL_EDGE_ALLOW`, with its reason, in the "
                        "same commit." % (n, sym, symbols[sym], sym))
            for f in sorted(src):
                if _ir_module(f) in host:
                    problems.append(
                        "`%s` calls into `src/host/`: %s. Nothing outside "
                        "`src/host/` calls a function of `host` (HOST.md H-2, "
                        "B-17): a function that needs \"now\" takes it as a "
                        "parameter (S-9)." % (n, src[f]))
            for where, what in odd:
                problems.append(
                    "`%s` holds %s%s, and nobody can read what it calls. A "
                    "function of `ntime` outside `src/host/` takes no "
                    "callback (a layout is data, not a callback: SAFETY.md "
                    "§1, D-018) and writes no assembly, so S-7's claim is "
                    "about every call it makes; call the function by its "
                    "name." % (n, what, "" if where == n
                               else " (in `%s`, which it reaches)" % where))
    if any(_ir_module(n) in host for n in fns) and not host_reach:
        problems.append(
            "check_call_edges read the emission's `src/host/` and found it "
            "reaching nothing outside the allowlist. H-1's clocks read the "
            "kernel, so this reader is not reading the emission's calls, and "
            "its silence above is evidence of nothing.")
    declares = got[1]
    for sym in sorted(CALL_EDGE_ALLOW):
        if sym not in declares:
            problems.append(
                "`CALL_EDGE_ALLOW` holds `%s`, which the emission does not "
                "declare: a row that outlived its symbol (V-1c). Remove it, or "
                "name the symbol the pinned runtime calls it now." % sym)
    for pat in CALL_EDGE_INTRINSICS:
        if not any(re.match("(?:%s)$" % pat, d) for d in declares):
            problems.append(
                "`CALL_EDGE_INTRINSICS` holds `%s`, which matches nothing the "
                "emission declares: a row that outlived its family (V-1c)."
                % pat)
    declared = _declared_functions(tree)
    emitted = {(_ir_module(n), n[len("npk.%s." % _ir_module(n)):])
               for n in umbrella}
    plain = [d for d in declared if not d[3]]
    for rel, mod, name, _generic in plain:
        if (mod, name) not in emitted:
            problems.append(
                "%s declares `%s`, and the emission defines no `npk.%s.%s`: "
                "the umbrella does not reach it, or the pinned compiler names "
                "its functions otherwise. Either way this reading has not read "
                "it, and a function no reading reaches is one the purity and "
                "width claims say nothing about." % (rel, name, mod, name))
    # EVERY GENERIC FUNCTION `src/` DECLARES, HELD TO AN INSTANCE (TM-254). A
    # generic's instance is `npk.<module>.<name><...>`; one in either emission
    # will do, and none is a finding -- the instances' emission absent first.
    generic = [d for d in declared if d[3]]
    instanced = {(_ir_module(n), _ir_source_name(n)) for n in fns if "<" in n}
    if generic and inst is None:
        problems.append(
            "check_call_edges read no instances' emission at %s, and `src/` "
            "declares %d generic function(s). `run.py`'s step 7 emits `%s` "
            "there, beside the umbrella, so that every generic function of "
            "`src/` is read as the rest are (TM-254); a check that read "
            "nothing has checked nothing (V-1b)."
            % (ipath, len(generic), INSTANCES_ROOT))
    elif generic:
        for rel, mod, name, _generic in generic:
            if (mod, name) not in instanced:
                problems.append(
                    "%s declares the generic `%s`, and no emission this check "
                    "reads holds an instance of it, `npk.%s.%s<...>`. `%s` "
                    "instantiates every generic function `src/` declares, so "
                    "that its calls are read as every other function's are "
                    "(OPEN_QUESTIONS.md O-X12, TM-254): call `%s` there, at a "
                    "type its bounds admit, in the same commit. A function no "
                    "reading reaches is one the purity and width claims say "
                    "nothing about." % (rel, name, mod, name, INSTANCES_ROOT,
                                        name))
    outside = sorted(s for s in reached if not _allowed(s))
    headline = ("%d function(s) of src/'s modules in the emissions, %d outside "
                "src/host/, reaching %d runtime symbol(s), %d outside the "
                "reviewed allowlist; src/host/ reaches %s; %d of %d non-generic "
                "function(s) src/ declares in the umbrella's, %d of %d generic "
                "in the instances' (%s)"
                % (len(fns), len(starts), len(reached), len(outside),
                   ", ".join(sorted(host_reach)) or "nothing outside it",
                   sum(1 for d in plain if (d[1], d[2]) in emitted), len(plain),
                   sum(1 for d in generic if (d[1], d[2]) in instanced),
                   len(generic), INSTANCES_ROOT))
    return Result("check_call_edges", headline, problems)


# ---------------------------------------------------------------------------
# check_wide_types -- `OPEN_QUESTIONS.md` O-X11, answered (TM-251)
# ---------------------------------------------------------------------------

# THE SECOND READING OF N-20, FROM THE SAME EMISSION. `check_int128_sites`
# reads a wide type's name and a literal's width, so a wide value no width is
# spelled for passes it -- a call's result: in a function §5 does not mark,
# `((raw wide()) * (raw wide())) =>! int64`, `wide` a marked `int256()`,
# multiplies in `int256` and spells neither (O-X11, measured at cycle 0.3.0's
# verification). The emission spells every type: `npkc` writes that product
# as `llvm.smul.with.overflow.i256` of the two calls' results. So this reads
# every integer type wider than `i64` in each function of a module of `src/`
# the emission defines -- a value, an operand, a parameter, a result -- and
# holds it to the functions §5 marks, read by `int128_sites` as
# `check_int128_sites` reads them; and every global of `src/`'s modules, where
# a wide value is one nobody's obligation names.
#
# BESIDE THE SPELLING CHECK, NEVER INSTEAD OF IT (TM-246's reason): the
# emission is a claim about the lowering, which a later `npkc` may change -- a
# literal product folded at emission would vanish from here and stay spelled
# there. What this one cannot read is `check_call_edges`' limit: a generic
# function nobody instantiates in the umbrella. And a mark that outlived its
# reason is the spelling check's to fail; here a marked function the emission
# defines with no wide type is named in the headline. (Since cycle 0.3.2 it
# reads `INSTANCES` too, the emission that holds an instance of every generic
# function `src/` declares, so "nobody instantiates" names no function of
# `src/` -- TM-254.)
_IR_WIDE = re.compile(r"(?<![A-Za-z0-9_.%@$\"])i([0-9]+)(?![A-Za-z0-9_])")


def _ir_widths(text):
    """The integer widths past 64 an IR text holds, sorted."""
    return sorted({int(w) for w in _IR_WIDE.findall(text) if int(w) > 64})


def check_wide_types(tree, emission=None, instances=None, **_):
    """Every integer type wider than `i64` in `npkc`'s emission of a function
    of `src/` stands in a function `SPAN_MODEL.md` §5 marks, and in no global
    of `src/`'s modules -- N-20's wide values, spelled or not (TM-251). The
    emissions are the umbrella's and, since cycle 0.3.2, `INSTANCES`, where
    every generic function `src/` declares has an instance (TM-254)."""
    path = emission or os.path.join(tree, EMISSION)
    got = read_emission(path)
    if got is None:
        return _no_emission("check_wide_types", path)
    inst = read_emission(instances or os.path.join(tree, INSTANCES))
    defines, globs = dict(got[0]), dict(got[2])
    if inst is not None:
        for n, body in inst[0].items():
            defines.setdefault(n, body)
        for g, init in inst[2].items():
            globs.setdefault(g, init)
    sites, problems = int128_sites(tree)
    problems = list(problems)
    mods, _host = _src_modules(tree)
    fns = sorted(n for n in defines if _ir_module(n) in mods)
    holders = set()
    for n in fns:
        widths = _ir_widths(defines[n])
        if not widths:
            continue
        name = _ir_source_name(n)
        holders.add(name)
        if name not in sites:
            problems.append(
                "`%s` holds %s in npkc's emission, and §5's table marks no "
                "`int128` site in `%s` (SPAN_MODEL.md N-20). A wide value "
                "nobody reasoned about is the thing N-20 forbids, spelled or "
                "not -- a call's result is wide with no width written: compute "
                "in `int64` with its own range check, or mark the row -- with "
                "its answer -- in the same commit."
                % (n, ", ".join("`i%d`" % w for w in widths), name))
    for g in sorted(globs):
        if _ir_module(g) in mods and _ir_widths(globs[g]):
            problems.append(
                "`%s` is a module-level value of %s in npkc's emission: a "
                "wide value nobody's obligation names (N-20). Move it into "
                "the function that needs it, and mark that function's row."
                % (g, ", ".join("`i%d`" % w for w in _ir_widths(globs[g]))))
    emitted = {_ir_source_name(n) for n in fns}
    quiet = sorted(s for s in sites if s in emitted and s not in holders)
    absent = sorted(s for s in sites if s not in emitted)
    headline = ("%d of %d function(s) of src/'s modules in the emissions hold "
                "an integer wider than i64%s; %d site(s) §5 marks, %d not in "
                "them%s%s"
                % (len(holders), len(fns),
                   " (" + ", ".join(sorted(holders)) + ")" if holders else "",
                   len(sites), len(absent),
                   " (" + ", ".join(absent) + ")" if absent else "",
                   "; marked and holding none: " + ", ".join(quiet) if quiet else ""))
    return Result("check_wide_types", headline, problems)


# ---------------------------------------------------------------------------
# check_emitters_allocate_nothing -- `FORMAT_MODEL.md` F-11 (TM-280)
# ---------------------------------------------------------------------------

# F-11 READ FROM THE EMISSION. What every function of `src/fmt/` calls is
# followed through the library's own functions, the prelude, the glue and every
# global, and the walk stops at ONE place, `bytes_reserve`, where a `Bytes` grows
# (F-10). Everything else it reaches must hand back no new memory: a `string`
# built for one field and copied into the sink is the fault F-11 names, and it is
# a call of one of these.
#
# EVERY FUNCTION THE EMISSION HOLDS, AND NOT A LIST READ FROM THE SOURCE. The
# first draft read the declarations with a `Bytes->` parameter, and a sink can
# arrive otherwise; the second looked each declaration's name up, and a trait's
# method or an inline module's function of that name was read as the other. The
# emission names every body once, `npk.fmt.` in front, so its own list has neither
# gap. The layout's three builders are excused by their whole symbol, because a
# layout owns its parts and its pool; the reason is re-derived on every run
# (TM-137): one that reaches no allocator is a finding.
#
# The rows are `CALL_EDGE_ALLOW`'s that hand back new memory. `npk_dalloc` gives
# memory back and the three `mem*` move it, so they are no allocation;
# `npk_string_equals` answers a `bool`.
SINK_GROWS = "npk.bytes.bytes_reserve"
LAYOUT_BUILDERS = ("npk.fmt.layout_new", "npk.fmt.layout_push",
                   "npk.fmt.layout_lit")
_NO_NEW_MEMORY = ("npk_dalloc", "memcpy", "memmove", "memset",
                  "npk_string_equals")


def allocators():
    """The runtime symbols that hand back new memory, from the one list."""
    return {s for s, kind in CALL_EDGE_ALLOW.items()
            if kind in ("allocation", "string") and s not in _NO_NEW_MEMORY}


def check_emitters_allocate_nothing(tree, emission=None, **_):
    """No function of `src/fmt/` but a layout's three builders reaches new memory
    other than by growing a `Bytes`, in `bytes_reserve` (F-10, F-11, TM-280).

    WHAT IT READS: every function of the modules of `src/fmt/` that `npkc`'s
    emission of the umbrella defines, before `opt`, and the emission must define at
    least the ones those files declare. A call it follows is a call by name; one
    through a value, and an arena's, is refused by `check_call_edges`, which reads
    the same emission. WHAT IT CANNOT READ: WHICH `Bytes` grew. A function that
    wrote into a layout's pool would pass where the sink's growth does; a buffer of
    its own would not, since `bytes_init` allocates. And a generic function, which
    the umbrella's emission holds no instance of: `src/fmt/` declares none, and one
    that it gains is a finding here.

    AND A POSITIVE CONTROL ON EVERY RUN, two halves: `bytes_reserve` itself
    reaches an allocator, or the one place the walk stops is no longer where a
    buffer grows; and where there are functions to read, one of them reaches it,
    or this reader is not reading the calls."""
    path = emission or os.path.join(tree, EMISSION)
    got = read_emission(path)
    if got is None:
        return _no_emission("check_emitters_allocate_nothing", path)
    defines, declares, globs = got
    new = allocators()

    def walk(start, stop):
        """`({allocator: path}, stopped)` from `start`."""
        via, todo, found, stopped = {start: None}, [start], {}, False
        while todo:
            x = todo.pop(0)
            for r in sorted(_ir_refs(x, defines.get(x, globs.get(x, "")))):
                if r == stop:
                    stopped = True
                elif r not in via:
                    via[r] = x
                    if r in new:
                        found[r] = _path(via, r)
                    elif r in defines or r in globs:
                        todo.append(r)
        return found, stopped

    problems, n, excused, growing = [], 0, 0, 0
    mods = {os.path.basename(r)[:-len(".npk")] for r in src_files(tree)
            if r.startswith("src/fmt/")}
    for rel, mod, name, _generic in _declared_functions(tree):
        if mod in mods and "npk.%s.%s" % (mod, name) not in defines:
            problems.append(
                "%s declares `%s`, and the emission defines no `npk.%s.%s`, so "
                "nothing here read whether it allocates." % (rel, name, mod, name))
    for sym in sorted(d for d in defines if _ir_module(d) in mods):
        found, stopped = walk(sym, SINK_GROWS)
        if sym in LAYOUT_BUILDERS:
            excused += 1
            if not found and not stopped:
                problems.append(
                    "`%s` is excused as a layout's builder, which allocates, and "
                    "it reaches no new memory: the reason is gone. Take it out of "
                    "`LAYOUT_BUILDERS`." % sym)
            continue
        n += 1
        growing += stopped
        for a in sorted(found):
            problems.append(
                "`%s` reaches `%s`, past `bytes_reserve`: %s. A function of `fmt` "
                "appends to the caller's buffer and builds nothing on the way "
                "(FORMAT_MODEL.md F-11); a formatter that allocated per field "
                "would allocate per line of a log." % (sym, a, found[a]))
    if n and not growing:
        problems.append(
            "check_emitters_allocate_nothing read %d function(s) and found none "
            "reaching `%s`, where a sink grows. Either none appends, or this "
            "reader is not reading the emission's calls." % (n, SINK_GROWS))
    if n and not walk(SINK_GROWS, None)[0]:
        problems.append(
            "`%s` reaches no allocator, so the one place this check stops at is "
            "not where a sink grows, and its silence above says nothing."
            % SINK_GROWS)
    return Result("check_emitters_allocate_nothing",
                  "%d function(s) of `src/fmt/` read for memory made outside "
                  "`bytes_reserve`, %d finding(s); %d builder(s) of a layout "
                  "excused, re-derived" % (n, len(problems), excused), problems)


# ---------------------------------------------------------------------------
# check_specs_current -- REPORTS, DOES NOT FAIL
# ---------------------------------------------------------------------------

# Rule prefix -> the document that declares it, and the shape a declaration
# takes there. The compiler's own `D-nnn` decisions are DELIBERATELY ABSENT:
# they are declared in a repository this one may only read, the authority is the
# pinned commit rather than that repository's moving tree (W-18), and a check
# that silently answered "resolved" from an unpinned checkout would be worse
# than no check. They are cited here by number and verified by reading.
CITATION_SOURCES = {
    "TM": ("meta/DECISIONS.md", r"^### TM-%s\b"),
    "S": ("meta/specs/SAFETY.md", r"^\*\*Rule S-%s\b"),
    "B": ("meta/specs/BUILD.md", r"^\*\*Rule B-%s\b"),
    "V": ("meta/specs/TESTING.md", r"^\*\*Rule V-%s\b"),
    "M": ("meta/specs/TIME_MODEL.md", r"^\*\*Rule M-%s\b"),
    "Z": ("meta/specs/ZONE_MODEL.md", r"^\*\*Rule Z-%s\b"),
    "N": ("meta/specs/SPAN_MODEL.md", r"^\*\*Rule N-%s\b"),
    "F": ("meta/specs/FORMAT_MODEL.md", r"^\*\*Rule F-%s\b"),
    "C": ("meta/specs/CALENDAR.md", r"^\*\*Rule C-%s\b"),
    "H": ("meta/specs/HOST.md", r"^\*\*Rule H-%s\b"),
    "K": ("meta/specs/COMPAT.md", r"^\*\*Rule K-%s\b"),
}
# The specification's own list of its documents. One it names and the tree does not hold
# fails the run, as a stale exemption does and a citation does not: with it gone, every rule it declared would go
# unread in silence (cycle 0.8.4, TM-317). `P-` is not above, because the plans number their
# own items so.
SPEC_INDEX = "meta/specs/README.md"
# A RULE'S NUMBER HAS THREE DIGITS AT MOST, which keeps an offset's text, a `Z` and then four, out of it.
# A citation's ENDS ARE ASCII LOOK-AROUNDS, NOT `\b` (cycle 0.1.5's second
# half, TM-206). This scanner reads every kind of file through `lexical.read`,
# one character per BYTE (TM-199), so in UTF-8 prose the lead byte of any
# multi-byte character is a latin-1 LETTER -- an em dash's 0xE2 is `â` -- and a
# `\b` after `TM-107` then an em dash, or `S-4b` then a curly apostrophe, found
# no boundary there: the citation was neither counted nor resolved nor reported
# (the first half's execution finding 1, the audit's C11). ASCII look-arounds
# read the same under either decoding.
_CITATION = re.compile(r"(?<![A-Za-z0-9_])(TM|S|B|V|M|Z|N|F|C|H|K)-(\d{1,3}[a-z]?)"
                       r"(?![A-Za-z0-9_])")
SPEC_SCAN_DIRS = ("meta/specs", "meta/roadmap", "harness", "src", "tests")
SPEC_SCAN_ROOT_FILES = ("CLAUDE.md", "CONTRIBUTING.md", "README.md",
                        "nitpick.toml", "meta/DECISIONS.md",
                        "meta/OPEN_QUESTIONS.md")

# EXEMPTIONS ARE NAMED, CARRY THEIR REASON, AND ARE DIFFED IN BOTH DIRECTIONS
# (V-1c). Both of these were found by this check's FIRST run, and neither is a
# stale citation -- which is exactly why they are written down rather than
# filtered out by a cleverer pattern that would also hide a real one.
#
# `(file, rule)` -> why. `(file, None)` exempts the whole file.
CITATION_EXEMPT = {
    ("meta/roadmap/done/0.0/0.0.0.md", "S-23"):
        "it cites the SIBLING library's rule, and the sentence says so: "
        "\"The sibling `nitpick-regex`'s own S-23 table omits it too\". Every "
        "library in this ecosystem numbers its own `S-` rules, so the "
        "namespaces collide by design; a cross-repository citation is verified "
        "by reading that repository, and this one was.",
    ("meta/roadmap/done/0.0/0.0.3.md", "S-23"):
        "cycle 0.0.3's execution record quotes the citation above while "
        "recording that this check found it on its first run and that it "
        "resolves in the sibling library. The finding is the entry directly "
        "above this one; this is the write-up of it.",
    # THE THREE THAT WERE REPORTED ON EVERY RUN SINCE CYCLE 0.4.0b, read at cycle 0.8.4.
    ("meta/roadmap/0.4/0.4.0b.md", "B-011"):
        "that record's short form of the compiler's `NITPICK-BORROW-011`, in its table of sites.",
    ("meta/roadmap/0.4/0.4.0b.md", "S-23"):
        "the rule its plan reserved a number for, had a header's pointer been crossed; none was, so "
        "the rule was never written (TM-266), and one of the nine is `nitpick-regex`'s.",
    ("meta/roadmap/0.4/0.4.0b.md", "S-26"):
        "`nitpick-regex`'s rule, whose shape that plan took; its own text says whose it is.",
}
# THERE IS NO WHOLE-FILE EXEMPTION IN THIS TABLE ANY MORE, and that is a rule
# rather than a coincidence (TM-145). `harness/selfcheck.py` had one, excused
# for containing "DELIBERATELY dangling citations" as its fixtures -- and
# `checks.py:737` marks a whole-file entry excused as long as the FILE EXISTS,
# so the reason was never re-derived. That is TM-137's shape exactly, in the
# mechanism written to prevent it, and it silently un-checked the eleven real
# citations in that file. The fixtures are now ASSEMBLED from pieces
# (`"TM-" + "999"`), so they are invisible to the scanner and no exemption is
# needed. Reach for that first; a whole-file exemption is a hole that cannot
# expire.
#
# And this file, which cannot explain an exemption without spelling the rule it
# excuses. Per-rule rather than whole-file, so every OTHER citation in this file
# is still resolved -- there are a dozen and they are the reasons the checks
# give when they fail.
for _r in ("S-23", "S-26", "B-011", "S-77", "TM-999"):
    CITATION_EXEMPT[("harness/checks.py", _r)] = (
        "named in this file's own exemption table while explaining why it is "
        "excused elsewhere. Exempting the whole file would stop the dozen "
        "REAL citations in it being checked.")
del _r


def check_specs_current(tree, **_):
    """Cited rule identifiers that no longer resolve. REPORTS them, and fails on a document the
    specification's index lists and the tree does not hold, and on a stale exemption.

    It does not fail on purpose: a citation can be wrong in two ways -- the rule
    was renumbered, or the citation was a typo -- and neither is a reason to
    stop a build. It is the check that keeps a document set honest as it grows,
    and it is worth having at cycle 0.0 precisely because the citations are
    dense here before any code exists.
    """
    gone = []
    index = os.path.join(tree, *SPEC_INDEX.split("/"))
    if not os.path.isfile(index):
        if os.path.isfile(os.path.join(tree, "harness", "run.py")):     # ours, and no scratch tree
            gone.append("%s is not there, and it is what lists the others." % SPEC_INDEX)
    else:
        for n in sorted(set(re.findall(r"\]\(([A-Z_]+\.md)\)", lexical.read(index)))):
            if not os.path.isfile(os.path.join(os.path.dirname(index), n)):
                gone.append("%s lists `%s`, which is not there." % (SPEC_INDEX, n))
    declared = {}
    for prefix, (relpath, pattern) in CITATION_SOURCES.items():
        path = os.path.join(tree, relpath)
        if not os.path.isfile(path):
            continue
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        found = set()
        for line in text.splitlines():
            m = re.match(pattern.replace("%s", r"(\d+[a-z]?)"), line)
            if m:
                found.add(m.group(1))
        declared[prefix] = found

    targets = []
    for rel in SPEC_SCAN_ROOT_FILES:
        if os.path.isfile(os.path.join(tree, rel)):
            targets.append(rel)
    for d in SPEC_SCAN_DIRS:
        base = os.path.join(tree, d)
        if not os.path.isdir(base):
            continue
        for dirpath, dirs, names in os.walk(base):
            dirs[:] = sorted(x for x in dirs if x != "__pycache__")
            for n in sorted(names):
                if n.endswith((".md", ".npk", ".py", ".toml", ".txt")):
                    targets.append(
                        os.path.relpath(os.path.join(dirpath, n), tree)
                        .replace(os.sep, "/"))

    # THE EXEMPTIONS NAME FILES IN THIS REPOSITORY, so they apply to it and to
    # no other tree. `selfcheck.py` runs this check over scratch trees that
    # contain none of them, and a both-directions diff would report all four as
    # stale every time -- the same fault `EXPECT_EXEMPT` had, found on the same
    # run. See `run.py`'s `exemptions_for`.
    exempt = (CITATION_EXEMPT if os.path.abspath(tree) == REPO else {})

    unresolved, cited, excused = {}, 0, set()
    for rel in sorted(set(targets)):
        if (rel, None) in exempt:
            excused.add((rel, None))
            continue
        # Every kind of file this scans is read as bytes and split at `\n`
        # alone (TM-199), so a line number here is `git grep -n`'s.
        lines = lexical.read(os.path.join(tree, rel)).split("\n")
        for lineno, line in enumerate(lines, 1):
            for prefix, number in _CITATION.findall(line):
                if prefix not in declared:
                    continue
                cited += 1
                if number in declared[prefix]:
                    continue
                rule = "%s-%s" % (prefix, number)
                if (rel, rule) in exempt:
                    excused.add((rel, rule))
                    continue
                # A lettered suffix inherits its parent's declaration only
                # when the parent declares it; `S-4b` IS declared as a rule
                # of its own in this tree, so no inheritance is assumed.
                unresolved.setdefault(rule, []).append("%s:%d"
                                                       % (rel, lineno))

    reports = []
    for rule in sorted(unresolved):
        where = unresolved[rule]
        reports.append("%s cited at %d site(s), first %s -- no `%s` declares it"
                       % (rule, len(where), where[0],
                          CITATION_SOURCES[rule.split("-")[0]][0]))
    # THE OTHER DIRECTION (V-1c), AND IT FAILS RATHER THAN REPORTS (TM-145).
    # An exemption that outlives what it excused is how the next dangling
    # citation at that site gets excused without anyone deciding to excuse it.
    # This check REPORTS an unresolved citation on purpose -- a renumbering is
    # not a reason to stop a build -- but a stale exemption is a different
    # animal: it is V-1c's both-directions rule, which is a FAILURE everywhere
    # else in this harness, and it is the one thing here a green run would
    # otherwise hide. It matters concretely at a cycle close: two of this
    # table's keys are `meta/roadmap/done/0.0/...` paths, and archiving the cycle
    # moves them.
    problems = []
    for key in sorted(exempt, key=lambda k: (k[0], k[1] or "")):
        if key not in excused:
            problems.append(
                "stale exemption: CITATION_EXEMPT names %s%s and nothing there "
                "needed excusing. An exemption that outlives what it excused "
                "silently excuses the next thing at that site (V-1c). If the "
                "file MOVED -- a cycle archived into meta/roadmap/done/, say --"
                " the key moves with it."
                % (key[0], "" if key[1] is None else " / " + key[1]))
    headline = ("%d citation(s) over %d file(s); %d declared rule(s) across %d "
                "document(s); %d unresolved, %d stale exemption(s)"
                % (cited, len(set(targets)),
                   sum(len(v) for v in declared.values()), len(declared),
                   len(unresolved), len(problems)))
    return Result("check_specs_current", headline, gone + problems, reports)


# ---------------------------------------------------------------------------
# the registry
# ---------------------------------------------------------------------------

# LIVE: run on every full invocation, and each one FAILS the run.
# `check_specs_current` reports citations, and fails on a missing document or a stale exemption.
# ---------------------------------------------------------------------------
# check_denominators -- TESTING.md V-1g / TM-142
# ---------------------------------------------------------------------------

# The directories no sweep in this repository enters. Kept here rather than in
# `run.py` so that one walk answers for the runner and for this check; two
# walks that could disagree about what "every `.npk` in the tree" means is the
# defect this check exists to prevent, one level up.
WALK_SKIP = {".git", ".internal", "build", "__pycache__"}

# AND A NESTED REPOSITORY IS NOT THIS TREE (TM-146). Found by CI's FIRST RUN,
# which is the only place it could be found: `.github/workflows/ci.yml` checks
# the pinned compiler out at `<workspace>/.nitpick`, because `actions/checkout`
# cannot place a `path:` outside the workspace. Every whole-tree sweep here
# then walked the entire compiler -- hundreds of `.npk` reported as
# "unowned .npk", `npk_total` wrong by hundreds, and `run_parse` putting the
# compiler's own source in front of `npkc` one file at a time.
#
# The rule is by SHAPE and not by name, because the next tool checked out
# beside it will not be called `.nitpick`: a directory holding a `.git` entry
# is a separate repository and is not this tree. `.nitpick` is named as well,
# so a checkout made without `.git` (an export, a tarball) is caught too.
#
# AND THE PRUNING IS NEVER SILENT. `nested_repos()` returns what was pruned and
# `run.py` prints it beside the denominator, because "78 files, 1 nested
# repository pruned" and "78 files" are different statements and only the first
# can be checked (V-1b).
VENDORED = {".nitpick"}


def _is_nested_repo(path, name):
    return name in VENDORED or os.path.exists(os.path.join(path, ".git"))


def nested_repos(root):
    """Directories pruned as separate repositories, repo-relative and sorted."""
    out = []
    for dirpath, dirs, _names in os.walk(root):
        keep = []
        for d in sorted(dirs):
            if d in WALK_SKIP:
                continue
            full = os.path.join(dirpath, d)
            if _is_nested_repo(full, d):
                out.append(os.path.relpath(full, root).replace(os.sep, "/"))
            else:
                keep.append(d)
        dirs[:] = keep
    return sorted(out)

# `[[sweep: name=N]]`. Deliberately ugly, deliberately greppable, and it
# renders as nothing in markdown. Its spaces are ASCII `[ \t]`, not `\s`, since
# the close's second half (TM-206): this scanner reads every file one character
# per byte (TM-199), where `\s` also matches the bytes 0x85 and 0xA0 -- halves
# of UTF-8 characters -- so the pattern read differently under the two
# decodings. No tag in the tree spells anything but a space there.
_SWEEP_MARK = re.compile(r"\[\[sweep:[ \t]*([a-z_]+)[ \t]*=[ \t]*(-?\d+)[ \t]*"
                         r"\]\]")

_TAGGABLE = (".md", ".py", ".toml", ".yml", ".yaml", ".npk", ".txt")

# The `sweep` stage's directory (`BUILD.md` §3). `denominators()` measures the
# domain each member there DECLARES, as `domain_<stem>` (cycle 0.1.2).
SWEEP_DIR = "tests/unit/sweep"


def _walk(root):
    """`os.walk` with this repository's pruning: skipped dirs and nested repos."""
    for dirpath, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs
                         if d not in WALK_SKIP
                         and not _is_nested_repo(os.path.join(dirpath, d), d))
        yield dirpath, dirs, names


def all_npk(root):
    """Every `.npk` in the tree, repository-relative, sorted. ONE walk."""
    found = []
    for dirpath, _dirs, names in _walk(root):
        for n in sorted(names):
            if n.endswith(".npk"):
                found.append(os.path.relpath(os.path.join(dirpath, n), root)
                             .replace(os.sep, "/"))
    return sorted(found)


def denominators(tree, extra=None):
    """The numbers the documents keep quoting, MEASURED. `{name: value}`.

    Everything here is derived from the directory, so this check is a pure
    function of a tree and can be commissioned like the rest (V-14c). The two
    values that need the manifest -- how many files the `[[test]]` entries
    select, and how many sources the library entry reaches -- are handed in by
    `run.py` as `extra`, because computing them here would mean a second copy
    of `select()`.
    """
    files = all_npk(tree)
    src = [f for f in files if f.startswith("src/")]
    tests = [f for f in files if f.startswith("tests/")]
    probe = [f for f in tests
             if f.startswith("tests/probe/") and f.count("/") == 2]
    d = {
        "npk_total": len(files),
        "npk_src": len(src),
        "npk_tests": len(tests),
        "npk_examples": len([f for f in files if f.startswith("examples/")]),
        "npk_elsewhere": len([f for f in files
                              if not f.startswith(("src/", "tests/", "examples/"))]),
        "probe_dir": len(probe),
        "defect_total": len([f for f in tests
                             if f.startswith("tests/probe/defect/")]),
        "support_total": len([f for f in tests
                              if f.startswith("tests/probe/support/")]),
    }
    # THE MARKER SPLIT IS READ THROUGH `stages.read`, the same parser the suite
    # dispatches on, so the count and the dispatch cannot disagree about what a
    # header says -- which is TM-121's rule applied to a denominator.
    for label, group in (("probe", probe), ("tests", tests)):
        n_exit = n_error = n_none = 0
        for rel in group:
            try:
                e = stages.read(tree, rel)
            except stages.MarkerError:
                n_none += 1
                continue
            if e.is_refusal:
                n_error += 1
            else:
                n_exit += 1
        d[label + "_exit"] = n_exit
        d[label + "_error"] = n_error
        d[label + "_nomarker"] = n_none
    # THE FILES WHOSE MANAGED MEMORY IS ASSERTED -- cycle 0.1.4b, TM-184 and
    # TM-186. Every statement of how many there are is TAGGED, so the day a
    # subcycle bounds another file the sentences are held to it, as every
    # other count here is (TM-142).
    heap_n = cap_n = 0
    for rel in tests:
        try:
            e = stages.read(tree, rel)
        except stages.MarkerError:
            continue                  # `check_expect_headers` names the file
        heap_n += 1 if e.heap else 0
        cap_n += 1 if e.cap else 0
    d["heap_bounded"] = heap_n
    d["cap_belted"] = cap_n
    # THE DOMAIN EACH `sweep` MEMBER DECLARES, as `domain_<stem>` -- cycle
    # 0.1.2, `TESTING.md` V-1h. A member's `// sweep-count:` is the test's
    # statement of a number the specifications state too (7 304 484 days in
    # `CALENDAR.md` §2, 239 988 months in `TESTING.md` V-2), and the `sweep`
    # stage holds the program's printed count to it (TM-122). Measured here,
    # every statement of it can be TAGGED, which makes the test's number and
    # the specification's one list: `probe07` asserted the range's right first
    # day for three weeks beside a `CALENDAR.md` that stated the wrong one,
    # and nothing compared the two (TM-161). A stem outside `[a-z_]` could not
    # be named by a tag (`_SWEEP_MARK`); no member's is.
    for rel in tests:
        if not rel.startswith(SWEEP_DIR + "/") or rel.count("/") != 3:
            continue
        try:
            e = stages.read(tree, rel)
        except stages.MarkerError:
            continue                  # `check_expect_headers` names the file
        if e.sweep_count is not None:
            d["domain_" + os.path.basename(rel)[:-4]] = e.sweep_count
        d["sweep_members"] = d.get("sweep_members", 0) + 1
    # THE ZONE TABLES' SIZES, which `ZONE_MODEL.md` states and nothing measured (cycle 0.8.4).
    zoned = os.path.join(tree, *TZDB.split("/"))
    if os.path.isfile(zoned):
        rows, broken = read_tzdb(lexical.read(zoned))
        if not broken:
            for what, size in (("TRANSITIONS", 16), ("TYPES", 8), ("ZONES", 28), ("POSIX_RULES", 32),
                               ("NAME_POOL", 1), ("ABBR_POOL", 1)):
                d["zone_" + what.lower()] = len(rows[what])
                d["zone_bytes"] = d.get("zone_bytes", 0) + size * len(rows[what])
    lib = os.path.join(tree, "src", "lib.npk")
    if os.path.isfile(lib):
        # THE COMPILER'S COUNT (TM-199): every `pub use` that is code, however
        # it is spaced -- where this counted every LINE that began with the
        # words, a `pub use` inside a `/* */` included.
        d["lib_reexports"] = sum(
            1 for _, _, pub in lexical.imports(lexical.read(lib)) if pub)
    # THE ARM BILLS `SAFETY.md` S-4 PUBLISHES, one per public module, as
    # `arms_<module>` -- the umbrella's is `arms_lib` (cycle 0.1.5's second
    # half, the audit's C6; TM-205). The bill is `arms.compute_bill`'s, from
    # SOURCE, and `check_failsafe_arms` holds that to `NITPICK-REACH-003`'s own
    # list on every full run, so on a green run this number is the compiler's.
    # Until the close's second half nothing read the totals S-4 and the summary
    # pages WRITE -- S-4 said its row "cannot go stale in silence" and it could:
    # the generated bill was checked and the written one was not. Every
    # present-tense statement of one is tagged now, and this is what the tag is
    # held to. Imported here and not at the top, because `arms` imports THIS
    # module.
    import arms as arms_mod
    for rel in arms_mod.public_modules(tree):
        d["arms_" + os.path.basename(rel)[:-4]] = len(
            arms_mod.compute_bill(tree, rel)[0])
    # THE FAMILY'S THREE NUMBERS -- `TESTING.md` V-1a's arithmetic (cycle 0.2.3a,
    # TM-227): §2's rows, the live ones -- `LIVE` and what `run.py` drives
    # outside step 5 -- and the pending ones, as `check_check_registry` reads the
    # four statements. V-1a carried them untagged, and they went stale inside
    # cycle 0.1 (TM-201); tagged, they are held to the family on every run.
    # Absent from a tree that holds neither the document nor the harness -- a
    # self-check plant's.
    reg = registry(tree)
    if reg is not None and None not in (reg["rows"], reg["live"],
                                         reg["pending"], reg["driven"]):
        d["family_rows"] = len(reg["rows"])
        d["family_live"] = len(reg["live"]) + len(reg["driven"])
        d["family_pending"] = len(reg["pending"])
    d.update(extra or {})
    return d


def check_denominators(tree, extra=None, **_):
    """Every number TAGGED in a document equals what the sweep measures.

    THE NUMBERS TRAVEL, AND NOTHING USED TO CATCH THEM (TM-142). The tree went
    from 50 `.npk` to 78 across cycles 0.0.4 and 0.0.5, and ELEVEN sites in six
    live files still carried the 0.0.3 figures -- `run.py`'s own header, two
    docstrings in `stages.py`, `BUILD.md`, `TESTING.md`, `nitpick.toml` and
    `OPEN_QUESTIONS.md`. The harness PRINTS every denominator on every run
    (V-1b) and no document was ever diffed against the print, so a reader had
    two numbers and no way to tell which was current.

    THE MECHANISM IS NARROWER THAN "EVERY NUMBER IN EVERY DOCUMENT", AND THE
    NAME SAYS SO. It cannot read prose; it checks the numbers somebody TAGGED
    `[[sweep: name=N]]`. A new untagged number is not covered -- that is the
    honest limit, and it is why the marker is ugly enough to notice in review.
    What it does guarantee is that a tagged number cannot go stale in silence,
    which is exactly what these eleven did.

    It is the shape `check_error_budget` already uses on `SAFETY.md` §2: the
    document is the thing read, the tree is the authority, and the diff is the
    check.
    """
    known = denominators(tree, extra)
    problems, tagged, files_seen = [], 0, 0
    for dirpath, _dirs, names in _walk(tree):
        for n in sorted(names):
            if not n.endswith(_TAGGABLE):
                continue
            path = os.path.join(dirpath, n)
            rel = os.path.relpath(path, tree).replace(os.sep, "/")
            files_seen += 1
            # Bytes, and `\n` the only line end (TM-199): a line number here
            # is `git grep -n`'s, for every kind of file this reads.
            for lineno, line in enumerate(lexical.read(path).split("\n"), 1):
                for m in _SWEEP_MARK.finditer(line):
                    name, claimed = m.group(1), int(m.group(2))
                    tagged += 1
                    if name not in known:
                        problems.append(
                            "%s:%d tags `%s`, which this sweep does not "
                            "measure. A tag naming nothing is excused by "
                            "nothing. Known: %s"
                            % (rel, lineno, name, ", ".join(sorted(known))))
                    elif known[name] != claimed:
                        problems.append(
                            "%s:%d says %s = %d; the tree says %d. The "
                            "tree is the authority (TM-002). Either the "
                            "sentence is stale, or the tree grew a file "
                            "nobody meant to add."
                            % (rel, lineno, name, claimed, known[name]))
    headline = ("%d tagged number(s) over %d file(s), against %d measured "
                "denominator(s)" % (tagged, files_seen, len(known)))
    res = Result("check_denominators", headline, problems)
    res.reports.append("measured: %s"
                       % "  ".join("%s=%d" % kv for kv in sorted(known.items())))
    return res


# ---------------------------------------------------------------------------
# the functions in `src/`, as declared -- for the two checks below
# ---------------------------------------------------------------------------

_FUNC_DECL = re.compile(r"(?<![A-Za-z0-9_.])func%s*:%s*([A-Za-z_][A-Za-z0-9_]*)"
                        % (_W, _W))


def _close(code, at, open_ch, close_ch):
    """The offset just past the `close_ch` that closes the `open_ch` at `at`."""
    depth = 0
    for j in range(at, len(code)):
        if code[j] == open_ch:
            depth += 1
        elif code[j] == close_ch:
            depth -= 1
            if depth == 0:
                return j + 1
    return len(code)


def functions(tree, files=None):
    """Every `func` declared in `src/`, as `(rel, lineno, name, result, params,
    start, end)`: `result` the declared result type with its whitespace
    removed, `params` the parameter list's text, and `start`/`end` the
    declaration's extent in the blanked text -- from `func` to the `}` that
    closes its body, or its `;` when it has none.

    READ FROM BLANKED CODE AND ACROSS LINE ENDS (TM-200), so a comment or a
    literal holding `func:` or a brace is nothing here. A generic function's
    `<...>` is skipped; the result type is the text between `=` and the `(` at
    angle depth 0, where the `>` of a pointer's `->` closes nothing."""
    out = []
    for rel in (src_files(tree) if files is None else files):
        code = blank_code(lexical.read(os.path.join(tree, rel)))
        for m in _FUNC_DECL.finditer(code):
            i = m.end()
            while i < len(code) and code[i] in " \t\r\n":
                i += 1
            if i < len(code) and code[i] == "<":
                i = _close(code, i, "<", ">")
            eq = code.find("=", i)
            if eq < 0:
                continue
            j, depth = eq + 1, 0
            while j < len(code):
                c = code[j]
                if c == "<":
                    depth += 1
                elif c == ">" and depth and code[j - 1] != "-":
                    depth -= 1
                elif c == "(" and depth == 0:
                    break
                j += 1
            result = "".join(code[eq + 1:j].split())
            pend = _close(code, j, "(", ")")
            params = code[j + 1:pend - 1]
            semi, brace = code.find(";", pend), code.find("{", pend)
            if brace < 0 or 0 <= semi < brace:
                end = len(code) if semi < 0 else semi + 1
            else:
                end = _close(code, brace, "{", "}")
            out.append((rel, _line(code, m.start()), m.group(1), result,
                        params, m.start(), end))
    return out


# ---------------------------------------------------------------------------
# check_no_view_returns -- SAFETY.md S-22 (TM-109, TM-110, TM-204)
# ---------------------------------------------------------------------------

# A VIEW, for S-22: a slice -- `uint8[]`, or a slice of anything, `T[]` --
# a `cstring`, or a type that holds one: a struct declared in `src/` with such
# a field at any depth, a fixed array of one, or a type ARGUMENT that is one
# (`Vec<uint8[]>`). The last is cycle 0.2.0b's question, answered here: a
# `#[derive(Copy)]` struct holding a slice is a legal `Vec` element under
# `Vec<T: Copy>`, so a `Vec` of them hands its caller views as surely as a
# struct holding one does. A type PARAMETER -- `vec_at`'s `T` -- is no view at
# the declaration: its instantiations are its callers', and a caller that
# instantiates `Vec` at a view type is S-22's to answer where it is written.
# A pointer, `T->`, is not a view either: S-22 names a slice, a `cstring` and
# a struct holding one, and no function in `src/` returned a pointer at cycle
# 0.2.3a.
#
# AND AN OPTIONAL HOLDS WHAT IT WRAPS (cycle 0.2.4a, the cycle audit's C4).
# `uint8[]?` -- "the rest, or none", the result a parser wants first -- hands
# its caller the same view `uint8[]` does when it is not `NIL`, and it compiles
# at the pin in a consumer; until then `_SLICE`'s `[]$` and the exact `cstring`
# let `uint8[]?` and `cstring?` pass, measured. `T?` is read as its `T`.
_SLICE = re.compile(r"\[\]$")
_FIXED_ARRAY = re.compile(r"^(.*)\[[0-9A-Za-z_]+\]$")

# THE ONE NAMED EXEMPTION (TM-204), and what its reason is RE-DERIVED from on
# every run (TM-137): `name -> (file, container)`. The reason S-22 gives is "a
# container's own accessor over the container's own storage, reached through a
# pointer parameter, named here beside the rule that governs its lifetime" --
# "here" is S-22 -- so the check holds each part of that sentence to the
# tree: the function is declared in `file`; its result is a view; a parameter
# is a pointer to `container`; `container` is a struct `file` declares; and
# S-22's own text names the function. Any part false is a stale exemption, and
# a stale exemption is a failure (V-1c, TM-145).
VIEW_RETURN_EXEMPT = {
    "bytes_view": ("src/core/bytes.npk", "Bytes"),
}
_S22 = re.compile(r"^\*\*Rule S-22\b")


def _type_args(t):
    """The type arguments of `Name<A, B>`, split at depth 0; `[]` for none."""
    i = t.find("<")
    if i < 0 or not t.endswith(">"):
        return []
    args, depth, cur = [], 0, ""
    for c in t[i + 1:-1]:
        if c == "<":
            depth += 1
        elif c == ">" and cur[-1:] != "-":
            depth -= 1
        if c == "," and depth == 0:
            args.append(cur)
            cur = ""
        else:
            cur += c
    return args + [cur] if cur else args


def _view_in(t, structs, seen=()):
    """Why the type `t` is or holds a view, in a few words -- or None."""
    if t.endswith("?"):
        why = _view_in(t[:-1], structs, seen)
        return None if why is None else "an optional of a view (%s)" % why
    if _SLICE.search(t):
        return "`%s` is a slice" % t
    if t == "cstring":
        return "a `cstring`"
    if t.endswith("->"):
        return None
    m = _FIXED_ARRAY.match(t)
    if m:
        why = _view_in(m.group(1), structs, seen)
        return None if why is None else "an array of %s" % why
    for arg in _type_args(t):
        why = _view_in(arg, structs, seen)
        if why:
            return "its type argument `%s`: %s" % (arg, why)
    base = t.split("<", 1)[0]
    if base in structs and base not in seen:
        for rel, lineno, ftext in structs[base]:
            why = _view_in(_field_type(ftext), structs, seen + (base,))
            if why:
                return "`%s` holds one -- `%s` at %s:%d, %s" % (
                    base, ftext, rel, lineno, why)
    return None


def _s22_text(tree):
    """S-22's own paragraphs in `SAFETY.md`, from its rule line to the next
    rule or heading -- read as text (V-1k's third way)."""
    path = os.path.join(tree, "meta", "specs", "SAFETY.md")
    if not os.path.isfile(path):
        return ""
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().split("\n")
    out, inside = [], False
    for line in lines:
        if _S22.match(line):
            inside = True
        elif inside and (line.startswith("**Rule ") or line.startswith("#")):
            break
        if inside:
            out.append(line)
    return "\n".join(out)


def check_no_view_returns(tree, exempt=None, **_):
    """No function in `src/` returns a view but S-22's named exemption.

    `exempt` is a parameter for the reason `EXPECT_EXEMPT` is (V-14c): the
    self-check must be able to point the exemption at a tree where its reason
    is false. By default it is `VIEW_RETURN_EXEMPT` for THIS tree and nothing
    for any other, as `CITATION_EXEMPT` is.
    """
    if exempt is None:
        exempt = VIEW_RETURN_EXEMPT if os.path.abspath(tree) == REPO else {}
    files = src_files(tree)
    structs = _structs(tree, files)
    funcs = functions(tree, files)
    problems, views = [], []
    for rel, lineno, name, result, params, _s, _e in funcs:
        why = _view_in(result, structs)
        if why is None:
            continue
        views.append(name)
        if name in exempt:
            continue
        problems.append(
            "%s:%d `%s` returns `%s` -- %s. No function in `src/` returns a "
            "view (SAFETY.md S-22): a parser takes a `fixed uint8[]` -- the "
            "read-only view a string's bytes are since compiler `7e91730`, "
            "TM-258 -- and returns a value and an offset. A view out of its "
            "owner's frame is what O-N9 measured reading freed memory at "
            "exit 0. If this one must, "
            "it is a decision that loosens S-22 and names the function there."
            % (rel, lineno, name, result, why))
    sp = _s22_text(tree)
    for name in sorted(exempt):
        rel, container = exempt[name]
        mine = [f for f in funcs if f[2] == name and f[0] == rel]
        if not mine:
            problems.append(
                "stale exemption: S-22's exemption names `%s` in %s, and %s "
                "declares no function of that name. An exemption that "
                "outlives its function excuses the next one given its name "
                "(V-1c, TM-137)." % (name, rel, rel))
            continue
        _r, lineno, _n, result, params, _s, _e = mine[0]
        if _view_in(result, structs) is None:
            problems.append(
                "stale exemption: `%s` (%s:%d) no longer returns a view, so "
                "S-22's exemption excuses nothing (V-1c)." % (name, rel, lineno))
        if not re.search(r"(?<![A-Za-z0-9_])%s%s*->" % (re.escape(container), _W),
                         params):
            problems.append(
                "stale exemption: `%s` (%s:%d) takes no pointer to `%s`, so "
                "its view no longer roots at its container through a pointer "
                "parameter -- S-22's reason for the exemption (TM-204)."
                % (name, rel, lineno, container))
        if not any(s[0] == rel for s in structs.get(container, ())):
            problems.append(
                "stale exemption: `%s` is excused as `%s`'s own accessor, and "
                "%s declares no struct `%s` (TM-204)."
                % (name, container, rel, container))
        if "`%s`" % name not in sp:
            problems.append(
                "stale exemption: S-22's text in meta/specs/SAFETY.md no longer "
                "names `%s`, and the exemption is S-22's to give (TM-204)."
                % name)
    headline = ("%d function(s) over %d file(s) in src/, %d returning a view: "
                "%d excused by name (S-22, re-derived)"
                % (len(funcs), len(files), len(views),
                   len([v for v in views if v in exempt])))
    return Result("check_no_view_returns", headline, problems)


# ---------------------------------------------------------------------------
# check_no_format_string -- FORMAT_MODEL.md F-5 (TM-009, TM-023)
# ---------------------------------------------------------------------------

# A FORMAT STRING IS A TEXT PARAMETER WHOSE BYTES SOMETHING DECIDES ON. So the
# rule reads a text parameter's USES, not the function's signature or its name:
# a copy moves the bytes and decides on none, a length reads none, and anything
# else -- an index, a slice, a comparison, a `pick`, a pass to another function
# -- can. A signature cannot tell `bytes_extend_str`, which copies, from a
# `layout_from_pattern`; a banned name (`strftime`) misses a renamed one.
#
# `src/host/` is not read: its texts are the machine's (a zone's name, a path),
# and no format goes near it (`check_host_isolation`).
_TEXT_TYPE = re.compile(r"(?:fixed)?(?:string|cstring|u?int8\[\])(?:->)*\??\Z")

# THE ONE EXCUSED FUNCTION, BY NAME, ITS REASON RE-DERIVED ON EVERY RUN
# (TM-137): the copier every other function's copy ends in, so it alone reads
# its source by index. `name -> (file, result, first parameter's type)`.
FORMAT_STRING_EXEMPT = {
    "bytes_extend": ("src/core/bytes.npk", "NIL", "Bytes->"),
}

# AND A PARSER'S INPUT (cycle 0.4.2, TM-286). A parser reads bytes: that is what it
# is. What it may not have is a PATTERN in those bytes, so a function of `fmt`
# reads a text only as the thing being parsed, and the shape says which:
#
#   * the text is `fixed uint8[]:src`, that type and that name, and the one text
#     it reads (a second one is held to the copy or the length as before);
#   * it takes no sink, so it writes nothing it was told how to write by a text;
#   * it answers with one of the types below, never a `Layout`;
#   * it builds no layout and fills no buffer.
#
# A function that misses one of the four is no parser here, and every use of its
# text is judged as anybody's. So `f(value, pattern, sink)` and
# `layout_from_pattern(src)` are findings still, whatever they are called.
PARSER_FILE = "src/fmt/fmt.npk"
PARSER_TEXT = ("fixed uint8[]", "src")
PARSER_ANSWERS = ("NIL", "bool", "int64", "uint8", "Number", "Offset", "Clock",
                  "CivilDate", "Parsed", "Period")
_BUILDS = re.compile(r"(?<![A-Za-z0-9_])(?:layout_(?!validate)\w+|bytes_(?!view)\w+"
                     r"|vec_(?!at)\w+)(?:%s)*\(" % _W)


def _is_parser(rel, result, params, body):
    """Does this function read its `src` as a parser reads its input?"""
    names = _parameters(params)
    return (rel == PARSER_FILE and PARSER_TEXT in names
            and result in PARSER_ANSWERS
            and not any("Bytes" in ty for ty, _p in names)
            and not _BUILDS.search(body))


# AND A ZONE'S NAME (cycle 0.6, TM-297). Looking a name up compares its bytes with the
# table's, and that is all it may do. In this one file a text may be handed whole to this
# one function, and there a byte of it may only be held below or above `b`, which has to be
# a byte of the table's pool. It is written down for no other byte: one held to a literal
# is a finding, as it is anywhere.
LOOKUP_FILE = "src/zone/zone.npk"
LOOKUP = "name_against"
#
# The function takes the name and a row's number and nothing else, and answers a number, so
# it has no sink to write by what it reads.
LOOKUP_SHAPE = ("int64", [("fixed uint8[]", "name"), ("int64", "k")])
_TABLE_BYTE = re.compile(r"(?<![A-Za-z0-9_])uint8:b = NAME_POOL\[at \+ i\];")
_B = re.compile(r"(?<![A-Za-z0-9_.])b(?![A-Za-z0-9_])")


def _lookup_uses(rel, func, result, params, name, body):
    """What else a text may do in the lookup's file."""
    if rel != LOOKUP_FILE:
        return []
    n = re.escape(name)
    if func != LOOKUP:
        return [re.compile(r"(?<![A-Za-z0-9_.])%s\(string_bytes\(%s\)," % (LOOKUP, n))]
    test = r"(?<![A-Za-z0-9_.])%s\[i\] [<>] b\)" % n
    # `b` is named where it is bound and where it is asked about, and nowhere else.
    if ((result, _parameters(params)) != LOOKUP_SHAPE or len(_TABLE_BYTE.findall(body)) != 1
            or len(_B.findall(body)) != 1 + len(re.findall(test, body))):
        return []
    return [re.compile(test)]


def _text_uses(name):
    """The five uses of a text parameter that decide on none of its bytes."""
    n, w = re.escape(name), _W + "*"
    sink = w + r"[^,()]+" + w
    return [re.compile(p) for p in (
        r"(?<![A-Za-z0-9_.])bytes_extend_str\(" + sink + "," + w + n + w + r"\)",
        r"(?<![A-Za-z0-9_.])bytes_extend\(" + sink + "," + w + n + w + r"\)",
        r"(?<![A-Za-z0-9_.])bytes_extend\(" + sink + "," + w + r"string_bytes\("
        + w + n + w + r"\)" + w + r"\)",
        r"(?<![A-Za-z0-9_.])string_bytes\(" + w + n + w + r"\)" + w + r"\." + w
        + r"len(?![A-Za-z0-9_])",
        r"(?<![A-Za-z0-9_.])" + n + w + r"\." + w + r"len(?![A-Za-z0-9_])")]


def _parameters(params):
    """`(type, name)` for each parameter of a list's text, split at depth 0,
    the type without a leading `move` and with each run of whitespace one
    space."""
    out, depth, cur = [], 0, ""
    for i, c in enumerate(params + ","):
        if c == "," and depth == 0:
            if ":" in cur:
                ty, name = cur.rsplit(":", 1)
                ty = re.sub(r"\A%s*move%s" % (_W, _W), "", ty)
                out.append((" ".join(ty.split()), name.strip()))
            cur = ""
            continue
        if c in "<([":
            depth += 1
        elif c in ")]" or (c == ">" and params[i - 1:i] != "-"):
            depth -= 1
        cur += c
    return out


def check_no_format_string(tree, exempt=None, **_):
    """No function of `src/` interprets a text it is given (F-5).

    Every use of a text parameter -- a `string`, a `cstring`, a byte slice,
    `fixed` or not, a pointer to one or an optional of one -- is an argument of
    a copy or a length, or the text is a parser's input (`_is_parser`, TM-286), or a
    name held to the zone table's (`_lookup_uses`, TM-297). A
    text read through a second binding is a finding too,
    since binding it is a use outside the five. What this cannot see: a pattern
    that is no parameter, held in a `fixed` table -- F-1's tables are review's --
    and a text reached another way: a copy read back, or one inside a `Bytes`, a
    struct or an array. TM-271 names the shapes that were run.

    `exempt` is a parameter for the reason `check_no_view_returns`' is.
    """
    if exempt is None:
        exempt = FORMAT_STRING_EXEMPT if os.path.abspath(tree) == REPO else {}
    files = [f for f in src_files(tree) if not f.startswith(HOST_DIR)]
    funcs = functions(tree, files)
    code = {rel: blank_code(lexical.read(os.path.join(tree, rel)))
            for rel in files}
    problems, texts, takers, excused, read = [], 0, set(), 0, set()
    inputs = 0
    for rel, _lineno, name, result, params, start, end in funcs:
        for ty, param in _parameters(params):
            if not _TEXT_TYPE.match("".join(ty.split())):
                continue
            texts += 1
            takers.add((rel, name))
            if name in exempt and exempt[name][0] == rel:
                excused += 1
                continue
            at = code[rel].find("{", start + 1, end)
            body = "" if at < 0 else code[rel][at:end]
            if ((ty, param) == PARSER_TEXT
                    and _is_parser(rel, result, params, body)):
                inputs += 1
                continue
            fine = [m.span() for rx in _text_uses(param) + _lookup_uses(rel, name, result, params, param, body)
                    for m in rx.finditer(body)]
            for m in re.finditer(r"(?<![A-Za-z0-9_.])%s(?![A-Za-z0-9_])"
                                 % re.escape(param), body):
                if any(a <= m.start() < b for a, b in fine):
                    continue
                read.add((rel, start, param))
                problems.append(
                    "%s:%d `%s` uses its text parameter `%s` (`%s`) as "
                    "neither a copy nor a length. A function that decides on "
                    "a text's bytes interprets it, and there is no format "
                    "string here (FORMAT_MODEL.md F-5, TM-009, TM-023): a "
                    "layout is a typed value. Copy it with "
                    "`bytes_extend_str(<sink>, %s)` or read "
                    "`string_bytes(%s).len`. A parser's input is "
                    "`fixed uint8[]:src` in %s, with no sink beside it and "
                    "no layout built from it (TM-286)." % (rel, _line(code[rel], at + m.start()), name,
                                  param, ty, param, param, PARSER_FILE))
    for name in sorted(exempt):
        rel, result, first = exempt[name]
        mine = [f for f in funcs if f[2] == name and f[0] == rel]
        if not mine:
            problems.append(
                "stale exemption: `%s` is excused as the copier, and %s "
                "declares no function of that name. An exemption that outlives "
                "its function excuses the next one given its name (TM-137)."
                % (name, rel))
            continue
        _r, lineno, _n, got, params, _s, _e = mine[0]
        if got != result:
            problems.append(
                "stale exemption: `%s` (%s:%d) returns `%s`, not `%s`. The "
                "copier hands back no answer about the bytes it moved, which "
                "is why it is excused (TM-137)."
                % (name, rel, lineno, got, result))
        if [ty for ty, _p in _parameters(params)][:1] != [first]:
            problems.append(
                "stale exemption: `%s` (%s:%d) does not take a `%s` first, so "
                "it is no longer a copy into a sink (TM-137)."
                % (name, rel, lineno, first))
    headline = ("%d text parameter(s) in %d function(s) of %d over %d file(s) "
                "in src/ outside src/host/: %d copied, measured or looked up, %d a "
                "parser's input, %d excused by name (the copier, re-derived)"
                % (texts, len(takers), len(funcs), len(files),
                   texts - excused - inputs - len(read), inputs, excused))
    return Result("check_no_format_string", headline, problems)


# ---------------------------------------------------------------------------
# check_int128_sites -- SPAN_MODEL.md N-20 (TESTING.md V-1)
# ---------------------------------------------------------------------------

# THE SITES ARE §5's TABLE, AND THE TABLE SAYS WHICH (O-X6, cycle 0.2.3a). N-20
# said "exactly three ... named above" from the founding specification while
# the table marked one, so a check written against the count could not be
# written at all; the table is the authority now, in a column of its own --
# `int128`, **yes** or no -- and this check reads that column. A site is a
# FUNCTION, the first backticked name in the row's Site cell, because a lexical
# check can place an `int128` inside a function and no closer: a
# function's steps can be three rows, and one of them the site.
#
# BOTH DIRECTIONS (V-1c, TM-137). An `int128` in `src/` outside every marked
# function is a finding -- a wide type used where nobody reasoned about it,
# which is N-20's whole point -- and so is a marked function that `src/`
# declares and that spells no `int128`, a mark that outlived its reason. A
# marked function `src/` does not declare yet is reported by name on every
# run, not failed: §5 is written ahead of the code it governs, and a row for
# cycle 0.7's nanosecond step was how the check was live before its subject. (It is written
# since, with nothing wide in it, and its row's mark is off: TM-299.)
INT128_DOC = "meta/specs/SPAN_MODEL.md"
# EVERY INTEGER WIDER THAN `int64`, NOT `int128` ALONE (cycle 0.2.4a, the cycle
# audit's D1). N-20's reason -- a wide type used casually is a wide type nobody
# reasons about -- is the reason for every width past 64 bits, and the language
# has fourteen: `int128` ... `int4096`, the unsigned six, `tbb128` and `tbb256`
# (the compiler's `TYPE_REFERENCE.md` §4, at the pin). An `int256` intermediate
# narrowed by a bare `=>! int64` compiled, ran, and passed every tree check,
# measured; the same function in `int128` was red. `§5`'s column keeps its
# name: `int128` is the one width this library computes in.
# (`(?<![A-Za-z0-9_])int128(?![A-Za-z0-9_])` until then.) And since cycle
# 0.3.0 a literal of one of those widths too -- `_WIDE_LITERAL`, below (TM-246).
_INT128 = re.compile(r"(?<![A-Za-z0-9_])(?:u?int(?:128|256|512|1024|2048|4096)"
                     r"|tbb(?:128|256))(?![A-Za-z0-9_])")
_SITE_NAME = re.compile(r"`([A-Za-z_][A-Za-z0-9_]*)")
# AND A LITERAL'S WIDTH, AS A TYPE'S NAME (cycle 0.3.0, TM-246). A numeric
# literal whose width suffix is one of the fourteen -- `3i256`, `7u128` -- is a
# site of the function it stands in, exactly as the type's name is, because a
# computation of literals alone widens with no type named: `(3i256 * 5i256)
# =>! int64` compiled, ran, narrowed a constant to its low 64 bits in silence,
# and passed this check, measured at compiler `5fbaf4a`. A runtime value cannot
# widen so -- an `int64` beside an `int256` literal is `NITPICK-TYPE-007`, "a
# widening would decide which width this operation happens in, and that
# decision must be visible in the source rather than following from the
# operands" -- so among SPELLINGS, the literal was the gap.
# NOT AMONG VALUES: A WIDE VALUE NO WIDTH IS SPELLED FOR IS NOT SEEN, AND NEVER
# WAS. A call's result is wide with no widening at all: in a function §5 does
# not mark, `((raw wide()) * (raw wide())) =>! int64`, `wide` a marked
# `int256()`, multiplies in `int256` and spells neither a wide type nor a wide
# literal, so this check -- which reads spellings -- passes it; its `int128`
# twin passed the check as it stood at cycle 0.2.3a, when it went live, and at
# 0.2.4a (measured at the subcycle's verification, 2026-10-08). No function in
# `src/` returns or takes a wide type, or calls one that returns one, so the
# hole is dormant, and `meta/OPEN_QUESTIONS.md` O-X11 holds it. (Until then
# this paragraph ended "so the literal was the whole gap".) SINCE CYCLE
# 0.3.1 IT IS SEEN, by a second reading: `check_wide_types` reads every type
# `npkc` emitted for a function of `src/`, so that product is a finding there
# (TM-251, O-X11 answered). This check stays, beside it: the emission is a
# claim about the lowering, and a literal product a later `npkc` folded at
# emission would be spelled here still.
# The width is read off `literals`' tokens, the reader `check_constants_named`
# trusts (TM-231), so a width in a comment, a string or a character literal is
# nothing, as it is to the compiler; and `bytes_put_int`'s `0i128` is a hit in
# a function §5 marks. (Until then this read the type's name alone: TESTING.md
# §2's row said "comments and literals are blanked first".)
_WIDE_LITERAL = frozenset(("i128", "i256", "i512", "i1024", "i2048", "i4096",
                           "u128", "u256", "u512", "u1024", "u2048", "u4096",
                           "tbb128", "tbb256"))


def _literal_width(tok):
    """A numeric literal's width suffix as the lexer's `strip_type_suffix`
    strips it -- the longest of the thirty-seven `num_width_of` knows, with
    something left before it -- or '' for none."""
    for n in range(6, 1, -1):
        if len(tok) > n and tok[-n:] in _WIDTHS:
            return tok[-n:]
    return ""


def int128_sites(tree):
    """`({function: line}, problems)`: §5's rows marked **yes** in its `int128`
    column, read as text from `SPAN_MODEL.md`. A tree without the document --
    the self-check's inner runs' -- names no site, so an `int128` in its `src/`
    still fails; a document without the column is a finding."""
    path = os.path.join(tree, INT128_DOC)
    if not os.path.isfile(path):
        return {}, []                # a scratch tree's: no site, so any `int128` fails
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().split("\n")
    start = next((i for i, l in enumerate(lines) if l.startswith("## 5.")), None)
    if start is None:
        return {}, ["%s has no §5, so no `int128` site is named." % INT128_DOC]
    end = next((i for i in range(start + 1, len(lines))
                if lines[i].startswith("## ")), len(lines))
    sites, problems, col = {}, [], None
    for i in range(start + 1, end):
        line = lines[i]
        if not line.startswith("|"):
            if col is not None:
                break                          # the table ended
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if col is None:
            heads = [c.strip("`* ") for c in cells]
            if "int128" not in heads:
                continue
            col = heads.index("int128")
            continue
        if not cells[0].strip("-: "):
            continue
        mark = cells[col].strip("* ").lower() if col < len(cells) else ""
        if mark not in ("yes", "no"):
            problems.append(
                "%s:%d is a row of §5's table whose `int128` cell is neither "
                "yes nor no." % (INT128_DOC, i + 1))
            continue
        if mark == "yes":
            m = _SITE_NAME.search(cells[0])
            if not m:
                problems.append(
                    "%s:%d marks an `int128` site and names no function in "
                    "backticks, so the site cannot be found in src/."
                    % (INT128_DOC, i + 1))
                continue
            sites.setdefault(m.group(1), i + 1)
    if col is None:
        problems.append("%s §5 has no table with an `int128` column, so no "
                        "site is named (O-X6)." % INT128_DOC)
    return sites, problems


def check_int128_sites(tree, **_):
    """`int128` -- and every integer wider than `int64`, a literal of one of
    those widths included -- SPELLED in `src/` at exactly the sites
    `SPAN_MODEL.md` §5 marks. A wide value no width is spelled for -- a call's
    result -- is not seen here, and `check_wide_types` reads it from the
    emission (O-X11, TM-251)."""
    sites, problems = int128_sites(tree)
    problems = list(problems)
    files = src_files(tree)
    funcs = functions(tree, files)
    declared = {f[2] for f in funcs}
    holders, seen = {}, 0
    for rel in files:
        text = lexical.read(os.path.join(tree, rel))
        code = blank_code(text)
        mine = [(f[5], f[6], f[2]) for f in funcs if f[0] == rel]
        hits = [(m.start(), m.group(0)) for m in _INT128.finditer(code)]
        hits += [(off, tok) for off, tok, _v in literals(text)
                 if _literal_width(tok) in _WIDE_LITERAL]
        for start, what in sorted(hits):
            seen += 1
            owner = next((n for s, e, n in mine if s <= start < e), None)
            if owner is None:
                problems.append(
                    "%s:%d spells `%s` outside every function. A site is a "
                    "function §5's table marks (SPAN_MODEL.md N-20), and a "
                    "module-level wide value is a wide value nobody's "
                    "obligation names: move it into the function that needs "
                    "it, and mark that function's row."
                    % (rel, _line(code, start), what))
            elif owner not in sites:
                problems.append(
                    "%s:%d spells `%s` in `%s`, and §5's table marks no "
                    "`int128` site there (SPAN_MODEL.md N-20). A wide type or "
                    "literal used where nobody reasoned about it is the thing "
                    "N-20 forbids: compute in `int64` with its own range check, "
                    "or mark the row -- with its answer -- in the same commit."
                    % (rel, _line(code, start), what, owner))
            else:
                holders[owner] = holders.get(owner, 0) + 1
    unwritten = sorted(n for n in sites if n not in declared)
    for name in sorted(sites):
        if name in declared and name not in holders:
            problems.append(
                "§5's table marks `%s` an `int128` site (%s:%d), and src/'s "
                "`%s` spells no `int128` or wider type: a mark that outlived "
                "its reason (V-1c, TM-137). Mark the row no, or put back the "
                "arithmetic it was marked for." % (name, INT128_DOC,
                                                  sites[name], name))
    headline = ("%d `int128` or wider over %d file(s) in src/, in %d function(s), "
                "against %d site(s) §5 marks (%d not yet written%s)"
                % (seen, len(files), len(holders), len(sites), len(unwritten),
                   ": " + ", ".join(unwritten) if unwritten else ""))
    return Result("check_int128_sites", headline, problems)


# ---------------------------------------------------------------------------
# check_check_registry -- TESTING.md V-14e (TM-201)
# ---------------------------------------------------------------------------

# THE FAMILY IS STATED FOUR TIMES, AND UNTIL CYCLE 0.2.3a NOTHING DIFFED THEM.
# `TESTING.md` §2's table, `LIVE` and `PENDING` below, and the checks `run.py`
# drives outside step 5's loop are four statements of one family (V-14e), and
# every drift this repository has had in it was between two of them: a check
# `run.py` drove that V-1a's count left out (`check_expect_headers`, cycle
# 0.0.6's C2), a mechanism with no row for a whole subcycle
# (`check_exemptions_live`), and V-1a's arithmetic stale from cycle 0.1.0 to
# 0.1.0b. TM-201 made the next subcycle that adds or retires a check build this
# one FIRST; cycle 0.2.3a adds two.
#
# ALL FOUR ARE READ FROM THE TREE THE CHECK IS POINTED AT, as text: the
# document's two tables, and `harness/checks.py`, `harness/arms.py` and
# `harness/run.py` through Python's own parser, never imported -- so the
# self-check can plant a drift in any one of the four in a scratch tree, which
# an imported `LIVE` could not be.
#
#   * §2's table: the first backticked name of each row of the table headed
#     `| Check |` under `## 2.`, and V-1a's pending table, headed
#     `| Pending |`, its rows' names and their cycles. A row with no backticked
#     name first is a finding: it is the one shape this reading needs.
#   * `LIVE`: the names in the tuple. `PENDING`: each entry's name and cycle.
#   * WHAT `run.py` DRIVES OUTSIDE STEP 5's LOOP: every call in `run.py` whose
#     callee is named by a row of §2's table, or is a `check_...` function that
#     `checks.py`, `arms.py` or `run.py` defines -- so a check `run.py` grows
#     with no row is a finding, while `toolchain.check_target`, the manifest's
#     target pin (`BUILD.md` B-1a), is a toolchain step and not this family.
#     What it cannot see is stated: a new check `run.py` drives under a name
#     that no row holds and that is no `check_...` definition of the three
#     files -- `run_defect_corpus` is today's one such name, and its row is
#     what lets this reading see it.
REGISTRY_DOC = "meta/specs/TESTING.md"
_REGISTRY_SOURCES = ("harness/checks.py", "harness/arms.py", "harness/run.py")
_ROW_NAME = re.compile(r"^\|[ \t]*`([a-z_][a-z0-9_]*)`")


def _registry_doc(tree):
    """`(rows, pending, problems)` from `TESTING.md` §2 -- the family table's row
    names in order, and V-1a's pending table as `{name: cycle}` -- or `None`s
    when the document or the section is absent. Read as text (V-1k's third
    way)."""
    path = os.path.join(tree, REGISTRY_DOC)
    if not os.path.isfile(path):
        return None, None, []
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().split("\n")
    start = next((i for i, l in enumerate(lines) if l.startswith("## 2. ")), None)
    if start is None:
        return None, None, []
    end = next((i for i in range(start + 1, len(lines))
                if lines[i].startswith("## ")), len(lines))
    rows, pending, problems, table = None, None, [], None
    for i in range(start + 1, end):
        line = lines[i]
        if not line.startswith("|"):
            table = None
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if table is None:                      # a table's header row
            table = {"Check": "rows", "Pending": "pending"}.get(cells[0], "other")
            if table == "rows" and rows is None:
                rows = []
            elif table == "pending" and pending is None:
                pending = {}
            elif table in ("rows", "pending"):
                table = "other"                # a second table so headed is not read
            continue
        if table == "other" or not cells[0].strip("-: "):
            continue                           # another table, or a separator row
        m = _ROW_NAME.match(line)
        if not m:
            problems.append(
                "%s:%d is a row of §2's %s table that names no check first, "
                "in backticks -- the one shape this check reads a row in."
                % (REGISTRY_DOC, i + 1, "family" if table == "rows" else "pending"))
            continue
        if table == "rows":
            rows.append(m.group(1))
        else:
            pending[m.group(1)] = cells[1] if len(cells) > 1 else ""
    return rows, pending, problems


def _registry_harness(tree):
    """`(live, pending, calls, defined, problems)` from the harness's SOURCE
    TEXT: the names in `checks.LIVE`; `checks.PENDING` as `{name: cycle}`; every
    name `run.py` calls; and every `check_...` function the three files define
    -- each of the first three `None` when its file is absent."""
    import ast
    problems, trees = [], {}
    for rel in _REGISTRY_SOURCES:
        path = os.path.join(tree, rel)
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8") as fh:
            try:
                trees[rel] = ast.parse(fh.read(), filename=rel)
            except SyntaxError as err:
                problems.append("%s does not parse (%s), so it states nothing "
                                "this check can read." % (rel, err))
    live = pending = driven = None
    checks_ast = trees.get("harness/checks.py")
    if checks_ast is not None:
        for node in checks_ast.body:
            if not (isinstance(node, ast.Assign) and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Name)
                    and isinstance(node.value, ast.Tuple)):
                continue
            if node.targets[0].id == "LIVE":
                live = [e.id for e in node.value.elts if isinstance(e, ast.Name)]
            elif node.targets[0].id == "PENDING":
                pending = {}
                for e in node.value.elts:
                    if (isinstance(e, ast.Tuple) and len(e.elts) >= 2
                            and all(isinstance(x, ast.Constant)
                                    and isinstance(x.value, str)
                                    for x in e.elts[:2])):
                        pending[e.elts[0].value] = e.elts[1].value
    defined = set()
    for t in trees.values():
        defined |= {n.name for n in ast.walk(t)
                    if isinstance(n, ast.FunctionDef) and n.name.startswith("check_")}
    run_ast = trees.get("harness/run.py")
    calls = None
    if run_ast is not None:
        calls = []
        for n in ast.walk(run_ast):
            if not isinstance(n, ast.Call):
                continue
            f = n.func
            name = f.id if isinstance(f, ast.Name) else (
                f.attr if isinstance(f, ast.Attribute) else None)
            if name and name not in calls:
                calls.append(name)
    return live, pending, calls, defined, problems


def registry(tree):
    """The four statements of the family, read from `tree`: a dict, or `None`
    when the tree holds neither the document nor the harness. `denominators()`
    reads its counts; `check_check_registry` diffs it."""
    rows, doc_pending, doc_problems = _registry_doc(tree)
    live, pending, calls, defined, src_problems = _registry_harness(tree)
    if rows is None and live is None:
        return None
    driven = None if calls is None else [
        n for n in calls if n in (rows or ()) or n in defined]
    return {"rows": rows, "doc_pending": doc_pending, "live": live,
            "pending": pending, "driven": driven,
            "problems": doc_problems + src_problems}


def check_check_registry(tree, **_):
    """The four statements of `TESTING.md` §2's family are one list (V-14e)."""
    reg = registry(tree)
    if reg is None:
        return Result("check_check_registry",
                      "0 row(s): the tree holds neither %s nor the harness"
                      % REGISTRY_DOC, [])
    problems = list(reg["problems"])
    missing = [what for what, val in (
        ("§2's family table in %s" % REGISTRY_DOC, reg["rows"]),
        ("V-1a's pending table in %s" % REGISTRY_DOC, reg["doc_pending"]),
        ("`LIVE` in harness/checks.py", reg["live"]),
        ("`PENDING` in harness/checks.py", reg["pending"]),
        ("harness/run.py", reg["driven"])) if val is None]
    for what in missing:
        problems.append("%s could not be read, so the family has a statement "
                        "this check cannot diff." % what)
    if missing:
        return Result("check_check_registry", "the family could not be read",
                      problems)
    rows, doc_pending = reg["rows"], reg["doc_pending"]
    live, pending, driven = reg["live"], reg["pending"], reg["driven"]
    # A LIVE check runs through step 5's loop and a driven one by name, so a
    # LIVE check `run.py` ALSO calls by name is a check stated twice, which the
    # next block names.
    statements = (("`checks.LIVE`", live), ("`checks.PENDING`", list(pending)),
                  ("the checks `run.py` drives outside step 5", driven))
    seen = {}
    for label, names in statements:
        for name in names:
            seen.setdefault(name, []).append(label)
    for name in sorted(seen):
        if len(seen[name]) > 1:
            problems.append(
                "`%s` is in %s at once. A check is live in one place or "
                "pending, never two -- the arithmetic of V-1a counts each "
                "statement, and a check in two is counted twice."
                % (name, " and ".join(seen[name])))
    for dup in sorted({r for r in rows if rows.count(r) > 1}):
        problems.append("§2's table has %d rows for `%s`." % (rows.count(dup), dup))
    for name in sorted(seen):
        if name not in rows:
            problems.append(
                "`%s` is in %s and §2's table has no row for it. A check that "
                "runs with no row is a mechanism nobody can find from the "
                "document -- `check_exemptions_live`, for a whole subcycle "
                "(V-14e). Give it a row, in the same commit."
                % (name, " and ".join(seen[name])))
    for name in rows:
        if name not in seen:
            problems.append(
                "§2's table has a row for `%s`, and nothing runs it: it is in "
                "neither `checks.LIVE` nor `checks.PENDING`, and `run.py` "
                "calls no function of that name. A row nothing drives is a "
                "check the document promises and the run does not keep."
                % name)
    for name in sorted(set(doc_pending) | set(pending)):
        if name not in pending:
            problems.append(
                "V-1a's pending table names `%s` (cycle %s) and "
                "`checks.PENDING` does not, so the run never prints it as "
                "`PEND`." % (name, doc_pending[name]))
        elif name not in doc_pending:
            problems.append(
                "`checks.PENDING` names `%s` (cycle %s) and V-1a's pending "
                "table does not, so the document says it is live."
                % (name, pending[name]))
        elif doc_pending[name] != pending[name]:
            problems.append(
                "`%s` turns on at cycle %s by V-1a's pending table and at "
                "cycle %s by `checks.PENDING`." % (name, doc_pending[name],
                                                    pending[name]))
    headline = ("%d row(s) in §2 = %d in `checks.LIVE` + %d driven by `run.py`"
                " + %d pending; V-1a's table %d"
                % (len(rows), len(live), len(driven), len(pending),
                   len(doc_pending)))
    return Result("check_check_registry", headline, problems)


# ---------------------------------------------------------------------------
# check_tables_regenerate and check_table_invariants -- cycle 0.5
# ---------------------------------------------------------------------------

# Every committed file a generator writes: the tool, the directory the files are in, and
# the files. A tool's one argument is that directory, or its file where it writes one.
GENERATED = (
    ("tools/gen_tzdb.py", "src/zone", ("tzdb.npk", "version.npk")),
    ("tools/gen_civil_oracle.py", "tests/fixtures/civil", ("civil_oracle.npk",)),
    ("tools/gen_fmt_corpus.py", "tests/fixtures/fmt", ("fmt_corpus.npk", "fmt_texts.npk")),
    ("tools/gen_zone_oracle.py", "tests/fixtures/zone", ("zone_oracle.npk",)),
    ("tools/gen_readme_program.py", "tests/golden", ("readme_program.npk", "readme_program.txt")),
)
_SAYS_GENERATED = re.compile(r"^// .*\bGENERATED by `tools/(\w+\.py)`", re.M)


def _regenerate(tree, tool, where, names, into):
    """One generator, run into `into`, against what is committed."""
    import subprocess
    os.makedirs(into)
    arg = into if len(names) > 1 else os.path.join(into, names[0])
    p = subprocess.run([sys.executable, "-I", "-B", os.path.join(tree, tool), arg],
                       capture_output=True, text=True)
    if p.returncode != 0 or p.stderr:
        return ["`%s` exited %d and wrote nothing to compare:\n%s"
                % (tool, p.returncode, (p.stderr or p.stdout).rstrip()[-1500:])]
    problems, made = [], sorted(os.listdir(into))
    if made != sorted(names):
        problems.append("`%s` wrote %s, and `checks.GENERATED` names %s."
                        % (tool, ", ".join(made) or "nothing", ", ".join(names)))
    for name in names:
        rel = where + "/" + name
        try:
            with open(os.path.join(tree, rel), "rb") as a, \
                    open(os.path.join(into, name), "rb") as b:
                old, fresh = a.read().split(b"\n"), b.read().split(b"\n")
        except OSError as err:
            problems.append("%s: %s" % (rel, err))
            continue
        if old == fresh:
            continue
        k = next((i for i, (x, y) in enumerate(zip(old, fresh)) if x != y),
                 min(len(old), len(fresh)))
        problems.append(
            "%s:%d is not what `%s` writes. A generated file is never edited: change "
            "the generator or its input, and run it.\n  committed: %s\n  generated: %s"
            % (rel, k + 1, tool,
               *(x[k][:160].decode("utf-8", "replace") if k < len(x) else "<end of file>"
                 for x in (old, fresh))))
    return problems


def check_tables_regenerate(tree, **_):
    """Every committed generated file, byte for byte what its generator writes now.

    A generator that is not in the tree, with none of its files in it either, is a
    scratch tree's, and is counted and not failed. Either one without the other is a
    finding, and so is a file of `src/` or `tests/fixtures/` that says it is generated
    and is in no row of `GENERATED`. The generators run side by side: the slowest,
    the civil corpus's, is most of the cost."""
    import tempfile
    from concurrent.futures import ThreadPoolExecutor
    problems, jobs = [], []
    for tool, where, names in GENERATED:
        have = [n for n in names if os.path.isfile(os.path.join(tree, where, n))]
        if not os.path.isfile(os.path.join(tree, tool)):
            if have:
                problems.append("%s/%s is committed and `%s`, which writes it, is not in "
                                "the tree." % (where, have[0], tool))
            continue
        jobs.append((tool, where, names))
    known = {where + "/" + n for _, where, names in GENERATED for n in names}
    for rel in all_npk(tree):
        rel = rel.replace(os.sep, "/")
        if rel.startswith(("src/", "tests/fixtures/")) and rel not in known:
            m = _SAYS_GENERATED.search(lexical.read(os.path.join(tree, rel))[:2000])
            if m:
                problems.append("%s says `tools/%s` generated it, and no row of "
                                "`checks.GENERATED` compares it." % (rel, m.group(1)))
    # AND THE INPUT IS THE ONE WHOSE SOURCE IS WRITTEN DOWN: its README gives its SHA-256.
    zi, said = (os.path.join(tree, *TZDATA, n) for n in ("tzdata.zi", "README.md"))
    if os.path.isfile(zi) and os.path.isfile(said):
        with open(zi, "rb") as fh:
            digest = hashlib.sha256(fh.read()).hexdigest()
        if digest not in lexical.read(said):
            problems.append("tools/tzdata/tzdata.zi has the SHA-256 %s, and the README beside it "
                            "names another. It is a release's file and is never edited." % digest)
    with tempfile.TemporaryDirectory() as into, ThreadPoolExecutor() as pool:
        for found in pool.map(lambda j: _regenerate(tree, *j, os.path.join(
                into, os.path.basename(j[0]))), jobs):
            problems += found
    return Result("check_tables_regenerate",
                  "%d generated file(s) by %d generator(s), byte for byte"
                  % (sum(len(n) for _, _, n in jobs), len(jobs)), problems)


TZDATA = ("tools", "tzdata")
TZDB = "src/zone/tzdb.npk"
# Each of these is read in one place, which asks first that the row is the zone's own (S-17,
# VERIFICATION P-2): the array's bound alone would let another zone's through.
ONE_READER = ("TRANSITIONS", "TYPES")
_ARRAY = re.compile(r"^pub fixed (\w+)\[([0-9]+)\]:(\w+) = \[\n(.*?)\n\];$", re.M | re.S)
_TZDB_ROWS = {
    "TRANSITIONS": ("ZoneTransition", ("at_utc", "type_index")),
    "TYPES": ("ZoneType", ("offset_secs", "is_dst", "abbr_offset")),
    "ZONES": ("ZoneEntry", ("name_offset", "name_len", "trans_first", "trans_count",
                            "type_first", "type_count", "posix_rule")),
    "POSIX_RULES": ("PosixRule", (
        "std_offset_secs", "dst_offset_secs", "std_abbr_offset", "dst_abbr_offset",
        "start_month", "start_week", "start_dow", "start_secs", "end_month", "end_week",
        "end_dow", "end_secs", "has_dst")),
    "NAME_POOL": ("uint8", None), "ABBR_POOL": ("uint8", None),
}


def read_tzdb(text):
    """The tables of `tzdb.npk` from its TEXT, `{name: rows}`, and what would not read.
    By a second reading: nothing of the generator's is used."""
    got, problems = {}, []
    for m in _ARRAY.finditer(text):
        kind, count, name, body = m.groups()
        want = _TZDB_ROWS.get(name)
        if want is None or want[0] != kind or name in got:
            problems.append("`%s`, a table of `%s`: not one of Z-7's, or there twice."
                            % (name, kind))
            continue
        if want[1] is None:
            rows = [int(x) for x in re.findall(r"([0-9]+)u8\b", body)]
            if max(rows, default=0) > 255:
                problems.append("`%s` holds a number that is no byte." % name)
            left = re.sub(r"[0-9]+u8\b|[,\s]", "", body)
        else:
            shape = re.compile(r"%s\{ %s \}" % (kind, ", ".join(
                r"%s: (-?[0-9]+)[iu](?:8|16|32|64)" % f for f in want[1])))
            rows = [tuple(int(x) for x in r) for r in shape.findall(body)]
            left = re.sub(r"[,\s]", "", shape.sub("", body))
        if left or len(rows) != int(count):
            problems.append("`%s` declares %s row(s) and %d read, with `%s` left over."
                            % (name, count, len(rows), left[:60]))
        got[name] = rows
    problems += ["`%s` is not there." % n for n in _TZDB_ROWS if n not in got]
    return got, problems


def _rule_gives(rule, t):
    """What a `POSIX_RULES` row gives at second `t`, as a `TYPES` row (Z-12). Written
    from `rows.npk` and with `datetime`, a second reading of the generator's arithmetic."""
    import datetime
    epoch = datetime.date(1970, 1, 1)
    std, dst = (rule[0], 0, rule[2]), (rule[1], 1, rule[3])
    if rule[12] == 0:
        return std
    near, turns = (epoch + datetime.timedelta(t // 86400)).year, []
    for year in (near - 1, near, near + 1):
        for (month, week, dow, secs), before, to in ((rule[4:8], rule[0], dst),
                                                     (rule[8:12], rule[1], std)):
            days = [d for d in (datetime.date(year, month, 1) + datetime.timedelta(k)
                                for k in range(31))
                    if d.month == month and d.isoweekday() % 7 == dow]
            day = days[min(week, len(days)) - 1]
            turns.append(((day - epoch).days * 86400 + secs - before, to))
    return max(x for x in turns if x[0] <= t)[1]


# ---------------------------------------------------------------------------
# check_guide -- cycle 1.0
# ---------------------------------------------------------------------------

def check_guide(tree, **_):
    """The pages of `docs/`: each block is as the program it names has it, each name the library
    exports is described once as it is declared, each link leads to a file, and each example is
    on a page. `guide.py` has the whole of it (TM-319, TM-320)."""
    import guide
    headline, problems = guide.study(tree)
    return Result("check_guide", headline, problems)


def check_table_invariants(tree, **_):
    """What every reader of the zone tables relies on, in one pass over them
    (`ZONE_MODEL.md` Z-7 to Z-12)."""
    path = os.path.join(tree, *TZDB.split("/"))
    name = "check_table_invariants"
    if not os.path.isfile(path):
        # A scratch tree's. Where the generator is committed, its tables are too.
        return Result(name, "%s is not in this tree: 0 row(s)" % TZDB,
                      ["`tools/gen_tzdb.py` is in the tree and %s is not." % TZDB]
                      if os.path.isfile(os.path.join(tree, "tools", "gen_tzdb.py")) else [])
    t, problems = read_tzdb(lexical.read(path))
    if problems:
        return Result(name, "%s does not read" % TZDB, problems)
    trans, types, zones, rules = (t[n] for n in ("TRANSITIONS", "TYPES", "ZONES", "POSIX_RULES"))
    names, abbrs = bytes(t["NAME_POOL"]), bytes(t["ABBR_POOL"])
    DAY = 86400

    def say(what, k, why):
        problems.append("`%s[%d]`: %s" % (what, k, why))

    starts = {0} | {i + 1 for i, b in enumerate(abbrs) if b == 0}
    starts.discard(len(abbrs))
    if not abbrs.endswith(b"\0"):
        say("ABBR_POOL", len(abbrs) - 1, "the last abbreviation has no end.")
    abbr = {at: abbrs[at:abbrs.find(b"\0", at)] for at in starts}
    for at in sorted(abbr):
        if not re.fullmatch(rb"[A-Za-z0-9+-]{3,}", abbr[at]):
            say("ABBR_POOL", at, "%r is no abbreviation." % abbr[at])
    for k, (offset, dst, at) in enumerate(types):
        if at not in starts or dst not in (0, 1) or abs(offset) > 64800:
            say("TYPES", k, "an offset past 18:00, a flag past 1, or an abbreviation that "
                            "starts where none does.")
    sound = []
    for k, r in enumerate(rules):
        had = len(problems)
        std, dst, sa, da, start, end, has = r[0], r[1], r[2], r[3], r[4:8], r[8:12], r[12]
        if sa not in starts or da not in starts or max(abs(std), abs(dst)) > 64800:
            say("POSIX_RULES", k, "an offset past 18:00, or an abbreviation that starts "
                                  "where none does.")
        if has == 0 and (std != dst or sa != da or any(start) or any(end)):
            say("POSIX_RULES", k, "no daylight time, and its fields do not say so (rows.npk).")
        elif has != 0 and (has != 1 or dst <= std or start[0] == end[0] or any(
                not (1 <= m <= 12 and 1 <= w <= 5 and 0 <= d <= 6 and abs(s) <= 7 * DAY)
                for m, w, d, s in (start, end))):
            say("POSIX_RULES", k, "a date that is none, or daylight time not ahead of "
                                  "standard time.")
        sound.append(len(problems) == had)
    before, used = b"", {"TRANSITIONS": set(), "TYPES": set(), "POSIX_RULES": set()}
    name_at, holder = 0, {}
    for k, (at, n, tf, tc, yf, yc, rule) in enumerate(zones):
        zone = names[at:at + n]
        if at != name_at or n < 1 or len(zone) != n or zone <= before:
            say("ZONES", k, "%r does not follow %r, in order, by name and in the pool."
                            % (zone, before))
        name_at, before = at + n, zone
        if yc < 1 or yf + yc > len(types) or tf + tc > len(trans) \
                or not -1 <= rule < len(rules):
            say("ZONES", k, "%r names rows that are not there." % zone)
            continue
        used["TRANSITIONS"].update(range(tf, tf + tc))
        used["TYPES"].update(range(yf, yf + yc))
        used["POSIX_RULES"].add(rule)
        rows = trans[tf:tf + tc]
        for i, (when, kind) in enumerate(rows):
            if not 0 <= kind < yc or (i and when <= rows[i - 1][0]):
                say("TRANSITIONS", tf + i, "%r: out of order, or of a type the zone "
                                           "does not have." % zone)
        # FROM ITS LAST CHANGE ON THE RULE IS THE WHOLE ANSWER, so there it says what the
        # change says, and where nothing ever changed it has one thing to say.
        if rule >= 0 and sound[rule] and (not rows or 0 <= rows[-1][1] < yc):
            last = types[yf + rows[-1][1]] if rows else types[yf]
            if (rules[rule][12] if not rows else 0) or last != _rule_gives(
                    rules[rule], rows[-1][0] if rows else 0):
                say("ZONES", k, "%r: its last change leaves a type its rule does not give "
                                "then." % zone)
        # TWO NAMES THAT SHARE A ROW OF EITHER TABLE SHARE EVERY ONE, as an alias and its
        # zone do. Which names are aliases it does not know: the generated header says.
        mine = (tf, tc, yf, yc, rule)
        for what, first, count in (("TRANSITIONS", tf, tc), ("TYPES", yf, yc)):
            for i in range(first, first + count):
                if holder.setdefault((what, i), mine) != mine:
                    say("ZONES", k, "%r shares a row of `%s` with a zone it is not an alias "
                                    "of." % (zone, what))
                    break
    if name_at != len(names):
        say("NAME_POOL", name_at, "bytes that are no zone's name.")
    for what, rows in (("TRANSITIONS", trans), ("TYPES", types), ("POSIX_RULES", rules)):
        for k in sorted(set(range(len(rows))) - used[what])[:5]:
            say(what, k, "no zone uses it.")
    at = {what: [] for what in ONE_READER}
    for rel in src_files(tree):
        code = blank_code(lexical.read(os.path.join(tree, rel)))
        for m in re.finditer(r"(?<![A-Za-z0-9_])(%s)%s*\[" % ("|".join(ONE_READER), _W), code):
            at[m.group(1)].append("%s:%d" % (rel, _line(code, m.start())))
    for what, sites in at.items():
        if len(sites) > 1:
            problems.append("`%s` is indexed at %s. One function reads it, which asks first that "
                            "the row is the zone's own (S-17)." % (what, ", ".join(sites)))
    return Result(name, "%d name(s), %d change(s), %d type(s), %d rule(s)"
                  % (len(zones), len(trans), len(types), len(rules)), problems)


LIVE = (
    check_check_registry,
    check_denominators,
    check_layering,
    check_error_budget,
    check_constants_named,
    check_literal_divisors,
    check_no_owning_fields,
    check_no_view_returns,
    check_no_format_string,
    check_int128_sites,
    check_raw_index,
    check_purity,
    check_host_isolation,
    check_specs_current,
    check_tables_regenerate,
    check_table_invariants,
    check_guide,
)

# PENDING: named, with the cycle that turns each on and WHY it cannot run today.
# PRINTED, NEVER SILENT (P-19). A check nobody can see is missing is a check
# nobody adds, and this list is the difference between "the family is complete"
# and "the family is whatever `LIVE` holds". (It said "these eight" -- a
# count -- until cycle 0.2.3a, when `check_check_registry` began to hold the
# family's statements to each other, and this one's count was long stale.)
PENDING = ()
