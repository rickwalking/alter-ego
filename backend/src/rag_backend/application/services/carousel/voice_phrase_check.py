"""Name the author's Portuguese phrases left in the English text of a slide."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from rag_backend.application.services.carousel.localized_slide_builder import (
    PRESENTATION_EN_KEY,
    PRESENTATION_PT_KEY,
    as_dict,
)
from rag_backend.application.services.carousel.owner_autofix_paths import (
    text_at,
    visible_paths,
)
from rag_backend.domain.constants.carousel import LANGUAGE_EN
from rag_backend.domain.constants.carousel_presentation import (
    SEVERITY_WARNING,
    VIOLATION_PHRASE_NOT_TRANSLATED,
)
from rag_backend.domain.constants.language_parity import GAP_PHRASE_LEFT
from rag_backend.domain.constants.workflow_state_fields import STATE_FIELD_SLIDE_INDEX
from rag_backend.domain.models.carousel_presentation import SlideValidationViolation
from rag_backend.domain.voice_phrases import left_phrases

_BETWEEN = "; "


def left_phrase_violations(
    phrases: Sequence[str], slides: Sequence[Mapping[str, object]]
) -> list[SlideValidationViolation]:
    """A warning for each English text of ``slides`` that has one of ``phrases``."""
    violations = []
    for slide in slides:
        index = slide.get(STATE_FIELD_SLIDE_INDEX)
        portuguese = as_dict(slide.get(PRESENTATION_PT_KEY)) or {}
        english = as_dict(slide.get(PRESENTATION_EN_KEY)) or {}
        violations.extend(
            SlideValidationViolation(
                code=VIOLATION_PHRASE_NOT_TRANSLATED,
                message=GAP_PHRASE_LEFT.format(phrases=_BETWEEN.join(found)),
                slide_index=index if isinstance(index, int) else None,
                locale=LANGUAGE_EN,
                field=path,
                severity=SEVERITY_WARNING,
            )
            for path in visible_paths(english)
            if (
                found := left_phrases(
                    text_at(portuguese, path), text_at(english, path), phrases
                )
            )
        )
    return violations


__all__ = ["left_phrase_violations"]
