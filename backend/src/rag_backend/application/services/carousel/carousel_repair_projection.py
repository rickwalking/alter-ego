"""Map repaired localized slides to/from the ``carousel_slides`` projection.

The completed-project repair path reads its source of truth from the
persisted ``carousel_slides`` rows (authority rule: completed → projection
authoritative), reconstructs the canonical localized-slide records the
deterministic pipeline validates, then writes back the copy that changed.

A record carries only the visible copy. It is compared with the record its row
gives, and only the fields that differ are written: the longer notes, the image
prompt and every other extra stay as stored, and an unchanged row is not touched.

The row has no ``actions`` column: ``_structured_from_presentation`` stores a
closing slide's actions under ``features``. Reading a closing row back maps
them to ``actions`` again (the autofix wrote the row's ``features``
into the checkpoint, so prod carousel 5344b6c6 slide 6 kept its closing items
under the wrong key). An English that still has both lists gives the drawn one, and
the next change of the slide leaves only that one in the row.
"""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from dataclasses import replace
from typing import Protocol

from rag_backend.application.services.carousel.closing_actions import (
    closing_of_row,
    stored_closing,
)
from rag_backend.application.services.carousel.editorial_distribution_constants import (
    SLIDE_INDEX_KEY,
)
from rag_backend.application.services.carousel.editorial_distribution_slide import (
    SlideDataFromDraftInput,
    _slide_data_from_draft,
)
from rag_backend.application.services.carousel.localized_slide_builder import (
    PRESENTATION_EN_KEY,
    PRESENTATION_PT_KEY,
    STRUCTURED_EXTRA_KEYS,
    as_dict,
)
from rag_backend.application.services.carousel.types import (
    COPY_EXTRAS_FIELDS,
    SlideData,
    english_body,
)
from rag_backend.domain.citations import CITATION_KEY, with_citation
from rag_backend.domain.closing_line import CLOSING_LINE_KEY
from rag_backend.domain.models.carousel import CarouselSlide
from rag_backend.domain.models.slide_look import STYLING_KEYS, with_styling
from rag_backend.domain.slide_additions import ADDED_KEY
from rag_backend.domain.slide_objects import VISUAL_KEY, with_visual

_SLIDE_TYPE_KEY = "slide_type"
_HEADING_KEY = "heading"
_BODY_KEY = "body"
_TRANSLATION_EN_KEY = "translation_en"
_CONTENT_KIND_KEY = "content_kind"
_TEXT_KEYS = (_HEADING_KEY, _BODY_KEY)


class SlideWriter(Protocol):
    """Stages one slide row; the caller commits."""

    async def update_slide(self, slide: CarouselSlide) -> None:
        """Write ``slide`` onto its row without committing."""
        ...


def _locale_payload(
    copy: tuple[str, str, str],
    structured_source: dict[str, object],
) -> dict[str, object]:
    """Build a canonical locale payload from ``(type, heading, body)`` + extras."""
    slide_type, heading, body = copy
    payload: dict[str, object] = {
        _SLIDE_TYPE_KEY: slide_type,
        _HEADING_KEY: heading,
        _BODY_KEY: body,
    }
    for key in STRUCTURED_EXTRA_KEYS:
        value = structured_source.get(key)
        if value is not None:
            payload[key] = value
    return closing_of_row(payload, slide_type)


def _localized_record_from_slide(slide: CarouselSlide) -> dict[str, object]:
    """Reconstruct one canonical localized-slide record from a persisted row."""
    extras = slide.extras or {}
    translation_en = as_dict(extras.get(_TRANSLATION_EN_KEY)) or {}
    record: dict[str, object] = {
        SLIDE_INDEX_KEY: slide.slide_number,
        _SLIDE_TYPE_KEY: slide.slide_type,
        PRESENTATION_PT_KEY: _locale_payload(
            (slide.slide_type, slide.heading, slide.body), dict(extras)
        ),
        PRESENTATION_EN_KEY: _locale_payload(
            (
                slide.slide_type,
                str(translation_en.get(_HEADING_KEY) or slide.heading),
                english_body(translation_en, slide.body),
            ),
            translation_en,
        ),
    }
    return with_styling(with_visual(with_citation(record, extras), extras), extras)


