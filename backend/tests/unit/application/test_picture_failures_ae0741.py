"""A broken picture step says so, and a carousel only uses its own pictures.

Gherkin: tests/features/picture_failures_ae0741.feature
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4

import pytest
from PIL import Image

from rag_backend.application.services.carousel.editorial_workflow_service import (
    EditorialWorkflowConfig,
    EditorialWorkflowService,
)
from rag_backend.application.services.carousel.image_generation_records import (
    GENERATION_STATUS_SUCCEEDED,
)
from rag_backend.application.services.carousel.nodes.images import (
    ImageGenerationConfig,
    run_images,
)
from rag_backend.application.services.carousel.types import SlideData
from rag_backend.application.services.image_provider_registry import (
    ImageProviderRegistry,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_CONTENT,
    PHASE_IMAGES,
    PHASE_STATUS_APPROVED,
    PHASE_STATUS_AWAITING_HUMAN,
    PHASE_STATUS_FAILED,
    PHASE_STATUS_IN_PROGRESS,
)
from rag_backend.domain.models import (
    CarouselImageGeneration,
    CarouselProject,
    CarouselSlide,
)

PROJECT_ID = "carousel-1"


async def _told(phase: str, stored: str, row: str) -> str:
    """The status a page gets, from the stored state and the carousel's row."""
    service = EditorialWorkflowService(
        EditorialWorkflowConfig(llm=MagicMock(), notification_service=MagicMock())
    )
    service._orchestrator = MagicMock()
    service._orchestrator.get_state = AsyncMock(
        return_value={"current_phase": phase, "phase_status": stored}
    )
    db = AsyncMock()
    db.get = AsyncMock(return_value=MagicMock(phase_status=row))
    state = await service.get_workflow_state(PROJECT_ID, db)
    assert state is not None
    return str(state["phase_status"])


@pytest.mark.unit
class TestLastRun:
    async def test_a_broken_step_is_told_as_failed(self) -> None:
        # Scenario: A picture step that broke is told as failed
        told = await _told(PHASE_IMAGES, PHASE_STATUS_APPROVED, PHASE_STATUS_FAILED)
        assert told == PHASE_STATUS_FAILED

    async def test_a_review_stays_open_after_a_failure(self) -> None:
        # Scenario: A review stays open after a failure
        told = await _told(
            PHASE_CONTENT, PHASE_STATUS_AWAITING_HUMAN, PHASE_STATUS_FAILED
        )
        assert told == PHASE_STATUS_AWAITING_HUMAN

    @pytest.mark.parametrize(
        ("stored", "row", "expected"),
        [
            (PHASE_STATUS_APPROVED, PHASE_STATUS_APPROVED, PHASE_STATUS_APPROVED),
            (PHASE_STATUS_APPROVED, PHASE_STATUS_IN_PROGRESS, PHASE_STATUS_APPROVED),
            (
                PHASE_STATUS_AWAITING_HUMAN,
                PHASE_STATUS_IN_PROGRESS,
                PHASE_STATUS_IN_PROGRESS,
            ),
        ],
    )
    async def test_other_states_are_told_as_before(
        self, stored: str, row: str, expected: str
    ) -> None:
        assert await _told(PHASE_IMAGES, stored, row) == expected


def _slide_data(number: int) -> SlideData:
    return SlideData(
        slide_number=number,
        slide_type="content",
        heading=f"H{number}",
        body=f"B{number}",
        image_prompt=f"Scene {number}",
    )


def _picture(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (4, 4)).save(path, "JPEG")
    return path


