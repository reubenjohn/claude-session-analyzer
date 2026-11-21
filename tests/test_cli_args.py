"""What ``python3 -m sa`` refuses and how it narrows: every refusal is exit
status 2 with nothing on stdout, and sits beside the accepted form of the
same argument so the refusal is never vacuous."""
import os
import re
import shlex
import time

import pytest

import fixtures as fx
import fixtures_edge as fe
from sa import cli, corpus, glossary, grammar, query, schema, tables

CONTEXT = cli.VIEWS["context"]
CAUSE, TOOL = schema.CAUSE_DIM, schema.TOOL_DIM


def _answers(code, out, err):
    assert code == 0, err
    assert re.search(r"^(%s|\S+: )[1-9]" % re.escape(fx.total_line(CONTEXT.metric)), fx.headline(out))


@pytest.mark.parametrize("dim,args", [(TOOL, ("%s=Bash" % TOOL,)), (CAUSE, (grammar.BY, CAUSE))])
def test_spend_refuses_a_dimension_its_carrier_never_has(tmp_path, dim, args):
    root = fx.cli_corpus(tmp_path)
    code, out, err = fx.run_cli("spend", "--root", str(root), *args)
    assert code == 2 and not out and len(err.splitlines()) <= 2
    assert "spend's %s carry no %s" % (schema.PLURAL[schema.CALL], dim) in err
    assert "%s's %s do: %s\n" % ("context", schema.PLURAL[schema.INCREMENT], grammar.run("context", *args)) in err
    _answers(*fx.run_cli("context", "--root", str(root), *args))  # vacuity guard


@pytest.mark.parametrize("word,said", [
    ("changes", "context lists its %s: by %s" % (schema.PLURAL[schema.INCREMENT], grammar.FACTS["context"])),
    (grammar.FACTS["spend"], "context lists its %s: by %s" % (schema.PLURAL[schema.INCREMENT],
                                                              grammar.FACTS["context"])),
    ("colour", "unknown dimension 'colour'")])
def test_by_refuses_what_is_neither_the_facts_nor_a_dimension_naming_both(tmp_path, word, said):
    root = fx.cli_corpus(tmp_path)
    code, out, err = fx.run_cli("context", "--root", str(root), grammar.BY, word)
    assert code == 2 and not out and len(err.splitlines()) <= 2 and said in err
    for by in (grammar.FACTS["context"], schema.DIMENSIONS[0]):
        _answers(*fx.run_cli("context", "--root", str(root), grammar.BY, by))  # vacuity guard


def _table(out, dim):
    """The section a ``by DIM`` table heads, header to blank line, its
    terms' markers aside (a term is marked where it first prints)."""
    table = next(s for s in out.split("\n\n") if s.startswith("%s %s  " % (grammar.BY, dim)))
    return re.sub(r" +", " ", table.replace(glossary.MARKER, ""))


