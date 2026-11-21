"""The answer, under the scope: the total and how it was taken (for
context, the average context per call, D-PER-CALL), then the starting
context by what started each window and the growth walked down the view's
levers (D-HEADLINE-TWO-LINES), each in the total's unit. A pin
omits every lever whose facts all share one value."""
import re
import textwrap
from typing import Dict, List, Optional, Tuple

from . import glossary, levers, query, schema, style, tables
from .query import Selection
from .schema import Fact
from .tables import at, count, num, pct

Names = Optional[Dict[str, str]]  # a subagent id -> its printed label (``cli.subagent_names``)


def headline(view, sel: Selection, forest: List[Fact] = (), names: Names = None,
             trigger: Optional[Tuple[str, str, str]] = None) -> List[str]:
    """The total and the windows it is over, then one aligned block over it
    (D-HEADLINE-TWO-LINES), each line what, tokens, share, where from: the
    starting context as the sum of what started each window, then the
    growth and its largest part down the view's levers, whatever ``by DIM``
    shows: a category (``cause``) or a population row is never the answer.
    With no starting context, the block is the largest value of the first
    lever left open, its share left to its table: one share per figure on a
    screen. Shares are of the total before shrink (per call, the average
    before shrink): the signed rows stay out of them, as out of every table's.
    A pinned window that inherited shows each copy's breakdown in its
    parent (``copied``). Under them the shrink (``shrunk``), signed, in no
    share, so the lines add up to the total as printed; beside it, its
    ``trigger`` (``checks.shrinking``), which the checks then leave out."""
    spec = schema.metric(view.metric)
    per_call = spec.aggregation == schema.PER_CALL
    read = sum(f.kind == schema.CALL for f in forest)
    line = level(sel, spec, names, read) if per_call else _total_line(view, sel, spec, names)
    carried = [f for f in sel.facts if f.kind == spec.carrier]
    added = sel.total - query.total([f for f in carried if f.dims.get(schema.CAUSE_DIM) == schema.SHRINK],
                                    view.metric, sel.calls)
    dims = levers.open_dims(sel, view.levers, spec.carrier)
    starting = [f for f in carried if f.dims.get(schema.CAUSE_DIM) in STARTING] if view.starts else []
    mass = query.total(starting, view.metric, sel.calls)
    rows, extra = [], []  # the block's (what, tokens, share, where from), and the lines under its first
    top, path = levers.path(sel.facts, dims, view.metric, names, sel.calls)
    if starting and added:
        rows.append((glossary.printed(schema.STARTING_CONTEXT), mass, mass / added,
                     _sum(view, starting, sel.calls)))
        extra = copied(sel, forest)
        if added - mass:  # as printed: the block's figures add up to the total's
            grown = tables.rest(sel.total, [mass, shrunk(view, sel)])
            rows.append((glossary.GROWTH, grown, (added - mass) / added, levers.LARGEST + "%s %s" % (
                _name(top, dims, names), num(top.mass)) + path if top else ""))
        if shrunk(view, sel):
            rows.append((schema.SHRINK, sel.total - added, SIGNED, "! %s, %s: %s" % trigger if trigger else ""))
    elif top is not None and added:  # the catch-all the next step follows, where it outweighs the top
        rest = levers.followed(sel, dims[0], view.metric, spec.carrier)
        rows.append((schema.residual_label(dims[0]), rest.mass, None, "more than the largest %s, %s %s" % (
            dims[0], _name(top, dims, names), num(top.mass))) if rest else (
            "largest " + dims[0], top.mass, None, _name(top, dims, names) + path))
    heads = [part for text in line.split("\n") for part in clauses(text, tables.WIDTH - len(glossary.MARKER))]
    labels = drill_labels(sel, names) if per_call and sel.drill else []
    return [style.tag(part, style.HEADLINE, values=style.value_spans(part, [("", l) for l in labels]) * (i == 0))
            for i, part in enumerate(heads)] + _block(rows, extra)


SIGNED = "-"  # a signed row's share: in none


def shrunk(view, sel: Selection) -> float:
    """The shrink the headline's block prints under starting context and
    growth (they then add up to the total as printed): the per-call shrink
    of a view that splits a starting context, where it prints nonzero."""
    spec = schema.metric(view.metric)
    carried = [f for f in sel.facts if f.kind == spec.carrier]
    if not view.starts or not any(f.dims.get(schema.CAUSE_DIM) in STARTING for f in carried):
        return 0
    shrink = query.total([f for f in carried if f.dims.get(schema.CAUSE_DIM) == schema.SHRINK], view.metric, sel.calls)
    return shrink if num(shrink) != "0" and sel.total - shrink else 0


