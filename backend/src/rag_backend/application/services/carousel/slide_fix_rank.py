"""Which of two copies of one slide the fixer keeps."""

from __future__ import annotations

from rag_backend.application.services.carousel.slide_fix_types import (
    SlideIssue,
    SlideTarget,
)
from rag_backend.domain.constants.slide_fix import ISSUE_VOICE_SCORE_LOW


def _rank(target: SlideTarget) -> tuple[int, int]:
    """Copy rules broken (the voice floor aside), then every check failed."""
    rules = sum(1 for issue in target.issues if issue.code != ISSUE_VOICE_SCORE_LOW)
    return rules, len(target.issues)


def _loses_tie(candidate: SlideTarget, best: SlideTarget) -> bool:
    """A copy the judge did not score only carries the score of the one before."""
    return candidate.unscored_ticks > 0 or _scored_lower(candidate, best)


def _scored_lower(candidate: SlideTarget, best: SlideTarget) -> bool:
    if candidate.score is None or best.score is None:
        return False
    return candidate.score < best.score


def newly_broken(candidate: SlideTarget, best: SlideTarget) -> tuple[SlideIssue, ...]:
    """The profile's rules ``candidate`` breaks and ``best`` does not."""
    return tuple(
        issue
        for issue in candidate.issues
        if issue.from_profile and issue not in best.issues
    )


def better_copy(
    candidate: SlideTarget, best: SlideTarget, *, keeps_score: bool
) -> SlideTarget:
    """The candidate when it fails less than the best so far (ties: the newer).

    With ``keeps_score`` a tie goes to the higher voice score that was given.
    """
    rank, best_rank = _rank(candidate), _rank(best)
    if rank == best_rank and keeps_score and _loses_tie(candidate, best):
        return best
    return candidate if rank <= best_rank else best


def is_improvement(
    best: SlideTarget, original: SlideTarget, *, keeps_score: bool
) -> bool:
    """Whether an unfixed slide's ``best`` copy is worth saving.

    It breaks fewer copy rules or, with ``keeps_score``, as many with a higher score.
    """
    rules, stored_rules = _rank(best)[0], _rank(original)[0]
    if rules != stored_rules:
        return rules < stored_rules
    return keeps_score and _scored_lower(original, best)


__all__ = ["better_copy", "is_improvement", "newly_broken"]
