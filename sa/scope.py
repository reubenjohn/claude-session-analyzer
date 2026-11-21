"""The scope, first (UX_PRINCIPLES 3: every figure names its population):
what was read, what the read set aside, and what the time filter and the
pins kept in view."""
from typing import Dict, Iterable, List, Optional

from . import headline, paths, query, schema, style, tables, windows
from .corpus import Corpus
from .query import Selection
from .schema import Fact
from .tables import count, num

KEPT = "in view"  # the population line: the windows the time filter and pins kept
SUMMARY = "each summary's call"  # a compaction's own call: the transcripts record its summary, not the call


# Why a fork in view inherited nothing (``query.orphan_forks``), and what follows; singular, plural.
ORPHANED = (("parent is missing", "parents are missing"),
            ("branch call is not found in its parent", "branch calls are not found in their parents"))
ORPHAN = ("its copy counts as its own", "their copies count as their own")


def population(view, sel: Selection, loaded: Corpus, since_default: bool = False,
               forest: Iterable[Fact] = (), names: Optional[Dict[str, str]] = None) -> List[str]:
    """The scope, first: the read, one line (the files ``--since`` kept, its
    window and the root; then what it skipped or set aside, corpus-wide,
    and the files with no call, so no window; a long root on its own line,
    whole even past the line's budget (D-WHOLE-PATH), so it opens as
    printed; what was set aside after it where it fits, else on the next),
    and what the window pins kept: the windows and the
    facts of the view's carrier; under a drill, every pin, and the changes
    they keep in the windows that hold them, of the whole windows whose
    calls the average is over. Under them, when there are any, the
    compactions read (unpriced) and the forks in view that inherited
    nothing, a line per reason (``query.orphan_forks``)."""
    carrier, _window = schema.metric(view.metric).carrier, schema.WINDOW_DIM
    since = ("of any age" if loaded.since_days is None else "modified in the last %dd%s"
             % (loaded.since_days, " (default)" if since_default else ""))
    marks = windows.compactions(loaded)
    compacted = [style.tag(line, "", values=((0, len(line)),)) for line in [  # no term's first *: the in-view line's
        "      %s (%s not recorded): %s began a new window, %s ended their file"
        % (count(sum(marks.values()), "compaction"), SUMMARY, num(marks["started"]), num(marks["ended"]))] if marks]
    plural = schema.PLURAL[carrier]
    head = "read: %s %s under " % (count(len(loaded.files), "file"), since.replace("modified in the", "from the")
                                   if loaded.since_days is not None else since)
    callless = len({f.name for f in loaded.files} - {f.window.file for f in forest})  # read, but no window
    cut = [text for n, text in ((loaded.skipped_lines, count(loaded.skipped_lines, "line") + " skipped"),
                                (loaded.duplicate_records, count(loaded.duplicate_records, "duplicate") + " counted once"),
                                (callless, "%s with no call" % num(callless))) if n]
    root = paths.tilde(loaded.root)  # a value: a directory named like a term is not the term
    lead = head if len(head + root) <= tables.WIDTH else "  "  # a long root on its own line
    read = [head.rstrip()] * (lead != head) + [style.tag(lead + root, "", values=((len(lead), len(lead + root)),))]
    if cut:  # what the read skipped, said when there is any: after the root where it fits, else under it
        said = ", ".join(cut)
        read[-1:] = [style.retag(read[-1], read[-1] + "; " + said)] if len(read[-1] + "; " + said) <= tables.WIDTH \
            else [read[-1], "  " + said]
    orphaned = [" " * (len(KEPT) + 2) + "%s whose %s: %s" % (count(n, schema.FORK), why[n > 1], ORPHAN[n > 1])
                for n, why in zip(query.orphan_forks(sel.window_facts, forest), ORPHANED) if n]
    if sel.drill:  # every pin named, and what they keep: the changes, in the windows that hold them
        shown = query.window_count(sel.facts)
        kept = "%s in %s" % (count(sum(f.kind == carrier for f in sel.facts), plural[:-1], plural),
                             count(sel.n_windows, _window) if shown == sel.n_windows
                             else "%s of %s" % (num(shown), count(sel.n_windows, _window)))
    else:
        kept = "%s, %s" % (count(sel.n_windows, _window),
                           count(sum(f.kind == carrier for f in sel.window_facts), plural[:-1], plural))
    head = "%s%s:" % (KEPT, headline.pins(sel.where, names))
    spans = style.value_spans(head, [(d + "=", schema.residual_label(d) if v is None else tables.value(d, v, names))
                                     for d, v in sel.where])  # a value, never a term: no * inside it
    lines = [style.tag(head + " " + kept, "", values=spans)] if len(head) + 1 + len(kept) <= tables.WIDTH else [
        style.tag(head, "", values=spans), " " * (len(KEPT) + 2) + kept]  # long pins: what they keep under
    return read + compacted + lines + orphaned
