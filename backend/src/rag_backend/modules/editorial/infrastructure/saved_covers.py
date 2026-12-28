"""The saved covers of a company: every cover generated for one of its carousels.

A cover is in the library when a generation that succeeded stored it with the role
``cover``. The prompts ask for an image without text and the headline is drawn by the
slide template, so what is stored is the clean picture. Covers sent with a topic
(screenshots, Reel covers) may carry text; no generation made them, so they never are.

A cover is read through a ``CoverShelf``: one company's covers, and in the personal
studio only one owner's. An id from elsewhere is simply not found.

The ORM and the carousel services are imported lazily (the editorial facade loads
while the ORM registry is still initialising).
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Select, exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.clock import utc_now
from rag_backend.domain.constants.creator_asset import CREATOR_ASSET_ROLE_COVER
from rag_backend.domain.constants.saved_cover import SAVED_COVERS_LIMIT
from rag_backend.domain.models import CarouselProject, CarouselStatus, User
from rag_backend.domain.models.carousel_creator_asset import CarouselCreatorAsset
from rag_backend.domain.models.cover_generation import CoverGenerationStatus
from rag_backend.domain.models.saved_cover import (
    CoverShelf,
    CoverUses,
    SavedCover,
    least_used,
    saved_slide_cover,
)
from rag_backend.domain.models.slide_cover import slide_cover_from_row
from rag_backend.modules.business_profile import (
    assets_of,
    carousel_company_key,
    carousels_of,
    is_tenant_carousel,
    working_company_key,
    works_as_company,
)
from rag_backend.modules.editorial.infrastructure.pov_inputs import (
    creator_asset_service,
)

if TYPE_CHECKING:
    from rag_backend.infrastructure.database.models.carousel_creator_asset import (
        CarouselCreatorAssetModel,
    )


def carousel_shelf(project: CarouselProject) -> CoverShelf:
    """The covers a carousel may use: its company's, and its owner's when personal."""
    return CoverShelf(
        company=carousel_company_key(project),
        owner_id=None if is_tenant_carousel(project) else project.owner_id or "",
    )


def request_shelf(user: User) -> CoverShelf:
    """The covers of the company the request works as."""
    return CoverShelf(
        company=working_company_key(),
        owner_id=None if works_as_company() else str(user.id),
    )


@dataclass(frozen=True)
class CoverPage:
    """Some covers and their files; ``more`` when the shelf goes on after them."""

    files: tuple[tuple[UUID, Path], ...]
    more: bool


class SavedCovers:
    """The library over the creator-asset rows and files of one session."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._files = creator_asset_service(session)

    async def visible(self, shelf: CoverShelf) -> tuple[SavedCover, ...]:
        """The covers that may be offered, least used first."""
        rows = await self._session.scalars(
            _on_shelf(shelf, hidden=False).limit(SAVED_COVERS_LIMIT)
        )
        uses = await self._uses(shelf.company)
        assets = [row.to_entity() for row in rows]
        return least_used(
            SavedCover(asset=asset, uses=uses.get(asset.id, CoverUses()), path=path)
            for asset in assets
            if (path := self._files.stored_file(asset)) is not None
        )

    async def newest(self, shelf: CoverShelf, rows: range) -> CoverPage:
        """The covers that may be offered, newest first, a few at a time."""
        found = await self._session.scalars(
            _on_shelf(shelf, hidden=False).slice(rows.start, rows.stop + 1)
        )
        assets = [row.to_entity() for row in found]
        wanted = len(rows)
        files = tuple(
            (asset.id, path)
            for asset in assets[:wanted]
            if (path := self._files.stored_file(asset)) is not None
        )
        return CoverPage(files=files, more=len(assets) > wanted)

    async def for_carousel(
        self, project: CarouselProject
    ) -> tuple[CarouselCreatorAsset, ...]:
        """The covers the carousel may use, least used first."""
        covers = await self.visible(carousel_shelf(project))
        return tuple(cover.asset for cover in covers)

    async def find(
        self, shelf: CoverShelf, asset_id: UUID
    ) -> CarouselCreatorAsset | None:
        """The cover, only while it may be offered from this shelf."""
        row = await self._row(shelf, asset_id)
        if row is None or row.hidden_at is not None:
            return None
        asset = row.to_entity()
        return asset if self._files.has_stored_file(asset) else None

    async def image(self, shelf: CoverShelf, asset_id: UUID) -> Path | None:
        """The stored picture, hidden or not; None when it is not on this shelf."""
        row = await self._row(shelf, asset_id)
        return None if row is None else self._files.stored_file(row.to_entity())

    async def hide(self, shelf: CoverShelf, asset_id: UUID) -> bool:
        """Stop offering the cover (committed); False when it is not on this shelf."""
        return await self._mark(shelf, asset_id, hidden=True)

    async def show(self, shelf: CoverShelf, asset_id: UUID) -> bool:
        """Offer the cover again (committed); False when it is not on this shelf."""
        return await self._mark(shelf, asset_id, hidden=False)

    async def _mark(self, shelf: CoverShelf, asset_id: UUID, *, hidden: bool) -> bool:
        row = await self._row(shelf, asset_id)
        if row is None:
            return False
        row.hidden_at = utc_now() if hidden else None
        await self._session.commit()
        return True

    async def _row(
        self, shelf: CoverShelf, asset_id: UUID
    ) -> CarouselCreatorAssetModel | None:
        rows = await self._session.scalars(
            _on_shelf(shelf, hidden=True).filter_by(id=str(asset_id))
        )
        return rows.one_or_none()

    async def _uses(self, company: str) -> dict[UUID, CoverUses]:
        """How often each cover is on slide 1 of the company's carousels.

        A failed carousel never showed its cover, so it does not count.
        """
        from rag_backend.infrastructure.database.models.carousel import (
            CarouselProjectModel as Project,
        )

        rows = await self._session.execute(
            select(Project.slide_cover, Project.created_at).where(
                Project.slide_cover.is_not(None),
                Project.status != CarouselStatus.FAILED.value,
                carousels_of(company),
            )
        )
        moments = defaultdict(list)
        for stored, created_at in rows:
            cover = slide_cover_from_row(stored)
            if cover is not None:
                moments[cover.asset_id].append(created_at)
        return {
            asset_id: CoverUses(count=len(found), latest=max(found))
            for asset_id, found in moments.items()
        }


