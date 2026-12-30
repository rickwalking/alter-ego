"""Autopilot auto-cover: the consent gate and the runner hook.

Gherkin: tests/features/autopilot_cover_autostart_ae0581.feature
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from structlog.testing import capture_logs

from rag_backend.modules.autopilot.application.runner import (
    AutopilotRunner,
    RunnerDependencies,
)
from rag_backend.modules.autopilot.domain.cover_limit import CoverLimitRefusal
from rag_backend.modules.autopilot.domain.gate import StartStatus
from rag_backend.modules.autopilot.domain.models import AutopilotRunState
from rag_backend.modules.autopilot.infrastructure import cover_autostart
from rag_backend.modules.autopilot.infrastructure.cover_autostart import (
    EditorialAutoCoverScheduler,
)
from rag_backend.modules.editorial.infrastructure.carousel_cover_autostart import (
    AutoCoverOutcome,
    MonthlyCoverLimit,
)
from tests.unit.modules.autopilot.project_inputs_fake import FakeProjectInputs
from tests.unit.modules.autopilot.test_autopilot_runner import (
    _Editorial,
    _Notices,
    _Recovery,
    _run,
    _Runs,
    _topic,
)

_PROJECT = "22222222-2222-2222-2222-222222222222"
_OWNER = "owner-1"


@pytest.mark.unit
class TestEditorialAutoCoverScheduler:
    # Scenario: Without consent no photo is read or sent
    @pytest.mark.asyncio
    async def test_no_consent_skips_before_photos(
        self, monkeypatch: pytest.MonkeyPatch, db_session: AsyncSession
    ) -> None:
        called: list[str] = []

        async def _facade(_session: object, project_id: str) -> AutoCoverOutcome:
            called.append(project_id)
            return AutoCoverOutcome(scheduled=True, generation_id="g")

        monkeypatch.setattr(
            "rag_backend.modules.autopilot.infrastructure.cover_autostart.schedule_autopilot_cover",
            _facade,
        )
        scheduler = EditorialAutoCoverScheduler(
            lambda: _SessionCtx(db_session), consent=False
        )

        with capture_logs() as logs:
            await scheduler.start_cover(_PROJECT)

        assert called == []
        assert any(
            log.get("reason") == "no_consent" and log.get("outcome") == "auto_skipped"
            for log in logs
        )

    @pytest.mark.asyncio
    async def test_consent_calls_the_facade(
        self, monkeypatch: pytest.MonkeyPatch, db_session: AsyncSession
    ) -> None:
        called: list[str] = []

        async def _facade(_session: object, project_id: str) -> AutoCoverOutcome:
            called.append(project_id)
            return AutoCoverOutcome(scheduled=True, generation_id="g-1")

        monkeypatch.setattr(
            "rag_backend.modules.autopilot.infrastructure.cover_autostart.schedule_autopilot_cover",
            _facade,
        )
        scheduler = EditorialAutoCoverScheduler(
            lambda: _SessionCtx(db_session), consent=True
        )

        with capture_logs() as logs:
            await scheduler.start_cover(_PROJECT)

        assert called == [_PROJECT]
        assert any(log.get("outcome") == "auto_started" for log in logs)

    @pytest.mark.asyncio
    async def test_facade_crash_is_a_logged_skip(
        self, monkeypatch: pytest.MonkeyPatch, db_session: AsyncSession
    ) -> None:
        async def _facade(_session: object, project_id: str) -> AutoCoverOutcome:
            raise RuntimeError("db down")

        monkeypatch.setattr(
            "rag_backend.modules.autopilot.infrastructure.cover_autostart.schedule_autopilot_cover",
            _facade,
        )
        scheduler = EditorialAutoCoverScheduler(
            lambda: _SessionCtx(db_session), consent=True
        )

        with capture_logs() as logs:
            await scheduler.start_cover(_PROJECT)

        assert any(log.get("outcome") == "auto_skipped" for log in logs)


@dataclass
class _LimitNotice:
    refusals: list[CoverLimitRefusal] = field(default_factory=list)

    async def refused(self, refusal: CoverLimitRefusal) -> None:
        self.refusals.append(refusal)


@pytest.mark.unit
class TestLimitNotice:
    """Feature: tests/features/autopilot_cover_limit_ae0687.feature"""

    @staticmethod
    async def _start(
        monkeypatch: pytest.MonkeyPatch,
        outcome: AutoCoverOutcome,
        notice: _LimitNotice | None,
    ) -> None:
        async def _facade(_session: object, _project_id: str) -> AutoCoverOutcome:
            return outcome

        monkeypatch.setattr(
            "rag_backend.modules.autopilot.infrastructure.cover_autostart.schedule_autopilot_cover",
            _facade,
        )

        async def _no_cover(_sessions: object, _project_id: str) -> None:
            return None

        monkeypatch.setattr(cover_autostart, "use_least_used_cover", _no_cover)
        scheduler = EditorialAutoCoverScheduler(
            lambda: _SessionCtx(None), consent=True, limit_notice=notice
        )
        await scheduler.start_cover(_PROJECT)

    async def test_a_monthly_refusal_reaches_the_notice(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Scenario: The owner is told once when a monthly limit refuses a cover."""
        notice = _LimitNotice()
        limit = MonthlyCoverLimit(owner_id=_OWNER, limit=100, counts_attempts=False)
        await self._start(
            monkeypatch, AutoCoverOutcome(scheduled=False, monthly_limit=limit), notice
        )
        assert [(r.owner_id, r.limit) for r in notice.refusals] == [(_OWNER, 100)]

    async def test_another_skip_sends_nothing(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Scenario: Another skip reason sends nothing."""
        notice = _LimitNotice()
        outcome = AutoCoverOutcome(
            scheduled=False, reason="refused:cover_generation_carousel_cap"
        )
        await self._start(monkeypatch, outcome, notice)
        assert notice.refusals == []

    async def test_without_telegram_the_skip_is_only_logged(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Scenario: A deployment without Telegram stays silent."""
        limit = MonthlyCoverLimit(owner_id=_OWNER, limit=100, counts_attempts=False)
        outcome = AutoCoverOutcome(scheduled=False, monthly_limit=limit)
        with capture_logs() as logs:
            await self._start(monkeypatch, outcome, None)
        assert [log["outcome"] for log in logs] == ["auto_skipped"]


class _SessionCtx:
    """An async-context wrapper that never closes the shared test session."""

    def __init__(self, session: AsyncSession | None) -> None:
        self._session = session

    async def __aenter__(self) -> AsyncSession | None:
        return self._session

    async def __aexit__(self, *exc: object) -> bool:
        return False


@dataclass
class _AutoCover:
    calls: list[str] = field(default_factory=list)
    error: Exception | None = None

    async def start_cover(self, project_id: str) -> None:
        if self.error is not None:
            raise self.error
        self.calls.append(project_id)


def _opinion_runs(project_id: str | None = None) -> _Runs:
    """An opinion of the person: news finds its cover and generates none."""
    run = replace(_run(AutopilotRunState.QUEUED, project_id), pov_thesis="A tese.")
    return _Runs(
        run=run, topic=replace(_topic(run.topic_candidate_id), content_mode="pov")
    )


def _runner_with_cover(auto_cover: _AutoCover | None) -> tuple[AutopilotRunner, _Runs]:
    runs = _opinion_runs()
    runner = AutopilotRunner(
        RunnerDependencies(
            runs=runs,
            topics=runs,
            editorial=_Editorial(),
            notices=_Notices(),
            recovery=_Recovery(runs=runs),
            owner_user_id=_OWNER,
            inputs=FakeProjectInputs(),
            auto_cover=auto_cover,
        )
    )
    return runner, runs


@pytest.mark.unit
class TestRunnerAutoCover:
    # Scenario: A fresh autopilot carousel gets one cover job
    @pytest.mark.asyncio
    async def test_fresh_start_schedules_one_cover(self) -> None:
        auto_cover = _AutoCover()
        runner, _runs = _runner_with_cover(auto_cover)

        assert await runner.tick() == 1

        assert auto_cover.calls == ["11111111-1111-1111-1111-111111111111"]

    # Scenario: A retried start still gets its cover
    @pytest.mark.asyncio
    async def test_attached_project_delegates_dedup(self) -> None:
        auto_cover = _AutoCover()
        runs = _opinion_runs(_PROJECT)
        runner = AutopilotRunner(
            RunnerDependencies(
                runs=runs,
                topics=runs,
                editorial=_Editorial(),
                notices=_Notices(),
                recovery=_Recovery(runs=runs),
                owner_user_id=_OWNER,
                inputs=FakeProjectInputs(),
                auto_cover=auto_cover,
            )
        )

        await runner.tick()

        assert auto_cover.calls == [_PROJECT]

    # Scenario: A failed start never schedules a cover
    @pytest.mark.asyncio
    async def test_provider_outage_skips_the_cover(self) -> None:
        auto_cover = _AutoCover()
        runs = _opinion_runs()
        runner = AutopilotRunner(
            RunnerDependencies(
                runs=runs,
                topics=runs,
                editorial=_Editorial(start_status=StartStatus.PROVIDER_OUTAGE),
                notices=_Notices(),
                recovery=_Recovery(runs=runs),
                owner_user_id=_OWNER,
                inputs=FakeProjectInputs(),
                auto_cover=auto_cover,
            )
        )

        await runner.tick()

        assert auto_cover.calls == []
        assert runs.run.start_attempts == 1

    # Scenario: A cover failure never fails the run
    @pytest.mark.asyncio
    async def test_cover_error_keeps_the_run_generating(self) -> None:
        auto_cover = _AutoCover(error=RuntimeError("bridge down"))
        runner, runs = _runner_with_cover(auto_cover)

        await runner.tick()

        assert runs.run.state is AutopilotRunState.GENERATING
