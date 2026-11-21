# session-analyzer v2 — decision log history 2: rows moved verbatim out of
`DECISION_LOG.md` once `DECISION_LOG_HISTORY.md` reached its cap. Still in
force unless a later ruling amends them.

## Rulings — 2026-11-16 (moved 2026-11-16, verbatim)

Owner-approved. [M]: the mean-context proposal (Sources), measured by
`python3 -m sa.sweep` (`LOCAL SWEEP 2026-11-16T01:14Z`: 610 windows,
24,517 calls; the fork marks `LOCAL SWEEP 2026-11-16T02:29Z`: 614
windows, 24,771 calls). [O]: its `## Second opinion` (an independent
opus review, `LOCAL SWEEP 2026-11-16T01:21Z`). The purpose they serve:
were inference free, is context rotting the model's intelligence, what
causes it, how to fix it; the path is `sa context` -> `--where
peak=200K+` -> `--by session` -> `--where command=... --by fact`.

**D-MEAN-CONTEXT — the average context per call.** RULED. What a call
held (its `context_tokens`), averaged over the calls of the whole
windows in view, printed with that population: `average context per
call* N tokens, over C calls in W windows`. It replaces the `largest
single-call context` line; never phrased "added per call". A FUNCTION,
`query.mean(facts, metric)`, over the existing PEAK metric, not a new
metric on every call fact and not a `MEAN` class (the proposal's
`context_mean` and D-PEAK-NOT-MEAN are not built) [O]. A mean is one
population's: never summed nor merged; a combined population is
recomputed from its facts. (Amended by D-PER-CALL: it is the headline's
first line, and every context figure a part of it.) `query.total` refuses a PEAK metric as
`query.group` did, closing the hole [O] found. Measured: 110,119 tokens
over 24,517 calls; main 120,545, subagent 108,309 [M][O]. [O] second
opinion 2026-11-16: AGREE-WITH-CHANGE, applied.

**D-PEAK-BAND — `peak`, a window dimension.** RULED. On both kinds,
constant per window: the band of the window's largest call
`context_tokens` over its live calls. Measured, not built, to hold under
`--since`: a dropped parent makes a fork's copies live, each no larger
than the branch call its first own call exceeds (LOCAL SWEEP
2026-11-16T02:53Z: 0 of 43 windows of a 7d read differ,
`sweep.since_bands`). Declared, ASCII, shell-safe: `0-50K`, `50-100K`,
`100-200K`, `200K+` (K = 1,000; each band includes its lower edge). A
label, never a summed peak. `--by peak` and `--where peak=200K+` use the
existing grammar; `spend --where peak=` too. Basis: a window filter by
peak moves the cause table 17.7 points where the call-weighted
breakdown moves it 2.3: 49 windows peaking above 200,000 hold 5,794
calls, tool_result first (37.0%), starting_context 34.1% -> 16.4% [O]. Rows print in
the dimension's declared order, fullest first, in every view
(`schema.ORDERED`). [O] second opinion 2026-11-16: AGREE-WITH-CHANGE, applied.

