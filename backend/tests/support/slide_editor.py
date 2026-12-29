"""Stored carousels to edit, and a workflow that stands still while they are."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from uuid import UUID

import pytest
from PIL import Image

from rag_backend.api.routes.carousels import (
    editorial_workflow,
    editorial_workflow_routes_support,
    slide_editor_support,
)
from rag_backend.application.services.carousel.carousel_repair_projection import (
    localized_from_slides,
)
from rag_backend.application.services.carousel.editorial_distribution_slide import (
    SlideDataFromDraftInput,
    _slide_data_from_draft,
)
from rag_backend.application.services.carousel.project_policy import (
    create_time_policy_version,
)
from rag_backend.application.services.carousel.types import SlideData, pack_extras
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_FINAL_REVIEW,
    PHASE_IMAGES,
    PHASE_STATUS_APPROVED,
    PHASE_STATUS_AWAITING_HUMAN,
)
from rag_backend.domain.models import CarouselProject, CarouselStatus
from rag_backend.domain.models.carousel import CarouselSlide
from rag_backend.infrastructure.database.carousel_repository import (
    PostgresCarouselRepository,
)
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.business_profile import company_chosen, stamp_chosen_profile
from tests.support.company_deck import company_slides
from tests.unit.application.content_quality_fixtures_ae0366 import clean_drafts

MODE = "educational"
NEWS_POLICY = "hero_lower_third_v3"
Record = dict[str, object]


def personal_slides() -> list[SlideData]:
    """The slides of a personal news carousel that passes every check."""
    return [
        _slide_data_from_draft(
            SlideDataFromDraftInput(
                draft=draft,
                slide_number=number,
                slide_type=str(draft["slide_type"]),
                translations_en={},
            )
        )
        for number, draft in enumerate(clean_drafts(), start=1)
    ]


def new_project(company: str | None, **fields: object) -> CarouselProject:
    """A carousel made while working as ``company``."""
    slides = company_slides() if company else personal_slides()
    project = CarouselProject(
        topic="Quem recebe",
        audience="Adultos",
        niche="n",
        title="Quem recebe",
        slide_count=len(slides),
        **fields,
    )
    if company:
        project.content_mode = MODE
        project.presentation_policy_version = create_time_policy_version(MODE)
    else:
        project.presentation_policy_version = NEWS_POLICY
    with company_chosen(company):
        stamp_chosen_profile(project)
    return project


def slide_rows(project: CarouselProject) -> list[CarouselSlide]:
    """The stored slides of ``project``."""
    slides = company_slides() if project.content_mode == MODE else personal_slides()
    return [
        CarouselSlide(
            project_id=project.id,
            slide_number=slide.slide_number,
            slide_type=slide.slide_type,
            heading=slide.heading,
            body=slide.body,
            extras=pack_extras(slide),
        )
        for slide in slides
    ]


def draw_pictures(folder: Path, count: int = 10) -> None:
    """Put the picture of every slide where the carousel keeps them."""
    images = folder / "images"
    images.mkdir(parents=True, exist_ok=True)
    for number in range(1, count + 1):
        Image.new("RGB", (64, 64)).save(images / f"slide_{number}.jpg", "JPEG")


async def stored_deck(
    company: str | None,
    folder: Path,
    *,
    finished: bool,
    phase: str = PHASE_IMAGES,
    persona_id: str | None = None,
) -> str:
    """Store a carousel with its slides; its files are under ``folder`` once made."""
    project = new_project(company, output_dir=str(folder), persona_id=persona_id)
    project.status = (
        CarouselStatus.COMPLETED if finished else CarouselStatus.GENERATING_IMAGES
    )
    async with get_session_maker()() as session:
        repository = PostgresCarouselRepository(session)
        await repository.create_project(project)
        if finished:
            for row in slide_rows(project):
                await repository.create_slide(row)
        await session.commit()
        stored = await session.get(CarouselProjectModel, str(project.id))
        assert stored is not None
        stored.current_phase = PHASE_FINAL_REVIEW if finished else phase
        stored.phase_status = (
            PHASE_STATUS_APPROVED if finished else PHASE_STATUS_AWAITING_HUMAN
        )
        await session.commit()
    return str(project.id)


def review_state(company: str | None, phase: str = PHASE_IMAGES) -> Record:
    """The workflow of a carousel waiting for a person."""
    return {
        "current_phase": phase,
        "phase_status": PHASE_STATUS_AWAITING_HUMAN,
        "localized_slides": localized_from_slides(slide_rows(new_project(company))),
    }


class StillWorkflow:
    """The workflow service, with the state it is told and nothing running."""

    events = None

    def __init__(self) -> None:
        self.states: dict[str, Record] = {}
        self.patched: dict[str, Mapping[str, object]] = {}

    async def get_workflow_state(
        self, project_id: str, db: object | None = None
    ) -> Record | None:
        del db
        state = self.states.get(project_id)
        return dict(state) if state is not None else None

    async def read_checkpoint_phase(self, project_id: str) -> str:
        return str(self.states[project_id]["current_phase"])

    async def mark_resume_in_progress(
        self, project_id: str, db: object | None = None
    ) -> str:
        del db
        return str(self.states[project_id]["current_phase"])

    async def patch_parked_checkpoint(
        self, project_id: str, values: Mapping[str, object]
    ) -> bool:
        self.patched[project_id] = values
        return True


def still_workflow(monkeypatch: pytest.MonkeyPatch) -> StillWorkflow:
    """Give every route of the editor the same standing workflow."""
    workflow = StillWorkflow()
    for module in (
        editorial_workflow,
        editorial_workflow_routes_support,
        slide_editor_support,
    ):
        monkeypatch.setattr(
            module, "build_editorial_workflow_service", lambda _request: workflow
        )
    return workflow


async def stored_rows(project_id: str) -> list[CarouselSlide]:
    """The carousel's own slides now."""
    async with get_session_maker()() as session:
        return await PostgresCarouselRepository(session).get_slides_by_project(
            UUID(project_id)
        )


__all__ = [
    "StillWorkflow",
    "company_slides",
    "draw_pictures",
    "new_project",
    "personal_slides",
    "review_state",
    "slide_rows",
    "still_workflow",
    "stored_deck",
    "stored_rows",
]
