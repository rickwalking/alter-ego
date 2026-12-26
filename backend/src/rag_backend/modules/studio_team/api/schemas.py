"""Request and response bodies of the studio team."""

from __future__ import annotations

from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, StringConstraints

from rag_backend.domain.models.team_notes import StudioRole
from rag_backend.modules.studio_team.constants import (
    DEFAULT_NAMES,
    NAME_MAX_CHARS,
    WAY_OF_WORKING_MAX_CHARS,
)
from rag_backend.modules.studio_team.domain.models import StudioAgent

_ONE_LINE = r"^[^\x00-\x1f\x7f\u2028\u2029]+$"
_NO_CONTROL = r"^[^\x00-\x08\x0b\x0c\x0e-\x1f\x7f]*$"

AgentName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=NAME_MAX_CHARS,
        pattern=_ONE_LINE,
    ),
]
WayOfWorking = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        max_length=WAY_OF_WORKING_MAX_CHARS,
        pattern=_NO_CONTROL,
    ),
]


class StudioAgentUpdate(BaseModel):
    """The member as it should be from now on."""

    model_config = ConfigDict(extra="forbid")

    name: AgentName
    way_of_working: WayOfWorking = ""


class StudioAgentResponse(BaseModel):
    """One member; ``default_name`` is who it was before any change."""

    role: StudioRole
    name: str
    default_name: str
    way_of_working: str
    takes_instructions: bool

    @classmethod
    def of(cls, agent: StudioAgent) -> Self:
        """The response for ``agent``."""
        return cls(
            role=agent.role,
            name=agent.name,
            default_name=DEFAULT_NAMES[agent.role],
            way_of_working=agent.way_of_working,
            takes_instructions=agent.takes_instructions,
        )


__all__ = ["StudioAgentResponse", "StudioAgentUpdate"]
