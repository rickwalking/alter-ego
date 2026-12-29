"""What the approved plan says of one slide."""

from __future__ import annotations

from collections.abc import Mapping

from rag_backend.application.services.carousel.localized_slide_builder import (
    resolve_slide_index,
)
from rag_backend.application.services.carousel.outline_normalize import (
    OUTLINE_FIELD_KEY_POINTS,
    OUTLINE_FIELD_TITLE,
)
from rag_backend.domain.constants.workflow_state_fields import STATE_FIELD_OUTLINE


def plan_of(outline: object, slide_index: int) -> tuple[str, ...]:
    """The title and the points planned for a slide; empty when it has no plan."""
    slides = outline if isinstance(outline, list) else []
    for position, slide in enumerate(slides, start=1):
        if not isinstance(slide, Mapping):
            continue
        if resolve_slide_index(slide, position) != slide_index:
            continue
        points = slide.get(OUTLINE_FIELD_KEY_POINTS)
        found = [slide.get(OUTLINE_FIELD_TITLE), *(points or ())]
        return tuple(str(each).strip() for each in found if each)
    return ()


def planned_facts(state: Mapping[str, object], slide_index: int) -> str:
    """The plan of a slide as one text, for its rewrite."""
    return "\n".join(plan_of(state.get(STATE_FIELD_OUTLINE), slide_index))


__all__ = ["plan_of", "planned_facts"]
