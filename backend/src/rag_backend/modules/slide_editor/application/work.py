"""Turn a carousel's slide records into editable work, and back.

Only a text that already has its place on the slide can be written: a request can never
add a card, a source or a picture.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import replace
from itertools import takewhile

from rag_backend.application.services.carousel.editorial_distribution_constants import (
    SLIDE_INDEX_KEY,
)
from rag_backend.application.services.carousel.localized_slide_builder import as_dict
from rag_backend.application.services.carousel.owner_autofix_paths import (
    text_at,
    visible_paths,
    with_text,
)
from rag_backend.application.services.carousel_template.moved_parts import drawn_look
from rag_backend.domain.copy_sanitize import sanitize_edited_copy
from rag_backend.domain.models.slide_look import LOOK_KEY, SlideLook, clean_look
from rag_backend.domain.slide_additions import ADDED_KEY
from rag_backend.domain.slide_objects import VISUAL_KEY, written_label
from rag_backend.domain.text_sizes import TEXT_SIZES_KEY, clean_text_sizes
from rag_backend.modules.slide_editor.application.labels import (
    is_label,
    label_paths,
    labels_on,
    labels_then,
    with_labels,
    without_labels,
)
from rag_backend.modules.slide_editor.application.lists import (
    PAYLOAD_KEYS,
    accepted_lists,
    list_of,
    list_paths,
    lists_of,
    with_added,
    with_lists,
)
from rag_backend.modules.slide_editor.constants import (
    CODE_SLIDE_LOCKED,
    CODE_UNKNOWN_TEXT,
)
from rag_backend.modules.slide_editor.domain.models import (
    EditorRefusalError,
    Lists,
    SlideWork,
)

Record = dict[str, object]
_STATS, _STAT_TEXTS = "stats", ("value", "label", "detail")
_HASH_LENGTH = 32
_MASK = str.maketrans("()", "\ue000\ue001")
_UNMASK = str.maketrans("\ue000\ue001", "()")
_NO_MASKS = str.maketrans("", "", "\ue000\ue001")


def record_index(record: Mapping[str, object]) -> int:
    """The slide number of a record."""
    index = record.get(SLIDE_INDEX_KEY)
    return index if isinstance(index, int) else 0


def _has_text(payload: Mapping[str, object], path: str) -> bool:
    """Whether ``path`` is a text of the payload; an empty one counts."""
    return bool(text_at(payload, path)) or with_text(payload, path, "x") != payload


def editable_paths(payload: Mapping[str, object]) -> list[str]:
    """The texts of one language of a slide, in the order a reader meets them."""
    stats = payload.get(_STATS)
    numbers = [
        f"{_STATS}[{index}].{name}"
        for index in range(len(stats) if isinstance(stats, list) else 0)
        for name in _STAT_TEXTS
    ]
    paths = [*visible_paths(payload), *numbers]
    return [path for path in paths if _has_text(payload, path)]


def work_from_records(
    records: Sequence[Record], *, approved: bool
) -> tuple[SlideWork, ...]:
    """The carousel's own slides, as the editor starts from them."""
    found = []
    for record in records:
        payloads = {
            language: as_dict(record.get(key)) or {}
            for language, key in PAYLOAD_KEYS.items()
        }
        texts = {
            language: {path: text_at(each, path) for path in editable_paths(each)}
            for language, each in payloads.items()
        }
        sizes = clean_text_sizes(record.get(TEXT_SIZES_KEY)) or {}
        look, lists = clean_look(record.get(LOOK_KEY)), lists_of(record)
        labels = labels_on(record)
        for language, own in texts.items():
            if payloads[language]:
                own.update({p: "" for p in list_paths(lists) if p not in own})
                own.update(labels[language])
        found.append(
            SlideWork(record_index(record), texts, sizes, approved, look, lists)
        )
    return tuple(found)


