"""The scope, first (UX_PRINCIPLES 3: every figure names its population):
what was read, what the read set aside, and what the time filter and the
pins kept in view."""
from typing import Dict, Iterable, List, Optional, Tuple

from . import headline, paths, query, schema, style, tables, windows
from .glossary import MARKER
from .corpus import Corpus
from .query import Selection
from .schema import Fact
from .tables import count, num

KEPT = "in view"  # the population line: the windows the time filter and pins kept
SUMMARY = ("the call that wrote each summary is not recorded, so no figure counts it; a new window begins"
           " at the next call, if any")  # the transcripts record a compaction's summary, not its call
DUPLICATES = ("a record read again (by uuid; a call across files, by message id), as a resumed or branched"
              " session repeats its parent's: counted once")


# Why a fork in view inherited nothing (``query.orphan_forks``), and what follows; singular, plural.
ORPHANED = (("parent is missing", "parents are missing"),
            ("branch call is not found in its parent", "branch calls are not found in their parents"))
ORPHAN = ("its copy counts as its own", "their copies count as their own")


CHANGED = "changed"  # the read line's word for the files --since kept by modification time
CALLLESS = "%s with no call"  # files read that hold no call (help: a call is one request), so no window
COMPACTED = "%s: %s began a window, %s at a file's end"  # the compactions read, by where they fell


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
    compactions read (unpriced: ``explained`` says so under ``-v``) and
    the forks in view that inherited nothing, a note per reason
    (``query.orphan_forks``); each note after the line above where it fits
    (``_after``), else on its own."""
    carrier, _window = schema.metric(view.metric).carrier, schema.WINDOW_DIM
    since = ("of any age" if loaded.since_days is None else "modified in the last %dd%s"
             % (loaded.since_days, " (default)" if since_default else ""))
    marks = windows.compactions(loaded, forest)
    compacted = [COMPACTED % (
        count(sum(marks.values()), "compaction"), num(marks["started"]), num(marks["ended"]))] if marks else []
    plural = schema.PLURAL[carrier]
    head = "read: %s %s under " % (count(len(loaded.files), "file"), since.replace("modified", CHANGED)
                                   if loaded.since_days is not None else since)
    callless = len({f.name for f in loaded.files} - {f.window.file for f in forest})  # read, but no window
    cut = [text for n, text in ((loaded.skipped_lines, count(loaded.skipped_lines, "line") + " skipped"),
                                (loaded.duplicate_records, count(loaded.duplicate_records, "duplicate") + " counted once"),
                                (callless, CALLLESS % num(callless))) if n]
    root = paths.tilde(loaded.root)  # a value: a directory named like a term is not the term
    lead = head if len(head + root) <= tables.WIDTH else "  "  # a long root on its own line
    read = [head.rstrip()] * (lead != head) + [style.tag(lead + root, "", values=((len(lead), len(lead + root)),))]
    if cut:  # what the read skipped, said when there is any: after the root where it fits, else under it
        said = ", ".join(cut)
        read[-1:] = [style.retag(read[-1], read[-1] + "; " + said)] if len(read[-1] + "; " + said) <= tables.WIDTH \
            else [read[-1]] + ["  " + part for part in style.clauses(said, tables.WIDTH - 2, "  ")]
    orphaned = ["%s whose %s: %s" % (count(n, schema.FORK), why[n > 1], ORPHAN[n > 1])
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
    for note in compacted:  # no term's first * in it: the in-view line's
        read[-1:] = _after(read[-1], note, "  ")
    for note in orphaned:
        lines[-1:] = _after(lines[-1], note, " " * (len(KEPT) + 2))
    return read + lines


def _after(line: str, note: str, indent: str) -> List[str]:
    """``note`` after ``line`` where it fits, room kept for two terms'
    markers, else on a line of its own under it, at ``indent``; a value
    either way: no term is marked inside it."""
    text = line + "; " + note
    if len(text) + 2 * len(MARKER) <= tables.WIDTH:
        return [style.retag(line, text, tuple(getattr(line, "values", ())) + ((len(line) + 2, len(text)),))]
    return [line, style.tag(indent + note, "", values=((len(indent), len(indent + note)),))]


def explained(loaded: Corpus, forest: Iterable[Fact]) -> List[Tuple[str, str, str]]:
    """Under ``-v``, what the read line's notes mean, where it prints them."""
    return [(what, "", how) for n, what, how in (
        (loaded.duplicate_records, "duplicates", DUPLICATES), (windows.compactions(loaded, forest), "compactions", SUMMARY))
        if n]
