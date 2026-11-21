"""``sa context`` and ``sa spend``: read the words (``grammar``), read
each pin against the facts (``refusal.resolve``: any form a screen prints
of a value, by ``grammar.match``; a word no row prints is refused with the
nearest that does), select the facts, print the view, exit 1 if the
reconciliation did not hold.

Every figure prints with the population it was counted over, every table
shows its base, its catch-all and its signed rows, and the ``context``
view ends with the reconciliation of the increments against the windows'
final occupancy. It is a regression guard: ``walk`` books every interval's
whole delta, so it holds by construction, and a MISMATCH is a bug in this
tool, exit status 1.

Filters: ``--root`` must be a directory of project directories (a typo is
a refusal, never a zero headline: ``refusal.misplaced``); ``--since``
selects FILES by modification time before reading, 7 days unless given
(``all`` reads every file), so dedup runs over the selected files only,
and a day count that keeps no file is a legitimate empty read; a pin
selects facts after dedup, and pins no fact carries together are refused. A pin on a
window dimension (project, session, subagent, window, started_by, peak)
keeps whole windows; any other dimension narrows within them, and the
reconciliation and the average call then apply to the whole-window
population they are printed for. A refusal (``grammar.UsageError``, or
what ``query`` refuses) is exit status 2: at most two lines on stderr,
worded by ``refusal``.

``--color`` (``style.enabled``): auto, the default, colours only when
stdout is a TTY or ``FORCE_COLOR`` is set, never while ``NO_COLOR`` is; a
progress line goes to stderr only when it is a TTY. No arguments, or
``-h``, print ``glossary.HELP`` and exit 0.
"""
import os
import re
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from . import corpus, glossary, grammar, paths, query, refusal, render, schema, style, tables, walk
from .grammar import UsageError
from .render import View
from .schema import Fact

PROG = glossary.PROG

VIEWS = {"context": View(metric=schema.CONTEXT_HELD,
                         tables=(schema.CAUSE_DIM, schema.TOOL_DIM, schema.COMMAND_DIM),
                         levers=(schema.TOOL_DIM, schema.COMMAND_DIM),
                         reconciles=True, starts=schema.STARTED_BY_DIM,
                         also=(schema.SUBAGENT_DIM, schema.PEAK_DIM, schema.SESSION_DIM, schema.PROJECT_DIM)),
         "spend": View(metric=schema.SPEND, tables=(schema.SUBAGENT_DIM,), levers=(schema.SUBAGENT_DIM,),
                       reconciles=False,
                       also=(schema.PROJECT_DIM, schema.SESSION_DIM))}


def _colour(choice: str = style.AUTO) -> bool:
    return style.enabled(choice, sys.stdout.isatty())


def tools(view: View, sel: query.Selection) -> List[str]:
    """The selection's tools by mass, largest first: the order their hues
    are dealt in (``style.Painter``); none for a view whose carrier has no
    tool."""
    if schema.TOOL_DIM not in schema.KIND_DIMENSIONS[schema.metric(view.metric).carrier]:
        return []
    return [r.value for r in query.group(sel.facts, schema.TOOL_DIM, view.metric, sel.calls).rows
            if r.kind == query.REGULAR]


def subagent_names(loaded_types: Dict[str, str], facts: Iterable[Fact]) -> Dict[str, str]:
    """Each subagent id whose file's type ``loaded_types`` records (by file
    name, ``corpus.agent_type``), as ``<type> <first 8 of its id>``, unless
    that label would name two ids: those keep their whole id. Display and
    pins only: the id stays the dimension's value."""
    named = {f.dims[schema.SUBAGENT_DIM]: loaded_types[f.locator.file] for f in facts
             if schema.SUBAGENT_DIM in f.dims and f.locator.file in loaded_types}
    named = {i: "%s %s" % (kind, i[:8]) for i, kind in named.items()}
    seen: Dict[str, int] = {}
    for label in named.values():
        seen[label] = seen.get(label, 0) + 1
    return {i: label for i, label in named.items() if seen[label] == 1}


UUID = re.compile(r"^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$")


