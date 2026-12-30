"""``CoverStudio`` and ``SlideOne`` over the photo shelf and the editorial facade."""

from __future__ import annotations

import asyncio
from collections.abc import Callable

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.constants.slide_cover import (
    COVER_KIND_DESIGNED,
    COVER_KIND_PHOTO,
)
from rag_backend.domain.models.slide_cover import CoverAssetError, SlideCover
from rag_backend.modules.autopilot.domain.found_cover import CoverSubject, PhotoFound
from rag_backend.modules.autopilot.found_cover_constants import (
    LOG_FOUND_COVER,
    LOG_NOT_TAKEN,
    LOG_TAKEN,
)
from rag_backend.modules.autopilot.infrastructure.designed_cover import designed_cover
from rag_backend.modules.editorial.public import (
    FoundCoverImage,
    own_photo_cover,
    shown_cover,
    store_found_cover,
)
from rag_backend.modules.slide_editor.public import (
    EditorRefusalError,
    PhotoShelf,
    PhotoSource,
)

logger = structlog.get_logger(__name__)


_UNUSABLE = (EditorRefusalError, CoverAssetError)


class EditorialCoverStudio:
    """Covers kept as creator assets, each on a session of its own."""

    def __init__(
        self,
        sessions: Callable[[], AsyncSession],
        shelf: PhotoShelf,
        *,
        for_company: bool,
    ) -> None:
        self._sessions, self._shelf = sessions, shelf
        self._for_company = for_company

    async def take(self, photo: PhotoFound, owner_id: str) -> SlideCover | None:
        """The photo under its licence of now; None when it cannot be used."""
        try:
            picture = await self._shelf.take(PhotoSource(photo.source), photo.title)
            cover = await self._stored(
                FoundCoverImage(
                    owner_id=owner_id,
                    content=picture.content,
                    kind=COVER_KIND_PHOTO,
                    photo=picture.credit,
                )
            )
        except _UNUSABLE as exc:
            logger.info(
                LOG_FOUND_COVER,
                outcome=LOG_NOT_TAKEN,
                library=photo.source,
                error=type(exc).__name__,
            )
            return None
        logger.info(LOG_FOUND_COVER, outcome=LOG_TAKEN, library=photo.source)
        return cover

    async def draw(self, subject: CoverSubject) -> SlideCover:
        """The designed cover of the subject."""
        content = await asyncio.to_thread(designed_cover, subject.topic_id)
        return await self._stored(
            FoundCoverImage(
                owner_id=subject.owner_id, content=content, kind=COVER_KIND_DESIGNED
            )
        )

    async def own_photo(self, owner_id: str) -> SlideCover | None:
        """The person's own photo; None for a company and who has none."""
        if self._for_company:
            return None
        async with self._sessions() as session:
            return await own_photo_cover(session, owner_id)

    async def _stored(self, image: FoundCoverImage) -> SlideCover:
        async with self._sessions() as session:
            cover = await store_found_cover(session, image)
            await session.commit()
            return cover


class ProjectSlideOne:
    """What slide 1 of a carousel shows, on the caller's session."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def cover_of(self, project_id: str) -> SlideCover | None:
        """The cover on slide 1; None for the default one."""
        return await shown_cover(self._session, project_id)


__all__ = ["EditorialCoverStudio", "ProjectSlideOne"]
