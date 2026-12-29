"""The verdict of the autopilot's checks on the step a carousel waits at.

The dashboard autopilot asks for it. The gate reading and the rules are the ones of
the owner's autopilot; this module only says what they mean to someone who never
revises or runs a step again on their own.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.modules.autopilot.application.publish_job import SystemClock
from rag_backend.modules.autopilot.constants import (
    GATE_CONTENT,
    GATE_FINAL_REVIEW,
    GATE_RESEARCH,
    REASON_DESIGN,
    REASON_FORBIDDEN,
    REASON_IMAGES,
    REASON_OFF_TOPIC,
    REASON_OUTLINE,
    REASON_PASSED,
    REASON_PERSONA_SCORE,
    REASON_PHASE_FAILED,
    REASON_RESEARCH,
    REASON_UNREAD_LINK,
)
from rag_backend.modules.autopilot.domain.gate import (
    GateAction,
    GateSnapshot,
    PolicyDecision,
)
from rag_backend.modules.autopilot.domain.policy import decide
from rag_backend.modules.autopilot.pov_constants import REASON_PERSONA_NOT_SCORED
from rag_backend.modules.autopilot.quality_constants import REASON_CONTENT_QUALITY

if TYPE_CHECKING:
    from rag_backend.modules.autopilot.infrastructure.editorial_driver import (
        EngineFactory,
    )

_SEPARATOR = ", "
_READ_RESEARCH = frozenset({REASON_PASSED, REASON_RESEARCH, REASON_OFF_TOPIC})
"""What the policy says of a research it could read, good or bad."""


class StepVerdict(StrEnum):
    """What the checks say about the current step."""

    PASSED = "passed"
    HELD = "held"
    WAITING = "waiting"
    FINAL_REVIEW = "final_review"


class HeldBy(StrEnum):
    """The check that holds a step."""

    RESEARCH = "research"
    OFF_TOPIC = "off_topic"
    UNREAD_LINK = "unread_link"
    OUTLINE = "outline"
    VOICE_SCORE = "voice_score"
    VOICE_NOT_SCORED = "voice_not_scored"
    BLOCKED_PHRASE = "blocked_phrase"
    QUALITY = "quality"
    DESIGN = "design"
    IMAGES = "images"
    STEP_FAILED = "step_failed"
    OTHER = "check_failed"


_HELD_BY = {
    REASON_RESEARCH: HeldBy.RESEARCH,
    REASON_OFF_TOPIC: HeldBy.OFF_TOPIC,
    REASON_UNREAD_LINK: HeldBy.UNREAD_LINK,
    REASON_OUTLINE: HeldBy.OUTLINE,
    REASON_PERSONA_SCORE: HeldBy.VOICE_SCORE,
    REASON_PERSONA_NOT_SCORED: HeldBy.VOICE_NOT_SCORED,
    REASON_FORBIDDEN: HeldBy.BLOCKED_PHRASE,
    REASON_CONTENT_QUALITY: HeldBy.QUALITY,
    REASON_DESIGN: HeldBy.DESIGN,
    REASON_IMAGES: HeldBy.IMAGES,
    REASON_PHASE_FAILED: HeldBy.STEP_FAILED,
}


@dataclass(frozen=True, kw_only=True)
class StepCheckConfig:
    """What reading a gate needs, on the caller's session."""

    session: AsyncSession
    engine_factory: EngineFactory
    stale_after_seconds: int


@dataclass(frozen=True, kw_only=True)
class StepCheck:
    """The verdict, with the failed check and what it found.

    ``detail`` is the score, the phrases or the slide numbers behind ``held_by``.
    """

    phase: str
    lock_version: int
    verdict: StepVerdict
    held_by: HeldBy | None = None
    detail: str = ""


async def check_step(config: StepCheckConfig, project_id: str) -> StepCheck:
    """Read the gate and apply the checks. Changes nothing."""
    from rag_backend.modules.autopilot.infrastructure.editorial_driver import (
        EditorialDriverConfig,
        InProcessEditorialDriver,
    )
    from rag_backend.modules.editorial.public import CarouselAutomationAcl

    driver = InProcessEditorialDriver(
        EditorialDriverConfig(
            session=config.session,
            engine_factory=config.engine_factory,
            clock=SystemClock(),
            stale_after_seconds=config.stale_after_seconds,
        )
    )
    snapshot = await driver.read_gate(project_id)
    decision = decide(snapshot)
    if decision.reason == REASON_IMAGES and not snapshot.images:
        acl = CarouselAutomationAcl(config.session)
        if await acl.takes_no_artwork(project_id):
            decision = PolicyDecision(action=GateAction.APPROVE, reason="")
    return step_check(snapshot, decision)


def step_check(snapshot: GateSnapshot, decision: PolicyDecision) -> StepCheck:
    """Put a decision of the policy in the words of a verdict."""
    verdict, reason = _verdict(snapshot, decision)
    return StepCheck(
        phase=snapshot.phase,
        lock_version=snapshot.lock_version,
        verdict=verdict,
        held_by=_held_by(snapshot, reason),
        detail=_detail(snapshot, reason),
    )


def _verdict(
    snapshot: GateSnapshot, decision: PolicyDecision
) -> tuple[StepVerdict, str]:
    if snapshot.phase == GATE_FINAL_REVIEW or decision.action is GateAction.STOP:
        return StepVerdict.FINAL_REVIEW, ""
    if decision.action is GateAction.WAIT:
        return StepVerdict.WAITING, ""
    reason = _hold_reason(snapshot, decision)
    return (StepVerdict.HELD, reason) if reason else (StepVerdict.PASSED, "")


def _waits_for_a_link(snapshot: GateSnapshot, decision: PolicyDecision) -> bool:
    """Whether a link the person gave was not read, so they paste it or go on without.

    The owner's own autopilot does not ask this: its links are the scout's finds.
    """
    return (
        snapshot.phase == GATE_RESEARCH
        and snapshot.unread_link
        and decision.reason in _READ_RESEARCH
    )


def _hold_reason(snapshot: GateSnapshot, decision: PolicyDecision) -> str:
    if _waits_for_a_link(snapshot, decision):
        return REASON_UNREAD_LINK
    if decision.action is not GateAction.APPROVE:
        return decision.reason
    if snapshot.phase == GATE_CONTENT and snapshot.pending_rescores:
        return REASON_PERSONA_NOT_SCORED
    return snapshot.engine_blocker


def _held_by(snapshot: GateSnapshot, reason: str) -> HeldBy | None:
    """The check behind ``reason``.

    A blocker of the approval itself is about the texts, also at a later step: the
    claims of a company are checked from the writing on.
    """
    if not reason:
        return None
    if reason == snapshot.engine_blocker:
        return HeldBy.QUALITY
    if reason == REASON_DESIGN and snapshot.phase == GATE_CONTENT:
        return HeldBy.QUALITY
    return _HELD_BY.get(reason, HeldBy.OTHER)


def _detail(snapshot: GateSnapshot, reason: str) -> str:
    if reason == REASON_PERSONA_SCORE and snapshot.persona_score is not None:
        return f"{snapshot.persona_score:g}"
    if reason == REASON_FORBIDDEN:
        return _SEPARATOR.join(snapshot.forbidden_hits)
    if reason == REASON_CONTENT_QUALITY:
        slides = {
            violation.slide_index
            for violation in snapshot.quality_violations
            if violation.slide_index is not None
        }
        return _SEPARATOR.join(str(number) for number in sorted(slides))
    return ""


__all__ = [
    "HeldBy",
    "StepCheck",
    "StepCheckConfig",
    "StepVerdict",
    "check_step",
    "step_check",
]
