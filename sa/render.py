"""Plain-text rendering of a selection, in reading order: scope (the
population), answer (headline, lever walk, peak), tables or leaves, one key,
checks. The tables are grouped here from the selection's facts; its total
and reconciliation come with it, so nothing here decides the exit status."""
from typing import Dict, List, NamedTuple, Optional, Tuple

from . import checks, glossary, grammar, headline, leaves, levers, notes, paths, query, schema, scope, style, tables
from .corpus import Corpus
from .query import Selection
from .schema import Fact
from .tables import count, num

LIMIT = 5  # a default table's rows; ``by DIM`` prints every one


class View(NamedTuple):
    """The shape of one report: which metric, which tables by default, and
    whether the total is the windows' final occupancies, which the checks
    then reconcile."""
    metric: str
    tables: Tuple[str, ...]  # printed by default
    levers: Tuple[str, ...]  # the headline walks down these; a value lies under one of the lever above
    reconciles: bool
    starts: Optional[str] = None  # the dimension the starting context splits by; None: no such line
    also: Tuple[str, ...] = ()  # the ``by DIM`` pointer's order, any other open dimension after them


def report(view: View, sel: Selection, loaded: Corpus, by: Optional[str], inv: grammar.Invocation,
           verbose: bool = False, forest: List[Fact] = (),
           names: Optional[Dict[str, str]] = None) -> List[str]:
    """Every line of the view, in reading order: the scope, the answer
    (headline, lever walk, next command), the tables a pin left open (``by
    DIM`` one whole, ``by DIM,DIM`` each so in turn, or the facts), the ways deeper as commands (``by DIM``,
    ``-v`` and its cost, or its block), then the checks, no blank between."""
    spec = schema.metric(view.metric)
    facts_by = grammar.FACTS[inv.view]
    read = [style.tag(line, style.SCOPE, values=getattr(line, "values", ()))
            for line in scope.population(view, sel, loaded, inv.since_text is None, forest, names)]
    if not sel.n_windows:  # nothing to show, so nothing to check: the wider read, when there is one
        wider = loaded.since_days is not None and inv._replace(since_text=grammar.ALL).command(by=by)
        return read + ["", NOTHING] + (_command(tables.command_lines(NEXT, wider)) if wider else [])
    shown, body, catch_alls, ways = [], [], [], []
    if by == facts_by:
        pinned = [i for d, v in sel.where for i in (d,) + (grammar.IMPLIES.get(d, ()) if v is not None else ())]
        body = leaves.leaves(sel.facts, view.metric, sel.calls, sel.total, pinned, names,
                             LIMIT, lambda w: inv.command(by=schema.WINDOW_DIM) if w is None else inv.command(
                                 by=facts_by, add=[(schema.WINDOW_DIM, w)]), paths.tilde(loaded.root)) + [""]
    else:
        dims = by.split(",") if by else levers.open_dims(sel, view.tables, spec.carrier)
        above, repeats, printed = None, [], []
        causes = schema.CAUSE_DIM in dims  # its rows are every catch-all's parts: none repeat under them
        closed = False  # the shrink row and the = average call print once a screen, in the first table
        for dim in dims:
            grouped = query.group(sel.facts, dim, view.metric, sel.calls)
            if dim in schema.ORDERED:  # bands read fullest first, not by mass
                order = schema.ORDERED[dim]
                grouped = grouped._replace(rows=sorted(grouped.rows, key=lambda r: (
                    r.kind != query.REGULAR, order.index(r.value) if r.kind == query.REGULAR else 0)))
            labels = above and query.relabels(sel.facts, above.dim, dim, view.metric)
            printed.append(dim)
            if labels and len(labels) <= LIMIT and not by:  # the table would repeat the one above
                repeats.append((dim, labels))
                line = tables.relabelled(above, repeats, names)
                if len(repeats) > 1:  # the tables repeating one table share its line
                    body[-2] = line
                else:
                    body.insert(-1, line)
            elif grouped.rows:
                above, repeats = grouped, []
                counts = window_counts(sel, dim, view.metric)
                shown.append((grouped, counts))
                if any(r.kind == query.RESIDUAL for r in grouped.rows):
                    catch_alls.append(dim)
                total = _total(view, sel) if (dim == schema.CAUSE_DIM or by) and not closed else None
                body += tables.table(
                    grouped, view.metric, None if by else LIMIT, total=total, names=names,
                    counts=counts, more=inv.command(by=dim), parts=notes.parts(sel, dim, view.metric),
                    glosses=GLOSSES if dim == schema.CAUSE_DIM else dict({  # shrink's, above its = average call
                        schema.SHRINK: GLOSSES[schema.SHRINK]} if total else {}, **subagents(sel, dim, names)),
                    pin=inv.command(add=[(dim, schema.residual_label(dim))]), causes=causes and dim != schema.CAUSE_DIM,
                    base_parts=notes.base_parts(sel, dim, view.metric), signed=not closed) + (
                    [WHOLE_WINDOWS if sel.drill else WINDOW_ROWS] * any(n == tables.AVG_CALL for n, _ in counts or ())
                    ) + [""]
                closed = closed or total is not None or any(r.kind == query.SIGNED for r in grouped.rows)
        ways = notes.also_by(sel, view, spec.carrier, printed, inv)
    # the glosses beside their commands align; one that goes under its command sets no column
    pad = max([len(c) for c, g in ways if len(c) + 2 + len(g) <= tables.WIDTH]
              + [len(inv.command(by=by, verbose=True))])
    def more(c: str) -> str:  # a trigger's command keeps the pins (a shrink's, of whole windows, the window pins)
        kept = [p for p in inv.pins if c != schema.SHRINK or p[0] in schema.WINDOW_DIMENSIONS]
        return inv._replace(pins=tuple(kept)).command(add=[(schema.CAUSE_DIM, c)])
    more = more if view.reconciles and len(query.values(sel.facts, schema.CAUSE_DIM, view.metric)) > 1 else None
    shrunk = headline.shrunk(view, sel)  # the headline's shrink row, which carries the shrink's trigger
    above = (read + [""] + headline.headline(view, sel, forest, names, shrunk and checks.shrinking(sel, more))
             + start_lever(sel) + next_step(view, sel, by, inv, names) + [""] + body)
    if view.reconciles:
        closing, worked = checks.context(sel, more, said=not sel.drill and any(t.dim == schema.CAUSE_DIM for t, _ in shown),
                                         shrink_said=bool(shrunk))
    else:
        closing, worked = checks.spend(sel, [t for t, _ in shown])
    lines, terms = notes.footnote(above + closing)
    figures = notes.figures(view, sel, shown, by == facts_by, names) + scope.explained(loaded, forest)
    block = notes.block(figures, terms, catch_alls,
                        "%s=%s" % (schema.WINDOW_DIM, schema.window_value(sel.facts[0].window)) if sel.facts else "")
    catch_alls = [d for d in catch_alls if schema.RESIDUAL_NOTES.get(d, ("", []))[1]]  # a case list to tell
    deeper = []
    for _ in range(2):  # -v's cost, exactly: its lines less the pointer's own, which it replaces
        deeper = notes.pointer(inv.command(by=by, verbose=True), notes.footer(
            bool(terms or catch_alls), len(block) + len(worked) - max(len(deeper), 1)), pad)
    tail = [line for c, gloss in ways for line in notes.pointer(c, gloss, pad)] + (block if verbose else deeper)
    sep = [""] if not tail and above[-1] else []  # the ways deeper and the checks share a section
    return lines[:len(above)] + tail + sep + lines[len(above):] + (worked if verbose else [])


