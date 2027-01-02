"""Run the companies' channels beside the application, where they can be used."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI

from rag_backend.agents.carousel_workflow_engine import CarouselWorkflowEngine
from rag_backend.infrastructure.config.settings import Settings
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.modules.autopilot.channel_tools import encryption_key_usable
from rag_backend.modules.business_profile import serves_personal_profile
from rag_backend.modules.company_channels import (
    APP_STATE_WORKFLOW_STATES,
    WorkflowStates,
    channel_steps,
    run_company_channels,
)


def company_channels_work(settings: Settings) -> bool:
    """Only the deployment that serves companies, and only with a key for the tokens."""
    key = settings.credentials_encryption_key.get_secret_value()
    return serves_personal_profile(settings) and encryption_key_usable(key)


def read_workflow_states(app: FastAPI) -> WorkflowStates | None:
    """Keep on ``app``, and return, what reads how a carousel was made.

    None without a store of the workflows: then no claim can be checked, and no company
    with claim rules publishes.
    """
    checkpointer = getattr(app.state, "carousel_checkpointer", None)
    engine = CarouselWorkflowEngine(checkpointer=checkpointer)

    async def read(project_id: str) -> dict[str, object] | None:
        found = await engine.get_state(project_id)
        return None if found is None else dict(found)

    states: WorkflowStates | None = None if checkpointer is None else read
    setattr(app.state, APP_STATE_WORKFLOW_STATES, states)
    return states


@asynccontextmanager
async def company_channels_running(
    settings: Settings, states: WorkflowStates | None = None
) -> AsyncIterator[None]:
    """The loop is stopped at the end; a post it was making is finished next time."""
    if not company_channels_work(settings):
        yield
        return
    steps = channel_steps(get_session_maker(), settings, states)
    task = asyncio.create_task(run_company_channels(steps))
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


__all__ = ["company_channels_running", "company_channels_work", "read_workflow_states"]
