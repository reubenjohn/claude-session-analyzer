"""Depth, on request (UX_PRINCIPLES 2): the ``*`` that marks a coined
word where it first prints, and ``-v``, which explains ONLY what this
screen shows: each figure's working in the run's own numbers, and what
each marked word and catch-all row means. Narrowing first is how a user
aims it. The default screen prints ``-v`` as a command that pastes and
runs, with what it would add and what it costs in lines; ``-v`` prints that
block in the pointer's place. The table pointer beside it is the same
kind of line: the ``by DIM`` command for a table the screen left out.
A composite row's parts, always beside it, are this module's too
(``parts``, ``base_parts``). ``glossary.GLOSSARY`` is the one source of
every definition."""
import re
from typing import Dict, List, Sequence, Tuple

from . import glossary, headline, heads, leaves, levers, query, schema, style, tables
from .tables import WIDTH, count, num, pct, value

HEAD = "-v: "  # each part of the block opens with it
# spend's -v: the call totals it leaves out (its terms are worked under the checks)
OTHERS = "not in %s"
INDENT = "    "  # a wrapped line's continuation


def footnote(lines: List[str]) -> Tuple[List[str], List[str]]:
    """Each marked glossary term, at its first appearance in ``lines`` (a
    table's header aside: its rows carry the mark, the residual's always),
    takes the marker (a padded line gives up one space of its padding, so
    its columns hold); never inside a line's value spans: a project or a
    tool named like a term is a value, not the term. A term spelt with
    ``_`` is found spelt with a space too, and keyed as found. The terms
    marked, in the order they first appear."""
    found = []
    for term in (glossary.printed(t) for t, e in glossary.GLOSSARY.items() if e.marked):
        word = re.compile(r"(?<![\w=*-])%s(s?)(?![\w=-])" % re.escape(term).replace("_", "[_ ]"))
        for i, line in enumerate(lines):
            spans = getattr(line, "values", ())
            m = None if getattr(line, "role", "") in (style.HEADER, style.HINT, style.NEXT, style.WARN) else next(
                (m for m in word.finditer(line) if not any(a <= m.start() < b for a, b in spans)), None)
            if m:
                found.append((i, m.start(), line[m.start():m.end() - len(m.group(1))]))
                if line[m.end():m.end() + 1] != glossary.MARKER:
                    end = m.end()
                    pad = line.find("  ", end)  # padding gives up a space: the columns hold
                    pad = len(line) if pad < 0 else pad
                    text = line[:end] + glossary.MARKER + line[end:pad] + line[pad + 1:]

                    def moved(at: int) -> int:
                        return at + (end <= at <= pad) if pad < len(line) else at + (at >= end)
                    lines[i] = style.retag(line, text, [(moved(a), moved(b)) for a, b in spans])
                break
    return lines, [term for _, _, term in sorted(found)]



def _wrapped(text: str, first: str = "  ") -> List[str]:
    return style.wrap(text, WIDTH, first, INDENT)


def define(term: str, window: str = "") -> List[str]:
    """A marked word as this screen spells it: what it means, in one
    sentence on its own line, then the edge cases, why its number might
    surprise, under it; its example window pin one of this screen's,
    ``window``, when given; its ``glossary.AFTER`` entry folded in (only a
    marked word opens one)."""
    entry = glossary.GLOSSARY[glossary.key_of(term)]
    surprise = entry.surprise.replace(glossary.EXAMPLE_WINDOW, window or glossary.EXAMPLE_WINDOW)
    after = glossary.GLOSSARY.get(glossary.AFTER.get(glossary.key_of(term), ""))
    return _wrapped("%s: %s" % (term, entry.meaning)) + _wrapped(surprise, INDENT) + (_wrapped("its %s: %s; %s" % (
        glossary.AFTER[glossary.key_of(term)], after.meaning, after.surprise), INDENT) if after else [])


def _explains(lines: List[str], name: str, marked: Sequence[str] = ()) -> List[str]:
    """An explanation's lines, plain (an underline would vanish in dim
    text), its first underlining ``name`` where the screen ``marked`` it,
    as the marked term is (``style.Line.terms``): an underline is a ``*``'s
    answer, so a figure and a catch-all row open plain."""
    return [style.tag(line, "", terms=((2, 2 + len(name)),) * (i == 0 and name in marked))
            for i, line in enumerate(lines)]


CALLS_HELD = "calls held"  # each figure's working uses it: defined once, under the average's


