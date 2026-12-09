"""The saved-caption check shared by "Publicar agora" and "Agendar"."""

from fastapi import HTTPException

from rag_backend.domain.constants.carousel_copy_edit import (
    ERR_CAPTION_MISSING,
    ERR_CAPTION_NOT_SAVED,
)
from rag_backend.domain.models import CarouselProject


def caption_to_publish(project: CarouselProject, sent: str | None) -> str:
    """The saved caption; 409 when it is empty or the page sent other text.

    The caption saved through ``PATCH /copy`` is the only text published, so an
    edit the page has not saved can never reach Instagram.
    """
    saved = project.caption or ""
    if sent is not None and sent != saved:
        raise HTTPException(status_code=409, detail=ERR_CAPTION_NOT_SAVED)
    if not saved.strip():
        raise HTTPException(status_code=409, detail=ERR_CAPTION_MISSING)
    return saved
