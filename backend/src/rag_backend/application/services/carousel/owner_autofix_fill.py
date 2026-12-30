"""Build missing structured items from the outline.

Prod carousel 8e350d6e slide 4 rendered only its title: no body and no
features. Its outline still had the key points the model was asked to cover.
A content slide without a body gets 3-4 features from those key points; a
summary slide without enough points gets them from its key points, or else
from the titles and first key points of the content slides. Each item takes
the contract's allowed icon for its position.

No text is cut. A key point has a title of its own only before a colon, a dash or
a full stop; cut in half by its number of words it said "Fermento demais faz" above
"O bolo perder sustentação." Any other key point is left to the model, or stands
whole as a point without a title.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from rag_backend.application.services.carousel.sentence_case import (
    capitalize_first_letter,
)
from rag_backend.domain.constants.carousel_autofix import (
    CLOSING_ACTION_BODY_MAX_CHARS,
    CLOSING_ACTION_TITLE_MAX_CHARS,
    FEATURE_BODY_MAX_CHARS,
    FEATURE_TITLE_MAX_CHARS,
    FILL_MAX_ITEMS,
    FILL_MIN_ITEMS,
    KEY_POINT_SEPARATORS,
    SUMMARY_BODY_MAX_CHARS,
    SUMMARY_TITLE_MAX_CHARS,
)

_ICON_NAME = "icon_name"
_TITLE = "title"
_BODY = "body"
_SENTENCE_BREAK = ". "


@dataclass(frozen=True)
class ItemBudget:
    """Character budgets of one structured item kind."""

    title: int
    body: int


FEATURE_BUDGET = ItemBudget(title=FEATURE_TITLE_MAX_CHARS, body=FEATURE_BODY_MAX_CHARS)
SUMMARY_BUDGET = ItemBudget(title=SUMMARY_TITLE_MAX_CHARS, body=SUMMARY_BODY_MAX_CHARS)
CLOSING_BUDGET = ItemBudget(
    title=CLOSING_ACTION_TITLE_MAX_CHARS, body=CLOSING_ACTION_BODY_MAX_CHARS
)


@dataclass(frozen=True)
class FillSource:
    """Title/body pairs to turn into items, and the icons allowed."""

    pairs: tuple[tuple[str, str], ...]
    icons: tuple[str, ...]
    budget: ItemBudget


def _split_on_separator(point: str) -> tuple[str, str] | None:
    for separator in KEY_POINT_SEPARATORS:
        title, found, body = point.partition(separator)
        if found and title.strip() and body.strip():
            return title.strip(), body.strip()
    return None


def _split_on_sentence(point: str) -> tuple[str, str] | None:
    """A short sentence and what follows it ("Meça o fermento. Demais derruba.")."""
    title, found, body = point.partition(_SENTENCE_BREAK)
    if not found or not body.strip():
        return None
    return title.strip(), body.strip()


def split_key_point(point: str, title_limit: int) -> tuple[str, str] | None:
    """A key point as (title, body), or None when it has no title of its own."""
    clean = " ".join(point.split())
    pair = _split_on_separator(clean) or _split_on_sentence(clean)
    return pair if pair is not None and len(pair[0]) <= title_limit else None


def key_point_pairs(
    points: tuple[str, ...], title_limit: int
) -> tuple[tuple[str, str], ...]:
    """Every key point that splits into a title and a body."""
    pairs = (split_key_point(point, title_limit) for point in points)
    return tuple(pair for pair in pairs if pair is not None)


def _fits(pair: tuple[str, str], budget: ItemBudget) -> bool:
    title, body = (" ".join(text.split()) for text in pair)
    return 0 < len(title) <= budget.title and 0 < len(body) <= budget.body


def _items(
    pairs: Sequence[tuple[str, str]], icons: tuple[str, ...]
) -> list[dict[str, object]] | None:
    if len(pairs) < FILL_MIN_ITEMS or not icons:
        return None
    return [
        {
            _ICON_NAME: icons[position % len(icons)],
            _TITLE: capitalize_first_letter(" ".join(title.split())),
            _BODY: capitalize_first_letter(" ".join(body.split())),
        }
        for position, (title, body) in enumerate(pairs[:FILL_MAX_ITEMS])
    ]


def build_items(source: FillSource) -> list[dict[str, object]] | None:
    """3-4 items with a per-position icon, or None when fewer than 3 pairs fit."""
    pairs = [pair for pair in source.pairs if _fits(pair, source.budget)]
    return _items(pairs, source.icons)


def whole_items(
    points: Sequence[str], icons: tuple[str, ...]
) -> list[dict[str, object]] | None:
    """Every key point whole, as a point without a title; None with fewer than 3."""
    return _items([("", point) for point in points if point.strip()], icons)


__all__ = [
    "CLOSING_BUDGET",
    "FEATURE_BUDGET",
    "SUMMARY_BUDGET",
    "FillSource",
    "ItemBudget",
    "build_items",
    "key_point_pairs",
    "split_key_point",
    "whole_items",
]
