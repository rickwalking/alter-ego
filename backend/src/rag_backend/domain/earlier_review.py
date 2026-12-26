"""What the last review of a finished carousel said, and what the next one may add.

A reviewer who reads the whole carousel again finds something else every time. So an
earlier comment may stand, and a new one counts only on a slide that changed since: a
criterion that passed fails again only for a changed slide, and a criterion that failed
keeps failing only for a slide it named before or one that changed.
"""

from __future__ import annotations

from dataclasses import replace

from rag_backend.domain.models.carousel_rubric import (
    CarouselRubricEvaluation,
    CriterionScore,
    EarlierCriterion,
    EarlierReview,
)


def _as_before(now: CriterionScore, earlier: EarlierCriterion) -> CriterionScore:
    return replace(
        now,
        score=max(earlier.score, now.threshold),
        passed=True,
        feedback=earlier.feedback,
        slides=earlier.slides,
    )


def _met(now: CriterionScore) -> CriterionScore:
    """Every earlier comment is settled: the criterion is at its minimum."""
    return replace(now, score=now.threshold, passed=True, feedback="", slides=())


def _settled(
    now: CriterionScore, earlier: EarlierCriterion, changed: frozenset[int]
) -> CriterionScore:
    if now.passed:
        return now
    named = frozenset(now.slides)
    if earlier.passed:
        kept = named & changed
        return (
            replace(now, slides=tuple(sorted(kept)))
            if kept
            else _as_before(now, earlier)
        )
    if not earlier.slides:
        return now
    if not named:
        return replace(now, slides=earlier.slides)
    kept = named & (changed | frozenset(earlier.slides))
    return replace(now, slides=tuple(sorted(kept))) if kept else _met(now)


def _overall(criteria: tuple[CriterionScore, ...]) -> int:
    total = sum(each.weight for each in criteria)
    if not total:
        return 0
    return round(sum(each.score * each.weight for each in criteria) / total)


def after_earlier_review(
    evaluation: CarouselRubricEvaluation, earlier: EarlierReview | None
) -> CarouselRubricEvaluation:
    """``evaluation`` without the new points on slides that did not change."""
    if earlier is None:
        return evaluation
    before = {each.criterion_id: each for each in earlier.criteria}
    criteria = tuple(
        _settled(each, before[each.criterion_id], earlier.changed)
        if each.criterion_id in before
        else each
        for each in evaluation.criteria
    )
    if criteria == evaluation.criteria:
        return evaluation
    return replace(
        evaluation,
        criteria=criteria,
        overall_score=_overall(criteria),
        passed=bool(criteria) and all(each.passed for each in criteria),
    )


__all__ = ["after_earlier_review"]
