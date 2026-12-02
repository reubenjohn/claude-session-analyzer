"""What a screen says once (UX_PRINCIPLES 2: one idea, one place): the
signed shrink row and the ``= average context per call`` close the first table whose
rows add up to the average, never a later one; a catch-all's parts are
the cause table's rows, so with that table on screen the row is one line
(its one part, or its pin beside it), and without it its parts go under
it, a folded part's pin under them. Corpora and helpers are
``test_screen_budgets``'s."""
import re
import shlex

import fixtures as fx
from sa import glossary, grammar, headline, render, schema, tables
from test_screen_budgets import CONTEXT, SCREENS, at, ok, parsed_tables, runs, sections, suggested

CAUSE = "%s %s  " % (grammar.BY, schema.CAUSE_DIM)


def _screens(homes):
    for corpus, args in SCREENS:
        home, words = at(homes, corpus, args)
        yield (corpus,) + tuple(args), ok(home, *words)


def _tables(out):
    """Each table section on screen: (dim, its lines)."""
    for section in sections(out):
        m = re.match(r"^%s (\w+)  " % grammar.BY, section[0])
        if m and m.group(1) in schema.DIMENSIONS:
            yield m.group(1), section


def test_the_shrink_row_and_the_average_call_print_once_a_screen(homes):
    several = 0
    for args, out in _screens(homes):
        rows = [line for _, section in _tables(out) for line in section
                if re.match(r"^%s\*? +-" % schema.SHRINK, line) or line.startswith(tables.TOTAL_LABEL + " ")]
        assert len([r for r in rows if r.startswith(schema.SHRINK)]) <= 1, (args, out)
        assert len([r for r in rows if r.startswith(tables.TOTAL_LABEL)]) <= 1, (args, out)
        several += len(list(_tables(out))) > 1 and any(r.startswith(schema.SHRINK) for r in rows)
    assert several  # vacuity guard: a screen of several tables whose first prints a shrink


def test_a_catch_alls_parts_go_under_it_only_where_no_cause_table_shows_them(homes):
    beside, under = 0, 0
    for args, out in _screens(homes):
        causes = any(dim == schema.CAUSE_DIM for dim, _ in _tables(out))
        for dim, section in _tables(out):
            label = schema.residual_label(dim)
            for i, line in enumerate(section):
                if dim == schema.CAUSE_DIM or not re.match(r"^%s +-?[\d,]+ " % re.escape(label), line):
                    continue
                parted = section[i + 1:i + 2] and section[i + 1].startswith("    = ")
                if causes:
                    assert not parted and tables.EVERY_PART not in "\n".join(section), (args, out)
                    beside += line.endswith("'%s=%s'" % (dim, label)) or " = " in line
                else:
                    under += bool(parted)
    assert beside and under  # vacuity guard: both kinds of screen print a catch-all


def test_a_catch_all_whose_parts_fold_names_the_pin_that_lists_them(homes):
    """D-FOLDED-PARTS-POINTER: with no cause table on screen, under a
    catch-all row whose parts fold into ``+N more``, the command pinning
    that row; its screen's cause table lists every part."""
    home = homes["realistic"]
    lines = ok(home, CONTEXT, grammar.BY, schema.COMMAND_DIM).splitlines()
    folded = [i for i, l in enumerate(lines) if re.search(r" \d+ more [\d,]+$", l) and " = " in l]
    assert folded, lines  # vacuity guard: the realistic by command folds a catch-all's parts
    for i in folded:
        command = lines[i + 1].strip()[len(tables.EVERY_PART):]
        label = schema.residual_label(schema.COMMAND_DIM)
        assert command == grammar.run(CONTEXT, "%s=%s" % (schema.COMMAND_DIM, label)), (lines[i], command)
        causes = dict(parsed_tables(runs(home, command)[1]))[schema.CAUSE_DIM]
        assert len(causes) >= int(re.search(r" (\d+) more ", lines[i]).group(1)) + 1, causes


def _table(out, dim):
    """The section a ``by DIM`` table heads, header to blank line, its
    terms' markers aside (a term is marked where it first prints)."""
    table = next(s for s in out.split("\n\n") if s.startswith("%s %s  " % (grammar.BY, dim)))
    return re.sub(r" +", " ", table.replace(glossary.MARKER, ""))


