"""Request and response bodies of the dashboard autopilot."""

from __future__ import annotations

from typing import Self

from pydantic import BaseModel, ConfigDict

from rag_backend.modules.dashboard_autopilot.constants import (
    AutopilotState,
    StopReason,
)
from rag_backend.modules.dashboard_autopilot.domain.models import AutopilotView


class AutopilotSwitch(BaseModel):
    """The switch as it should be, or as it is."""

    model_config = ConfigDict(extra="forbid")

    is_on: bool


class StudioAutopilotResponse(BaseModel):
    """The default of a studio; ``is_allowed`` is false where the owner said no."""

    is_on: bool
    is_allowed: bool


class CarouselAutopilotResponse(BaseModel):
    """What the autopilot of a carousel does now.

    ``reason`` is set while it is stopped; ``detail`` is the score, the phrases or the
    slide numbers behind it. ``owner`` means the owner's own autopilot drives it, so
    there is no switch. ``phase`` and ``phase_status`` are the step this was read at, so
    a page that shows another one knows that it is behind.
    """

    state: AutopilotState
    reason: StopReason | None
    detail: str
    phase: str
    phase_status: str

    @classmethod
    def of(cls, view: AutopilotView) -> Self:
        """The response for ``view``."""
        return cls(
            state=view.state,
            reason=view.reason,
            detail=view.detail,
            phase=view.phase,
            phase_status=view.status,
        )


__all__ = [
    "AutopilotSwitch",
    "CarouselAutopilotResponse",
    "StudioAutopilotResponse",
]
