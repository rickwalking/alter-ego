"""Which slides the model fix rewrites, and why.

A slide is a target when its PT or EN copy has a blocking violation, or (at
the content gate) when its persona voice score is under the floor. Blocking
rules without a slide (the slide count) cannot be fixed per slide: they are
returned apart so the caller escalates them as they are. A
slide whose stored score is stale (``rescore_pending``) is also a target
at the content gate — with no issues, so the fix loop re-scores it without
a rewrite instead of approving on the stale score.

Pure: no DB, no LLM.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace

from rag_backend.application.services.carousel.claims_approval import (
    written_by_person,
)
from rag_backend.application.services.carousel.claims_gate import slide_violations
from rag_backend.application.services.carousel.outline_normalize import (
    OUTLINE_FIELD_ROLE,
)
from rag_backend.application.services.carousel.presentation_review_pipeline import (
    validate_localized_slides,
)
from rag_backend.application.services.carousel.slide_fix_types import (
    SlideIssue,
    SlideTarget,
)
from rag_backend.domain.constants.carousel_workflow import PHASE_CONTENT
from rag_backend.domain.constants.slide_fix import (
    ISSUE_VOICE_SCORE_LOW,
    ISSUE_VOICE_SCORE_MESSAGE,
    PERSONA_SCORE_SLIDE_KEY,
)
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_OUTLINE,
    STATE_FIELD_PERSONA_SCORES,
    STATE_FIELD_SLIDE_INDEX,
)
from rag_backend.domain.models.carousel_presentation import SlideValidationViolation
from rag_backend.domain.persona_score import pending_rescores, stored_overall


@dataclass(frozen=True)
class TargetQuery:
    """The checkpoint copy and state, the gate phase and the voice floor."""

    records: list[dict[str, object]]
    state: Mapping[str, object]
    policy_version: str
    phase: str
    voice_floor: float


@dataclass(frozen=True)
class TargetSelection:
    """Slides to fix, and the blocking rules no slide fix can clear."""

    targets: tuple[SlideTarget, ...]
    unfixable_rules: tuple[str, ...]


def slide_issues(
    records: list[dict[str, object]],
    policy_version: str,
    state: Mapping[str, object] | None = None,
) -> dict[int, list[SlideIssue]]:
    """Blocking violations per slide index (carousel-wide ones under -1).

    With the carousel's ``state``, the claim rules and banned wording frozen in it
    count too; a personal carousel has none.
    """
    report = validate_localized_slides(records, policy_version=policy_version)
    frozen = slide_violations(state, records) if state else []
    issues: dict[int, list[SlideIssue]] = {}
    found = [_issue(each) for each in report.violations]
    found.extend(replace(_issue(each), from_profile=True) for each in frozen)
    for violation, issue in zip((*report.violations, *frozen), found, strict=True):
        if violation.is_blocker:
            index = violation.slide_index if violation.slide_index else -1
            issues.setdefault(index, []).append(issue)
    return issues


def _issue(violation: SlideValidationViolation) -> SlideIssue:
    return SlideIssue(
        code=violation.code,
        message=violation.message,
        locale=violation.locale or "",
        field=violation.field or "",
    )


def overall_score(value: object) -> float | None:
    """A persona-score entry's ``overall`` on 0-100; None when unscored."""
    return stored_overall(value)


def _slide_entries(state: Mapping[str, object]) -> dict[int, object]:
    """The ``slide_N`` persona-score entries by slide index."""
    raw = state.get(STATE_FIELD_PERSONA_SCORES)
    if not isinstance(raw, Mapping):
        return {}
    prefix = PERSONA_SCORE_SLIDE_KEY.format(index="")
    entries: dict[int, object] = {}
    for key, value in raw.items():
        suffix = str(key).removeprefix(prefix)
        if str(key).startswith(prefix) and suffix.isdigit():
            entries[int(suffix)] = value
    return entries


def slide_scores(state: Mapping[str, object]) -> dict[int, float]:
    """Voice scores (0-100) by slide index; unscored slides are left out."""
    scores: dict[int, float] = {}
    for index, value in _slide_entries(state).items():
        score = overall_score(value)
        if score is not None:
            scores[index] = score
    return scores


def unscored_ticks(state: Mapping[str, object]) -> dict[int, int]:
    """Slides whose stored score is stale, with their unscored ticks."""
    return pending_rescores(state.get(STATE_FIELD_PERSONA_SCORES))


def _roles(state: Mapping[str, object]) -> dict[int, str]:
    raw = state.get(STATE_FIELD_OUTLINE)
    if not isinstance(raw, list):
        return {}
    roles: dict[int, str] = {}
    for position, item in enumerate(raw, start=1):
        if isinstance(item, Mapping):
            index = item.get(STATE_FIELD_SLIDE_INDEX)
            role = item.get(OUTLINE_FIELD_ROLE)
            roles[index if isinstance(index, int) else position] = str(role or "")
    return roles


def voice_issue(score: float, floor: float) -> SlideIssue:
    """The voice score of a slide is under the floor."""
    message = ISSUE_VOICE_SCORE_MESSAGE.format(score=score, floor=floor)
    return SlideIssue(code=ISSUE_VOICE_SCORE_LOW, message=message)


def _voice_issues(query: TargetQuery) -> dict[int, tuple[float, SlideIssue]]:
    if query.phase != PHASE_CONTENT:
        return {}
    return {
        index: (score, voice_issue(score, query.voice_floor))
        for index, score in slide_scores(query.state).items()
        if score < query.voice_floor
    }


def select_targets(query: TargetQuery) -> TargetSelection:
    """The failing slides, in slide order, each with every check it fails.

    At the content gate, a slide whose stored score is
    stale (``rescore_pending``) is also a target — with no issues, so the
    fix loop only re-scores it (no rewrite). Without this, a stale PASSING
    score lets the gate approve and the pending marker never clears.
    A text a person wrote on a company's carousel is no target for its voice.
    """
    by_index = {record.get(STATE_FIELD_SLIDE_INDEX): record for record in query.records}
    rules = slide_issues(query.records, query.policy_version, query.state)
    voice = _voice_issues(query)
    scores = slide_scores(query.state)
    pending = unscored_ticks(query.state) if query.phase == PHASE_CONTENT else {}
    roles = _roles(query.state)
    ours = written_by_person(query.state)
    targets: list[SlideTarget] = []
    for index in sorted(set(rules) | set(voice) | set(pending)):
        record = by_index.get(index)
        if index < 0 or record is None:
            continue
        by_person = PERSONA_SCORE_SLIDE_KEY.format(index=index) in ours
        issues = [*rules.get(index, [])]
        if by_person and not issues:
            continue
        if index in voice and not by_person:
            issues.append(voice[index][1])
        targets.append(
            SlideTarget(
                slide_index=index,
                record=dict(record),
                issues=tuple(issues),
                score=scores.get(index),
                role=roles.get(index, ""),
                unscored_ticks=0 if by_person else pending.get(index, 0),
                by_person=by_person,
            )
        )
    unfixable = tuple(dict.fromkeys(issue.code for issue in rules.get(-1, [])))
    return TargetSelection(targets=tuple(targets), unfixable_rules=unfixable)


__all__ = [
    "TargetQuery",
    "TargetSelection",
    "overall_score",
    "select_targets",
    "slide_issues",
    "slide_scores",
    "unscored_ticks",
    "voice_issue",
]
