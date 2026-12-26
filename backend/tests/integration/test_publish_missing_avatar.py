"""No publish path approves a final review that lacks the last slide's avatar.

Gherkin: tests/features/profile_slide_identity.feature

Real: the app, the routes, the site approval, the editorial driver and its run
start on the in-memory SQLite database. Fake: the workflow engine and Instagram.
"""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest

from rag_backend.application.services.carousel import (
    editorial_workflow_resume_runner,
    final_review_avatar,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_CONTENT,
    PHASE_FINAL_REVIEW,
    PHASE_STATUS_AWAITING_HUMAN,
)
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.autopilot.application.schedule_steps import refusal_text
from rag_backend.modules.autopilot.domain.gate import ResumeCommand, ResumeStatus
from rag_backend.modules.autopilot.infrastructure.editorial_driver import (
    EditorialDriverConfig,
    InProcessEditorialDriver,
)
from rag_backend.modules.autopilot.webhook_constants import (
    TEXT_APPROVE_AVATAR_MISSING,
)
from tests.integration.test_publish_api import _seed_completed_project, _test_settings
from tests.integration.test_site_publish_schedule_ae0643 import (
    _Api,
    _session,
    _stored,
    _tomorrow,
    api,
)
from tests.support.publication import set_publication

__all__ = ["_test_settings", "api"]

_AVATAR_MISSING = "carousel_avatar_missing"
_PENDING = "draft"
_INSURANCE = "seguros-de-vida"


class _Clock:
    def now(self) -> datetime:
        return datetime.now(UTC)


@pytest.fixture
def insurance(api: _Api, monkeypatch: pytest.MonkeyPatch) -> None:
    """Turn the running app into an insurance deployment that ships no mark."""
    monkeypatch.setattr(final_review_avatar, "avatar_source", lambda _asset: None)
    monkeypatch.setenv("BUSINESS_PROFILE_KEY", _INSURANCE)
    get_settings.cache_clear()


@pytest.fixture
def cleared(insurance: None, monkeypatch: pytest.MonkeyPatch) -> None:
    """Let the insurance profile publish, so only the avatar can refuse."""
    set_publication(monkeypatch, enabled=True, key=_INSURANCE)


@pytest.fixture
def phase_run(monkeypatch: pytest.MonkeyPatch) -> AsyncMock:
    """Record the phase run instead of running it."""
    run = AsyncMock()
    monkeypatch.setattr(editorial_workflow_resume_runner, "execute_resume_run", run)
    return run


async def _at_phase(api: _Api, phase: str) -> str:
    """A rendered carousel the owner has not approved, waiting at ``phase``."""
    project_id = await _seed_completed_project(api.client)
    async with _session() as session:
        model = await session.get(CarouselProjectModel, project_id)
        assert model is not None
        model.workflow_status = _PENDING
        model.current_phase = phase
        model.phase_status = PHASE_STATUS_AWAITING_HUMAN
        await session.commit()
    return project_id


async def _facts(project_id: str) -> tuple[str | None, str | None, int]:
    async with _session() as session:
        model = await session.get(CarouselProjectModel, project_id)
        assert model is not None
        return model.workflow_status, model.phase_status, model.lock_version


async def _approve(project_id: str, version: int) -> ResumeStatus:
    async with _session() as session:
        driver = InProcessEditorialDriver(
            EditorialDriverConfig(
                session=session,
                engine_factory=lambda: MagicMock(
                    mark_resume_in_progress=AsyncMock(),
                    get_workflow_state=AsyncMock(return_value=None),
                    is_parked_before_node=AsyncMock(return_value=False),
                ),
                clock=_Clock(),
                stale_after_seconds=180,
            )
        )
        result = await driver.resume(
            ResumeCommand(
                project_id=project_id,
                action="approve",
                expected_version=version,
                feedback="",
                phase=PHASE_FINAL_REVIEW,
            )
        )
        await session.commit()
    return result.status


@pytest.mark.integration
class TestPublishWithoutTheAvatar:
    # Scenario: Publishing from the site without the avatar
    async def test_publish_now_is_refused_and_changes_nothing(
        self, api: _Api, cleared: None
    ) -> None:
        project_id = await _at_phase(api, PHASE_FINAL_REVIEW)
        before = await _facts(project_id)
        publisher = AsyncMock()
        api.container.instagram_publisher.override(publisher)

        response = await api.client.post(
            f"/api/carousels/{project_id}/publish/instagram", json={}
        )
        api.container.instagram_publisher.reset_override()

        assert response.status_code == 409, response.text
        assert _AVATAR_MISSING in response.text
        assert await _facts(project_id) == before
        publisher.publish_instagram.assert_not_called()

    # Scenario: Scheduling from the site without the avatar
    async def test_schedule_is_refused_and_stores_nothing(
        self, api: _Api, cleared: None
    ) -> None:
        project_id = await _at_phase(api, PHASE_FINAL_REVIEW)
        before = await _facts(project_id)

        response = await api.client.put(
            f"/api/carousels/{project_id}/publish/instagram/schedule",
            json={"scheduled_at": _tomorrow().isoformat()},
        )

        assert response.status_code == 409, response.text
        assert _AVATAR_MISSING in response.text
        assert await _facts(project_id) == before
        assert await _stored(project_id) is None

    # Scenario: Approving from Telegram without the avatar
    async def test_the_driver_refuses_before_the_run_starts(
        self, api: _Api, insurance: None, phase_run: AsyncMock
    ) -> None:
        project_id = await _at_phase(api, PHASE_FINAL_REVIEW)
        before = await _facts(project_id)

        status = await _approve(project_id, before[2])

        assert status is ResumeStatus.AVATAR_MISSING
        phase_run.assert_not_awaited()
        assert refusal_text(status) == TEXT_APPROVE_AVATAR_MISSING
        assert await _facts(project_id) == before

    # Scenario: Approving from Telegram without the avatar
    async def test_an_earlier_gate_does_not_need_the_avatar(
        self, api: _Api, insurance: None, phase_run: AsyncMock
    ) -> None:
        project_id = await _at_phase(api, PHASE_CONTENT)
        version = (await _facts(project_id))[2]
        assert await _approve(project_id, version) is ResumeStatus.APPLIED
        phase_run.assert_awaited_once()

    # Scenario: Personal CTA is unchanged
    async def test_a_personal_final_approve_still_starts(
        self, api: _Api, phase_run: AsyncMock
    ) -> None:
        project_id = await _at_phase(api, PHASE_FINAL_REVIEW)
        version = (await _facts(project_id))[2]
        assert await _approve(project_id, version) is ResumeStatus.APPLIED
        phase_run.assert_awaited_once()
