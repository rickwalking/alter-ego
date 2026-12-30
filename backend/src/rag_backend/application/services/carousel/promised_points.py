"""The number of points a list slide says it has, against the points it shows.

A title is written with the outline, before anybody knows how many points the slide will
have, and the page has room for four. So the number is settled when the points are
there: in the fresh draft, before it is translated, and again in every repair. Only the
slide's own heading and main text are read, never the cover. A list has three points at
least, so "estes dois sinais" is about the subject.

Pure: no DB, no LLM.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from rag_backend.application.services.carousel.editorial_distribution_constants import (
    SLIDE_DRAFT_TEXT_KEY,
)
from rag_backend.application.services.carousel.owner_autofix_paths import (
    complete_items,
    items_of,
)
from rag_backend.domain.constants.carousel import (
    SLIDE_TYPE_CLOSING,
    SLIDE_TYPE_SUMMARY,
)
from rag_backend.domain.constants.carousel_autofix import FILL_MAX_ITEMS, FILL_MIN_ITEMS
from rag_backend.domain.promised_count import (
    PromisedCount,
    promised_counts,
    with_count,
)
from rag_backend.domain.slide_additions import ADDED_KEY

_LISTS_OF_TYPE = {
    SLIDE_TYPE_SUMMARY: ("summary_points",),
    SLIDE_TYPE_CLOSING: ("actions", "features"),
}
_TYPE_KEYS = ("slide_type", "type")
_SLIDE_TEXTS = ("heading", "title", "body", SLIDE_DRAFT_TEXT_KEY)
_ITEM_TEXTS = ("title", "body")


@dataclass(frozen=True)
class FalsePromise:
    """A text that counts other points than its slide shows."""

    field: str
    promised: PromisedCount
    shown: int


def _shown_list(payload: Mapping[str, object]) -> str:
    kind = next((str(payload[key]) for key in _TYPE_KEYS if payload.get(key)), "")
    lists = _LISTS_OF_TYPE.get(kind, ())
    return next((name for name in lists if complete_items(payload, name)), "")


def _said_by_points(payload: Mapping[str, object], name: str) -> set[tuple[int, str]]:
    """What the points count themselves: that number is about the subject."""
    return {
        (each.value, each.noun)
        for item in items_of(payload, name)
        for key in _ITEM_TEXTS
        for each in promised_counts(str(item.get(key) or ""))
    }


def false_promises(payload: Mapping[str, object]) -> tuple[FalsePromise, ...]:
    """The numbers of a list slide that are not how many points it shows."""
    name = _shown_list(payload)
    if not name:
        return ()
    shown = min(complete_items(payload, name), FILL_MAX_ITEMS)
    true = {shown, shown + complete_items(payload, ADDED_KEY)}
    about_subject = _said_by_points(payload, name)
    return tuple(
        FalsePromise(field, promised, shown)
        for field in _SLIDE_TEXTS
        for promised in promised_counts(str(payload.get(field) or ""))
        if promised.value >= FILL_MIN_ITEMS
        and promised.value not in true
        and (promised.value, promised.noun) not in about_subject
    )


def with_true_counts(payload: Mapping[str, object]) -> dict[str, object]:
    """``payload`` whose heading and main text count the points it shows."""
    settled = dict(payload)
    for each in reversed(false_promises(payload)):
        text = str(settled[each.field])
        settled[each.field] = with_count(text, each.promised, each.shown)
    return settled


__all__ = ["FalsePromise", "false_promises", "with_true_counts"]
