"""CTA slide goals (growth plan 16.3 F / 16.4 #5).

One specific action per carousel instead of the generic "Siga para mais
conteúdo como esse". The sentence of each goal is part of the business profile.
"""

from __future__ import annotations

CTA_GOAL_FOLLOW = "follow"
CTA_GOAL_SEND = "send"
CTA_GOAL_COMMENT = "comment"
DEFAULT_CTA_GOAL = CTA_GOAL_FOLLOW
CTA_GOALS: frozenset[str] = frozenset({
    CTA_GOAL_FOLLOW,
    CTA_GOAL_SEND,
    CTA_GOAL_COMMENT,
})

__all__ = [
    "CTA_GOALS",
    "CTA_GOAL_COMMENT",
    "CTA_GOAL_FOLLOW",
    "CTA_GOAL_SEND",
    "DEFAULT_CTA_GOAL",
]
