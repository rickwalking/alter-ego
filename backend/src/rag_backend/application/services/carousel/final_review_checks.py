"""What the reviewer finds on a finished carousel, and what could not be checked.

The final review used to repeat the report of the content step, which knows nothing of
pictures, sources or the person on the last slide, and a personal carousel is never
scored. So "nothing to look at" was said without anybody having looked. Here every check
runs on the carousel as it is now; one that breaks is named instead of passed.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable, Mapping
from dataclasses import dataclass

import structlog

from rag_backend.application.services.carousel.final_review_pictures import (
    picture_points,
)
from rag_backend.application.services.carousel.final_review_texts import text_points
from rag_backend.application.services.carousel_template.identity import slide_identity
from rag_backend.application.services.carousel_template.prompts import project_prompts
from rag_backend.domain.constants.carousel import SLIDE_TYPE_CTA
from rag_backend.domain.constants.carousel_presentation import SEVERITY_WARNING
from rag_backend.domain.constants.carousel_rubric import STATE_KEY_RUBRIC_SCORES
from rag_backend.domain.constants.final_review_checks import (
    CHECK_CLOSING,
    CHECK_PICTURES,
    CHECK_SCORES,
    CHECK_SOURCES,
    CHECK_TEXTS,
    LOG_REVIEW_CHECK_FAILED,
    POINT_CLOSING_OTHER_PERSON,
    POINT_SOURCES_WITHOUT_DETAILS,
)
from rag_backend.domain.constants.migration import DEFAULT_PERSONA_NAME
from rag_backend.domain.constants.prompt_packs import PROMPT_PACK_LEGACY
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_LOCALIZED_SLIDES,
    STATE_FIELD_RESEARCH_FINDINGS,
)
from rag_backend.domain.models import CarouselProject, PersonaProfile
from rag_backend.domain.models.carousel_presentation import SlideValidationViolation

logger = structlog.get_logger(__name__)

_INDEX, _TYPE = "slide_index", "slide_type"
_SOURCE, _URL, _FROM_STUDIO = "source", "url", "from_studio"
_ADDRESS = re.compile(r"https?://|www\.", re.IGNORECASE)
_NAME_WORD = re.compile(r"[a-z]{3,}")
_NO_SLIDES = "no slides to review"
_NO_PERSONA = "the persona of the texts is gone"
_NO_SCORES = "a carousel with a rubric has no scores"
_SOURCES_MESSAGE = "Research sources without an address cannot be checked"
_CLOSING_MESSAGE = "The last slide shows another person than the voice of the texts"


@dataclass(frozen=True)
class FinishedCarousel:
    """The carousel to review: its row, its workflow and the voice it was written in."""

    project: CarouselProject
    state: Mapping[str, object]
    persona: PersonaProfile | None = None

    @property
    def records(self) -> list[Mapping[str, object]]:
        """The slides as they are saved; a carousel without any cannot be reviewed."""
        raw = self.state.get(STATE_FIELD_LOCALIZED_SLIDES)
        found = (
            [each for each in raw if isinstance(each, Mapping)] if _is_list(raw) else []
        )
        if not found:
            raise ValueError(_NO_SLIDES)
        return found


@dataclass(frozen=True)
class FinalReview:
    """The points for a person to look at and the checks that could not run."""

    points: tuple[SlideValidationViolation, ...]
    not_checked: tuple[str, ...]


def _is_list(raw: object) -> bool:
    return isinstance(raw, list)


def _texts(carousel: FinishedCarousel) -> list[SlideValidationViolation]:
    return text_points(carousel.project, carousel.records)


def _pictures(carousel: FinishedCarousel) -> list[SlideValidationViolation]:
    return picture_points(carousel.project, carousel.records)


def _has_address(finding: Mapping[str, object]) -> bool:
    if str(finding.get(_URL) or "").strip():
        return True
    return _ADDRESS.search(str(finding.get(_SOURCE) or "")) is not None


def _sources(carousel: FinishedCarousel) -> list[SlideValidationViolation]:
    """One point when a source of the research has no address to look it up.

    The studio's own material is known to it, and a carousel that argues from its
    author's thesis has no research.
    """
    raw = carousel.state.get(STATE_FIELD_RESEARCH_FINDINGS)
    findings = raw if isinstance(raw, list) else []
    unknown = [
        each
        for each in findings
        if isinstance(each, Mapping)
        and not each.get(_FROM_STUDIO)
        and not _has_address(each)
    ]
    if not unknown:
        return []
    return [
        SlideValidationViolation(
            code=POINT_SOURCES_WITHOUT_DETAILS,
            message=_SOURCES_MESSAGE,
            severity=SEVERITY_WARNING,
        )
    ]


def _name_words(text: str) -> set[str]:
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return set(_NAME_WORD.findall(plain.casefold()))


def _closing(carousel: FinishedCarousel) -> list[SlideValidationViolation]:
    """A point when the person on the last slide is not the one the texts speak as.

    A company signs its own carousels. A persona that names the person on the slide, in
    its name or its description, is that person. A persona that is gone tells nothing.
    A persona that signs its own carousels is the one on the slide.
    """
    project, persona = carousel.project, carousel.persona
    if not project.persona_id or project_prompts(project).pack != PROMPT_PACK_LEGACY:
        return []
    if project.author_identity is not None:
        return []
    if persona is None:
        raise LookupError(_NO_PERSONA)
    if persona.name == DEFAULT_PERSONA_NAME:
        return []
    shown = _name_words(slide_identity(project).name)
    if not shown or shown & _name_words(f"{persona.name} {persona.description}"):
        return []
    return [
        SlideValidationViolation(
            code=POINT_CLOSING_OTHER_PERSON,
            message=_CLOSING_MESSAGE,
            slide_index=number,
            severity=SEVERITY_WARNING,
        )
        for record in carousel.records
        if record.get(_TYPE) == SLIDE_TYPE_CTA
        and isinstance(number := record.get(_INDEX), int)
    ]


def _scores(carousel: FinishedCarousel) -> list[SlideValidationViolation]:
    """The page shows the scores itself; here only that a company's are there."""
    project = carousel.project
    scored = project.rubric_id and project_prompts(project).pack != PROMPT_PACK_LEGACY
    if scored and not carousel.state.get(STATE_KEY_RUBRIC_SCORES):
        raise ValueError(_NO_SCORES)
    return []


