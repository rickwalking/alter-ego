"""Keep English in step when the repair changes what a Portuguese field says.

Shortening a field keeps its meaning, but replacing generic wording does not: the
translation must follow. One that nobody could renew takes both languages back to what
they said, so the deck stays blocked instead of saying two different things.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace

from rag_backend.application.services.carousel.bilingual_parity import (
    doubtful_gaps,
)
from rag_backend.application.services.carousel.content_gate_repair_targets import (
    FieldRepairTarget,
    target_id,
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
from rag_backend.domain.constants.carousel import LANGUAGE_EN
from rag_backend.domain.constants.slop_rules import SLOP_PREFIX
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_SLIDE_INDEX,
)
from rag_backend.domain.models.carousel_presentation import (
    SlideValidationViolation,
)

_CODE = "translation_outdated"
_MESSAGE = "The Portuguese source changed. Translate it again."


@dataclass(frozen=True)
class OutdatedField:
    """A field whose translation is behind."""

    slide_index: int
    path: str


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


@dataclass(frozen=True)
class Comparison:
    """The slides whose two languages are compared, and the texts asked for already.

    A text that differs is asked for once; a person decides about what is left.
    """

    slides: frozenset[int] = frozenset()
    asked: frozenset[str] = frozenset()

    def to_ask(
        self, violations: Iterable[SlideValidationViolation]
    ) -> list[SlideValidationViolation]:
        """The gaps that do not block and were not asked for yet."""
        return [
            each
            for each in doubtful_gaps(violations, self.slides)
            if target_id(each.slide_index or 0, each.locale or "", each.field or "")
            not in self.asked
        ]

    def after(self, ids: Sequence[str]) -> Comparison:
        """The comparison once ``ids`` were asked for."""
        return replace(self, asked=self.asked | set(ids))


def _text(slide: Mapping[str, object], key: str, path: str) -> str:
    return text_at(as_dict(slide.get(key)) or {}, path)


def still_outdated(
    before: Sequence[OutdatedField],
    slides: Sequence[Mapping[str, object]],
    answered: Mapping[FieldRepairTarget, str],
) -> list[OutdatedField]:
    """The translations behind after a round that ``answered`` its targets.

    A translation is behind when generic Portuguese got other words, or when Portuguese
    changed again while its translation was asked for. Repeating the old English does
    not renew it.
    """
    by_index = {slide.get(STATE_FIELD_SLIDE_INDEX): slide for slide in slides}
    waiting = set(before)
    renewed: set[OutdatedField] = set()
    changed: set[OutdatedField] = set()
    for target, text in answered.items():
        place = OutdatedField(target.slide_index, target.field)
        slide = by_index.get(target.slide_index, {})
        if target.locale == LANGUAGE_EN:
            if text and text != target.text and not looks_portuguese(text):
                renewed.add(place)
            continue
        is_generic = any(each.startswith(SLOP_PREFIX) for each in target.problems)
        is_new = _text(slide, PRESENTATION_PT_KEY, target.field) != target.text
        has_english = bool(_text(slide, PRESENTATION_EN_KEY, target.field))
        if is_new and has_english and (is_generic or place in waiting):
            changed.add(place)
    return sorted(
        (waiting - renewed) | changed, key=lambda each: (each.slide_index, each.path)
    )


def restore_outdated(
    slides: Sequence[dict[str, object]],
    original: Sequence[Mapping[str, object]],
    outdated: Sequence[OutdatedField],
) -> list[dict[str, object]]:
    """``slides`` with each ``outdated`` field as ``original`` had it, in PT and EN."""
    by_index = {slide.get(STATE_FIELD_SLIDE_INDEX): slide for slide in original}
    restored: list[dict[str, object]] = []
    for slide in slides:
        updated = dict(slide)
        index = slide.get(STATE_FIELD_SLIDE_INDEX)
        for each in outdated:
            if each.slide_index != index:
                continue
            for key in (PRESENTATION_PT_KEY, PRESENTATION_EN_KEY):
                text = _text(by_index.get(index, {}), key, each.path)
                payload = as_dict(updated.get(key)) or {}
                updated[key] = with_text(payload, each.path, text)
        restored.append(updated)
    return restored


def _visible(slide: Mapping[str, object]) -> str:
    return json.dumps(
        [slide.get(PRESENTATION_PT_KEY), slide.get(PRESENTATION_EN_KEY)],
        sort_keys=True,
        ensure_ascii=False,
    )


def changed_slides(
    before: Sequence[Mapping[str, object]], after: Sequence[Mapping[str, object]]
) -> frozenset[int]:
    """The numbers of the slides whose texts are not what they were."""
    original = {slide.get(STATE_FIELD_SLIDE_INDEX): _visible(slide) for slide in before}
    return frozenset(
        index
        for slide in after
        if isinstance(index := slide.get(STATE_FIELD_SLIDE_INDEX), int)
        and original.get(index) != _visible(slide)
    )


__all__ = [
    "Comparison",
    "OutdatedField",
    "changed_slides",
    "outdated_violations",
    "restore_outdated",
    "still_outdated",
]
