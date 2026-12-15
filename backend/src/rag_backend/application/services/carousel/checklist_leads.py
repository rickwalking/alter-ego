"""Checklist items from a summary slide body written as bold-lead paragraphs.

Prod carousel 8a380e59 slide 8 (2026-12): the model wrote the save checklist
in ``body`` as paragraphs that open on a bold lead ("**Plante tarefas
concorrentes de baixo custo.**" then the explanation) and left
``summary_points`` empty. The fill then split each outline key point in half
by word count and the checklist, which renders only item titles, showed
"Registre tempo gasto em" and "Use a lentidão". The leads are whole
sentences the model already wrote for this slide, so they are the items: the
lead is the title, the first sentence after it is the body. A lead longer
than the title budget is skipped, never cut into a fragment.
"""

from __future__ import annotations

import re

_PARAGRAPH_BREAK = re.compile(r"\n\s*\n|\n(?=\s*(?:\*\*|<strong>))")
_BOLD_LEAD = re.compile(
    r"^\s*(?:\*\*(?P<md>[^*]+?)\*\*|<strong>(?P<html>.+?)</strong>)\s*(?P<rest>.*)$",
    flags=re.DOTALL | re.IGNORECASE,
)
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
_TITLE_TRAILING = " .;:,"


def _first_sentence(text: str) -> str:
    clean = " ".join(text.split())
    return _SENTENCE_END.split(clean, maxsplit=1)[0].strip() if clean else ""


def _lead_pair(paragraph: str, title_limit: int) -> tuple[str, str] | None:
    match = _BOLD_LEAD.match(paragraph)
    if match is None:
        return None
    lead = " ".join((match.group("md") or match.group("html") or "").split())
    title = lead.rstrip(_TITLE_TRAILING)
    body = _first_sentence(match.group("rest"))
    if not title or not body or len(title) > title_limit:
        return None
    return title, body


def bold_lead_pairs(body: str, title_limit: int) -> tuple[tuple[str, str], ...]:
    """(lead, first following sentence) for every bold-lead paragraph of ``body``."""
    pairs = (
        _lead_pair(paragraph, title_limit)
        for paragraph in _PARAGRAPH_BREAK.split(body or "")
    )
    return tuple(pair for pair in pairs if pair is not None)


__all__ = ["bold_lead_pairs"]
