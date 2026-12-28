"""The points of a slide: how many each list has and the icon of each.

A list is told by the icons of its points, in order; its texts are the slide's texts
at ``<list>[<n>].title`` and ``.body``. The texts a person added to the slide are one
more list, which any slide may have. Both languages have the same points, so a list
is as long as in its longest language and a point missing in one is an empty text there.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence

from rag_backend.application.services.carousel.localized_slide_builder import (
    PRESENTATION_EN_KEY,
    PRESENTATION_PT_KEY,
    as_dict,
)
from rag_backend.application.services.carousel.owner_autofix_paths import (
    ITEM_LISTS,
)
from rag_backend.domain.constants.carousel import (
    LANGUAGE_EN,
    LANGUAGE_PT,
    SLIDE_TYPE_CLOSING,
    SLIDE_TYPE_SUMMARY,
)
from rag_backend.domain.models.carousel_presentation_adapters import (
    resolve_structured_item_icon_name,
)
from rag_backend.domain.slide_additions import ADDED_KEY
from rag_backend.domain.slide_icons import ICON_NAMES
from rag_backend.modules.slide_editor.constants import (
    CODE_UNKNOWN_TEXT,
    MAX_LIST_POINTS,
)
from rag_backend.modules.slide_editor.domain.models import (
    EditorRefusalError,
    Lists,
    SlideWork,
)

PAYLOAD_KEYS = {LANGUAGE_PT: PRESENTATION_PT_KEY, LANGUAGE_EN: PRESENTATION_EN_KEY}
POINT_TEXTS = ("title", "body")
_SLIDE_TYPE, _CONTENT_KIND, _ICON = "slide_type", "content_kind", "icon_name"
_LIST_OF_TYPE = {SLIDE_TYPE_SUMMARY: "summary_points", SLIDE_TYPE_CLOSING: "actions"}
_POINT = re.compile(rf"^({'|'.join(ITEM_LISTS)})\[\d+\]\.")


def list_of(path: str) -> str | None:
    """The list a text belongs to; None for a text that is no point's."""
    match = _POINT.match(path)
    return match[1] if match else None


def list_paths(lists: Lists) -> list[str]:
    """The texts of every point, in the order a reader meets them."""
    return [
        f"{name}[{at}].{text}"
        for name, icons in lists.items()
        for at in range(len(icons))
        for text in POINT_TEXTS
    ]


def _icons(raw: object) -> tuple[str, ...]:
    """The icons of a stored list; "" for a point without one that can be drawn."""
    items = raw if isinstance(raw, list) else []
    if not all(isinstance(item, Mapping) for item in items):
        return ()
    found = (resolve_structured_item_icon_name(item) or "" for item in items)
    return tuple(name if name in ICON_NAMES else "" for name in found)


def lists_of(record: Mapping[str, object]) -> dict[str, tuple[str, ...]]:
    """The lists of a stored slide, and the one its kind asks for, even if empty."""
    payloads = [as_dict(record.get(key)) or {} for key in PAYLOAD_KEYS.values()]
    asked = _LIST_OF_TYPE.get(str(record.get(_SLIDE_TYPE) or ""))
    lists = {}
    for name in ITEM_LISTS:
        first, *others = [_icons(payload.get(name)) for payload in payloads]
        icons = first
        for other in others:
            icons += other[len(icons) :]
        if icons or name == asked:
            lists[name] = icons
    return lists


def accepted_lists(saved: SlideWork, sent: Lists | None) -> Lists:
    """The lists to keep: those of ``saved``, in the shape ``sent`` gives them.

    A list of the template that is not sent stays; without added texts there are none.
    """
    own = saved.lists or {}
    if sent is None:
        return own
    known = sent.keys() <= {*own, ADDED_KEY} and all(
        len(icons) <= MAX_LIST_POINTS and ICON_NAMES.issuperset(filter(None, icons))
        for icons in sent.values()
    )
    if not known:
        raise EditorRefusalError(CODE_UNKNOWN_TEXT, saved.index)
    return with_added(
        {name: tuple(sent.get(name, icons)) for name, icons in own.items()},
        sent.get(ADDED_KEY, ()),
    )


def with_added(lists: Lists, added: Sequence[str]) -> Lists:
    """``lists`` with these added texts; a slide without one has no list of them."""
    others = {name: icons for name, icons in lists.items() if name != ADDED_KEY}
    return {**others, ADDED_KEY: tuple(added)} if added else others


def _point(texts: Mapping[str, str], place: str, icon: str) -> dict[str, str]:
    words = {text: texts.get(f"{place}.{text}", "") for text in POINT_TEXTS}
    return {**({_ICON: icon} if icon else {}), **words}


def _has_new_text(
    payload: Mapping[str, object], texts: Mapping[str, str], place: tuple[str, int]
) -> bool:
    """Whether a point this language did not have got a text."""
    name, count = place
    raw = payload.get(name)
    there = len(raw) if isinstance(raw, list) else 0
    return any(
        texts.get(f"{name}[{at}].{text}")
        for at in range(there, count)
        for text in POINT_TEXTS
    )


def with_lists(
    payload: Mapping[str, object], texts: Mapping[str, str], lists: tuple[Lists, Lists]
) -> dict[str, object]:
    """``payload`` with the points of ``lists``: those of the slide, then the new ones.

    A list nobody changed is left as it is stored.
    """
    own, new = lists
    updated = dict(payload)
    for name, icons in ({ADDED_KEY: ()} | dict(new)).items():
        if icons == own.get(name, ()) and not _has_new_text(
            payload, texts, (name, len(icons))
        ):
            continue
        updated.pop(name, None)
        if icons:
            updated[name] = [
                _point(texts, f"{name}[{at}]", icon) for at, icon in enumerate(icons)
            ]
        elif updated.get(_CONTENT_KIND) == name:
            updated.pop(_CONTENT_KIND)
    return updated


def empty_points(
    slide: SlideWork, languages: Sequence[str], labels: Sequence[str] = ()
) -> list[tuple[str, str]]:
    """The (language, path) of every text a point still needs.

    A point may be only a title or only a note, but then in every language, and never
    nothing at all. A label may be left out, in every language.
    """
    found: list[tuple[str, str]] = []
    for path in (*list_paths(slide.lists or {}), *labels):
        point = path.rpartition(".")[0]
        filled = {
            each: slide.texts.get(each, {}).get(path, "").strip() for each in languages
        }
        blank = not any(
            slide.texts.get(each, {}).get(f"{point}.{text}", "").strip()
            for each in languages
            for text in POINT_TEXTS
        )
        if any(filled.values()) or (blank and path.endswith(f".{POINT_TEXTS[0]}")):
            found.extend((each, path) for each, text in filled.items() if not text)
    return found


__all__ = [
    "PAYLOAD_KEYS",
    "POINT_TEXTS",
    "accepted_lists",
    "empty_points",
    "list_of",
    "list_paths",
    "lists_of",
    "with_added",
    "with_lists",
]
