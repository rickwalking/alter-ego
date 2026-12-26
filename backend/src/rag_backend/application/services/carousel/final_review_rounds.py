"""The rounds of a final review: what was said, how often it failed, who may end it.

Editing a text drops its scores, so what the last round said is kept apart from them in
the workflow. After two failed rounds in a row a person may approve the text that was
scored, with a written reason that is stored with the scores and in the audit log. The
claim rules are checked elsewhere, before any of this, and take no reason.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime

from rag_backend.application.services.carousel.localized_slide_builder import as_dict
from rag_backend.domain.constants.carousel_rubric import STATE_KEY_CONTENT_HASH
from rag_backend.domain.constants.final_review_rounds import (
    APPROVAL_AT_KEY,
    APPROVAL_CRITERIA_KEY,
    APPROVAL_GIVEN_KEY,
    APPROVAL_REASON_KEY,
    APPROVAL_REASON_MIN_CHARS,
    APPROVAL_REVIEWER_KEY,
    FAILED_ROUNDS_BEFORE_REASON,
    ROUNDS_CONTENT_HASH_KEY,
    ROUNDS_CRITERIA_KEY,
    ROUNDS_FAILED_KEY,
    ROUNDS_RUBRIC_KEY,
    ROUNDS_SLIDES_KEY,
    SCORES_FAILED_ROUNDS_KEY,
    SCORES_PERSON_MAY_APPROVE_KEY,
    STATE_FIELD_REVIEW_ROUNDS,
)
from rag_backend.domain.models.carousel_rubric import (
    CarouselRubric,
    EarlierCriterion,
    EarlierReview,
)

Record = Mapping[str, object]


@dataclass(frozen=True)
class ScoredText:
    """The text of a round: each slide's words and the rubric they are read against."""

    rubric: CarouselRubric
    slides: Mapping[object, str]


def _whole(value: object) -> int:
    return value if type(value) is int else 0


def _fingerprints(slides: Mapping[object, str]) -> dict[str, str]:
    return {
        str(number): hashlib.sha256(text.encode("utf-8")).hexdigest()
        for number, text in slides.items()
    }


def _rubric_key(rubric: CarouselRubric) -> str:
    return f"{rubric.id}:{rubric.version}"


def _rounds(state: Record, rubric: CarouselRubric) -> Record:
    """The rounds under this rubric; another rubric starts again."""
    kept = as_dict(state.get(STATE_FIELD_REVIEW_ROUNDS)) or {}
    return kept if kept.get(ROUNDS_RUBRIC_KEY) == _rubric_key(rubric) else {}


def _criteria(source: Record) -> list[Record]:
    raw = source.get(ROUNDS_CRITERIA_KEY)
    return (
        [each for each in raw if isinstance(each, Mapping)]
        if isinstance(raw, list)
        else []
    )


def _earlier_criterion(row: Record) -> EarlierCriterion:
    slides = row.get("slides")
    return EarlierCriterion(
        criterion_id=str(row.get("id", "")),
        score=_whole(row.get("score")),
        passed=bool(row.get("passed")),
        feedback=str(row.get("feedback") or ""),
        slides=tuple(each for each in slides if type(each) is int)
        if isinstance(slides, list)
        else (),
    )


def earlier_review(state: Record, text: ScoredText) -> EarlierReview | None:
    """What the last round said and the slides that changed since; None at the first."""
    rounds = _rounds(state, text.rubric)
    criteria = tuple(_earlier_criterion(row) for row in _criteria(rounds))
    if not criteria:
        return None
    before = as_dict(rounds.get(ROUNDS_SLIDES_KEY)) or {}
    changed = frozenset(
        int(number)
        for number, mark in _fingerprints(text.slides).items()
        if number.isdigit() and before.get(number) != mark
    )
    return EarlierReview(criteria, changed)


def after_round(state: Record, text: ScoredText, scores: Record) -> dict[str, object]:
    """The rounds with this scoring in them; the same text is never counted twice."""
    rounds = _rounds(state, text.rubric)
    scored_for = scores.get(STATE_KEY_CONTENT_HASH)
    if rounds and rounds.get(ROUNDS_CONTENT_HASH_KEY) == scored_for:
        return dict(rounds)
    criteria = _criteria(scores)
    failed = any(not each.get("passed") for each in criteria)
    return {
        ROUNDS_RUBRIC_KEY: _rubric_key(text.rubric),
        ROUNDS_CONTENT_HASH_KEY: scored_for,
        ROUNDS_FAILED_KEY: _whole(rounds.get(ROUNDS_FAILED_KEY)) + 1 if failed else 0,
        ROUNDS_SLIDES_KEY: _fingerprints(text.slides),
        ROUNDS_CRITERIA_KEY: [
            {
                key: each.get(key)
                for key in ("id", "score", "passed", "feedback", "slides")
            }
            for each in criteria
        ],
    }


def rounds_ended(state: Record) -> dict[str, object]:
    """The rounds once a person approved: what was said stays, the count starts again."""
    kept = as_dict(state.get(STATE_FIELD_REVIEW_ROUNDS)) or {}
    return {**kept, ROUNDS_FAILED_KEY: 0}


def with_rounds(scores: Record, rounds: Record) -> dict[str, object]:
    """``scores`` with the failed rounds and whether a person may approve them."""
    failed = _whole(rounds.get(ROUNDS_FAILED_KEY))
    return {
        **scores,
        SCORES_FAILED_ROUNDS_KEY: failed,
        SCORES_PERSON_MAY_APPROVE_KEY: failed >= FAILED_ROUNDS_BEFORE_REASON,
    }


def takes_reason(scores: object, reason: str) -> bool:
    """Whether a person's ``reason`` is enough to approve these low scores."""
    held = as_dict(scores) or {}
    return (
        held.get(SCORES_PERSON_MAY_APPROVE_KEY) is True
        and len(reason.strip()) >= APPROVAL_REASON_MIN_CHARS
    )


def given_reason(state: Record) -> str:
    """The reason that came with the decision being taken, if any."""
    given = as_dict(state.get(APPROVAL_GIVEN_KEY)) or {}
    return str(given.get(APPROVAL_REASON_KEY) or "")


def approval_record(state: Record, scores: Record) -> dict[str, object]:
    """Who approved below the minimum, why, when, and which scores were low."""
    given = as_dict(state.get(APPROVAL_GIVEN_KEY)) or {}
    return {
        APPROVAL_REASON_KEY: given_reason(state).strip(),
        APPROVAL_REVIEWER_KEY: str(given.get(APPROVAL_REVIEWER_KEY) or ""),
        APPROVAL_AT_KEY: datetime.now(UTC).isoformat(),
        APPROVAL_CRITERIA_KEY: [
            {key: each.get(key) for key in ("id", "name", "score", "threshold")}
            for each in _criteria(scores)
            if not each.get("passed")
        ],
    }


__all__ = [
    "ScoredText",
    "after_round",
    "approval_record",
    "earlier_review",
    "given_reason",
    "rounds_ended",
    "takes_reason",
    "with_rounds",
]
