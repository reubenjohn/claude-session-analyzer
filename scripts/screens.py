"""Print the screens an audit reads, in one pass: each invocation as
``===== $ python3 -m sa ARGS``, its output (stdout, then stderr) and
``[exit N]``. The list covers the front door, help, both default screens, a
filter, a table, a window table, two tables, the facts, ``-v`` and four
refusals (``--since 0d`` keeps its own ``--since``); last,
every line past the 100-column budget, with its screen (none: ``0 lines``).

    python3 scripts/screens.py                  # ~/.claude/projects, the last 7 days
    python3 scripts/screens.py --root DIR       # any transcripts directory
    python3 scripts/screens.py --since all      # passed through, like --root

Stdlib only; ``tests/test_scripts.py`` runs it on the fixture."""
import subprocess
import sys
from pathlib import Path
from typing import List, Sequence

REPO = Path(__file__).resolve().parents[1]
WIDTH = 100  # the line budget (UX_PRINCIPLES)
# Each screen's words; the front door and help take no --root.
SCREENS = ([], ["-h"])
READS = (["context"], ["spend"], ["context", "tool=Bash"], ["context", "by", "tool"], ["context", "by", "peak"],
         ["context", "by", "peak,project"], ["context", "by", "change", "cause=ambiguous"], ["context", "-v"],
         ["spend", "-v"], ["spend", "by", "call", "-v"], ["contxt"], ["context", "tool=Bsh"], ["context", "by", "tol"],
         ["context", "--since", "0d"])


def screen(words: Sequence[str]) -> List[str]:
    done = subprocess.run([sys.executable, "-m", "sa"] + list(words), cwd=str(REPO),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
    out = (done.stdout + done.stderr).rstrip("\n")
    return ["===== $ python3 -m sa " + " ".join(words), out, "[exit %d]" % done.returncode]


def main(argv: Sequence[str]) -> int:
    passed = list(argv)  # --root DIR, --since N: every reading screen gets them
    lines = []
    for words in SCREENS:
        lines += screen(words)
    rooted = passed[passed.index("--root"):passed.index("--root") + 2] if "--root" in passed else []
    for words in READS:  # a screen naming its own --since keeps it (given twice is a refusal), and --root
        lines += screen(list(words) + (rooted if "--since" in words else passed))
    head, wide = "", []
    for line in "\n".join(lines).splitlines():
        head = line if line.startswith("===== $ ") else head
        wide += ["%s\n  %d: %s" % (head[8:], len(line), line)] if len(line) > WIDTH and line != head else []
    print("\n".join(lines + ["===== %d lines over %d columns" % (len(wide), WIDTH)] + wide))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
