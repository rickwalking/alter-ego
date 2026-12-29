"""The source a slide names, as a text of the editor.

It is stored with the slide's citation, which keeps naming the same source: a person
changes how it is called, not which one it is. The template of a company draws the
source it checked, so nobody rewrites that one here.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import replace

from rag_backend.domain.citations import (
    CITATION_KEY,
    CITATION_LABEL,
    CITATION_LABEL_EN,
    CITATION_LABEL_MAX_CHARS,
    SOURCE_LINE_KEY,
    clean_citation,
    source_line,
    usable_label,
)
from rag_backend.domain.constants.carousel import LANGUAGE_EN, LANGUAGE_PT
from rag_backend.domain.constants.visual_templates import TEMPLATE_ETIQUETA
from rag_backend.domain.models import CarouselProject
from rag_backend.modules.business_profile import carousel_profile
from rag_backend.modules.slide_editor.application.work import Record, record_index
from rag_backend.modules.slide_editor.domain.models import SlideWork


def _is_checked(project: CarouselProject) -> bool:
    return carousel_profile(project).visual.template == TEMPLATE_ETIQUETA


def with_source_lines(
    slides: Sequence[SlideWork], records: Sequence[Record], project: CarouselProject
) -> tuple[SlideWork, ...]:
    """``slides``, each with the name of its source in the languages it has."""
    if _is_checked(project):
        return tuple(slides)
    cited = {record_index(record): record.get(CITATION_KEY) for record in records}
    return tuple(_offered(slide, cited.get(slide.index)) for slide in slides)


def _offered(slide: SlideWork, citation: object) -> SlideWork:
    texts = {
        language: {**own, SOURCE_LINE_KEY: line}
        if own and (line := source_line(citation, language))
        else own
        for language, own in slide.texts.items()
    }
    return replace(slide, texts=texts)


def write_source_lines(
    records: Sequence[Record], slides: Sequence[SlideWork], project: CarouselProject
) -> list[Record]:
    """``records`` with the names of the sources as ``slides`` have them."""
    if _is_checked(project):
        return list(records)
    works = {slide.index: slide.texts for slide in slides}
    return [_written(each, works.get(record_index(each), {})) for each in records]


def _written(record: Record, texts: Mapping[str, Mapping[str, str]]) -> Record:
    """The record with the names that can be stored; another keeps the stored one."""
    raw = record.get(CITATION_KEY)
    citation = clean_citation(raw)
    if citation is None:
        return record
    names = {
        language: usable_label(texts.get(language, {}).get(SOURCE_LINE_KEY))
        or source_line(citation, language)
        or ""
        for language in (LANGUAGE_PT, LANGUAGE_EN)
    }
    renamed = {**citation, CITATION_LABEL: names[LANGUAGE_PT]}
    renamed.pop(CITATION_LABEL_EN, None)
    if names[LANGUAGE_EN] != names[LANGUAGE_PT]:
        renamed[CITATION_LABEL_EN] = names[LANGUAGE_EN]
    return record if renamed == citation else {**record, CITATION_KEY: renamed}


def empty_source_lines(
    slide: SlideWork, languages: Sequence[str]
) -> list[tuple[str, str]]:
    """The (language, path) of a source somebody left without a name."""
    return [
        (language, SOURCE_LINE_KEY)
        for language in languages
        if not slide.texts.get(language, {}).get(SOURCE_LINE_KEY, "-").strip()
    ]


def long_source_lines(
    slide: SlideWork, languages: Sequence[str]
) -> list[tuple[str, str]]:
    """The (language, path) of a source whose name is too long to be stored."""
    return [
        (language, SOURCE_LINE_KEY)
        for language in languages
        if len(slide.texts.get(language, {}).get(SOURCE_LINE_KEY, ""))
        > CITATION_LABEL_MAX_CHARS
    ]


__all__ = [
    "empty_source_lines",
    "long_source_lines",
    "with_source_lines",
    "write_source_lines",
]
