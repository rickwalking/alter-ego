"""A company's carousel whose slides show generated pictures."""

from __future__ import annotations

from pathlib import Path

from rag_backend.domain.constants.visual_templates import PictureChoice
from rag_backend.domain.models import CarouselProject
from rag_backend.modules.business_profile import company_chosen, stamp_chosen_profile
from tests.support.finished_carousel import draw_scene
from tests.support.served_companies import TEST_COMPANY
from tests.support.slide_editor import new_project

WITH_OBJECT = (1, 3, 4, 5, 6)
"""The slides of ``company_slides`` that draw an object; 2 and 7 are lists."""


def pictured_project(
    pictures: PictureChoice | None = "generated",
    *,
    company: str = TEST_COMPANY,
    **fields: object,
) -> CarouselProject:
    """A carousel of ``company``, which has to be served."""
    project = new_project(company, **fields)
    with company_chosen(company):
        stamp_chosen_profile(project, pictures)
    return project


def put_scenes(folder: Path, *numbers: int) -> None:
    """The generated pictures of the slides ``numbers``."""
    for number in numbers:
        draw_scene(folder / "images" / f"slide_{number}.jpg")


__all__ = ["WITH_OBJECT", "pictured_project", "put_scenes"]
