"""The ``*`` (UX_PRINCIPLES 2): a coined word, marked where it first
prints, underlined as its marker is; a row the screen labels with a term
it marked looks the same, underlined, its ``*`` only at the first, so a
term looks one way on a screen. The first ``*``, in the scope, says
``-v`` explains it (``CUE``, ``notes.block``)."""
import re
from typing import List, Tuple

from . import glossary, style, tables


def footnote(lines: List[str]) -> Tuple[List[str], List[str]]:
    """Each marked glossary term, at its first appearance in ``lines`` (a
    table's header aside: its rows carry the mark, the residual's always),
    takes the marker (a padded line gives up one space of its padding, so
    its columns hold); never inside a line's value spans: a project or a
    tool named like a term is a value, not the term. A term spelt with
    ``_`` is found spelt with a space too, and keyed as found. The terms
    marked, in the order they first appear."""
    found = []
    for term in (glossary.printed(t) for t, e in glossary.GLOSSARY.items() if e.marked):
        word = re.compile(r"(?<![\w=*-])%s(s?)(?![\w=-])" % re.escape(term).replace("_", "[_ ]"))
        for i, line in enumerate(lines):
            spans = getattr(line, "values", ())
            m = None if getattr(line, "role", "") in (style.HEADER, style.HINT, style.NEXT, style.WARN) else next(
                (m for m in word.finditer(line) if not any(a <= m.start() < b for a, b in spans)), None)
            if m:
                found.append((i, m.start(), line[m.start():m.end() - len(m.group(1))]))
                if line[m.end():m.end() + 1] != glossary.MARKER:
                    end = m.end()
                    pad = line.find("  ", end)  # padding gives up a space: the columns hold
                    pad = len(line) if pad < 0 else pad
                    text = line[:end] + glossary.MARKER + line[end:pad] + line[pad + 1:]

                    def moved(at: int) -> int:
                        return at + (end <= at <= pad) if pad < len(line) else at + (at >= end)
                    lines[i] = style.retag(line, text, [(moved(a), moved(b)) for a, b in spans])
                break
    marked = [term for _, _, term in sorted(found)]
    if found:  # the first ``*``, in the scope, says where it is explained, where the line holds it
        i = min(found)[0]
        if "" not in lines[:i] and len(lines[i] + CUE) <= tables.WIDTH:
            lines[i] = style.retag(lines[i], lines[i] + CUE)
    return [_labelled(line, marked) for line in lines], marked


CUE = "  (*: explained by -v)"  # after the screen's first ``*``: no line of its own


def _labelled(line: str, marked: List[str]) -> str:
    """A row labelled by a term the screen marked looks as it does where
    marked: underlined, its ``*`` only at the first."""
    m = next((m for m in (re.match(r"^( {0,2})(%s)(?![\w=*-])" % re.escape(t), line) for t in marked) if m), None)
    if not m or getattr(line, "role", "") in (style.HEADER, style.HINT, style.NEXT, style.WARN):
        return line
    return style.tag(line, getattr(line, "role", ""), getattr(line, "share", None), getattr(line, "cells", ()),
                     getattr(line, "values", ()), getattr(line, "terms", ()) + (m.span(2),))