class _Studio:
    """The rows and the maker of pictures shared by every carousel."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.records: dict[str, CarouselImageGeneration] = {}
        self.slides: dict[UUID, list[CarouselSlide]] = {}
        self.made: list[Path] = []
        self.refused: set[str] = set()

    def carousel(self, *numbers: int) -> CarouselProject:
        project = CarouselProject(topic="T", audience="A", niche="N")
        project.output_dir = str(self.root / str(project.id))
        self.slides[project.id] = [
            CarouselSlide(
                project_id=project.id,
                slide_number=number,
                slide_type="content",
                heading=f"H{number}",
                body=f"B{number}",
                image_prompt=f"Scene {number}",
            )
            for number in numbers
        ]
        return project

    async def make_pictures(self, project: CarouselProject) -> None:
        slides = self.slides[project.id]
        maker = AsyncMock()
        maker.generate_image = AsyncMock(side_effect=self._make)
        await run_images(
            ImageGenerationConfig(
                project=project,
                slides=[_slide_data(slide.slide_number) for slide in slides],
                output_dir=Path(str(project.output_dir)),
                repo=self._rows(project),
                image_registry=ImageProviderRegistry(
                    gemini_service=maker, openai_service=maker
                ),
                max_attempts=1,
            )
        )

    async def _make(
        self, prompt: str, output_path: str, size: str | None = None
    ) -> str:
        if Path(output_path).name in self.refused:
            raise RuntimeError("refused")
        self.made.append(_picture(Path(output_path)))
        return output_path

    def _rows(self, project: CarouselProject) -> AsyncMock:
        async def keep(record: CarouselImageGeneration) -> CarouselImageGeneration:
            self.records[record.generation_key] = record
            return record

        rows = AsyncMock()
        rows.update_project = AsyncMock(side_effect=lambda row: row)
        rows.update_slide = AsyncMock(side_effect=lambda row: row)
        rows.get_slides_by_project = AsyncMock(return_value=self.slides[project.id])
        rows.get_image_generation_by_key = AsyncMock(side_effect=self.records.get)
        rows.upsert_image_generation = AsyncMock(side_effect=keep)
        return rows


@pytest.fixture
def studio(tmp_path: Path) -> _Studio:
    return _Studio(tmp_path)


def _own(project: CarouselProject, number: int) -> Path:
    return Path(str(project.output_dir)) / "images" / f"slide_{number}.jpg"


@pytest.mark.unit
class TestOwnPictures:
    async def test_the_picture_of_another_carousel_is_not_used(
        self, studio: _Studio
    ) -> None:
        # Scenario: The picture of another carousel is not used
        first, second = studio.carousel(1), studio.carousel(1)
        await studio.make_pictures(first)
        assert [r.status for r in studio.records.values()] == [
            GENERATION_STATUS_SUCCEEDED
        ]
        await studio.make_pictures(second)
        assert studio.made == [_own(first, 1), _own(second, 1)]
        assert len(studio.records) == 1
        assert studio.slides[second.id][0].image_path == str(_own(second, 1))
        assert studio.slides[first.id][0].image_path == str(_own(first, 1))

    async def test_a_slide_that_points_elsewhere_gets_its_own(
        self, studio: _Studio
    ) -> None:
        # Scenario: A slide that points to the picture of another carousel gets its own
        project = studio.carousel(1)
        elsewhere = _picture(studio.root / str(uuid4()) / "images" / "slide_1.jpg")
        studio.slides[project.id][0].image_path = str(elsewhere)
        await studio.make_pictures(project)
        assert studio.made == [_own(project, 1)]
        assert studio.slides[project.id][0].image_path == str(_own(project, 1))

    async def test_a_new_try_keeps_the_pictures_of_the_carousel(
        self, studio: _Studio
    ) -> None:
        # Scenario: A new try keeps the pictures of the carousel
        project = studio.carousel(1, 2)
        studio.refused = {"slide_2.jpg"}
        with pytest.raises(RuntimeError):
            await studio.make_pictures(project)
        studio.refused = set()
        studio.made.clear()
        await studio.make_pictures(project)
        assert studio.made == [_own(project, 2)]

    async def test_the_picture_of_the_slide_is_kept_without_a_record(
        self, studio: _Studio
    ) -> None:
        # Scenario: A new try keeps the pictures of the carousel
        project = studio.carousel(1)
        await studio.make_pictures(project)
        studio.records.clear()
        studio.made.clear()
        await studio.make_pictures(project)
        assert studio.made == []
