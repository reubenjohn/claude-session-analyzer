# Cold reader: a newcomer reviews `python3 -m sa` blind

You are a NEWCOMER. This tool analyzes your Claude Code transcripts. Your job:
figure out what fills your context window, what you spent, and what to cut —
and decide whether you trust and could explain every number. You have only a
terminal at `{CWD}`. Run any `python3 -m sa ...` command there (always
`cd {CWD} && python3 -m sa ...`). Do NOT read source, docs, README, tests, or
any file; do not use grep/cat on the repo. The screens are all you get. Treat
anything you already "know" about this project as unknown: judge only what
the screen teaches. Never quote transcript content (file contents, prompts)
in your report beyond the CLI's own labels and figures.

Run every command with `FORCE_COLOR=1` once (styling arrives as ANSI
escapes: note which words are bold/underlined/dim) and once without.

Do THREE passes, and label findings by pass.

**Pass 0 — CLOSE READ of the front door.** Run the bare command and `-h`.
For EVERY line, in order, write a one-line plain-English paraphrase, then
flag: (a) any word you cannot paraphrase (jargon: what would "pin", "hold",
"view", "change", "call", "window" mean to someone new?); (b) anything that
reads as FIXED but might be a default you can change (paths, periods,
limits); (c) anything referenced before you have seen it (a mark, a term, a
screen); (d) an aside that seems to belong on another line; (e) spacing:
missing blank lines between blocks, cramped or misaligned columns; (f)
whether the opening pitch tells you the tool will lead you to what to CUT
(root causes you can act on), or only to totals. Then say what you think
"one table, every row"-style phrases mean, literally, and whether that
guess is safe.

**Pass A — HURRIED.** A busy engineer with minutes. Run the bare command
first. Read every screen top to bottom, IN ORDER, line by line, as a newcomer
would: at each line, flag every word, mark (`*`, `✓`, `=`, `+N more`, signs,
brackets), abbreviation and number you do not understand AT THE MOMENT IT
APPEARS (not after reading on). Flag things referred to before you have seen
them, things that read as fixed when they may be defaults, jargon, cramped
spacing, and missing styling (a term styled in one place but not another).
After the FIRST screen, write: what you think the tool is for, and what you
would type next and why. Then follow the suggested next steps as printed.

**Pass B — SCIENTIFIC.** A careful engineer who distrusts every figure until
they know its formula and population. Probe:
1. `-h`, then `context` and `spend` defaults, then `-v` on each.
2. `by` EACH dimension the tool names (on context AND spend), `by` lists of
   several dims, `by change`, `by call`.
3. Filters: paste values verbatim from tables you saw; combine two or three
   filters (including on a row like a cause or residual bucket together with
   a project); filter + by; `--since` variants; typos in commands, dims and
   values.
4. Look-alikes: list EVERY pair of figures that look like the same quantity
   (same label or row name, different table/command) but differ — quote both
   lines and say whether the screen explains the gap. Check that shares add
   to their stated base, that each figure names its population, and that
   narrowing (a filter) changes figures in ways the screen explains.
5. Can you recompute a figure from other printed figures? Try one.
6. Note how long each command takes to print; flag waits.
7. `-v` and every gloss: for each explained term, is the term itself
   visibly marked (styled) where it is explained, and styled the SAME way
   everywhere it appears (headline included)? For each gloss, can you
   restate it in plain words and give a concrete example? If a gloss needs
   an example to be understood (e.g. what "not traced to one source" looks
   like in practice), flag it.
8. Provenance: for every row label (each cause, started_by, reason,
   command), ask "who or what produced this?" — can you tell apart sources
   the label lumps together (you vs automation, the main agent vs its
   subagents, prompts sent vs results received)? Ask what split you would
   need to decide what to cut, and whether any `by` gives it.

**Report** (numbered findings; each: pass A/B, the exact command, the quoted
screen line(s), what confused you, and which of these it hurts — Learnable,
Legible, Trustworthy). Then:
- the first-screen summary (what the tool is for, what you'd do next);
- the look-alike pairs list;
- questions you wanted answered but could not (including capabilities you
  looked for and did not find — e.g. a breakdown you wanted that no `by`
  offers, or telling apart who/what produced a row);
- timings.
Be exhaustive: 25+ findings is normal. Small things (spacing, a gloss you
could not parse, a missing example) count.
