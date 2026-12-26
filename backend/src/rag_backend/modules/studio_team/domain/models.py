"""One member of a studio's team, and where the changed ones are kept."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from rag_backend.domain.models.team_notes import StudioRole
from rag_backend.modules.studio_team.constants import (
    DEFAULT_NAMES,
    ERR_TAKES_NO_INSTRUCTIONS,
)


class TakesNoInstructionsError(ValueError):
    """The role writes nothing, so a way of working would change nothing."""

    def __init__(self) -> None:
        super().__init__(ERR_TAKES_NO_INSTRUCTIONS)


@dataclass(frozen=True, kw_only=True)
class StudioAgent:
    """Who does one step, and how the studio asked for it to be done."""

    role: StudioRole
    name: str
    way_of_working: str = ""

    def __post_init__(self) -> None:
        """Refuse a way of working nobody would read."""
        if self.way_of_working and not self.takes_instructions:
            raise TakesNoInstructionsError

    @property
    def takes_instructions(self) -> bool:
        """Whether a way of working reaches a prompt of this role."""
        return self.role is not StudioRole.AUTOPILOT

    @property
    def is_default(self) -> bool:
        """Whether the studio changed nothing about this member."""
        return self == default_agent(self.role)


def default_agent(role: StudioRole) -> StudioAgent:
    """The member of a studio that changed nothing."""
    return StudioAgent(role=role, name=DEFAULT_NAMES[role])


class ChangedAgents(Protocol):
    """The members one studio changed."""

    async def all(self) -> list[StudioAgent]:
        """Every changed member, in any order."""
        ...

    async def put(self, agent: StudioAgent) -> None:
        """Store the member in place of the earlier one."""
        ...

    async def remove(self, role: StudioRole) -> None:
        """Go back to the default member."""
        ...


__all__ = [
    "ChangedAgents",
    "StudioAgent",
    "TakesNoInstructionsError",
    "default_agent",
]
