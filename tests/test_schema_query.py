"""The schema is the only source of metric and cause names; the query
layer honours it."""
import re

import pytest

import fixtures as fx
from sa import query, reconciliation, refusal, schema
from sa.schema import Locator


@pytest.fixture
def facts(tmp_path):
    """A main window and a subagent's: only the latter carries ``agent``."""
    fork = {"type": "fork-context-ref", "agentId": "agent-fake1"}
    root = fx.corpus(tmp_path, {
        "proj-a/sess-0001.jsonl": fx.window_records(),
        "proj-a/sess-0001/subagents/agent-fake1.jsonl": [fork] + fx.window_records("fork-")})
    return fx.load_facts(root)[1]


def test_every_metric_is_carried_only_by_its_kind(facts):
    classes_seen = set()
    for name, spec in schema.METRICS.items():
        carriers = [f for f in facts if name in f.metrics]
        assert carriers, "fixture carries no %s" % name
        assert {f.kind for f in carriers} == {spec.carrier}
        classes_seen.add(spec.aggregation)
    assert classes_seen == {schema.ADDITIVE, schema.PEAK, schema.PER_CALL}


def test_every_fact_carries_only_its_kinds_dimensions(facts):
    for kind in schema.KINDS:
        carried = set().union(*(f.dims for f in facts if f.kind == kind))
        assert carried == set(schema.KIND_DIMENSIONS[kind]), kind
    loc = Locator("f", 1, None)
    with pytest.raises(schema.SchemaError):
        schema.fact(schema.CALL, {schema.TOOL_DIM: "Bash"}, {}, loc)
    for dim in schema.DIMENSIONS:
        schema.check_dimension(dim, schema.INCREMENT)
    with pytest.raises(schema.SchemaError):
        schema.check_dimension(schema.TOOL_DIM, schema.CALL)


def test_group_refuses_every_peak_and_sums_every_additive(facts):
    peaks = [n for n, s in schema.METRICS.items() if s.aggregation == schema.PEAK]
    assert peaks
    for name in peaks:
        with pytest.raises(schema.SchemaError, match="peak"):
            query.group(facts, schema.CAUSE_DIM, name)
        with pytest.raises(schema.SchemaError, match="peak"):
            query.total(facts, name)
        assert query.largest(facts, name).metrics[name] == fx.FINAL_OCCUPANCY
    for name, spec in schema.METRICS.items():
        if spec.aggregation == schema.ADDITIVE:
            table = query.group(facts, schema.SESSION_DIM, name)
            assert sum(r.mass for r in table.rows) == query.total(facts, name) == sum(
                f.metrics[name] for f in facts if f.kind == spec.carrier)


def test_a_per_call_metric_is_read_over_one_populations_calls_only(facts):
    """D-PER-CALL: every per-call metric refuses a sum or a table without
    its population's calls; given them, its rows add up to its total, and
    the total over whole windows is their calls' mean occupancy."""
    per_call = [n for n, s in schema.METRICS.items() if s.aggregation == schema.PER_CALL]
    assert per_call  # vacuity guard: one exists
    calls = sum(f.kind == schema.CALL for f in facts)
    assert calls > 1  # vacuity guard: the division is visible
    for name in per_call:
        with pytest.raises(schema.SchemaError, match="per call"):
            query.total(facts, name)
        with pytest.raises(schema.SchemaError, match="per call"):
            query.group(facts, schema.CAUSE_DIM, name)
        table = query.group(facts, schema.CAUSE_DIM, name, calls)
        assert sum(r.mass for r in table.rows) == pytest.approx(query.total(facts, name, calls))
        assert query.total(facts, name, calls) == pytest.approx(query.mean(facts, fx.PEAK)[0])
    for name, spec in schema.METRICS.items():  # nothing else takes a population's calls
        if spec.aggregation == schema.ADDITIVE:
            with pytest.raises(schema.SchemaError, match="per call"):
                query.total(facts, name, calls)


def test_a_mean_is_over_its_carrier_facts_never_a_sum(facts):
    """The average context per call: the calls' occupancies over their
    count, one population; every metric's mean reads its carrier only."""
    for name, spec in schema.METRICS.items():
        carried = [f.metrics[name] for f in facts if f.kind == spec.carrier]
        assert carried  # vacuity guard: the mean is over some facts
        assert query.mean(facts, name) == (sum(carried) / len(carried), len(carried))
    assert query.mean([], fx.PEAK) == (0.0, 0)


