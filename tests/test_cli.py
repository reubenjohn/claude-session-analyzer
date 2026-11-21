"""``python3 -m sa`` end to end against ``fixtures.cli_corpus``: what each
view prints. Metric names, units and dimensions come from ``cli.VIEWS`` and
the schema; what the arguments refuse is ``test_cli_args``, what a drill
prints is ``test_cli_drill``, what the headline walks is ``test_cli_headline``."""
import re

import pytest

import fixtures as fx
from sa import checks, cli, glossary, grammar, headline, levers, marks, notes, render, schema, scope, tables, walk
from sa.schema import INCREMENT

CONTEXT, SPEND = cli.VIEWS["context"], cli.VIEWS["spend"]
CAUSE, TOOL, HEAD = schema.CAUSE_DIM, schema.TOOL_DIM, schema.COMMAND_DIM


def test_context_reconciles_and_counts_its_population(tmp_path):
    root = fx.cli_corpus(tmp_path)
    loaded, facts = fx.load_facts(root)
    code, out, err = fx.run_cli("context", "--root", str(root))
    assert code == 0, err
    (read, kept), answer = fx.sections(fx.joined(out))[:2]  # a long root: its own line
    first = fx.headline(out)
    # D-PER-CALL: every figure is what the average call held. starting_context
    # is the largest cause but cause is no lever: it is the starting context,
    # by started_by; the growth walks down the top tool and its top command.
    # Every share is of the 84,766 held before shrink, as in the cause table.
    windows = {f.window for f in facts}
    held = [f.metrics[fx.PEAK] for f in facts if f.kind == schema.CALL]  # what each call held
    assert len(windows) == 3 and tables.num(sum(held) / len(held)) == "84,709"
    assert re.search(r"^%s\s+84,333\s" % schema.STARTING_CONTEXT, out, re.M)
    assert first == ("%s84,709 %s, over %d calls in 3 windows; %s%s 84,333 99.5%% %s%s 84,000"
                     " + %s 333; %s 433 0.5%% %sBash 214, of which Bash:pytest 214; %s%s -57 - %s") % (
        fx.total_line(CONTEXT.metric), fx.unit(CONTEXT.metric), len(held), schema.STARTING_CONTEXT, glossary.MARKER,
        headline.SUM, schema.SESSION_START, schema.FORK, glossary.GROWTH, levers.LARGEST, schema.SHRINK, glossary.MARKER,
        headline.SHARES % "84,766")  # a start by its typable value; the shares' base beside the shrink
    assert fx.average(out) == [answer[0]]  # the level is the first line, not a line of its own
    assert re.search(r"^%s\s+84,333\s+99\.5%%  %s$" % (  # one base, and its gloss
        schema.STARTING_CONTEXT, re.escape(notes.GLOSSES[schema.STARTING_CONTEXT])), out, re.M)
    assert read == "read: %d files %s in the last 7d (default) under %s; %s" % (
        len(loaded.files), scope.CHANGED, root, scope.CALLLESS % 1)  # nothing skipped or duplicated: nothing said; the empty file is no window
    assert kept == "in view: 3 windows%s, %d %s%s; %s" % (  # a note after the line it fits on
        glossary.MARKER, sum(f.kind == INCREMENT for f in facts), schema.PLURAL[INCREMENT], glossary.MARKER,
        "1 fork whose parent is missing: its copy counts as its own")
    rooted = [line for line in fx.joined(out).splitlines() if str(root) in line]  # locators are root-relative
    assert rooted[0] == read and len(rooted) > 1  # every command keeps --root, wrapped to the line budget
    assert all(l.lstrip().startswith((grammar.PROG, render.NEXT, "--root", "!", tables.EVERY_PART))
               for l in rooted[1:]), rooted
    # The cause table closes with its rows' sum, the average, against the
    # mean call; the summed total, then the gaps, are the two checks lines, last.
    assert re.search(r"^%s\s+84,709\s+%s = mean call size$" % (tables.TOTAL_LABEL, tables.OK_MARK), out, re.M)
    trigger = "  ! 135 (%s 433) %s: %s context %s=%s --root %s" % (headline.OF_GROWTH % "31.1%", headline.UNTRACED,
        grammar.PROG, schema.CAUSE_DIM, schema.AMBIGUOUS, root)  # ~135 of the ~433 growth (D-AMBIGUOUS-OF-GROWTH)
    assert fx.checks(fx.joined(out)) == (  # what is checked, in plain words; the trigger: its share of growth
        checks.CHECKED % (checks.OK, "3 windows") + "\n" + trigger)
    by_tool = fx.run_cli("context", "--root", str(root), "by", schema.TOOL_DIM)[1]
    assert fx.joined(fx.checks(by_tool)).endswith(trigger)
    assert re.search(r"^%s .*\n    = .* \+ %s\%s \d" % (schema.residual_label(schema.TOOL_DIM), schema.AMBIGUOUS,
                                                       glossary.MARKER), by_tool, re.M)  # its parts under it
    worked = fx.run_cli("context", "--root", str(root), "-v")[1].splitlines()
    added = "tokens added 254,860 - tokens shrunk 300"  # the widest label sets the figures' column
    row = lambda label, figure, after="": ("  %-*s  %9s  %s" % (len(added), label, figure, after)).rstrip()
    link = [l for l in worked if l.startswith("  %s row: " % schema.SHRINK)]  # tokens to the row, per call
    shrink_row = re.search(r"^%s\*?\s+(-[\d,]+)\s" % schema.SHRINK, out, re.M).group(1)
    assert len(link) == 1 and link[0].endswith(" = " + shrink_row) and " -300 tokens shrunk " in link[0], link
    worked.remove(link[0])
    assert worked[-6:] == [  # -v: the vertical worked equation, in this run's numbers
        row("each change's tokens × calls held", tables.num(sum(held))),
        row("÷ calls in view", len(held)),
        row(tables.TOTAL_LABEL, "84,709", "✓ = mean call size"),
        row(added, "= " + format(3 * fx.FINAL_OCCUPANCY + 250000, ",d"), "✓ = the " + checks.LAST_SIZES),
        "  18 calls after their window's first = 21 calls - 3 windows, counted (not tokens)",
        "    = 6 (33.3% of those calls) one source + 9 (50.0%) ambiguous + 3 shrank  ✓"]
    assert "reconciliation" not in out and "MISMATCH" not in out  # full detail only on failure
    titles = [line.split(":")[0].split("  ")[0] for line in out.splitlines() if line.startswith("by ")]
    for dim in CONTEXT.tables:  # a table, or a line its rows share with the tables repeating it
        assert any(re.search(r"\b%s\b" % dim, t) for t in titles), dim
    drillable = set(schema.KIND_DIMENSIONS[INCREMENT]) - set(CONTEXT.tables)
    assert schema.WINDOW_DIM in drillable  # D-CONTEXT-WINDOW: one row per window is never a default table
    for dim in drillable:
        assert not re.search(r"^by %s\s" % dim, out, re.M)
        assert re.search(r"^by %s\s" % dim, fx.run_cli("context", "--root", str(root), "by", dim)[1], re.M)
    also = fx.also(out)
    assert dim in also  # named on the table pointer, a table away
    verbose = fx.run_cli("context", "--root", str(root), "-v")[1]  # never split by content: -v says so
    starting = glossary.printed(schema.STARTING_CONTEXT)
    assert "\n".join(notes.define(starting)) in verbose and starting not in "\n".join(fx.verbose(out))
    assert re.search(r"^%s\*?\s" % schema.AMBIGUOUS, out, re.M)
    assert re.search(r"^%s\*?\s+-57\s" % schema.SHRINK, out, re.M)
    assert re.search(r"^by %s\s+%s\s+share$" % (CAUSE, fx.printed(CONTEXT.metric)), out, re.M)  # no count column:
    assert fx.count_column(CONTEXT.metric) not in out.split("\n\nby ")[1].splitlines()[0]  # a part needs none


