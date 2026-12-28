"""The autopilot run of a carousel that was approved in the studio.

Gherkin: tests/features/publish_after_studio_approval_ae0766.feature
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import cast
from uuid import uuid4

import pytest

from rag_backend.modules.autopilot.application.approved_publish import ApprovedPublish
from rag_backend.modules.autopilot.domain.models import (
    AutopilotRun,
    AutopilotRunState,
    TransitionCommand,
)
from rag_backend.modules.autopilot.domain.owner_ports import ReleaseCommand
from rag_backend.modules.autopilot.domain.ports import AutopilotRunRepository
from rag_backend.modules.autopilot.domain.state_machine import assert_allowed

_S = AutopilotRunState
_PROJECT = "project-1"


def _run(state: AutopilotRunState, post_id: str | None = None) -> AutopilotRun:
    return AutopilotRun(
        run_id=uuid4(),
        topic_candidate_id=uuid4(),
        carousel_project_id=_PROJECT,
        state=state,
        state_reason=None,
        publish_attempts=0,
        telegram_message_ids=(),
        ig_container_id=None,
        ig_post_id=post_id,
        ig_permalink=None,
    )


@dataclass
class _Runs:
    """One run (or none), moved like the repository moves it."""

    run: AutopilotRun | None
    taken: bool = False
    moves: list[tuple[AutopilotRunState, AutopilotRunState, str]] = field(
        default_factory=list
    )

    async def find_by_carousel(self, project_id: str) -> AutopilotRun | None:
        assert project_id == _PROJECT
        return self.run

    async def transition(self, command: TransitionCommand) -> bool:
        assert_allowed(command.pair())
        assert self.run is not None
        assert command.run_id == self.run.run_id
        if self.taken or self.run.state is not command.expected:
            return False
        self.moves.append((command.expected, command.new, command.reason or ""))
        self.run = replace(self.run, state=command.new)
        return True


@dataclass
class _Release:
    works: bool = True
    released: list[str] = field(default_factory=list)

    async def release(self, command: ReleaseCommand) -> bool:
        self.released.append(command.project_id)
        return self.works


async def _ready(runs: _Runs, release: _Release) -> None:
    service = ApprovedPublish(
        runs=cast(AutopilotRunRepository, runs), release_port=release
    )
    await service.ready_run(_PROJECT)


@pytest.mark.unit
class TestReadyRun:
    # Scenario: An approved carousel is published wherever its run stands
    @pytest.mark.parametrize(
        ("state", "reason"),
        [
            (_S.AWAITING_OWNER, "owner_approved"),
            (_S.SCHEDULED, "owner_publish_now"),
            (_S.PUBLISH_FAILED, "owner_retry"),
            (_S.EXPIRED, "owner_approved"),
        ],
    )
    @pytest.mark.asyncio
    async def test_the_run_moves_and_the_carousel_is_released(
        self, state: AutopilotRunState, reason: str
    ) -> None:
        runs, release = _Runs(run=_run(state)), _Release()
        await _ready(runs, release)
        assert runs.moves == [(state, _S.PUBLISHING, reason)]
        assert release.released == [_PROJECT]

    # Scenario: A run that is not the owner's to publish stays closed
    @pytest.mark.parametrize(
        "state",
        [
            _S.QUEUED,
            _S.GENERATING,
            _S.REWORKING,
            _S.ESCALATED,
            _S.PUBLISHING,
            _S.PUBLISHED,
            _S.REJECTED,
            _S.FAILED,
        ],
    )
    @pytest.mark.asyncio
    async def test_other_runs_stay(self, state: AutopilotRunState) -> None:
        runs, release = _Runs(run=_run(state)), _Release()
        await _ready(runs, release)
        assert runs.moves == []
        assert release.released == []

    # Scenario: A second press does not post twice
    @pytest.mark.asyncio
    async def test_a_posted_run_stays(self) -> None:
        runs, release = _Runs(run=_run(_S.PUBLISH_FAILED, "IG_1")), _Release()
        await _ready(runs, release)
        assert runs.moves == []
        assert release.released == []

    # Scenario: An approved carousel without a run is published as before
    @pytest.mark.asyncio
    async def test_without_a_run_nothing_happens(self) -> None:
        release = _Release()
        await _ready(_Runs(run=None), release)
        assert release.released == []

    # Scenario: Somebody else moved the run first
    @pytest.mark.asyncio
    async def test_a_lost_move_releases_nothing(self) -> None:
        runs, release = _Runs(run=_run(_S.AWAITING_OWNER), taken=True), _Release()
        await _ready(runs, release)
        assert release.released == []

    # Scenario: The carousel cannot be released
    @pytest.mark.asyncio
    async def test_a_refused_release_fails_the_run(self) -> None:
        runs, release = _Runs(run=_run(_S.AWAITING_OWNER)), _Release(works=False)
        await _ready(runs, release)
        assert [move[1] for move in runs.moves] == [_S.PUBLISHING, _S.PUBLISH_FAILED]