def _on_shelf(
    shelf: CoverShelf, *, hidden: bool
) -> Select[tuple[CarouselCreatorAssetModel]]:
    """The generated covers of the shelf, newest first; the hidden ones when asked."""
    from rag_backend.infrastructure.database.models import (
        CarouselCoverGenerationModel as Generation,
    )
    from rag_backend.infrastructure.database.models.carousel_creator_asset import (
        CarouselCreatorAssetModel as Asset,
    )

    generated = exists().where(
        Generation.result_asset_id == Asset.id,
        Generation.status == CoverGenerationStatus.SUCCEEDED.value,
    )
    covers = (
        select(Asset)
        .where(
            Asset.role == CREATOR_ASSET_ROLE_COVER,
            generated,
            assets_of(shelf.company),
        )
        .order_by(Asset.created_at.desc(), Asset.id)
    )
    if not hidden:
        covers = covers.where(Asset.hidden_at.is_(None))
    if shelf.owner_id is None:
        return covers
    return covers.where(Asset.owner_id == shelf.owner_id)


@dataclass(frozen=True, kw_only=True)
class SavedCoverChoice:
    """A new carousel and the saved cover its owner chose for slide 1."""

    project: CarouselProject
    asset: CarouselCreatorAsset


async def bind_saved_cover(
    session: AsyncSession, choice: SavedCoverChoice
) -> CarouselProject:
    """Put the cover on slide 1 of a carousel that has not started yet."""
    from rag_backend.infrastructure.database.carousel_repository import (
        PostgresCarouselRepository,
    )
    from rag_backend.modules.editorial.infrastructure.carousel_cover import (
        stage_slide_cover,
    )

    covered = replace(choice.project, slide_cover=saved_slide_cover(choice.asset))
    if not await stage_slide_cover(session, covered):
        return choice.project
    return await PostgresCarouselRepository(session).update_project(covered)


__all__ = [
    "CoverPage",
    "SavedCoverChoice",
    "SavedCovers",
    "bind_saved_cover",
    "carousel_shelf",
    "request_shelf",
]