def test_spend_prints_totals_over_the_selection_and_the_largest_call(tmp_path):
    root = fx.cli_corpus(tmp_path)
    code, out, err = fx.run_cli("spend", "--root", str(root), "project=proj-a")
    assert code == 0, err
    first = fx.headline(out)
    assert not fx.average(out) and fx.average(fx.run_cli("context", "--root", str(root))[1])  # one answer a slide
    assert first.startswith(fx.total_line(SPEND.metric)) and fx.unit(SPEND.metric) in first
    # project is pinned; subagent is spend's lever, and the fork bills exactly
    # what its parent does, so it is half the total.
    assert re.search(r"over 14 calls in 2 windows; largest %s [\d,]+ agent-fake1$"
                     % schema.SUBAGENT_DIM, first)  # its share is its table's: one share a figure
    verbose = fx.run_cli("spend", "--root", str(root), "project=proj-a", "-v")[1]
    assert glossary.GLOSSARY[schema.SPEND].surprise in dict(fx.key(verbose))[fx.printed(SPEND.metric)]
    assert glossary.GLOSSARY[schema.SPEND].surprise not in out  # -v adds it
    others = [name for name, spec in schema.METRICS.items()  # footer totals name their population
              if spec.carrier == schema.CALL and spec.aggregation == schema.ADDITIVE
              and name != SPEND.metric and name not in dict(schema.SPEND_TERMS)]
    assert others  # vacuity guard
    totals = " ".join(text for label, text in fx.key(verbose)  # -v works them, a plain line each
                      if label == notes.OTHERS % SPEND.metric)
    assert all(re.search(r"\b%s [\d,]+\b" % glossary.printed(name), totals) for name in others), totals
    assert all(not re.search(r"\b%s [\d,]+" % glossary.printed(name), out) and name not in totals
               for name in others)  # the default screen says output is not counted, with no figure
    assert "%s not counted" % glossary.printed("output_tokens") in first
    # D-SPEND-TERMS: the price equation, worked under the ✓ line, one term a line, summing to the headline
    equation = verbose.splitlines()[-len(schema.SPEND_TERMS) - 1:]
    total = re.search(re.escape(fx.total_line(SPEND.metric)) + r"([\d,]+)", first).group(1)
    for (name, weight), line in zip(schema.SPEND_TERMS, equation):
        assert re.search(r"%s \S%s\s+[\d,]+  = [\d,]+ \S %s$" % (glossary.printed(name), weight, weight), line), line
    assert re.match(r"^  = %s\s+%s  %s" % (fx.printed(SPEND.metric), total, tables.OK_MARK), equation[-1]), equation
    assert "\nin view where project=proj-a: 2 windows%s, 14 calls%s\n" % (glossary.MARKER, marks.CUE) in out  # spend reads calls only
    assert re.search(r"^by %s\s+%s\s+windows\s+%s\s+share$"
                     % (schema.SUBAGENT_DIM, fx.printed(SPEND.metric), fx.count_column(SPEND.metric)),
                     out, re.M)
    assert fx.count_column(SPEND.metric) != fx.count_column(CONTEXT.metric)  # each view names its carrier
    assert "by %s" % CAUSE not in out
    assert "by %s" % CAUSE in fx.run_cli("context", "--root", str(root))[1]  # vacuity guard


