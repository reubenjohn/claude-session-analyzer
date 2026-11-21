"""Input, read one way (UX_PRINCIPLES 1: whatever the output names is valid
input, verbatim): every dimension's value and every flag's is read by
``grammar.match``, the printed form, with or without a ``*``, or the one
form equal to it case aside; anything else (a prefix too) is refused with
the nearest, and every refusal's suggestion runs."""
import os
import re
import shlex
import subprocess
import sys

import pytest

import fixtures as fx
from sa import cli, corpus, glossary, grammar, query, schema, tables, walk

PROG = glossary.PROG
HEAD = re.compile(r"^%s( \w+)?: error: " % re.escape(PROG))


@pytest.fixture(scope="module")
def home(tmp_path_factory):
    """A HOME whose default root holds every declared value, and a
    subagent labelled with a space (its sidecar names its type)."""
    home = tmp_path_factory.mktemp("home")
    root = fx.every_corpus(home / ".claude")
    agent = next(root.rglob("agent-fake1.jsonl"))
    agent.with_suffix(".meta.json").write_text('{"agentType": "general-purpose"}', encoding="utf-8")
    return home


def run(home, *args):
    done = subprocess.run([sys.executable, "-m", "sa"] + list(args), cwd=str(fx.REPO),
                          env=dict(os.environ, HOME=str(home)), stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, universal_newlines=True)
    return done.returncode, done.stdout, done.stderr


def printed(home, dim):
    """Every value of ``dim`` as the tables print it."""
    loaded = corpus.load(home / ".claude" / "projects")
    forest = walk.forest(loaded)
    names = dict(cli.subagent_names(loaded.agent_types, forest), **cli.session_names(forest))
    return [tables.value(dim, v, names) for v in query.values(forest, dim, cli.VIEWS["context"].metric)]


def in_view(out):
    return next(line for line in out.splitlines() if line.startswith("in view"))


@pytest.mark.parametrize("dim", schema.DIMENSIONS)
def test_a_value_reads_as_printed_marked_or_case_aside_and_a_prefix_is_refused(home, dim):
    labels = printed(home, dim)
    assert labels  # vacuity guard: the corpus carries the dimension
    label = labels[0]
    code, out, err = run(home, "context", "%s=%s" % (dim, label))
    assert code == 0 and "%s=%s" % (dim, label) in in_view(out), err
    assert run(home, "context", "%s=%s%s" % (dim, label, glossary.MARKER))[1] == out  # pasted with its *
    other = label.swapcase()
    if other != label and sum(l.casefold() == other.casefold() for l in labels) == 1:
        assert run(home, "context", "%s=%s" % (dim, other))[1] == out  # case aside: the canonical value shown
    prefix = label[:-1]
    assert prefix and prefix not in labels  # vacuity guard: a prefix is no printed form
    code, out, err = run(home, "context", "%s=%s" % (dim, prefix))
    assert code == 2 and not out and len(err.splitlines()) <= 2, err
    near = re.search(r"nearest: ('[^']*'|[^;\s]+)", err).group(1)
    assert run(home, "context", *shlex.split(near))[0] == 0, err


@pytest.mark.parametrize("flag,value,form", [("--since", "ALL", "of any age"), ("--since", "7D", "last 7d"),
                                             ("--color", "NEVER", "")])
def test_a_flag_value_reads_case_aside(home, flag, value, form):
    code, out, err = run(home, "context", flag, value)
    assert code == 0 and form in out.splitlines()[0], err


ERRORS = [
    ("context", "subagent=general-purpose", "agent-fa"),   # a value with a space, unquoted
    ("context", "cause=replies", "tool=Bash"),             # a filter whose facts carry no tool
    ("context", "reason=several", "cause=tool_result"),   # each holds, never together
    ("spend", "subagent=main", "started_by=subagent_start"),         # each holds, never together
    ("context", "by", "peak,", "project"), ("context", "by", "peak", "project"),
    ("context", "by", "tool=Bash"), ("context", "by", "-v", "tool"),
    ("context", "cause== 100%"), ("context", "=Bash"), ("context", "+6 more"),
    ("spend", "by", "cause"), ("spend", "tool=Bash"), ("spend", "context"), ("context", "spend"),
    ("context", "-V"), ("context", "-vv"), ("context", "--verbose"), ("context", "--since"),
    ("context", "--root"), ("context", "--color", "sometimes"), ("context", "--since", "1.5d"),
    ("context", "--since", "0d"), ("context", "--since", "7d", "--since", "1d"),
    ("context", "--root", "/no-such-directory-" + "x" * 100),
]


