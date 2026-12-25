"""``SavedCoverShelf`` over the editorial library of saved covers."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.content_mode import is_pov_family
from rag_backend.domain.models.saved_cover import saved_slide_cover
from rag_backend.domain.models.slide_cover import SlideCover
from rag_backend.modules.autopilot.domain.saved_cover import (
    SavedCoverFile,
    SavedCoverMenu,
)
from rag_backend.modules.editorial.public import (
    CarouselAutomationAcl,
    CarouselProject,
    SavedCovers,
    carousel_shelf,
)


class EditorialSavedCovers:
    """The saved covers a carousel may use, always of its own company."""

    def __init__(self, session: AsyncSession) -> None:
        self._acl = CarouselAutomationAcl(session)
        self._library = SavedCovers(session)

    async def menu(self, project_id: str) -> SavedCoverMenu:
        """The covers slide 1 does not show now, least used first."""
        project = await self._pov(project_id)
        if project is None:
            return SavedCoverMenu()
        current = project.slide_cover
        shelf = carousel_shelf(project)
        files = [
            SavedCoverFile(asset_id=cover.asset_id, path=str(cover.path))
            for cover in await self._library.visible(shelf)
            if current is None or cover.asset_id != current.asset_id
        ]
        return SavedCoverMenu(
            covers=tuple(files),
            photo_back=current is not None and project.hook_asset_id is not None,
        )

    async def slide_cover(self, project_id: str, asset_id: UUID) -> SlideCover | None:
        """The cover, only while the carousel may use it."""
        project = await self._pov(project_id)
        if project is None:
            return None
        asset = await self._library.find(carousel_shelf(project), asset_id)
        return None if asset is None else saved_slide_cover(asset)

    async def _pov(self, project_id: str) -> CarouselProject | None:
        """The carousel, when its slide 1 shows a photo."""
        project = await self._acl.load_project(project_id)
        if project is None or not is_pov_family(project.content_mode):
            return None
        return project


__all__ = ["EditorialSavedCovers"]
