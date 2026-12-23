"""The summary points a model wrote for its slide."""

from __future__ import annotations

from rag_backend.agents.input_sanitizer import sanitize_display_input
from rag_backend.domain.constants.carousel_presentation import (
    LUCIDE_ICON_ALLOWLIST,
    MIN_SUMMARY_POINTS,
)
from rag_backend.infrastructure.llm.json_utils import extract_json

SUMMARY_POINTS_KEY = "summary_points"
_ICON = "icon_name"
_TITLE = "title"
_BODY = "body"
_TITLE_END = ".;:, "


def _text(value: object) -> str:
    return sanitize_display_input(value).strip() if isinstance(value, str) else ""


def _point(item: object) -> dict[str, object] | None:
    if not isinstance(item, dict):
        return None
    title = _text(item.get(_TITLE)).rstrip(_TITLE_END)
    body = _text(item.get(_BODY))
    if not title or not body:
        return None
    icon = _text(item.get(_ICON))
    known = {_ICON: icon} if icon in LUCIDE_ICON_ALLOWLIST else {}
    return {**known, _TITLE: title, _BODY: body}


def written_points(raw: str) -> list[dict[str, object]]:
    """The complete points of the answer; empty when it has fewer than a slide needs.

    Fewer are of no use: the slide then takes its points from the outline. An icon the
    slides cannot draw is left out, and so is any point beyond the ones asked for.
    """
    data = extract_json(raw)
    items = data.get(SUMMARY_POINTS_KEY) if isinstance(data, dict) else None
    points = [_point(item) for item in (items if isinstance(items, list) else [])]
    complete = [point for point in points if point is not None]
    return complete[:MIN_SUMMARY_POINTS] if len(complete) >= MIN_SUMMARY_POINTS else []


__all__ = ["SUMMARY_POINTS_KEY", "written_points"]
