"""The profile's claim rules on a carousel's copy.

The rule set, its phrases and the sources are frozen in the state when the carousel
starts. Every approval checks the current words again, so reworked copy never keeps an
old result, and no score can make up for a broken rule.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import replace

from rag_backend.application.services.carousel.content_mode_brief import (
    ContentModeBrief,
)
from rag_backend.application.services.carousel.localized_slide_builder import (
    PRESENTATION_EN_KEY,
    PRESENTATION_PT_KEY,
    SLIDE_INDEX_KEY,
    as_dict,
)
from rag_backend.application.services.carousel.slop_gate import (
    blocks_slop,
    forbidden_phrases,
    frozen_rules,
    slop_in_posts,
    slop_violations,
)
from rag_backend.domain.citations import (
    CITATION_KEY,
    CITATION_LABEL,
    CITATION_SOURCE_ID,
    clean_citation,
    source_ids,
)
from rag_backend.domain.company_documents import (
    is_company_document,
    official_texts,
)
from rag_backend.domain.constants.carousel import LANGUAGE_EN, LANGUAGE_PT
from rag_backend.domain.constants.carousel_presentation import (
    SEVERITY_BLOCKER,
    SEVERITY_WARNING,
    VALIDATION_STATUS_INVALID,
    VALIDATION_STATUS_VALID,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_CONTENT,
    PHASE_DESIGN,
    PHASE_FINAL_REVIEW,
    PHASE_IMAGES,
)
from rag_backend.domain.constants.slop_rules import SLOP_PREFIX
from rag_backend.domain.constants.workflow_state_fields import (
    CLAIM_RULES_SET,
    STATE_FIELD_CAPTION,
    STATE_FIELD_CLAIM_RULES,
    STATE_FIELD_LINKEDIN_POST_EN,
    STATE_FIELD_LINKEDIN_POST_PT,
    STATE_FIELD_LOCALIZED_SLIDES,
    STATE_FIELD_PRESENTATION_VALIDATION,
)
from rag_backend.domain.life_insurance_claims import (
    ClaimFinding,
    SlideClaims,
    cited_passage,
    claim_findings,
    law_without_source,
)
from rag_backend.domain.models.carousel_presentation import (
    SlideValidationViolation,
)
from rag_backend.domain.models.slide_look import LOOK_KEY, hand_texts
from rag_backend.domain.slide_objects import VISUAL_KEY, VISUAL_LABELS, label_texts

_CHECKED_PHASES = frozenset({
    PHASE_CONTENT,
    PHASE_DESIGN,
    PHASE_IMAGES,
    PHASE_FINAL_REVIEW,
})
_MESSAGE = "Not allowed, or not in the source: {excerpt}"
_LOCALES = ((LANGUAGE_PT, PRESENTATION_PT_KEY), (LANGUAGE_EN, PRESENTATION_EN_KEY))
_POST_FIELDS = (
    STATE_FIELD_CAPTION,
    STATE_FIELD_LINKEDIN_POST_PT,
    STATE_FIELD_LINKEDIN_POST_EN,
)
_QUOTED = re.compile(r'"(.+)"')
_PASSAGE = "Slide {number} ({label}): {passage}"
_OWN_CODES = ("claim_", SLOP_PREFIX)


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


def _state_sources(state: Mapping[str, object]) -> dict[str, str]:
    """The stored source texts under the ids a citation uses.

    A document of the company itself is no official source and backs nothing.
    """
    brief = as_dict(state.get("brief")) or {}
    raw = brief.get("sources")
    given = (
        [each for each in raw if isinstance(each, dict)]
        if isinstance(raw, list)
        else []
    )
    texts = official_texts(given)
    return dict(zip(source_ids(len(texts)), texts, strict=True))


def citable_sources(
    state: Mapping[str, object], sources: Sequence[dict[str, str]]
) -> list[dict[str, str]]:
    """The sources a slide may cite: no document of the company, when it checks claims."""
    if not checks_claims(state):
        return list(sources)
    return [each for each in sources if not is_company_document(each)]


def with_cited_sources(
    brief: ContentModeBrief | None, state: Mapping[str, object]
) -> ContentModeBrief | None:
    """``brief`` with the stored sources, when the carousel's claims are checked."""
    if brief is None or not checks_claims(state):
        return brief
    return replace(brief, cited_sources=_state_sources(state))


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


