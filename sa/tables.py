"""Table rendering of a selection and the formats every line shares:
numbers, ``~`` for home, and line styles.

A table (UX_PRINCIPLES 2, 3) reads top to bottom as its arithmetic: the
regular rows, the rest folded into ``+N more`` with the command that
prints them all, the ``= 100%`` row its shares are of, then the rows in
no share (the catch-all, labelled by what its facts lack and showing its
parts; the signed shrink), and for the cause table the ``= average call``
they all add up to. Every label prints whole: it pins its row as printed.

A line is a ``str``; one that styles is a ``style.Line`` naming its role,
which ``style`` paints only when the CLI asks for it, so every test
compares plain text."""
import re
import shlex
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from . import glossary, query, schema, style

WIDTH = 100  # every line's budget (UX_PRINCIPLES)
BASE_LABEL = "= 100%"  # the row every share is of
TOTAL_LABEL = "= average call"  # the row a whole-window cause table closes with: its rows add up to it
OK_MARK, BAD_MARK = "✓", "✗"
HOME_NOTE = "~: your home; a project is its directory, every character but a letter or digit as -"
BASE_NOTE = "shares' base: the rows above"  # beside a base: the rows under it are in no share


def title(dim: str) -> str:
    """A table's header: ``by tool``, as the command that prints it whole."""
    return "by " + dim

def tilde(path: Path) -> str:
    """A path under home as ``~/...``: output never prints the home directory."""
    home, text = str(Path.home()), str(path)
    return "~" + text[len(home):] if text == home or text.startswith(home + "/") else text


def _encoded_home() -> str:
    """Home as Claude Code encodes it in a project directory name: every
    character but a letter or digit as ``-``."""
    return re.sub(r"[^A-Za-z0-9]", "-", str(Path.home()))


def home(value: str) -> str:
    """A project name or root-relative locator that starts with the encoded
    home directory, that prefix printed as ``~``; ``unhome`` reverses it, so
    a printed label still works as a pin."""
    prefix = _encoded_home()
    return "~" + value[len(prefix):] if value == prefix or value.startswith(prefix + "-") else value


def unhome(value: str) -> str:
    return _encoded_home() + value[1:] if value == "~" or value.startswith("~-") else value


def home_text(text: str) -> str:
    """Free text (a refusal naming present values) with the encoded home
    prefix and the home path printed as ``~``."""
    text = re.sub(re.escape(_encoded_home()) + r"(?![A-Za-z0-9])", "~", text)
    return re.sub(re.escape(str(Path.home())) + r"(?![A-Za-z0-9])", "~", text)


AVG_CALL = glossary.printed(glossary.AVG_CALL)  # a count column that is a mean: never summed


def count(n: int, singular: str, plural: Optional[str] = None) -> str:
    """A count before its noun: ``1 window``, ``1,364 windows``."""
    return "%s %s" % (format(n, ",d"), singular if n == 1 else plural or singular + "s")


def num(value: float) -> str:
    return format(int(round(value)), ",d")


def pct(share: Optional[float]) -> str:
    return "-" if share is None else "%.1f%%" % (100 * share)


def at(locator: schema.Locator) -> str:
    return "%s:%d" % (home(locator.file), locator.line)


def uuid(locator: schema.Locator) -> str:
    return locator.uuid or "-"  # a bookkeeping record has none


def tags(dims: dict) -> str:
    """Every dimension the fact has, ``window`` too: a file can hold several."""
    return " ".join("%s=%s" % (d, home(dims[d])) for d in schema.DIMENSIONS if d in dims)


def value(dim: str, text: str, names: Optional[Dict[str, str]] = None) -> str:
    """A value as printed: a subagent or a session by its name when
    ``names`` has one (``cli.subagent_names``, ``cli.session_names``),
    anything else with home as ``~``."""
    return (names or {}).get(text, text) if dim in NAMED else home(text)


NAMED = (schema.SUBAGENT_DIM, schema.SESSION_DIM)  # the dimensions printed by a short name



def _label(row: query.Row, dim: str, names: Optional[Dict[str, str]] = None) -> str:
    if row.kind == query.RESIDUAL:
        return schema.residual_label(dim)
    return value(dim, row.value, names) if row.kind == query.REGULAR else row.value


Counts = Sequence[Tuple[str, Optional[Dict[str, int]]]]  # a count column: its name, a count per value


def parts_text(parts: Sequence[Tuple[str, float]], lead: str = "") -> str:
    """``= a 1 + b 2 + 3 more 4``: a composite's two largest parts by name,
    always (D-TWO-PARTS), the rest folded as a table folds its rows, never
    one alone (``FOLDED`` finds the fold: its row's pin lists them);
    ``lead`` says what every part shares."""
    named, rest = (parts, []) if len(parts) <= 3 else (parts[:2], parts[2:])
    return "= " + lead + " + ".join(["%s %s" % (what, num(mass)) for what, mass in named]
                             + (["%d more %s" % (len(rest), num(sum(m for _, m in rest)))] if rest else []))


