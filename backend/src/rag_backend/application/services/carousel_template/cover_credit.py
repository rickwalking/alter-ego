"""Who took the photo a run found for slide 1 (ADR-0043)."""

from __future__ import annotations

from collections.abc import Mapping

from rag_backend.application.services.carousel_template.moved_parts import drawn_look
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.slide_look import PhotoCredit

_FIRST_SLIDE = 1


def cover_photo_credit(
    project: CarouselProject, slide: Mapping[str, object]
) -> PhotoCredit | None:
    """The credit slide 1 must show; None once a person put something else there."""
    cover = project.slide_cover
    if cover is None or str(slide.get("number", "")) != str(_FIRST_SLIDE):
        return None
    look = drawn_look(slide)
    if look is not None and (look.hides_picture or look.picture_file is not None):
        return None
    return cover.photo


__all__ = ["cover_photo_credit"]
