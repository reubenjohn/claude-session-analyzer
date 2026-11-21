"""The glossary: what the output says of its terms, in plain words: a
marked word's meaning and why its number might surprise, under ``-v``
(``notes``), with the ``*`` markers; a cause row's gloss. A test holds
that every field of every entry prints on some screen. It shrinking is
progress (UX_PRINCIPLES 2).

A term is its internal key (``schema``'s spelling); ``PRINTED`` names the
few the output spells otherwise, and ``key_of`` accepts either. ``marked``
terms, the irreducible concepts, print with ``MARKER``. A ``meaning`` is
one sentence, read first; ``surprise`` holds the edge cases, read after.
"""
from typing import Dict, NamedTuple

from . import __version__, schema

GROWTH = "growth after start"  # the headline's line for what the windows added after their first call: plain, no entry
AVERAGE = "average_context_per_call"  # the headline's level: what a call held, averaged
AVG_CALL = "avg_call"  # a window row's own average call size, beside its part of the average
# D-NO-VERDICT: where to start, in plain words; no measured rot threshold exists, so no number.
FULLEST = "Larger windows are where models are most likely to lose track, so start with the fullest band"
MARKER = "*"  # a footnote: the term is explained below
EXAMPLE_WINDOW = "window=1a2b3c4d"  # -v prints a window of the screen's own in its place (``notes.define``)
PROG = "python3 -m sa"  # the real invocation, wherever a runnable command prints

# The output's spelling of a key, where it differs: the column and the
# total say "context tokens", the counts "changes" and "calls", the call
# totals as spend's formula names them.
PRINTED = {schema.CONTEXT_DELTA: "context tokens", schema.CONTEXT_HELD: "part of avg", AVG_CALL: "avg call",
           schema.INCREMENT: schema.PLURAL[schema.INCREMENT],
           schema.CALL: schema.PLURAL[schema.CALL], "output_tokens": "output",
           "cache_write_1h_tokens": "1h cache writes", "cache_write_5m_tokens": "5m cache writes",
           "input_tokens": "uncached input", "cache_read_tokens": "cache reads"}


class Term(NamedTuple):
    meaning: str = ""   # a marked word's, under ``-v``
    surprise: str = ""
    marked: bool = False
    gloss: str = ""  # a cause's few words beside its row, where the line has room


GLOSSARY: Dict[str, Term] = {
    schema.WINDOW_DIM: Term(
        "one context window, from its start to its file's end or the next compaction",
        "it starts at a session start, a subagent, a compaction, or a copy of another window's context"
        " (a fork, or a session resumed or branched from it: the copy counts once, as inherited); filter"
        " to one with %s; a file with no call is no window" % EXAMPLE_WINDOW, True),
    schema.PEAK_DIM: Term("the band a window's largest call fell in (peak=200K+)",
                          FULLEST[0].lower() + FULLEST[1:]),
    schema.REPLAYED: Term("a session that opens by repeating another's records (resumed or branched)",
                          "the repeated records count once, in the file that holds them first;"
                          " the copy is one inherited change; without that file it reads as a"
                          " session start, its copy its own, unwarned: only the parent shows it", True),
    schema.INCREMENT: Term("one change of a window's context, at its start or between two calls",
                           "one step between two calls can be two changes (the previous reply, read"
                           " back, then whatever else entered), so changes outnumber calls", True),
    schema.SPEND: Term("a call's input tokens, each kind weighted by its price, as worked under the ✓",
                       "priced per call by cache tier (a read 0.1, a write 1.25 or 2), so a share of context is no share of spend; what filled it: %s context" % PROG,
                       True),
    AVERAGE: Term(
        "what a call held (its context size), averaged over the calls in view",
        "a call is one request to the model; every context figure is a part of it: each change's tokens × calls held, over"
        " those calls, so a table's rows add up to it; not what a call added: every call re-reads"
        " its whole window, so long windows hold most calls; never summed across populations", True),
    schema.STARTING_CONTEXT: Term(
        "what a window held at its first call: system prompt, tools, CLAUDE.md, prompt",
        "not split by content: the transcript records no size per part; the lever is how many windows"
        " start (subagent_start is usually most) and what each loads",
        True, gloss="held at a window's first call"),
    schema.INHERITED: Term(gloss="a fork's copy of its parent"),
    schema.REPLIES: Term(gloss="Claude's replies, read back"),
    schema.TOOL_RESULT: Term(gloss="tools' output; by tool adds ambiguous of one tool"),
    schema.USER_TEXT: Term(gloss="typed by you or a hook; a subagent's prompt"),
    schema.AMBIGUOUS: Term(
        "growth between two calls not traced to one source (e.g. two results at once, even of one command)",
        ", ".join("%s (%s)" % r for r in ((schema.SEVERAL, "more than one entered"),
                                          (schema.LESS_THAN_REPLY, "grew by less than the previous call's reply:"
                                                                     " a 500-token reply, then +300"),
                                          (schema.UNEXPLAINED, "none did")))
        + "; never spread over them; it still names a tool when every candidate came from one,"
        " so a tool's row can top tool_result; by change lists the candidates", True,
        gloss="not traced to one source (e.g. 2 results at once)"),
    schema.SHRINK: Term("a window that got smaller between two calls (often, not always, a compaction)",
                        "counted against the average, but left out of growth and the percentages so"
                        " they stay positive: the = 100% row can top the average by what shrank", True,
                        gloss="the window got smaller; = 100% + this = the average"),
}