FOLDED = re.compile(r" \d+ more [-\d,]+$")  # a catch-all's parts that fold: its pin lists them


def broken(text: str, after: str = "/") -> List[str]:
    """A path or value within the line budget, broken after ``after`` (a
    ``/``, a project's ``-``), never cut short; each continuation indented."""
    parts = []
    while len(text) > WIDTH:
        cut = text.rfind(after, 0, WIDTH) + 1 or WIDTH
        parts.append(text[:cut])
        text = "  " + text[cut:]
    return parts + [text]


def command_lines(lead: str, command: str, indent: str = "    ") -> List[str]:
    """``lead`` then ``command`` within the line budget, broken between
    words (a flag kept with its value) with a shell's `` \\`` continuation
    when it must be, so it still pastes and runs."""
    words: List[str] = []
    for word in shlex.split(command, posix=False):  # quotes kept: a quoted word stays whole
        words[-1:] = [words[-1] + " " + word] if words and words[-1].startswith("--") and " " not in words[-1] \
            else words[-1:] + [word]
    lines, line = [], lead
    for word in words:
        if line.strip() and len(line) + 1 + len(word) + 2 > WIDTH:
            lines.append(line + " \\")
            line = indent
        line += ("" if line.endswith(" ") or not line else " ") + word
    return lines + [line]


