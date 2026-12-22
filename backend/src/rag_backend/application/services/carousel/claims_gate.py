"""The profile's claim rules on a carousel, read from its workflow state alone.

The rule set, its phrases and the sources are frozen in the state when the carousel
starts. Every approval checks the current words again, so reworked copy never keeps an
old result, and no score can make up for a broken rule.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping, Sequence

from rag_backend.application.services.carousel.localized_slide_builder import (
    PRESENTATION_EN_KEY,
    PRESENTATION_PT_KEY,
    SLIDE_INDEX_KEY,
    as_dict,
)
from rag_backend.domain.citations import (
    CITATION_KEY,
    CITATION_LABEL,
    CITATION_SOURCE_ID,
    clean_citation,
    source_ids,
)
from rag_backend.domain.constants.carousel import LANGUAGE_EN, LANGUAGE_PT
from rag_backend.domain.constants.carousel_presentation import (
    SEVERITY_BLOCKER,
    VALIDATION_STATUS_INVALID,
    VALIDATION_STATUS_VALID,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_CONTENT,
    PHASE_DESIGN,
    PHASE_FINAL_REVIEW,
    PHASE_IMAGES,
)
from rag_backend.domain.constants.workflow_state_fields import (
    CLAIM_RULES_FORBIDDEN,
    STATE_FIELD_CLAIM_RULES,
    STATE_FIELD_LOCALIZED_SLIDES,
    STATE_FIELD_PRESENTATION_VALIDATION,
)
from rag_backend.domain.life_insurance_claims import (
    ClaimFinding,
    SlideClaims,
    cited_passage,
    claim_findings,
)
from rag_backend.domain.models.carousel_presentation import (
    SlideValidationViolation,
)
from rag_backend.domain.slide_objects import VISUAL_KEY, VISUAL_LABELS, clean_visual

_CHECKED_PHASES = frozenset({
    PHASE_CONTENT,
    PHASE_DESIGN,
    PHASE_IMAGES,
    PHASE_FINAL_REVIEW,
})
_MESSAGE = "Not allowed, or not in the source: {excerpt}"
_LOCALES = ((LANGUAGE_PT, PRESENTATION_PT_KEY), (LANGUAGE_EN, PRESENTATION_EN_KEY))
_WHOLE_POST_FIELDS = (
    "caption",
    "linkedin_post_pt",
    "linkedin_post_en",
    "blog_markdown",
    "blog_translations",
)
_PASSAGE = "Slide {number} ({label}): {passage}"
_CLAIM_CODE_PREFIX = "claim_"
_BARE_URL = re.compile(r"https?://\S+")
_HOST = re.compile(r"[a-z0-9.-]+")


def _strings(value: object) -> Iterator[str]:
    """Every text inside a copy payload, however deep."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, Mapping):
        for each in value.values():
            yield from _strings(each)
    elif isinstance(value, list):
        for each in value:
            yield from _strings(each)


def _label_texts(slide: Mapping[str, object], locale: str) -> list[str]:
    visual = clean_visual(slide.get(VISUAL_KEY)) or {}
    labels = visual.get(VISUAL_LABELS)
    return (
        [str(each.get(locale, "")) for each in labels if isinstance(each, dict)]
        if isinstance(labels, list)
        else []
    )


def _state_sources(state: Mapping[str, object]) -> dict[str, str]:
    """The stored source texts under the ids a citation uses."""
    brief = as_dict(state.get("brief")) or {}
    raw = brief.get("sources")
    given = (
        [each for each in raw if isinstance(each, dict)]
        if isinstance(raw, list)
        else []
    )
    texts = [str(each.get("content") or "") for each in given]
    return dict(zip(source_ids(len(texts)), texts, strict=True))


def _violation(
    finding: ClaimFinding, slide_index: int | None, place: tuple[str | None, str | None]
) -> SlideValidationViolation:
    locale, field = place
    return SlideValidationViolation(
        code=finding.code,
        message=_MESSAGE.format(excerpt=finding.excerpt),
        slide_index=slide_index,
        locale=locale,
        field=field,
    )


