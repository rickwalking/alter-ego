"""Who stands behind a source of a company's carousel. Pure.

A company's slides send nobody to another seller of the same thing. Its page may still
help to understand the subject when nothing better is there. A slide that rests on it
says that the fact comes from a company of the field, without the name: the fact keeps a
true source, and the seller is not shown as a neutral one.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from enum import StrEnum

from rag_backend.domain.citations import (
    CITATION_KEY,
    CITATION_LABEL,
    CITATION_LABEL_EN,
    CITATION_SOURCE_ID,
    clean_citation,
    source_ids,
)

STANDING_KEY = "standing"
RIVAL_LABEL = "Material de uma empresa do setor"
RIVAL_LABEL_EN = "Material from a company in the field"
RIVAL_ORIGIN = "uma empresa que vende o mesmo que quem assina; não diga o nome dela"


class SourceStanding(StrEnum):
    """From the one who makes the rule or the count to one who sells the same thing."""

    PRIMARY = "primary"
    NEUTRAL = "neutral"
    OTHER = "other"
    RIVAL = "rival"


def standing_of(source: Mapping[str, object]) -> SourceStanding | None:
    """The standing of a source; None when nobody looked at it."""
    raw = source.get(STANDING_KEY)
    known = isinstance(raw, str) and raw in set(SourceStanding)
    return SourceStanding(str(raw)) if known else None


def is_rival(source: Mapping[str, object]) -> bool:
    """Whether the source is from a company that sells the same thing."""
    return standing_of(source) is SourceStanding.RIVAL


def without_rival_names(
    slides: Sequence[dict[str, object]], sources: Sequence[Mapping[str, object]]
) -> list[dict[str, object]]:
    """The slides, where one that cites a rival says what it is instead of its name."""
    rivals = {
        source_id
        for source_id, source in zip(source_ids(len(sources)), sources, strict=True)
        if is_rival(source)
    }
    label = {CITATION_LABEL: RIVAL_LABEL, CITATION_LABEL_EN: RIVAL_LABEL_EN}
    named = []
    for slide in slides:
        citation = clean_citation(slide.get(CITATION_KEY))
        if citation and citation[CITATION_SOURCE_ID] in rivals:
            named.append({**slide, CITATION_KEY: {**citation, **label}})
        else:
            named.append(slide)
    return named


__all__ = [
    "RIVAL_LABEL",
    "RIVAL_LABEL_EN",
    "RIVAL_ORIGIN",
    "STANDING_KEY",
    "SourceStanding",
    "is_rival",
    "standing_of",
    "without_rival_names",
]