def block(figures: Sequence[Tuple[str, str, str]], terms: Sequence[str],
          catch_alls: Sequence[str] = (), window: str = "") -> List[str]:
    """The ``-v`` block: each figure's working, then each marked word's
    definition (its example ``window`` pin one of the screen's) and each
    catch-all row's cases (``residual``), each opening with what it
    explains, underlined."""
    lines = []
    if figures:
        lines.append(style.tag(HEAD + "how the figures are computed, in this run's numbers", style.KEY))
        for name, how, working in figures:  # the formula, then this run's numbers on a line of their own
            lines += _explains(_wrapped("%s = %s" % (name, how)) + _wrapped(working, INDENT) if how else _wrapped(
                "%s: %s" % (name, working)), name, terms)
    if terms or catch_alls:
        lines.append(style.tag(HEAD + "what the marked words and the catch-all rows mean", style.KEY))
        for term in terms:
            lines += _explains(define(term, window), term, terms)
        for dim in (d for d in catch_alls if schema.RESIDUAL_NOTES.get(d, ("", []))[1]):
            label = "%s (by %s)" % (schema.residual_label(dim), dim)
            lines += _explains(_wrapped("%s: %s" % (label, schema.residual_cases(dim))), label, terms)
    return lines


def footer(words: bool, lines: int) -> str:
    """What ``-v`` adds to this screen, and what it costs, in lines."""
    return "how it's computed and checked%s (+%s)" % (", what * marks" if words else "",
                                                                count(lines, "line"))


def figures(view, sel: query.Selection, shown: Sequence[Tuple[query.Table, object]],
            facts: bool, names: Dict[str, str] = None) -> List[Tuple[str, str, str]]:
    """Each kind of figure on this screen and its working, in this run's
    numbers, the first row of the first table that prints it as the
    example: the headline's figure, a row's part of the average and its
    share, a window row's own average call;
    under ``by change``/``by call``, the list's own columns."""
    spec = schema.metric(view.metric)
    carried = [f for f in sel.facts if f.kind == spec.carrier]
    out = []
    if spec.aggregation == schema.PER_CALL:
        mass = sum(f.metrics[view.metric] for f in carried)
        what = glossary.printed(glossary.AVERAGE).replace("_", " ") if not sel.drill else (
            "the filtered part, %s" % ", ".join("%s=%s" % (d, schema.residual_label(d) if v is None else value(d, v, names))
                                              for d, v in sel.drill))
        out.append((what, "its changes' tokens × %s, summed, ÷ the calls in view" % CALLS_HELD,
                    "%s ÷ %s = %s" % (num(mass), num(sel.calls), num(sel.total))))
        out += [] if facts else [(CALLS_HELD, "", "the calls from the one a change entered at to its window's end")]
    else:
        out.append((glossary.printed(view.metric), "a call's input tokens, each kind × its price: worked"
                    " under the ✓ line", "summed over the %s: %s" % (count(len(carried), "call"), num(sel.total))))
        termed = dict(schema.SPEND_TERMS)
        out += [(OTHERS % view.metric, "", ", ".join(
            "%s %s" % (glossary.printed(n), num(query.total(carried, n))) for n, m in schema.METRICS.items()
            if m.carrier == schema.CALL and m.aggregation == schema.ADDITIVE and n != view.metric
            and n not in termed))]
    if facts:
        return out + leaves.figure_names(view.metric)
    first = next(((t, c) for t, c in shown if any(r.kind == query.REGULAR for r in t.rows)), None)
    if first:
        grouped, _ = first
        top = next(r for r in grouped.rows if r.kind == query.REGULAR)
        if spec.aggregation == schema.PER_CALL:
            out.append((glossary.printed(view.metric), "a row's changes' tokens × calls held, summed, ÷ the calls"
                        " in view", "%s: %s ÷ %s = %s" % (value(grouped.dim, top.value, names),
                                                          num(top.mass * sel.calls), num(sel.calls), num(top.mass))))
        out.append(("share", "a row ÷ its table's = 100% row", "%s: %s ÷ %s = %s" % (
            value(grouped.dim, top.value, names), num(top.mass), num(grouped.base), pct(grouped.share(top.mass)))))
    windowed = next(((t, c) for t, c in shown if any(n == glossary.AVG_CALL or n == tables.AVG_CALL for n, _ in c or ())
                     and any(r.kind == query.REGULAR for r in t.rows)), None)  # only where the column prints
    if windowed:
        grouped, _ = windowed
        top = next(r for r in grouped.rows if r.kind == query.REGULAR)
        mine = [f.metrics[schema.CONTEXT_TOKENS] for f in sel.window_facts
                if f.kind == schema.CALL and f.dims.get(grouped.dim) == top.value]
        gap = top.mass * (sel.calls or 0) - sum(mine)  # the row's shrink
        out.append((glossary.printed(glossary.AVG_CALL), "a window row's calls' sizes summed ÷ its own calls",
                    "%s: %s ÷ %s = %s" % (value(grouped.dim, top.value, names), num(sum(mine)), num(len(mine)),
                                          num(sum(mine) / max(len(mine), 1))) + (
                        "; sizes = part of avg's %s - %s shrunk" % (num(top.mass * sel.calls), num(gap))
                        if not sel.drill and num(gap) != "0" else "")))
    return out


