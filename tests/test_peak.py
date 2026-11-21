"""The ``peak`` table and its hint end to end (D-PEAK-BAND, D-PEAK-DEFAULT):
a band opens a table or a hint only when the windows in view carry more
than one, the bands print fullest first in every view, and its count
columns count each band's windows and their calls."""
import re

import fixtures as fx
from sa import grammar, query, render, schema, tables

PEAK = schema.PEAK_DIM


def _rows(out, dim=PEAK):
    """The table's body lines: from its header to the next blank line."""
    lines = out.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith(tables.title(dim) + " "))
    end = next((i for i in range(start, len(lines)) if not lines[i]), len(lines))
    return lines[start + 1:end]


def test_one_band_opens_no_peak_table_and_no_peak_hint(tmp_path):
    root = fx.corpus(tmp_path, {"proj-a/sess-0001.jsonl": fx.window_records(),
                                "proj-a/sess-0002.jsonl": fx.window_records("b-", session="sess-0002")})
    facts = fx.load_facts(root)[1]
    assert len({f.window for f in facts}) == 2 and len({f.dims[PEAK] for f in facts}) == 1  # one band
    code, out, err = fx.run_cli("context", "--root", str(root))
    assert code == 0, err
    also = fx.also(out)
    assert also and "%s=" % PEAK not in out and PEAK not in also
    hint = [fx.hint(out)]
    assert hint == [render.NEXT + grammar.Invocation("context", root=str(root)).command(
        add=[(schema.TOOL_DIM, "Bash")])]  # the levers next
    several = fx.run_cli("context", "--root", str(fx.cli_corpus(tmp_path / "cli")))[1]  # vacuity guard
    assert PEAK in fx.also(several)  # several bands: a table away


def test_bands_print_fullest_first_in_every_view(tmp_path):
    """A property of the dimension (``schema.ORDERED``), not of the view or of mass."""
    every, cli_root = str(fx.every_corpus(tmp_path)), fx.cli_corpus(tmp_path / "cli")
    drill = ("%s=%s" % (schema.CAUSE_DIM, schema.REPLIES),)
    for name, args in (("context", ("--root", every)), ("spend", ("--root", every)),
                       ("context", ("--root", str(cli_root)) + drill)):
        code, out, err = fx.run_cli(name, "--since", "all", "by", PEAK, *args)
        assert code == 0, err
        bands = [line.split()[0] for line in _rows(out) if line.split()[0] in schema.BANDS]
        assert bands == [b for b in schema.ORDERED[PEAK] if b in bands] and len(bands) > 1, name
    sel = query.selection(fx.load_facts(cli_root)[1], [drill[0].split("=")], fx.DELTA, True)
    by_mass = [r.value for r in query.group(sel.facts, PEAK, fx.DELTA).rows if r.kind == query.REGULAR]
    assert by_mass != [b for b in schema.ORDERED[PEAK] if b in by_mass]  # guard: not the mass order


def test_the_peak_table_counts_each_bands_windows_and_calls(tmp_path):
    root = fx.every_corpus(tmp_path)
    facts = fx.load_facts(root)[1]
    want = {b: ({f.window for f in facts if f.dims[PEAK] == b},
                sum(f.kind == schema.CALL and f.dims[PEAK] == b for f in facts)) for b in schema.BANDS}
    out = fx.run_cli("context", "--root", str(root), "--since", "all", "by", PEAK)[1]
    rows = {}
    for line in _rows(out):  # the first row of a label: ``= 100%`` before ``= average call``
        rows.setdefault(line.split()[0].rstrip("*"), line.split())
    assert set(schema.BANDS) <= set(rows)  # vacuity guard: every band has a row
    for band, (windows, calls) in want.items():
        assert rows[band][2:4] == [tables.num(len(windows)), tables.num(calls)], band
    assert rows[schema.SHRINK][3:6] == ["-", "-", "-"]  # the signed row counts no window
    assert rows[tables.BASE_LABEL.split()[0]][3:5] == [  # the columns add up
        tables.num(sum(len(w) for w, _ in want.values())), tables.num(sum(c for _, c in want.values()))]