def session_names(facts: Iterable[Fact]) -> Dict[str, str]:
    """Each uuid session id as its first 8 hex, like a subagent's and a
    window's (UX_PRINCIPLES 1: one identity style), unless those 8 name
    two sessions: those keep their whole id. ``refusal.resolve`` reads
    either back (``grammar.match``), never a prefix."""
    ids = {f.dims[schema.SESSION_DIM] for f in facts if schema.SESSION_DIM in f.dims}
    short = [i[:8] for i in ids if UUID.match(i)]
    return {i: i[:8] for i in ids if UUID.match(i) and short.count(i[:8]) == 1}


def _erase(progress: bool) -> None:
    if progress:
        print("\033[K", end="", file=sys.stderr, flush=True)


def main(argv: Optional[List[str]] = None) -> int:
    try:
        args = grammar.parse(sys.argv[1:] if argv is None else argv)
    except UsageError as error:
        return refusal.refuse(None, error)
    if args.view is None:
        return emit([glossary.HELP], str, 0)
    root = Path(args.root) if args.root else corpus.default_root()
    if not root.is_dir():  # the default root, the nearest, where it is one
        near = "without --root: " + grammar.run(args.view) if corpus.default_root().is_dir() else "by default ~/.claude/projects"
        return refusal.refuse(args.view, UsageError("--root names no directory; " + near, "no such directory: %s" % (
            args.root or paths.tilde(root))))
    misread = refusal.misplaced(args, root)
    if misread:
        return refusal.refuse(args.view, misread)
    view = VIEWS[args.view]
    progress = sys.stderr.isatty()  # a note until the screen or refusal prints, erased first
    if progress:
        n = sum(1 for _ in corpus.find_files(root, args.since))
        print("reading %d files under %s ..." % (n, paths.tilde(root)), end="\r", file=sys.stderr, flush=True)
    loaded = corpus.load(root, args.since)
    try:
        forest = walk.forest(loaded)
        names = dict(subagent_names(loaded.agent_types, forest), **session_names(forest))
        where, printed = [], []
        root_text = None if args.root is None or root == corpus.default_root() else paths.tilde(root)
        inv = grammar.Invocation(args.view, (), args.since_text, root_text)
        for i, word in args.after:  # ``subagent=general-purpose a2292c3e``: one value, unquoted
            dim, text = args.pins[i]
            try:
                whole = refusal.resolve(dim, text + " " + word, args.view, query.values(forest, dim, view.metric), names)[1]
            except UsageError:
                continue
            raise UsageError("quote a value with a space: %s" % grammar.quote("%s=%s" % (dim, whole)),
                             "e.g. " + inv._replace(pins=((dim, whole),)).command())
        for dim, text in args.pins:
            present = query.values(forest, dim, view.metric)
            value, shown = refusal.resolve(dim, text, args.view, present, names, args.since_text == grammar.ALL)
            if (dim, value) in where:  # the same pin twice is one pin, echoed once
                continue
            where.append((dim, value))
            printed.append((dim, shown))
        inv = inv._replace(pins=tuple(printed))
        if args.bare:
            dims = schema.KIND_DIMENSIONS[grammar.carrier(args.view)]
            raise refusal.bare(args.bare[0], args.view, view.levers[0], {
                d: [tables.value(d, v, names) for v in query.values(forest, d, view.metric)] for d in dims})
        sel = query.selection(forest, where, view.metric, view.reconciles)
        lines = render.report(view, sel, loaded, args.by, inv, args.verbose, forest=forest, names=names)
    except query.NoMatch as error:
        _erase(progress)
        return refusal.refuse(args.view, refusal.combined(error, where, printed, inv, names))
    except (UsageError, schema.SchemaError) as error:
        _erase(progress)
        return refusal.refuse(args.view, error)
    _erase(progress)
    paint = style.Painter(tools(view, sel), style.depth()).paint if _colour(args.color) else str
    return emit(lines, paint, 0 if not view.reconciles or sel.reconciliation.holds else 1)


def emit(lines: List[str], paint, code: int) -> int:
    """Print a screen and flush it here, so a pager or ``head`` that closed
    early ends it quietly, as a shell tool does: no traceback, at exit
    either (stdout then points at the null device)."""
    try:
        print("\n".join(paint(line) for line in lines))
        sys.stdout.flush()
    except BrokenPipeError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
    return code
