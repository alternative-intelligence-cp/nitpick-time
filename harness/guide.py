"""`check_guide` -- the pages of `docs/` against the programs of `examples/` and the library.

A PAGE NOBODY RUNS IS WRONG WITHIN A FEW COMPILERS (TM-312's reason). So no page holds code or
output of its own: each block names the file of `examples/` it was taken from, which the suite
compiles, runs and holds to its golden, and this check holds the block to the file (TM-319).
A block of commands is marked `sh` and held by nobody.

    <!-- from examples/months.npk -->       the line above a block marked `nitpick` or `text`

`docs/functions.md` has every name `src/lib.npk` exports, once, as the library declares it (TM-320),
and `tests/conformance/every_name.npk` uses each (TM-322); every relative link of a page leads to a
file; every example is on a page; each `FmtPart` is on `docs/formats.md`; and `examples/README.md`
lists every example.
"""
import os
import re

import lexical
from checks import blank_code, strip_comments

PAGES, EXAMPLES, UMBRELLA = "docs", "examples", "src/lib.npk"
NAMES = "docs/functions.md"
# The examples' own list, for somebody who opens that directory first.
LISTED = "examples/README.md"
# The test that uses each public name once, so that one taken away does not compile (TM-322).
EVERY = "tests/conformance/every_name.npk"
# A type whose parts are in a table on another page, and not repeated in the list of names.
TABLED = {"FmtPart": "docs/formats.md"}

_EXPORT = re.compile(r'^pub use "\./([^"]+)"\.(\w+);', re.M)
_ENTRY = re.compile(r"^- `([^`]*)`", re.M)
_FENCE = re.compile(r"^```(\w*)\n(.*?)^```$", re.M | re.S)
_FROM = re.compile(r"<!-- from (\S+) -->\n\Z")
_LINK = re.compile(r"\]\(([^)\s]+)\)")


def exports(tree):
    """`{name: module path}`, in the umbrella's order."""
    text = strip_comments(lexical.read(os.path.join(tree, UMBRELLA)))
    return {name: "src/" + path for path, name in _EXPORT.findall(text)}


def _one_line(text):
    return re.sub(r"\s+", " ", text).strip()


def declared(tree, path, name):
    """What the list of names says of `name`: its declaration on one line, without the words that
    say who may write a field, and without the fields nobody outside may name. None if the
    module does not declare it."""
    text = strip_comments(lexical.read(os.path.join(tree, path)))
    m = re.search(r"^pub func:(%s\b[^=]*= .*?) \{$" % name, text, re.M | re.S)
    if m:
        # `uint8[](` would read as a link to a reader of links that does not know code from text
        return _one_line(m.group(1)).replace("[](", "[] (")
    m = re.search(r"^pub (?:struct|enum):(%s\b[^=]*?)\s*= \{(.*?)\};" % name, text, re.M | re.S)
    if m:
        parts = [_one_line(p) for p in m.group(2).split(";")]
        parts = [re.sub(r"\bsealed |\blimit<\w+> ", "", p) for p in parts
                 if p and not p.startswith("hidden ")]
        head = _one_line(m.group(1))
        return head if not parts or name in TABLED else "%s = { %s; }" % (head, "; ".join(parts))
    m = re.search(r"^pub fixed (\w+:%s = .*?);$" % name, text, re.M | re.S)
    if m:
        return _one_line(m.group(1))
    return name if re.search(r"^pub error:%s;" % name, text, re.M) else None


def _name_of(entry):
    return re.match(r"(?:\w+:)?(\w+)", entry).group(1) if re.match(r"\w", entry) else entry


def _dedented(lines):
    pad = min((len(l) - len(l.lstrip()) for l in lines if l.strip()), default=0)
    return [l[pad:] for l in lines]


def _stands_in(block, source):
    """Whether `block`'s lines stand in `source`, one after the other, however far in they are.
    A source's `// expect-` lines are the runner's, and a page may leave them out."""
    want = block.split("\n")[:-1]
    for lines in (source, [l for l in source if not l.startswith("// expect-")]):
        for k in range(len(lines) - len(want) + 1):
            if _dedented(lines[k:k + len(want)]) == want:
                return True
    return not want


def _blocks(tree, page, text, problems):
    """Each block of code or output on a page, held to the file it names. Returns how many."""
    n = 0
    for m in _FENCE.finditer(text):
        kind, block = m.group(1), m.group(2)
        at = "%s:%d" % (page, text.count("\n", 0, m.start()) + 1)
        if kind == "sh":
            continue
        n += 1
        named = _FROM.search(text[:m.start()])
        if kind not in ("nitpick", "text") or not named:
            problems.append("%s: a block marked `%s` with no `<!-- from FILE -->` on the line above. "
                            "A page shows what the suite runs, and a command is marked `sh`."
                            % (at, kind))
            continue
        rel = named.group(1)
        want = ".npk" if kind == "nitpick" else ".txt"
        path = os.path.join(tree, rel)
        if not rel.startswith(EXAMPLES + "/") or not rel.endswith(want) or not os.path.isfile(path):
            problems.append("%s: it is from `%s`, which is no %s file of `%s/`."
                            % (at, rel, want, EXAMPLES))
        elif not _stands_in(block, lexical.read(path).rstrip("\n").split("\n")):
            problems.append("%s: it is not what stands in %s. Change the program, run it, and take "
                            "the block from there." % (at, rel))
    return n