def test_main_windows_carry_no_agent_and_land_in_the_residual_row(tmp_path):
    """D-AGENT-DIM: nine sessions' main windows are not one subagent."""
    root = fx.cli_corpus(tmp_path)
    code, out, err = fx.run_cli("spend", "--root", str(root), "by", schema.SUBAGENT_DIM)
    assert code == 0, err
    assert re.search(r"; largest %s [\d,]+ agent-fake1$"  # the one subagent, beside a 200K+ window
                     % schema.SUBAGENT_DIM, fx.headline(out))
    assert re.search(r"^%s\s+[\d,]+\s+\d+\s+14\s+[\d.]+%%(  |$)" % re.escape(schema.residual_label(schema.SUBAGENT_DIM)),
                     out, re.M)  # labelled by what its windows lack; a population: in the share base
    pinned = fx.run_cli("spend", "--root", str(root), "%s=%s" % (schema.SUBAGENT_DIM, schema.residual_label(
        schema.SUBAGENT_DIM)))  # the label as printed is typable input, unquoted
    assert pinned[0] == 0 and "14 calls" in pinned[1] and " " not in schema.residual_label(schema.SUBAGENT_DIM)
    facts = fx.load_facts(root)[1]
    by_file = {f.locator.file: f.dims.get(schema.SUBAGENT_DIM) for f in facts}
    assert by_file == {"proj-a/sess-0001.jsonl": None, "proj-b/sess-0002.jsonl": None,
                       "proj-a/sess-0001/subagents/agent-fake1.jsonl": "agent-fake1"}


