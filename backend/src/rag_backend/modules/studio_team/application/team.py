"""The six members of one studio: the defaults, with what the studio changed."""

from __future__ import annotations

from dataclasses import dataclass

from rag_backend.domain.models.team_notes import StudioRole, TeamNotes
from rag_backend.modules.studio_team.constants import DEFAULT_NAMES
from rag_backend.modules.studio_team.domain.models import (
    ChangedAgents,
    StudioAgent,
    default_agent,
)


@dataclass(frozen=True)
class StudioTeam:
    """One studio's team. The caller commits."""

    changed: ChangedAgents

    async def members(self) -> list[StudioAgent]:
        """All six, in the order of the steps."""
        stored = {agent.role: agent for agent in await self.changed.all()}
        return [stored.get(role) or default_agent(role) for role in DEFAULT_NAMES]

    async def change(self, agent: StudioAgent) -> None:
        """Keep the member; one equal to the default needs no row."""
        if agent.is_default:
            await self.changed.remove(agent.role)
            return
        await self.changed.put(agent)

    async def notes(self) -> TeamNotes:
        """How each step should be done, for its prompts."""
        ways = {agent.role: agent.way_of_working for agent in await self.changed.all()}
        return TeamNotes(
            research=ways.get(StudioRole.RESEARCH, ""),
            story=ways.get(StudioRole.STORY, ""),
            writing=ways.get(StudioRole.WRITING, ""),
            design=ways.get(StudioRole.DESIGN, ""),
            review=ways.get(StudioRole.REVIEW, ""),
        )


__all__ = ["StudioTeam"]
