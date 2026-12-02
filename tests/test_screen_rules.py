"""One rule per kind of line, whatever the screen (UX_PRINCIPLES 2:
values keep their typable names; 3: a share's base is visible): a value
never takes a term's ``*``, a drill's headline names every change filter,
a window table has one column set in both views, a header names the share
its rows print, and a ``✓`` says a thing once."""
import re
import shlex
from types import SimpleNamespace

import pytest

import fixtures as fx
from test_screen_budgets import ok as screen
from sa import cli, glossary, grammar, headline, heads, notes, render, schema, scope, style, tables

CONTEXT, SPEND = grammar.VIEWS[1], grammar.VIEWS[0]


@pytest.fixture(scope="module")
def root(tmp_path_factory):
    return str(fx.every_corpus(tmp_path_factory.mktemp("rules")))


def ok(root, *args):
    code, out, err = fx.run_cli(*args, "--root", root)
    assert code == 0, err
    return out


def test_a_catch_all_value_naming_a_term_takes_no_star(root):
    label = schema.residual_label(schema.REASON_DIM)
    assert any(glossary.printed(t) in label for t, e in glossary.GLOSSARY.items() if e.marked)  # vacuity guard
    out = ok(root, CONTEXT, "%s=%s" % (schema.REASON_DIM, label))
    assert label in out and label + glossary.MARKER not in out, out


def test_a_drill_headline_names_every_change_filter(root):
    """Each change filter's value, in the order typed; a command implies
    its tool, which then goes unsaid, but a catch-all command implies none."""
    out = ok(root, CONTEXT, "%s=%s" % (schema.CAUSE_DIM, schema.TOOL_RESULT), "%s=Bash" % schema.TOOL_DIM)
    assert fx.headline(out).startswith("%s, Bash: " % schema.TOOL_RESULT), out
    out = ok(root, CONTEXT, "%s=Bash" % schema.TOOL_DIM, "%s=Bash:pytest" % schema.COMMAND_DIM)
    assert fx.headline(out).startswith("Bash:pytest: "), out
    lacking = SimpleNamespace(drill=[(schema.COMMAND_DIM, None), (schema.TOOL_DIM, "Bash")])
    assert headline.drill_labels(lacking) == [schema.residual_label(schema.COMMAND_DIM), "Bash"]


def _header(out, dim):
    return next(line for line in out.splitlines() if line.startswith("%s %s " % (grammar.BY, dim))).split()[2:]


@pytest.mark.parametrize("dim", schema.WINDOW_DIMENSIONS)
def test_a_window_table_counts_the_same_columns_in_both_views(root, dim):
    """Its windows (on every window table, one window a row too: round 6)
    and calls; context adds its mean ``avg call``, spend prints no size."""
    context = _header(ok(root, CONTEXT, grammar.BY, dim), dim)
    spend = _header(ok(root, SPEND, grammar.BY, dim), dim)
    count = [c for c in context if c not in (glossary.printed(schema.CONTEXT_HELD).split() + ["avg", "call"])]
    assert count == [c for c in spend if c != glossary.printed(schema.SPEND)], (context, spend)
    assert "windows" in context and "windows" in spend


def test_a_table_whose_rows_print_a_share_names_it_and_its_check_names_what_prints(root):
    main = schema.residual_label(schema.SUBAGENT_DIM)
    out = ok(root, SPEND, grammar.BY, schema.SUBAGENT_DIM, "%s=%s" % (schema.SUBAGENT_DIM, main))
    assert _header(out, schema.SUBAGENT_DIM)[-1] == "share" and re.search(r"^%s .*100\.0%%$" % main, out, re.M), out
    check = next(line for line in out.splitlines() if line.startswith(tables.OK_MARK))
    assert "rows" not in check and "%s " % main in check, check  # no row prints: no rows term


def test_a_check_says_a_thing_once(root):
    out = ok(root, SPEND, grammar.BY, ",".join((schema.PEAK_DIM, schema.SUBAGENT_DIM, schema.PROJECT_DIM)))
    said = [line for line in out.splitlines() if line.startswith(tables.OK_MARK)]
    assert len(said) == len(set(said)) and len(said) >= 2, said  # vacuity guard: two tables add up differently


