"""Composition edge of the one who draws a picture for a slide.

Everything the run needs of the database is read here, before a model is asked.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.dependencies.knowledge import get_container
from rag_backend.application.services.carousel.content_mode_brief import (
    load_content_mode_brief,
    prompts_of,
)
from rag_backend.application.services.carousel.reference_photo import reference_photo
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.slide_cover import CoverAssetError
from rag_backend.domain.protocols import EditingImageService
from rag_backend.modules.slide_editor.public import (
    ModelDesigner,
    SlideDesigner,
    picture_being_changed,
    picture_file,
)


@dataclass(frozen=True)
class DesignerOrder:
    """For whom a picture is drawn, and the style the slide's picture has now."""

    project: CarouselProject
    user_id: str
    shown_style: str


def get_picture_service() -> EditingImageService:
    """The image bridge with its fallback, as every slide's picture."""
    return get_container().carousel_openai_image_service()


async def slide_designer(db: AsyncSession, order: DesignerOrder) -> SlideDesigner:
    """The designer of the carousel's own studio."""
    brief = await load_content_mode_brief(db, str(order.project.id))
    return ModelDesigner(
        model=get_container().fast_llm_service().chat_model,
        images=get_picture_service(),
        project=order.project,
        user_id=order.user_id,
        shown_style=order.shown_style,
        note=prompts_of(brief).notes.design,
    )


async def changed_picture_input(db: AsyncSession, request_id: UUID) -> bytes | None:
    """The picture an open request changes, as the image bridge fetches it."""
    changing = await picture_being_changed(db, request_id)
    if changing is None:
        return None
    project_id, source = changing
    carousels = get_container().carousel_repository(session=db)
    project = await carousels.get_project_by_id(UUID(project_id))
    file = picture_file(project, source) if project is not None else None
    if file is None:
        return None
    try:
        content = await asyncio.to_thread(file.read_bytes)
        photo = await asyncio.to_thread(reference_photo, content)
    except (OSError, CoverAssetError):
        return None
    return photo.content


__all__ = [
    "DesignerOrder",
    "changed_picture_input",
    "get_picture_service",
    "slide_designer",
]
