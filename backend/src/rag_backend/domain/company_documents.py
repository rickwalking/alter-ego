"""A document of a company as a source of its carousels. Pure.

It is the company's own word. It says so wherever it is shown or read, and where claims
are checked it backs no law, article or figure, and no slide may cite it.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from rag_backend.domain.citations import (
    CITATION_KEY,
    CITATION_LABEL,
    CITATION_LABEL_EN,
    CITATION_LABEL_MAX_CHARS,
    CITATION_SOURCE_ID,
    clean_citation,
    source_ids,
)
from rag_backend.domain.constants.source_reference import (
    SOURCE_KEY_CONTENT,
    SOURCE_KEY_TITLE,
)

COMPANY_DOCUMENT_TYPE = "company_document"
SOURCE_KEY_TYPE = "source_type"
DOCUMENT_TITLE = "Documento da empresa: {}"
DOCUMENT_TITLE_EN = "Company document: {}"
DOCUMENT_NOTE = "Texto de um documento da própria empresa. Não é uma fonte oficial."
DOCUMENT_SITE = "documento da própria empresa, não é fonte oficial"
_APART = "\n\n"
_GOES_ON = "…"


def document_source(title: str, passages: Sequence[str]) -> dict[str, str]:
    """The source a carousel keeps of a document: its name and what was found in it."""
    return {
        SOURCE_KEY_TITLE: DOCUMENT_TITLE.format(title),
        SOURCE_KEY_CONTENT: _APART.join([DOCUMENT_NOTE, *passages]),
        SOURCE_KEY_TYPE: COMPANY_DOCUMENT_TYPE,
    }


def is_company_document(source: Mapping[str, object]) -> bool:
    """Whether the source is a document of the company itself."""
    return source.get(SOURCE_KEY_TYPE) == COMPANY_DOCUMENT_TYPE


def official_texts(sources: Sequence[Mapping[str, object]]) -> list[str]:
    """The text of each source, in its place, and nothing for a company's document."""
    return [
        "" if is_company_document(each) else str(each.get(SOURCE_KEY_CONTENT) or "")
        for each in sources
    ]


def _label(pattern: str, title: str) -> str:
    label = pattern.format(title)
    if len(label) <= CITATION_LABEL_MAX_CHARS:
        return label
    return label[: CITATION_LABEL_MAX_CHARS - 1].rstrip() + _GOES_ON


def with_document_names(
    slides: Sequence[dict[str, object]], sources: Sequence[Mapping[str, object]]
) -> list[dict[str, object]]:
    """The slides, where each one that cites a document says whose it is."""
    start = DOCUMENT_TITLE.format("")
    titles = {
        source_id: str(source.get(SOURCE_KEY_TITLE) or "").removeprefix(start)
        for source_id, source in zip(source_ids(len(sources)), sources, strict=True)
        if is_company_document(source)
    }
    named = []
    for slide in slides:
        citation = clean_citation(slide.get(CITATION_KEY))
        title = titles.get(citation[CITATION_SOURCE_ID]) if citation else None
        if citation is None or title is None:
            named.append(slide)
            continue
        label = {
            CITATION_LABEL: _label(DOCUMENT_TITLE, title),
            CITATION_LABEL_EN: _label(DOCUMENT_TITLE_EN, title),
        }
        named.append({**slide, CITATION_KEY: {**citation, **label}})
    return named


__all__ = [
    "COMPANY_DOCUMENT_TYPE",
    "DOCUMENT_NOTE",
    "DOCUMENT_SITE",
    "document_source",
    "is_company_document",
    "official_texts",
    "with_document_names",
]
