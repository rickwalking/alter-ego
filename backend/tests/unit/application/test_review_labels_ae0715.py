"""The review lists the handwritten labels that the template draws.

Gherkin: tests/features/review_labels_ae0715.feature
"""

from __future__ import annotations

import html
import re
from collections.abc import Sequence
from dataclasses import replace

import pytest

from rag_backend.api.routes.carousels.editorial_workflow_routes_layouts import (
    apply_checklist_slides,
)
from rag_backend.api.schemas.carousel_workflow import (
    DrawnSlide,
    EditorialWorkflowStateResponse,
    LocalizedSlideReview,
)
from rag_backend.application.services.carousel.types import SlideData
from rag_backend.domain.constants.carousel_cta import CTA_GOAL_SEND
from rag_backend.domain.models import CarouselProject
from tests.support.etiqueta_deck import (
    etiqueta_project,
    page_for,
    reference_slides,
    visual,
)
from tests.support.insurance_deployment import serve_insurance

_TAG = re.compile(r"<[^>]+>")


@pytest.fixture
def insurance(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_insurance(monkeypatch)


def _response(slides: Sequence[SlideData]) -> EditorialWorkflowStateResponse:
    copies = [
        {"heading": each.heading, "body": each.body, "summary_points": points}
        for each in slides
        for points in [each.summary_points]
    ]
    return EditorialWorkflowStateResponse(
        project_id="p",
        current_phase="content",
        phase_status="awaiting_human",
        slide_drafts=[
            {"slide_index": each.slide_number, "visual": each.visual} for each in slides
        ],
        localized_slides=[
            LocalizedSlideReview(
                slide_index=each.slide_number,
                slide_type=each.slide_type,
                presentation_pt=copy,
                presentation_en=copy,
            )
            for each, copy in zip(slides, copies, strict=True)
        ],
    )


def _reviewed(
    project: CarouselProject, slides: Sequence[SlideData]
) -> dict[int, DrawnSlide]:
    shown = apply_checklist_slides(_response(slides), project).drawn_slides
    return {each.slide_index: each for each in shown}


def _section_text(page: str, number: int) -> str:
    section = page.split(f'data-etiqueta-slide="{number}"')[1].split("</section>")[0]
    return html.unescape(_TAG.sub(" ", section))


# Scenario: The review has the labels the drawings show
@pytest.mark.usefixtures("insurance")
def test_the_review_has_the_drawn_labels() -> None:
    project, slides = etiqueta_project(), reference_slides()
    reviewed = _reviewed(project, slides)
    assert reviewed[1].labels_pt == ["Bia", "Rodrigo"]
    assert reviewed[2].labels_pt == ["tem nome", "não tem", "mudou"]
    assert reviewed[2].labels_en == ["named", "blank", "moved"]
    assert reviewed[8].labels_en == ["who shares", "my home"]
    page = page_for(project, slides, "pt")
    for number, slide in reviewed.items():
        for label in slide.labels_pt:
            assert label in _section_text(page, number)


# Scenario: Labels that the drawing leaves out are not in the review
@pytest.mark.usefixtures("insurance")
def test_labels_without_a_place_are_left_out() -> None:
    project, slides = etiqueta_project(), reference_slides()
    three = (("um", "one"), ("dois", "two"), ("três", "three"))
    slides[1] = replace(slides[1], visual=visual("mugs", *three))
    slides[5] = replace(slides[5], visual=visual("envelope", *three))
    slides[4] = replace(slides[4], visual=visual("not_in_library", *three))
    slides[6] = replace(slides[6], visual=visual("tags", *three))
    reviewed = _reviewed(project, slides)
    page = page_for(project, slides, "pt")
    assert reviewed[6].labels_pt == ["um"]
    assert "dois" not in _section_text(page, 6)
    assert {2, 5, 7}.isdisjoint(reviewed)
    for number in (2, 5, 7):
        assert "dois" not in _section_text(page, number)


# Scenario: The last slide says who to send it to
@pytest.mark.usefixtures("insurance")
def test_the_last_slide_names_who_to_send_it_to() -> None:
    project = replace(etiqueta_project(), cta_goal=CTA_GOAL_SEND)
    slides = reference_slides()
    slides[7] = replace(slides[7], visual=None)
    last = _reviewed(project, slides)[8]
    assert last.labels_pt == ["quem precisa", "ver isto"]
    assert last.labels_en == ["who needs", "to see this"]
    assert "quem precisa" in _section_text(page_for(project, slides, "pt"), 8)


# Scenario: A personal review has no labels
def test_a_personal_review_has_no_labels() -> None:
    personal = CarouselProject(topic="t", audience="a", niche="n")
    shown = apply_checklist_slides(_response(reference_slides()), personal)
    assert "drawn_slides" not in shown.model_dump()
