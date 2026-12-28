"""An approval of the autopilot or on Telegram, while the slide editor holds changes.

Gherkin: tests/features/approvals_keep_edits_ae0761.feature
"""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from unittest.mock import AsyncMock
from uuid import UUID

import pytest

from rag_backend.infrastructure.database.carousel_repository import (
    PostgresCarouselRepository,
)
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.modules.autopilot.domain.gate import ResumeCommand, ResumeStatus
from rag_backend.modules.autopilot.infrastructure import editorial_driver
from rag_backend.modules.autopilot.infrastructure.editorial_driver import (
    EditorialDriverConfig,
    InProcessEditorialDriver,
)
from rag_backend.modules.slide_editor.public import (
    CarouselSource,
    SlideWork,
    open_deck,
    slide_drafts,
)
from tests.support.slide_editor_pages import Studio, companies, studio, workflow

__all__ = ["companies", "studio", "workflow"]

pytestmark = pytest.mark.integration
PICTURES, FINAL = "images", "final_review"
STEPS = [(PICTURES, False), (FINAL, True)]


class _Clock:
    def now(self) -> datetime:
        return datetime.now(UTC)


class _Approvals:
    """A carousel at one step, and the approvals that got through."""

    def __init__(self, studio: Studio, phase: str) -> None:
        self.still, self.phase, self.project_id = studio.still, phase, ""
        self.passed = AsyncMock()

    async def draft(self, *, changed: bool) -> None:
        """Save the slides as they are, or the first one with another title."""
        async with get_session_maker()() as session:
            repository = PostgresCarouselRepository(session)
            project = await repository.get_project_by_id(UUID(self.project_id))
            assert project is not None
            rows = await repository.get_slides_by_project(project.id)
            state = self.still.states.get(self.project_id, {})
            deck = open_deck(CarouselSource(project, rows, state))
            slides: list[SlideWork] = list(deck.current.slides)
            if changed:
                own = slides[0].texts
                texts = {**own, "pt": {**own["pt"], "heading": "Outro título"}}
                slides[0] = replace(slides[0], texts=texts)
            drafts = slide_drafts(session, deck)
            await drafts.save((await drafts.open()).token, slides, "someone")
            await session.commit()

    async def resume(self, action: str = "approve") -> ResumeStatus:
        """What the autopilot and Telegram both call."""
        async with get_session_maker()() as session:
            config = EditorialDriverConfig(
                session=session,
                engine_factory=lambda: self.still,
                clock=_Clock(),
                stale_after_seconds=180,
            )
            driver = InProcessEditorialDriver(config)
            driver.read_gate = AsyncMock()
            command = ResumeCommand(
                project_id=self.project_id,
                action=action,
                expected_version=1,
                feedback="",
                phase=self.phase,
            )
            result = await driver.resume(command)
            await session.commit()
        return result.status


async def _waiting(
    studio: Studio, monkeypatch: pytest.MonkeyPatch, step: tuple[str, bool]
) -> _Approvals:
    phase, finished = step
    approvals = _Approvals(studio, phase)
    page = await studio.page(None, finished=finished)
    approvals.project_id = page.url.split("/")[3]
    monkeypatch.setattr(editorial_driver, "run_automation_phase", approvals.passed)
    return approvals


# Scenario: The autopilot meets changes at the pictures
# Scenario: An approval on Telegram meets changes
@pytest.mark.parametrize("step", STEPS)
async def test_an_approval_does_not_pass_over_saved_changes(
    studio: Studio, monkeypatch: pytest.MonkeyPatch, step: tuple[str, bool]
) -> None:
    approvals = await _waiting(studio, monkeypatch, step)
    await approvals.draft(changed=True)
    assert await approvals.resume() is ResumeStatus.EDITS_WAITING
    approvals.passed.assert_not_awaited()


# Scenario: The changes are undone
@pytest.mark.parametrize("step", STEPS)
async def test_an_approval_goes_on_without_changes(
    studio: Studio, monkeypatch: pytest.MonkeyPatch, step: tuple[str, bool]
) -> None:
    approvals = await _waiting(studio, monkeypatch, step)
    assert await approvals.resume() is ResumeStatus.APPLIED
    await approvals.draft(changed=True)
    await approvals.draft(changed=False)
    assert await approvals.resume() is ResumeStatus.APPLIED
    assert approvals.passed.await_count == 2


# Scenario: Another version is asked for
async def test_a_new_version_is_not_held(
    studio: Studio, monkeypatch: pytest.MonkeyPatch
) -> None:
    approvals = await _waiting(studio, monkeypatch, STEPS[0])
    await approvals.draft(changed=True)
    assert await approvals.resume("revise") is ResumeStatus.APPLIED
