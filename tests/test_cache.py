"""The read cache (``sa/cache.py``, D-READ-CACHE): a cached run prints
what a fresh read prints, byte for byte; a file that changed is reread; a
corrupt entry or another version's directory is a fresh read; a warm read
parses no transcript and is faster than a cold one (UX_PRINCIPLES budgets:
time to first screen); on a terminal a note says the read is under way."""
import ast
import gc
import io
import json
import os
import time
from pathlib import Path

import pytest

import corpora
import fixtures as fx
from sa import cache, cli, corpus, grammar

SPEND, CONTEXT = grammar.VIEWS
SCREENS = [[CONTEXT], [SPEND], [CONTEXT, "-v"], [SPEND, "-v"], [CONTEXT, "by", grammar.FACTS[CONTEXT]],
           [SPEND, "by", grammar.FACTS[SPEND]]]


@pytest.fixture
def cached(tmp_path, monkeypatch):
    """A fresh cache directory, the cache on."""
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg"))
    monkeypatch.delenv(cache.BYPASS, raising=False)
    return tmp_path / "xdg"


@pytest.fixture
def realistic(tmp_path):
    corpora.realistic(tmp_path / "home")
    return tmp_path / "home" / ".claude" / "projects"


def screen(root, argv, capsys, monkeypatch, bypass=False):
    """One screen's exit status and stdout, the cache bypassed or not."""
    if bypass:
        monkeypatch.setenv(cache.BYPASS, "1")
    else:
        monkeypatch.delenv(cache.BYPASS, raising=False)
    capsys.readouterr()
    code = cli.main(argv + ["--root", str(root), "--since", "all", "--color", "never"])
    return code, capsys.readouterr().out


def entries(where):
    return sorted(where.rglob("*.marshal"))


@pytest.mark.parametrize("corpus_name", ["fixture", "realistic"])
def test_cached_output_is_byte_identical(corpus_name, tmp_path, cached, capsys, monkeypatch):
    if corpus_name == "fixture":
        root = fx.cli_corpus(tmp_path / "claude", ("app", "lib"))
    else:
        corpora.realistic(tmp_path / "home")
        root = tmp_path / "home" / ".claude" / "projects"
    files = list(corpus.find_files(root))
    for argv in SCREENS:
        fresh = screen(root, argv, capsys, monkeypatch, bypass=True)
        cold = screen(root, argv, capsys, monkeypatch)
        warm = screen(root, argv, capsys, monkeypatch)
        assert fresh == cold == warm, argv
        assert fresh[1].strip()  # vacuity guard: a screen was printed
    assert len(entries(cached)) == len(files) > 1  # every file kept, so the warm runs were served


def test_the_bypass_reads_and_writes_nothing(realistic, cached, capsys, monkeypatch):
    screen(realistic, [CONTEXT], capsys, monkeypatch, bypass=True)
    assert not cached.exists()
    screen(realistic, [CONTEXT], capsys, monkeypatch)
    assert entries(cached)  # vacuity guard: without the bypass it writes
    for made in (cached / cache.NAME, cached / cache.NAME / cache.VERSION):  # transcript text: the owner's only
        assert made.stat().st_mode & 0o777 == 0o700


def test_a_modified_file_is_reread(realistic, cached, capsys, monkeypatch):
    before = screen(realistic, [SPEND, "by", grammar.FACTS[SPEND]], capsys, monkeypatch)
    path = next(p for p, _, _ in corpus.find_files(realistic))
    session = next(corpus.read_lines(path))[1]["sessionId"]
    with path.open("a", encoding="utf-8") as handle:  # a live session appends a call
        handle.write(json.dumps(fx.assistant("uuid-appended", "msg-appended", fx.usage(50000, 7), session=session)))
        handle.write("\n")
    after = screen(realistic, [SPEND, "by", grammar.FACTS[SPEND]], capsys, monkeypatch)
    assert after != before  # the appended call is counted
    assert cache.get(path) is not None  # and its entry is current again
    assert after == screen(realistic, [SPEND, "by", grammar.FACTS[SPEND]], capsys, monkeypatch, bypass=True)


