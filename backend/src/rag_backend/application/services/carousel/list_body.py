"""Points a writer put into the main text of a list slide.

A summary or closing slide draws its points under a short lead-in. Written into the main
text, as paragraphs under small titles or as "title | text" lines, they were said twice:
once there, once in the list made from the outline. They are the writer's own points, so
they become the list and what introduces them stays.

Pure: no DB, no LLM.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass

from rag_backend.application.services.carousel.editorial_distribution_constants import (
    SLIDE_DRAFT_TEXT_KEY,
)
from rag_backend.application.services.carousel.localized_slide_builder import (
    PRESENTATION_PT_KEY,
)
from rag_backend.application.services.carousel.malformed_draft_normalizer import (
    normalize_slide_draft,
)
from rag_backend.application.services.carousel.owner_autofix_paths import (
    complete_items,
)
from rag_backend.application.services.carousel.promised_points import (
    with_true_counts,
)
from rag_backend.domain.constants.carousel import (
    SLIDE_TYPE_CLOSING,
    SLIDE_TYPE_SUMMARY,
)
from rag_backend.domain.constants.carousel_autofix import (
    FILL_MAX_ITEMS,
    FILL_MIN_ITEMS,
)
from rag_backend.domain.constants.carousel_presentation import LUCIDE_ICON_ALLOWLIST

_LIST_OF_TYPE = {SLIDE_TYPE_SUMMARY: "summary_points", SLIDE_TYPE_CLOSING: "actions"}
_SLIDE_TYPE = "slide_type"
_ICONS = tuple(sorted(LUCIDE_ICON_ALLOWLIST))
_TITLE_CHARS = 60
_BLOCK_BREAK = re.compile(r"\n\s*\n|\n(?=\s*(?:\*\*|<strong>))")
_MARKS = re.compile(r"\*\*|</?strong>", re.IGNORECASE)
_BOLD_LEAD = re.compile(
    r"\s*(?:\*\*(?P<md>[^*]+)\*\*|<strong>(?P<html>.+?)</strong>)(?P<rest>.*)",
    re.DOTALL | re.IGNORECASE,
)
_LINE_POINT = re.compile(
    r"\s*(?:[-*•]|\d{1,2}[.)])?\s*(?P<title>[^|\n]+?)\s\|\s(?P<text>[^|\n]+)"
)
_MARKED_POINT = re.compile(
    r"\s*(?:[-•]|\d{1,2}[.)])\s+(?P<title>[^:\n]+?):\s(?P<text>[^\n]+)"
)
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
_SENTENCE_MARKS = (".", "!", "?", ":", "…")
_TITLE_END = " .;:,"

_Point = tuple[str, str]


@dataclass(frozen=True)
class ListBody:
    """What introduces the points, and the points as (title, sentence)."""

    lead_in: str
    points: tuple[_Point, ...]


def _bare(text: str) -> str:
    return " ".join(_MARKS.sub("", text).split())


def _point(title: str, text: str) -> _Point | None:
    """The point of a short title and the first sentence under it."""
    name = _bare(title).rstrip(_TITLE_END)
    sentence = _SENTENCE_END.split(_bare(text), maxsplit=1)[0]
    if not name or not sentence or len(name) > _TITLE_CHARS:
        return None
    return name, sentence


def _is_title(text: str) -> bool:
    """A short line that is no sentence, or is wholly in bold."""
    words = _bare(text)
    if not words or "\n" in text.strip() or len(words) > _TITLE_CHARS:
        return False
    bold = _BOLD_LEAD.fullmatch(text.strip())
    whole = bold is not None and not bold["rest"].strip()
    return whole or not words.endswith(_SENTENCE_MARKS)


def _block_point(block: str) -> _Point | None:
    """The point of one paragraph: a bold lead, or a title line above its text."""
    bold = _BOLD_LEAD.fullmatch(block)
    if bold is not None:
        return _point(bold["md"] or bold["html"], bold["rest"])
    first, _, rest = block.strip().partition("\n")
    return _point(first, rest) if rest.strip() and _is_title(first) else None


def _from_lines(body: str) -> ListBody:
    """Points written one on a line, between a title and a text."""
    lead: list[str] = []
    points: list[_Point] = []
    for line in body.splitlines():
        match = _LINE_POINT.fullmatch(line) or _MARKED_POINT.fullmatch(line)
        point = _point(match["title"], match["text"]) if match else None
        if point is None:
            lead.append(line)
        else:
            points.append(point)
    return ListBody("\n".join(lead).strip(), tuple(points))


def _from_blocks(body: str) -> ListBody:
    """Points written as paragraphs, each under a title of its own."""
    blocks = [block for block in _BLOCK_BREAK.split(body) if block.strip()]
    lead: list[str] = []
    points: list[_Point] = []
    at = 0
    while at < len(blocks):
        block, after = blocks[at], blocks[at + 1] if at + 1 < len(blocks) else ""
        point, used = _block_point(block), 1
        if point is None and _is_title(block) and after and not _is_title(after):
            point = None if _block_point(after) else _point(block, after)
            used = 1 if point is None else 2
        if point is not None:
            points.append(point)
        elif not _is_title(block) or _bare(block).endswith(_SENTENCE_MARKS):
            lead.append(block.strip())
        at += used
    return ListBody("\n\n".join(lead), tuple(points))


def read_list_body(body: str) -> ListBody | None:
    """The lead-in and the points of ``body``; None when it holds no list."""
    for found in (_from_lines(body), _from_blocks(body)):
        if len(found.points) >= FILL_MIN_ITEMS:
            return found
    return None


def with_points_of_body(draft: Mapping[str, object]) -> dict[str, object]:
    """A fresh draft whose points are in its list and not in its main text.

    Points the writer also returned as a list win over the ones in the text.
    """
    name = _LIST_OF_TYPE.get(str(draft.get(_SLIDE_TYPE) or ""))
    text = draft.get(SLIDE_DRAFT_TEXT_KEY)
    if name is None or PRESENTATION_PT_KEY in draft or not isinstance(text, str):
        return dict(draft)
    found = read_list_body(text)
    if found is None:
        return dict(draft)
    settled = {**draft, SLIDE_DRAFT_TEXT_KEY: found.lead_in}
    if complete_items(draft, name) < FILL_MIN_ITEMS:
        settled[name] = [
            {"icon_name": _ICONS[at % len(_ICONS)], "title": title, "body": sentence}
            for at, (title, sentence) in enumerate(found.points[:FILL_MAX_ITEMS])
        ]
    return settled


def fresh_draft(written: dict[str, object]) -> dict[str, object]:
    """What the writer answered for a slide, as the draft of that slide.

    Its title was written before its points, so the number in it is settled here.
    """
    return with_true_counts(with_points_of_body(normalize_slide_draft(written)))


__all__ = ["ListBody", "fresh_draft", "read_list_body", "with_points_of_body"]
