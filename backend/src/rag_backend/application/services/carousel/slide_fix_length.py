"""Shorten the fields a rewrite left over their limit, before it is judged.

A rewrite that only broke a length limit was dropped whole, voice gain included. The
limits count the emphasis marks, which the rewriting model does not see. The step is the
one drafting uses (``copy_budget_fit``), on the one slide, with one model call; an answer
it refuses leaves the field as it was.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from rag_backend.application.services.carousel.copy_budget_fit import (
    LENGTH_VIOLATION_CODES,
    BudgetFitCommand,
    fit_slides_to_budgets,
)
from rag_backend.application.services.carousel.slide_fix_targets import slide_issues
from rag_backend.application.services.carousel.slide_fix_types import (
    DeckContext,
    SlideFixTools,
    SlideIssue,
)
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_PROJECT_ID,
    STATE_FIELD_SLIDE_INDEX,
)


@dataclass(frozen=True)
class Rewritten:
    """The slide a model rewrote and the deck it belongs to."""

    record: dict[str, object]
    slide_index: int
    deck: DeckContext


def with_slide(deck: DeckContext, record: dict[str, object]) -> list[dict[str, object]]:
    """The deck's records with ``record`` in its place."""
    index = record.get(STATE_FIELD_SLIDE_INDEX)
    return [
        record if item.get(STATE_FIELD_SLIDE_INDEX) == index else item
        for item in deck.records
    ]


def length_issues(issues: Iterable[SlideIssue]) -> tuple[SlideIssue, ...]:
    """The issues about a field that is over its limit."""
    return tuple(issue for issue in issues if issue.code in LENGTH_VIOLATION_CODES)


async def within_limits(slide: Rewritten, tools: SlideFixTools) -> dict[str, object]:
    """The slide with its over-long fields shortened; as it was when none is."""
    if tools.shortener is None:
        return slide.record
    deck = with_slide(slide.deck, slide.record)
    found = slide_issues(deck, slide.deck.policy_version)
    if not length_issues(found.get(slide.slide_index, [])):
        return slide.record
    outcome = await fit_slides_to_budgets(
        BudgetFitCommand(
            slides=deck,
            fitter=tools.shortener.fitter,
            policy_version=slide.deck.policy_version,
            style_guide=tools.style_guide,
            forbidden_phrases=tools.shortener.forbidden_phrases,
            project_id=str(slide.deck.state.get(STATE_FIELD_PROJECT_ID) or ""),
            only_slides=frozenset({slide.slide_index}),
            max_attempts=1,
        )
    )
    if slide.slide_index not in outcome.changed_indices:
        return slide.record
    return next(
        item
        for item in outcome.slides
        if item.get(STATE_FIELD_SLIDE_INDEX) == slide.slide_index
    )


__all__ = ["Rewritten", "length_issues", "with_slide", "within_limits"]
