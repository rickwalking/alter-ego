"""What the reviewer found, added to the state of a carousel that waits for approval."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.schemas.carousel_workflow import (
    EditorialWorkflowStateResponse,
    FinalReviewResponse,
    SlideValidationViolationResponse,
)
from rag_backend.application.services.carousel.final_review_checks import (
    FinishedCarousel,
    review_finished,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_FINAL_REVIEW,
    PHASE_STATUS_AWAITING_HUMAN,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.modules.editorial.public import PovInputsAcl


async def with_final_review(
    db: AsyncSession,
    response: EditorialWorkflowStateResponse,
    carousel: tuple[CarouselProject, Mapping[str, object]],
) -> EditorialWorkflowStateResponse:
    """``response`` with the review, while the finished carousel waits for a person.

    The pictures are read from disk, so the checks run beside the event loop.
    """
    waits = (
        response.current_phase == PHASE_FINAL_REVIEW
        and response.phase_status == PHASE_STATUS_AWAITING_HUMAN
    )
    if not waits:
        return response
    project, state = carousel
    persona = await PovInputsAcl(db).load_persona(project.persona_id)
    finished = FinishedCarousel(project, state, persona)
    review = await asyncio.to_thread(review_finished, finished)
    found = FinalReviewResponse(
        points=[
            SlideValidationViolationResponse(**point.model_dump())
            for point in review.points
        ],
        not_checked=list(review.not_checked),
    )
    return response.model_copy(update={"final_review": found})


__all__ = ["with_final_review"]