def test_by_a_list_prints_each_table_in_order_as_by_alone_does(tmp_path):
    """``by DIM,DIM`` prints those tables one after another, in the order
    given, each as ``by DIM`` alone prints it; a repeated ``by`` is the same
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
        once = [k for k, line in enumerate(alone) if line.startswith((schema.SHRINK + " ", tables.TOTAL_LABEL))]
        assert len(once) >= 2  # vacuity guard: the shrink row and the = average call, on their own
        gloss = [k + 1 for k in once if alone[k + 1:k + 2] and alone[k + 1].startswith(" ")]
        assert _table(out, dim).splitlines() == [line for k, line in enumerate(alone)
                                                 if not i or k not in once + gloss]
    assert fx.run_cli("context", "--root", root, grammar.BY, dims[0], grammar.BY, dims[1])[1] == out
    for listed in (dims[0] + "," + grammar.FACTS["context"], grammar.FACTS["context"] + "," + dims[0]):
        code, said, err = fx.run_cli("context", "--root", root, grammar.BY, listed)
        assert code == 2 and not said and len(err.splitlines()) <= 2
        assert "%s %s" % (grammar.BY, grammar.FACTS["context"]) in err


def test_unknown_dimension_is_refused(tmp_path):
    root = fx.cli_corpus(tmp_path)
    code, out, err = fx.run_cli("context", "--root", str(root), "colour=red")
    assert code == 2 and not out and "unknown dimension" in err


@pytest.mark.parametrize("dim,value", [(dim, value) for dim in sorted(schema.VOCABULARY)
                                       for value in schema.VOCABULARY[dim]])
def test_unknown_value_of_a_closed_vocabulary_dimension_is_refused(tmp_path, dim, value):
    """Every declared value is accepted (the fixture carries each one), and
    the undeclared one beside it is refused naming the vocabulary. Every
    parent is kept, so inherited mass is counted in its parent: the drill
    is held by the fork's calls (D-PER-CALL), so it is no zero either."""
    root = fx.every_corpus(tmp_path)
    code, out, err = fx.run_cli("context", "--root", str(root), "%s=bogus" % dim)
    assert code == 2 and not out
    assert "unknown %s 'bogus'\nevery %s: %s\n" % (dim, dim, grammar.run("context", grammar.BY, dim)) in err
    near = value[:-1] + "#"  # one character off: no prefix of a declared value, nearest to this one
    code, out, err = fx.run_cli("context", "--root", str(root), "%s=%s" % (dim, near))
    assert code == 2 and not out and len(err.splitlines()) == 2, err
    assert "unknown %s %r; nearest: %s=%s;" % (dim, near, dim, value) in err.replace("\n", "; ")  # fit may wrap
    code, out, err = fx.run_cli("context", "--root", str(root), "%s=%s" % (dim, value))
    assert code == 0, err  # vacuity guard
    lead = re.escape(fx.total_line(CONTEXT.metric)) if dim in schema.WINDOW_DIMENSIONS else r"%s\*?: " % value
    assert re.search(r"^%s-?[1-9]" % lead, fx.headline(out))  # a drill names its pin; shrink's is negative


@pytest.mark.parametrize("bogus,message,good", [
    (["%s=Bassh" % TOOL], "no change has %s=Bassh; nearest: %s=Bash\nevery %s: %s" % (
        TOOL, TOOL, TOOL, grammar.run("context", grammar.BY, TOOL)), ["%s=Bash" % TOOL]),
    (["%s=proj-c" % schema.PROJECT_DIM], "no change has %s=proj-c; nearest: %s=proj-b" % (
        schema.PROJECT_DIM, schema.PROJECT_DIM), ["%s=proj-a" % schema.PROJECT_DIM]),
    # Narrowed pair by pair: project b has no agent window, project a has one.
    (["%s=proj-b" % schema.PROJECT_DIM, "%s=agent-fake1" % schema.SUBAGENT_DIM],
     "no %s with %s=proj-b has a %s\nevery %s with %s=agent-fake1: %s" % (
         schema.PLURAL[schema.INCREMENT][:-1], schema.PROJECT_DIM, schema.SUBAGENT_DIM, schema.PROJECT_DIM,
         schema.SUBAGENT_DIM, grammar.run("context", grammar.BY, schema.PROJECT_DIM, "subagent=agent-fake1")),
     ["%s=proj-a" % schema.PROJECT_DIM, "%s=agent-fake1" % schema.SUBAGENT_DIM]),
])
def test_a_value_no_fact_carries_is_refused_naming_the_values_present(tmp_path, bogus, message, good):
    """An open-vocabulary filter that matches nothing is the same confident
    zero as a misspelt cause; the data's values, by mass, are the vocabulary."""
    assert not {pair.split("=")[0] for pair in bogus} & set(schema.VOCABULARY)
    root = fx.cli_corpus(tmp_path)
    code, out, err = fx.run_cli("context", "--root", str(root), *bogus)
    assert code == 2 and not out and len(err.splitlines()) <= 2
    assert message + "\n" in err or message in err.replace("\n", "; ", 1)  # a long one: its tail, line 2
    _answers(*fx.run_cli("context", "--root", str(root), *good))  # vacuity guard


