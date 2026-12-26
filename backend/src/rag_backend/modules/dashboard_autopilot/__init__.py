"""The autopilot of a carousel, run from the dashboard.

Other modules import from here only.
"""

from rag_backend.modules.dashboard_autopilot.public import (
    SCAN_INTERVAL_SECONDS,
    DashboardAutopilotConfig,
    dashboard_autopilot_pass,
    follow_studio_default,
)

__all__ = [
    "SCAN_INTERVAL_SECONDS",
    "DashboardAutopilotConfig",
    "dashboard_autopilot_pass",
    "follow_studio_default",
]
