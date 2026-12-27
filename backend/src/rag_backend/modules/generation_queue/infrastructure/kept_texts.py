"""What the runs of a carousel that are queued or going on were asked to do."""

from __future__ import annotations

from collections.abc import Mapping

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.constants.carousel_workflow import (
    PHASE_IMAGES,
    REVIEW_ACTION_APPROVE,
    RUN_ACTION_REDRIVE,
    STRUCTURED_FEEDBACK_EDITED_SLIDES_KEY,
)
from rag_backend.modules.generation_queue.constants import ACTIVE_STATUSES
from rag_backend.modules.generation_queue.domain.models import StepRuns
from rag_backend.modules.generation_queue.infrastructure.models import (
    GenerationRunModel,
)

_ACTION = "action"
_ACTIONS = frozenset({REVIEW_ACTION_APPROVE, RUN_ACTION_REDRIVE})


async def step_runs(session: AsyncSession, project_id: str) -> StepRuns:
    """Read what the active runs of the carousel were asked.

    The row of the carousel keeps the step of the decision until the run ends, while
    the workflow goes on: the run that draws the pictures approved the step before.
    """
    from rag_backend.infrastructure.database.models import CarouselProjectModel

    payloads = await session.scalars(
        select(GenerationRunModel.payload).where(
            GenerationRunModel.carousel_project_id == project_id,
            GenerationRunModel.status.in_(ACTIVE_STATUSES),
        )
    )
    found = list(payloads)
    decided_at = await session.scalar(
        select(CarouselProjectModel.current_phase).where(
            CarouselProjectModel.id == project_id
        )
    )
    approved = any(one.get(_ACTION) == REVIEW_ACTION_APPROVE for one in found)
    return StepRuns(
        approves_pictures=approved and decided_at == PHASE_IMAGES,
        keeps_texts=bool(found) and all(_keeps_texts(one) for one in found),
    )


def _keeps_texts(payload: Mapping[str, object]) -> bool:
    feedback = payload.get("structured_feedback")
    edited = isinstance(feedback, Mapping) and bool(
        feedback.get(STRUCTURED_FEEDBACK_EDITED_SLIDES_KEY)
    )
    return payload.get(_ACTION) in _ACTIONS and not edited


__all__ = ["step_runs"]
