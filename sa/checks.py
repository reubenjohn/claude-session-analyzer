"""The checks, last (UX_PRINCIPLES 2, 3): ALWAYS a ``✓`` line saying what
is checked, in plain words, printed only over arithmetic that reconciles;
ON REQUEST (``-v``) that arithmetic as a vertical worked equation in the
run's own numbers; ON TRIGGER a short line per material uncertainty, and
the reconciliation in full when it fails (exit 1, decided by the selection, never here).

Context checks the two identities ``walk`` holds by construction, over
whole windows: each change times the calls that held it, over the calls,
is the mean measured call size; the tokens added less the shrinks are the
final window sizes; and the calls after their window's first (calls -
windows) split into one source, ambiguous and shrank, the measured rates
``-v`` prints. ALWAYS too, the ambiguous share of growth (whole windows,
D-AMBIGUOUS-OF-GROWTH): what could not be traced, with its base, unless
the screen's cause table prints the ambiguous row (UX_PRINCIPLES 2).
Material, a ``!`` line in its place: that share at or above
``AMBIGUOUS_MATERIAL``, or a ``shrink`` at or beyond ``SHRINK_MATERIAL``
(of the average before shrink, the cause table's ``= 100%`` row), each
with the command that shows those changes, the pins kept; none when the
cause is pinned; the shrink's beside the headline's shrink row instead,
where one prints (``shrinking``).

Spend reconciles no window, so it checks what it prints, as its one line:
each table's rows, its catch-all and signed rows included, sum to the
headline, in the screen's own numbers."""
from typing import Callable, List, Optional, Sequence, Tuple

from . import glossary, headline, query, reconciliation, schema, style, tables
from .query import Selection
from .tables import count, num

AMBIGUOUS_MATERIAL = 0.10  # of growth (D-AMBIGUOUS-OF-GROWTH): an ambiguous share worth its own line
SHRINK_MATERIAL = 0.01     # likewise, |shrink|
OK = "%s numbers add up" % tables.OK_MARK
LAST_SIZES = "windows' last sizes"  # what the changes sum to: each window's size at its end
CHECKED = "%s over %s: rows to the average, changes to each window's last size"
INDENT = "  "


def _status(holds: bool) -> str:
    return "OK" if holds else "MISMATCH"


def _reconciliation(r: reconciliation.Reconciliation) -> List[str]:
    """The reconciliation in full, printed only when it fails."""
    terms = " + ".join("%s %s" % (c, num(r.by_cause[c])) for c in schema.CAUSES)
    reasons = ", ".join("%s %s" % (k, num(v)) for k, v in r.by_reason.items() if v)
    return [style.tag(line, style.BAD) for line in [
        "%s reconciliation over %s: %s = %s; final occupancy %s: %s"
        % (tables.BAD_MARK, count(r.windows, "window"), terms, num(r.booked),
           num(r.final_occupancy), _status(r.mass_holds)),
        "%s held by calls %s, calls' sizes summed %s, %d of %d windows equal: %s"
        % (tables.BAD_MARK, num(r.held), num(r.occupancy), r.held_windows, r.windows,
           _status(r.held_holds)),
        "%s %s (= %s - %s): exact %s + ambiguous %s [%s] + shrink %s: %s"
        % (tables.BAD_MARK, gaps(r.intervals), count(r.calls, "call"), count(r.windows, "window"),
           _rate(r, r.exact), _rate(r, r.ambiguous), reasons or "none", _rate(r, r.shrink),
           _status(r.count_holds)),
        "it holds by construction (walk.py), so a mismatch is a bug in this tool"]]


def gaps(n: int) -> str:
    """The reconciliation's unit, in calls: each call after its window's
    first grew (or shrank) from the one before, so a window of N calls has
    N - 1; one such step can book two changes."""
    return count(n, "call") + " after their window's first"


def _rate(r: reconciliation.Reconciliation, n: int) -> str:
    return "%s (%.1f%%)" % (num(n), 100.0 * n / r.intervals) if r.intervals else "0"


def _worked(rows: Sequence[Tuple[str, str, str]]) -> List[str]:
    """A vertical equation: labels left, figures right-aligned in one
    column, each line's verdict after it."""
    width = max(len(label) for label, _, _ in rows)
    figures = max(len(figure) for _, figure, _ in rows)
    return [style.tag(("%s%-*s  %*s  %s" % (INDENT, width, label, figures, figure, after)).rstrip(), style.KEY)
            for label, figure, after in rows]


