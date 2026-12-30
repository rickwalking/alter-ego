"""The first Approve tap on Telegram, when the carousel cannot be approved.

Gherkin: tests/features/telegram_first_tap_ae0806.feature
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from rag_backend.modules.autopilot.application.schedule_steps import refusal_text
from rag_backend.modules.autopilot.domain.gate import ResumeStatus
from rag_backend.modules.autopilot.domain.messages import review_keyboard
from rag_backend.modules.autopilot.domain.models import AutopilotRunState
from rag_backend.modules.autopilot.domain.ports import CarouselPublishSnapshot
from rag_backend.modules.autopilot.domain.schedule_keyboards import (
    publish_choice_keyboard,
)
from rag_backend.modules.autopilot.schedule_constants import (
    TEXT_CHOOSE_DAY,
    TEXT_PUBLISH_CHOICE,
)
from rag_backend.modules.autopilot.webhook_constants import (
    TEXT_APPROVE_FAILED,
    TEXT_APPROVE_REFUSED,
)
from tests.unit.modules.autopilot.test_owner_actions import _tap
from tests.unit.modules.autopilot.test_schedule_webhook_ae0370 import (
    _handle,
    _World,
    _world,
)

_REASONS = [
    ResumeStatus.CLAIMS_BLOCKED,
    ResumeStatus.REVIEW_HELD,
    ResumeStatus.EDITS_WAITING,
    ResumeStatus.RENDER_PENDING,
    ResumeStatus.AVATAR_MISSING,
]


def _assert_told(world: _World, status: ResumeStatus) -> None:
    """The reason was said, the review keeps its buttons, and nothing moved."""
    [edit] = world.messenger.edits
    assert edit.text == refusal_text(status)
    assert edit.text != TEXT_APPROVE_REFUSED
    assert edit.keyboard == review_keyboard(world.run_id)
    assert [each.text for each in world.messenger.answers] == [TEXT_APPROVE_FAILED]
    assert world.runs.run.state is AutopilotRunState.AWAITING_OWNER
    assert world.runs.commands == []
    assert world.editorial.resumes == []
    assert world.release.ids == []


# Scenario: The first tap says why
@pytest.mark.parametrize("status", _REASONS)
async def test_the_first_tap_says_why(status: ResumeStatus) -> None:
    world = _world()
    world.editorial.refused = status
    await _handle(world, _tap(1, world.data("approve")))
    _assert_told(world, status)


# Scenario: The first tap says why
async def test_a_profile_that_may_not_publish_is_told_at_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    world = _world()
    allowed = await world.carousels.load("")
    assert allowed is not None

    async def _load(project_id: str) -> CarouselPublishSnapshot:
        del project_id
        return replace(allowed, refusal="publication_not_allowed")

    monkeypatch.setattr(world.carousels, "load", _load)
    await _handle(world, _tap(1, world.data("approve")))
    _assert_told(world, ResumeStatus.PUBLICATION_REFUSED)


# Scenario: The schedule button of the review says why too
async def test_the_schedule_button_says_why() -> None:
    world = _world()
    world.editorial.refused = ResumeStatus.CLAIMS_BLOCKED
    await _handle(world, _tap(1, world.data("sched")))
    _assert_told(world, ResumeStatus.CLAIMS_BLOCKED)


# Scenario: A scheduled carousel can still be moved
async def test_a_scheduled_carousel_is_not_checked_again() -> None:
    world = _world(state=AutopilotRunState.SCHEDULED)
    world.editorial.refused = ResumeStatus.CLAIMS_BLOCKED
    await _handle(world, _tap(1, world.data("sched")))
    assert world.messenger.edits[-1].text == TEXT_CHOOSE_DAY


# Scenario: A carousel in order offers the times as before
async def test_a_carousel_in_order_offers_the_times() -> None:
    world = _world()
    await _handle(world, _tap(1, world.data("approve")))
    [edit] = world.messenger.edits
    assert edit.text == TEXT_PUBLISH_CHOICE
    assert edit.keyboard == publish_choice_keyboard(world.run_id)
    assert world.editorial.resumes == []


# Scenario: A carousel that was already approved offers the times
async def test_an_approved_carousel_is_not_asked_again() -> None:
    world = _world()
    world.carousels.workflow_status = "approved_for_publish"
    world.editorial.refused = ResumeStatus.CLAIMS_BLOCKED
    await _handle(world, _tap(1, world.data("approve")))
    assert world.messenger.edits[-1].text == TEXT_PUBLISH_CHOICE


# Scenario: The first tap says why
async def test_the_review_can_be_approved_once_the_reason_is_gone() -> None:
    world = _world()
    world.editorial.refused = ResumeStatus.CLAIMS_BLOCKED
    await _handle(world, _tap(1, world.data("approve")))
    world.editorial.refused = None
    await _handle(world, _tap(2, world.data("approve")))
    assert world.messenger.edits[-1].text == TEXT_PUBLISH_CHOICE