def test_an_entry_read_at_another_stamp_is_stale(realistic, cached):
    path = next(p for p, _, _ in corpus.find_files(realistic))
    corpus.parse(path)
    assert cache.get(path) is not None
    stat = path.stat()
    os.utime(str(path), ns=(stat.st_atime_ns, stat.st_mtime_ns + 1))  # touched, same size
    assert cache.get(path) is None


def test_a_corrupt_entry_is_a_fresh_read(realistic, cached, capsys, monkeypatch):
    fresh = screen(realistic, [CONTEXT], capsys, monkeypatch, bypass=True)
    screen(realistic, [CONTEXT], capsys, monkeypatch)
    kept = entries(cached)
    for i, entry in enumerate(kept):  # truncated, garbage, empty, another shape
        entry.write_bytes([entry.read_bytes()[:40], b"\x00garbage", b"", cache.marshal.dumps([1, 2])][i % 4])
    assert screen(realistic, [CONTEXT], capsys, monkeypatch) == fresh
    assert len(kept) > 3 and all(cache.get(p) is not None for p, _, _ in corpus.find_files(realistic))


def test_another_versions_entries_are_removed(realistic, cached, capsys, monkeypatch):
    stale = cached / cache.NAME / "0000000000000000"
    stale.mkdir(parents=True)
    (stale / "x.marshal").write_bytes(b"old")
    screen(realistic, [CONTEXT], capsys, monkeypatch)
    assert not stale.exists() and (cached / cache.NAME / cache.VERSION).is_dir()


def test_an_entry_unread_for_keep_days_is_removed(realistic, cached, monkeypatch):
    paths = [p for p, _, _ in corpus.find_files(realistic)]
    for path in paths:
        corpus.parse(path)
    written = cache._entry(cache.directory(), paths[0])
    old, recent = [e for e in entries(cached) if e != written][:2]
    for entry, days in ((old, cache.KEEP_DAYS + 1), (recent, cache.KEEP_DAYS - 1)):
        then = time.time() - days * 86400
        os.utime(str(entry), (then, then))
    monkeypatch.setattr(cache, "_pruned", [])
    cache.put(paths[0], cache.stamp(paths[0]), corpus.parse(paths[0]))  # a run that writes prunes
    assert not old.exists() and recent.exists()
    os.utime(str(written), (then, then))
    assert cache.get(paths[0]) is not None
    assert time.time() - written.stat().st_mtime < 60  # a read keeps it


def test_an_unwritable_cache_is_a_fresh_read(realistic, tmp_path, capsys, monkeypatch):
    blocked = tmp_path / "file"
    blocked.write_text("not a directory")
    monkeypatch.setenv("XDG_CACHE_HOME", str(blocked))
    fresh = screen(realistic, [CONTEXT], capsys, monkeypatch, bypass=True)
    assert screen(realistic, [CONTEXT], capsys, monkeypatch) == fresh


def test_a_warm_read_parses_no_transcript(realistic, cached, monkeypatch):
    cold = corpus.load(realistic)
    monkeypatch.setattr(corpus, "read_lines", lambda path: pytest.fail("reread %s" % path.name))
    warm = corpus.load(realistic)
    assert warm == cold and warm.files  # vacuity guard: something was read


def _best(load, repeat=5):
    times = []
    for _ in range(repeat):
        start = time.perf_counter()
        load()
        times.append(time.perf_counter() - start)
    return min(times)


WARM_OVER_COLD = 0.6  # the budget (UX_PRINCIPLES); measured below


