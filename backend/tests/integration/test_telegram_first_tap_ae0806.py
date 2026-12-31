"""What Telegram is told about a finished carousel, on the real rows and driver.

Gherkin: tests/features/telegram_first_tap_ae0806.feature

Real: the rows, the claim rules, the editorial driver and its run start. Fake: the
workflow engine, whose run is only recorded.
"""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel import (
    final_review_avatar,
    final_review_scores,
)
from rag_backend.application.services.carousel.claims_policy import ClaimsPolicy
from rag_backend.domain.constants.carousel_rubric import ERR_RUBRIC_SCORE_TOO_LOW
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_CONTENT,
    PHASE_FINAL_REVIEW,
    PHASE_STATUS_IN_PROGRESS,
    PHASE_STATUS_REJECTED,
)
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.autopilot.domain.gate import ResumeCommand, ResumeStatus
from rag_backend.modules.autopilot.infrastructure.editorial_driver import (
    EditorialDriverConfig,
    InProcessEditorialDriver,
)
from rag_backend.modules.business_profile import deployed_profile
from tests.integration.test_publish_api import _test_settings
from tests.integration.test_publish_missing_avatar import (
    _at_phase,
    _Clock,
    _facts,
    insurance,
    phase_run,
)
from tests.integration.test_site_publish_schedule_ae0643 import _Api, _session, api

__all__ = ["_test_settings", "api", "insurance", "phase_run"]

pytestmark = pytest.mark.integration
_PROMISE = "A seguradora paga todos os sinistros."
_PLAIN = "Leia a apólice antes de assinar."


@pytest.fixture(autouse=True)
def with_avatar(insurance: None, monkeypatch: pytest.MonkeyPatch) -> None:
    """An insurance studio that has its avatar, so only the asked rule refuses."""
    monkeypatch.setattr(final_review_avatar, "avatar_source", lambda asset: asset)


def _driver(session: AsyncSession) -> InProcessEditorialDriver:
    state = {
        **ClaimsPolicy(deployed_profile()).state_fields(),
        "current_phase": PHASE_FINAL_REVIEW,
    }
    engine = MagicMock(
        mark_resume_in_progress=AsyncMock(),
        get_workflow_state=AsyncMock(return_value=state),
        is_parked_before_node=AsyncMock(return_value=False),
    )
    return InProcessEditorialDriver(
        EditorialDriverConfig(
            session=session,
            engine_factory=lambda: engine,
            clock=_Clock(),
            stale_after_seconds=180,
        )
    )


async def _saved(api: _Api, **columns: object) -> str:
    """A finished carousel whose row holds these values."""
    project_id = await _at_phase(api, PHASE_FINAL_REVIEW)
    async with _session() as session:
        model = await session.get(CarouselProjectModel, project_id)
        assert model is not None
        for name, value in {"caption": _PLAIN, **columns}.items():
            setattr(model, name, value)
        await session.commit()
    return project_id


async def _asked(project_id: str) -> ResumeStatus | None:
    async with _session() as session:
        return await _driver(session).final_refusal(project_id)


async def _approved(project_id: str) -> ResumeStatus:
    """What picking a time does."""
    version = (await _facts(project_id))[2]
    async with _session() as session:
        result = await _driver(session).resume(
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


# Scenario: Asking changes nothing
async def test_a_caption_that_breaks_a_rule_is_told_and_nothing_changes(
    api: _Api, phase_run: AsyncMock
) -> None:
    project_id = await _saved(api, caption=_PROMISE)
    before = await _facts(project_id)
    assert await _asked(project_id) is ResumeStatus.CLAIMS_BLOCKED
    assert await _facts(project_id) == before
    phase_run.assert_not_awaited()


# Scenario: The text breaks a rule after the times were offered
async def test_an_approval_is_refused_before_its_run_starts(
    api: _Api, phase_run: AsyncMock
) -> None:
    project_id = await _saved(api)
    assert await _asked(project_id) is None
    async with _session() as session:
        model = await session.get(CarouselProjectModel, project_id)
        assert model is not None
        model.caption = _PROMISE
        await session.commit()
    before = await _facts(project_id)
    assert await _approved(project_id) is ResumeStatus.CLAIMS_BLOCKED
    assert await _facts(project_id) == before
    phase_run.assert_not_awaited()


# Scenario: A carousel in order offers the times as before
async def test_a_text_in_order_is_approved(api: _Api, phase_run: AsyncMock) -> None:
    project_id = await _saved(api)
    assert await _asked(project_id) is None
    assert await _approved(project_id) is ResumeStatus.APPLIED
    phase_run.assert_awaited_once()


# Scenario: The first tap says why
@pytest.mark.parametrize(
    ("columns", "status"),
    [
        ({"needs_republish_since": datetime.now(UTC)}, ResumeStatus.RENDER_PENDING),
        ({"phase_status": PHASE_STATUS_IN_PROGRESS}, ResumeStatus.IN_PROGRESS),
        ({"phase_status": PHASE_STATUS_REJECTED}, ResumeStatus.CAROUSEL_REJECTED),
    ],
)
async def test_the_row_says_why(
    api: _Api, columns: dict[str, object], status: ResumeStatus
) -> None:
    assert await _asked(await _saved(api, **columns)) is status


# Scenario: The first tap says why
async def test_a_missing_avatar_is_told(
    api: _Api, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(final_review_avatar, "avatar_source", lambda _asset: None)
    assert await _asked(await _saved(api)) is ResumeStatus.AVATAR_MISSING


# Scenario: The first tap says why
async def test_a_text_under_the_minimum_is_told(
    api: _Api, monkeypatch: pytest.MonkeyPatch
) -> None:
    low = AsyncMock(side_effect=ValueError(ERR_RUBRIC_SCORE_TOO_LOW))
    monkeypatch.setattr(final_review_scores, "ensure_final_review_scores", low)
    assert await _asked(await _saved(api)) is ResumeStatus.REVIEW_HELD


# Scenario: An unexpected fault is not hidden
async def test_an_unexpected_fault_is_raised(
    api: _Api, monkeypatch: pytest.MonkeyPatch
) -> None:
    broken = AsyncMock(side_effect=ValueError("no such column"))
    monkeypatch.setattr(final_review_scores, "ensure_final_review_scores", broken)
    project_id = await _saved(api)
    with pytest.raises(ValueError, match="no such column"):
        await _asked(project_id)


async def test_a_carousel_at_another_step_passes(api: _Api) -> None:
    project_id = await _saved(api, caption=_PROMISE, current_phase=PHASE_CONTENT)
    assert await _asked(project_id) is None
