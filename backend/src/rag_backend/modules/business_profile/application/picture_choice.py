"""What the slides of one carousel of a company show: drawings or generated pictures."""

from __future__ import annotations

from rag_backend.domain.constants.visual_templates import (
    PICTURES_GENERATED,
    SCENE_TEMPLATES,
    TEMPLATE_ETIQUETA,
    PictureChoice,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.modules.business_profile.domain.errors import (
    DesignTakesNoPicturesError,
    PicturesNotAChoiceError,
)
from rag_backend.modules.business_profile.domain.models import BusinessProfile


def with_pictures(
    profile: BusinessProfile, project: CarouselProject, choice: PictureChoice | None
) -> BusinessProfile:
    """``profile`` as ``project`` is to keep it; the same one without a choice.

    Raises ``PicturesNotAChoiceError`` in a studio whose template always shows
    pictures, and ``DesignTakesNoPicturesError`` for generated ones on a design that
    draws every slide itself.
    """
    if choice is None:
        return profile
    if profile.visual.template != TEMPLATE_ETIQUETA:
        raise PicturesNotAChoiceError
    generated = choice == PICTURES_GENERATED
    if generated and project.visual_template in SCENE_TEMPLATES:
        raise DesignTakesNoPicturesError
    pictures = PICTURES_GENERATED if generated else None
    visual = profile.visual.model_copy(update={"pictures": pictures})
    return profile.model_copy(update={"visual": visual})


__all__ = ["with_pictures"]
