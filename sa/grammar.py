"""The command line's one grammar, ``glossary.HELP``'s usage line (UX_PRINCIPLES 1:
whatever the output names is valid input, verbatim). ``DIM=VALUE`` is a
pin, printed as a filter: repeatable, every one holds. ``by DIM`` prints
that one table whole; ``by DIM,DIM`` those tables one after another, in
the order given (``Args.by`` keeps the list, comma-joined; a repeated
``by`` adds to it, a table once); ``by change`` (context) and ``by call``
(spend) list the facts, on their own, never in a list. ``by`` is
the only keyword: any other bare word is refused with the nearest valid
input. No arguments, or ``-h``, prints ``glossary.HELP`` and exits 0.

``parse`` reads the words, before any file is (``refusal.resolve`` reads a
pin's value against the facts after loading); ``Invocation`` prints any
command back, pins as the tables print them, so a suggested next step
pastes and runs. A refusal is a ``UsageError``: at most two
lines, the nearest valid input and where the choices live.
"""
import difflib
import shlex
from typing import Dict, List, NamedTuple, Optional, Sequence, Tuple

from . import glossary, schema

PROG = glossary.PROG
VIEWS = ("spend", "context")  # cost first, then cost aside
BY = "by"
FACTS = {"context": "change", "spend": "call"}  # ``by`` this lists the facts
DEFAULT_SINCE = 7
ALL = "all"
WIDTH = 100  # every line's budget, an error's too
# Flags this grammar retired, and what replaced each: a mistake teaches.
RETIRED = {"--where": "write DIM=VALUE alone, no flag: tool=Bash",
           "--by": "write by DIM (by tool), or by change / by call for the facts",
           "--limit": "by DIM prints every row of its table",
           "explain": "add -v to any command: it explains that screen",
           "--verbose": "-v is the one verbose flag"}

class UsageError(Exception):
    """A refusal: its message, then at most one line of where to go."""

    def __init__(self, message: str, hint: str = ""):
        super().__init__(message)
        self.hint = hint


class Args(NamedTuple):
    view: Optional[str]          # None: print HELP
    by: Optional[str] = None     # a dimension, or ``FACTS[view]``
    pins: Tuple[Tuple[str, str], ...] = ()  # as typed
    verbose: bool = False
    since: Optional[float] = DEFAULT_SINCE  # whole days; None: every file
    since_text: Optional[str] = None  # as printed back (``_days``); None when the default
    root: Optional[str] = None
    color: str = "auto"
    bare: Tuple[str, ...] = ()   # neither ``by`` nor a pin: refused once the data is read
    after: Tuple[Tuple[int, str], ...] = ()  # a bare word right after pin ``i``: its value's rest, unquoted?


def match(text: str, forms: Sequence[str]) -> Optional[str]:
    """The one leniency rule, for every value typed (a filter's, a flag's):
    the printed form, with or without a trailing ``*`` (a term's footnote
    marker, pasted with it), or the ONE printed form equal to it case
    aside; None for anything else (a prefix, a case two forms share), which
    the caller refuses naming the nearest."""
    text = text.rstrip(glossary.MARKER) or text
    if text in forms:
        return text
    folded = [f for f in forms if f.casefold() == text.casefold()]
    return folded[0] if len(folded) == 1 else None


def _days(text: str) -> Tuple[Optional[int], str]:
    """``--since``'s whole days, and its value as printed back (``match``:
    ``7D`` is ``7d``, ``ALL`` is ``all``)."""
    if match(text, [ALL]) == ALL:
        return None, ALL
    days = text.lower()  # an Nd's one printed form: case aside, as ``match`` reads it
    if not (days.endswith("d") and days[:-1].isdigit()):
        raise UsageError("--since takes whole days like 7d, or %s, not %r" % (ALL, text),
                         "e.g. %s context --since 30d" % PROG)
    if not int(days[:-1]):
        raise UsageError("--since 0d reads no file; nearest: --since 1d", "e.g. %s context --since 1d" % PROG)
    return int(days[:-1]), "%dd" % int(days[:-1])


def _dimension(dim: str, view: str, typed: Sequence[str] = ()) -> str:
    """A dimension the view's facts carry, else the nearest that is: the
    other view, ``typed`` run there, when its facts carry it."""
    carried = schema.KIND_DIMENSIONS[carrier(view)]
    if dim in carried:
        return dim
    if dim in schema.DIMENSIONS:
        other = next(v for v in VIEWS if v != view)
        mine = "its dimensions: " + ", ".join(carried)
        raise UsageError("%s's %s carry no %s" % (view, schema.PLURAL[carrier(view)], dim), "%s's %s do: %s; %s" % (
            other, schema.PLURAL[carrier(other)], run(other, *typed), mine) if typed else mine)
    near = difflib.get_close_matches(dim, carried, 1, 0.6)
    raise UsageError("unknown dimension %r%s" % (dim, "; did you mean %s?" % near[0] if near else ""),
                     "dimensions: " + ", ".join(carried))


