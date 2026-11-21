"""The scope's lines under the read: the compactions read, and a fork that
inherited nothing, by reason (D-MISSING-PARENT): its parent session was
never read, or was read without the call it branched from. Either way its
copy counts as its own, and the scope says which."""
import os
import time
from pathlib import Path

import fixtures as fx
from sa import checks, corpus, glossary, grammar, paths, query, render, schema, scope, tables


def _fork(tmp_path, parent):
    """The cli corpus's main window and a fork of it whose ref names
    ``parent`` and a branch uuid no file holds."""
    ref = {"type": "fork-context-ref", "parentSessionId": parent,
           "parentLastUuid": "uuid-0999", "agentId": "agent-fake1"}
    return fx.corpus(tmp_path, {
        "proj-a/sess-0001.jsonl": fx.window_records(),
        "proj-a/sess-0001/subagents/agent-fake1.jsonl": [ref] + fx.window_records("fork-", session=fx.SESSION)})


def _scope(root):
    code, out, err = fx.run_cli("context", "--root", str(root))
    assert code == 0, err
    return fx.sections(out)[0]


def test_a_fork_whose_parent_was_read_but_not_its_branch_call_says_so(tmp_path):
    root = _fork(tmp_path, fx.SESSION)
    facts = fx.load_facts(root)[1]
    assert any(f.dims.get(schema.STARTED_BY_DIM) == schema.FORK for f in facts)  # vacuity guard
    assert query.orphan_forks(facts, facts) == (0, 1)
    assert query.orphan_forks([f for f in facts if schema.SUBAGENT_DIM in f.dims], facts) == (0, 1)  # read, not in view
    found = "1 fork whose %s: %s" % (scope.ORPHANED[1][0], scope.ORPHAN[0])
    assert _scope(root)[-1].endswith(found) and not any(scope.ORPHANED[0][0] in l for l in _scope(root))


def test_a_fork_whose_parent_session_was_never_read_is_missing_its_parent(tmp_path):
    root = _fork(tmp_path, fx.FORK_PARENT)
    facts = fx.load_facts(root)[1]
    assert fx.FORK_PARENT not in {f.dims.get(schema.SESSION_DIM) for f in facts}  # truly absent
    assert query.orphan_forks(facts, facts) == (1, 0)
    assert _scope(root)[-1].endswith("1 fork whose %s: %s" % (scope.ORPHANED[0][0], scope.ORPHAN[0]))
    # its own session's main window read is not its parent: still missing, filtered out of view or not
    assert query.orphan_forks([f for f in facts if schema.SUBAGENT_DIM in f.dims], facts) == (1, 0)


def test_the_population_line_counts_the_unpriced_compactions(tmp_path):
    root = fx.window_corpus(tmp_path)
    code, out, err = fx.run_cli("context", "--root", str(root))
    assert code == 0, err
    assert scope.COMPACTED % ("2 compactions", 1, 1) in "\n".join(fx.sections(out)[0])  # after a line, or alone
    assert scope.SUMMARY not in out and scope.SUMMARY in " ".join(fx.run_cli("context", "--root", str(root), "-v")[1].split())
    assert "\nin view: %d windows%s, " % (len(fx.W_FINALS), glossary.MARKER) in out  # marked where counted
    code, out, err = fx.run_cli("context", "--root", str(fx.cli_corpus(tmp_path / "plain")))
    assert code == 0, err
    assert "compaction" not in "\n".join(fx.sections(out)[0])  # none read: no line


def test_nothing_in_view_says_so_with_no_check_and_the_wider_read_that_runs(tmp_path):
    """Round 2: no call in what was read is said, not answered with a 0 and
    a ✓ over nothing; the next step widens ``--since`` and runs; with every
    file already read there is no wider read to offer."""
    root = str(fx.cli_corpus(tmp_path))
    old = time.time() - 3 * corpus.DAY  # every file older than the day read
    for path in Path(root).rglob("*.jsonl"):
        os.utime(str(path), (old, old))
    for args in (("context",), ("spend",), ("context", "by", schema.TOOL_DIM), ("spend", "-v")):
        code, out, err = fx.run_cli(*args, "--root", root, "--since", "1d")
        assert code == 0 and render.NOTHING in out and checks.OK not in out, out
        step = next(l for l in fx.joined(out).splitlines() if l.startswith(render.NEXT))[len(render.NEXT):].split()
        assert step[step.index("--since") + 1] == grammar.ALL, out
        code, wider, err = fx.run_cli(*step[len(glossary.PROG.split()):])
        assert code == 0 and render.NOTHING not in wider and checks.OK in wider, wider  # vacuity guard
    empty = str(fx.corpus(tmp_path / "empty", {"p/s.jsonl": [fx.user_text("u1")]}))
    out = fx.run_cli("context", "--root", empty, "--since", grammar.ALL)[1]
    assert render.NOTHING in out and render.NEXT not in out and checks.OK not in out, out


def test_the_read_line_wraps_by_one_rule_and_never_breaks_the_root(tmp_path):
    """The root shares the read's line where it fits, else takes its own,
    whole even past 100 columns (a broken path neither opens nor pastes:
    D-WHOLE-PATH); what was set aside follows it where it fits, else goes
    on the next line."""
    for name in ("p", "a-root-" + "x" * 110):
        root = fx.cli_corpus(tmp_path / name)
        out = fx.run_cli("context", "--root", str(root))[1]
        lines = out.split("\n\nin view")[0].split("\nin view")[0].splitlines()
        head = "read: 4 files %s in the last 7d (default) under " % scope.CHANGED
        at = next(i for i, l in enumerate(lines) if str(root) in l)
        assert lines[at].endswith(str(root)) or lines[at].startswith(head + str(root)) or lines[
            at].startswith("  " + str(root)), lines
        assert (at == 0) == (len(head + str(root)) <= tables.WIDTH), lines
        assert lines[at].endswith("; " + scope.CALLLESS % 1) == (len(lines[at]) <= tables.WIDTH and len(lines) == at + 1)
        assert all(len(l) <= tables.WIDTH for i, l in enumerate(lines) if i != at), lines
    assert len(str(root)) > tables.WIDTH  # vacuity guard: a root no line holds


def test_only_a_word_that_starts_with_home_prints_it_as_a_tilde(monkeypatch):
    """Round 4: the home path, or a project name encoding it, prints as
    ``~`` where a word starts with it; inside another path it is no home,
    and that path prints whole, so it pastes."""
    monkeypatch.setenv("HOME", "/nowhere/me")
    encoded = paths._encoded_home()
    assert encoded == "-nowhere-me"
    said = "no project=%s-x under /nowhere/me/a or '%s-y'" % (encoded, encoded)
    assert paths.home_text(said) == "no project=~-x under ~/a or '~-y'"  # vacuity guard: it still replaces
    inside = "/tmp/cache/%s-x and /var/nowhere/me/b" % encoded
    assert paths.home_text(inside) == inside
