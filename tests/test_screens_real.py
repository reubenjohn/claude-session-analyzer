"""The screens on ``corpora.realistic``, a real week's shape (UX_PRINCIPLES):
what a default screen leaves out is named (2), the front door takes the
global flags (1), one identity style for sessions (1), and a fact list
says what it cut and how to see it (3), a folded catch-all names its pin
(2, 3), and a mistake keeps only what reads right (1). Corpora and helpers
are ``test_screen_budgets``'s."""
import re
import shlex

import fixtures as fx
from sa import checks, glossary, grammar, render, schema, tables
from test_screen_budgets import (CONTEXT, ERROR_LINES, MORE, PROG, SPEND, homes, ok, parsed_tables,  # noqa: F401
                                 runs, sa, suggested)


def test_the_realistic_corpus_is_wide_on_every_dimension(homes):
    """Vacuity guard for the budget above: the realistic default screen
    cuts its tables and names more dimensions than it prints."""
    out = ok(homes["realistic"], CONTEXT)
    assert len([l for l in out.splitlines() if MORE.match(re.split(r"\s{2,}", l)[0])]) >= 2, out
    also = fx.also(out)
    for dim in (schema.SUBAGENT_DIM, schema.SESSION_DIM, schema.PROJECT_DIM, schema.PEAK_DIM):
        assert dim in also, also
        table = dict(parsed_tables(ok(homes["realistic"], CONTEXT, grammar.BY, dim)))[dim]
        assert len(table) > (len(schema.BANDS) if dim == schema.PEAK_DIM else render.LIMIT), (dim, table)


def test_global_flags_alone_open_the_front_door(homes):
    """P1: ``--color never`` with no command prints the orientation, exit 0;
    a bad flag value is still a two-line refusal."""
    assert ok(homes["fixture"], "--color", "never") == ok(homes["fixture"], "-h")
    assert ok(homes["fixture"], "--color", "never", CONTEXT).startswith("read: ")  # flags first, command after
    code, out, err = sa(homes["fixture"], "--color", "nope")
    assert code == 2 and not out and 0 < len(err.splitlines()) <= ERROR_LINES


def test_a_session_prints_as_8_hex_and_pins_by_any_unique_prefix(homes):
    home = homes["realistic"]
    labels = [l for l in dict(parsed_tables(ok(home, CONTEXT, grammar.BY, schema.SESSION_DIM)))[schema.SESSION_DIM]
              if re.match(r"^[0-9a-f]+$", l)]
    assert len(labels) > render.LIMIT and all(len(l) == 8 for l in labels), labels  # one identity style
    unique = next(k for k in range(1, 9) if sum(l.startswith(labels[0][:k]) for l in labels) == 1)
    pin = "%s=%s" % (schema.SESSION_DIM, labels[0][:unique])  # a unique prefix: the printed label back
    assert "%s=%s" % (schema.SESSION_DIM, labels[0]) in ok(home, CONTEXT, pin).splitlines()[1]
    shared = labels[0][:1]  # every session's, here
    assert all(l.startswith(shared) for l in labels)  # vacuity guard: the prefix is ambiguous
    code, out, err = sa(home, CONTEXT, "%s=%s" % (schema.SESSION_DIM, shared))
    assert code == 2 and len(err.splitlines()) <= ERROR_LINES, err
    for word in re.findall(r"e\.g\. (\S+)", err):  # the nearest valid input, verbatim
        assert sa(home, CONTEXT, word)[0] == 0, err


def test_by_change_says_what_it_cut_and_how_to_see_it(homes):
    """P3: a fact list over many windows prints the largest ``render.LIMIT``,
    each its largest changes; every cut ends with the command that lists it."""
    home = homes["realistic"]
    out = ok(home, CONTEXT, grammar.BY, grammar.FACTS[CONTEXT])
    cuts = re.findall(r"^\s*\+([\d,]+) more (\w+), .*?: (%s .+)$" % re.escape(PROG), out, re.M)
    assert len(cuts) > render.LIMIT, out  # vacuity guard: windows and changes both cut
    for n, what, command in cuts:
        shown = ok(home, *shlex.split(command)[len(PROG.split()):])
        if what == "windows":
            rows = dict(parsed_tables(shown))[schema.WINDOW_DIM]
            assert len([r for r in rows if re.match(r"^[0-9a-f]{8}$", r)]) == render.LIMIT + int(n), rows
        else:
            assert "more %s" % what not in shown  # one window lists every change