def refused_words(violation: SlideValidationViolation) -> str:
    """The words a rule refused, out of the message of the finding."""
    quoted = _QUOTED.search(violation.message)
    return quoted[1] if quoted else violation.message.partition(": ")[2]


def checks_claims(state: Mapping[str, object]) -> bool:
    """Whether the carousel's profile has claim rules, not only the slop gate."""
    return bool(frozen_rules(state).get(CLAIM_RULES_SET))


def _claims_in(
    state: Mapping[str, object], slides: Sequence[Mapping[str, object]]
) -> list[SlideValidationViolation]:
    """The broken claim rules of ``slides``.

    With the slop gate on, that gate reports the banned phrases, with their field.
    """
    if not checks_claims(state):
        return []
    forbidden = [] if blocks_slop(state) else forbidden_phrases(state)
    sources = _state_sources(state)
    found: list[SlideValidationViolation] = []
    for slide in slides:
        index = slide.get(SLIDE_INDEX_KEY)
        number = index if isinstance(index, int) else None
        cited = clean_citation(slide.get(CITATION_KEY)) or {}
        for locale, key in _LOCALES:
            claims = SlideClaims(
                (
                    *_strings(slide.get(key)),
                    *label_texts(slide.get(VISUAL_KEY), locale),
                ),
                cited.get(CITATION_LABEL, ""),
                cited.get(CITATION_SOURCE_ID, ""),
            )
            found.extend(
                _violation(each, number, (locale, None))
                for each in (
                    *claim_findings(claims, sources, forbidden),
                    *claim_findings(
                        SlideClaims(hand_texts(slide.get(LOOK_KEY), locale)),
                        sources,
                        forbidden_phrases(state),
                    ),
                )
            )
    return found


def slide_violations(
    state: Mapping[str, object], slides: Sequence[Mapping[str, object]]
) -> list[SlideValidationViolation]:
    """The broken claim rules and the generic wording of ``slides``."""
    return [*_claims_in(state, slides), *slop_violations(state, slides)]


def post_violations(state: Mapping[str, object]) -> list[SlideValidationViolation]:
    """The broken claim rules of the caption and the LinkedIn posts."""
    if not checks_claims(state):
        return slop_in_posts(state, _POST_FIELDS)
    forbidden, sources = forbidden_phrases(state), _state_sources(state)
    return [
        _violation(each, None, (None, field))
        for field in _POST_FIELDS
        for each in claim_findings(
            SlideClaims((str(state.get(field) or ""),)), sources, forbidden
        )
    ]


def without_refused_labels(
    state: Mapping[str, object], outline: list[dict[str, object]]
) -> list[dict[str, object]]:
    """The outline without the handwritten labels that break a claim rule.

    No later step rewrites a label, so a refused one would block the deck for good.
    """
    if not state.get(STATE_FIELD_CLAIM_RULES):
        return outline
    kept: list[dict[str, object]] = []
    for slide in outline:
        labels_only = {VISUAL_KEY: slide.get(VISUAL_KEY)}
        visual = as_dict(slide.get(VISUAL_KEY))
        if visual and slide_violations(state, [labels_only]):
            kept.append({**slide, VISUAL_KEY: {**visual, VISUAL_LABELS: []}})
        else:
            kept.append(slide)
    return kept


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
    return not slides or any(
        each.is_blocker for each in slide_violations(state, slides)
    )


