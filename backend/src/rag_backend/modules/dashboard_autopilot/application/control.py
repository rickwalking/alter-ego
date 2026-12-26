"""Turn the autopilot of a carousel on and off, and the default of a studio."""

from __future__ import annotations

from dataclasses import dataclass, replace

from rag_backend.modules.dashboard_autopilot.application.ports import (
    Carousels,
    StudioDefaults,
    SwitchRows,
)
from rag_backend.modules.dashboard_autopilot.constants import AutopilotState
from rag_backend.modules.dashboard_autopilot.domain.models import (
    AutopilotView,
    OwnerAutopilotError,
    Turn,
    view_of,
)


@dataclass(frozen=True)
class AutopilotControl:
    """The switches, on the caller's session. The caller commits."""

    switches: SwitchRows
    carousels: Carousels
    defaults: StudioDefaults

    async def view(self, project_id: str) -> AutopilotView | None:
        """What the switch shows, or None when the carousel is gone."""
        step = await self.carousels.step(project_id)
        if step is None:
            return None
        if await self.carousels.is_owners(project_id):
            shown = AutopilotView(state=AutopilotState.OWNER)
        else:
            shown = view_of(await self.switches.read(project_id), step)
        return replace(shown, phase=step.mark.phase, status=step.status)

    async def turn(self, project_id: str, turn: Turn) -> None:
        """Set the switch; a step that runs now ends either way."""
        if await self.carousels.is_owners(project_id):
            raise OwnerAutopilotError
        await self.switches.turn(project_id, turn)

    async def follow_default(
        self, project_id: str, company_key: str, user_id: str
    ) -> None:
        """Turn it on for a new carousel when its studio asked for that."""
        if await self.defaults.is_on(company_key):
            await self.switches.turn(project_id, Turn(is_on=True, user_id=user_id))


__all__ = ["AutopilotControl"]