@pytest.mark.parametrize("args", ERRORS, ids=" ".join)
def test_a_refusal_names_the_nearest_input_and_it_runs(home, args):
    """Exit 2, two lines, nothing typed cut; each command it prints, from
    ``python3 -m sa`` to its line's end, runs as printed (``~`` expanded,
    as the shell does)."""
    code, out, err = run(home, *args)
    assert code == 2 and not out and len(err.splitlines()) <= 2, (code, out, err)
    assert all(word in err for word in args if len(word) > 90)  # a long word typed prints whole
    lines = [HEAD.sub("", line) for line in err.splitlines()]
    commands = [shlex.split(line[line.index(PROG):])[len(PROG.split()):] for line in lines if PROG in line]
    commands += [[args[0]] + shlex.split(pin) for pin in re.findall(r"nearest: ('[^']*'|[^;\s]*=[^;\s]*)", err)]
    assert commands, err  # vacuity guard: where to go
    for words in commands:
        words = [str(home) + w[1:] if w.startswith("~/") else w for w in words]  # as the shell expands it
        assert run(home, *words)[0] == 0, (words, err)


def test_filters_echo_and_refuse_in_the_order_typed(home):
    """One story: the in-view line names the filters as typed, and a
    refusal's "the filters before it" are the ones typed before it."""
    project = printed(home, schema.PROJECT_DIM)[0]
    pins = ["%s=%s" % (schema.CAUSE_DIM, schema.AMBIGUOUS), "%s=%s" % (schema.PROJECT_DIM, project)]
    for order in (pins, pins[::-1]):
        code, out, err = run(home, "context", *order)
        assert code == 0 and in_view(out).startswith("in view where %s: " % " ".join(order)), (out, err)
    pins = ["%s=Bash" % schema.TOOL_DIM, "%s=%s" % (schema.CAUSE_DIM, schema.REPLIES)]
    for order in (pins, pins[::-1]):
        code, out, err = run(home, "context", *order)
        assert code == 2 and not out, err
        assert "no change has %s with the filters before it" % order[1] in err or (
            "no change with %s has a %s" % (order[0], order[1].split("=")[0]) in err), err


@pytest.mark.parametrize("args", [(), ("context",), ("spend", "by", grammar.FACTS["spend"]),
                                  ("context", "-v")])
def test_a_reader_that_closes_early_ends_the_screen_quietly(home, args):
    """``| head`` closing the pipe before the screen prints: no traceback,
    the exit status the screen would have had."""
    done = subprocess.Popen([sys.executable, "-m", "sa"] + list(args), cwd=str(fx.REPO),
                            env=dict(os.environ, HOME=str(home)), stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, universal_newlines=True)
    done.stdout.close()  # before the corpus is read: every write meets a closed pipe
    err = done.stderr.read()
    assert done.wait() == run(home, *args)[0] == 0 and not err, err
    assert run(home, *args)[1]  # vacuity guard: the screen prints when read


def test_a_subagent_type_alone_is_refused_as_a_type_never_a_near_miss(home):
    """Round 8: ``subagent=general-purpose`` names a type, not a value;
    the refusal says so and where the values are, and that command runs."""
    label = next(v for v in printed(home, schema.SUBAGENT_DIM) if " " in v)  # vacuity guard: a type and an id
    code, out, err = run(home, "spend", "%s=%s" % (schema.SUBAGENT_DIM, label.rsplit(" ", 1)[0]))
    assert code == 2 and not out and " is a type" in err and "nearest" not in err, err
    every = shlex.split(err.split("every %s: " % schema.SUBAGENT_DIM)[1])
    assert run(home, *every[len(PROG.split()):])[0] == 0, err