def _start(view: str, rest: Sequence[str]) -> str:
    """The command, the view put right, the words that parse kept: it
    runs as printed; the view alone when that overflows."""
    kept: List[str] = []
    words = list(rest)
    while words:
        group = [words.pop(0)]
        if group[0] in GLOBAL and words:
            group.append(words.pop(0))
        try:
            kept += group if not parse([view] + kept + group).bare else []
        except UsageError:
            pass
    whole = run(view, *kept)
    return whole if len(whole) <= WIDTH - len("start here: ") else run(view)


def carrier(view: str) -> str:
    return schema.INCREMENT if view == "context" else schema.CALL


def parse(argv: Sequence[str]) -> Args:
    words = list(argv)
    if not words or any(w in ("-h", "--help") for w in words):
        return Args(None)
    lead = _global_flags(words)
    if lead == len(words):  # global flags alone: the front door, once they read right
        parse(["context"] + words)
        return Args(None)
    words.insert(0, words.pop(lead))
    view = words.pop(0)
    if view not in VIEWS:
        if view in RETIRED:
            raise UsageError("%s is retired: %s" % (view, RETIRED[view]),
                             "e.g. %s context -v" % PROG if view == "explain" else "see %s -h" % PROG)
        split = view.split()
        if len(split) > 1 and split[0] in VIEWS:  # quoted whole: the shell passed one word
            raise UsageError("unknown command %r: its words quoted as one" % view,
                             "unquoted, as separate words: " + run(*(split + words)))
        near = difflib.get_close_matches(view, VIEWS, 1, 0.6)
        raise UsageError("unknown command %r: %s" % (view, "did you mean %s?" % near[0] if near else
                                                       "the commands are spend and context"),
                         "start here: " + _start(near[0] if near else "context", words))
    found: Dict[str, object] = {"view": view}
    last: Optional[Tuple[str, str]] = None
    just_listed = False  # the word before was ``by``'s list: a dimension after it was meant for it
    pins, bare, given, after = [], [], [], []
    while words:
        word = words.pop(0)
        follows = len(pins) - 1 if pins and pins[-1] is last else None
        last, listing, just_listed = None, just_listed, False
        flag, eq, inline = word.partition("=")
        if word == "-v":
            found["verbose"] = True
        elif flag in ("--since", "--root", "--color") and word.startswith("--"):
            if not eq and not words:
                raise UsageError("%s needs a value" % flag, "e.g. %s context %s" % (PROG, EXAMPLES[flag]))
            text = inline if eq else words.pop(0)
            if flag in given:
                raise UsageError("%s is given twice; keep one" % flag, "e.g. %s" % run(view, flag, text))
            given.append(flag)
            if flag == "--since":
                found["since"], found["since_text"] = _days(text)
            elif flag == "--root":
                found["root"] = text
            elif match(text, COLORS) is None:
                raise UsageError("--color takes %s, not %r" % (" or ".join([", ".join(COLORS[:-1]), COLORS[-1]]), text),
                                 "e.g. %s" % run(view, "--color", "never"))
            else:
                found["color"] = match(text, COLORS)
        elif flag in RETIRED and word.startswith("-"):
            raise UsageError("%s is retired: %s" % (flag, RETIRED[flag]), "see %s -h" % PROG)
        elif word.startswith("-"):
            flags = ["-v"] + list(RETIRED) + list(GLOBAL)
            near = [f for f in flags if f.casefold() == flag.casefold()] or difflib.get_close_matches(flag, flags, 1, 0.6)
            if near and near[0] in RETIRED:  # the retired flag it was meant as teaches the fix
                raise UsageError("unknown flag %s; %s, its nearest, is retired" % (word, near[0]), RETIRED[near[0]])
            raise UsageError("unknown flag %s%s" % (word, "; did you mean %s?" % near[0] if near else ""),
                             "flags: -v, --since, --root, --color; see %s -h" % PROG)
        elif word == BY:
            if not words or not words[0].strip(","):
                raise UsageError("by needs a table: by DIM, or by %s" % FACTS[view],
                                 "dimensions: " + ", ".join(schema.KIND_DIMENSIONS[carrier(view)]))
            if words[0].startswith("-"):  # ``by -v tool``: a flag where its DIM goes
                meant = words[1:2] if words[1:2] and words[1] in schema.DIMENSIONS else []
                raise UsageError("by takes a DIM, not the flag %s" % words[0], "e.g. " + run(
                    view, BY, *meant, words[0]) if meant else "dimensions: " + ", ".join(
                        schema.KIND_DIMENSIONS[carrier(view)]))
            listed = [w for w in str(found.get("by", "")).split(",") + words.pop(0).split(",") if w]
            just_listed = True
            for what in listed:
                if "=" in what:  # ``by tool=Bash``: a filter where a DIM goes
                    raise UsageError("by takes a DIM; %s is a filter" % what, "e.g. " + run(view, what))
                if what in FACTS.values() or what in ("fact", "facts", "changes", "calls"):
                    if what != FACTS[view]:
                        raise UsageError("%s lists its %s: by %s" % (view, schema.PLURAL[carrier(view)],
                                                                     FACTS[view]), "e.g. " + run(view, BY, FACTS[view]))
                    if len(listed) > 1:
                        raise UsageError("by %s lists the %s on its own, never with a table" % (
                            what, schema.PLURAL[carrier(view)]), "e.g. " + run(view, BY, what))
            dims = [w if w == FACTS[view] else _dimension(w, view, (BY, w)) for w in listed]
            found["by"] = ",".join(d for i, d in enumerate(dims) if d not in dims[:i])  # a table once
        elif eq and not flag:  # ``=Bash``: the row it names, once the data is read
            bare.append(inline)
        elif eq:
            last = (_dimension(flag, view, (word,)), inline)
            pins.append(last)
        elif word in schema.DIMENSIONS and listing:  # ``by peak, project``: one list, one word
            meant = "%s,%s" % (found["by"], word)
            raise UsageError("a by list is one word: by %s" % meant, "e.g. " + run(view, BY, meant))
        elif word in VIEWS:
            raise UsageError("%s is a command too: one command at a time" % word, "e.g. " + run(word))
        elif word in schema.DIMENSIONS:
            raise UsageError("%r is a dimension: by %s prints its table; %s=VALUE filters to a row" % (
                word, word, word), "e.g. %s %s by %s" % (PROG, view, word))
        elif word in FACTS.values() or word in ("fact", "facts"):
            raise UsageError("%r alone is no command: by %s lists them" % (word, FACTS[view]))
        else:
            bare.append(word)
            after += [(follows, word)] if follows is not None else []
    return Args(bare=tuple(bare), pins=tuple(pins), after=tuple(after), **found)


