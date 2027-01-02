"""Build the writer brief of a generation request (ADR-0025).

From a carousel, the brief carries the frozen artifact as *raw material*: the
research findings (summary + key points per source) and the outline from the
workflow checkpoint, and the per-slide ``long_form_notes`` from the persisted
slide rows. Nothing is concatenated into the body: the writer composes one
article from it. Standalone generation has only a topic (+ source URLs, which
are passed as references and never fetched).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from rag_backend.application.services.blog.blog_section_plan import narrative_roles
from rag_backend.application.services.carousel.editorial_distribution_constants import (
    LONG_FORM_NOTES_KEY,
)
from rag_backend.application.services.carousel.outline_normalize import (
    OUTLINE_FIELD_KEY_POINTS,
    OUTLINE_FIELD_TITLE,
)
from rag_backend.application.services.carousel.state_values import (
    mappings_at,
    strings_of,
)
from rag_backend.domain.constants.carousel import LANGUAGE_PT
from rag_backend.domain.constants.source_reference import SOURCE_KEY_TITLE
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_OUTLINE,
    STATE_FIELD_RESEARCH_FINDINGS,
)
from rag_backend.domain.models.blog_generation import OutlinePoint, WriterBrief
from rag_backend.domain.models.carousel import CarouselSlide
from rag_backend.domain.models.persona import PersonaProfile
from rag_backend.domain.source_reference import reference_of
from rag_backend.domain.source_standing import RIVAL_ORIGIN, is_rival

_FINDING_SUMMARY = "summary"
_FINDING_KEY_POINTS = "key_points"
_FINDING_SOURCE = "source"
_KEY_POINT_JOIN = " "
_REFERENCE = "(Fonte: {reference})"


@dataclass(frozen=True)
class CarouselMaterial:
    """What a carousel contributes to its blog post."""

    title: str
    topic: str
    persona: PersonaProfile
    section_count: int
    slides: tuple[CarouselSlide, ...] = ()
    state: Mapping[str, object] | None = None


@dataclass(frozen=True)
class StandaloneMaterial:
    """A standalone request: a topic, a persona and optional references."""

    topic: str
    persona: PersonaProfile
    section_count: int
    source_urls: tuple[str, ...] = ()


def _finding_text(finding: Mapping[str, object]) -> str:
    summary = finding.get(_FINDING_SUMMARY)
    parts = [summary.strip()] if isinstance(summary, str) and summary.strip() else []
    parts.extend(strings_of(finding.get(_FINDING_KEY_POINTS)))
    page = {**finding, SOURCE_KEY_TITLE: finding.get(_FINDING_SOURCE)}
    reference = reference_of(page)
    if parts and reference is not None:
        known = reference.line(LANGUAGE_PT, full=True)
        line = RIVAL_ORIGIN if is_rival(finding) else known
        parts.append(_REFERENCE.format(reference=line))
    return _KEY_POINT_JOIN.join(parts)


def research_material(state: Mapping[str, object] | None) -> tuple[str, ...]:
    """One text per research source (summary, key points, reference), blanks dropped."""
    texts = (
        _finding_text(item)
        for item in mappings_at(state, STATE_FIELD_RESEARCH_FINDINGS)
    )
    return tuple(dict.fromkeys(text for text in texts if text))


def outline_material(state: Mapping[str, object] | None) -> tuple[OutlinePoint, ...]:
    """The outline items that have a title."""
    points = (
        OutlinePoint(
            title=str(item.get(OUTLINE_FIELD_TITLE) or "").strip(),
            key_points=strings_of(item.get(OUTLINE_FIELD_KEY_POINTS)),
        )
        for item in mappings_at(state, STATE_FIELD_OUTLINE)
    )
    return tuple(point for point in points if point.title)


def notes_material(slides: tuple[CarouselSlide, ...]) -> tuple[str, ...]:
    """The non-blank ``long_form_notes`` of the slides, in slide order."""
    ordered = sorted(slides, key=lambda slide: slide.slide_number)
    notes = ((slide.extras or {}).get(LONG_FORM_NOTES_KEY) for slide in ordered)
    return tuple(
        note.strip() for note in notes if isinstance(note, str) and note.strip()
    )


def carousel_brief(material: CarouselMaterial) -> WriterBrief:
    """The brief of a carousel-origin post (N = the carousel slide count)."""
    return WriterBrief(
        title=material.title,
        topic=material.topic,
        section_roles=narrative_roles(material.section_count),
        persona=material.persona,
        research=research_material(material.state),
        outline=outline_material(material.state),
        notes=notes_material(material.slides),
    )


def standalone_brief(material: StandaloneMaterial) -> WriterBrief:
    """The brief of a standalone post (N = the content-mode default)."""
    return WriterBrief(
        title=material.topic,
        topic=material.topic,
        section_roles=narrative_roles(material.section_count),
        persona=material.persona,
        source_urls=material.source_urls,
    )


__all__ = [
    "CarouselMaterial",
    "StandaloneMaterial",
    "carousel_brief",
    "notes_material",
    "outline_material",
    "research_material",
    "standalone_brief",
]