def _with_claims(
    report: Mapping[str, object], found: Sequence[SlideValidationViolation]
) -> dict[str, object]:
    """``report`` with its claim and slop violations replaced by ``found``."""
    raw = report.get("violations")
    others = [
        each
        for each in (raw if isinstance(raw, list) else [])
        if isinstance(each, dict)
        and not str(each.get("code", "")).startswith(_OWN_CODES)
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


def unsourced_law(
    state: Mapping[str, object], slides: Sequence[Mapping[str, object]]
) -> list[SlideValidationViolation]:
    """The slides that say what the law says and name no source, as warnings.

    Every slide draws the source it names, so one without it shows the company's name.
    """
    if not checks_claims(state):
        return []
    found: list[SlideValidationViolation] = []
    for slide in slides:
        cited = clean_citation(slide.get(CITATION_KEY)) or {}
        words = SlideClaims(
            tuple(_strings(slide.get(PRESENTATION_PT_KEY))),
            cited.get(CITATION_LABEL, ""),
        )
        finding, index = law_without_source(words), slide.get(SLIDE_INDEX_KEY)
        if finding is not None and isinstance(index, int):
            warned = _violation(finding, index, (LANGUAGE_PT, None))
            found.append(warned.model_copy(update={"severity": SEVERITY_WARNING}))
    return found


def add_claims(state: Mapping[str, object], updates: dict[str, object]) -> None:
    """Show the claim rules in the validation report of ``updates`` (in place).

    A caption or post is a warning here: it is edited later, and the final approval
    checks the saved text. A law stated without a source is a warning too: a person
    says whether the slide needs one.
    """
    current = {**state, **updates}
    report = as_dict(current.get(STATE_FIELD_PRESENTATION_VALIDATION))
    if not current.get(STATE_FIELD_CLAIM_RULES) or not report:
        return
    warned = [
        each.model_copy(update={"severity": SEVERITY_WARNING})
        for each in post_violations(current)
    ]
    slides = _localized(current)
    updates[STATE_FIELD_PRESENTATION_VALIDATION] = _with_claims(
        report,
        [*slide_violations(current, slides), *warned, *unsourced_law(current, slides)],
    )


def report_with_claims(
    state: Mapping[str, object],
    slides: Sequence[Mapping[str, object]],
    report: dict[str, object],
) -> dict[str, object]:
    """The validation ``report`` of finished ``slides`` with the claim rules in it."""
    updates: dict[str, object] = {
        STATE_FIELD_LOCALIZED_SLIDES: list(slides),
        STATE_FIELD_PRESENTATION_VALIDATION: report,
    }
    add_claims(state, updates)
    return as_dict(updates[STATE_FIELD_PRESENTATION_VALIDATION]) or report


def _cited(slide: object, sources: Mapping[str, str]) -> tuple[str, str] | None:
    """The label a slide cites and what that source says; None when it cites none."""
    cited = clean_citation(slide.get(CITATION_KEY)) if isinstance(slide, dict) else None
    if cited is None:
        return None
    label = cited[CITATION_LABEL]
    return label, cited_passage(label, sources.get(cited[CITATION_SOURCE_ID], ""))


def slide_source(state: Mapping[str, object], slide: object) -> str:
    """The source one slide cites, for its rewrite; empty without claim rules."""
    cited = _cited(slide, _state_sources(state)) if checks_claims(state) else None
    return "" if cited is None else "\n".join(cited)


def cited_passages(state: Mapping[str, object], slides: Sequence[object]) -> str:
    """What each slide's source says, for the judge; empty without claim rules."""
    if not checks_claims(state):
        return ""
    sources = _state_sources(state)
    lines: list[str] = []
    for position, slide in enumerate(slides, start=1):
        cited = _cited(slide, sources)
        if cited is None:
            continue
        label, passage = cited
        lines.append(_PASSAGE.format(number=position, label=label, passage=passage))
    return "\n\n".join(lines)


__all__ = [
    "add_claims",
    "checks_claims",
    "citable_sources",
    "cited_passages",
    "claims_block_approval",
    "post_violations",
    "refused_words",
    "report_with_claims",
    "slide_source",
    "slide_violations",
    "unsourced_law",
    "with_cited_sources",
    "without_refused_labels",
]
