"""The finished carousel's saved copy must pass the claim rules at the final approval.

A caption or a slide edited after the content gate is saved on the carousel, not in the
workflow state, and the saved copy is what is exported.
"""

from __future__ import annotations

from collections.abc import Mapping
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.carousel_repair_projection import (
    localized_from_slides,
)
from rag_backend.application.services.carousel.claims_gate import (
    claims_block_approval,
    post_violations,
)
from rag_backend.application.services.carousel.editorial_distribution_pack import (
    load_carousel_project,
    load_carousel_slides,
)
from rag_backend.application.services.carousel.final_review_avatar import (
    ReviewDecision,
)
from rag_backend.domain.constants.carousel_workflow import (
    ERR_PRESENTATION_VALIDATION_BLOCKED,
)
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_CAPTION,
    STATE_FIELD_CLAIM_RULES,
    STATE_FIELD_LINKEDIN_POST_EN,
    STATE_FIELD_LINKEDIN_POST_PT,
    STATE_FIELD_LOCALIZED_SLIDES,
)


async def _with_saved_copy(
    db: AsyncSession | None, project_id: str, state: Mapping[str, object]
) -> Mapping[str, object]:
    """``state`` with the copy saved on the carousel, when there is one."""
    project = None if db is None else await load_carousel_project(db, project_id)
    if db is None or project is None:
        return state
    slides = await load_carousel_slides(db, UUID(project_id))
    return {
        **state,
        STATE_FIELD_LOCALIZED_SLIDES: localized_from_slides(slides),
        STATE_FIELD_CAPTION: project.caption,
        STATE_FIELD_LINKEDIN_POST_PT: project.linkedin_post_pt,
        STATE_FIELD_LINKEDIN_POST_EN: project.linkedin_post_en,
    }


async def ensure_final_review_claims(
    db: AsyncSession | None, decision: ReviewDecision, state: Mapping[str, object]
) -> None:
    """Raise ``ValueError`` when the saved copy breaks a claim rule."""
    if not state.get(STATE_FIELD_CLAIM_RULES) or not decision.is_final_approve:
        return
    saved = await _with_saved_copy(db, decision.project_id, state)
    if claims_block_approval(saved) or post_violations(saved):
        raise ValueError(ERR_PRESENTATION_VALIDATION_BLOCKED)


__all__ = ["ensure_final_review_claims"]
