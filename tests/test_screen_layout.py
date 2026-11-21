"""Layout invariants found by a blind newcomer on a real corpus (round 1):
a long value keeps the 100-column budget and stays whole (UX_PRINCIPLES
2, 1), a figure's population is the view's (3), a pin is named once (2),
a window names its subagent (3), the ways deeper align (2) and the next
step is the most prominent command (2). Corpora and helpers are
``test_screen_budgets``'s."""
import re

import pytest

import fixtures as fx
from sa import checks, glossary, grammar, headline, leaves, notes, query, schema, style, tables
from test_screen_budgets import (CONTEXT, FOOTER, PROG, SCREENS, SPEND, at, ok,  # noqa: F401
                                 parsed_tables)

M = fx.DELTA  # the increment metric


@pytest.mark.parametrize("size", [85, 130])
def test_a_long_label_prints_whole_on_its_own_line_and_every_line_fits(size):
    """A label pins its row as printed, so it is never cut: one too long for
    its figures beside it prints whole on its own line (one past the line
    budget broken after a ``-``), its figures under it, aligned with the
    other rows'; every line within the budget (a real project name did not)."""
    long = "-tmp-" + "-".join(["seg%02d" % i for i in range(size // 6)])
    rows = [query.Row(long, 60, 2, query.REGULAR), query.Row("short", 30, 1, query.REGULAR)]
    lines = tables.table(query.Table(schema.PROJECT_DIM, rows, 90), M, limit=3)
    assert len(long) + 30 > tables.WIDTH  # vacuity guard: it cannot share a line with its figures
    assert all(len(line) <= tables.WIDTH for line in lines), [l for l in lines if len(l) > tables.WIDTH]
    i = next(i for i, l in enumerate(lines) if l.startswith(long[:20]))
    parts = [lines[i]] + [l[2:] for l in lines[i + 1:] if l.startswith("  ") and not l.strip()[0].isdigit()]
    assert "".join(parts) == long  # whole, as typed
    figures, below = lines[i + len(parts)], lines[i + len(parts) + 1]
    assert figures.split() == ["60", "2", "66.7%"] and figures.startswith(" ")  # its row, under it
    assert figures.index("60") == below.index("30")  # aligned with the next row's


def _share(line):
    return re.search(r"(\d+\.\d)%", line).group(1)


def test_the_untraced_warning_is_the_views_own_share(homes):
    """Every figure names its population: under a filter, the ``!`` line's
    share of growth is the view's (the cause table's ambiguous row, with no
    starting context in view), not the whole windows'."""
    home = homes["realistic"]
    pin = "%s=Bash" % schema.TOOL_DIM
    pinned, whole = ok(home, CONTEXT, pin), ok(home, CONTEXT)
    warned = [l for l in pinned.splitlines() if l.lstrip().startswith("! ")]
    assert warned and headline.UNTRACED in warned[0], pinned  # vacuity guard: the trigger fires
    row = re.search(r"^%s\*?\s.*$" % schema.AMBIGUOUS, pinned, re.M).group(0)
    assert _share(warned[0]) == _share(row)
    unpinned = [l for l in whole.splitlines() if l.lstrip().startswith("! ")]
    assert unpinned and _share(unpinned[0]) != _share(warned[0])  # vacuity guard: the scope matters


@pytest.mark.parametrize("view,pin", [(CONTEXT, "%s=%s" % (schema.SUBAGENT_DIM, schema.residual_label(
    schema.SUBAGENT_DIM))), (SPEND, "%s=%s" % (schema.SUBAGENT_DIM, schema.residual_label(schema.SUBAGENT_DIM)))])
def test_a_filter_is_named_once_on_the_in_view_line(homes, view, pin):
    out = ok(homes["realistic"], view, pin)
    named = [l for l in out.splitlines() if pin in l and PROG not in l]
    assert len(named) == 1 and named[0].startswith("in view where " + pin), named


def test_a_subagent_window_names_its_subagent_on_its_header(homes):
    """by change: a window's header names every window dimension a pin
    would take, the subagent too, so a row is recomputable from the screen."""
    out = ok(homes["realistic"], CONTEXT, grammar.BY, grammar.FACTS[CONTEXT])
    heads = [l for l in out.splitlines() if l.startswith("  %s=" % schema.WINDOW_DIM)
             or re.search(r"\.jsonl  %s=" % schema.WINDOW_DIM, l)]
    subagents = [h for h in heads if "%s=" % schema.SUBAGENT_DIM in h]
    assert subagents and len(subagents) < len(heads), heads  # vacuity guard: some do, a main window does not


def _pointers(out):
    """The ways deeper: a command that pastes and runs, then two spaces and
    its gloss, when the gloss shares its line."""
    return [l for l in out.splitlines() if l.startswith(PROG) and (
        FOOTER.search(l) or notes.ALSO in l)]


LIST = (CONTEXT, grammar.BY, "%s,%s" % (schema.PEAK_DIM, schema.PROJECT_DIM))  # a long -v pointer


@pytest.mark.parametrize("corpus,args", [s for s in SCREENS if s[0] in ("fixture", "realistic")] + [
    ("realistic", LIST)], ids=lambda x: x if isinstance(x, str) else " ".join(x))
def test_the_ways_deeper_glosses_align_or_go_under(homes, corpus, args):
    home, words = at(homes, corpus, args)
    beside = [l for l in _pointers(ok(home, *words)) if re.search(r"\S  +(how|%s)" % notes.ALSO, l)]
    columns = {re.search(r"\S  +(?=(how|%s))" % notes.ALSO, l).end() for l in beside}
    assert len(columns) <= 1, beside
    if args == (CONTEXT,):
        assert len(beside) == 2, beside  # vacuity guard: two glosses beside their commands, aligned


def test_the_next_step_is_bold_and_the_warning_never_faint(homes):
    """The call to action is the screen's most prominent command; a ``!``
    line is no fainter than the ✓; a pointer's gloss is not painted as
    the command it follows (only what pastes and runs is cyan)."""
    out = ok(homes["realistic"], CONTEXT, "--color", style.ALWAYS)
    lines = out.splitlines()
    nxt = next(l for l in lines if style.plain(l).startswith("→ next: "))
    assert nxt.startswith("\033[%sm" % style.BOLD[0]) and "\033[%sm%s" % (style.COMMAND[0], PROG) in nxt
    warn = next(l for l in lines if style.plain(l).lstrip().startswith("! "))
    assert not warn.startswith("\033[%sm" % style.FAINT[0])
    also = next(l for l in lines if notes.ALSO in style.plain(l) and PROG in l)
    command = style.plain(also).split("  ")[0]
    assert "\033[%sm%s\033[%sm  %s" % (style.COMMAND[0], command, style.COMMAND[1], notes.ALSO) in also


def test_a_check_line_says_one_population(homes):
    """``in view`` means one thing: the ✓ line counts the whole windows the
    average is over, under a filter too, with no ``in view`` of its own."""
    pinned = ok(homes["realistic"], CONTEXT, "%s=Bash" % schema.TOOL_DIM)
    tick = next(l for l in pinned.splitlines() if l.startswith(checks.OK))
    windows = re.search(r"over (?:all )?[\d,]+ calls in (?:the )?([\d,]+) windows", fx.headline(pinned)).group(1)
    assert "in view" not in tick and tick.startswith("%s over %s windows: " % (checks.OK, windows))


def test_a_catch_all_of_one_part_still_says_what_it_is(tmp_path):
    """Round 2: ``no command`` under ``tool=Bash`` that is all ambiguous (two
    Bash results at once, two commands) prints that one part (beside it:
    the cause table is on screen): it is the row's explanation; under a pin of the part's dimension it would only
    repeat the filter, so none prints."""
    ids = ("t1", "t2")
    records = [fx.assistant("u1", "m1", fx.usage(1000, 10), [fx.tool_use("t1", "Bash", command="ls"),
                                                             fx.tool_use("t2", "Bash", command="cat x")]),
               fx.tool_result("r1", *ids), fx.assistant("u2", "m2", fx.usage(1510, 10), [fx.tool_use(
                   "t3", "Bash", command="ls")]), fx.tool_result("r3", "t3"), fx.assistant("u3", "m3", fx.usage(1720, 5))]
    root = str(fx.corpus(tmp_path, {"proj/sess-0001.jsonl": records}))
    out = fx.run_cli("context", "--root", root, "%s=Bash" % schema.TOOL_DIM)[1]
    label = schema.residual_label(schema.COMMAND_DIM)
    row = re.search(r"^%s\s+([\d,]+)\s.*(?:\n    |  )= %s ([\d,]+)$" % (label, schema.AMBIGUOUS), out, re.M)
    assert row and row.group(1) == row.group(2), out  # the one part, the whole row
    pinned = fx.run_cli("context", "--root", root, "%s=%s" % (schema.CAUSE_DIM, schema.AMBIGUOUS), "by",
                        schema.COMMAND_DIM)[1]
    assert re.search(r"^%s\s+[\d,]+" % label, pinned, re.M) and "    = " not in pinned, pinned  # vacuity guard


def test_every_closing_row_says_the_same_words(homes):
    """Round 2: a table's ``= average call`` says what it is checked
    against in the same words on every screen, beside it or, where a long
    label leaves no room, on the line under it."""
    said, under = 0, 0
    for corpus, args in SCREENS:
        home, words = at(homes, corpus, args)
        lines = ok(home, *words).splitlines()
        for i, line in enumerate(lines):
            if line.startswith(tables.TOTAL_LABEL + " "):
                beside = line.endswith(tables.OK_MARK + " = mean call size")
                assert beside or lines[i + 1] == "    %s = mean call size" % tables.OK_MARK, (args, line)
                said, under = said + 1, under + (not beside)
    assert said and under  # vacuity guard: both layouts are met


def test_every_window_header_of_the_facts_names_the_same_dimensions(homes):
    """Round 2: ``by change`` / ``by call`` name each window's dimensions
    on its header, the same ones on every header (a subagent's where it
    has one), so a row never seems to lack what another shows."""
    seen = 0
    for corpus, args in SCREENS:
        if grammar.FACTS.get(args[0]) not in args:
            continue
        home, words = at(homes, corpus, args)
        heads = [line for line in ok(home, *words).splitlines() if re.search(r"(^|  )%s=" % schema.WINDOW_DIM, line)
                 and not fx.LEAF.match(line) and not line.startswith(PROG)]
        named = {tuple(d for d in re.findall(r"'?(\w+)=", h) if d != schema.SUBAGENT_DIM) for h in heads}
        assert named <= {leaves.HEADER_DIMS}, (args, heads)  # each one, unpinned: none left out for not varying
        seen += len(heads) > 1
    assert seen  # vacuity guard: screens list several windows


def test_a_call_row_recomputes_its_spend_and_every_spend_v_works_its_price(homes):
    """Round 2, principle 3: a ``by call`` row carries its tokens of each
    priced kind, so its spend is redone from the row; ``spend -v`` works
    the price equation under its ✓ whatever is pinned."""
    weights = [w for _, w in schema.SPEND_TERMS]
    rows = 0
    for corpus, args in SCREENS:
        home, words = at(homes, corpus, args)
        out = ok(home, *words)
        if args[0] == SPEND and "-v" in args:
            assert re.search(r"^  = %s +[\d,]+  %s the headline's$" % (glossary.printed(SPEND), tables.OK_MARK),
                             out, re.M), (args, out)
        if grammar.FACTS[SPEND] not in args:
            continue
        for line in out.splitlines():
            cells = line.split()
            if fx.LEAF.match(line) and len(cells) == 2 + len(weights):
                figures = [int(c.replace(",", "")) for c in cells[:-1]]
                assert tables.num(sum(t * w for t, w in zip(figures[1:], weights))) == cells[0], line
                rows += 1
    pinned = ok(homes["fixture"], SPEND, "%s=%s" % (schema.SUBAGENT_DIM, schema.residual_label(schema.SUBAGENT_DIM)),
                "-v")
    assert "%s ×" % glossary.printed(schema.SPEND_TERMS[0][0]) in pinned and rows  # vacuity guard


def test_every_printed_sum_adds_up_as_printed_where_a_part_takes_the_rounding(homes):
    """Round 2, principle 3 (a ✓ only over arithmetic that reconciles): a sum
    with a part that is no figure of its own (a fold, spend's ``rows``, the
    price terms) adds up exactly as printed; every other sum, whose parts
    each print as their own pin does, misses its whole by rounding alone."""
    kinds = set()
    for corpus, args in SCREENS:
        home, words = at(homes, corpus, args)
        for what, parts, whole, exact in fx.sums(ok(home, *words)):
            assert parts, (args, what)
            drift = abs(sum(parts) - whole)
            assert drift == 0 if exact else drift <= (len(parts) + 1) / 2, (args, what, parts, whole)
            kinds.add((exact, what.split()[0]))
    assert {(True, "by"), (True, "="), (True, tables.OK_MARK), (True, "-v"), (False, "by")} <= kinds, kinds  # vacuity


def test_the_huge_corpus_prints_ten_digit_figures_and_long_project_names(homes):
    """Vacuity guard for the matrix on ``corpora.huge``: its screens do
    carry the widths they are there to test."""
    out = ok(homes["huge"], SPEND, "-v") + ok(homes["huge"], CONTEXT, grammar.BY, schema.PROJECT_DIM)
    assert re.search(r"\b\d,\d{3},\d{3},\d{3}\b", out), out
    assert re.search(r"^~-work-\S{60,}", out, re.M), out  # a project name wider than its figures leave room for


def _said(text, printed):
    """``text`` (a glossary field) is on a screen, wrapped or not, its
    example window pin any of the screen's."""
    pattern = re.escape(re.sub(r"\s+", " ", text)).replace(re.escape(glossary.EXAMPLE_WINDOW), r"window=\w{8}")
    return re.search(pattern, printed) is not None


def test_every_glossary_entry_prints_on_some_screen(homes, tmp_path):
    """Round 2: the glossary holds only what some screen prints (UX_PRINCIPLES
    2: it shrinking is progress): each field of each entry, a marked word's
    meaning and edge cases under ``-v``, a cause's gloss beside its row.
    Read over the matrix, and the window corpus's forks and replays."""
    outs = []
    for corpus, args in SCREENS:
        home, words = at(homes, corpus, args)
        outs.append(ok(home, *words))
    root = str(fx.window_corpus(tmp_path))
    for args in [(CONTEXT, "-v"), (CONTEXT, grammar.BY, schema.STARTED_BY_DIM, "-v"), (CONTEXT, "--since", "all")]:
        code, out, err = fx.run_cli(*args, "--root", root)
        assert code == 0, err
        outs.append(out)
    printed = re.sub(r"\s+", " ", "\n".join(outs))
    unprinted = [(term, field) for term, entry in glossary.GLOSSARY.items()
                 for field in entry if field and isinstance(field, str) and not _said(field, printed)]
    assert not unprinted, unprinted
    assert glossary.GLOSSARY and all(any(f for f in e if isinstance(f, str)) for e in glossary.GLOSSARY.values())