def test_a_declared_value_no_fact_carries_is_refused_naming_one_that_does(tmp_path):
    """The batched corpus books one ambiguous increment, a several: the
    other declared reasons are present in no fact, a filter that would
    print a confident zero, so it is refused like any value no fact carries
    (AGENTS: exit 2, naming the nearest), and the nearest runs."""
    root = fe.batched_corpus(tmp_path)
    facts = fx.load_facts(root)[1]
    absent = [r for r in schema.REASONS if not query.select(facts, [(schema.REASON_DIM, r)])]
    assert absent and len(absent) < len(schema.REASONS)  # vacuity guard: one is carried
    for reason in absent:
        code, out, err = fx.run_cli("context", "--root", str(root), "%s=%s" % (schema.REASON_DIM, reason))
        assert code == 2 and not out and "no change has %s=%s" % (schema.REASON_DIM, reason) in err, err
        near = re.search(r"nearest: ([^;\s]+)", err).group(1)
        _answers(*fx.run_cli("context", "--root", str(root), near))
    code, out, err = fx.run_cli("context", "--root", str(root), "%s=bogus" % schema.REASON_DIM)
    assert code == 2 and not out and "unknown %s" % schema.REASON_DIM in err  # a typo: unknown


def test_root_must_be_an_existing_directory_of_project_directories(tmp_path):
    """A mistyped root is a refusal, never a zero headline: no directory, a
    directory with no transcript, or one holding transcripts itself (a
    project's own: its sessions would print as projects), each naming what
    --root takes, the last with the nearest that runs: its parent, filtered
    to it. An empty population is only reached through ``--since``."""
    root = fx.cli_corpus(tmp_path)
    for typo in (root.parent / "typo", root / "proj-a" / "sess-0001.jsonl"):
        code, out, err = fx.run_cli("context", "--root", str(typo))
        assert code == 2 and not out and "no such directory: " in err and str(typo) in err  # whole
        assert len(err.splitlines()) == 2
    (tmp_path / "bare").mkdir()
    code, out, err = fx.run_cli("context", "--root", str(tmp_path / "bare"))
    assert code == 2 and not out and "no transcript (.jsonl)" in err and len(err.splitlines()) == 2, err
    code, out, err = fx.run_cli("context", "--root", str(root / "proj-a"), "--since", "1d")
    assert code == 2 and not out and len(err.splitlines()) == 2, err
    near = shlex.split(err.splitlines()[1][len("e.g. " + glossary.PROG + " "):])
    near += [] if "--root" in near else ["--root", str(root)]  # a long root: ``refusal.fit`` leaves it out
    assert near == ["context", "%s=proj-a" % schema.PROJECT_DIM, "--since", "1d", "--root", str(root)], err
    _answers(*fx.run_cli(*near))


def test_since_selects_files_by_mtime_whole_days_or_all(tmp_path):
    """``--since`` reads ``Nd`` (whole days, N >= 1) or ``all``, case aside;
    a day count that keeps no file is an empty read, said so, never a
    figure; ``0d`` is refused with its nearest, as a repeated flag is."""
    root = fx.cli_corpus(tmp_path)
    code, out, err = fx.run_cli("context", "--root", str(root), "--since", "1D")
    assert code == 0, err
    assert "read: 4 files from the last 1d under " in fx.joined(out) and "\nin view: 3 windows*, " in out
    old = time.time() - 3 * corpus.DAY
    for path in root.rglob("*.jsonl"):
        os.utime(str(path), (old, old))
    code, out, err = fx.run_cli("context", "--root", str(root), "--since", "1d")
    assert code == 0, err
    assert "read: 0 files from the last 1d under " in fx.joined(out) and "\nin view: 0 windows, 0 changes" in out
    for bad, near in (("0d", "--since 1d"), ("1.5d", "--since 30d"), ("-1d", "--since 30d"), ("7", "--since 30d")):
        code, out, err = fx.run_cli("context", "--root", str(root), "--since=" + bad)
        assert code == 2 and not out and err.splitlines()[-1] == "e.g. %s context %s" % (glossary.PROG, near), err
    code, out, err = fx.run_cli("context", "--root", str(root), "--since", "7d", "--since", "1d")
    assert code == 2 and not out and "--since is given twice" in err
    assert "read: 4 files of any age" in fx.joined(fx.run_cli("context", "--root", str(root), "--since", "ALL")[1])