def test_the_checks_say_what_is_checked_and_material_uncertainty_its_own(homes):
    """P2/P3: ALWAYS one ✓ line saying what is checked, then the ambiguous
    share of growth (D-AMBIGUOUS-OF-GROWTH: what could not be traced, with
    its base), unless the cause table above prints the ambiguous row; ON
    TRIGGER (that share at or over ``checks.AMBIGUOUS_MATERIAL``) a ``!``
    line, the share instead, whose command shows those changes; ON REQUEST
    (-v) the worked equation. Spend's one line is its own sum, in its numbers."""
    seen = set()
    for corpus in ("fixture", "realistic", "wide"):
        out = ok(homes[corpus], CONTEXT)
        last = fx.closing(out)
        assert last[0].startswith(checks.OK) and "average call" in last[0] and "last size" in last[0]
        row = re.search(r"^%s\*?\s+([\d,]+)\s" % schema.AMBIGUOUS, out, re.M)
        grown = float(re.search(r"^  %s[^\d]*([\d,]+)" % glossary.GROWTH, out, re.M).group(1).replace(",", ""))
        share = float(row.group(1).replace(",", "")) / grown if row else 0
        material = share >= checks.AMBIGUOUS_MATERIAL
        seen.add(material)
        assert not any(l.lstrip().startswith(schema.AMBIGUOUS) for l in last), last
        flagged = [l for l in last[1:] if l.lstrip().startswith("!")]
        assert bool(flagged) is material and len(last) == 1 + len(flagged), last
        for line in flagged:
            said = float(re.search(r"! ([\d.]+)% of growth", line).group(1))
            assert abs(said - 100 * share) < 0.2, (line, share)  # the screen's own rounded figures
            command = line[line.index(PROG):]
            assert "%s=%s" % (schema.CAUSE_DIM, schema.AMBIGUOUS) in command and grammar.BY not in command
            assert ok(homes[corpus], *shlex.split(command)[len(PROG.split()):])  # a short screen: its tables
        bare = fx.closing(ok(homes[corpus], CONTEXT, grammar.BY, schema.TOOL_DIM))  # no cause table: said here
        assert bare[1:] == [] if not share else re.match(
            r"^  ! [\d.]+% of growth " if material else r"^  %s: [\d.]+%% of growth \(" % schema.AMBIGUOUS,
            bare[1]), bare
    assert seen == {True, False}  # vacuity guard: both arms
    spent = ok(homes["fixture"], grammar.VIEWS[0]).splitlines()
    assert re.match(r"^%s: rows [\d,]+ \+ %s [\d,]+ = %s ([\d,]+)$" % (  # main is in the base: rows, then it
        checks.OK, schema.residual_label(schema.SUBAGENT_DIM), schema.SPEND), spent[-1]), spent[-1]


def test_a_pinned_cause_prints_no_trigger_command(homes):
    """F8: the screen the trigger would point at is this one."""
    out = ok(homes["realistic"], CONTEXT, "%s=%s" % (schema.CAUSE_DIM, schema.AMBIGUOUS))
    assert "ambiguous" in out.rstrip("\n").split("\n\n")[-1] and "!" not in out.rstrip("\n").split("\n\n")[-1]
    assert "!" in ok(homes["realistic"], CONTEXT).rstrip("\n").split("\n\n")[-1]  # vacuity guard
    for reason in schema.REASONS:  # J3: a reason pin leaves one cause, ambiguous: the trigger is this screen too
        code, out, _ = sa(homes["realistic"], CONTEXT, "%s=%s" % (schema.REASON_DIM, reason))
        assert code == 2 or "!" not in out.rstrip("\n").split("\n\n")[-1], out
    assert sa(homes["realistic"], CONTEXT, "%s=%s" % (schema.REASON_DIM, schema.REASONS[0]))[0] == 0  # vacuity


def test_a_pin_typed_twice_is_one_pin(homes):
    """J2: every pin holds, so the same pin twice is one pin, echoed once."""
    pin = "%s=Bash" % schema.TOOL_DIM
    assert ok(homes["realistic"], CONTEXT, pin, pin) == ok(homes["realistic"], CONTEXT, pin)


def test_a_catch_all_whose_parts_fold_names_the_pin_that_lists_them(homes):
    """D-FOLDED-PARTS-POINTER: under a catch-all row whose parts fold into
    ``+N more``, the command pinning that row; its screen's cause table
    lists every part. (A row that shows every part names none: test_render.)"""
    home = homes["realistic"]
    lines = ok(home, CONTEXT).splitlines()
    folded = [i for i, l in enumerate(lines) if re.search(r" \d+ more [\d,]+$", l) and " = " in l]
    assert folded, lines  # vacuity guard: the realistic default folds a catch-all's parts
    for i in folded:
        row = lines[i - 1] if lines[i].startswith("    = ") else lines[i]  # parts on the row, or under it
        dim = next(d for d in schema.DIMENSIONS if row.startswith(schema.residual_label(d) + " "))
        command = lines[i + 1].strip()[len(tables.EVERY_PART):]
        assert command == grammar.run(CONTEXT, "%s=%s" % (dim, schema.residual_label(dim))), (lines[i], command)
        causes = dict(parsed_tables(runs(home, command)[1]))[schema.CAUSE_DIM]
        assert len(causes) >= int(re.search(r" (\d+) more ", lines[i]).group(1)) + 1, causes


