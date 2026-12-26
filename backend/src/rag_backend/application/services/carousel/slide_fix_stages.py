"""Which model fixes a slide, how often each one may try, and what each try did."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import structlog

from rag_backend.application.services.carousel.slide_fix_types import (
    DeckContext,
    FixAttempt,
    SlideFixSettings,
    SlideFixTools,
    SlideRewriter,
)
from rag_backend.domain.constants.slide_fix import (
    LOG_SLIDE_FIX_ATTEMPT,
    MODEL_ROLE_FAST,
    MODEL_ROLE_REASONING,
)
from rag_backend.domain.constants.workflow_state_fields import STATE_FIELD_PROJECT_ID

logger = structlog.get_logger()


@dataclass(frozen=True)
class FixStage:
    """One model and how many attempts it gets."""

    rewriter: SlideRewriter
    role: str
    attempts: int


def fix_stages(
    tools: SlideFixTools, settings: SlideFixSettings
) -> tuple[FixStage, ...]:
    """The fast model, then the reasoning model when one is wired."""
    fast = FixStage(tools.rewriter, MODEL_ROLE_FAST, max(1, settings.attempts))
    stronger = tools.escalation_rewriter
    if stronger is None or settings.escalation_attempts <= 0:
        return (fast,)
    escalation = FixStage(stronger, MODEL_ROLE_REASONING, settings.escalation_attempts)
    return (fast, escalation)


def log_attempt(deck: DeckContext, attempt: FixAttempt) -> None:
    """Say what an attempt did as soon as it ends, so that a running fix can be followed."""
    project_id = str(deck.state.get(STATE_FIELD_PROJECT_ID) or "")
    logger.info(LOG_SLIDE_FIX_ATTEMPT, project_id=project_id, **asdict(attempt))


__all__ = ["FixStage", "fix_stages", "log_attempt"]