_KEYS = {printed: key for key, printed in PRINTED.items()}
# An entry -v folds into another's, wherever that one's term prints: every window has a peak.
AFTER = {schema.WINDOW_DIM: schema.PEAK_DIM}


def key_of(term: str) -> str:
    """The internal key of a term as printed or as keyed, marker stripped."""
    term = term.rstrip(MARKER)
    term = _KEYS.get(term, term)
    return term if term in GLOSSARY else term.replace(" ", "_")  # ``starting context`` as printed


def printed(term: str) -> str:
    return PRINTED.get(term, term)


def marked(term: str) -> str:
    """The term as printed, with the marker when the glossary marks it."""
    entry = GLOSSARY.get(term)
    return printed(term) + MARKER if entry and entry.marked else printed(term)


# Beside a ``<tool>:other`` row (``heads.OTHER``): what made it no first word or file type.
OTHER_GLOSS = "a path, cd or rm alone, or an open quote"
COMMAND_FORM = " (a first word or file type, as Bash:cat, Read:py)"  # where command first prints
# The front door: no arguments, or -h (``grammar.parse``); 25 lines (UX_PRINCIPLES' budget).
HELP = """\
usage: %(p)s spend|context [by DIM,...] [DIM=VALUE ...] [-v] [--since Nd|all]   v%(v)s

Reads your Claude Code transcripts (default: ~/.claude/projects, files changed in the last 7 days;
change with --root, --since) and shows what to cut, per call (one request to the model):
  spend    to spend less: its input tokens weighted by price (tokens, not money; output not counted)
  context  so the model stays sharp, cost aside: how full an average call's context is,
           and what filled it

Start with the first command, then follow each screen's next one; a ✓ says what was verified.
  %(p)s context                             the answer and its tables
  %(p)s context by tool                     the answer, then one table with every row
  %(p)s context by peak,project             several tables, one after another
  %(p)s context tool=Bash command=Bash:cat  filters (DIM=VALUE) as printed; all must match
  %(p)s context tool=Bash by change         each change to the context, at file:line
  %(p)s spend by subagent                   what each subagent cost

Add -v to any command: how its figures are computed and checked, and what its terms mean.

DIM: %(w)s;
     context only: %(i)s
by change (context), by call (spend): not a table but each change or call, with its file:line

--since Nd|all             files changed in the last N days (default 7d), read whole; all: any age
--root DIR                 the transcripts' directory (default ~/.claude/projects)
--color auto|always|never  color only on a terminal (default auto)""" % {"p": PROG, "v": __version__, "w": ", ".join(d + " (main: the session itself)" * (d == schema.SUBAGENT_DIM)
                                                  for d in schema.WINDOW_DIMENSIONS), "i": ", ".join(
    d + COMMAND_FORM * (d == schema.COMMAND_DIM)
    for d in schema.KIND_DIMENSIONS[schema.INCREMENT] if d not in schema.WINDOW_DIMENSIONS)}
