"""The small text under the title of a cover: whole in both languages, or not there."""

from __future__ import annotations

from collections.abc import Mapping

from rag_backend.application.services.carousel.draft_blob_text import (
    looks_like_object,
)
from rag_backend.application.services.carousel.localized_slide_builder import (
    PRESENTATION_EN_KEY,
    PRESENTATION_PT_KEY,
    as_dict,
)
from rag_backend.application.services.carousel.presentation_content_rules import (
    may_lack_body,
)
from rag_backend.application.services.carousel.presentation_policy_types import (
    CarouselPresentationPolicy,
)
from rag_backend.application.services.carousel.presentation_validation_fields import (
    body_budget_for_slide_type,
)
from rag_backend.application.services.carousel.whole_sentences import (
    stops_halfway,
    whole_sentences_within,
)
from rag_backend.domain.constants.carousel import SLIDE_TYPE_INTRO

_BODY, _SLIDE_TYPE = "body", "slide_type"
_LANGUAGES = (PRESENTATION_PT_KEY, PRESENTATION_EN_KEY)


def _bodies(slide: Mapping[str, object]) -> dict[str, str]:
    payloads = {key: as_dict(slide.get(key)) for key in _LANGUAGES}
    return {
        key: str(payload.get(_BODY) or "").strip()
        for key, payload in payloads.items()
        if payload is not None
    }


def _is_cover(slide: Mapping[str, object]) -> bool:
    payload = as_dict(slide.get(PRESENTATION_PT_KEY)) or {}
    return str(payload.get(_SLIDE_TYPE) or "") == SLIDE_TYPE_INTRO


def _whole(text: str, max_characters: int | None) -> str:
    kept = (
        text if max_characters is None else whole_sentences_within(text, max_characters)
    )
    return "" if stops_halfway(kept) else kept


def with_whole_cover_text(
    written: Mapping[str, object],
    slide: dict[str, object],
    policy: CarouselPresentationPolicy,
) -> dict[str, object]:
    """``slide`` with the sentences of its cover text that fit.

    ``written`` is the slide before its repair: when a language had a text and has no
    whole one, neither shows any. A language that never had one is still reported.
    """
    bodies = _bodies(slide)
    if not _is_cover(slide) or not may_lack_body(policy, SLIDE_TYPE_INTRO):
        return slide
    if any(looks_like_object(text) for text in bodies.values()):
        return slide
    budget = body_budget_for_slide_type(SLIDE_TYPE_INTRO, policy)
    room = None if budget is None else budget.max_characters
    kept = {key: _whole(text, room) for key, text in bodies.items()}
    had = _bodies(written)
    if any(had.get(key) and not text for key, text in kept.items()):
        kept = dict.fromkeys(kept, "")
    if kept == bodies:
        return slide
    changed = {key: {**(as_dict(slide[key]) or {}), _BODY: kept[key]} for key in kept}
    return {**slide, **changed}


__all__ = ["with_whole_cover_text"]
