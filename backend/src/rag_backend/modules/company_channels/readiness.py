"""Whether one carousel of a company can go out now, and with what.

Asked when a person publishes or schedules it, and again right before it is posted: the
company, its profile, the approval, the files and the texts may have changed meanwhile.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
from dataclasses import dataclass
from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.artifact_health import (
    CarouselArtifactHealthRequest,
    evaluate_carousel_artifacts,
)
from rag_backend.application.services.carousel.picture_files import slide_picture
from rag_backend.domain.carousel_files import CarouselFiles, carousel_files
from rag_backend.domain.constants import LANGUAGE_PT
from rag_backend.domain.constants.instagram_publish import (
    MAX_INSTAGRAM_CAROUSEL_ITEMS,
    MIN_INSTAGRAM_CAROUSEL_ITEMS,
)
from rag_backend.domain.models import CarouselProject, CarouselSlide
from rag_backend.modules.business_profile import (
    PublicationRefusedError,
    chosen_profile,
    ensure_carousel_may_go_out,
)
from rag_backend.modules.company_channels.constants import (
    ERR_FILES_NOT_READY,
    ERR_NO_CAPTION,
    ERR_NOT_APPROVED,
    ERR_SLIDE_COUNT,
)
from rag_backend.modules.company_channels.domain.errors import (
    CarouselUnknownError,
    NotPublishableError,
)
from rag_backend.modules.company_channels.infrastructure.publication_rows import (
    is_approved,
)

if TYPE_CHECKING:
    from rag_backend.infrastructure.database.models import CarouselProjectModel

SLIDE_FILE = "slide_{number}.jpg"


@dataclass(frozen=True)
class Content:
    """What a post is made of; the fingerprint changes when any of it does."""

    caption: str
    slides: tuple[int, ...]
    fingerprint: str


async def company_carousel(
    session: AsyncSession, company: str, project_id: str
) -> CarouselProjectModel:
    """The company's own carousel; any other raises ``CarouselUnknownError``."""
    from rag_backend.infrastructure.database.models import CarouselProjectModel

    row = await session.get(CarouselProjectModel, project_id, populate_existing=True)
    if row is None or row.business_profile_key != company:
        raise CarouselUnknownError
    return row


async def content_to_publish(
    session: AsyncSession, carousel: CarouselProjectModel
) -> Content:
    """What goes out of ``carousel``, as the company at work.

    Raises ``NotPublishableError`` with the first thing that is in the way.
    """
    try:
        ensure_carousel_may_go_out(carousel, chosen_profile())
    except PublicationRefusedError as exc:
        raise NotPublishableError(exc.code) from None
    if not is_approved(carousel):
        raise NotPublishableError(ERR_NOT_APPROVED)
    files = carousel_files(carousel.status, carousel.needs_republish_since)
    if files is not CarouselFiles.READY:
        raise NotPublishableError(ERR_FILES_NOT_READY)
    caption = (carousel.caption or "").strip()
    if not caption:
        raise NotPublishableError(ERR_NO_CAPTION)
    slides = await _slides(session, str(carousel.id))
    numbers = tuple(slide.slide_number for slide in slides)
    if not MIN_INSTAGRAM_CAROUSEL_ITEMS <= len(numbers) <= MAX_INSTAGRAM_CAROUSEL_ITEMS:
        raise NotPublishableError(ERR_SLIDE_COUNT)
    project = carousel.to_entity()
    if not await asyncio.to_thread(_files_are_there, project, slides):
        raise NotPublishableError(ERR_FILES_NOT_READY)
    parts = json.dumps([caption, carousel.artifact_version, numbers])
    return Content(caption, numbers, hashlib.sha256(parts.encode()).hexdigest())


async def _slides(session: AsyncSession, project_id: str) -> list[CarouselSlide]:
    from rag_backend.infrastructure.database.models import CarouselSlideModel as Slide

    rows = await session.scalars(
        select(Slide)
        .where(Slide.project_id == project_id)
        .order_by(Slide.slide_number)
        .execution_options(populate_existing=True)
    )
    return [row.to_entity() for row in rows.all()]


def _files_are_there(project: CarouselProject, slides: list[CarouselSlide]) -> bool:
    """Whether every slide Instagram will fetch is whole and where it is looked for."""
    request = CarouselArtifactHealthRequest(project=project, slides=slides)
    return evaluate_carousel_artifacts(request).ok and all(
        slide_picture(
            project, LANGUAGE_PT, SLIDE_FILE.format(number=slide.slide_number)
        )
        for slide in slides
    )


__all__ = ["SLIDE_FILE", "Content", "company_carousel", "content_to_publish"]