def test_a_mistake_keeps_only_the_words_that_read_right(homes):
    """P1: a suggestion pastes and runs, so it drops what did not parse; a
    dimension pinned twice says every pin holds; a value for nothing is
    the catch-all row; a fact list asked of the wrong view names the right one."""
    home = homes["realistic"]
    tool, command = schema.TOOL_DIM, schema.COMMAND_DIM
    for args, said in ((("contxt", "--were", "tol=Bash"), "did you mean %s" % CONTEXT),
                       ((CONTEXT, "%s=Bash" % tool, "%s=Read" % tool), "keep one"),
                       ((CONTEXT, "%s=none" % command), grammar.quote("%s=%s" % (command, schema.residual_label(command)))),
                       ((CONTEXT, grammar.BY, grammar.FACTS[SPEND]), grammar.FACTS[CONTEXT])):
        code, out, err = sa(home, *args)
        assert code == 2 and said in err and len(err.splitlines()) <= ERROR_LINES, err
        for line in suggested(err):
            assert "--were" not in line and runs(home, line)[0] == 0, (line, err)
        assert suggested(err) or "nearest" in err, err
    assert ok(home, CONTEXT, "%s=%s" % (command, schema.residual_label(command)))  # the nearest pins


def test_every_screen_closes_with_its_checks_and_a_change_prints_its_pins(homes):
    """A fact list closes with a ✓ line too (spend's own sum); a change's
    dimensions print as pins, never ``-``, the same layout pinned or not."""
    home = homes["realistic"]
    assert ok(home, SPEND, grammar.BY, grammar.FACTS[SPEND]).splitlines()[-1].startswith(checks.OK)
    for pins in ((), ("%s=%s" % (schema.CAUSE_DIM, schema.AMBIGUOUS),)):
        out = ok(home, CONTEXT, grammar.BY, grammar.FACTS[CONTEXT], *pins)
        rows = [l for l in out.splitlines() if fx.LEAF.match(l)]
        assert rows and all(re.search(r":\d+\s+(\S+=\S+( |$))+$", l) for l in rows if "=" in l), rows
        assert not any(re.search(r"\s-(\s|$)", l.split(":")[-1]) for l in rows), rows


def _figures(out):
    """Each table's rows as {label: (first figure, note)}, a note wrapped
    under its row joined to it."""
    found = {}
    for section in fx.sections(out):
        m = re.match(r"^%s (\w+)  " % grammar.BY, section[0]) if section else None
        if not m or m.group(1) not in schema.DIMENSIONS:
            continue
        rows, last = {}, None
        for line in section[1:]:
            cells = re.split(r"\s{2,}", line.strip())
            if line.startswith(" ") and last:
                rows[last] = (rows[last][0], (rows[last][1] + " " + line.strip()).strip())
            elif len(cells) > 1 and re.match(r"^-?[\d,]+$", cells[1]):
                last = cells[0].rstrip(glossary.MARKER)
                note = cells[-1] if not re.match(r"^(-?[\d,.]+%?|-)$", cells[-1]) else ""
                rows[last] = (int(cells[1].replace(",", "")), note)
        found[m.group(1)] = rows
    return found


def test_a_base_that_looks_like_a_cause_row_says_what_it_holds(homes):
    """P3: figures that look like the same quantity match, or the screen
    says why on the row. A table of a dimension only some causes carry
    (by tool) prints its ``= 100%`` beside the cause table's rows; when it
    is none of them (it holds the ambiguous traced to one tool,
    D-AMBIGUOUS-TOOL), it lists its parts by cause, adding up to it."""
    from sa import tables
    said = 0
    for args in ((CONTEXT,), (CONTEXT, "%s=Bash" % schema.TOOL_DIM)):
        shown = _figures(ok(homes["realistic"], *args))
        causes = {figure for figure, _ in shown[schema.CAUSE_DIM].values()}  # every row, its = 100% too
        for dim, rows in shown.items():
            if dim == schema.CAUSE_DIM or dim in schema.WINDOW_DIMENSIONS:
                continue
            base, note = rows[tables.BASE_LABEL]
            if base in causes:
                continue  # the same figure as a cause row: nothing to say
            parts = re.findall(r"(?:%s)(?: traced to one %s)? ([\d,]+)" % ("|".join(schema.CAUSES), dim), note)
            assert parts, (args, dim, note)
            assert abs(sum(int(p.replace(",", "")) for p in parts) - base) <= len(parts), (args, dim, note)
            said += 1
    assert said >= 2  # vacuity guard: by tool and by command each differ from every cause row