def context(sel: Selection, more: Optional[Callable[[str], str]] = None,
            said: bool = False, shrink_said: bool = False) -> Tuple[List[str], List[str]]:
    """The context view's lines (what is checked, in plain words; the
    ambiguous share of growth unless ``said``, the cause table having
    printed the row, or its trigger; the shrink's trigger unless the
    headline's shrink row carries it, ``shrink_said``) and its ``-v`` worked equation; a failed
    reconciliation in full instead."""
    r = sel.reconciliation
    if not r.holds:
        return _reconciliation(r), []
    lines = [style.tag(CHECKED % (OK, count(sel.n_windows, "window")), style.GOOD)] + _material(sel, more, said, shrink_said)
    shrink = r.by_cause[schema.SHRINK]
    added = ("tokens added %s - tokens shrunk %s" % (num(r.booked - shrink), num(-shrink)) if shrink
             else "tokens added")  # tokens, the unit of the window sizes: never a table's part of avg
    split = " + ".join("%s %s" % (what, name) for what, name in (  # the rates' base said once, in words
        (_rate(r, r.exact).replace("%)", "% of those calls)"), "one source"), (_rate(r, r.ambiguous), schema.AMBIGUOUS),
        (num(r.shrink), "shrank")))
    worked = _worked([
        ("each change's tokens × calls held", num(r.held), ""),
        ("÷ calls in view", num(r.calls), ""),
        ("= %s" % tables.TOTAL_LABEL[2:], num(r.held / max(r.calls, 1)),
         "%s = mean measured call size" % tables.OK_MARK),
        (added, "= " + num(r.booked), "%s = the %s" % (tables.OK_MARK, LAST_SIZES))])
    held = sum(f.metrics.get(schema.CONTEXT_HELD, 0) for f in sel.window_facts
               if f.kind == schema.INCREMENT and f.dims.get(schema.CAUSE_DIM) == schema.SHRINK)
    if shrink and not sel.drill:  # the tokens shrunk, as the tables' shrink row counts them: per call
        worked.append(style.tag("%s%s row: %s (the %s tokens shrunk × calls held) ÷ %s = %s" % (
            INDENT, schema.SHRINK, num(held), num(shrink), count(r.calls, "call"), num(held / max(r.calls, 1))),
            style.KEY))
    worked += [style.tag(line, style.KEY) for line in (
        "%s%s = %s - %s, counted (not tokens)" % (INDENT, gaps(r.intervals), count(r.calls, "call"),
                                                  count(r.windows, "window")),
        "%s  = %s  %s" % (INDENT, split, tables.OK_MARK))]
    return lines, worked


def _material(sel: Selection, more: Optional[Callable[[str], str]], said: bool = False,
              shrink_said: bool = False) -> List[str]:
    """ALWAYS the ambiguous share of the whole windows' growth (not again
    when ``said``: a cause table on screen, or the headline of a cause pin,
    prints it); ON TRIGGER, it at or above ``AMBIGUOUS_MATERIAL`` of growth,
    or a shrink at or beyond ``SHRINK_MATERIAL`` of the average before
    shrink, ``!`` and the command that shows what it holds (``more``, given
    the cause; none when the cause is pinned); the shrink's not when
    ``shrink_said``: the headline's shrink row carries it."""
    ambiguous, grown = headline.untraced(sel, sel.facts)  # the view's own: as every figure, its population
    lines = []
    share = ambiguous / grown if num(grown) != "0" else 0  # a share of a base that prints 0: none
    # one sentence: the ambiguous row's own figure, its base, what it is, then the command that
    # shows it, whole and runnable (``!`` before it on trigger); none when it is all there is
    what = "%s (%s %s) %s: " % (num(ambiguous), headline.OF_GROWTH % tables.pct(share), num(grown), headline.UNTRACED)
    if share >= AMBIGUOUS_MATERIAL and more:
        lines += [style.tag(line, style.WARN) for line in style.command_lines(
            "%s! %s" % (INDENT, what), more(schema.AMBIGUOUS))]
    elif share and not said and (schema.CAUSE_DIM, schema.AMBIGUOUS) not in sel.drill:
        lines += style.command_lines(INDENT + what, more(schema.AMBIGUOUS)) if more else [INDENT + what[:-2]]
    trigger = shrinking(sel, more)
    if trigger and not shrink_said:  # one line: the share, its threshold, what shows it
        lines += [style.tag(line, style.WARN) for line in style.command_lines(
            "%s! %s %s of the average, %s: " % ((INDENT, schema.SHRINK) + trigger[:2]), trigger[2])]
    return lines


def shrinking(sel: Selection, more: Optional[Callable[[str], str]]) -> Optional[Tuple[str, str, str]]:
    """ON TRIGGER, a shrink at or beyond ``SHRINK_MATERIAL`` of the whole
    windows' average before shrink: its share and threshold, and the
    command that shows it (``more``); None below it, or with no command."""
    held = {}
    for f in sel.window_facts:
        if f.kind == schema.INCREMENT:
            cause = f.dims.get(schema.CAUSE_DIM)
            held[cause] = held.get(cause, 0) + f.metrics.get(schema.CONTEXT_HELD, 0)
    base = sum(m for c, m in held.items() if c != schema.SHRINK)
    shrink = held.get(schema.SHRINK, 0) / base if base else 0
    if abs(shrink) < SHRINK_MATERIAL or not more:
        return None
    return tables.pct(shrink), "beyond -%.0f%%" % (100 * SHRINK_MATERIAL), more(schema.SHRINK)