def test_since_excludes_a_parent_before_dedup_so_its_continuation_owns_the_replayed_prefix(tmp_path):
    """Dedup runs over the kept files only: once the parent is too old, the
    continuation's replayed prefix is live and its window is booked from its
    first record (occupancy 1,000), not from its first unshared one (1,500,
    of which 1,300 inherited)."""
    original = fx.stamped(fx.window_records(), 0)  # runs longest, so it owns the shared prefix
    continuation = fx.stamped(fx.window_records()[:5], 0) + fx.stamped(fx.window_records("c-")[5:10], 5)
    root = fx.corpus(tmp_path, {"proj-a/sess-0001.jsonl": original, "proj-a/sess-0002.jsonl": continuation})
    args = ("context", "--root", str(root), "--since", "1d", "%s=%s" % (CAUSE, schema.STARTING_CONTEXT),
            "by", "change")
    headline, kept = ", over %s in %s", "in view where %s=%s: %%s in %%s" % (CAUSE, schema.STARTING_CONTEXT)
    first, second = "sess-0001.jsonl", "sess-0002.jsonl"  # under the directory they share, named once

    def heads(out):  # each starting context's raw tokens (the leaves' second column) under its file
        found, file = [], None
        for line in out.splitlines():
            if re.match(r"^\S+\.jsonl  ", line):
                file = line.split()[0].rsplit("/", 1)[-1]
            elif fx.LEAF.match(line):
                found.append((int(line.split()[1].replace(",", "")), file))
        return sorted(found)
    code, out, err = fx.run_cli(*args)  # vacuity guard: both kept, the prefix is duplicate
    assert code == 0, err
    # 200: the continuation's head less what it inherited (1,300, in its inherited change)
    assert heads(out) == [(200, second), (1000, first)]
    assert "%s=%s" % (schema.STARTED_BY_DIM, schema.REPLAYED) in out  # the continuation's window header
    assert headline % ("10 calls", "2 windows") in fx.headline(out) and kept % ("2 changes", "2 windows") in out.replace("*", "")
    assert sorted(fx.listed(out)) == ["%s/proj-a/%s" % (root, f) for f in (first, second)]
    assert "read: 2 files from the last 1d under " in fx.joined(out) and "; 5 duplicates counted once\n" in fx.joined(out)
    stale = time.time() - 2 * corpus.DAY
    os.utime(root / "proj-a" / "sess-0001.jsonl", (stale, stale))
    code, out, err = fx.run_cli(*args)
    assert code == 0, err
    assert heads(out) == [(1000, second)]  # booked from its first record now
    assert headline % ("5 calls", "1 window") in fx.headline(out) and kept % ("1 change", "1 window") in out.replace("*", "")
    assert "read: 1 file from the last 1d under %s\n" % root in fx.joined(out)  # nothing set aside: nothing said
    facts = fx.load_facts(root, 1)[1]
    assert {f.dims[schema.STARTED_BY_DIM] for f in facts} == {schema.SESSION_START}


@pytest.mark.parametrize("old,new", [(("--where", "%s=Bash" % TOOL), ("%s=Bash" % TOOL,)),
                                     (("--by", TOOL), (grammar.BY, TOOL)), (("--limit", "1"), ())])
def test_a_retired_flag_is_refused_naming_what_replaced_it(tmp_path, old, new):
    """UX_PRINCIPLES 1: a mistake answers with the nearest valid input."""
    root = fx.cli_corpus(tmp_path)
    code, out, err = fx.run_cli("context", "--root", str(root), *old)
    assert code == 2 and not out and len(err.splitlines()) <= 2
    assert "%s is retired: %s" % (old[0], grammar.RETIRED[old[0]]) in err
    _answers(*fx.run_cli("context", "--root", str(root), *new))  # vacuity guard: its replacement runs
