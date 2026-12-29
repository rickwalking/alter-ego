"""The points of a slide its voice score holds.

The judge reads the points together with the main text, but the rewriter returns a list
only when a check names it. So a low voice score names each list of the slide. A point
said again keeps its numbers: one that lost or changed a number stays as it was, in both
languages.
"""

from __future__ import annotations

import re
from collections.abc import Mapping

from rag_backend.application.services.carousel.localized_slide_builder import (
    PRESENTATION_EN_KEY,
    PRESENTATION_PT_KEY,
)
from rag_backend.application.services.carousel.owner_autofix_paths import ITEM_LISTS
from rag_backend.application.services.carousel.slide_fix_types import (
    SlideIssue,
    SlideTarget,
)
from rag_backend.domain.constants.slide_fix import (
    ISSUE_VOICE_POINTS,
    ISSUE_VOICE_POINTS_MESSAGE,
    ISSUE_VOICE_SCORE_LOW,
)

_LOCALE_KEYS = (PRESENTATION_PT_KEY, PRESENTATION_EN_KEY)
_TEXT_KEYS = ("title", "body")
_NUMBER = re.compile(r"\d+(?:[.,:]\d+)*")


def _items(record: Mapping[str, object], place: tuple[str, str]) -> list[object]:
    locale_key, list_field = place
    payload = record.get(locale_key)
    items = payload.get(list_field) if isinstance(payload, Mapping) else None
    return items if isinstance(items, list) else []


def _numbers(item: object) -> list[str]:
    if not isinstance(item, Mapping):
        return []
    text = " ".join(str(item.get(key) or "") for key in _TEXT_KEYS)
    return sorted(_NUMBER.findall(text))


def voice_point_issues(target: SlideTarget) -> tuple[SlideIssue, ...]:
    """One check for each list of a slide that is held by its voice score."""
    if all(issue.code != ISSUE_VOICE_SCORE_LOW for issue in target.issues):
        return ()
    return tuple(
        SlideIssue(
            code=ISSUE_VOICE_POINTS,
            message=ISSUE_VOICE_POINTS_MESSAGE.format(list_field=list_field),
            field=list_field,
        )
        for list_field in ITEM_LISTS
        if _items(target.record, (PRESENTATION_PT_KEY, list_field))
    )


def with_numbers_kept(
    target: SlideTarget, said: dict[str, object]
) -> dict[str, object]:
    """``said`` with the old text of each point whose numbers changed.

    Only for a slide held by its voice alone: another check may ask for a new number.
    """
    if any(issue.code != ISSUE_VOICE_SCORE_LOW for issue in target.issues):
        return said
    kept = dict(said)
    for list_field in ITEM_LISTS:
        changed = _changed_positions(target.record, said, list_field)
        for locale_key in _LOCALE_KEYS if changed else ():
            place = (locale_key, list_field)
            pairs = zip(_items(target.record, place), _items(said, place), strict=False)
            items = [
                old if position in changed else new
                for position, (old, new) in enumerate(pairs)
            ]
            payload = kept.get(locale_key)
            if isinstance(payload, Mapping):
                kept[locale_key] = {**payload, list_field: items}
    return kept


def _changed_positions(
    before: Mapping[str, object], after: Mapping[str, object], list_field: str
) -> set[int]:
    return {
        position
        for locale_key in _LOCALE_KEYS
        for position, (old, new) in enumerate(
            zip(
                _items(before, (locale_key, list_field)),
                _items(after, (locale_key, list_field)),
                strict=False,
            )
        )
        if _numbers(old) != _numbers(new)
    }


__all__ = ["voice_point_issues", "with_numbers_kept"]