def _names(tree, text, problems):
    """`docs/functions.md` against the umbrella and the modules. Returns how many names."""
    public = exports(tree)
    said = _ENTRY.findall(text)
    names = [_name_of(s) for s in said]
    for name in sorted(set(names)):
        if name not in public:
            problems.append("%s lists `%s`, which %s does not export." % (NAMES, name, UMBRELLA))
        elif names.count(name) > 1:
            problems.append("%s lists `%s` %d times." % (NAMES, name, names.count(name)))
    for name, path in public.items():
        if name not in names:
            problems.append("%s has no line for `%s`, which %s exports." % (NAMES, name, UMBRELLA))
            continue
        have, want = said[names.index(name)], declared(tree, path, name)
        if have != want:
            problems.append("%s says `%s`, and %s declares `%s`." % (NAMES, have, path, want))
    return len(public)


def _used(tree, problems):
    path = os.path.join(tree, EVERY)
    if not os.path.isfile(path):
        problems.append("%s is not there, which uses every public name once." % EVERY)
        return
    code = set(re.findall(r"\w+", blank_code(lexical.read(path))))
    for name in exports(tree):
        if name not in code:
            problems.append("%s does not use `%s`, which %s exports." % (EVERY, name, UMBRELLA))


def _tabled(tree, problems):
    """Each variant of a `TABLED` type is on the page that has its table."""
    public = exports(tree)
    for name, page in TABLED.items():
        where = os.path.join(tree, page)
        if name not in public or not os.path.isfile(where):
            continue
        text = strip_comments(lexical.read(os.path.join(tree, public[name])))
        m = re.search(r"^pub enum:%s\s*= \{(.*?)\};" % name, text, re.M | re.S)
        shown = set(re.findall(r"`(\w+)`", lexical.read(where)))
        for variant in re.findall(r"\b([A-Z]\w*)\s*;", m.group(1)):
            if variant not in shown:
                problems.append("%s does not show `%s.%s`." % (page, name, variant))


def _links(tree, page, text, problems):
    """Each relative link of a page leads to something. Returns how many."""
    n = 0
    for target in _LINK.findall(re.sub(r"`[^`]*`", "", _FENCE.sub("", text))):
        if re.match(r"[a-z]+:", target):
            continue
        n += 1
        to = os.path.join(tree, os.path.dirname(page), target.split("#")[0])
        if not os.path.exists(os.path.normpath(to)):
            problems.append("%s links to `%s`, which is not there." % (page, target))
    return n


def study(tree):
    """`(headline, problems)`. A tree with no page but `docs/README.md` has no guide, and says so."""
    problems, here = [], os.path.join(tree, PAGES)
    pages = sorted(n for n in os.listdir(here) if n.endswith(".md")) if os.path.isdir(here) else []
    if [n for n in pages if n != "README.md"] == []:
        return "no guide in `docs/`", problems
    blocks, links, all_text = 0, 0, ""
    for n in pages:
        page = PAGES + "/" + n
        text = lexical.read(os.path.join(here, n))
        all_text += text
        blocks += _blocks(tree, page, text, problems)
        links += _links(tree, page, text, problems)
    programs = sorted(os.path.relpath(os.path.join(d, f), tree).replace(os.sep, "/")
                      for d, _, fs in os.walk(os.path.join(tree, EXAMPLES))
                      for f in fs if f.endswith(".npk"))
    path = os.path.join(tree, LISTED)
    listing = lexical.read(path) if os.path.isfile(path) else ""
    links += _links(tree, LISTED, listing, problems)
    for rel in programs:
        if rel not in all_text:
            problems.append("no page of `docs/` names %s. An example nobody is sent to is a test." % rel)
        if "(%s)" % rel[len(EXAMPLES) + 1:] not in listing:
            problems.append("%s does not list %s." % (LISTED, rel))
    named = 0
    if NAMES[len(PAGES) + 1:] not in pages:
        problems.append("%s is not there, and it is the list of every public name." % NAMES)
    else:
        named = _names(tree, lexical.read(os.path.join(tree, NAMES)), problems)
    _tabled(tree, problems)
    _used(tree, problems)
    return ("%d page(s): %d block(s) as `examples/` has them, %d link(s), %d example(s), %d name(s)"
            % (len(pages), blocks, links, len(programs), named)), problems
