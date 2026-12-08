"""A slide text edit keeps the carousel's review gate open.

``patch_parked_checkpoint`` writes the edited copy to a new checkpoint. The open
interrupt lived on the previous one, so before the fix a carousel waiting at the
final review came back as ``final_review / approved`` with no interrupt and the
publish page hid "Publicar agora". Each test drives the real graph through a
SQLite checkpointer.

Feature file: tests/features/slide_edit_keeps_review_gate.feature
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from rag_backend.agents.carousel_workflow import CarouselWorkflowEngine
from rag_backend.application.services.carousel.presentation_review_pipeline import (
    WORKFLOW_STATE_LOCALIZED_SLIDES_KEY,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_APPROVED_HOLD,
    PHASE_FINAL_REVIEW,
    PHASE_STATUS_APPROVED,
    PHASE_STATUS_AWAITING_HUMAN,
    REVIEW_ACTION_APPROVE,
    WORKFLOW_STATUS_APPROVED_FOR_PUBLISH,
)

_EDITED_HEADING = "Debatem o modelo. Ignoram a porta dos agentes."
_GATES_BEFORE_FINAL_REVIEW = 5
_APPROVE = {"action": REVIEW_ACTION_APPROVE, "reviewer_id": "owner-1"}
_EDIT: dict[str, object] = {
    WORKFLOW_STATE_LOCALIZED_SLIDES_KEY: [
        {"slide_index": 1, "presentation_pt": {"heading": _EDITED_HEADING}}
    ]
}


@asynccontextmanager
async def _engine() -> AsyncIterator[CarouselWorkflowEngine]:
    """A workflow engine on a throwaway SQLite checkpointer."""
    with TemporaryDirectory() as tmp_dir:
        db_path = str(Path(tmp_dir) / "workflow.sqlite")
        async with AsyncSqliteSaver.from_conn_string(db_path) as checkpointer:
            yield CarouselWorkflowEngine(checkpointer=checkpointer)


async def _drive(engine: CarouselWorkflowEngine, project_id: str, gates: int) -> None:
    """Start the workflow and approve ``gates`` review gates."""
    await engine.start(
        project_id,
        {"topic": "AI"},
        research_findings=[{"source": "report", "key_points": ["risk"]}],
    )
    for _ in range(gates):
        await engine.resume(project_id, dict(_APPROVE))


async def _interrupt_count(engine: CarouselWorkflowEngine, project_id: str) -> int:
    """Distinct open interrupts on the latest checkpoint.

    The same interrupt can be listed on the snapshot and on its task, so the
    count is taken over interrupt ids.
    """
    snapshot = await engine._app.aget_state(engine._run_config(project_id))
    task_interrupts = [i for task in snapshot.tasks for i in task.interrupts]
    return len({i.id for i in [*snapshot.interrupts, *task_interrupts]})


def _heading(state: dict[str, object]) -> object:
    slides = state[WORKFLOW_STATE_LOCALIZED_SLIDES_KEY]
    assert isinstance(slides, list)
    return slides[0]["presentation_pt"]["heading"]


@pytest.mark.asyncio
async def test_edit_at_final_review_keeps_the_final_review_waiting() -> None:
    # Scenario: Editing slides at the final review keeps the final review waiting
    async with _engine() as engine:
        project_id = "ae0642-final-review-edit"
        await _drive(engine, project_id, _GATES_BEFORE_FINAL_REVIEW)
        assert await _interrupt_count(engine, project_id) == 1

        assert await engine.patch_parked_checkpoint(project_id, dict(_EDIT)) is True

        state = await engine.get_state(project_id)
        assert state is not None
        assert state["current_phase"] == PHASE_FINAL_REVIEW
        assert state["phase_status"] == PHASE_STATUS_AWAITING_HUMAN
        assert await _interrupt_count(engine, project_id) == 1
        assert _heading(dict(state)) == _EDITED_HEADING


@pytest.mark.asyncio
async def test_approve_after_edit_approves_the_edited_carousel() -> None:
    # Scenario: Approving the final review after a slide edit approves the edited carousel
    async with _engine() as engine:
        project_id = "ae0642-approve-after-edit"
        await _drive(engine, project_id, _GATES_BEFORE_FINAL_REVIEW)
        await engine.patch_parked_checkpoint(project_id, dict(_EDIT))

        await engine.resume(project_id, dict(_APPROVE))

        state = await engine.get_state(project_id)
        assert state is not None
        assert state["workflow_status"] == WORKFLOW_STATUS_APPROVED_FOR_PUBLISH
        assert state["phase_status"] == PHASE_STATUS_APPROVED
        assert _heading(dict(state)) == _EDITED_HEADING


@pytest.mark.asyncio
async def test_edit_on_approved_carousel_keeps_the_hold() -> None:
    # Scenario: Editing slides on an approved carousel keeps it approved and held
    async with _engine() as engine:
        project_id = "ae0642-hold-edit"
        await _drive(engine, project_id, _GATES_BEFORE_FINAL_REVIEW + 1)
        config = engine._run_config(project_id)
        assert (await engine._app.aget_state(config)).next == (PHASE_APPROVED_HOLD,)

        assert await engine.patch_parked_checkpoint(project_id, dict(_EDIT)) is True

        assert (await engine._app.aget_state(config)).next == (PHASE_APPROVED_HOLD,)
        assert await _interrupt_count(engine, project_id) == 1
        state = await engine.get_state(project_id)
        assert state is not None
        assert state["current_phase"] == PHASE_FINAL_REVIEW
        assert state["phase_status"] == PHASE_STATUS_APPROVED
        assert state["workflow_status"] == WORKFLOW_STATUS_APPROVED_FOR_PUBLISH


@pytest.mark.asyncio
async def test_finished_thread_is_not_patched() -> None:
    # Scenario: A finished thread is not patched
    async with _engine() as engine:
        assert (
            await engine.patch_parked_checkpoint("ae0642-absent", dict(_EDIT)) is False
        )