def pointer(command: str, gloss: str, pad: int = 0) -> List[str]:
    """A way deeper as a command that pastes and runs, its gloss beside it,
    at the column ``pad``, where the line has room, else under it: the
    glosses beside their commands align."""
    first = style.command_lines("", command)
    if gloss and len(first) == 1 and max(pad, len(command)) + 2 + len(gloss) <= tables.WIDTH:
        first = [command.ljust(pad) + "  " + gloss]
    elif gloss:
        first += ["    " + gloss]
    return [style.tag(line, style.KEY, values=((0, len(command)),) if glossary.PROG in line else ()) for line in first]


ALSO = "also by "  # the table pointer's gloss: the other tables, each by DIM away


def also_by(sel: query.Selection, view, carrier: str, printed: List[str],
            inv) -> List[Tuple[str, str]]:
    """The tables a screen leaves out that would split its facts: the
    command for the first, its gloss ``also by`` the rest, each ``by DIM`` away."""
    order = list(view.also) + [d for d in schema.KIND_DIMENSIONS[carrier] if d not in view.also]
    rest = [d for d in levers.open_dims(sel, tuple(order), carrier) if d not in printed]
    if not rest:
        return []
    return [(inv.command(by=rest[0]), ALSO + ", ".join(rest[1:]) if rest[1:] else "")]


def base_parts(sel: query.Selection, dim: str, metric: str) -> List[Tuple[str, float]]:
    """The ``= 100%`` row's parts by cause, wherever it would read as one
    cause's figure and is not: in a table of a dimension only some causes
    carry (``tool``, ``command``), when its base holds more than one cause,
    or less of one than the cause table's row; each the part of its cause
    that has a ``dim`` (printed ``with a tool:``: an ambiguous change has a
    tool when every candidate shared one, D-AMBIGUOUS-TOOL), so by tool's
    and by command's differ by what has a tool and no command. None when
    it is every cause's, as a window dimension's is, exactly one cause's
    row (by reason: the ambiguous), or the cause table's rows exactly
    (under tool=Bash)."""
    carrier = schema.metric(metric).carrier
    if (dim == schema.CAUSE_DIM or dim in schema.WINDOW_DIMENSIONS
            or schema.CAUSE_DIM not in schema.KIND_DIMENSIONS[carrier]):
        return []
    rows = lambda facts: {r.value: r.mass for r in query.group(facts, schema.CAUSE_DIM, metric, sel.calls).rows
                          if r.kind == query.REGULAR}
    whole = rows(sel.facts)
    parts = rows([f for f in sel.facts if f.dims.get(dim) is not None])
    if (len(parts) < 2 or set(parts) == set(whole)) and all(abs(m - whole.get(c, 0)) < 0.5 for c, m in parts.items()):
        return []  # one cause's whole row, or the cause table's own rows: nothing reads otherwise
    return sorted(parts.items(), key=lambda p: -p[1])


def parts(sel: query.Selection, dim: str, metric: str) -> List[Tuple[str, float]]:
    """The catch-all row's parts, largest first: its facts by cause (a
    call, which has none, by what started its window); none under a pin of
    that dimension, whose one value the filter already names."""
    carrier = schema.metric(metric).carrier
    if dim not in schema.KIND_DIMENSIONS[carrier]:
        return []
    by = schema.CAUSE_DIM if schema.CAUSE_DIM in schema.KIND_DIMENSIONS[carrier] else schema.STARTED_BY_DIM
    lacking = query.select(sel.facts, [(dim, None)])
    if not lacking or by == dim or by in dict(sel.where):  # a pinned cause: its one part repeats the pin
        return []
    return [(r.value, r.mass) for r in query.group(lacking, by, metric, sel.calls).rows
            if r.kind == query.REGULAR]


# A cause's gloss beside its row, where the line has room: never a synonym (UX_PRINCIPLES 2).
GLOSSES = {c: glossary.GLOSSARY[c].gloss for c in schema.CAUSES if glossary.GLOSSARY[c].gloss}


def glosses(sel: query.Selection, grouped: query.Table, names: Dict[str, str] = None,
            closing: bool = False) -> Dict[str, str]:
    """What prints beside a table's rows: each cause's gloss in the cause
    table; elsewhere the shrink's above the table's ``closing`` row, a
    window's subagent, and what makes a command ``<tool>:other``."""
    if grouped.dim == schema.CAUSE_DIM:
        return GLOSSES
    others = {r.value: glossary.OTHER_GLOSS for r in grouped.rows if grouped.dim == schema.COMMAND_DIM
              and r.kind == query.REGULAR and r.value.endswith(":" + heads.OTHER)}
    return dict({schema.SHRINK: GLOSSES[schema.SHRINK]} if closing else {}, **subagents(sel, grouped.dim, names),
                **others)


def subagents(sel: query.Selection, dim: str, names: Dict[str, str] = None) -> Dict[str, str]:
    """In a window table, a window's gloss: its subagent as the subagent
    table prints it, ``main`` too (the row's value stays the typable id)."""
    if dim != schema.WINDOW_DIM:
        return {}
    sub = schema.SUBAGENT_DIM
    return {schema.window_value(f.window): tables.value(sub, f.dims[sub], names) if f.dims.get(sub)
            else schema.residual_label(sub) for f in sel.window_facts}