_Check = Callable[[FinishedCarousel], list[SlideValidationViolation]]
_CHECKS: tuple[tuple[str, _Check], ...] = (
    (CHECK_TEXTS, _texts),
    (CHECK_PICTURES, _pictures),
    (CHECK_SOURCES, _sources),
    (CHECK_CLOSING, _closing),
    (CHECK_SCORES, _scores),
)


def _place(point: SlideValidationViolation) -> tuple[str | int | None, ...]:
    return point.code, point.slide_index, point.locale, point.field


def review_finished(carousel: FinishedCarousel) -> FinalReview:
    """Run every check; the points come in the order of the slides, each once."""
    found: dict[tuple[str | int | None, ...], SlideValidationViolation] = {}
    not_checked: list[str] = []
    for name, check in _CHECKS:
        try:
            points = check(carousel)
        except Exception as exc:
            logger.warning(
                LOG_REVIEW_CHECK_FAILED,
                project_id=str(carousel.project.id),
                check=name,
                error=type(exc).__name__,
            )
            not_checked.append(name)
            continue
        for point in points:
            found.setdefault(_place(point), point)
    ordered = sorted(
        found.values(),
        key=lambda each: (each.slide_index is None, each.slide_index or 0),
    )
    return FinalReview(tuple(ordered), tuple(not_checked))


__all__ = ["FinalReview", "FinishedCarousel", "review_finished"]