# What a real record carries besides what the walk reads (Claude Code 2.x), and a real
# tool result's shape: kilobytes in a list of text parts. Values are placeholders.
ENVELOPE = {"cwd": "/x/work", "version": "2.1.0", "gitBranch": "main", "userType": "external",
            "isSidechain": False, "parentUuid": None, "requestId": "req", "timestamp": "2026-11-20T00:00:00Z",
            "entrypoint": "cli", "isMeta": False, "permissionMode": "default", "slug": "x"}
RESULT = [{"type": "text", "text": "a \"b\"\tc\n" * 8 + "\u00e9", "cache_control": None, "citations": []} for _ in range(40)]


def test_a_warm_read_is_within_budget_of_a_cold_one(tmp_path, cached, monkeypatch):
    """The read's time, warm over cold, on ``realistic`` with each record
    shaped as a real one, so the parse is what is timed: the best of five
    each, the collector off as the CLI runs it."""
    root = tmp_path / "home" / ".claude" / "projects"
    corpora.realistic(tmp_path / "home")
    for path, _, _ in corpus.find_files(root):
        records = [dict(ENVELOPE, **json.loads(line)) for line in path.read_text().splitlines()]
        for record in records:
            for block in (record.get("message") or {}).get("content") or []:
                if isinstance(block, dict) and block.get("type") == "tool_result":
                    block["content"] = RESULT
        fx.write_jsonl(path, records)
    gc.disable()
    try:
        monkeypatch.setenv(cache.BYPASS, "1")
        cold = _best(lambda: corpus.load(root))
        monkeypatch.delenv(cache.BYPASS)
        corpus.load(root)
        warm = _best(lambda: corpus.load(root))
    finally:
        gc.enable()
    assert warm < WARM_OVER_COLD * cold, (warm, cold)


def test_no_module_reads_a_field_the_reader_sets_aside(tmp_path):
    """``corpus.UNREAD`` is set aside before anything (the cache included)
    sees a record, so a module that read one would read nothing: no string
    constant in the package outside ``corpus`` names one."""
    unread = {key for keys in corpus.UNREAD.values() for key in keys}
    named = set()
    for source in Path(corpus.__file__).parent.glob("*.py"):
        if source.name != "corpus.py":
            named |= {node.value for node in ast.walk(ast.parse(source.read_text()))
                      if isinstance(node, ast.Constant) and isinstance(node.value, str)}
    assert "type" in named and unread  # vacuity guard: the package's keys were collected
    assert not (unread - {"message"}) & named, unread & named  # a call's message is read; a blob's never:
    assert not (set(corpus.UNREAD) - {None}) & named  # no module names the types whose fields are set aside
    path = tmp_path / "a.jsonl"
    record = dict({key: 1 for key in unread}, type="api-request-blob", uuid="u")
    fx.write_jsonl(path, [record, dict(record, type="assistant")])
    blob, call = [data for _, data in corpus.read_lines(path)]
    assert blob == {"type": "api-request-blob", "uuid": "u"}
    assert call == {"type": "assistant", "uuid": "u", "message": 1}  # a call's message is read


class _Terminal(io.StringIO):
    def isatty(self):
        return True


@pytest.mark.parametrize("words", [["context"], ["context", "tool=Bsh"]])
def test_the_reading_note_shows_on_a_terminal_only_and_is_erased_before_anything_prints(tmp_path, monkeypatch,
                                                                                    capsys, words):
    root = fx.cli_corpus(tmp_path)
    plain = cli.main(words + ["--root", str(root)]), capsys.readouterr()
    assert bool(plain[1].err) == (words[-1] != "context")  # vacuity guard: a screen, then a refusal
    monkeypatch.setattr(cli.sys, "stderr", _Terminal())
    code = cli.main(words + ["--root", str(root)])
    shown = cli.sys.stderr.getvalue()
    assert (code, capsys.readouterr().out) == (plain[0], plain[1].out)  # stdout as captured
    note, erased = shown.split("\r", 1)
    assert note.startswith("reading ") and erased.startswith("\033[K") and erased[3:] == plain[1].err