@pytest.mark.parametrize("drill", [[], ["%s=%s" % (CAUSE, schema.TOOL_RESULT)]])
def test_a_reconciliation_mismatch_is_exit_status_1(tmp_path, monkeypatch, capsys, drill):
    root = fx.cli_corpus(tmp_path)
    whole = walk.walk
    monkeypatch.setattr(walk, "walk", lambda *args: [
        f for f in whole(*args) if f.dims.get(CAUSE) != schema.SHRINK])
    assert cli.main(["context", "--root", str(root)] + drill) == 1
    out = capsys.readouterr().out
    assert ": MISMATCH" in out and checks.OK not in out  # full detail on failure
    assert out.splitlines()[-1] == "it holds by construction (walk.py), so a mismatch is a bug in this tool"
    first = fx.headline(out)
    assert "final size" not in first  # the headline never claims the sum it failed to match
    level = re.sub(r"\s+", " ", " ".join(l for l in fx.sections(out)[1] if not l.startswith("  ") or
                                           l.startswith("    ")))  # the level, a wrapped line rejoined
    assert " (reconciliation MISMATCH below)" in level
    if not drill:
        assert "%s does not match the mean call size (below)" % tables.BAD_MARK in out
    monkeypatch.undo()
    assert cli.main(["context", "--root", str(root)] + drill) == 0  # vacuity guard
    out = capsys.readouterr().out
    assert "MISMATCH" not in fx.headline(out)
    assert ": MISMATCH" not in out and checks.OK in out


def test_a_subagent_prints_by_its_recorded_type_and_pins_by_either_name(tmp_path):
    """A subagent file's ``.meta.json`` sidecar records its type: tables, the
    headline and the hint print ``<type> <first 8 of the id>``, and
    a ``subagent=`` pin takes that or the whole id. The id stays the value."""
    root = fx.cli_corpus(tmp_path)
    sub = root / "proj-a/sess-0001/subagents/agent-fake1.jsonl"
    plain = fx.run_cli("spend", "--root", str(root))[1]
    assert "Explore" not in plain and "agent-fake1" in fx.headline(plain)  # vacuity guard: no sidecar
    sub.with_suffix(".meta.json").write_text('{"agentType": "Explore"}')
    label = "Explore agent-fa"
    code, out, err = fx.run_cli("spend", "--root", str(root), "by", schema.SUBAGENT_DIM)
    assert code == 0, err
    assert fx.headline(out).endswith(" %s" % label)
    assert re.search(r"^%s\s+[\d,]+\s+1\s+7\s" % label, out, re.M)
    assert render.NEXT + grammar.run("spend", "%s=%s" % (schema.SUBAGENT_DIM, label)) in out
    pinned = [fx.run_cli("spend", "--root", str(root), "%s=%s" % (schema.SUBAGENT_DIM, v))
              for v in (label, "agent-fake1")]
    assert pinned[0][0] == 0 and pinned[0][1] == pinned[1][1] and "7 calls" in pinned[0][1]


def test_two_subagents_one_label_keep_their_whole_ids():
    def fact(agent, file):
        return schema.Fact(schema.CALL, {schema.SUBAGENT_DIM: agent}, {}, schema.Locator(file, 1, None), {}, None)
    facts = [fact("a1234567aa", "x.jsonl"), fact("a1234567bb", "y.jsonl"), fact("a7654321cc", "z.jsonl")]
    names = cli.subagent_names({"x.jsonl": "Plan", "y.jsonl": "Plan", "z.jsonl": "Plan"}, facts)
    assert names == {"a7654321cc": "Plan a7654321"}  # the two that share a label are not renamed