def test_the_figure_the_cause_table_closes_on_is_named_as_the_headline_names_it(root):
    """One name for one figure: the headline's term, then the closing row's
    label, the same words and the same figure."""
    out = ok(root, CONTEXT)
    term = glossary.printed(glossary.AVERAGE).replace("_", " ")
    figure = re.match(r"^%s\*? ([\d,]+) " % re.escape(term), fx.headline(out))
    closing = [line for line in out.splitlines() if line.startswith("= %s " % term)]
    assert figure and len(closing) == 1 and closing[0].split()[len(term.split()) + 1] == figure.group(1), out


@pytest.mark.parametrize("corpus", ["cli", "every"])
def test_the_headline_lines_add_up_to_its_figure_as_printed(tmp_path, corpus):
    """Starting context, growth and, where it prints, the shrink: their
    figures as printed sum to the headline's own, the shrink signed and in
    no share; its trigger, where it fires, beside it and not again."""
    root = getattr(fx, corpus + "_corpus")(tmp_path)
    code, out, err = fx.run_cli("context", "--root", str(root))
    assert code == 0, err
    lead = fx.total_line(cli.VIEWS["context"].metric)
    head = next(l for l in out.splitlines() if l.startswith(lead))
    total = int(head[len(lead):].split()[0].replace(",", ""))
    labels = [glossary.marked(schema.STARTING_CONTEXT), glossary.GROWTH, glossary.marked(schema.SHRINK)]
    labels.append(glossary.printed(schema.INHERITED))  # a fork's copy, its own row where one is in view
    rows = [next((l[2 + len(label):].split() for l in fx.sections(out)[1] if l.startswith("  %s " % label)), None)
            for label in labels]
    figures = [int(r[0].replace(",", "")) for r in rows if r]
    assert figures[2] < 0 and rows[2][1] == "-", out  # vacuity guard: a shrink prints, in no share
    assert (rows[3] is not None) == (corpus == "every"), out  # vacuity guard: one corpus has a fork
    assert sum(figures) == total, out
    assert out.count("cause=%s" % schema.SHRINK) <= 1, out


def test_a_headline_wraps_after_a_clause_never_between_a_number_and_its_noun():
    population = "over 22,369 calls in 1,551 windows"
    text = "%s: 1,335,995,155 price-weighted input tokens, output not counted, %s" % (
        glossary.printed(schema.SPEND), population)
    lines = style.clauses(text, tables.WIDTH - len(glossary.MARKER))
    assert len(lines) > 1 and len(text) > tables.WIDTH  # vacuity guard: it wraps
    assert all(line.endswith(",") for line in lines[:-1]) and lines[-1].strip() == population, lines
    assert all(len(line) < tables.WIDTH for line in lines)



def test_the_next_step_goes_where_the_mass_is_a_catch_all_of_one_cause():
    """With one cause in view (no cause table), a lever whose catch-all
    outweighs its top row is followed into the catch-all; with several, the
    cause table's rows are that catch-all's parts: the top row, still."""
    metric = cli.VIEWS["context"].metric

    def fact(cause, tool, mass):
        return schema.Fact(schema.INCREMENT, dict({schema.CAUSE_DIM: cause}, **{schema.TOOL_DIM: tool} if tool else {}),
                           {metric: mass}, None, {}, None)

    def step(causes):
        facts = [fact(causes[0], "Bash", 10), fact(causes[0], "Read", 5), fact(causes[-1], None, 30)]
        pins = ((schema.CAUSE_DIM, causes[0]),) * (len(set(causes)) == 1)
        sel = SimpleNamespace(facts=facts, where=list(pins), drill=list(pins), calls=1)
        inv = grammar.Invocation(CONTEXT, pins)
        return render.next_step(cli.VIEWS["context"], sel, None, inv), inv
    lines, inv = step([schema.AMBIGUOUS])
    assert lines == [render.NEXT + inv.command(add=[(schema.TOOL_DIM, schema.residual_label(schema.TOOL_DIM))])]
    lines, inv = step([schema.TOOL_RESULT, schema.STARTING_CONTEXT])  # vacuity guard: the same mass, two causes
    assert lines == [render.NEXT + inv.command(add=[(schema.TOOL_DIM, "Bash")])]



