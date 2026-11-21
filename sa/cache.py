"""A transcript file's parsed lines, kept between runs: the parse is the
read's cost, and most files have not changed since the last run.

The unit is ONE FILE's ``corpus.read_lines`` output (its physical line
numbers, its parsed objects, its skipped-line count), never anything
downstream of dedup: dedup, the window cut and the walk are forest-level
and rerun over every kept file on every run, so a cached run prints what a
fresh read prints, byte for byte (``tests/test_cache.py``).

An entry is keyed by the file's absolute path and is valid only while the
file's ``(size, mtime_ns)`` are the ones it was read at: a live session
appends, so it is reread whole. The directory is
``$XDG_CACHE_HOME/session-analyzer`` (``~/.cache`` when unset), one
subdirectory per ``VERSION``, a hash of the reader's source and the
Python whose ``marshal`` format the entries are written in, so a change to
either starts an empty one (the others are removed). An entry no run has
read for ``KEEP_DAYS`` is removed (a deleted transcript's copy, a file
past every ``--since``): the cache holds what was recently read. An
entry that cannot be read, decoded or written is a fresh read, silently:
the cache can only
make a run faster, never change or fail one. ``SA_NO_CACHE`` set to
anything non-empty bypasses it (tests; a suspect cache), reading and
writing nothing.

The cache holds transcript content, so it lives outside any repository,
mode 0700, under the user's own cache directory. ``marshal`` because the
values are JSON's (dict, list, str, int, float, bool, None), which it
round-trips exactly and loads about three times faster than ``json``.
"""
import hashlib
import marshal
import os
import shutil
import sys
import time
from pathlib import Path
from typing import List, Optional, Tuple

Lines = List[Tuple[int, dict]]
Parsed = Tuple[Lines, int]  # the lines that parsed to an object, and the skipped count

NAME = "session-analyzer"
BYPASS = "SA_NO_CACHE"
KEEP_DAYS = 30
_pruned = []  # this process has pruned the directory


def _version() -> str:
    """The reader's source (``corpus`` and this module) and the running
    Python: what an entry's bytes depend on."""
    digest = hashlib.sha256(("%s %d" % (sys.version, marshal.version)).encode())
    for module in ("corpus.py", "cache.py"):
        digest.update((Path(__file__).parent / module).read_bytes())
    return digest.hexdigest()[:16]


VERSION = _version()


def directory() -> Optional[Path]:
    """This version's cache directory, or None when bypassed."""
    if os.environ.get(BYPASS):
        return None
    base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    return Path(base) / NAME / VERSION


def _entry(where: Path, path: Path) -> Path:
    return where / (hashlib.sha256(os.path.abspath(str(path)).encode()).hexdigest()[:32] + ".marshal")


def stamp(path: Path) -> Tuple[int, int]:
    stat = path.stat()
    return stat.st_size, stat.st_mtime_ns


def get(path: Path) -> Optional[Parsed]:
    """The file's parsed lines as last read, or None: bypassed, never read,
    changed since, or an entry that does not decode."""
    where = directory()
    if where is None:
        return None
    try:
        read_at, lines, skipped = marshal.loads(_entry(where, path).read_bytes())
        if tuple(read_at) != stamp(path):
            return None
        os.utime(str(_entry(where, path)))  # read: kept another KEEP_DAYS
        return lines, skipped
    except Exception:  # missing, unreadable, truncated, another shape: a fresh read
        return None


def put(path: Path, read_at: Tuple[int, int], parsed: Parsed) -> None:
    """Keep a file's parsed lines, read at ``read_at`` (taken before the
    read, so a file that grew during it is reread next time). Written to a
    temporary name and renamed, so a reader never sees half an entry."""
    where = directory()
    if where is None:
        return
    try:
        if not where.is_dir():
            where.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            where.mkdir(exist_ok=True, mode=0o700)
            for old in where.parent.iterdir():  # entries another version wrote
                if old.name != VERSION:
                    shutil.rmtree(str(old), ignore_errors=True)
        if not _pruned:
            _pruned.append(True)
            stale = time.time() - KEEP_DAYS * 86400
            for old in where.iterdir():
                if old.stat().st_mtime < stale:
                    old.unlink()
        entry = _entry(where, path)
        temporary = entry.with_suffix(".%d.tmp" % os.getpid())
        try:
            temporary.write_bytes(marshal.dumps((read_at, parsed[0], parsed[1])))
            os.replace(str(temporary), str(entry))
        finally:
            if temporary.exists():
                temporary.unlink()
    except Exception:  # a full disk, a read-only home: the run stands without it
        pass
