"""The covers the autopilot finds itself (ADR-0043), stored and read for it.

- ``store_found_cover``: keep a photo of a free library or a drawn cover;
- ``own_photo_cover``: the person's own next photo as a cover;
- ``shown_cover``: what slide 1 of a carousel shows now.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.constants.slide_cover import COVER_KIND_AI_IMAGE
from rag_backend.domain.models.slide_cover import CoverAssetError, SlideCover
from rag_backend.domain.models.slide_look import PhotoCredit
from rag_backend.modules.editorial.infrastructure.pov_inputs import (
    PovInputsAcl,
    creator_asset_service,
    creator_assets,
)


@dataclass(frozen=True, kw_only=True)
class FoundCoverImage:
    """The bytes of a found or drawn cover, its kind and who took it."""

    owner_id: str
    content: bytes
    kind: str
    photo: PhotoCredit | None = None


async def store_found_cover(
    session: AsyncSession, image: FoundCoverImage
) -> SlideCover:
    """Cut to the slide and keep it; the caller commits.

    Raises ``CoverAssetError``.
    """
    from rag_backend.application.services.carousel.cover_asset_validation import (
        CoverImageUpload,
        validate_cover_image,
    )
    from rag_backend.application.services.carousel.creator_asset_validation import (
        CreatorAssetValidationError,
    )

    try:
        cut = validate_cover_image(CoverImageUpload(image.content, image.kind))
        asset = await creator_asset_service(session).store_cover(image.owner_id, cut)
    except CreatorAssetValidationError as exc:
        raise CoverAssetError(exc.code) from exc
    return SlideCover(
        asset_id=asset.id,
        kind=image.kind,
        staged_path=asset.relative_path,
        photo=image.photo,
    )


async def own_photo_cover(session: AsyncSession, owner_id: str) -> SlideCover | None:
    """The owner's next slide-1 photo; None without one."""
    photo_id = await PovInputsAcl(session).hook_photo_id(owner_id)
    if photo_id is None:
        return None
    asset = await creator_assets(session).get_by_id(UUID(photo_id))
    if asset is None:
        return None
    return SlideCover(
        asset_id=asset.id, kind=COVER_KIND_AI_IMAGE, staged_path=asset.relative_path
    )


async def shown_cover(session: AsyncSession, project_id: str) -> SlideCover | None:
    """The cover on slide 1 of a carousel; None for the default slide 1."""
    from rag_backend.infrastructure.database.carousel_repository import (
        PostgresCarouselRepository,
    )

    repo = PostgresCarouselRepository(session)
    project = await repo.get_project_by_id(UUID(project_id))
    return None if project is None else project.slide_cover


__all__ = [
    "FoundCoverImage",
    "own_photo_cover",
    "shown_cover",
    "store_found_cover",
]
