"""Every refusal (exit 2, ``cli``): two lines on stderr, the nearest
valid input and where the choices live (UX_PRINCIPLES 1), nothing the user
typed cut. A pin's value is read here against the values the facts carry,
by the one leniency rule (``grammar.match``); ``combined`` words a pin that
holds alone but not with the filters typed before it (``query.NoMatch``)."""
import difflib
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from . import corpus, glossary, grammar, paths, schema, tables
from .grammar import UsageError, WIDTH

PROG = glossary.PROG


def refuse(view: Optional[str], error: Exception) -> int:
    """A refusal, exit 2: its line and its hint, home as ``~``, each within
    the line budget (``fit``)."""
    head = "%s%s: error: " % (PROG, " " + view if view else "")
    hint = paths.home_text(getattr(error, "hint", "") or "")
    print("\n".join(fit(paths.home_text(head + str(error)), hint)), file=sys.stderr)
    return 2


ROOT = re.compile(r" --root ('[^']*'|\S+)")
EVERY = re.compile(r"^every [\w ]+: ")
MORE = re.compile(r"^\+[\d,]+ more$")
WORD = re.compile(r"(?:'[^']*'|\S)+")


def fit(line: str, hint: str) -> List[str]:
    """An error's two lines within the budget, nothing the user typed cut
    (UX_PRINCIPLES 1: what it names pastes): the error's clauses (split at
    ``; ``) fill its line, those that overflow lead the hint's; a hint
    clause that overflows drops the ``--root`` it repeats (the user typed
    it), then names its listing ``all``, else it and those after it go;
    nothing follows a command on its line, so the line's end pastes. A
    clause wider than its line wraps between words, a word (or a quoted
    one) never broken:
    one wider than a line (a long path or value typed) prints whole
    (D-WHOLE-PATH)."""
    first, *rest = line.split("; ")
    lines = ["", ""]
    for word in WORD.findall(first):  # a quoted word is one: a value with a space stays on one line
        at = 1 if lines[1] or lines[0] and len(lines[0]) + 1 + len(word) > WIDTH else 0
        lines[at] += (" " if lines[at] else "") + word
    clauses = [(c, False) for c in rest] + [(c, True) for c in (hint.split("; ") if hint else [])]
    for clause, hinted in clauses:
        shorter = [clause, ROOT.sub("", clause)]
        shorter.append(EVERY.sub("all: ", shorter[-1], 1))
        at = next((i for i in ([1] if hinted or lines[1] else [0, 1]) if not lines[i] or PROG not in lines[i].split(": error: ", 1)[-1] and any(
            len(lines[i] + "; " + text) <= WIDTH for text in shorter)), None)
        if at is None:  # it and the clauses after it go
            break
        lead = lines[at] + "; " if lines[at] else ""
        lines[at] = lead + next((t for t in shorter if len(lead + t) <= WIDTH), shorter[-1])
    return [text for text in lines if text]


def bare(word: str, view: str, lever: str, values: Dict[str, List[str]]) -> UsageError:
    """A bare word: what replaced it if retired, the pin it would be if a
    row prints it (case aside), else the grammar."""
    if word in grammar.RETIRED:
        return UsageError("%s is retired: %s" % (word, grammar.RETIRED[word]), "e.g. " + grammar.run(view, "-v"))
    if MORE.match(word):  # a fold's label: the command beside it lists its rows
        return UsageError("%r is a table's folded rows: by DIM lists them" % word,
                          "e.g. " + grammar.run(view, grammar.BY, lever))
    for dim, present in values.items():
        hit = [v for v in present if v.lower() == word.lower()]
        if hit:
            return UsageError("%r is a %s row; a filter is DIM=VALUE" % (word, dim), "e.g. " + grammar.run(
                view, "%s=%s" % (dim, hit[0])))
    return UsageError("%r is neither a filter (DIM=VALUE) nor by DIM" % word,
                      "dimensions: " + ", ".join(schema.KIND_DIMENSIONS[grammar.carrier(view)]))


def resolve(dim: str, text: str, view: str, present: List[str],
            names: Optional[Dict[str, str]] = None, widest: bool = False) -> Tuple[Optional[str], str]:
    """A pin's value as the facts carry it (None: the catch-all row, the
    facts that lack ``dim``) and as the tables print it. ``present`` is
    every value of ``dim`` the view's facts carry. Read by ``grammar.match``
    against every form a screen prints of it: its table label, its whole
    value (a full id), the catch-all's label; anything else is refused
    with the nearest and the table of every value present (a declared one
    no fact carries is no choice), an undeclared word of a closed
    vocabulary as unknown."""
    forms: Dict[str, Optional[str]] = {}
    for v in present:
        forms.setdefault(tables.value(dim, v, names), v)
        forms.setdefault(v, v)
    if dim in schema.RESIDUAL_NOTES:
        forms[schema.residual_label(dim)] = None
    hit = grammar.match(text, list(forms))
    if hit is not None:
        value = forms[hit]
        return value, schema.residual_label(dim) if value is None else tables.value(dim, value, names)
    every = grammar.run(view, grammar.BY, dim)
    if dim in schema.VOCABULARY and grammar.match(text, schema.VOCABULARY[dim]) is None:
        raise UsageError(schema.unknown_value(dim, text), "every %s: %s" % (dim, every))
    raise no_match(view, dim, text, [tables.value(dim, v, names) for v in present], every, widest=widest)