def table(grouped: query.Table, metric: str, limit: Optional[int], total: Optional[str] = None,
          names: Optional[Dict[str, str]] = None, counts: Optional[Counts] = None,
          more: str = "", parts: Sequence[Tuple[str, float]] = (),
          glosses: Optional[Dict[str, str]] = None, pin: str = "",
          base_parts: Sequence[Tuple[str, float]] = ()) -> List[str]:
    """The top ``limit`` regular rows (every one when None, in the cause
    table, or when one would fold: a fold of one costs its row's line), the
    rest as ``+N more`` ending with ``more``, the command that prints them
    all; the ``= 100%`` row, the base every share is of, with its
    ``base_parts`` (``notes.base_parts``) if any; then the catch-all row
    (``schema.residual_label``), its ``parts`` under it (none when one part
    is the whole row), and the signed shrink row, in no share. ``total``
    closes the table with every row's sum and that text. The mass column
    is named for the metric as printed, the count column for the carrier
    kind it counts, or ``counts`` names the count columns and counts each
    value (``-`` on a signed row, a mean's never summed). ``glosses`` print
    beside a row where the line has room (a signed row's under it). ``pin``,
    the command that pins the catch-all row, prints under its parts when
    they fold: that screen lists each one (UX_PRINCIPLES 2, 3). A catch-all
    that is a population (``main``) is in the base: above it, with its
    share. A label too long for the figures to fit beside it prints whole
    on its own line, its figures under it."""
    heading = title(grouped.dim)
    regular = [r for r in grouped.rows if r.kind == query.REGULAR]
    if grouped.dim == schema.CAUSE_DIM or limit is None or len(regular) <= limit + 1:
        limit = len(regular)
    shown, hidden = regular[:limit], regular[limit:]
    if hidden:
        shown.append(query.Row("+%s more" % format(len(hidden), ",d"), sum(r.mass for r in hidden),
                               sum(r.count for r in hidden), query.REGULAR))
    values = len(shown) - bool(hidden)  # rows of one value each; the rest print italic
    within = [r for r in grouped.rows if r.kind != query.REGULAR and grouped.in_base(r)]  # main: above its base
    base = [query.Row(BASE_LABEL, grouped.base, sum(r.count for r in regular + within), BASE_LABEL)] if regular else []
    shown += within + base + [r for r in grouped.rows if r.kind != query.REGULAR and r not in within]
    labels = [_label(r, grouped.dim, names) if i < values or r.kind not in (query.REGULAR, BASE_LABEL)
              else r.value for i, r in enumerate(shown)]
    columns = counts or [(schema.PLURAL[schema.metric(metric).carrier], None)]
    every = sum(r.count for r in grouped.rows)

    def cell(name: str, per: Optional[Dict[str, float]], i: int, r: query.Row) -> str:
        if r.kind == BASE_LABEL:
            return "-" if name == AVG_CALL else num(sum(per.get(h.value, 0) for h in regular) + (
                per.get(None, 0) if within else 0) if per else r.count)
        if per is None or r.kind != query.REGULAR:  # the residual's own windows count; a signed row's do not
            return num(per[None]) if per and r.kind == query.RESIDUAL and None in per else (
                "-" if per else num(r.count))
        if i == values:  # the rest: a mean is never summed
            return "-" if name == AVG_CALL else num(sum(per.get(h.value, 0) for h in hidden))
        return num(per.get(r.value, 0))
    cells = [[name] + [cell(name, per, i, r) for i, r in enumerate(shown)]
             + ["-" if name == AVG_CALL else num(sum(per.values()) if per else every)]
             for name, per in columns]
    cells.insert(0, [glossary.printed(metric)] + [num(r.mass) for r in shown]
                 + [num(sum(r.mass for r in grouped.rows))])
    widths = [max(map(len, column)) for column in cells]
    room = WIDTH - sum(w + 2 for w in widths) - 8  # what a label may take beside its figures and share
    width = max([len(label) for label in labels + [heading, TOTAL_LABEL * (total is not None)]
                 if len(label) <= room] or [room])

    def line(label: str, k: int, last: str) -> str:  # row ``k`` of every figure column
        text = "  ".join(["%-*s" % (width, label)] + ["%*s" % (w, c[k]) for w, c in zip(widths, cells)] + [last])
        return text.rstrip()

    def under(text: str, hint: bool) -> List[str]:  # a note on its own lines, a command painted as one
        return [style.tag(part, style.HINT if hint else "", values=((part.find(glossary.PROG), len(part)),) * (
            hint and glossary.PROG in part)) for part in (command_lines("    ", text) if hint else ["    " + text])]

    lines = [style.tag(line(heading, 0, "share" if regular else ""), style.HEADER)]
    mass, at = width + 2, width + sum(w + 2 for w in widths) + 2  # the figures' spans: mass and share
    for i, (label, r) in enumerate(zip(labels, shown)):
        share = grouped.share(r.mass) if grouped.in_base(r) else None
        free = r.kind == query.REGULAR and i < values and grouped.dim not in schema.VOCABULARY  # a data value
        role = style.ROW if i < values else (style.TOTAL if r.kind == BASE_LABEL else style.OTHER)
        if len(label) > width:  # its own line, whole (broken past the budget), its figures under it
            lines += [style.tag(p, role, values=((0, len(p)),) * free) for p in broken(label, "-")]
            label = ""
        text = line(label, i + 1, "%6s" % (pct(share) if r.kind != BASE_LABEL else ""))
        note, below = "", []
        if r.kind == query.RESIDUAL:  # its parts under it, one layout for every catch-all
            whole = len(parts) == 1 and abs(parts[0][1] - r.mass) < 0.5  # one part: the row itself
            below = [] if whole or not parts else under(parts_text(parts), False)
            if pin and FOLDED.search(parts_text(parts)):
                below += under(EVERY_PART + pin, True)
        elif i == values and hidden:
            note = more
        elif r.kind == BASE_LABEL:
            note = parts_text(base_parts, "with a %s: " % grouped.dim) if base_parts else BASE_NOTE
        elif glosses and r.value in glosses and (r.kind == query.SIGNED or len(text) + 2 + len(
                glosses[r.value]) <= WIDTH):
            note = glosses[r.value]
        spans = ((mass, mass + widths[0]), (at, at + 6))
        if note and len(text) + 2 + len(note) > WIDTH:  # a long note: its own line, under its row
            lines.append(style.tag(text, role, share, spans))
            lines += under(note, i == values)
        else:
            text = text + "  " + note if note else text
            lines.append(style.tag(text, role, share, spans, ((0, width),) if free or r.kind == query.RESIDUAL else (
                (len(text) - len(note), len(text)),) if note else ()))  # a catch-all's label is a value: no *
        lines += below
    if total is not None:  # its verdict alone where a long label leaves no room for its words
        text = line(TOTAL_LABEL, -1, "      " + total)
        lines.append(style.tag(text if len(text) <= WIDTH else line(TOTAL_LABEL, -1, "      " + OK_MARK),
                               style.TOTAL))
    if grouped.dim == schema.PROJECT_DIM and any(label.startswith("~") for label in labels):
        lines.append(style.tag(HOME_NOTE, style.KEY))  # the ``~`` read once, where it prints
    return lines


EVERY_PART = "each part: "  # before the command that lists a catch-all's folded parts


def relabelled(grouped: query.Table, relabels: List[Tuple[str, Dict[str, str]]],
               names: Optional[Dict[str, str]] = None) -> str:
    """The one line that the tables repeating ``grouped`` row for row print
    in their place, under it: each ``(dim, labels)``'s labels for the
    regular rows, in their order; several such tables share the line,
    their labels for a row joined by `` / ``."""
    rows = [r.value for r in grouped.rows if r.kind == query.REGULAR]
    head = "%s: the rows above, labelled " % ", ".join(
        [title(relabels[0][0])] + [dim for dim, _ in relabels[1:]])
    text = head + ", ".join(" / ".join(value(dim, labels[v], names) for dim, labels in relabels)
                            for v in rows)
    return style.tag(text, "", values=((len(head), len(text)),))