**D-MISSING-PARENT — a fork without its parent is counted, not
fixed.** RULED, amended from the proposal (force-reading the parent is
not built: a deleted parent cannot be read, and the copies cannot be
told from live records without a detector [O]). A fork says so in its
own file: a `fork-context-ref` record, or an `api-request` whose
`querySource` is `agent:builtin:fork` (`windows.marked_fork`); either
labels the window `fork` with its parent absent. A fork window in view
with no `inherited` change prints a scope line per reason
(`query.orphan_forks`), each ending `: its copy counts as its own`: no
main window of its parent session (the ref's, else its own) was read,
`N fork(s) whose parent is missing`; one was, but not the branch call,
`... whose branch call is not found in its parent` (said, not hidden:
the copy then sits in the fork's starting context). An unmarked fork (a
subagent replaying a prefix only) whose parent is missing reads as
`subagent_start`, unwarned. Measured: 10 of 10
fork windows marked (api-request 9, ref 1), 10 of 10 with their parent
found, so 0 warned [M]. A replay with its parent absent is known only by
that parent: it reads as a session start, unwarned (`sa explain
replayed`). [O] second opinion 2026-11-16: AGREE-WITH-CHANGE, applied.

**Deferred.** D-HELD-WEIGHT (option B; built by the owner's ruling
D-PER-CALL below); D-INHERITED-HELD
(option C: expanding `inherited` by reference in tables, 0.60% of the
held sum [M]); copy detection for a parentless fork; D-OCCUPANCY-FILTER
(a call-level `--where`); D-PEAK-SHAPE (window-peak percentiles: they
are percentiles of the final sizes the total already sums [O]).

## Rulings — 2026-11-20, latency (owner-authorized; moved 2026-11-20, verbatim)

**D-READ-CACHE.** Every run reread every transcript (~4.6s for
`context` here, 82 files, last 7d). cProfile: `heads` ~50% (shlex
tokenized whole commands, heredocs included), JSON ~20%, the cyclic
GC rescanning the parsed records ~half the read, walk/cut/render
the rest. Three changes, no figure moved (every screen diffed, cold and
warm, against the prior code on a frozen copy of the corpus):
`heads._lex` splits text up to the first quote or escape itself and
hands shlex the rest, lazily (28,685 real commands: 0 heads differ);
`python3 -m sa` runs with the GC off; `sa/cache.py` keeps each file's
parsed lines (`marshal`, keyed by absolute path, valid at the
`(size, mtime_ns)` read; a live file is reread whole) in
`$XDG_CACHE_HOME/session-analyzer/<VERSION>`, versioned by the
reader's source and Python. The cache stops below dedup, which stays
forest-level over every run's files: a whole-forest cache would miss on
every run while a session is live. Corrupt or unwritable: a fresh read.
`SA_NO_CACHE` (tests) is no flag, no new concept. Measured interleaved,
best of 3: 7.1s before, 2.9s cold, 2.4s warm. Budget: warm read within
0.6x cold (`tests/test_cache.py`).

*Amended 2026-11-21 (owner-authorized latency round; opus concurs):* the
cache was the transcripts' size (705M of 733M, 552 files, on a 96%-full
disk). zlib REJECTED: level 1 cuts it to 241M, but a warm read is 0.72x a
fresh parse (budget 0.6x) and the write adds ~13s to a cold `--since all`.
Instead the reader sets aside the heaviest fields no stage reads
(`corpus.UNREAD`: `toolUseResult`, `attachment`, an api-request-blob's
`message`, ...) as each line parses, so fresh and cached records are equal
by construction; no module names one (`tests/test_cache.py`). 705M -> 263M
(7d: 113M -> 49M); warm `context --since all` 9.0-9.9s -> 7.4s, every
screen and the sweep byte-identical on a frozen copy. Measuring a set-aside
field takes a `json.loads` of the line, never `read_lines`.

## Rulings — 2026-11-16, the repo (phase 2) (moved 2026-11-20, verbatim)

Each DECIDED (orchestrator, by principle N; owner to review); N is
`UX_PRINCIPLES.md` "The project is a screen too".

| id | decided | by | rejected |
|---|---|---|---|
| D-REFS-LIVE | `references/` holds live docs only; the rest folded (Sources) | 2 | an `archive/` folder: git keeps them |
| D-ONE-HISTORY | one `_HISTORY`; R1-P9 as proposed left to git | 1 | concatenating both (31.6K, over the 20K cap) |
| D-BRIEF-WALK | `DESIGN_BRIEF.md` trimmed to the walk (§2), its gaps | 3 | keeping the retired engine's model |
| D-PLAN-CURRENT | `PUBLISHING_PLAN.md` rewritten to today, kept | 3 | folding into AGENTS.md (at its cap; the clean-room text cites step 1) |
| D-RESIDUAL-SCHEMA | `residual` into `schema` (a dimension's catch-all is vocabulary); dead `residual_note` deleted | 1 | `glossary` (words, not values; over 15K) |
| D-ONE-SWEEP | `sweep_mean` into `sweep`; the proposal's sum-vs-average comparisons and `expand` deleted (their rulings are built); the held identity read from `reconciliation` | 2 | two measuring modules |
| D-KEEP-MODULES | `grammar`, `notes`, `style`, `leaves` stay: one concern each, and any merge is over 15K | 2 | merging past the cap |
| D-TEST-FILES | `test_sweep_mean` into `test_sweep`; `test_docs` (caps, examples); `test_scripts` (screens, agent eval) | 1 | one file per module where that file would pass 15K |
| D-CI | `.github/workflows/ci.yml`: push/PR, Python 3.8, pytest; every corpus is a fixture, so nothing skips | 3 | a Python matrix (3.8 is the floor) |

## Rulings — 2026-11-16, release (phase 3): as phase 2

| id | decided | by | rejected |
|---|---|---|---|
| D-PIP | `pyproject.toml`; no console script: `sa` is acct's, and a 2nd name breaks printed = typed | 1 | an `sa` entry point |
| D-VERSION | `sa.__version__`; manifests match (test); `-h` prints it | 2 | `--version` (retires nothing) |
| D-CHANGELOG | `CHANGELOG.md`, 2.0.0 | 3 | GitHub notes only |
| D-README-RUNS | README leads with install; its commands run on the fixture (test) | 1 | untested |
| D-NEAREST-DECLARED | a closed-vocabulary typo names the nearest value | 1 | the list alone |
