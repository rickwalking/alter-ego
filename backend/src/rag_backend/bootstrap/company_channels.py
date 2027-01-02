"""Run the companies' channels beside the application, where they can be used."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress

from rag_backend.infrastructure.config.settings import Settings
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.modules.autopilot.channel_tools import encryption_key_usable
from rag_backend.modules.business_profile import serves_personal_profile
from rag_backend.modules.company_channels import channel_steps, run_company_channels


def company_channels_work(settings: Settings) -> bool:
    """Only the deployment that serves companies, and only with a key for the tokens."""
    key = settings.credentials_encryption_key.get_secret_value()
    return serves_personal_profile(settings) and encryption_key_usable(key)


@asynccontextmanager
async def company_channels_running(settings: Settings) -> AsyncIterator[None]:
    """The loop is stopped at the end; a post it was making is finished next time."""
    if not company_channels_work(settings):
        yield
        return
    steps = channel_steps(get_session_maker(), settings)
    task = asyncio.create_task(run_company_channels(steps))
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


__all__ = ["company_channels_running", "company_channels_work"]
