"""Which slides get generated artwork (ADR-0021 D8).

Fixed contracts (v1-v3) keep the slide-type rule of the images node. A role
contract decides per slide: ``image_required`` in the project's sized
contract (``pov_hook_v1``: only the point slides; the newer ones: all but the CTA).
"""

from __future__ import annotations

from collections.abc import Collection, Iterable

from rag_backend.application.services.carousel.presentation_policy_types import (
    PresentationPolicyError,
)
from rag_backend.application.services.carousel.project_policy import project_policy
from rag_backend.application.services.carousel.types import SlideData
from rag_backend.domain.constants.presentation_policy import LOOK_FULL_PICTURE
from rag_backend.domain.constants.visual_templates import (
    SCENE_TEMPLATES,
    TEMPLATE_ETIQUETA,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.slide_look import look_of
from rag_backend.modules.business_profile import carousel_profile

COVER_SLIDE = 1


def artwork_slide_numbers(project: CarouselProject) -> frozenset[int] | None:
    """The slide numbers that get artwork, or None for the legacy rule.

    A design family that draws every slide itself takes none. A company's slides have
    drawings, unless generated pictures were chosen for the carousel.
    """
    if project.visual_template in SCENE_TEMPLATES:
        return frozenset()
    visual = carousel_profile(project).visual
    if visual.template == TEMPLATE_ETIQUETA and visual.pictures is None:
        return frozenset()
    try:
        policy = project_policy(project)
    except PresentationPolicyError:
        return None
    if not policy.has_roles:
        return None
    return frozenset(policy.artwork_slides)


def list_slides(slides: Iterable[SlideData]) -> frozenset[int]:
    """The numbers of the slides that show points."""
    found = (
        each.slide_number for each in slides if each.summary_points or each.features
    )
    return frozenset(found)


def _prints_pictures(project: CarouselProject) -> bool:
    """Whether a picture lies where the company's own template would draw an object."""
    if project.visual_template is not None:
        return False
    return carousel_profile(project).visual.template == TEMPLATE_ETIQUETA


def pictured_slides(
    project: CarouselProject, lists: Collection[int]
) -> frozenset[int] | None:
    """``artwork_slide_numbers`` without the slides that have no place for a picture.

    ``lists`` are the slides that show points. A company's own template prints a picture
    where it would draw an object, and it draws none beside a list.
    """
    numbers = artwork_slide_numbers(project)
    if numbers is None or not _prints_pictures(project):
        return numbers
    return numbers - frozenset(lists)


def without_cover_photo(
    project: CarouselProject, slides: Iterable[SlideData]
) -> list[SlideData]:
    """``slides`` without a cover that shows the photo a company chose for it.

    No picture is made for it. Other carousels keep all of their slides.
    """
    if carousel_profile(project).visual.cover is None:
        return list(slides)
    return [
        each
        for each in slides
        if each.slide_number != COVER_SLIDE
        or (look := look_of(each.look)) is None
        or look.picture_file is None
    ]


def would_show_picture(project: CarouselProject, slide: SlideData) -> bool:
    """Whether a picture made for ``slide`` has a place on it."""
    if not _prints_pictures(project):
        return True
    numbers = pictured_slides(project, list_slides([slide]))
    return numbers is None or slide.slide_number in numbers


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


__all__ = [
    "COVER_SLIDE",
    "artwork_slide_numbers",
    "list_slides",
    "pictured_slides",
    "takes_full_pictures",
    "without_cover_photo",
    "would_show_picture",
]
