"""The source a slide's rule comes from: a source id and a short label.

One citation serves both languages, so PT and EN always name the same source. A person
may write that name another way in English; ``label_en`` is there only then.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from typing import TypeAlias

from rag_backend.domain.constants.carousel import LANGUAGE_EN
from rag_backend.domain.constants.presentation_roles import CITED_ROLES

CitationCheck: TypeAlias = Callable[[str, str], bool]

CITATION_KEY = "citation"
CITATION_SOURCE_ID = "source_id"
CITATION_LABEL = "label"
CITATION_LABEL_EN = "label_en"
SOURCE_LINE_KEY = "source_line"
"""The name of the source as a text of the slide."""

CITATION_LABEL_MAX_CHARS = 60
ERR_OUTLINE_CITATION_MISSING = "outline_citation_missing"
ERR_OUTLINE_SLIDE_COUNT = "outline_slide_count_invalid"
ERR_SOURCES_REQUIRED = "outline_sources_required"
_ADDRESS = re.compile(
    r"(?:(?:[\w-]+\.)+[^\W\d_]{2,}|\d{1,3}(?:\.\d{1,3}){3}|localhost)(?::\d+)?(?:/.*)?"
)
_SCHEME = "://"
_AROUND_ADDRESS = "()[]<>\"'.,;*_"
_LEAD_IN = ":"
_WORD = re.compile(r"\w")
_SOURCE_ID = "S{}"
_SOURCE_BLOCK = "[{}] {}"


def source_ids(count: int) -> tuple[str, ...]:
    """The ids of ``count`` sources, in order: S1, S2, ..."""
    return tuple(_SOURCE_ID.format(number) for number in range(1, count + 1))


def _supports_a_rule(word: str) -> bool:
    """Whether ``word`` is text, not an address or the "Fonte:" in front of one."""
    bare = word.strip(_AROUND_ADDRESS)
    if not _WORD.search(bare) or bare.endswith(_LEAD_IN):
        return False
    return _SCHEME not in bare and _ADDRESS.fullmatch(bare) is None


def citable_ids(texts: Sequence[str]) -> tuple[str, ...]:
    """The ids of the sources that have text to support a rule.

    A page that could not be read keeps only its URL as content, so a source that is
    nothing but addresses has no id.
    """
    ids = source_ids(len(texts))
    return tuple(
        source_id
        for source_id, text in zip(ids, texts, strict=True)
        if any(_supports_a_rule(word) for word in text.split())
    )


def numbered_sources(texts: Sequence[str]) -> list[str]:
    """Each source text under the id a citation must use."""
    ids = source_ids(len(texts))
    return [
        _SOURCE_BLOCK.format(source_id, text)
        for source_id, text in zip(ids, texts, strict=True)
    ]


def clean_citation(raw: object) -> dict[str, str] | None:
    """The citation in ``raw``, or None when it lacks an id or a usable label."""
    if not isinstance(raw, dict):
        return None
    source_id = raw.get(CITATION_SOURCE_ID)
    label = raw.get(CITATION_LABEL)
    if not isinstance(source_id, str) or not isinstance(label, str):
        return None
    cleaned_id, cleaned_label = source_id.strip(), " ".join(label.split())
    if not cleaned_id or not 0 < len(cleaned_label) <= CITATION_LABEL_MAX_CHARS:
        return None
    cleaned = {CITATION_SOURCE_ID: cleaned_id, CITATION_LABEL: cleaned_label}
    english = usable_label(raw.get(CITATION_LABEL_EN))
    return {**cleaned, CITATION_LABEL_EN: english} if english else cleaned


def usable_label(raw: object) -> str | None:
    """The name of a source as it may be stored; None when it is empty or too long."""
    label = " ".join(raw.split()) if isinstance(raw, str) else ""
    return label if 0 < len(label) <= CITATION_LABEL_MAX_CHARS else None


def source_line(raw: object, language: str) -> str | None:
    """What a slide says of its source in ``language``; None without a citation."""
    citation = clean_citation(raw)
    if citation is None:
        return None
    label = citation[CITATION_LABEL]
    return citation.get(CITATION_LABEL_EN, label) if language == LANGUAGE_EN else label


def uncited_positions(
    slides: Sequence[Mapping[str, object]], roles: Sequence[str], known: Sequence[str]
) -> list[int]:
    """The 1-based slides whose role needs a source and that name none of ``known``."""
    missing: list[int] = []
    for position, (role, slide) in enumerate(zip(roles, slides, strict=False), 1):
        citation = clean_citation(slide.get(CITATION_KEY))
        cited = citation is not None and citation[CITATION_SOURCE_ID] in known
        if role in CITED_ROLES and not cited:
            missing.append(position)
    return missing


def settle_citations(
    slides: Sequence[dict[str, object]], texts: Mapping[str, str], holds: CitationCheck
) -> list[dict[str, object]]:
    """The slides with each citation on a source that holds what it names.

    A citation whose source does not hold it moves to the first source that does; one
    that no source holds is removed, so the slide counts as uncited.
    """
    settled: list[dict[str, object]] = []
    for slide in slides:
        citation = clean_citation(slide.get(CITATION_KEY))
        if citation is None:
            settled.append(slide)
            continue
        label, named = citation[CITATION_LABEL], citation[CITATION_SOURCE_ID]
        order = sorted(texts, key=lambda each: each != named)
        source = next((each for each in order if holds(label, texts[each])), None)
        rest = {key: value for key, value in slide.items() if key != CITATION_KEY}
        if source is not None:
            rest[CITATION_KEY] = {**citation, CITATION_SOURCE_ID: source}
        settled.append(rest)
    return settled


def with_citation(
    record: dict[str, object], source: Mapping[str, object]
) -> dict[str, object]:
    """``record`` with the citation of ``source``, when it has one."""
    citation = clean_citation(source.get(CITATION_KEY))
    return record if citation is None else {**record, CITATION_KEY: citation}


def keep_known_citations(
    slides: Sequence[dict[str, object]], known: Sequence[str]
) -> list[dict[str, object]]:
    """The slides without citations of sources that were never given."""
    kept: list[dict[str, object]] = []
    for slide in slides:
        citation = clean_citation(slide.get(CITATION_KEY))
        rest = {key: value for key, value in slide.items() if key != CITATION_KEY}
        if citation is not None and citation[CITATION_SOURCE_ID] in known:
            rest[CITATION_KEY] = citation
        kept.append(rest)
    return kept


def without_repeated_cover_source(
    slides: Sequence[dict[str, object]],
) -> list[dict[str, object]]:
    """The slides, the first without a source that another one names too.

    The cover speaks for who signs it; the name of somebody else belongs on the slide
    that gives the fact. A source no other slide names stays.
    """
    if not slides:
        return []
    first, *rest = slides
    own = clean_citation(first.get(CITATION_KEY))
    others = [clean_citation(slide.get(CITATION_KEY)) for slide in rest]
    named = {each[CITATION_SOURCE_ID] for each in others if each is not None}
    if own is None or own[CITATION_SOURCE_ID] not in named:
        return list(slides)
    return [{key: each for key, each in first.items() if key != CITATION_KEY}, *rest]


__all__ = [
    "CITATION_KEY",
    "CITATION_LABEL",
    "CITATION_LABEL_EN",
    "CITATION_LABEL_MAX_CHARS",
    "CITATION_SOURCE_ID",
    "ERR_OUTLINE_CITATION_MISSING",
    "ERR_OUTLINE_SLIDE_COUNT",
    "ERR_SOURCES_REQUIRED",
    "SOURCE_LINE_KEY",
    "citable_ids",
    "clean_citation",
    "keep_known_citations",
    "numbered_sources",
    "settle_citations",
    "source_ids",
    "source_line",
    "uncited_positions",
    "usable_label",
    "with_citation",
    "without_repeated_cover_source",
]
