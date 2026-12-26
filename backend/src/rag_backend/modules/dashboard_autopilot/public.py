"""Public facade of the dashboard autopilot bounded context."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.models import CarouselProject
from rag_backend.modules.business_profile import carousel_company_key
from rag_backend.modules.dashboard_autopilot.application.drive import AutopilotDrive
from rag_backend.modules.dashboard_autopilot.bootstrap import autopilot_control
from rag_backend.modules.dashboard_autopilot.constants import SCAN_INTERVAL_SECONDS
from rag_backend.modules.dashboard_autopilot.infrastructure.desk import (
    DashboardAutopilotConfig,
    SqlDesks,
)


async def dashboard_autopilot_pass(config: DashboardAutopilotConfig) -> int:
    """Decide every step that waits with the switch on; how many were approved."""
    return await AutopilotDrive(SqlDesks(config)).run_once()


async def follow_studio_default(
    session: AsyncSession, carousel: CarouselProject, user_id: str
) -> None:
    """Turn the autopilot on for a new carousel when its own studio asked for that."""
    await autopilot_control(session).follow_default(
        str(carousel.id), carousel_company_key(carousel), user_id
    )


__all__ = [
    "SCAN_INTERVAL_SECONDS",
    "DashboardAutopilotConfig",
    "dashboard_autopilot_pass",
    "follow_studio_default",
]
