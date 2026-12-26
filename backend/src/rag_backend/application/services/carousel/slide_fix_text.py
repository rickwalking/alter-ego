"""The text of a slide the fix reports to its owner."""

from __future__ import annotations

from collections.abc import Mapping

from rag_backend.application.services.carousel.localized_slide_builder import (
    PRESENTATION_EN_KEY,
    PRESENTATION_PT_KEY,
    as_dict,
)
from rag_backend.application.services.carousel.owner_autofix_paths import text_at
from rag_backend.application.services.carousel.slide_fix_types import SlideFixResult
from rag_backend.domain.constants.carousel import LANGUAGE_EN

_HEADING = "heading"
_BODY = "body"


def _score_text(record: Mapping[str, object]) -> str:
    payload = as_dict(record.get(PRESENTATION_PT_KEY)) or {}
    body = str(payload.get(_BODY) or "").strip()
    return body or str(payload.get(_HEADING) or "").strip()


def current_text(result: SlideFixResult) -> str:
    """The text of the first failing field, else the PT body (for the owner)."""
    for issue in result.issues:
        key = (
            PRESENTATION_PT_KEY if issue.locale != LANGUAGE_EN else PRESENTATION_EN_KEY
        )
        payload = as_dict(result.record.get(key)) or {}
        text = text_at(payload, issue.field) if issue.field else ""
        if text.strip():
            return text.strip()
    return _score_text(result.record)


__all__ = ["current_text"]