def claim_violations(
    state: Mapping[str, object], slides: Sequence[Mapping[str, object]]
) -> list[SlideValidationViolation]:
    """The broken claim rules of ``slides`` and of the post's texts; none without rules."""
    rules = as_dict(state.get(STATE_FIELD_CLAIM_RULES))
    if not rules:
        return []
    raw = rules.get(CLAIM_RULES_FORBIDDEN)
    forbidden = [str(each) for each in raw] if isinstance(raw, list) else []
    sources = _state_sources(state)
    found: list[SlideValidationViolation] = []
    for slide in slides:
        index = slide.get(SLIDE_INDEX_KEY)
        cited = clean_citation(slide.get(CITATION_KEY)) or {}
        for locale, key in _LOCALES:
            claims = SlideClaims(
                (*_strings(slide.get(key)), *_label_texts(slide, locale)),
                cited.get(CITATION_LABEL, ""),
                cited.get(CITATION_SOURCE_ID, ""),
            )
            number = index if isinstance(index, int) else None
            found.extend(
                _violation(each, number, (locale, None))
                for each in claim_findings(claims, sources, forbidden)
            )
    texts = {field: state.get(field) for field in _WHOLE_POST_FIELDS}
    everything = "\n".join(sources.values())
    for field, copy in texts.items():
        text = SlideClaims(tuple(_strings(copy)), source_id=field)
        found.extend(
            _violation(each, None, (None, field))
            for each in claim_findings(text, {field: everything}, forbidden)
        )
    return found


def _localized(state: Mapping[str, object]) -> list[dict[str, object]]:
    raw = state.get(STATE_FIELD_LOCALIZED_SLIDES)
    if not isinstance(raw, list):
        return []
    return [each for each in raw if isinstance(each, dict)]


def claims_block_approval(state: Mapping[str, object]) -> bool:
    """Whether a claim rule stops an approval, from the content gate on.

    A deck that must be checked and has no slides to check is stopped too.
    """
    if not state.get(STATE_FIELD_CLAIM_RULES):
        return False
    if state.get("current_phase") not in _CHECKED_PHASES:
        return False
    slides = _localized(state)
    return not slides or bool(claim_violations(state, slides))


def _with_claims(
    report: Mapping[str, object], found: Sequence[SlideValidationViolation]
) -> dict[str, object]:
    """``report`` with its claim violations replaced by ``found``."""
    raw = report.get("violations")
    others = [
        each
        for each in (raw if isinstance(raw, list) else [])
        if isinstance(each, dict)
        and not str(each.get("code", "")).startswith(_CLAIM_CODE_PREFIX)
    ]
    violations = [*others, *(each.model_dump(mode="json") for each in found)]
    return {
        **report,
        "violations": violations,
        "validation_status": (
            VALIDATION_STATUS_INVALID if violations else VALIDATION_STATUS_VALID
        ),
        "blocking": any(
            each.get("severity") == SEVERITY_BLOCKER for each in violations
        ),
    }


def add_claims(state: Mapping[str, object], updates: dict[str, object]) -> None:
    """Show the claim rules in the validation report of ``updates`` (in place)."""
    current = {**state, **updates}
    report = as_dict(current.get(STATE_FIELD_PRESENTATION_VALIDATION))
    if not current.get(STATE_FIELD_CLAIM_RULES) or not report:
        return
    updates[STATE_FIELD_PRESENTATION_VALIDATION] = _with_claims(
        report, claim_violations(current, _localized(current))
    )


def cited_passages(state: Mapping[str, object], slides: Sequence[object]) -> str:
    """What each slide's source says, for the judge; empty without claim rules."""
    if not state.get(STATE_FIELD_CLAIM_RULES):
        return ""
    sources = _state_sources(state)
    lines: list[str] = []
    for position, slide in enumerate(slides, start=1):
        cited = (
            clean_citation(slide.get(CITATION_KEY)) if isinstance(slide, dict) else None
        )
        if cited is None:
            continue
        label = cited[CITATION_LABEL]
        passage = cited_passage(label, sources.get(cited[CITATION_SOURCE_ID], ""))
        lines.append(_PASSAGE.format(number=position, label=label, passage=passage))
    return "\n\n".join(lines)


__all__ = [
    "add_claims",
    "cited_passages",
    "claim_violations",
    "claims_block_approval",
]
