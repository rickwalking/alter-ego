"""Tells the people watching a carousel what is being done in its run.

Like the coarse stage, the work is not stored: it goes out as an event and is kept in
memory, for the page that opens later. After a restart it is unknown until the next
thing is told, and the page then says only who works.
"""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from contextlib import contextmanager

from rag_backend.application.services.carousel.editorial_workflow_sse_build import (
    build_workflow_event,
)
from rag_backend.application.services.carousel.editorial_workflow_sse_constants import (
    SSE_EVENT_PHASE_CHANGE,
    SSE_EVENT_REVIEW_REQUIRED,
    SSE_PAYLOAD_FIELD_EVENT,
)
from rag_backend.domain.constants.carousel_run import (
    SSE_EVENT_RUN_FINISHED,
    SSE_EVENT_RUN_STARTED,
    SSE_EVENT_RUN_WORK,
    SSE_PAYLOAD_FIELD_RUN_WORK,
)
from rag_backend.domain.constants.carousel_workflow import PHASE_STATUS_IN_PROGRESS
from rag_backend.domain.run_work import RunWork, work_listener

_ENDS_WORK = frozenset({
    SSE_EVENT_PHASE_CHANGE,
    SSE_EVENT_REVIEW_REQUIRED,
    SSE_EVENT_RUN_STARTED,
    SSE_EVENT_RUN_FINISHED,
})

_run_work: dict[str, dict[str, object]] = {}


def get_run_work(project_id: str) -> dict[str, object] | None:
    """What is being done in the carousel's run; None when it is not known."""
    return _run_work.get(project_id)


def follow_run_work(project_id: str, event: dict[str, object]) -> None:
    """Keep the work an event tells, and forget it when a step starts or ends."""
    kind = event.get(SSE_PAYLOAD_FIELD_EVENT)
    if kind in _ENDS_WORK:
        _run_work.pop(project_id, None)
        return
    work = event.get(SSE_PAYLOAD_FIELD_RUN_WORK)
    if kind == SSE_EVENT_RUN_WORK and isinstance(work, dict):
        _run_work[project_id] = work


def run_work_event(project_id: str, work: dict[str, object]) -> dict[str, object]:
    """The event that tells ``work`` to the open pages."""
    return build_workflow_event(
        SSE_EVENT_RUN_WORK,
        project_id=project_id,
        phase_status=PHASE_STATUS_IN_PROGRESS,
        **{SSE_PAYLOAD_FIELD_RUN_WORK: work},
    )


@contextmanager
def telling_work(project_id: str) -> Iterator[None]:
    """While it is open, what the steps tell reaches the people watching.

    Parts of a step end side by side and each event travels on a connection of its own,
    so one is sent only after the one before it: a count never goes back.
    """
    in_turn = asyncio.Lock()

    async def _publish(work: RunWork) -> None:
        from rag_backend.application.services.carousel.workflow_sse_hub import (
            get_workflow_sse_hub,
        )

        event = run_work_event(project_id, work.as_payload())
        async with in_turn:
            follow_run_work(project_id, event)
            await get_workflow_sse_hub().publish(project_id, event)

    token = work_listener.set(_publish)
    try:
        yield
    finally:
        work_listener.reset(token)
        _run_work.pop(project_id, None)


__all__ = ["follow_run_work", "get_run_work", "run_work_event", "telling_work"]
