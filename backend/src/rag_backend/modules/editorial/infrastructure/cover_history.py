"""What the owner's earlier covers used: photos, and written scenes.

Every read is scoped to the carousel's owner. Library photos have an owner and
no company, so the photo rotation is the owner's; the scenes are also scoped
to the carousel's company (a carousel without a stored company belongs to the
default one).
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.cover_generation import prompt_digest
from rag_backend.domain.constants.cover_scene import (
    LATEST_SCENES,
    PHOTO_HISTORY_COVERS,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.cover_generation import CoverGenerationStatus
from rag_backend.domain.models.cover_scene import CoverScene
from rag_backend.infrastructure.database.models import (
    CarouselCoverGenerationModel,
    CarouselCoverSceneModel,
    UserModel,
)
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.business_profile import DEFAULT_BUSINESS_PROFILE_KEY

_Generation = CarouselCoverGenerationModel
_Scene = CarouselCoverSceneModel


class CoverHistory:
    """The earlier covers' photos and scenes, on one session."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def photo_uses(self, owner_id: str) -> dict[UUID, datetime]:
        """When each photo last went with a generation of the owner.

        Failed generations count too: a photo that cannot be read would
        otherwise stay first in line forever.
        """
        rows = await self._session.execute(
            select(_Generation.photo_ids, _Generation.created_at)
            .where(_Generation.owner_id == owner_id)
            .order_by(_Generation.created_at.desc())
            .limit(PHOTO_HISTORY_COVERS)
        )
        last_used: dict[UUID, datetime] = {}
        for photo_ids, used_at in rows:
            for photo_id in photo_ids or []:
                last_used.setdefault(UUID(photo_id), used_at)
        return last_used

    async def latest_scenes(self, project: CarouselProject) -> tuple[CoverScene, ...]:
        """The scenes of the latest covers that did not fail, newest first."""
        company = project.business_profile_key or DEFAULT_BUSINESS_PROFILE_KEY
        carousel = CarouselProjectModel
        rows = await self._session.scalars(
            select(_Scene)
            .join(_Generation, _Generation.id == _Scene.generation_id)
            .join(carousel, carousel.id == _Generation.project_id)
            .where(
                _Generation.owner_id == project.owner_id,
                _Generation.status != CoverGenerationStatus.FAILED.value,
                func.coalesce(
                    carousel.business_profile_key, DEFAULT_BUSINESS_PROFILE_KEY
                )
                == company,
            )
            .order_by(_Generation.created_at.desc(), _Generation.id)
            .limit(LATEST_SCENES)
        )
        return tuple(row.to_entity() for row in rows)

    async def owner_name(self, owner_id: str) -> str:
        """The owner's name, which a scene must not mention."""
        name = await self._session.scalar(
            select(UserModel.full_name).where(UserModel.id == owner_id)
        )
        return str(name or "")

    async def record_scene(self, generation_id: UUID, scene: CoverScene) -> None:
        """Keep the scene and make the generation's hash the direction's (committed)."""
        self._session.add(_Scene.from_entity(str(generation_id), scene))
        await self._session.execute(
            update(_Generation)
            .where(_Generation.id == str(generation_id))
            .values(prompt_sha256=prompt_digest(scene.direction()))
        )
        await self._session.commit()


__all__ = ["CoverHistory"]
