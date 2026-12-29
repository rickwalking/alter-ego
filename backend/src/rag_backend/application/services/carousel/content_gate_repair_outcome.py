"""What the gate repair keeps once its rounds are over.

The items the repair fills from the outline stay whole during the rounds, so the
model shortens them within the limit. A text nobody shortened is cut here, at a
finished sentence when there is one, because a deck must not stay blocked on it.
"""

from __future__ import annotations

import copy
import json
from collections.abc import Mapping, Sequence

from rag_backend.application.services.carousel.content_gate_repair_targets import (
    drop_untranslated_copies,
    field_budget,
)
from rag_backend.application.services.carousel.localized_slide_builder import (
    PRESENTATION_EN_KEY,
    PRESENTATION_PT_KEY,
    as_dict,
)
from rag_backend.application.services.carousel.owner_autofix_fill import cut_text
from rag_backend.application.services.carousel.owner_autofix_paths import (
    complete_items,
    text_at,
    visible_paths,
    with_text,
)
from rag_backend.application.services.carousel.owner_autofix_text import (
    looks_portuguese,
)
from rag_backend.application.services.carousel.presentation_policy_types import (
    CarouselPresentationPolicy,
)
from rag_backend.application.services.carousel.structure_fill import FILLED_LISTS
from rag_backend.domain.constants.carousel_autofix import FILL_MIN_ITEMS
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_SLIDE_INDEX,
)

Slide = Mapping[str, object]

_ACTIONS = "actions"
_FEATURES = "features"


def _by_index(slides: Sequence[Slide]) -> dict[object, Slide]:
    return {slide.get(STATE_FIELD_SLIDE_INDEX): slide for slide in slides}


def _visible(slide: Slide) -> str:
    return json.dumps(
        [slide.get(PRESENTATION_PT_KEY), slide.get(PRESENTATION_EN_KEY)],
        sort_keys=True,
        ensure_ascii=False,
    )


def changed_indices(before: Sequence[Slide], after: Sequence[Slide]) -> frozenset[int]:
    """The slides whose visible texts differ."""
    original = {index: _visible(slide) for index, slide in _by_index(before).items()}
    return frozenset(
        index
        for slide in after
        if isinstance(index := slide.get(STATE_FIELD_SLIDE_INDEX), int)
        and original.get(index) != _visible(slide)
    )


def _is_portuguese(payload: Slide, key: str) -> bool:
    return any(
        looks_portuguese(text_at(payload, path))
        for path in visible_paths(payload)
        if path.split("[")[0] == key
    )


def _without_portuguese(slide: Slide, before: Slide) -> dict[str, object]:
    """Drop a filled English list that still has Portuguese items.

    Once the Portuguese text is shortened, its old copy no longer equals it.
    """
    english = as_dict(slide.get(PRESENTATION_EN_KEY))
    if english is None:
        return dict(slide)
    written = as_dict(before.get(PRESENTATION_EN_KEY)) or {}
    copied = {
        key
        for key in FILLED_LISTS
        if key not in written and _is_portuguese(english, key)
    }
    kept = {key: value for key, value in english.items() if key not in copied}
    return {**slide, PRESENTATION_EN_KEY: kept}


def without_untranslated(
    slides: Sequence[Slide], original: Sequence[Slide]
) -> list[dict[str, object]]:
    """``slides`` without the Portuguese copies nobody translated."""
    known = _by_index(original)
    cleaned: list[dict[str, object]] = []
    for slide in slides:
        before = known.get(slide.get(STATE_FIELD_SLIDE_INDEX), {})
        kept = drop_untranslated_copies(slide, before)
        cleaned.append(_without_portuguese(kept, before))
    return cleaned


def _is_filled(key: str, before: Slide, after: Slide) -> bool:
    """Whether the list came from the outline; swapped closing features did not."""
    if key not in FILLED_LISTS or complete_items(after, key) < FILL_MIN_ITEMS:
        return False
    written = (key, _FEATURES) if key == _ACTIONS else (key,)
    return all(complete_items(before, each) < FILL_MIN_ITEMS for each in written)


def _trimmed(
    slide: Slide, before: Slide, policy: CarouselPresentationPolicy
) -> dict[str, object]:
    payload = copy.deepcopy(as_dict(slide.get(PRESENTATION_PT_KEY)))
    if payload is None:
        return dict(slide)
    written = as_dict(before.get(PRESENTATION_PT_KEY)) or {}
    for path in visible_paths(payload):
        budget = field_budget(payload, path, policy)
        text = text_at(payload, path)
        if budget is None or not _is_filled(path.split("[")[0], written, payload):
            continue
        if len(text) > budget.max_characters:
            payload = with_text(payload, path, cut_text(text, budget.max_characters))
    return {**slide, PRESENTATION_PT_KEY: payload}


def trim_filled(
    slides: Sequence[Slide],
    original: Sequence[Slide],
    policy: CarouselPresentationPolicy,
) -> list[dict[str, object]]:
    """``slides`` with the filled items that are still too long cut to the limit.

    A text the author wrote is never cut: it stays blocked and visible.
    """
    before = _by_index(original)
    return [
        _trimmed(slide, before.get(slide.get(STATE_FIELD_SLIDE_INDEX), {}), policy)
        for slide in slides
    ]


__all__ = ["changed_indices", "trim_filled", "without_untranslated"]
