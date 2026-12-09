"""Checks shared by "Publicar agora" and "Agendar" on the publish page."""

from fastapi import HTTPException

from rag_backend.domain.constants.carousel_copy_edit import (
    ERR_CAPTION_MISSING,
    ERR_CAPTION_NOT_SAVED,
)
from rag_backend.domain.constants.carousel_workflow import (
    ERR_CAROUSEL_NOT_COMPLETED,
    ERR_WORKFLOW_NOT_APPROVED_FOR_PUBLISH,
    PHASE_FINAL_REVIEW,
    PHASE_STATUS_AWAITING_HUMAN,
    WORKFLOW_STATUS_APPROVED_FOR_PUBLISH,
)
from rag_backend.domain.models import CarouselProject, CarouselStatus
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel


def at_final_review(model: CarouselProjectModel) -> bool:
    """The carousel waits for the owner's final review."""
    return (
        model.current_phase == PHASE_FINAL_REVIEW
        and model.phase_status == PHASE_STATUS_AWAITING_HUMAN
    )


def is_approved(model: CarouselProjectModel) -> bool:
    """The final review is approved for publish."""
    return model.workflow_status == WORKFLOW_STATUS_APPROVED_FOR_PUBLISH


def assert_publish_stage(project: CarouselProject, model: CarouselProjectModel) -> None:
    """403 unless approved or at final review; 409 unless the render completed."""
    if not is_approved(model) and not at_final_review(model):
        raise HTTPException(
            status_code=403, detail=ERR_WORKFLOW_NOT_APPROVED_FOR_PUBLISH
        )
    if project.status != CarouselStatus.COMPLETED:
        raise HTTPException(status_code=409, detail=ERR_CAROUSEL_NOT_COMPLETED)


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
