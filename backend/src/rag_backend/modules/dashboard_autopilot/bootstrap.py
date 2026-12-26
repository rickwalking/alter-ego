"""Composition root of the dashboard autopilot module."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.modules.dashboard_autopilot.application.control import (
    AutopilotControl,
)
from rag_backend.modules.dashboard_autopilot.infrastructure.carousels import (
    SqlCarousels,
)
from rag_backend.modules.dashboard_autopilot.infrastructure.desk import utc_now
from rag_backend.modules.dashboard_autopilot.infrastructure.switch_rows import (
    SqlStudioDefaults,
    SqlSwitchRows,
)


def autopilot_control(session: AsyncSession) -> AutopilotControl:
    """The switches on the caller's session."""
    return AutopilotControl(
        switches=SqlSwitchRows(session, utc_now),
        carousels=SqlCarousels(session),
        defaults=SqlStudioDefaults(session, utc_now),
    )


__all__ = ["autopilot_control"]
