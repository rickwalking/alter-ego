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
from rag_backend.application.services.carousel.localized_slide_builder import (
    PRESENTATION_EN_KEY,
    PRESENTATION_PT_KEY,
    as_dict,
)
from rag_backend.application.services.carousel.owner_autofix_paths import (
    text_at,
    visible_paths,
    with_text,
)
from rag_backend.domain.copy_sanitize import sanitize_edited_copy
from rag_backend.domain.models.slide_look import LOOK_KEY, clean_look
from rag_backend.domain.text_sizes import TEXT_SIZES_KEY, clean_text_sizes
from rag_backend.modules.slide_editor.constants import (
    CODE_SLIDE_LOCKED,
    CODE_UNKNOWN_TEXT,
)
from rag_backend.modules.slide_editor.domain.models import (
    EditorRefusalError,
    SlideWork,
)

Record = dict[str, object]
PAYLOAD_KEYS = {"pt": PRESENTATION_PT_KEY, "en": PRESENTATION_EN_KEY}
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
        look = clean_look(record.get(LOOK_KEY))
        found.append(SlideWork(record_index(record), texts, sizes, approved, look))
    return tuple(found)


def fingerprint(slides: Sequence[SlideWork]) -> str:
    """A name for exactly these texts, sizes and looks."""
    content = [replace(slide, approved=False).as_json() for slide in slides]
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
    updated = dict(record)
    for language, key in PAYLOAD_KEYS.items():
        payload = as_dict(record.get(key)) or {}
        for path, text in slide.texts.get(language, {}).items():
            if text != text_at(payload, path):
                payload = with_text(payload, path, text)
                updated[key] = payload
    if (clean_text_sizes(record.get(TEXT_SIZES_KEY)) or {}) != slide.sizes:
        updated[TEXT_SIZES_KEY] = {
            language: dict(steps) for language, steps in slide.sizes.items()
        }
    if (clean_look(record.get(LOOK_KEY)) or {}) != (slide.look or {}):
        updated[LOOK_KEY] = dict(slide.look or {})
    return updated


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
    for language, given in sent.texts.items():
        if not given.keys() <= saved.texts.get(language, {}).keys():
            raise EditorRefusalError(CODE_UNKNOWN_TEXT, saved.index)
    texts = {
        language: {
            path: _clean(text, sent.texts.get(language, {}).get(path, text))
            for path, text in own.items()
        }
        for language, own in saved.texts.items()
    }
    sizes = {
        language: known
        for language, steps in (clean_text_sizes(sent.sizes) or {}).items()
        if (known := {p: s for p, s in steps.items() if p in texts.get(language, {})})
    }
    look = saved.look if sent.look is None else clean_look(sent.look)
    result = SlideWork(saved.index, texts, sizes, sent.approved, look)
    if saved.approved and sent.approved and not result.same_content(saved):
        raise EditorRefusalError(CODE_SLIDE_LOCKED, saved.index)
    return result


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
        texts = {
            language: {
                path: old.texts.get(language, {}).get(path, text)
                for path, text in own.items()
            }
            for language, own in slide.texts.items()
        }
        placed.append(replace(old, texts=texts))
    return tuple(placed)


__all__ = [
    "PAYLOAD_KEYS",
    "Record",
    "accept",
    "changed_slides",
    "editable_paths",
    "fingerprint",
    "newly_approved",
    "placed_on",
    "record_index",
    "records_with_work",
    "work_from_records",
]