def test_unknown_names_fail_closed(facts):
    with pytest.raises(schema.SchemaError):
        query.group(facts, schema.CAUSE_DIM, "not_a_metric")
    with pytest.raises(schema.SchemaError):
        query.group(facts, "not_a_dim", fx.DELTA)
    with pytest.raises(schema.SchemaError):
        query.narrow(facts, [("not_a_dim", "x")], fx.DELTA)
    with pytest.raises(schema.SchemaError):
        query.narrow(facts, [(schema.TOOL_DIM, "Bash")], schema.SPEND)  # never on a call fact
    assert query.narrow(facts, [(schema.TOOL_DIM, "Bash")], fx.DELTA)  # vacuity guard
    loc = Locator("f", 1, None)
    with pytest.raises(schema.SchemaError):
        schema.fact(schema.INCREMENT, {schema.CAUSE_DIM: "not_a_cause"}, {fx.DELTA: 1}, loc)
    with pytest.raises(schema.SchemaError):
        schema.fact(schema.CALL, {}, {fx.DELTA: 1}, loc)


def test_group_keeps_residual_and_signed_rows_out_of_shares(facts):
    table = query.group(facts, schema.TOOL_DIM, fx.DELTA)
    rows = table.rows
    assert [r.kind for r in rows[-2:]] == [query.RESIDUAL, query.SIGNED]
    residual, shrink = rows[-2], rows[-1]
    assert (residual.value, shrink.value) == (None, schema.SHRINK)
    assert shrink.mass < 0 and residual.mass > 0
    regular = rows[:-2]
    assert regular and all(r.kind == query.REGULAR for r in regular)
    assert regular == sorted(regular, key=lambda r: -r.mass)
    assert table.base == sum(r.mass for r in regular) == query.total(facts, fx.DELTA) \
        - residual.mass - shrink.mass
    assert abs(sum(table.share(r.mass) for r in regular) - 1.0) < 1e-9
    # The shrink increment has no tool, yet it never lands in the residual.
    assert residual.count == sum(1 for f in facts if f.kind == schema.INCREMENT
                                 and schema.TOOL_DIM not in f.dims
                                 and f.dims[schema.CAUSE_DIM] != schema.SHRINK)


def test_a_zero_base_leaves_rows_regular_with_no_share(facts):
    head = next(f for f in facts if f.dims.get(schema.CAUSE_DIM) == schema.STARTING_CONTEXT)
    table = query.group([head._replace(metrics={fx.DELTA: 0})], schema.CAUSE_DIM, fx.DELTA)
    (row,) = table.rows
    assert (row.kind, row.mass, table.base, table.share(row.mass)) == (query.REGULAR, 0, 0, None)


def test_narrow_refuses_an_undeclared_value_and_any_no_fact_carries(facts):
    for dim, vocabulary in schema.VOCABULARY.items():
        with pytest.raises(schema.SchemaError, match="unknown %s" % dim):
            query.narrow(facts, [(dim, "bogus")], fx.DELTA)
        assert query.narrow(facts, [(dim, vocabulary[0])], fx.DELTA)  # vacuity guard
        without = [f for f in facts if f.dims.get(dim) != vocabulary[0]]
        assert len(without) < len(facts)  # vacuity guard: the value was carried
        with pytest.raises(query.NoMatch):  # declared, carried by no fact: a confident zero, refused
            query.narrow(without, [(dim, vocabulary[0])], fx.DELTA)
    with pytest.raises(schema.SchemaError) as refused:
        query.narrow(facts, [(schema.TOOL_DIM, "bogus")], fx.DELTA)
    assert refused.value.present == ["Bash"]  # the one tool an exact increment carries
    assert not query.select(facts, [(schema.TOOL_DIM, "bogus")])  # the plain filter just matches nothing


def test_a_refusal_carries_every_value_present_by_mass_for_the_cli_to_word():
    def booked(tool, mass):
        return schema.fact(schema.INCREMENT, {schema.CAUSE_DIM: schema.TOOL_RESULT, schema.TOOL_DIM: tool},
                           {fx.DELTA: mass}, Locator("f", 1, None))
    many = [booked("t%02d" % i, 100 - i) for i in range(12)]
    with pytest.raises(query.NoMatch) as refused:
        query.narrow(many, [(schema.TOOL_DIM, "bogus")], fx.DELTA)
    assert refused.value.dim == schema.TOOL_DIM and refused.value.value == "bogus"
    assert refused.value.present == ["t%02d" % i for i in range(12)]  # every one, largest first
    message = refusal.no_match("context", schema.TOOL_DIM, "t00x", refused.value.present, "x", given=True)
    assert "nearest: %s=t00" % schema.TOOL_DIM in str(message) and "filters before it" in str(message)


