"""The autopilot and the changes a person makes in the slide editor.

Gherkin: tests/features/dashboard_autopilot_ae0708.feature
         tests/features/company_slide_designs_ae0804.feature
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

import pytest
import pytest_asyncio

from rag_backend.application.services.carousel.image_artwork import (
    artwork_slide_numbers,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_CONTENT,
    PHASE_DESIGN,
    PHASE_RESEARCH,
)
from rag_backend.domain.constants.visual_templates import FAMILY_TEMPLATES
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.carousel_repository import (
    PostgresCarouselRepository,
)
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.dashboard_autopilot.constants import (
    AutopilotState,
    StopReason,
)
from rag_backend.modules.dashboard_autopilot.infrastructure.open_edits import (
    has_unapplied_edit,
)
from rag_backend.modules.slide_editor.public import (
    CarouselSource,
    SlideDrafts,
    SlideWork,
    open_deck,
    slide_drafts,
)
from tests.integration.dashboard_autopilot_support import (
    ME,
    AutopilotWorld,
    autopilot_world,
)
from tests.support.served_companies import TEST_COMPANY
from tests.support.slide_editor import StillWorkflow, review_state, stored_deck

pytestmark = pytest.mark.integration


@pytest_asyncio.fixture(loop_scope="function")
async def world(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> AsyncIterator[AutopilotWorld]:
    """A studio with a company it serves."""
    monkeypatch.setenv("BUSINESS_PROFILE_TENANTS", TEST_COMPANY)
    get_settings.cache_clear()
    async with autopilot_world(tmp_path, monkeypatch) as made:
        yield made
    monkeypatch.undo()
    get_settings.cache_clear()


def _reworded(slides: tuple[SlideWork, ...]) -> list[SlideWork]:
    first = slides[0]
    texts = {
        language: {path: f"{text} mais" for path, text in fields.items()}
        for language, fields in first.texts.items()
    }
    return [replace(first, texts=texts), *slides[1:]]


class _Editor:
    """Someone with the carousel open in the editor."""

    def __init__(self, workflow: StillWorkflow, project_id: str) -> None:
        self.workflow, self.project_id = workflow, project_id

    async def save(self, *, reworded: bool) -> None:
        """Save slides with one reworded, or as the carousel has them."""
        async with get_session_maker()() as session:
            repository = PostgresCarouselRepository(session)
            project = await repository.get_project_by_id(UUID(self.project_id))
            assert project is not None
            state = self.workflow.states[self.project_id]
            deck = open_deck(CarouselSource(project, [], state))
            drafts: SlideDrafts = slide_drafts(session, deck)
            own = deck.current.slides
            slides = _reworded(own) if reworded else own
            await drafts.save((await drafts.open()).token, slides, ME)
            await session.commit()

    async def waits(self) -> bool:
        """What the autopilot sees."""
        async with get_session_maker()() as session:
            return await has_unapplied_edit(session, self.workflow, self.project_id)


async def _editor(folder: Path) -> _Editor:
    workflow = StillWorkflow()
    project_id = await stored_deck(TEST_COMPANY, folder, finished=False)
    workflow.states[project_id] = review_state(TEST_COMPANY)
    return _Editor(workflow, project_id)


# Scenario: Changes in the editor are not skipped
async def test_a_saved_change_waits_until_it_is_undone(
    world: AutopilotWorld, tmp_path: Path
) -> None:
    editor = await _editor(tmp_path)
    assert await editor.waits() is False
    await editor.save(reworded=True)
    assert await editor.waits() is True
    await editor.save(reworded=False)
    assert await editor.waits() is False


# Scenario: The autopilot with a family
@pytest.mark.parametrize("family", sorted(FAMILY_TEMPLATES))
async def test_a_company_with_a_family_waits_only_for_a_change(
    world: AutopilotWorld, tmp_path: Path, family: str
) -> None:
    editor = await _editor(tmp_path)
    async with get_session_maker()() as session:
        stored = await session.get(CarouselProjectModel, editor.project_id)
        assert stored is not None
        stored.visual_template = family
        assert artwork_slide_numbers(stored.to_entity()) == frozenset()
        await session.commit()
    await editor.save(reworded=False)
    assert await editor.waits() is False
    await editor.save(reworded=True)
    assert await editor.waits() is True


# Scenario: Changes in the editor are not skipped
async def test_a_change_holds_no_step_before_the_pictures(
    world: AutopilotWorld, tmp_path: Path
) -> None:
    editor = await _editor(tmp_path)
    await editor.save(reworded=True)
    for phase in (PHASE_CONTENT, PHASE_DESIGN, PHASE_RESEARCH):
        editor.workflow.states[editor.project_id]["current_phase"] = phase
        assert await editor.waits() is False


# Scenario: Changes in the editor are not skipped
async def test_the_worker_stops_for_the_change_and_goes_on_after_it(
    world: AutopilotWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    waits = [True, True, False]

    async def _edit(*_carousel: object) -> bool:
        return waits.pop(0)

    monkeypatch.setattr(
        "rag_backend.modules.dashboard_autopilot.infrastructure.desk.has_unapplied_edit",
        _edit,
    )
    project_id = await world.carousel(TEST_COMPANY)
    await world.turn(project_id)
    assert [await world.look(), await world.look()] == [0, 0]
    shown = await world.view(project_id)
    assert (shown.state, shown.reason) == (
        AutopilotState.STOPPED,
        StopReason.UNAPPLIED_EDIT,
    )
    assert await world.look() == 1
    assert (await world.view(project_id)).state is AutopilotState.ON


# Scenario: An archived carousel is left alone
async def test_an_archived_carousel_waits_until_it_is_restored(
    world: AutopilotWorld,
) -> None:
    project_id = await world.carousel(TEST_COMPANY)
    await world.turn(project_id)
    await world.change(project_id, archived_at=datetime.now(UTC))
    assert await world.look() == 0
    assert await world.queued() == []
    await world.change(project_id, archived_at=None)
    assert await world.look() == 1