def fingerprint(slides: Sequence[SlideWork]) -> str:
    """A name for exactly these texts, sizes and looks.

    Icons and labels are left out: drafts kept before they could change stay open.
    """
    content = [
        replace(
            slide, texts=without_labels(slide.texts), approved=False, lists=None
        ).as_json()
        for slide in slides
    ]
    text = json.dumps(content, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:_HASH_LENGTH]


def records_with_work(
    records: Sequence[Record], slides: Sequence[SlideWork]
) -> list[Record]:
    """``records`` with the texts, sizes and looks of ``slides``."""
    by_index = {slide.index: slide for slide in slides}
    return [
        _written(record, by_index[index])
        if (index := record_index(record)) in by_index
        else record
        for record in records
    ]


def _written(record: Record, slide: SlideWork) -> Record:
    updated, lists = dict(record), (lists_of(record), slide.lists or {})
    for language, key in PAYLOAD_KEYS.items():
        stored = as_dict(record.get(key)) or {}
        texts = slide.texts.get(language, {})
        payload = with_lists(stored, texts, lists) if stored else stored
        for path, text in texts.items():
            if not is_label(path) and text != text_at(payload, path):
                payload = with_text(payload, path, text)
        if payload != stored:
            updated[key] = payload
    if (visual := with_labels(record, slide)) is not None:
        updated[VISUAL_KEY] = visual
    if (clean_text_sizes(record.get(TEXT_SIZES_KEY)) or {}) != slide.sizes:
        updated[TEXT_SIZES_KEY] = {
            language: dict(steps) for language, steps in slide.sizes.items()
        }
    if (clean_look(record.get(LOOK_KEY)) or {}) != (slide.look or {}):
        updated[LOOK_KEY] = dict(slide.look or {})
    return updated


def look_with_added(slide: SlideWork) -> SlideLook | None:
    """The look of a slide, with a place for each text a person added to it."""
    added = [
        {"title": icon or ADDED_KEY} for icon in (slide.lists or {}).get(ADDED_KEY, ())
    ]
    return drawn_look({LOOK_KEY: slide.look, ADDED_KEY: added})


def changed_slides(
    before: Sequence[SlideWork], after: Sequence[SlideWork]
) -> frozenset[int]:
    """The slides that would be drawn differently."""
    known = {slide.index: slide for slide in before}
    return frozenset(
        slide.index
        for slide in after
        if slide.index not in known or not slide.same_content(known[slide.index])
    )


def newly_approved(
    before: Sequence[SlideWork], after: Sequence[SlideWork]
) -> frozenset[int]:
    """The slides approved now and not before."""
    known = {slide.index for slide in before if slide.approved}
    return frozenset(
        slide.index for slide in after if slide.approved and slide.index not in known
    )


def accept(
    saved: Sequence[SlideWork], sent: Sequence[SlideWork]
) -> tuple[SlideWork, ...]:
    """The slides to save: every one of ``saved``, with what ``sent`` changes.

    A slide not sent keeps its work. An approved slide sent as approved must be
    unchanged. Only a changed text is cleaned, so opening a slide never rewrites it.
    """
    changes = {slide.index: slide for slide in sent}
    if not changes.keys() <= {slide.index for slide in saved}:
        raise EditorRefusalError(CODE_UNKNOWN_TEXT)
    return tuple(
        _accepted(slide, changes[slide.index]) if slide.index in changes else slide
        for slide in saved
    )


def _accepted(saved: SlideWork, sent: SlideWork) -> SlideWork:
    lists = accepted_lists(saved, sent.lists)
    places = {
        language: _places(own, lists, sent.texts.get(language, {}))
        for language, own in saved.texts.items()
        if own
    }
    for language, given in sent.texts.items():
        if not given.keys() <= places.get(language, {}).keys():
            raise EditorRefusalError(CODE_UNKNOWN_TEXT, saved.index)
    texts = {
        language: _typed(places.get(language, {}), sent.texts.get(language, {}))
        for language in saved.texts
    }
    sizes = {
        language: known
        for language, steps in (clean_text_sizes(sent.sizes) or {}).items()
        if (known := _sized(steps, texts.get(language, {})))
    }
    look = saved.look if sent.look is None else clean_look(sent.look)
    result = SlideWork(saved.index, texts, sizes, sent.approved, look, lists)
    if saved.approved and sent.approved and not result.same_content(saved):
        raise EditorRefusalError(CODE_SLIDE_LOCKED, saved.index)
    return result


