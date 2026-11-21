"""What a screen says once (UX_PRINCIPLES 2: one idea, one place): the
signed shrink row and the ``= average call`` close the first table whose
rows add up to the average, never a later one; a catch-all's parts are
the cause table's rows, so with that table on screen the row is one line
(its one part, or its pin beside it), and without it its parts go under
it, a folded part's pin under them. Corpora and helpers are
``test_screen_budgets``'s."""
import re

from sa import grammar, schema, tables
from test_screen_budgets import CONTEXT, SCREENS, at, homes, ok, parsed_tables, runs, sections  # noqa: F401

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