def spend(sel: Selection, shown: Sequence[query.Table]) -> Tuple[List[str], List[str]]:
    """The spend view's line, and per table shown, its rows summed against
    the headline: a ``✓`` only where the printed figures add up, said once
    when tables add up alike (a row term only where rows print); with no
    table (a pin left none open, or the facts' list under its Σ line), the
    calls' spend summed against it: every screen closes with a ✓."""
    if not shown:  # no table (a pin left none open), or the facts' list: the calls summed
        calls = [f for f in sel.facts if f.kind == schema.CALL]
        summed = sum(f.metrics[schema.SPEND] for f in calls)
        ok = num(summed) == num(sel.total)
        return [style.tag(("%s: %s summed = %s %s %s" % (
            OK if ok else tables.BAD_MARK, count(len(calls), "call"), glossary.printed(schema.SPEND), num(summed),
            "" if ok else "not the headline's %s" % num(sel.total))).rstrip(), style.GOOD if ok else style.BAD)], (
            priced(sel) if ok else [])
    worked, holds = [], True
    for grouped in shown:
        regular = sum(r.mass for r in grouped.rows if r.kind == query.REGULAR)
        others = [(r, r.value) for r in grouped.rows if r.kind != query.REGULAR]
        total = regular + sum(r.mass for r, _ in others)
        ok = num(total) == num(sel.total)
        holds = holds and ok  # a base holding its catch-all (main) sums its rows, then it
        within = any(grouped.in_base(r) for r, _ in others)
        regular = tables.rest(total, [r.mass for r, _ in others])  # as printed: the rows add up to it
        terms = ["%s %s" % ("rows" if within else tables.BASE_LABEL, num(regular))] * any(
            r.kind == query.REGULAR for r in grouped.rows) + [
            "%s %s" % (schema.residual_label(grouped.dim) if r.kind == query.RESIDUAL else v, num(r.mass)) for r, v in others]
        worked.append(style.tag("%s%s: %s = %s %s  %s" % (
            INDENT, tables.title(grouped.dim), " + ".join(terms), glossary.printed(schema.SPEND), num(total),
            "%s the headline's" % tables.OK_MARK if ok else "%s not the headline's %s" % (
                tables.BAD_MARK, num(sel.total))), style.KEY))
    if not holds:
        return [style.tag(line.strip(), style.BAD) for line in worked], []
    said = ["%s: %s" % (OK, line.strip().split(": ", 1)[1].rsplit("  ", 1)[0]) for line in worked]
    return [style.tag(line, style.GOOD) for i, line in enumerate(said) if line not in said[:i]], priced(sel)


def priced(sel: Selection) -> List[str]:
    """``-v``: spend as its price equation in the run's own numbers, each
    term a call metric (``schema.SPEND_TERMS``) summed then weighted (and
    ``rounded``, so the printed terms add up), their sum against the
    headline: a ``✓`` only where it reconciles."""
    calls = [f for f in sel.facts if f.kind == schema.CALL]
    tokens = [sum(f.metrics.get(name, 0) for f in calls) for name, _ in schema.SPEND_TERMS]
    summed = sum(t * w for t, (_, w) in zip(tokens, schema.SPEND_TERMS))
    rows = [("%s%s ×%s" % ("+ " if i else "", glossary.printed(name), weight), num(figure),
             "= %s × %s" % (num(t), weight)) for i, ((name, weight), t, figure) in enumerate(zip(
                 schema.SPEND_TERMS, tokens, rounded([t * w for t, (_, w) in zip(tokens, schema.SPEND_TERMS)])))]
    ok = num(summed) == num(sel.total)
    rows.append(("= %s" % glossary.printed(schema.SPEND), num(summed), "%s the headline's" % tables.OK_MARK if ok
                 else "%s not the headline's %s" % (tables.BAD_MARK, num(sel.total))))
    return _worked(rows)


def rounded(parts: Sequence[float]) -> List[int]:
    """Each part rounded so they add up to their sum, rounded: the largest
    remainders take the leftover units (each is still within 1 of its
    figure). For terms no other line prints, as the price equation's."""
    floors = [int(p // 1) for p in parts]
    short = int(round(sum(parts))) - sum(floors)
    order = sorted(range(len(parts)), key=lambda i: -(parts[i] - floors[i]))
    return [f + (i in order[:short]) for i, f in enumerate(floors)]
