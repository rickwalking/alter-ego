"""What the slides of one carousel of a company show: its pictures and its cover."""

from __future__ import annotations

from rag_backend.domain.constants.visual_templates import (
    PICTURES_GENERATED,
    SCENE_TEMPLATES,
    TEMPLATE_ETIQUETA,
    PictureChoice,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.modules.business_profile.domain.errors import (
    CoverNotAChoiceError,
    DesignTakesNoPicturesError,
    PicturesNotAChoiceError,
)
from rag_backend.modules.business_profile.domain.models import (
    BusinessProfile,
    CoverPhoto,
)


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


def refuse_without_cover_choice(profile: BusinessProfile) -> None:
    """Raise ``CoverNotAChoiceError`` in a studio that makes its covers another way."""
    if profile.visual.template != TEMPLATE_ETIQUETA:
        raise CoverNotAChoiceError


def with_cover(profile: BusinessProfile, cover: CoverPhoto | None) -> BusinessProfile:
    """``profile`` with the photo slide 1 starts with; the same one without it."""
    if cover is None:
        return profile
    refuse_without_cover_choice(profile)
    visual = profile.visual.model_copy(update={"cover": cover})
    return profile.model_copy(update={"visual": visual})


__all__ = ["refuse_without_cover_choice", "with_cover", "with_pictures"]
