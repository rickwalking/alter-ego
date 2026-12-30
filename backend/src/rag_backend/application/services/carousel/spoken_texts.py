"""The texts of a slide draft as the persona's agent reads them and says them again."""

from __future__ import annotations

import json
from collections.abc import Mapping

from rag_backend.domain.constants.carousel_workflow import SLIDE_DRAFT_TEXT_KEY
from rag_backend.domain.copy_sanitize import sanitize_model_copy

BODY, POINTS, TITLE = "body", "points", "title"
SUMMARY_POINTS = "summary_points"
_POINT_TEXTS = (TITLE, BODY)
_HEADING = "heading"
_TITLE_END = ".;:, "
Draft = dict[str, object]


def points_of(draft: Mapping[str, object]) -> list[Draft]:
    """The points the draft shows, each on its own."""
    raw = draft.get(SUMMARY_POINTS)
    given = raw if isinstance(raw, list) else []
    return [dict(each) for each in given if isinstance(each, Mapping)]


def texts_json(draft: Mapping[str, object]) -> str:
    """The texts of the draft as the JSON the model answers with."""
    points = [
        {name: str(point.get(name) or "") for name in _POINT_TEXTS}
        for point in points_of(draft)
    ]
    body = str(draft.get(SLIDE_DRAFT_TEXT_KEY) or "")
    return json.dumps({BODY: body, POINTS: points}, ensure_ascii=False)


def texts_of(draft: Mapping[str, object]) -> Draft:
    """The visible texts of the draft, under the names a slide shows them with."""
    return {
        _HEADING: draft.get(TITLE),
        BODY: draft.get(SLIDE_DRAFT_TEXT_KEY),
        SUMMARY_POINTS: points_of(draft),
    }


def clean_text(value: object) -> str:
    """The text as it may be shown; empty when it is no text."""
    return sanitize_model_copy(value).strip() if isinstance(value, str) else ""


def said_points(draft: Draft, answered: object) -> list[Draft] | None:
    """The points with their new texts; None when they are not the same ones."""
    points = points_of(draft)
    given = answered if isinstance(answered, list) else []
    if len(points) != len(given):
        return None
    said = [_said_point(*pair) for pair in zip(points, given, strict=True)]
    whole = [each for each in said if each is not None]
    return whole if len(whole) == len(points) else None


def _said_point(point: Draft, new: object) -> Draft | None:
    """The point with its new title and body; None when one of them is missing."""
    given = new if isinstance(new, dict) else {}
    texts = {name: clean_text(given.get(name)) for name in _POINT_TEXTS}
    texts[TITLE] = texts[TITLE].rstrip(_TITLE_END)
    return {**point, **texts} if all(texts.values()) else None


__all__ = [
    "BODY",
    "POINTS",
    "SUMMARY_POINTS",
    "TITLE",
    "Draft",
    "clean_text",
    "points_of",
    "said_points",
    "texts_json",
    "texts_of",
]
