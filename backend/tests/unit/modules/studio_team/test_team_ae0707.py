"""The six members of a studio and what each one is told.

Gherkin: tests/features/studio_team_ae0707.feature
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pytest
from pydantic import ValidationError

from rag_backend.domain.models.team_notes import NO_NOTES, StudioRole, TeamNotes
from rag_backend.modules.studio_team.api.schemas import StudioAgentUpdate
from rag_backend.modules.studio_team.application.team import StudioTeam
from rag_backend.modules.studio_team.constants import (
    NAME_MAX_CHARS,
    WAY_OF_WORKING_MAX_CHARS,
)
from rag_backend.modules.studio_team.domain.models import (
    StudioAgent,
    TakesNoInstructionsError,
)

pytestmark = pytest.mark.unit


@dataclass
class _Kept:
    rows: dict[StudioRole, StudioAgent] = field(default_factory=dict)

    async def all(self) -> list[StudioAgent]:
        return list(self.rows.values())

    async def put(self, agent: StudioAgent) -> None:
        self.rows[agent.role] = agent

    async def remove(self, role: StudioRole) -> None:
        self.rows.pop(role, None)


# Scenario: A studio that changed nothing has the default team
async def test_the_default_team_in_the_order_of_the_steps() -> None:
    team = StudioTeam(_Kept())
    assert [(m.role.value, m.name) for m in await team.members()] == [
        ("research", "Zaya"),
        ("story", "Tomás"),
        ("writing", "Lia"),
        ("design", "Davi"),
        ("review", "Lauren"),
        ("autopilot", "Lohan"),
    ]
    assert await team.notes() == NO_NOTES


# Scenario: Going back to the default
async def test_the_default_member_needs_no_row() -> None:
    kept = _Kept()
    team = StudioTeam(kept)
    await team.change(StudioAgent(role=StudioRole.WRITING, name="Bia"))
    assert [m.name for m in await team.members()][2] == "Bia"
    await team.change(StudioAgent(role=StudioRole.WRITING, name="Lia"))
    assert kept.rows == {}


# Scenario: How an agent works reaches its step
async def test_each_text_is_kept_for_its_own_step() -> None:
    team = StudioTeam(_Kept())
    told = [role for role in StudioRole if role is not StudioRole.AUTOPILOT]
    for role in told:
        await team.change(
            StudioAgent(role=role, name="Ana", way_of_working=f"do {role.value}")
        )
    assert await team.notes() == TeamNotes(
        research="do research",
        story="do story",
        writing="do writing",
        design="do design",
        review="do review",
    )


# Scenario: The autopilot takes a name only
def test_the_autopilot_is_told_nothing() -> None:
    assert not StudioAgent(role=StudioRole.AUTOPILOT, name="Rui").takes_instructions
    with pytest.raises(TakesNoInstructionsError):
        StudioAgent(role=StudioRole.AUTOPILOT, name="Rui", way_of_working="Faster")


# Scenario: Too long a text is refused
def test_the_limits_are_exact() -> None:
    kept = StudioAgentUpdate(
        name=f" {'n' * NAME_MAX_CHARS} ",
        way_of_working="w" * WAY_OF_WORKING_MAX_CHARS,
    )
    assert kept.name == "n" * NAME_MAX_CHARS
    assert StudioAgentUpdate(name="Ana", way_of_working="a\nb").way_of_working == "a\nb"


@pytest.mark.parametrize(
    "body",
    [
        {"name": "n" * (NAME_MAX_CHARS + 1)},
        {"name": "Ana", "way_of_working": "w" * (WAY_OF_WORKING_MAX_CHARS + 1)},
        {"name": "  "},
        {"name": "Ana\nBia"},
        {"name": "Ana", "way_of_working": "a\x00b"},
        {"name": "Ana", "company_key": "other"},
        {},
    ],
)
def test_a_wrong_body_is_refused(body: dict[str, str]) -> None:
    with pytest.raises(ValidationError):
        StudioAgentUpdate.model_validate(body)
