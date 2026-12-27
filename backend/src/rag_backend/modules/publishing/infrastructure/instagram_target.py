"""Load the carousel row the Instagram publish pre-checks need."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.infrastructure.database.models.carousel import (
    CarouselProjectModel,
    CarouselSlideModel,
)
from rag_backend.modules.business_profile import ensure_profile_can_publish
from rag_backend.modules.publishing.domain.instagram_target import (
    InstagramPublishTarget,
)
from rag_backend.modules.publishing.infrastructure.site_removal import is_off_the_site


async def load_instagram_publish_target(
    session: AsyncSession,
    project_id: str,
) -> InstagramPublishTarget | None:
    """Return the target, or None when the carousel does not exist.

    A carousel taken off the site still counts as released: its post goes out.
    """
    project = await session.get(CarouselProjectModel, project_id)
    if project is None:
        return None
    ensure_profile_can_publish(project)
    released = project.is_public or await is_off_the_site(session, project_id)
    numbers = await _slide_numbers(session, project_id)
    caption = project.caption if isinstance(project.caption, str) else ""
    return InstagramPublishTarget(
        workflow_status=str(project.workflow_status),
        status=str(project.status),
        is_public=released,
        caption=caption,
        slide_numbers=numbers,
    )


async def _slide_numbers(session: AsyncSession, project_id: str) -> tuple[int, ...]:
    result = await session.execute(
        select(CarouselSlideModel.slide_number)
        .where(CarouselSlideModel.project_id == project_id)
        .order_by(CarouselSlideModel.slide_number)
    )
    return tuple(int(number) for number in result.scalars().all())
