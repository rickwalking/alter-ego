"""Names shared by the studio team module."""

from __future__ import annotations

from rag_backend.domain.models.team_notes import StudioRole

DEFAULT_NAMES: dict[StudioRole, str] = {
    StudioRole.RESEARCH: "Zaya",
    StudioRole.STORY: "Tomás",
    StudioRole.WRITING: "Lia",
    StudioRole.DESIGN: "Davi",
    StudioRole.REVIEW: "Lauren",
    StudioRole.AUTOPILOT: "Lohan",
}
"""The team of a studio that changed nothing, in the order of the steps."""

NAME_MAX_CHARS = 40
WAY_OF_WORKING_MAX_CHARS = 500

STUDIO_TEAM_TAG = "studio-team"
PATH_STUDIO_TEAM = "/studio-team"
PATH_STUDIO_TEAM_ROLE = "/studio-team/{role}"

ERR_TAKES_NO_INSTRUCTIONS = "studio_agent_takes_no_instructions"

__all__ = [
    "DEFAULT_NAMES",
    "ERR_TAKES_NO_INSTRUCTIONS",
    "NAME_MAX_CHARS",
    "PATH_STUDIO_TEAM",
    "PATH_STUDIO_TEAM_ROLE",
    "STUDIO_TEAM_TAG",
    "WAY_OF_WORKING_MAX_CHARS",
]
