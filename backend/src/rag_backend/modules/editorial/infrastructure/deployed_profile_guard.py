"""Refuse to generate a carousel whose profile this deployment does not serve."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.business_profile import carousel_profile


async def ensure_deployed_profile(db: AsyncSession | None, project_id: str) -> None:
    """Raise before any model call when the carousel is not this deployment's.

    Also raises when its stored profile was changed. Without a session, or without
    a row, there is nothing to check; the engine reports a missing carousel itself.
    """
    if db is None:
        return
    project = await db.get(CarouselProjectModel, project_id)
    if project is not None:
        carousel_profile(project)


__all__ = ["ensure_deployed_profile"]
