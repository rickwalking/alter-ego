"""Take a published carousel off the site, and know that it was there.

Off the site the carousel is not public: no list, no page. What was made from it
goes on: its blog post stays readable and an Instagram post that is scheduled still
finds its pictures. Only the person's own "publish on the site" puts it back.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import ColumnElement, delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.infrastructure.database.models.carousel_site_removal import (
    CarouselSiteRemovalModel,
)


def off_the_site(project_id: ColumnElement[str]) -> ColumnElement[bool]:
    """The carousel of the outer query was taken off the site."""
    return (
        select(CarouselSiteRemovalModel.project_id)
        .where(CarouselSiteRemovalModel.project_id == project_id)
        .exists()
    )


async def is_off_the_site(session: AsyncSession, project_id: str) -> bool:
    """Whether a person took this carousel off the site and it is not back."""
    found = await session.scalar(
        select(CarouselSiteRemovalModel.project_id).where(
            CarouselSiteRemovalModel.project_id == project_id
        )
    )
    return found is not None


async def take_off_the_site(
    session: AsyncSession, project_id: str, user_id: str
) -> bool:
    """Take the carousel off; False when it was not on the site. The caller commits.

    The row is locked, so two requests at once leave one removal.
    """
    project = await session.scalar(
        select(CarouselProjectModel)
        .where(CarouselProjectModel.id == project_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if project is None or not project.is_public:
        return False
    project.is_public = False
    session.add(
        CarouselSiteRemovalModel(
            project_id=project_id, removed_by=user_id, removed_at=datetime.now(UTC)
        )
    )
    await session.flush()
    return True


async def forget_removal(session: AsyncSession, project_id: str) -> None:
    """The carousel is back on the site. The caller commits."""
    await session.execute(
        delete(CarouselSiteRemovalModel).where(
            CarouselSiteRemovalModel.project_id == project_id
        )
    )


__all__ = ["forget_removal", "is_off_the_site", "off_the_site", "take_off_the_site"]