def test_by_a_list_prints_each_table_in_order_as_by_alone_does(tmp_path):
    """``by DIM,DIM`` prints those tables one after another, in the order
    given, each as ``by DIM`` alone prints it (past the first, without the
    shrink row, ``= average``, and the window legend: once a screen); a repeated ``by`` is the same
    list; the facts are no table, so never in a list."""
    root = str(fx.cli_corpus(tmp_path))
    dims = (schema.PEAK_DIM, schema.PROJECT_DIM)
    code, out, err = fx.run_cli("context", "--root", root, grammar.BY, ",".join(dims))
    assert code == 0, err
    heads = [re.match(r"%s (\w+)  " % grammar.BY, s).group(1) for s in out.split("\n\n")
             if re.match(r"%s \w+  " % grammar.BY, s)]
    assert heads == list(dims)  # vacuity guard: both print, in order, and no other table
    for i, dim in enumerate(dims):  # past the first, without the rows a screen prints once
        alone = _table(fx.run_cli("context", "--root", root, grammar.BY, dim)[1], dim).splitlines()
        once = [k for k, line in enumerate(alone) if line.startswith((schema.SHRINK + " ", tables.TOTAL_LABEL,
                                                                     render.WINDOW_ROWS))]
        assert len(once) >= 2  # vacuity guard: the shrink row and the = average call, on their own
        gloss = [k + 1 for k in once if alone[k + 1:k + 2] and alone[k + 1].startswith(" ")]
        assert _table(out, dim).splitlines() == [line for k, line in enumerate(alone)
                                                 if not i or k not in once + gloss]
    assert fx.run_cli("context", "--root", root, grammar.BY, dims[0], grammar.BY, dims[1])[1] == out
    for listed in (dims[0] + "," + grammar.FACTS["context"], grammar.FACTS["context"] + "," + dims[0]):
        code, said, err = fx.run_cli("context", "--root", root, grammar.BY, listed)
        assert code == 2 and not said and len(err.splitlines()) <= 2
        assert "%s %s" % (grammar.BY, grammar.FACTS["context"]) in err


def test_a_shrink_trigger_prints_once_beside_the_headlines_shrink(homes):
    """The shrink's ``!`` line: beside the headline's shrink row where the
    headline prints one (an unpinned screen), else under the checks."""
    fired = 0
    for args, out in _screens(homes):
        lines = [line for line in out.splitlines() if "%s=%s" % (schema.CAUSE_DIM, schema.SHRINK) in line
                 and "! " in line]
        headline = [line for line in lines if re.match(r"^  %s\*? +-[\d,]+ +- +! " % schema.SHRINK, line)]
        assert len(lines) <= 1 and (not lines or headline or "=" in " ".join(args)), (args, out)
        fired += bool(headline)
    assert fired  # vacuity guard: a screen whose shrink fires


def test_a_suggested_command_never_repeats_a_filter_in_view(homes):
    """Round 8: a step from a pinned screen keeps its pins once."""
    kept = 0
    for args, out in _screens(homes):
        for command in suggested(fx.joined(out)):
            pins = [w for w in shlex.split(command) if "=" in w and not w.startswith("-")]
            assert len(pins) == len(set(pins)), (args, command)
            kept += any(p in args for p in pins)
    assert kept  # vacuity guard: steps that keep a pin in view


def test_what_shows_a_figure_is_named_as_a_whole_command(homes):
    """Round 8: one rule for the line that says what shows a figure: it
    ends in the command, whole, never a bare ``DIM=VALUE``; the ambiguous
    sentence too, with or without its ``!`` (vacuity guard: both print)."""
    said = set()
    for args, out in _screens(homes):
        lines = fx.joined(out).splitlines()
        for line in lines:
            assert not re.search(r": [a-z_]+=\S+$", line) or glossary.PROG in line, (args, line)
        said |= {line.lstrip().startswith("!") for line, under in zip(lines, lines[1:] + [""])
                 if headline.UNTRACED + ":" in line and glossary.PROG in line + under.lstrip()[:len(glossary.PROG)]}
    assert said == {True, False}, said


def test_a_label_in_both_headline_and_a_table_carries_one_figure_on_a_screen(tmp_path):
    """Owner ruling 2026-12-01 (D-INHERITED-ROW): ``starting_context``
    means one number wherever it prints. Every declared value, as a
    headline row or a part of its sum, prints the figure its table row does."""
    code, out, err = fx.run_cli(CONTEXT, "--root", str(fx.every_corpus(tmp_path)))
    assert code == 0, err
    labels = {v for values in schema.VOCABULARY.values() for v in values}
    pair = r"(?:^  |: | \+ )(%s)\*? +(-?[\d,]+)\b"
    found = {}
    for line in fx.sections(out)[1][1:]:
        for label, figure in re.findall(pair % "|".join(map(re.escape, labels)), line):
            found.setdefault(label, figure)
    rows = {m.group(1): m.group(2) for section in fx.sections(out)[2:] for line in section
            for m in [re.match(r"^(\S+?)\*? +(-?[\d,]+)  ", line)] if m and m.group(1) in labels}
    shared = set(found) & set(rows)
    assert {schema.STARTING_CONTEXT, schema.INHERITED} <= shared, (found, rows, out)  # vacuity guard: a fork
    assert {k: found[k] for k in shared} == {k: rows[k] for k in shared}, out