def test_select_matches_every_pair_regardless_of_order(facts):
    where = [(schema.COMMAND_DIM, "Bash:pytest"), (schema.CAUSE_DIM, schema.TOOL_RESULT)]
    hits = query.select(facts, where)
    assert hits and hits == query.select(facts, where[::-1])
    assert all(f.dims[schema.COMMAND_DIM] == "Bash:pytest" for f in hits)
    assert query.select(facts, [(schema.REASON_DIM, schema.SEVERAL)])
    assert not query.select(facts, [(schema.COMMAND_DIM, "pytest")])  # a head carries its tool


def test_relabels_maps_only_dimensions_that_split_the_facts_alike(tmp_path):
    """In the CLI corpus each project holds one session and each tool one
    head: their tables would repeat row for row. Agent and session split
    the facts otherwise (two main sessions share no agent)."""
    facts = fx.load_facts(fx.cli_corpus(tmp_path))[1]
    assert query.relabels(facts, schema.SESSION_DIM, schema.PROJECT_DIM, fx.DELTA) == {
        "sess-0001": "proj-a", "sess-0002": "proj-b"}
    assert query.relabels(facts, schema.TOOL_DIM, schema.COMMAND_DIM, fx.DELTA) == {"Bash": "Bash:pytest"}
    assert query.relabels(facts, schema.SUBAGENT_DIM, schema.SESSION_DIM, fx.DELTA) is None
    assert query.relabels(facts, schema.CAUSE_DIM, schema.TOOL_DIM, fx.DELTA) is None
    out = fx.run_cli("context", "--root", str(fx.cli_corpus(tmp_path / "cli")))[1]
    # The command table repeats the tool table row for row: one line, its labels per row.
    assert "\nby %s: the rows above, labelled Bash:pytest\n" % schema.COMMAND_DIM in out
    assert not re.search(r"^by %s\s" % schema.COMMAND_DIM, out, re.M)  # guard: no table besides
    assert re.search(r"^by %s\s" % schema.TOOL_DIM, out, re.M)  # vacuity guard: the table it repeats


def test_a_window_peak_band_includes_its_lower_edge_and_is_whole_window(tmp_path):
    """D-PEAK-BAND: a call of exactly an edge is in the band above it; a
    window's band is its largest call's, on every fact of the window, its
    first small calls too, and the bands are declared in order."""
    assert [schema.band(e) for e in schema.BAND_EDGES] == list(schema.BANDS)
    assert [schema.band(e - 1) for e in schema.BAND_EDGES[1:]] == list(schema.BANDS[:-1])
    _, facts = fx.load_facts(fx.every_corpus(tmp_path))
    assert {f.dims[schema.PEAK_DIM] for f in facts} == set(schema.BANDS)  # vacuity guard: every band
    for key in {f.window for f in facts}:
        mine = [f for f in facts if f.window == key]
        top = max(f.metrics[fx.PEAK] for f in mine if f.kind == schema.CALL)
        assert {f.dims[schema.PEAK_DIM] for f in mine} == {schema.band(top)}


def test_the_engine_books_held_and_reconciles_it_per_window(tmp_path):
    """D-PER-CALL: ``walk.forest`` books ``context_held`` on every increment
    and the reconciliation checks it per window; one token off breaks it.
    The expectation is by hand, not by ``walk.held``: ``fx.window_records``
    is one window of 7 calls; its start is held by all 7, the changes
    closed at call k (2 here, 2 at call 3, ...) by calls k through 7."""
    one = fx.load_facts(fx.corpus(tmp_path / "one", {"proj-a/sess-0001.jsonl": fx.window_records()}))[1]
    increments = [f for f in one if f.kind == schema.INCREMENT]
    assert sum(f.kind == schema.CALL for f in one) == 7  # vacuity guard: the window counted by hand
    assert [f.metrics[fx.HELD] / f.metrics[fx.DELTA] for f in increments] == [7, 6, 6, 5, 5, 4, 3, 2, 2, 1, 1]
    _, facts = fx.load_facts(fx.every_corpus(tmp_path))
    assert all(fx.HELD in f.metrics for f in facts if f.kind == schema.INCREMENT)
    r = reconciliation.reconcile(facts)
    assert r.held_holds and r.holds and r.held == r.occupancy > 0
    i = next(i for i, f in enumerate(facts) if f.kind == schema.INCREMENT)
    broken = list(facts)
    broken[i] = facts[i]._replace(metrics=dict(facts[i].metrics, **{fx.HELD: facts[i].metrics[fx.HELD] + 1}))
    r = reconciliation.reconcile(broken)
    assert not r.held_holds and not r.holds and r.mass_holds
    assert r.held_windows == r.windows - 1
