"""The generation worker refuses a final review the autopilot decided.

Gherkin: tests/features/dashboard_autopilot_ae0708.feature
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from rag_backend.domain.constants.carousel_workflow import (
    PHASE_FINAL_REVIEW,
    PHASE_IMAGES,
)
from rag_backend.modules.generation_queue import AUTOPILOT_REVIEWER
from rag_backend.modules.generation_queue.application.executors import (
    RecoveryDependencies,
    WorkflowResumeDependencies,
    WorkflowResumeExecutor,
)
from rag_backend.modules.generation_queue.domain.errors import PermanentGenerationError
from rag_backend.modules.generation_queue.domain.models import WorkflowResumePayload
from tests.unit.modules.generation_queue.queue_fakes import (
    FakeRecovery,
    FakeStore,
    resume_run,
)


@dataclass
class _Tracker:
    begun: list[str] = field(default_factory=list)

    async def begin(self, phase: str) -> None:
        self.begun.append(phase)

    async def finish(self, phase: str) -> None:
        assert phase in self.begun


@dataclass
class _Resumer:
    decided: list[str] = field(default_factory=list)

    async def resume(self, payload: WorkflowResumePayload) -> None:
        self.decided.append(payload.reviewer_id)


async def _decide(reviewer: str, phase: str) -> list[str]:
    resumer = _Resumer()
    executor = WorkflowResumeExecutor(
        WorkflowResumeDependencies(
            resumer=resumer,
            recovery=RecoveryDependencies(
                store=FakeStore(), recovery=FakeRecovery(phase=phase)
            ),
        )
    )
    payload = WorkflowResumePayload(
        project_id="p1", action="approve", reviewer_id=reviewer
    )
    await executor.execute(resume_run(payload=payload.dump()), _Tracker())
    return resumer.decided


# Scenario: The final review is refused to the autopilot everywhere
async def test_a_queued_final_review_of_the_autopilot_is_refused() -> None:
    with pytest.raises(PermanentGenerationError):
        await _decide(AUTOPILOT_REVIEWER, PHASE_FINAL_REVIEW)
    assert await _decide(AUTOPILOT_REVIEWER, PHASE_IMAGES) == [AUTOPILOT_REVIEWER]
    assert await _decide("a person", PHASE_FINAL_REVIEW) == ["a person"]