def clauses(text: str, width: int, indent: str = "    ") -> List[str]:
    """``text`` within ``width`` (room left for a ``*``), broken after a
    clause's comma, never between a number and its noun
    (``over 22,368 calls in 551 windows`` stays whole); a clause wider
    than a line alone is broken between words."""
    lines: List[str] = []
    for clause in re.split(r"(?<=,) ", text):
        if lines and len(lines[-1]) + 1 + len(clause) <= width:
            lines[-1] += " " + clause
        else:
            lines += textwrap.wrap(clause, width, initial_indent=indent if lines else "",
                                   subsequent_indent=indent, break_on_hyphens=False)
    return lines


def level(sel: Selection, spec: schema.Metric, names: Names = None, read: Optional[int] = None) -> str:
    """``average context per call* N tokens, over C calls in W windows``:
    the calls of the whole windows in view, named with their window pins;
    when those pins kept fewer than the ``read`` calls, ``C of R calls``:
    a part can rise as its population shrinks, and the screen says so. Under a drill pin the figure is a part of that average, never
    called the average: ``Bash:cat: 214 of the 84,709-token average call,
    over all 21 calls in the 3 windows`` (D-PER-CALL): every window in
    view, not only those holding a pinned change (``scope.population``)."""
    filtered = bool(read and read > (sel.calls or 0))
    calls = FILTERED % (num(sel.calls or 0), count(read, "call")) if filtered else count(sel.calls, "call")
    if sel.drill:
        mean = query.mean(sel.window_facts, schema.CONTEXT_TOKENS)[0]
        line = "%s: %s of the %s-token average call, over %s in %s" % (", ".join(drill_labels(sel, names)),
            num(sel.total), num(mean), "all " * (not filtered) + calls,
            "the " * (not filtered and sel.n_windows > 1) + count(sel.n_windows, "window"))
        grown = untraced(sel)[1] if (schema.CAUSE_DIM, schema.AMBIGUOUS) in sel.drill else 0
        if num(grown) != "0":  # the ambiguous pin's share of growth; none of a base that prints 0
            line += "\n  = %s (%s): growth %s" % (OF_GROWTH % pct(sel.total / grown),
                                                 num(grown), UNTRACED)
    else:
        line = "%s %s %s, over %s in %s" % (
            glossary.printed(glossary.AVERAGE).replace("_", " "), num(sel.total), spec.unit,
            calls, count(sel.n_windows, "window"))
    head, _, rest = line.partition("\n")
    return head + ("" if sel.reconciliation.holds else " (reconciliation MISMATCH below)") + _ + rest


def drill_labels(sel: Selection, names: Names = None) -> List[str]:
    """Each change filter's value as printed, naming the drill: a tool a
    command filter implies aside (a catch-all ``no command`` implies none)."""
    implied = dict(sel.drill).get(schema.COMMAND_DIM) is not None
    return [tables.value(d, v, names) if v is not None else schema.residual_label(d) for d, v in sel.drill
            if not (d == schema.TOOL_DIM and implied)]


FILTERED = "%s of %s"  # a window pin's calls, of those read: the average is over fewer calls


def _total_line(view, sel: Selection, spec: schema.Metric, names: Names = None) -> str:
    """A summed view's total and the population it is over."""
    name = glossary.printed(view.metric)
    line = "%s: %s" % (name, num(sel.total)) + ("" if spec.unit == name else " " + spec.unit) + (
        ", output not counted," if view.metric == schema.SPEND else "")  # what -v's "not in spend" says
    if not view.reconciles or sel.drill:
        return line + " " + over(sel, spec.carrier, names)
    return line + " across " + count(sel.n_windows, schema.WINDOW_DIM) + (
        "" if sel.reconciliation.mass_holds else " (reconciliation MISMATCH below)")


def _name(row: query.Row, levers: List[str], names: Names) -> str:
    return tables.value(levers[0], row.value, names)


def _block(rows: List[Tuple[str, float, Optional[float], str]], extra: List[str]) -> List[str]:
    """The rows aligned in columns, one space reserved after the label for
    a footnote marker; what each comes from is a data value, never a term,
    unless it is a sum of declared starts."""
    if not rows:
        return []
    terms = [glossary.GLOSSARY.get(what.replace(" ", "_")) for what, _, _, _ in rows]
    width = max(len(what) for what, _, _, _ in rows) + len(glossary.MARKER) * any(t and t.marked for t in terms)
    figures = max(len(num(mass)) for _, mass, _, _ in rows)
    lines = []
    for i, (what, mass, share, source) in enumerate(rows):
        text = "  %-*s  %*s" % (width, what, figures, num(mass)) + ("  %5s" % (
            share if share == SIGNED else pct(share)) if share is not None else "")
        free = not source.startswith((SUM, "!"))
        lead, run, command = source.partition(glossary.PROG)
        if source and len(text) + 2 + len(source) > tables.WIDTH:  # a long source: its own line, under
            lines += [text] + ([style.tag(part, "") for part in tables.command_lines("    " + lead, run + command)]
                               if run else [style.tag("    " + source, "", values=((4, 4 + len(source)),) if free else ())])
        else:
            start = len(text) + 2
            text += "  " + source if source else ""
            lines.append(style.tag(text.rstrip(), "", values=((start, len(text)),) if free else ()))
        if i == 0:
            lines += ["  " + line for line in extra]
    return lines


