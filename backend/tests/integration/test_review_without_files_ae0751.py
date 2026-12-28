"""A carousel at its last step with, and without, its files, over HTTP.

Gherkin: tests/features/review_without_files_ae0751.feature
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest
from httpx import Response
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel import (
    carousel_republish,
    editorial_finalize,
)
from rag_backend.application.services.carousel.editorial_finalize import (
    CarouselFinalizeResult,
    make_files_after_images,
)
from rag_backend.domain.carousel_files import CarouselFiles, carousel_files
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from tests.support.slide_editor_pages import (
    Page,
    Studio,
    companies,
    studio,
    titled,
    workflow,
)

__all__ = ["companies", "studio", "workflow"]

pytestmark = pytest.mark.integration

LONG_AGO = timedelta(minutes=11)
MadeBy = Callable[..., None]
BROKE_OFF = "slide 4: the picture is missing"


@pytest.fixture
def made(monkeypatch: pytest.MonkeyPatch) -> MadeBy:
    """Says whether the files can be made, as the real maker leaves the row."""

    def _will(*, works: bool, breaks: bool = False) -> None:
        async def _make(db: AsyncSession, project_id: str) -> CarouselFinalizeResult:
            row = await db.get(CarouselProjectModel, project_id)
            assert row is not None
            if breaks:
                raise RuntimeError(BROKE_OFF)
            if works or row.status != "completed":
                row.status = "completed" if works else "failed"
            await db.commit()
            errors = () if works else ("slides_missing",)
            return CarouselFinalizeResult(completed=works, errors=errors)

        for place in (editorial_finalize, carousel_republish):
            monkeypatch.setattr(place, "finalize_carousel_after_images_approval", _make)

    return _will


async def _at_review(studio: Studio, **values: object) -> Page:
    """A carousel that waits for its final approval."""
    page = await studio.page(None, finished=True)
    studio.still.states[page.project_id] = {
        "project_id": page.project_id,
        "current_phase": "final_review",
        "phase_status": "awaiting_human",
    }
    row = {"current_phase": "final_review", "phase_status": "awaiting_human"}
    await _set(page, **{**row, **values})
    return page


async def _set(page: Page, **values: object) -> None:
    async with get_session_maker()() as session:
        row = await session.get(CarouselProjectModel, page.project_id)
        assert row is not None
        for name, value in values.items():
            setattr(row, name, value)
        await session.commit()


async def _files(page: Page) -> object:
    url = f"/api/carousels/{page.project_id}"
    answer = await page.client.get(url, headers=page.headers)
    assert answer.status_code == 200, answer.text
    return answer.json()["files"]


async def _approve(page: Page) -> Response:
    async with get_session_maker()() as session:
        row = await session.get(CarouselProjectModel, page.project_id)
        assert row is not None
        version = row.lock_version
    return await page.client.post(
        f"/api/carousels/{page.project_id}/workflow/resume",
        json={"action": "approve", "expected_version": version},
        headers=page.headers,
    )


async def _make(page: Page) -> Response:
    url = f"/api/carousels/{page.project_id}/republish"
    return await page.client.post(url, headers=page.headers)


# Scenario: The files were not made
async def test_missing_files_are_made_from_the_review(
    studio: Studio, made: MadeBy
) -> None:
    page = await _at_review(studio, status="failed")
    assert await _files(page) == "missing"
    refused = await _approve(page)
    assert (refused.status_code, refused.json()["detail"]) == (422, "files_not_made")

    made(works=True)
    assert (await _make(page)).status_code == 200

    assert await _files(page) == "ready"
    assert (await _approve(page)).status_code == 202


# Scenario: Making the files fails again
@pytest.mark.parametrize("breaks", [False, True])
async def test_files_that_fail_again_stay_missing(
    studio: Studio, made: MadeBy, *, breaks: bool
) -> None:
    page = await _at_review(studio, status="failed")
    made(works=False, breaks=breaks)
    refused = await _make(page)
    assert refused.status_code == 422
    assert (BROKE_OFF in refused.text) is breaks
    assert await _files(page) == "missing"
    made(works=True)
    assert (await _make(page)).status_code == 200


# Scenario: The files are being made
async def test_files_under_way_are_waited_for(studio: Studio, made: MadeBy) -> None:
    made(works=True)
    page = await _at_review(
        studio, status="pending", needs_republish_since=datetime.now(UTC)
    )
    assert await _files(page) == "making"
    assert (await _approve(page)).status_code == 409
    assert (await _make(page)).status_code == 422
    assert await _files(page) == "making"


# Scenario: The files of a changed carousel fail
@pytest.mark.parametrize("works", [True, False])
async def test_a_finished_carousel_owes_files_it_could_not_make(
    studio: Studio, made: MadeBy, *, works: bool
) -> None:
    page = await _at_review(studio)
    made(works=works)
    async with get_session_maker()() as session:
        await make_files_after_images(session, page.project_id)
    assert await _files(page) == ("ready" if works else "owed")
    assert (await _approve(page)).status_code == (202 if works else 409)


# Scenario: The files of a changed carousel fail
async def test_new_files_that_break_off_keep_the_earlier_ones(
    studio: Studio, made: MadeBy
) -> None:
    page = await _at_review(studio, needs_republish_since=datetime.now(UTC))
    made(works=False, breaks=True)
    refused = await _make(page)
    assert (refused.status_code, refused.json()["detail"]) == (422, BROKE_OFF)
    assert await _files(page) == "owed"


# Scenario: The last step itself failed
@pytest.mark.parametrize(
    ("workflow_status", "after"),
    [("draft", "awaiting_human"), ("approved_for_publish", "approved")],
)
async def test_a_failed_last_step_goes_on_with_its_files(
    studio: Studio, made: MadeBy, workflow_status: str, after: str
) -> None:
    page = await _at_review(
        studio,
        status="pending",
        phase_status="failed",
        workflow_status=workflow_status,
    )
    assert await _files(page) == "missing"
    made(works=True)
    assert (await _make(page)).status_code == 200
    async with get_session_maker()() as session:
        row = await session.get(CarouselProjectModel, page.project_id)
        assert row is not None
        assert (row.phase_status, row.status) == (after, "completed")


# Scenario: A slide is the reason
async def test_the_editor_repairs_what_stops_the_files(
    studio: Studio, made: MadeBy
) -> None:
    page = await _at_review(studio, status="failed")
    made(works=True)
    await page.load()
    assert (page.seen["stage"], page.seen["files_pending"]) == ("finished", True)
    assert (await page.put(titled(3))).status_code == 200
    await page.approve_all()
    finished = await page.finish()
    assert finished.status_code == 200, finished.text
    assert await _files(page) == "ready"


# Scenario: The files were not made
async def test_the_first_files_fail(studio: Studio, made: MadeBy) -> None:
    page = await _at_review(studio, status="failed")
    made(works=False)
    async with get_session_maker()() as session:
        await make_files_after_images(session, page.project_id)
        row = await session.get(CarouselProjectModel, page.project_id)
        assert row is not None
        assert row.needs_republish_since is None
    assert await _files(page) == "missing"


# Scenario: Before the last step
@pytest.mark.parametrize(
    ("phase", "phase_status"),
    [
        ("images", "awaiting_human"),
        ("final_review", "rejected"),
    ],
)
async def test_files_do_not_matter_elsewhere(
    studio: Studio, made: MadeBy, phase: str, phase_status: str
) -> None:
    made(works=True)
    page = await _at_review(
        studio, status="failed", current_phase=phase, phase_status=phase_status
    )
    assert await _files(page) is None
    assert (await _make(page)).status_code == 422


# Scenario: Whoever made the files is gone
@pytest.mark.parametrize(
    ("status", "ago", "files"),
    [
        ("completed", None, CarouselFiles.READY),
        ("completed", LONG_AGO, CarouselFiles.OWED),
        ("pending", timedelta(minutes=1), CarouselFiles.MAKING),
        ("pending", LONG_AGO, CarouselFiles.MISSING),
        ("pending", None, CarouselFiles.MISSING),
        ("failed", timedelta(minutes=1), CarouselFiles.MISSING),
    ],
)
@pytest.mark.parametrize("zone", [UTC, None])
def test_what_the_row_says_about_the_files(
    status: str, ago: timedelta | None, files: CarouselFiles, zone: object
) -> None:
    since = None if ago is None else datetime.now(UTC) - ago
    if since is not None and zone is None:
        since = since.replace(tzinfo=None)
    assert carousel_files(status, since) is files
