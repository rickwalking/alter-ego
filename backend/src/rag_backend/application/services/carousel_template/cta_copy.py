"""Pick the CTA slide sentence for a goal and locale."""

from __future__ import annotations

from rag_backend.domain.constants import LANGUAGE_EN
from rag_backend.domain.constants.carousel_cta import CTA_GOAL_COMMENT, CTA_GOAL_SEND
from rag_backend.modules.business_profile import LocalizedCta


def cta_copy(cta: LocalizedCta, goal: str | None, language: str) -> str:
    """The sentence template for ``goal`` (unknown or None → follow)."""
    sentences = cta.en if language == LANGUAGE_EN else cta.pt
    if goal == CTA_GOAL_SEND:
        return sentences.send
    if goal == CTA_GOAL_COMMENT:
        return sentences.comment
    return sentences.follow


__all__ = ["cta_copy"]