def test_under_a_drill_the_peak_counts_say_they_are_whole_windows(tmp_path):
    root = fx.cli_corpus(tmp_path)
    out = fx.run_cli("context", "--root", str(root), "%s=%s" % (schema.CAUSE_DIM, schema.REPLIES),
                     "by", PEAK)[1]
    assert render.WHOLE_WINDOWS in out
    assert render.WHOLE_WINDOWS not in fx.run_cli("context", "--root", str(root), "by", PEAK)[1]  # guard


def test_every_window_table_with_an_avg_call_says_what_each_figure_is_over(tmp_path):
    """A row's part of avg is over every call, its avg call over its own:
    each such table says so under it, once; a table with no avg call
    (spend's, a cause's) prints no such line."""
    root = fx.cli_corpus(tmp_path)
    for view in ("context", "spend"):
        for dim in schema.WINDOW_DIMENSIONS:
            out = fx.run_cli(view, "--root", str(root), "by", dim)[1]
            has = re.search(r"^by %s .*  %s  " % (dim, tables.AVG_CALL), out, re.M) is not None
            assert out.count(render.WINDOW_ROWS) == has, (view, dim, out)
            assert has is (view == "context"), (view, dim)  # vacuity guard: context's print it, spend's none
    assert render.WINDOW_ROWS not in fx.run_cli("context", "--root", str(root), "by", schema.CAUSE_DIM)[1]
    both = fx.run_cli("context", "--root", str(root), "by", "%s,%s" % (PEAK, schema.STARTED_BY_DIM))[1]
    assert len(re.findall(r"^by \w+ .*  %s  " % tables.AVG_CALL, both, re.M)) == 2  # vacuity guard: two tables
    assert both.count(render.WINDOW_ROWS) == 1, both  # round 6: once a screen, under the first


def _cells(line):
    return re.split(r"\s{2,}", line.strip())


def test_a_window_rows_avg_call_is_its_own_average_when_pinned(tmp_path):
    """Every window dimension of a per-call view (D-PER-CALL, second
    opinion): a row's ``avg call`` is the headline average its pin prints,
    not its part of the average, which divides by every call in view."""
    root, checked = fx.every_corpus(tmp_path), 0
    facts = fx.load_facts(root)[1]
    for dim in schema.WINDOW_DIMENSIONS:
        values = {f.dims[dim] for f in facts if dim in f.dims}
        if len(values) < 2:
            continue
        out = fx.run_cli("context", "--root", str(root), "--since", "all", "by", dim)[1]
        lines = out.splitlines()
        header = next(line for line in lines if line.startswith(tables.title(dim) + " "))
        at = _cells(header).index(tables.AVG_CALL)
        for row in (_cells(line) for line in _rows(out, dim)):
            value = row[0].rstrip("*")
            if value not in values:
                continue
            pinned = fx.run_cli("context", "--root", str(root), "--since", "all", "%s=%s" % (dim, value))[1]
            assert fx.average(pinned)[0].split()[4] == row[at], (dim, value)
            checked += 1
            assert row[1] != row[at]  # the part is not the own average
    assert checked >= 6  # vacuity guard: several dimensions, several rows each
    for dim in (schema.SESSION_DIM, schema.PEAK_DIM):  # J1: a call's size is no cost, so context only
        spend = fx.run_cli("spend", "--root", str(root), "--since", "all", "by", dim)[1]
        assert tables.AVG_CALL not in spend and tables.title(dim) in spend


def test_a_window_rows_avg_call_working_says_the_shrink_its_part_of_avg_leaves_in(tmp_path):
    """Round 6: a row's part of avg is before shrink, its calls' sizes after:
    -v's avg call working states the gap, and it is the arithmetic gap."""
    root = str(fx.cli_corpus(tmp_path))
    said = 0
    for dim in schema.WINDOW_DIMENSIONS:
        out = fx.run_cli("context", "--root", root, "by", dim, "-v")[1]
        m = re.search(r"^    .+: ([\d,]+) ÷ [\d,]+ = [\d,]+; sizes = .+ ([\d,]+) - ([\d,]+) shrunk$", out, re.M)
        if m:
            sizes, part, shrunk = (int(g.replace(",", "")) for g in m.groups())
            assert abs(part - shrunk - sizes) <= 1, m.group(0)
            said += 1
    assert said, "no window table's working names a shrink"  # vacuity guard: the fixture has one
