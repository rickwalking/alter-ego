"""How long the texts of a slide may be, and by how much they are longer.

A text over its limit is shortened later by a step that does not know the persona, so
the voice is worth judging only on a text that fits.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass

from rag_backend.application.services.carousel.instruction_context_loader import (
    SlideLimitsRequest,
    slide_limits,
    slide_limits_text,
)
from rag_backend.domain.constants.carousel_workflow import SLIDE_DRAFT_TEXT_KEY
from rag_backend.domain.constants.copy_budget_fit import ITEM_FIELD_PATTERN

_BODY = "body"
_POINTS = "summary_points"
_POINT_TEXTS = ("title", _BODY)
_EXCESS = "{field}: {length}/{limit}"


@dataclass(frozen=True)
class VoiceRoom:
    """The limits of a slide, as the prompt reads them and in characters."""

    text: str
    characters: Mapping[str, int]

    def excess(self, draft: Mapping[str, object]) -> tuple[str, ...]:
        """Each text of ``draft`` over its limit, with both lengths."""
        return tuple(
            _EXCESS.format(field=field, length=len(text), limit=limit)
            for field, text in _fields(draft)
            if (limit := self.characters.get(field)) and len(text) > limit
        )


def _fields(draft: Mapping[str, object]) -> Iterator[tuple[str, str]]:
    yield _BODY, str(draft.get(SLIDE_DRAFT_TEXT_KEY) or "")
    points = draft.get(_POINTS)
    for point in points if isinstance(points, list) else []:
        for name in _POINT_TEXTS if isinstance(point, Mapping) else ():
            field = ITEM_FIELD_PATTERN.format(list_field=_POINTS, item_field=name)
            yield field, str(point.get(name) or "")


def voice_room(request: SlideLimitsRequest) -> VoiceRoom:
    """The limits of one slide; without a contract, nothing is too long."""
    if not request.policy_version:
        return VoiceRoom("", {})
    limits = {each.field: each.max_characters for each in slide_limits(request)}
    return VoiceRoom(slide_limits_text(request), limits)


__all__ = ["VoiceRoom", "voice_room"]
