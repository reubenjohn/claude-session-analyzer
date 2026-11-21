"""The levers: the dimensions a view walks down to what to cut
(``render.View.levers``), which of them a selection leaves open, and the
walk itself, the largest row of each within the one before. The headline
prints the walk; the next step pins its first row; the table pointer
offers the dimensions left open."""
from typing import List, Optional, Tuple

from . import query, schema, tables
from .tables import num
from .query import Selection
from .schema import Fact

Names = Optional[dict]  # a value -> its printed label (``cli.subagent_names``)


def open_dims(sel: Selection, dims: Tuple[str, ...], carrier: str) -> List[str]:
    """The dimensions left open: those whose carrier facts do not all share
    one value, pinned or not (a pinned command implies its tool, a pinned
    window its subagent, session and project; a corpus of one ``peak``
    band has none to pin; no fact, none): a table or lever over one value only repeats
    the filter, or the scope."""
    return [dim for dim in dims
            if len({f.dims.get(dim) for f in sel.facts if f.kind == carrier}) > 1]


LARGEST = "largest part: "  # the growth's largest part, walked down the levers: a part, never all of it
WITHIN = ", of which "  # the walk's next step: the largest row within the one before


def largest(table: query.Table) -> Optional[query.Row]:
    """The largest regular row: the first, the rows being sorted by mass."""
    return next((r for r in table.rows if r.kind == query.REGULAR), None)


def followed(sel: Selection, dim: str, metric: str, carrier: str) -> Optional[query.Row]:
    """The catch-all row of ``dim`` the next step follows and the headline
    names: with one cause in view (no cause table: the catch-all is that
    cause's own), where it outweighs the top row; else None."""
    if schema.CAUSE_DIM not in schema.KIND_DIMENSIONS[carrier] or open_dims(sel, (schema.CAUSE_DIM,), carrier):
        return None
    grouped = query.group(sel.facts, dim, metric, sel.calls)
    top, rest = largest(grouped), next((r for r in grouped.rows if r.kind == query.RESIDUAL), None)
    return rest if top is not None and rest is not None and rest.mass > top.mass else None


def path(facts: List[Fact], levers: List[str], metric: str,
          names: Names = None, calls: Optional[int] = None) -> Tuple[Optional[query.Row], str]:
    """The first lever's largest row, and the walk from it: each next lever
    refines the row before, ``WITHIN`` the largest row within it; when a row of
    that lever elsewhere is strictly larger, ``; top <lever>`` names it,
    never silent. A row with none of the lever within it (a top tool with
    no command: Agent, MCP tools) still has the largest elsewhere named,
    then ends the walk. The shares are the tables'."""
    if not levers:
        return None, ""
    top = largest(query.group(facts, levers[0], metric, calls))
    if top is None:
        return None, ""
    lead, text = query.select(facts, [(levers[0], top.value)]), ""
    for dim in levers[1:]:
        within = largest(query.group(lead, dim, metric, calls))
        if within is not None:
            text += WITHIN + "%s %s" % (tables.value(dim, within.value, names), num(within.mass))
        overall = largest(query.group(facts, dim, metric, calls))
        if overall is not None and overall.mass > (within.mass if within else 0):
            text += "; top %s %s %s" % (dim, tables.value(dim, overall.value, names), num(overall.mass))
        if within is None:
            break
        lead = query.select(lead, [(dim, within.value)])
    return top, text