def _untooled_ambiguous(tmp_path):
    """Two ambiguous gaps: a large one of two tools' results and a typed
    line (no tool), then a small one of two Bash results (tool=Bash)."""
    reads = [fx.tool_use("toolu_0001", "Read", file_path="/x/a.py"), fx.tool_use("toolu_0002", "Grep")]
    bashes = [fx.tool_use("toolu_0003", "Bash", command="ls"), fx.tool_use("toolu_0004", "Bash", command="ls")]
    records = [fx.assistant("uuid-0001", "msg-0001", fx.usage(1000, 0), reads),
               fx.tool_result("uuid-0002", "toolu_0001", "toolu_0002"), fx.user_text("uuid-0003", "z"),
               fx.assistant("uuid-0004", "msg-0002", fx.usage(5000, 0), bashes),
               fx.tool_result("uuid-0005", "toolu_0003", "toolu_0004"),
               fx.assistant("uuid-0006", "msg-0003", fx.usage(5100, 0))]
    return str(fx.corpus(tmp_path, {"proj-a/sess-0001.jsonl": records}))


def test_the_headline_names_the_value_its_next_step_pins(tmp_path, root):
    """Round 6: one story. The line over the next step names the value the
    step pins: the top row, or the catch-all it follows where that
    outweighs it (vacuity guard: one screen of each)."""
    followed = []
    for where, cause in [(_untooled_ambiguous(tmp_path), schema.AMBIGUOUS)] + [
            (root, c) for c in schema.VOCABULARY[schema.CAUSE_DIM]]:
        code, out, _ = fx.run_cli(CONTEXT, "%s=%s" % (schema.CAUSE_DIM, cause), "--root", where)
        lines = out.splitlines()
        at = next((i for i, l in enumerate(lines) if l.startswith(render.NEXT)), None)
        if code or at is None or grammar.BY in lines[at]:
            continue
        step = lines[at]
        while step.endswith("\\"):  # a long command continues on the next line
            at += 1
            step = step[:-1] + lines[at].strip()
        dim, _, value = [w for w in shlex.split(step[len(render.NEXT):]) if "=" in w][-1].partition("=")
        assert value in out.split(render.NEXT)[0].splitlines()[-1], (cause, out)  # the line over the step
        followed.append(value == schema.residual_label(dim))
    assert True in followed and False in followed, followed


def test_a_command_named_other_says_beside_it_what_made_it_other(homes):
    out = screen(homes["triggers"], CONTEXT, grammar.BY, schema.COMMAND_DIM)
    rows = [line for line in out.splitlines() if re.match(r"^\w+:%s " % heads.OTHER, line)]
    assert rows and all(line.endswith("  " + glossary.OTHER_GLOSS) for line in rows), out  # vacuity guard: one prints


def test_help_says_filters_all_must_match_and_since_reads_whole_files():
    """Raised in rounds 1, 3 and 5: AND, not OR, in plain words on the
    line that combines two filters; --since picks files, each read whole."""
    combined = [line for line in glossary.HELP.splitlines() if line.count("=") >= 3 and "%s " % glossary.PROG in line]
    assert len(combined) == 1 and combined[0].endswith("all must match"), combined
    since = next(line for line in glossary.HELP.splitlines() if line.startswith("--since"))
    assert "whole" in since and scope.CHANGED in since
    # the default sits with the day count, before the other choice: never read as all's
    assert since.index("default") < since.index(grammar.ALL + ":")


UNDERLINED = re.compile("\033\\[4m(.*?)\033\\[24m")


