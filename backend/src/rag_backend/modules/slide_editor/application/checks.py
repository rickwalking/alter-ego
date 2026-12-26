"""What holds a slide, from the checks every carousel already passes."""

from __future__ import annotations

from collections.abc import Collection, Sequence

from rag_backend.application.services.carousel.claims_gate import (
    slide_violations,
    unsourced_law,
)
from rag_backend.application.services.carousel.copy_budget_limits import (
    FieldLimit,
    LimitScope,
    field_limit,
    role_at,
)
from rag_backend.application.services.carousel.localized_slide_builder import as_dict
from rag_backend.application.services.carousel.presentation_review import (
    validate_localized_slides,
)
from rag_backend.domain.constants.carousel import LANGUAGE_EN
from rag_backend.domain.constants.carousel_presentation import (
    VIOLATION_TRANSLATION_SHAPE_MISMATCH,
)
from rag_backend.domain.constants.workflow_state_fields import STATE_FIELD_CLAIM_RULES
from rag_backend.domain.models.carousel_presentation import (
    SlideValidationViolation,
)
from rag_backend.modules.slide_editor.application.deck import EditorDeck
from rag_backend.modules.slide_editor.application.work import (
    PAYLOAD_KEYS,
    record_index,
)
from rag_backend.modules.slide_editor.domain.models import (
    SlideIssue,
    SlidesHeldError,
    SlideWork,
)

_SLIDE_TYPE = "slide_type"
SlideLimits = dict[str, dict[str, FieldLimit]]


def slide_issues(
    deck: EditorDeck, slides: Sequence[SlideWork]
) -> tuple[SlideIssue, ...]:
    """Everything the validator, the claim rules and the slop gate find.

    A law stated without a source is a warning; a person says whether it needs one.

    A deck made in Portuguese only is not held for the English it does not have.
    """
    records, state = deck.records_of(slides), deck.source.state
    report = validate_localized_slides(
        records, policy_version=deck.project.presentation_policy_version
    )
    judged = (
        [*slide_violations(state, records), *unsourced_law(state, records)]
        if state.get(STATE_FIELD_CLAIM_RULES)
        else []
    )
    return tuple(
        SlideIssue(
            code=each.code,
            message=each.message,
            slide_index=each.slide_index,
            locale=each.locale,
            field=each.field,
            blocking=each.is_blocker,
        )
        for each in (*report.violations, *judged)
        if LANGUAGE_EN in deck.languages or not _about_english(each)
    )


def _about_english(issue: SlideValidationViolation) -> bool:
    return (
        issue.locale == LANGUAGE_EN
        or issue.code == VIOLATION_TRANSLATION_SHAPE_MISMATCH
    )


def refuse_held(
    deck: EditorDeck, slides: Sequence[SlideWork], approving: Collection[int]
) -> None:
    """Refuse to approve a slide a blocking check holds.

    The slides of finished files passed when they were made: one approved again with the
    same content is not judged by rules that changed since.
    """
    same = {
        own.index
        for own, slide in zip(deck.current.slides, slides, strict=True)
        if deck.finished and slide.same_content(own)
    }
    held = [
        issue
        for issue in slide_issues(deck, slides)
        if issue.blocking and issue.slide_index in set(approving) - same
    ]
    if held:
        raise SlidesHeldError(held)


def refuse_unfinished(deck: EditorDeck, slides: Sequence[SlideWork]) -> None:
    """Refuse to finish while a check holds the deck.

    What already held a finished carousel before the edit does not hold it again.
    """
    known = set(slide_issues(deck, deck.current.slides)) if deck.finished else set()
    held = [
        issue
        for issue in slide_issues(deck, slides)
        if issue.blocking and issue not in known
    ]
    if held:
        raise SlidesHeldError(held)


def text_limits(deck: EditorDeck) -> dict[int, SlideLimits]:
    """The length limits of each slide's texts, by language and path."""
    found: dict[int, SlideLimits] = {}
    for record, work in zip(deck.records, deck.current.slides, strict=True):
        slide_type, index = str(record.get(_SLIDE_TYPE) or ""), record_index(record)
        found[index] = {}
        for language, texts in work.texts.items():
            payload = as_dict(record.get(PAYLOAD_KEYS[language])) or {}
            scope = LimitScope(slide_type, role_at(deck.policy, index), language)
            typed = {**payload, _SLIDE_TYPE: slide_type}
            limits = {
                path: field_limit(typed, path, (scope, deck.policy)) for path in texts
            }
            found[index][language] = {
                path: limit for path, limit in limits.items() if limit is not None
            }
    return found


__all__ = [
    "SlideLimits",
    "refuse_held",
    "refuse_unfinished",
    "slide_issues",
    "text_limits",
]
