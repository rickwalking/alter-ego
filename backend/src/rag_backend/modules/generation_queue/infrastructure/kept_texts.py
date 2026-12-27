"""Whether the runs of a carousel only approve a step, with its texts as they are."""

from __future__ import annotations

from collections.abc import Mapping

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.constants.carousel_workflow import (
    REVIEW_ACTION_APPROVE,
    RUN_ACTION_REDRIVE,
    STRUCTURED_FEEDBACK_EDITED_SLIDES_KEY,
)
from rag_backend.modules.generation_queue.constants import ACTIVE_STATUSES
from rag_backend.modules.generation_queue.infrastructure.models import (
    GenerationRunModel,
)

_ACTIONS = frozenset({REVIEW_ACTION_APPROVE, RUN_ACTION_REDRIVE})


async def only_approves(session: AsyncSession, project_id: str) -> bool:
    """True when every active run approves a step and takes no edited slides along."""
    payloads = await session.scalars(
        select(GenerationRunModel.payload).where(
            GenerationRunModel.carousel_project_id == project_id,
            GenerationRunModel.status.in_(ACTIVE_STATUSES),
        )
    )
    found = list(payloads)
    return bool(found) and all(_only_approves(payload) for payload in found)


def _only_approves(payload: Mapping[str, object]) -> bool:
    feedback = payload.get("structured_feedback")
    edited = isinstance(feedback, Mapping) and bool(
        feedback.get(STRUCTURED_FEEDBACK_EDITED_SLIDES_KEY)
    )
    return payload.get("action") in _ACTIONS and not edited


__all__ = ["only_approves"]
