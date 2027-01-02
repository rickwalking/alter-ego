"""The loop that publishes and renews for the companies.

It runs beside the owner's own steps and shares nothing with them, so a slow company
never delays the owner's posts.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from rag_backend.infrastructure.config.settings import Settings
from rag_backend.infrastructure.logging import get_logger
from rag_backend.modules.company_channels.automatic import AutomaticPublishing
from rag_backend.modules.company_channels.constants import (
    LOG_STEP_FAILED,
    TICK_SECONDS,
)
from rag_backend.modules.company_channels.insured import WorkflowStates
from rag_backend.modules.company_channels.posting import CompanyPosts
from rag_backend.modules.company_channels.renewals import CompanyRenewals

logger = get_logger()

Step = Callable[[], Awaitable[object]]


def channel_steps(
    sessions: async_sessionmaker[AsyncSession],
    settings: Settings,
    states: WorkflowStates | None = None,
) -> tuple[Step, ...]:
    """What one round does, in order.

    ``states`` reads the sources of the claims; without it no insurer publishes.
    """
    return (
        AutomaticPublishing(sessions, states).run,
        CompanyPosts(sessions, settings, states).run_due,
        CompanyRenewals.over_http(sessions, settings).run,
    )


async def run_round(steps: tuple[Step, ...]) -> None:
    """Do every step once, whatever happens to the one before."""
    for step in steps:
        try:
            await step()
        except Exception as exc:
            logger.warning(LOG_STEP_FAILED, error_type=type(exc).__name__)


async def run_company_channels(steps: tuple[Step, ...]) -> None:
    """Go round until it is cancelled. What is cut off is finished after a restart."""
    while True:
        await run_round(steps)
        await asyncio.sleep(TICK_SECONDS)


__all__ = ["channel_steps", "run_company_channels", "run_round"]
