"""The handwritten label of each point, where the template draws one.

A label is a text of its point, at ``<list>[<n>].label``, so it moves, goes and comes
back with it. It is stored with the slide's choice of labels, where the checks and the
template read it; a slide whose labels nobody changed is stored as it was.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence

from rag_backend.domain.constants.carousel import LANGUAGE_EN, LANGUAGE_PT
from rag_backend.domain.slide_objects import (
    LABEL_MAX_CHARS,
    LABELLED_POINTS,
    VISUAL_BY_POINT,
    VISUAL_KEY,
    VISUAL_LABELS,
    VISUAL_OBJECT,
    clean_visual,
    label_texts,
)
from rag_backend.modules.slide_editor.application.lists import (
    POINT_TEXTS,
    lists_of,
)
from rag_backend.modules.slide_editor.domain.models import Lists, SlideWork

_LABEL = ".label"
_DRAWN_LISTS = ("summary_points", "features")
_LANGUAGES = (LANGUAGE_PT, LANGUAGE_EN)
Texts = Mapping[str, Mapping[str, str]]


def is_label(path: str) -> bool:
    """Whether a text is the label of a point."""
    return path.endswith(_LABEL)


def _place(name: str, at: int) -> str:
    return f"{name}[{at}]{_LABEL}"


def label_paths(lists: Lists, known: Iterable[str]) -> list[str]:
    """The label of every point, in the lists where ``known`` has one."""
    labels = [path for path in known if is_label(path)]
    return [
        _place(name, at)
        for name, icons in lists.items()
        if any(path.startswith(f"{name}[") for path in labels)
        for at in range(len(icons))
    ]


def _labelled_list(record: Mapping[str, object]) -> str | None:
    """The list whose points the template labels; None on any other slide."""
    visual = clean_visual(record.get(VISUAL_KEY)) or {}
    if visual.get(VISUAL_OBJECT) != LABELLED_POINTS:
        return None
    lists = lists_of(record)
    there = [name for name in _DRAWN_LISTS if name in lists]
    return next((name for name in there if lists[name]), next(iter(there), None))


def labels_on(record: Mapping[str, object]) -> dict[str, dict[str, str]]:
    """The labels of a stored slide, by language and path."""
    name = _labelled_list(record)
    if name is None:
        return {language: {} for language in _LANGUAGES}
    count = len(lists_of(record)[name])
    found = {}
    for language in _LANGUAGES:
        texts = label_texts(record.get(VISUAL_KEY), language)
        found[language] = {
            _place(name, at): texts[at] if at < len(texts) else ""
            for at in range(count)
        }
    return found


def with_labels(
    record: Mapping[str, object], slide: SlideWork
) -> dict[str, object] | None:
    """The slide's choice with the labels of ``slide``; None when none changed."""
    name = _labelled_list(record)
    if name is None:
        return None
    count = len((slide.lists or {}).get(name, ()))
    own = labels_on(record)
    new = {
        language: {
            _place(name, at): slide.texts.get(language, {}).get(_place(name, at), "")
            for at in range(count)
        }
        for language in _LANGUAGES
    }
    written = [each for each in _LANGUAGES if slide.texts.get(each)]
    if all(new[language] == own[language] for language in written):
        return None
    return {
        VISUAL_OBJECT: LABELLED_POINTS,
        VISUAL_LABELS: [
            {language: new[language][_place(name, at)] for language in _LANGUAGES}
            for at in range(count)
        ],
        VISUAL_BY_POINT: True,
    }


def without_labels(texts: Texts) -> dict[str, dict[str, str]]:
    """``texts`` without the labels."""
    return {
        language: {path: text for path, text in own.items() if not is_label(path)}
        for language, own in texts.items()
    }


def filled_labels(texts: Texts, known: Texts) -> dict[str, dict[str, str]]:
    """``texts`` with the labels of ``known``, for points at the same places."""
    return {
        language: {
            **{
                path: label
                for path, label in known.get(language, {}).items()
                if own and is_label(path)
            },
            **own,
        }
        for language, own in texts.items()
    }


def labels_then(current: Texts, older: Texts, lists: Lists) -> dict[str, str]:
    """Where each label of ``older`` is in ``current``: with the same point.

    Work kept before labels could change does not have them. A point is the same when it
    shares a text; one that cannot be found gets no label rather than a wrong one.
    """
    found = {}
    for path in label_paths(lists, _paths(current)):
        point = path.removesuffix(_LABEL)
        name = point.partition("[")[0]
        places = [
            p for p in _paths(current) if is_label(p) and p.startswith(f"{name}[")
        ]
        same = next(
            (
                place
                for place in dict.fromkeys((path, *places))
                if _same_point(current, older, (place.removesuffix(_LABEL), point))
            ),
            None,
        )
        if same is not None:
            found[path] = same
    return found


def _paths(texts: Texts) -> list[str]:
    return list(dict.fromkeys(path for own in texts.values() for path in own))


def _same_point(current: Texts, older: Texts, points: tuple[str, str]) -> bool:
    now, then = points
    return any(
        (text := own.get(f"{now}.{part}", ""))
        and text == older.get(language, {}).get(f"{then}.{part}")
        for language, own in current.items()
        for part in POINT_TEXTS
    )


def too_long(slide: SlideWork, languages: Sequence[str]) -> list[tuple[str, str]]:
    """The (language, path) of every label with more letters than fit."""
    return [
        (language, path)
        for language in languages
        for path, text in slide.texts.get(language, {}).items()
        if is_label(path) and len(text) > LABEL_MAX_CHARS
    ]


__all__ = [
    "filled_labels",
    "is_label",
    "label_paths",
    "labels_on",
    "labels_then",
    "too_long",
    "with_labels",
    "without_labels",
]
