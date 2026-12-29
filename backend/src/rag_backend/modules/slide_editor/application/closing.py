"""The last slide's line in the editor.

The slide says its studio's sentence until someone writes another one. The editor
offers that sentence as a text like the others, and only a changed one is stored.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import replace

from rag_backend.application.services.carousel.localized_slide_builder import as_dict
from rag_backend.application.services.carousel_template.identity import (
    SlideIdentity,
    slide_identity,
)
from rag_backend.domain.closing_line import CLOSING_LINE_KEY, own_closing_line
from rag_backend.domain.constants.carousel import SLIDE_TYPE_CTA
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.slide_look import Signature, look_of
from rag_backend.modules.slide_editor.application.lists import PAYLOAD_KEYS
from rag_backend.modules.slide_editor.application.work import Record, record_index
from rag_backend.modules.slide_editor.domain.models import SlideWork

_SLIDE_TYPE = "slide_type"
_ANY_HANDLE = "any_handle"
_HANDLE = r"@[\w.-]+"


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
                    CLOSING_LINE_KEY: own_closing_line(own.get(CLOSING_LINE_KEY))
                    or _sentence(project, slide, language),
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
    works = {slide.index: slide for slide in slides}
    return [
        _written(record, works[index], project)
        if _closes(record) and (index := record_index(record)) in works
        else record
        for record in records
    ]


def following_signature(
    saved: Sequence[SlideWork], sent: Sequence[SlideWork], project: CarouselProject
) -> tuple[SlideWork, ...]:
    """``sent``, where a sentence nobody wrote names the handle of a new signature."""
    before = {slide.index: slide for slide in saved}
    return tuple(
        _followed(before[slide.index], slide, project)
        if slide.index in before
        and _signature(slide) != _signature(before[slide.index])
        else slide
        for slide in sent
    )


def _followed(
    before: SlideWork, slide: SlideWork, project: CarouselProject
) -> SlideWork:
    texts = {
        language: {**own, CLOSING_LINE_KEY: _sentence(project, slide, language)}
        if own.get(CLOSING_LINE_KEY) == _sentence(project, before, language)
        or _is_sentence(project, own.get(CLOSING_LINE_KEY, ""), language)
        else own
        for language, own in slide.texts.items()
    }
    return replace(slide, texts=texts)


def _is_sentence(project: CarouselProject, line: str, language: str) -> bool:
    """Whether ``line`` is the carousel's sentence, with any handle or none.

    A page that changes the handle twice before the first answer still sends the
    sentence with an earlier one.
    """
    identity = slide_identity(project)
    named, unnamed = (
        replace(identity, handle=handle).cta_sentence(project.cta_goal, language)
        for handle in (_ANY_HANDLE, "")
    )
    shape = _HANDLE.join(re.escape(part) for part in named.split(f"@{_ANY_HANDLE}"))
    return line == unnamed or re.fullmatch(shape, line) is not None


def _signature(slide: SlideWork) -> Signature:
    look = look_of(slide.look)
    return (look.signature if look else None) or Signature()


def signed_as(project: CarouselProject, slide: SlideWork) -> SlideIdentity:
    """Who signs the last slide as it is edited now."""
    return slide_identity(project, _signature(slide))


def _sentence(project: CarouselProject, slide: SlideWork, language: str) -> str:
    return signed_as(project, slide).cta_sentence(project.cta_goal, language)


def missing_signature(slide: SlideWork, project: CarouselProject) -> tuple[str, ...]:
    """What a persona has not filled in and nobody left out on purpose."""
    if project.author_identity is None:
        return ()
    signature, signed = _signature(slide), signed_as(project, slide)
    parts = (
        ("name", signed.name, signature.name),
        ("handle", signed.handle, signature.handle),
    )
    return tuple(part for part, shown, own in parts if not shown and own is None)


def _closes(record: Record) -> bool:
    return record.get(_SLIDE_TYPE) == SLIDE_TYPE_CTA


def _written(record: Record, slide: SlideWork, project: CarouselProject) -> Record:
    updated = dict(record)
    for language, key in PAYLOAD_KEYS.items():
        payload = as_dict(record.get(key))
        line = slide.texts.get(language, {}).get(CLOSING_LINE_KEY)
        if not payload or line is None:
            continue
        kept = {
            name: each for name, each in payload.items() if name != CLOSING_LINE_KEY
        }
        own = own_closing_line(line)
        if own is not None and own != _sentence(project, slide, language):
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


__all__ = [
    "empty_closing_lines",
    "following_signature",
    "missing_signature",
    "signed_as",
    "with_closing_lines",
    "write_closing_lines",
]