@pytest.mark.parametrize("args", [(CONTEXT, "-v"), (CONTEXT, grammar.BY, grammar.FACTS[CONTEXT], "-v"),
                                  (SPEND, "-v"), (CONTEXT, "%s=Bash" % schema.TOOL_DIM, "-v")])
def test_v_underlines_only_a_term_the_screen_marked(homes, args):
    """One rule (round 5): a word -v underlines is a glossary term the
    screen marks with ``*`` at its first appearance; a figure's name, a
    catch-all row and ``peak`` open -v's lines plain."""
    out = screen(homes["triggers"], *(args + ("--color", "always")))
    lines = out.splitlines()
    start = next(i for i, line in enumerate(lines) if style.plain(line).startswith(notes.HEAD))
    above = "\n".join(style.plain(line) for line in lines[:start])
    underlined = [run for line in lines[start:] for run in UNDERLINED.findall(line)]
    assert underlined, out  # vacuity guard
    for run in underlined:
        assert glossary.GLOSSARY.get(glossary.key_of(run), glossary.Term()).marked, run
        assert re.search(r"(?<![\w-])%ss?\%s" % (re.escape(run), glossary.MARKER), above), (run, above)


def test_every_window_row_names_its_subagent_main_too(homes):
    """Round 7: a window table glosses each row with whose window it is,
    ``main`` too (blank read as unknown); the row's value stays the id."""
    out = screen(homes["realistic"], CONTEXT, grammar.BY, schema.WINDOW_DIM)
    table = out.split("\nby %s " % schema.WINDOW_DIM, 1)[1].split("\n= ", 1)[0].splitlines()[1:]
    rows = [l for l in table if re.match(r"^[0-9a-f]{8} ", l)]
    main = schema.residual_label(schema.SUBAGENT_DIM)
    ends = {"main" if l.endswith("  " + main) else "subagent" if re.search(r"  \S+ [0-9a-f]{8}$", l) else l
            for l in rows}
    assert ends == {"main", "subagent"}, ends  # vacuity guard: both kinds, and no row unglossed


def test_the_headline_shrink_row_names_the_base_its_shares_are_of(homes):
    """Round 7: the headline's shares are of the average before shrink; the
    shrink row says so, in the rows' own figures: their sum, each share of it."""
    out = screen(homes["realistic"], CONTEXT)
    block = [l for l in out.splitlines() if l.startswith("  ") and re.match(r"^  \S.*?  +-?[\d,]+  ", l)][:3]
    assert [l.split()[0].rstrip(glossary.MARKER) for l in block] == [
        schema.STARTING_CONTEXT, glossary.GROWTH.split()[0], schema.SHRINK], block  # vacuity guard
    figure = lambda line: float(re.search(r"  (-?[\d,]+)  ", line).group(1).replace(",", ""))
    base = figure(block[0]) + figure(block[1])
    assert block[2].endswith(headline.SHARES % tables.num(base)), block[2]
    for line in block[:2]:
        assert re.search(r"  %s%%" % (tables.pct(figure(line) / base)[:-1].replace(".", r"\.")), line), line


def test_a_label_column_takes_the_width_that_costs_fewer_lines():
    """Round 8: short labels whose glosses fit beside them keep them there,
    the long total label then on its own line; where the total's width
    costs no gloss its line, it keeps its row (the cause table's)."""
    from sa import query
    rows = [query.Row("%08x" % i, 100 - i, 1, query.REGULAR) for i in range(3)]
    grouped = query.Table(schema.WINDOW_DIM, rows, sum(r.mass for r in rows))
    room = tables.WIDTH - len(tables.TOTAL_LABEL) - 30  # beside the narrow labels, not beside the wide
    for gloss, under in (("g" * room, True), ("g", False)):
        lines = tables.table(grouped, schema.CONTEXT_HELD, None, total="ok", glosses={r.value: gloss for r in rows})
        assert all(l.endswith(gloss) for l in lines[1:4]), lines  # each gloss beside its row
        assert (tables.TOTAL_LABEL in [l.strip() for l in lines]) == under, lines
        assert max(map(len, lines)) <= tables.WIDTH