def localized_from_slides(slides: list[CarouselSlide]) -> list[dict[str, object]]:
    """Build canonical localized-slide records from persisted projection rows."""
    return [_localized_record_from_slide(slide) for slide in slides]


def _slide_data(slide: CarouselSlide, record: dict[str, object]) -> SlideData:
    """The row copy ``record`` stands for."""
    return _slide_data_from_draft(
        SlideDataFromDraftInput(
            draft=record,
            slide_number=slide.slide_number,
            slide_type=slide.slide_type,
            translations_en={},
        )
    )


def _pt_copy(data: SlideData) -> dict[str, object]:
    """The Portuguese copy: heading, body, the cards and the opening strip."""
    return {key: getattr(data, key) for key in (*_TEXT_KEYS, *COPY_EXTRAS_FIELDS)}


def _with_changes(
    stored: Mapping[str, object],
    before: Mapping[str, object],
    after: Mapping[str, object],
) -> dict[str, object]:
    """``stored`` with the copy that differs between ``before`` and ``after``.

    Cards that are gone are dropped, together with the content kind that names them;
    an emptied heading or body is stored empty.
    """
    merged = dict(stored)
    for key in _TEXT_KEYS:
        if after.get(key) != before.get(key):
            merged[key] = after.get(key)
    for key in COPY_EXTRAS_FIELDS:
        value = after.get(key) or None
        if value == (before.get(key) or None):
            continue
        if key not in {ADDED_KEY, CLOSING_LINE_KEY}:
            merged.pop(_CONTENT_KIND_KEY, None)
        merged.pop(key, None)
        if value is not None:
            merged[key] = value
    return merged


def _apply_record_to_slide(slide: CarouselSlide, record: dict[str, object]) -> bool:
    """Write the copy ``record`` changes onto the row; False when it changes none."""
    current = _localized_record_from_slide(slide)
    before = _slide_data(slide, current)
    after = _slide_data(slide, {**current, **record})
    stored: dict[str, object] = {
        **(slide.extras or {}),
        _HEADING_KEY: slide.heading,
        _BODY_KEY: slide.body,
    }
    copy = _with_changes(stored, _pt_copy(before), _pt_copy(after))
    stored_en = stored_closing(
        as_dict(stored.get(_TRANSLATION_EN_KEY)) or {}, slide.slide_type
    )
    translation = _with_changes(
        stored_en, before.translation_en or {}, after.translation_en or {}
    )
    if translation != stored_en:
        copy[_TRANSLATION_EN_KEY] = translation
    for key in STYLING_KEYS:
        if key in record:
            copy.pop(key, None)
            copy = with_styling(copy, {key: record[key]})
    if CITATION_KEY in record and record[CITATION_KEY] != current.get(CITATION_KEY):
        copy = with_citation(copy, record)
    if VISUAL_KEY in record and record[VISUAL_KEY] != current.get(VISUAL_KEY):
        copy = with_visual(copy, record)
    if copy == stored:
        return False
    if translation:
        copy[_TRANSLATION_EN_KEY] = translation
    slide.heading = str(copy.pop(_HEADING_KEY))
    slide.body = str(copy.pop(_BODY_KEY))
    slide.extras = copy or None
    return True


def slide_with_copy(slide: CarouselSlide, record: dict[str, object]) -> CarouselSlide:
    """``slide`` as it would be stored with ``record``; the given row is untouched."""
    written = replace(slide, extras=deepcopy(slide.extras))
    _apply_record_to_slide(written, record)
    return written


async def apply_localized_to_slides(
    writer: SlideWriter,
    slides: list[CarouselSlide],
    repaired_records: list[dict[str, object]],
) -> tuple[int, ...]:
    """Write changed copy to the matching rows; the numbers of the rows written."""
    records_by_number = {
        record.get(SLIDE_INDEX_KEY): record for record in repaired_records
    }
    updated: list[int] = []
    for slide in slides:
        record = records_by_number.get(slide.slide_number)
        if record is None or not _apply_record_to_slide(slide, record):
            continue
        await writer.update_slide(slide)
        updated.append(slide.slide_number)
    return tuple(updated)


__all__ = [
    "apply_localized_to_slides",
    "localized_from_slides",
    "slide_with_copy",
]
