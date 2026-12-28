"""The texts a person added to a slide, beside those its template asks for.

They are a list like the points of a slide: each is an item with a ``title``, and an
icon when it is a bullet. Where each lies is one of the slide's moves.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

ADDED_KEY = "added"


def added_texts(raw: object) -> list[tuple[int, Mapping[str, object]]]:
    """The added items with a text, each with its place in the list."""
    items = raw if isinstance(raw, Sequence) and not isinstance(raw, str) else ()
    return [
        (at, item)
        for at, item in enumerate(items)
        if isinstance(item, Mapping) and str(item.get("title") or "").strip()
    ]


def added_words(raw: object) -> tuple[str, ...]:
    """What the added texts say."""
    return tuple(str(item["title"]).strip() for _at, item in added_texts(raw))


__all__ = ["ADDED_KEY", "added_texts", "added_words"]
