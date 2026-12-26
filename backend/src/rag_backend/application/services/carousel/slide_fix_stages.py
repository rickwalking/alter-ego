"""Which model fixes a slide, and how often each one may try."""

from __future__ import annotations

from dataclasses import dataclass

from rag_backend.application.services.carousel.slide_fix_types import (
    SlideFixSettings,
    SlideFixTools,
    SlideRewriter,
)
from rag_backend.domain.constants.slide_fix import (
    MODEL_ROLE_FAST,
    MODEL_ROLE_REASONING,
)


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


__all__ = ["FixStage", "fix_stages"]