GLOBAL = ("--since", "--root", "--color")  # the flags that take a value
EXAMPLES = {"--since": "--since 30d", "--root": "--root ~/.claude/projects", "--color": "--color never"}
COLORS = ("auto", "always", "never")


def _global_flags(words: Sequence[str]) -> int:
    """How many leading words are flags and their values, the command after them."""
    i = 0
    while i < len(words):
        flag, eq, _ = words[i].partition("=")
        if words[i] == "-v":
            i += 1
        elif flag in GLOBAL:
            i += 1 if eq else 2
        else:
            break
    return min(i, len(words))


def quote(word: str) -> str:
    """A word as a shell reads it back: quoted only when it must be."""
    return shlex.quote(word)


def run(*words: str) -> str:
    """``python3 -m sa`` and the words, each quoted as the shell needs."""
    return " ".join([PROG] + [quote(w) for w in words])


# A pin that implies others: a command its tool, a window every window dimension; a
# printed command leaves the implied pins out, the facts it selects the same.
IMPLIES = {schema.COMMAND_DIM: (schema.TOOL_DIM,),
           schema.WINDOW_DIM: tuple(d for d in schema.WINDOW_DIMENSIONS if d != schema.WINDOW_DIM)}


class Invocation(NamedTuple):
    """What was asked, printed back: any command derived from it pastes
    and runs, the pins as the tables print them, a non-default ``--since``
    and ``--root`` kept so the population stays the same."""
    view: str
    pins: Tuple[Tuple[str, str], ...] = ()  # (dim, value as printed)
    since_text: Optional[str] = None
    root: Optional[str] = None  # printed with ``~``; None at the default root

    def command(self, by: Optional[str] = None, add: Sequence[Tuple[str, str]] = (),
                verbose: bool = False) -> str:
        words = [self.view] + ([BY, by] if by else [])
        pins = list(dict.fromkeys(list(self.pins) + list(add)))  # a filter in view is never repeated
        implied = {d for p in pins if p[1] != schema.residual_label(p[0]) for d in IMPLIES.get(p[0], ())}
        words += ["%s=%s" % p for p in pins if p[0] not in implied]
        flags = (["--since", self.since_text] if self.since_text else [])
        root = ""
        if self.root:
            root = " --root " + (("~/" + quote(self.root[2:])) if self.root.startswith("~/") else quote(self.root))
        return run(*(words + flags)) + root + (" -v" if verbose else "")
