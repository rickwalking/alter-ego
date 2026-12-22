"""Keep English in step when the repair changes what a Portuguese field says.

Shortening a field keeps its meaning, but replacing generic wording does not: the
translation must follow. One that nobody could renew takes both languages back to what
they said, so the deck stays blocked instead of saying two different things.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from rag_backend.application.services.carousel.content_gate_repair_targets import (
    FieldRepairTarget,
)
from rag_backend.application.services.carousel.localized_slide_builder import (
    PRESENTATION_EN_KEY,
    PRESENTATION_PT_KEY,
    as_dict,
)
from rag_backend.application.services.carousel.owner_autofix_paths import (
    text_at,
    with_text,
)
from rag_backend.application.services.carousel.owner_autofix_text import (
    looks_portuguese,
)
from rag_backend.domain.constants.carousel import LANGUAGE_EN, LANGUAGE_PT
from rag_backend.domain.constants.slop_rules import SLOP_PREFIX
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_SLIDE_INDEX,
)
from rag_backend.domain.models.carousel_presentation import SlideValidationViolation

_CODE = "translation_outdated"
_MESSAGE = "The Portuguese source changed. Translate it again."


@dataclass(frozen=True)
class OutdatedField:
    """A field whose translation is behind, and what both languages said before."""

    slide_index: int
    path: str
    before_pt: str
    before_en: str


def outdated_violations(
    outdated: Sequence[OutdatedField],
) -> list[SlideValidationViolation]:
    """The translations to ask for again."""
    return [
        SlideValidationViolation(
            code=_CODE,
            message=_MESSAGE,
            slide_index=each.slide_index,
            locale=LANGUAGE_EN,
            field=each.path,
        )
        for each in outdated
    ]


def _text(slide: Mapping[str, object], key: str, path: str) -> str:
    return text_at(as_dict(slide.get(key)) or {}, path)


def _newly_outdated(
    slides: Sequence[Mapping[str, object]], targets: Sequence[FieldRepairTarget]
) -> list[OutdatedField]:
    """The generic Portuguese fields that ``slides`` now say in other words."""
    by_index = {slide.get(STATE_FIELD_SLIDE_INDEX): slide for slide in slides}
    found: list[OutdatedField] = []
    for target in targets:
        slide = by_index.get(target.slide_index, {})
        english = _text(slide, PRESENTATION_EN_KEY, target.field)
        is_generic = any(each.startswith(SLOP_PREFIX) for each in target.problems)
        changed = _text(slide, PRESENTATION_PT_KEY, target.field) != target.text
        if target.locale == LANGUAGE_PT and is_generic and changed and english:
            found.append(
                OutdatedField(target.slide_index, target.field, target.text, english)
            )
    return found


def still_outdated(
    before: Sequence[OutdatedField],
    slides: Sequence[Mapping[str, object]],
    answered: Mapping[FieldRepairTarget, str],
) -> list[OutdatedField]:
    """The translations behind after a round that ``answered`` its targets."""
    renewed = {
        (target.slide_index, target.field)
        for target, text in answered.items()
        if target.locale == LANGUAGE_EN and text and not looks_portuguese(text)
    }
    changed = {
        (each.slide_index, each.path): each
        for each in _newly_outdated(slides, list(answered))
    }
    waiting = {(each.slide_index, each.path): each for each in before}
    kept = {place: each for place, each in waiting.items() if place not in renewed}
    again = {place: waiting.get(place, each) for place, each in changed.items()}
    return list({**kept, **again}.values())


def restore_outdated(
    slides: Sequence[dict[str, object]], outdated: Sequence[OutdatedField]
) -> list[dict[str, object]]:
    """``slides`` with both languages of each ``outdated`` field as they were."""
    restored: list[dict[str, object]] = []
    for slide in slides:
        updated = dict(slide)
        for each in outdated:
            if each.slide_index != slide.get(STATE_FIELD_SLIDE_INDEX):
                continue
            for key, text in (
                (PRESENTATION_PT_KEY, each.before_pt),
                (PRESENTATION_EN_KEY, each.before_en),
            ):
                payload = as_dict(updated.get(key)) or {}
                updated[key] = with_text(payload, each.path, text)
        restored.append(updated)
    return restored


__all__ = [
    "OutdatedField",
    "outdated_violations",
    "restore_outdated",
    "still_outdated",
]