def no_match(view: str, dim: str, text: str, printed: Sequence[str], every: str, given: bool = False,
             widest: bool = False) -> UsageError:
    """The refusal of a pin no fact carries (``given`` the pins before it):
    the nearest value as a pin, and the command listing every one; a
    declared value no fact in view carries is said absent, never another
    value's near miss (``--since all`` widens, unless ``widest``); a
    subagent type alone, that a value is its type and id."""
    carrier = schema.PLURAL[grammar.carrier(view)][:-1]
    pin = grammar.quote("%s=%s" % (dim, text))
    types = {p.rsplit(" ", 1)[0] for p in printed if " " in p} if dim == schema.SUBAGENT_DIM else set()
    if grammar.match(text, sorted(types)) is not None:
        return UsageError("%s is a type; a subagent adds its id, as by subagent prints it" % pin,
                          "every %s: %s" % (dim, every))
    if dim in schema.VOCABULARY and grammar.match(text, schema.VOCABULARY[dim]) is not None:  # declared: no near miss
        return UsageError("no %s %s %s%s" % (carrier, "has" if given else "in view has", pin, (
            " with the filters before it" if given else "" if widest else "; --since all reads every file")),
            "every %s: %s" % (dim, every))
    lacking = text.lower() in ("", "none", "no", "-") and dim in schema.RESIDUAL_NOTES  # the catch-all
    near = [schema.residual_label(dim)] if lacking else difflib.get_close_matches(text, list(printed), 1, 0.5) or [
        p for p in printed if p.lower() == text.lower()][:1] or list(printed)[:1]
    return UsageError("no %s has %s%s%s" % (
        carrier, pin,
        " with the filters before it" if given else "",
        "; nearest: %s" % grammar.quote("%s=%s" % (dim, near[0])) if near else "; none present"),
        "every %s: %s" % (dim, every))


def misplaced(args: grammar.Args, root: Path) -> Optional[UsageError]:
    """A ``--root`` that is no transcripts' directory, refused (a typo, or
    a project's own directory, would name sessions as projects): one with
    no ``.jsonl`` under it, or one holding them directly, with the nearest
    that is one: its ``projects`` directory, or its parent and a filter to
    it as a project."""
    want = "--root takes the directory of project directories"
    if next(root.rglob("*.jsonl"), None) is None:
        return UsageError("--root holds no transcript (.jsonl)", want + ", by default ~/.claude/projects")
    if next(root.glob("*.jsonl"), None) is None:
        return None
    up, pins = (root / "projects", ()) if (root / "projects").is_dir() else (
        root.parent, ((schema.PROJECT_DIM, paths.home(root.name)),))
    shown = None if up.resolve() == corpus.default_root().resolve() else paths.tilde(up)
    return UsageError("--root holds transcripts, not project directories", "e.g. " + grammar.Invocation(
        args.view, pins, args.since_text, shown).command())


def combined(error, where: List[Tuple[str, Optional[str]]], printed: List[Tuple[str, str]],
             inv: grammar.Invocation, names: Optional[Dict[str, str]] = None) -> UsageError:
    """A pin no fact carries with the filters typed before it: two values
    of one dimension (keep one); filters whose facts carry no value of its
    dimension (the table of the one before, under this pin alone, has the
    choices); else the nearest value present, given those before it."""
    at = where.index((error.dim, error.value))
    before, value = tuple(printed[:at]), printed[at][1]
    carrier = schema.PLURAL[grammar.carrier(inv.view)][:-1]
    twice = [v for d, v in before if d == error.dim] + [value]
    if len(twice) > 1:  # one dimension pinned twice: every pin holds, so no fact has both
        keep = tuple(p for p in before if p[0] != error.dim) + ((error.dim, value),)
        return UsageError("filters combine, and no %s has %s; keep one" % (carrier, " and ".join(
            grammar.quote("%s=%s" % (error.dim, v)) for v in twice)), "e.g. " + inv._replace(pins=keep).command())
    shown = [tables.value(error.dim, v, names) for v in error.present]
    if not shown and before:  # the filters before it carry no such value: the table that has its choices
        pin = (error.dim, value)
        return UsageError("no %s with %s has a %s" % (carrier, " ".join(
            grammar.quote("%s=%s" % p) for p in before), error.dim), "every %s with %s: %s" % (
                before[-1][0], grammar.quote("%s=%s" % pin), inv._replace(pins=(pin,)).command(by=before[-1][0])))
    every = inv._replace(pins=before).command(by=error.dim)
    return no_match(inv.view, error.dim, value, shown, every, given=bool(before), widest=inv.since_text == grammar.ALL)