def subagents(sel: Selection, dim: str, names: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """In a window table, a subagent's window's gloss: its subagent as
    the subagent table prints it (the row's value stays the typable id)."""
    if dim != schema.WINDOW_DIM:
        return {}
    return {schema.window_value(f.window): tables.value(schema.SUBAGENT_DIM, f.dims[schema.SUBAGENT_DIM], names)
            for f in sel.window_facts if f.dims.get(schema.SUBAGENT_DIM)}


# A cause's gloss beside its row, where the line has room: never a synonym (UX_PRINCIPLES 2).
GLOSSES = {c: glossary.GLOSSARY[c].gloss for c in schema.CAUSES if glossary.GLOSSARY[c].gloss}


def window_counts(sel: Selection, dim: str, metric: str) -> Optional[tables.Counts]:
    """A window dimension's count columns, one set in every view (a window
    table is one kind of table): per value, the windows the view's facts come
    from and the calls they hold (a window has one value, so each adds up;
    the residual's under ``None``), then, in a per-call view, those calls'
    own average size (``tables.AVG_CALL``, a mean: never summed), which the
    row's part of the average is not (spend prints none: a size is no cost); for any other table, None,
    which counts its carrier, or in a per-call view none, ``[]``: a part of
    the average needs no count to be recomputed. One window a row: no windows column."""
    per_call = schema.metric(metric).aggregation == schema.PER_CALL
    if dim not in schema.WINDOW_DIMENSIONS:
        return [] if per_call else None
    shown = {f.window for f in sel.facts}
    per: Dict[Optional[str], Tuple[set, List[Fact]]] = {}
    for f in sel.window_facts:
        if f.window in shown:
            keys, calls = per.setdefault(f.dims.get(dim), (set(), []))
            keys.add(f.window)
            calls += [f] if f.kind == schema.CALL else []
    windows = {v: len(k) for v, (k, _) in per.items()}
    return [("windows", windows)] * any(n > 1 for v, n in windows.items() if v is not None) + [  # 1 a row: none
            (schema.PLURAL[schema.CALL], {v: len(c) for v, (_, c) in per.items()})] + [
            (tables.AVG_CALL, {v: query.mean(c, schema.CONTEXT_TOKENS)[0] for v, (_, c) in per.items()})] * per_call


# Under a window table with an avg call, what each figure is over: a row's counts are of whole
# windows (under a drill, those with a change the pins kept); its part of avg is over every call.
WHOLE_WINDOWS = "windows, calls, avg call: of whole windows with a matching change; part of avg ÷ all calls"
WINDOW_ROWS = "a row: whole windows; part of avg: all they held ÷ all calls, before shrink; avg call ÷ its calls"
NEXT = "→ next: "


def start_lever(sel: Selection) -> List[str]:
    """Under a ``cause=starting_context`` pin, which no table splits by
    content, its lever in the run's own numbers: the windows started, the
    tokens each started with on average (its changes' own tokens), and the
    start most windows had."""
    if list(sel.drill) != [(schema.CAUSE_DIM, schema.STARTING_CONTEXT)]:
        return []
    starts = [f for f in sel.facts if f.kind == schema.INCREMENT]
    by = query.group(starts, schema.STARTED_BY_DIM, schema.CONTEXT_DELTA)
    top = max((r for r in by.rows if r.kind == query.REGULAR), key=lambda r: r.count, default=None)
    if not starts or top is None:
        return []
    head = "  %s × %s tokens each on average:" % (count(len({f.window for f in starts}), schema.WINDOW_DIM),
                                                 num(query.total(starts, schema.CONTEXT_DELTA) / len(starts)))
    lever = "fewer windows (%s %s) or smaller starts" % (num(top.count), top.value)
    lines = [head + " " + lever] if len(head) + 1 + len(lever) <= tables.WIDTH else [head, "    " + lever]
    return [style.tag(line, "", values=((line.find(top.value), line.find(top.value) + len(top.value)),) * (
        top.value in line)) for line in lines]  # a start is a value: no term's * in it


def next_step(view: View, sel: Selection, by: Optional[str], inv: grammar.Invocation,
              names: Optional[Dict[str, str]] = None) -> List[str]:
    """Under the headline, the path's next step as a command that pastes
    and runs, the current pins kept, motivated by what the screen shows: the
    pin of the headline's own walk (the top value of the first lever left
    open: the top tool, then within a pinned tool its top command; its
    catch-all's pin, ``'tool=no tool'``, where that outweighs the top row and
    no cause table prints: the catch-all is then one cause's), or the facts (``by change``) once none is open; on the facts, the window
    printed first, while several print; none when there is nothing to show."""
    carrier = schema.metric(view.metric).carrier
    facts_by = grammar.FACTS[inv.view]
    carried = [f for f in sel.facts if f.kind == carrier]
    if not carried:
        return []
    add: List[Tuple[str, str]] = []
    if by == facts_by:
        if len({f.window for f in carried}) < 2:
            return []
        top = max({f.window for f in carried}, key=lambda k: sum(
            abs(f.metrics[view.metric]) for f in carried if f.window == k))  # as ``leaves`` orders them
        add = [(schema.WINDOW_DIM, schema.window_value(top))]
    one_cause = schema.CAUSE_DIM in schema.KIND_DIMENSIONS[carrier] and not levers.open_dims(
        sel, (schema.CAUSE_DIM,), carrier)  # no cause table: a catch-all is that one cause's own
    for dim in levers.open_dims(sel, view.levers, carrier) if not add else ():
        rows = query.group(sel.facts, dim, view.metric, sel.calls).rows
        top = next((r for r in rows if r.kind == query.REGULAR), None)
        rest = next((r for r in rows if r.kind == query.RESIDUAL), None)
        if top is not None and one_cause and rest is not None and rest.mass > top.mass:
            add = [(dim, schema.residual_label(dim))]  # where the mass is: the catch-all's own pin
        elif top is not None:
            add = [(dim, tables.value(dim, top.value, names))]
        if add:
            break
    return _command(tables.command_lines(NEXT, inv.command(by=facts_by if by == facts_by or not add else None,
                                                           add=add)))


def _command(lines: List[str]) -> List[str]:
    """The next step's lines, the command painted as one."""
    return [style.tag(line, style.NEXT, values=((line.find(glossary.PROG), len(line)),) if glossary.PROG in line else ())
            for line in lines]


NOTHING = "nothing in view: no file read holds a call"


def _total(view: View, sel: Selection) -> Optional[str]:
    """The cause table's closing text: its rows, the average, against the
    calls' mean size (the held identity, per window), for a whole-window
    view that reconciles; no drill has one."""
    if not view.reconciles or sel.drill:
        return None
    if sel.reconciliation.held_holds:
        return "%s = mean call size" % tables.OK_MARK
    return "%s does not match the mean call size (below)" % tables.BAD_MARK