SUM = "= "  # a starting context line's sum


def _sum(view, starting: List[Fact], calls: Optional[int] = None) -> str:
    """The starting context as a sum that adds up to it: each start that
    began, largest first, ``N more`` past ``TERMS``, and
    ``inherited`` on its own, as in the cause table; nothing when there is
    one term."""
    inherited_mass = query.total([f for f in starting if f.dims.get(schema.CAUSE_DIM) == schema.INHERITED],
                                 view.metric, calls)
    own = [f for f in starting if f.dims.get(schema.CAUSE_DIM) != schema.INHERITED]
    terms = [(r.value, r.mass) for r in query.group(own, view.starts, view.metric, calls).rows
             if r.kind == query.REGULAR]  # a start as its started_by value: it pins as printed
    if len(terms) > TERMS:  # the fold as printed: the sum's whole less its other terms
        more = len(terms) - TERMS + 1
        terms = terms[:TERMS - 1]
        terms.append(("%d more" % more, tables.rest(query.total(starting, view.metric, calls),
                                                    [m for _, m in terms] + [inherited_mass] * bool(inherited_mass))))
    if inherited_mass:
        terms.append((schema.INHERITED, inherited_mass))
    if len(terms) < 2:
        return ""
    return SUM + " + ".join("%s %s" % (what, num(mass)) for what, mass in terms)


TERMS = 3  # a sum's terms of starts, ``N more`` the last


def copied(sel: Selection, forest: List[Fact]) -> List[str]:
    """Under a ``window=`` pin, each inherited increment counted
    here, as its parent window's exact breakdown by tool through the branch
    call, signed rows included, found by reference (D-FORK-INHERITED); per
    call, each part held by the fork's calls as the copy was."""
    if schema.WINDOW_DIM not in dict(sel.window_where):
        return []
    lines = []
    for f in sel.facts:
        if f.dims.get(schema.CAUSE_DIM) == schema.INHERITED:
            key, call = f.evidence[schema.PARENT_WINDOW], f.evidence[schema.BRANCH_CALL]
            delta = f.metrics[schema.CONTEXT_DELTA]
            scale = f.metrics[schema.CONTEXT_HELD] / delta / max(sel.calls, 1) if (
                sel.calls is not None and delta) else 1
            rows = query.group(query.through(forest, key, call), schema.TOOL_DIM, schema.CONTEXT_DELTA).rows
            lines.append("  %s %s copied from %s=%s through %s, by tool: %s" % (
                schema.INHERITED, num(delta * scale), schema.WINDOW_DIM,
                schema.window_value(key), at(call), ", ".join(
                    "%s %s" % (schema.residual_label(schema.TOOL_DIM) if r.kind == query.RESIDUAL else r.value,
                               num(r.mass * scale)) for r in rows)))
    return lines


STARTING = (schema.STARTING_CONTEXT, schema.INHERITED)  # the causes that enter as a window starts


def untraced(sel: Selection, facts: Optional[List[Fact]] = None) -> Tuple[float, float]:
    """The whole windows' ``ambiguous`` (or ``facts``', the view's) and their
    growth before shrink, each per call (D-AMBIGUOUS-OF-GROWTH): ambiguity
    is only ever growth, so growth is the base its share is read against."""
    held = {}
    for f in sel.window_facts if facts is None else facts:
        if f.kind == schema.INCREMENT:
            cause = f.dims.get(schema.CAUSE_DIM)
            held[cause] = held.get(cause, 0) + f.metrics.get(schema.CONTEXT_HELD, 0)
    calls = max(sel.calls or 0, 1)
    grown = sum(m for c, m in held.items() if c != schema.SHRINK and c not in STARTING)
    return held.get(schema.AMBIGUOUS, 0) / calls, grown / calls


OF_GROWTH = "%s of growth"  # the ambiguous share's base, wherever it prints
UNTRACED = "not traced to one source"


def over(sel: Selection, carrier: str, names: Names = None) -> str:
    """``over N <carrier>s in M windows``, M of the selection's when a
    drill shows fewer; the in-view line names the pins (one place)."""
    shown, windows = query.window_count(sel.facts), count(sel.n_windows, "window")
    if shown != sel.n_windows:
        windows = "%s of %s" % (num(shown), windows)
    n = sum(f.kind == carrier for f in sel.facts)
    facts = count(n, schema.PLURAL[carrier][:-1], schema.PLURAL[carrier])
    return "over %s in %s" % (facts, windows)


def pins(pairs: List[Tuple[str, str]], names: Names = None) -> str:
    """`` where dim=value ...`` for the pairs as the tables print them, or nothing."""
    return " where " + " ".join("%s=%s" % (d, schema.residual_label(d) if v is None else tables.value(d, v, names))
                                for d, v in pairs) if pairs else ""


