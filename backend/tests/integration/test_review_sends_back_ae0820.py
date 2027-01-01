"""A carousel its final review sent back, from the wish to the next review.

The workflow graph, the queue and the routes are the real ones; only the writer and the
maker of the files are stand-ins.

Gherkin: tests/features/review_sends_back_ae0820.feature
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import cast
from uuid import UUID

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from rag_backend.api.app import create_app
from rag_backend.api.routes.carousels import (
    editorial_workflow,
    editorial_workflow_routes_support,
    slide_editor_support,
)
from rag_backend.application.services.carousel.carousel_slide_edit_service import (
    CarouselSlideEditDeps,
    CarouselSlideEditService,
    SlideEditCommand,
)
from rag_backend.application.services.carousel.localized_rows_sync import (
    sync_rows_to_localized,
)
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_CONTENT,
    PHASE_FINAL_REVIEW,
    PHASE_IMAGES,
)
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.carousel_repository import (
    PostgresCarouselRepository,
)
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.modules.dashboard_autopilot import start_pictures_by_itself
from rag_backend.modules.editorial.public import CheckpointEngineReopener
from rag_backend.modules.slide_editor.public import EditorStage, has_open_edits
from tests.integration.dashboard_autopilot_support import (
    ME,
    AutopilotWorld,
    autopilot_world,
)
from tests.support.company_users import admin_headers
from tests.support.new_company import NEW_COMPANY, add_new_company
from tests.support.served_companies import TEST_COMPANY
from tests.support.slide_editor import (
    draw_pictures,
    new_project,
    review_state,
    slide_rows,
    stored_rows,
)
from tests.support.slide_editor_pages import HEADING, STUDIOS, Json, Page, titled
from tests.support.text_review import text_review

pytestmark = pytest.mark.integration

WAITS = "awaiting_human"
REWRITTEN = "Um título que a revisão pediu"
APPROVED_BY_OTHERS = frozenset({EditorStage.PICTURES, EditorStage.FINISHED})


def _heading(record: Json) -> object:
    return cast(Json, record["presentation_pt"])["heading"]


@dataclass
class SentBack:
    """One carousel in the real workflow, with the editor open on it."""

    world: AutopilotWorld
    client: AsyncClient
    folder: Path
    texts: list[Json]
    page: Page

    @property
    def project_id(self) -> str:
        return self.page.project_id

    async def place(self) -> tuple[str, str]:
        row = await self.world.row(self.project_id)
        return row.current_phase, row.phase_status

    async def works(self) -> None:
        """Go on by itself until a person has to decide."""
        while await self.world.look():
            assert await self.world.work() == 1

    async def finishes(self) -> None:
        """Approve every slide, finish, and let the worker run."""
        await self.page.approve_all()
        answer = await self.page.finish()
        assert (answer.status_code, answer.json()) == (
            200,
            {"outcome": "review_continues"},
        ), answer.text
        assert await self.world.work() == 1

    async def asks(self, phase: str) -> None:
        """What "Ask for changes" sends at the final review."""
        row = await self.world.row(self.project_id)
        answer = await self.client.post(
            f"/api/carousels/{self.project_id}/workflow/resume",
            json={
                "action": "revise",
                "feedback": "Outra coisa no slide 3",
                "expected_version": row.lock_version,
                "structured_feedback": {"target_phase": phase},
            },
            headers=self.page.headers,
        )
        assert answer.status_code == 202, answer.text
        assert await self.world.work() == 1

    async def asks_for_other_texts(self) -> None:
        """The writer changes the title of slide 3."""
        self.texts = deepcopy(self.texts)
        cast(Json, self.texts[2]["presentation_pt"])["heading"] = REWRITTEN
        await self.asks(PHASE_CONTENT)
        assert await self.place() == (PHASE_CONTENT, WAITS)

    async def is_sent_back(self) -> None:
        """From the first pictures to the pictures of the texts that were asked for."""
        await self.finishes()
        assert await self.place() == (PHASE_FINAL_REVIEW, WAITS)
        assert (await self.page.load())["stage"] == "finished"
        await self.asks_for_other_texts()
        await self.works()
        assert await self.place() == (PHASE_IMAGES, WAITS)
        await self.page.load()

    async def headings(self) -> list[str]:
        """The titles the files are made from."""
        return [row.heading for row in await stored_rows(self.project_id)]

    async def holds_others(self) -> bool:
        """What an approval from outside the editor asks before it goes on."""
        async with get_session_maker()() as session:
            place = (self.project_id, APPROVED_BY_OTHERS)
            return await has_open_edits(session, self.world.service, place)


async def _with_pictures(world: AutopilotWorld, sent: SentBack, company: str) -> None:
    project_id = await world.carousel(company)
    sent.page.url = f"/api/carousels/{project_id}/editor"
    await world.change(project_id, output_dir=str(sent.folder))
    async with get_session_maker()() as session:
        for row in slide_rows(new_project(company)):
            row.project_id = UUID(project_id)
            await PostgresCarouselRepository(session).create_slide(row)
        await session.commit()
    await world.turn(project_id)
    while (await world.row(project_id)).current_phase != PHASE_CONTENT:
        assert (await world.look(), await world.work()) == (1, 1)
    await world.turn(project_id, is_on=False)
    async with get_session_maker()() as session:
        await start_pictures_by_itself(session, project_id, ME)
        await session.commit()
    await sent.works()
    assert await sent.place() == (PHASE_IMAGES, WAITS)
    await sent.page.load()


@pytest_asyncio.fixture(loop_scope="function")
async def world(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> AsyncIterator[AutopilotWorld]:
    """The personal studio, a company it serves and one made up for the test."""
    add_new_company(monkeypatch, tmp_path)
    monkeypatch.setenv("BUSINESS_PROFILE_TENANTS", f"{TEST_COMPANY},{NEW_COMPANY}")
    get_settings.cache_clear()
    async with autopilot_world(tmp_path, monkeypatch) as made:
        for module in (
            editorial_workflow,
            editorial_workflow_routes_support,
            slide_editor_support,
        ):
            monkeypatch.setattr(
                module, "build_editorial_workflow_service", lambda _request: made.service
            )
        yield made
    monkeypatch.undo()
    get_settings.cache_clear()


@pytest_asyncio.fixture(loop_scope="function")
async def sent(
    world: AutopilotWorld,
    request: pytest.FixtureRequest,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[SentBack]:
    """A carousel at its first pictures, whose writer writes what was asked for."""
    company = getattr(request, "param", TEST_COMPANY)
    folder = tmp_path / "files"
    draw_pictures(folder)
    write = world.writer.write
    async with AsyncClient(
        transport=ASGITransport(app=create_app()), base_url="http://test"
    ) as client:
        page = Page(client, "", await admin_headers(), {})
        texts = cast(list[Json], review_state(company)["localized_slides"])
        carousel = SentBack(world, client, folder, texts, page)

        async def _writes(state: CarouselWorkflowState) -> dict[str, object]:
            """Like the real writer: new texts reach the state and the rows."""
            made = await write(state)
            if state.get("current_phase") != PHASE_CONTENT:
                return made
            made["localized_slides"] = carousel.texts
            async with get_session_maker()() as session:
                await sync_rows_to_localized(session, str(state["project_id"]), made)
                await session.commit()
            return made

        monkeypatch.setattr(world.writer, "write", _writes)
        await _with_pictures(world, carousel, company)
        yield carousel


# Scenario: The new texts are approved and the carousel is reviewed again
@pytest.mark.parametrize("sent", STUDIOS, indirect=True)
async def test_new_texts_come_back_to_the_review(sent: SentBack) -> None:
    await sent.is_sent_back()

    seen = sent.page.seen
    assert (seen["stage"], seen["files"]) == ("pictures", None)
    assert cast(Json, seen["pictures"])["state"] == "ready"
    slides = cast(list[Json], seen["slides"])
    texts = cast(dict[str, Json], slides[2]["texts"])
    assert texts["pt"]["heading"] == REWRITTEN
    assert not any(slide["approved"] for slide in slides)

    refused = await sent.page.finish()
    assert refused.status_code == 422
    assert refused.json()["detail"]["code"] == "slides_not_approved"

    await sent.finishes()

    assert await sent.place() == (PHASE_FINAL_REVIEW, WAITS)
    assert sent.world.writer.wrote.count("files") == 2
    assert (await sent.headings())[2] == REWRITTEN
    assert (await sent.page.load())["stage"] == "finished"


# Scenario: A change made after the send-back is in the new files
async def test_a_later_change_is_in_the_new_files(sent: SentBack) -> None:
    await sent.is_sent_back()
    assert (await sent.page.put(titled(4))).status_code == 200
    await sent.finishes()
    assert await sent.place() == (PHASE_FINAL_REVIEW, WAITS)
    assert (await sent.headings())[2:4] == [REWRITTEN, HEADING]
    state = await sent.world.service.get_workflow_state(sent.project_id)
    assert state is not None
    kept = cast(list[Json], state["localized_slides"])
    assert [_heading(each) for each in kept] == await sent.headings()


# Scenario: New texts wait in the editor before their pictures
async def test_new_texts_are_not_finished(sent: SentBack) -> None:
    await sent.finishes()
    await sent.asks_for_other_texts()
    seen = await sent.page.load()
    assert (seen["stage"], seen["files"]) == ("review", None)
    texts = cast(dict[str, Json], sent.page.slide(3)["texts"])
    assert texts["pt"]["heading"] == REWRITTEN


# Scenario: A carousel that was already stuck goes on
async def test_a_stuck_carousel_goes_on(sent: SentBack) -> None:
    await sent.is_sent_back()
    row = await sent.world.row(sent.project_id)
    changed = deepcopy(sent.texts[3])
    cast(Json, changed["presentation_pt"])["heading"] = HEADING
    async with get_session_maker()() as session:
        reopener = CheckpointEngineReopener(sent.world.checkpoints)
        service = CarouselSlideEditService(
            CarouselSlideEditDeps(
                db=session,
                workflow_service=sent.world.service,
                repo=PostgresCarouselRepository(session),
                text_review=text_review(session, reopener),
            )
        )
        await service.edit(
            SlideEditCommand(
                project_id=sent.project_id,
                phase_status=str(row.phase_status),
                lock_version=row.lock_version,
                policy_version=row.presentation_policy_version,
                actor_user_id=ME,
                edited_slides=[changed],
            )
        )
    assert await sent.place() == (PHASE_IMAGES, WAITS)

    seen = await sent.page.load()
    assert (seen["stage"], cast(Json, seen["pictures"])["state"]) == (
        "pictures",
        "ready",
    )
    await sent.finishes()

    assert await sent.place() == (PHASE_FINAL_REVIEW, WAITS)
    assert (await sent.headings())[2:4] == [REWRITTEN, HEADING]
    state = await sent.world.service.get_workflow_state(sent.project_id)
    assert state is not None
    assert (state["current_phase"], state["phase_status"]) == (
        PHASE_FINAL_REVIEW,
        WAITS,
    )


# Scenario: New pictures are approved again
async def test_new_pictures_are_approved_again(sent: SentBack) -> None:
    await sent.finishes()
    await sent.asks(PHASE_IMAGES)
    assert await sent.place() == (PHASE_IMAGES, WAITS)
    seen = await sent.page.load()
    assert seen["stage"] == "pictures"
    assert not any(slide["approved"] for slide in cast(list[Json], seen["slides"]))
    await sent.finishes()
    assert await sent.place() == (PHASE_FINAL_REVIEW, WAITS)
    assert sent.world.writer.wrote.count("files") == 2


# Scenario: A page does not save into a review that has begun
async def test_a_save_is_refused_once_the_review_began(
    sent: SentBack, monkeypatch: pytest.MonkeyPatch
) -> None:
    await sent.is_sent_back()
    row = await sent.world.row(sent.project_id)
    version = row.lock_version + 2
    state = await sent.world.service.get_workflow_state(sent.project_id)
    hold = slide_editor_support.OpenEditor.hold

    async def _reviewed(_project_id: str) -> Json:
        return {**(state or {}), "current_phase": PHASE_FINAL_REVIEW}

    async def _late(editor: slide_editor_support.OpenEditor) -> None:
        """The other page finished between the reading and the saving of this one."""
        await sent.world.change(sent.project_id, lock_version=version)
        meanwhile.setattr(sent.world.service, "get_workflow_state", _reviewed)
        await hold(editor)

    with monkeypatch.context() as meanwhile:
        meanwhile.setattr(slide_editor_support.OpenEditor, "hold", _late)
        late = await sent.page.put(titled(4))
    assert late.status_code == 409, late.text
    assert await sent.holds_others() is False


# Scenario: Changes that wait hold an approval from outside the editor
async def test_waiting_changes_hold_an_approval_from_outside(sent: SentBack) -> None:
    await sent.finishes()
    await sent.page.load()
    assert await sent.holds_others() is False
    assert (await sent.page.put(titled(5))).status_code == 200
    assert await sent.holds_others() is True

    await sent.asks_for_other_texts()
    await sent.works()
    assert await sent.holds_others() is False

    await sent.page.load()
    assert (await sent.page.put(titled(4))).status_code == 200
    assert await sent.holds_others() is True
    await sent.finishes()
    assert await sent.holds_others() is False
