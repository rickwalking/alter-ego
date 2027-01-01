"""Which slides get generated artwork (ADR-0021 D8).

Fixed contracts (v1-v3) keep the slide-type rule of the images node. A role
contract decides per slide: ``image_required`` in the project's sized
contract (``pov_hook_v1``: only the point slides; the newer ones: all but the CTA).
"""

from __future__ import annotations

from rag_backend.application.services.carousel.presentation_policy_types import (
    PresentationPolicyError,
)
from rag_backend.application.services.carousel.project_policy import project_policy
from rag_backend.domain.constants.presentation_policy import LOOK_FULL_PICTURE
from rag_backend.domain.constants.visual_templates import (
    SCENE_TEMPLATES,
    TEMPLATE_ETIQUETA,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.modules.business_profile import carousel_profile


def artwork_slide_numbers(project: CarouselProject) -> frozenset[int] | None:
    """The slide numbers that get artwork, or None for the legacy rule.

    A template or a design family that draws its own objects takes no generated artwork.
    """
    if project.visual_template in SCENE_TEMPLATES:
        return frozenset()
    if carousel_profile(project).visual.template == TEMPLATE_ETIQUETA:
        return frozenset()
    try:
        policy = project_policy(project)
    except PresentationPolicyError:
        return None
    if not policy.has_roles:
        return None
    return frozenset(policy.artwork_slides)


def takes_full_pictures(project: CarouselProject) -> bool:
    """Whether every picture fills its slide, as the project's contract asks.

    A carousel made with an older contract keeps the look it was approved with. A design
    family gives a picture a place of its own, wider than tall.
    """
    if project.visual_template is not None:
        return False
    if carousel_profile(project).visual.template == TEMPLATE_ETIQUETA:
        return False
    try:
        return project_policy(project).look == LOOK_FULL_PICTURE
    except PresentationPolicyError:
        return False


__all__ = ["artwork_slide_numbers", "takes_full_pictures"]
