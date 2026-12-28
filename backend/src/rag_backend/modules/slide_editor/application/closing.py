"""The last slide's line in the editor.

The slide says its studio's sentence until someone writes another one. The editor
offers that sentence as a text like the others, and only a changed one is stored.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import replace

from rag_backend.application.services.carousel.localized_slide_builder import as_dict
from rag_backend.application.services.carousel_template.identity import closing_line
from rag_backend.domain.closing_line import CLOSING_LINE_KEY, own_closing_line
from rag_backend.domain.constants.carousel import SLIDE_TYPE_CTA
from rag_backend.domain.models import CarouselProject
from rag_backend.modules.slide_editor.application.lists import PAYLOAD_KEYS
from rag_backend.modules.slide_editor.application.work import Record, record_index
from rag_backend.modules.slide_editor.domain.models import SlideWork

_SLIDE_TYPE = "slide_type"


def with_closing_lines(
    slides: Sequence[SlideWork], records: Sequence[Record], project: CarouselProject
) -> tuple[SlideWork, ...]:
    """``slides``, where the last one has its line in each language it is written in."""
    closing = {record_index(record) for record in records if _closes(record)}
    return tuple(
        replace(
            slide,
            texts={
                language: {
                    **own,
                    CLOSING_LINE_KEY: closing_line(own, project, language),
                }
                if own
                else own
                for language, own in slide.texts.items()
            },
        )
        if slide.index in closing
        else slide
        for slide in slides
    )


def write_closing_lines(
    records: Sequence[Record], slides: Sequence[SlideWork], project: CarouselProject
) -> list[Record]:
    """``records`` with the lines of ``slides`` that are not the studio's sentence."""
    works = {slide.index: slide.texts for slide in slides}
    return [
        _written(record, works[index], project)
        if _closes(record) and (index := record_index(record)) in works
        else record
        for record in records
    ]


def _closes(record: Record) -> bool:
    return record.get(_SLIDE_TYPE) == SLIDE_TYPE_CTA


def _written(
    record: Record, texts: Mapping[str, Mapping[str, str]], project: CarouselProject
) -> Record:
    updated = dict(record)
    for language, key in PAYLOAD_KEYS.items():
        payload = as_dict(record.get(key))
        line = texts.get(language, {}).get(CLOSING_LINE_KEY)
        if not payload or line is None:
            continue
        kept = {
            name: each for name, each in payload.items() if name != CLOSING_LINE_KEY
        }
        own = own_closing_line(line)
        if own is not None and own != closing_line({}, project, language):
            kept[CLOSING_LINE_KEY] = own
        updated[key] = kept
    return updated


def empty_closing_lines(
    slide: SlideWork, languages: Sequence[str]
) -> list[tuple[str, str]]:
    """The (language, path) of a closing line somebody emptied."""
    return [
        (language, CLOSING_LINE_KEY)
        for language in languages
        if not slide.texts.get(language, {}).get(CLOSING_LINE_KEY, "-").strip()
    ]


__all__ = ["empty_closing_lines", "with_closing_lines", "write_closing_lines"]