def _sized(steps: Mapping[str, int], texts: Mapping[str, str]) -> dict[str, int]:
    """The steps of the texts there are; handwriting always fills its label."""
    return {p: step for p, step in steps.items() if p in texts and not is_label(p)}


def _places(
    own: Mapping[str, str], lists: Lists, other: Mapping[str, str]
) -> dict[str, str]:
    """The texts there are to write: those outside the lists and those of each point.

    ``other`` may have labels where every labelled point is gone from ``own``.
    """
    gone = {*lists, ADDED_KEY}
    kept = {path: text for path, text in own.items() if list_of(path) not in gone}
    points = [*list_paths(lists), *label_paths(lists, (*own, *other))]
    return kept | {path: own.get(path, "") for path in points}


def _typed(saved: Mapping[str, str], sent: Mapping[str, str]) -> dict[str, str]:
    """``saved`` with what was typed; a text that only moved is kept to the letter."""
    known = set(saved.values())
    typed = {}
    for path, text in saved.items():
        given = sent.get(path, text)
        if is_label(path):
            typed[path] = written_label(given)
        else:
            typed[path] = given if given in known else _clean(text, given)
    return typed


def _shared(one: str, other: str) -> int:
    """How many characters both start with."""
    pairs = zip(one, other, strict=False)
    return sum(1 for _ in takewhile(lambda pair: pair[0] == pair[1], pairs))


def _clean(saved: str, sent: str) -> str:
    """The text as it may be stored; parentheses the change did not touch stay."""
    if sent == saved:
        return saved
    typed = sent.translate(_NO_MASKS)
    start = _shared(saved, typed)
    end = len(typed) - _shared(saved[start:][::-1], typed[start:][::-1])
    masked = (
        typed[:start].translate(_MASK) + typed[start:end] + typed[end:].translate(_MASK)
    )
    return sanitize_edited_copy(masked).translate(_UNMASK)


def _older_lists(slide: SlideWork, old: SlideWork) -> Lists:
    """The lists of ``slide``, with the points they had in ``old``."""
    known = old.lists or {}
    lists = {name: known.get(name, own) for name, own in (slide.lists or {}).items()}
    return with_added(lists, known.get(ADDED_KEY, ()))


def _older_texts(
    own: Mapping[str, str],
    older: tuple[Mapping[str, str], Lists],
    moved: Mapping[str, str],
) -> dict[str, str]:
    """The older texts on the places of ``own``; ``moved`` tells whose label it was."""
    then, lists = older
    return {
        path: then[path]
        if path in then
        else own.get(moved.get(path, ""), "")
        if is_label(path)
        else text
        for path, text in _places(own, lists, then).items()
    }


def placed_on(
    current: Sequence[SlideWork], older: Sequence[SlideWork]
) -> tuple[SlideWork, ...]:
    """An older version on the slides there are now; what has no place is left out."""
    known = {slide.index: slide for slide in older}
    placed = []
    for slide in current:
        old = known.get(slide.index)
        if old is None:
            placed.append(slide)
            continue
        lists = _older_lists(slide, old)
        moved = labels_then(slide.texts, old.texts, lists)
        texts = {
            language: _older_texts(own, (old.texts.get(language, {}), lists), moved)
            for language, own in slide.texts.items()
        }
        placed.append(replace(old, texts=texts, lists=lists))
    return tuple(placed)


__all__ = [
    "PAYLOAD_KEYS",
    "Record",
    "accept",
    "changed_slides",
    "editable_paths",
    "fingerprint",
    "look_with_added",
    "newly_approved",
    "placed_on",
    "record_index",
    "records_with_work",
    "work_from_records",
]
