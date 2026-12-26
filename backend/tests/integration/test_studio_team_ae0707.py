"""Each studio reads and changes its own team, and no other one.

Gherkin: tests/features/studio_team_ae0707.feature
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from rag_backend.application.services.carousel.content_mode_brief import (
    load_content_mode_brief,
    prompts_of,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.team_notes import NO_NOTES, StudioRole, TeamNotes
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.carousel_repository import (
    PostgresCarouselRepository,
)
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import StudioAgentModel
from rag_backend.modules.business_profile import company_chosen, stamp_chosen_profile
from rag_backend.modules.studio_team import carousel_notes
from rag_backend.modules.studio_team.bootstrap import studio_team
from rag_backend.modules.studio_team.domain.models import StudioAgent
from tests.integration.pg_schema_support import isolated_schema, requires_postgres
from tests.support.company_users import (
    admin_headers,
    company_user,
    signed_in,
)
from tests.support.new_company import NEW_COMPANY, add_new_company
from tests.support.served_companies import TEST_COMPANY

pytestmark = pytest.mark.integration

_TEAM = "/api/studio-team"
_WRITER = f"{_TEAM}/writing"
_DEFAULTS = ["Zaya", "Tomás", "Lia", "Davi", "Lauren", "Lohan"]
_SHORT = "Frases curtas."


@pytest.fixture
def companies(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[None]:
    """The personal studio, a company it serves and one made up for the test."""
    add_new_company(monkeypatch, tmp_path)
    monkeypatch.setenv("BUSINESS_PROFILE_TENANTS", f"{TEST_COMPANY},{NEW_COMPANY}")
    get_settings.cache_clear()
    yield
    monkeypatch.undo()
    get_settings.cache_clear()


async def _names(client: AsyncClient, headers: dict[str, str]) -> list[str]:
    listed = await client.get(_TEAM, headers=headers)
    assert listed.status_code == 200, listed.text
    return [member["name"] for member in listed.json()]


async def _rows() -> int:
    async with get_session_maker()() as session:
        return await session.scalar(select(func.count(StudioAgentModel.role))) or 0


# Scenario: A studio that changed nothing has the default team
# Scenario: A company added later has the same team
async def test_every_studio_starts_with_the_default_team(
    client: AsyncClient, companies: None
) -> None:
    for headers in (
        await admin_headers(),
        signed_in(await company_user()),
        signed_in(await company_user(NEW_COMPANY)),
    ):
        assert await _names(client, headers) == _DEFAULTS
    assert await _rows() == 0


# Scenario: A renamed agent stays inside its company
# Scenario: A company added later has the same team
async def test_a_new_name_and_text_stay_in_their_studio(
    client: AsyncClient, companies: None
) -> None:
    owner = await admin_headers()
    other = signed_in(await company_user())
    added = signed_in(await company_user(NEW_COMPANY))
    body = {"name": "Bia", "way_of_working": _SHORT}
    saved = await client.put(_WRITER, json=body, headers=added)
    assert saved.status_code == 200, saved.text
    assert saved.json() == {
        "role": "writing",
        "name": "Bia",
        "default_name": "Lia",
        "way_of_working": _SHORT,
        "takes_instructions": True,
    }

    assert (await _names(client, added))[2] == "Bia"
    colleague = signed_in(await company_user(NEW_COMPANY))
    assert (await _names(client, colleague))[2] == "Bia"
    assert await _names(client, other) == _DEFAULTS
    assert await _names(client, owner) == _DEFAULTS

    async with get_session_maker()() as session:
        written = {
            key: (await carousel_notes(session, _carousel(key))).writing
            for key in (None, TEST_COMPANY, NEW_COMPANY)
        }
    assert written == {None: "", TEST_COMPANY: "", NEW_COMPANY: _SHORT}


def _carousel(company: str | None) -> CarouselProject:
    return CarouselProject(
        topic="t", audience="a", niche="n", business_profile_key=company
    )


# Scenario: A renamed agent stays inside its company
async def test_the_owners_team_is_not_the_companys(
    client: AsyncClient, companies: None
) -> None:
    owner = await admin_headers()
    await client.put(_WRITER, json={"name": "Rosa"}, headers=owner)
    assert (await _names(client, owner))[2] == "Rosa"
    assert await _names(client, signed_in(await company_user())) == _DEFAULTS


# Scenario: Too long a text is refused
async def test_a_long_text_leaves_the_earlier_one(client: AsyncClient) -> None:
    client.headers.update(await admin_headers())
    await client.put(_WRITER, json={"name": "Lia", "way_of_working": _SHORT})
    long = {"name": "Bia", "way_of_working": "w" * 501}
    assert (await client.put(_WRITER, json=long)).status_code == 422
    writer = (await client.get(_TEAM)).json()[2]
    assert (writer["name"], writer["way_of_working"]) == ("Lia", _SHORT)


# Scenario: The autopilot takes a name only
async def test_the_autopilot_is_renamed_and_not_told(client: AsyncClient) -> None:
    client.headers.update(await admin_headers())
    url = f"{_TEAM}/autopilot"
    told = await client.put(url, json={"name": "Rui", "way_of_working": "Faster"})
    assert told.status_code == 422
    assert "studio_agent_takes_no_instructions" in told.text
    assert (await _names(client, {}))[5] == "Lohan"
    assert (await client.put(url, json={"name": "Rui"})).status_code == 200
    assert (await _names(client, {}))[5] == "Rui"


# Scenario: Going back to the default
async def test_the_default_name_removes_the_row(client: AsyncClient) -> None:
    client.headers.update(await admin_headers())
    await client.put(_WRITER, json={"name": "Bia"})
    await client.put(_WRITER, json={"name": "Ana"})
    assert await _rows() == 1
    await client.put(_WRITER, json={"name": "Lia"})
    assert await _rows() == 0


# Scenario: Nobody signed in
async def test_the_team_needs_a_signed_in_user(client: AsyncClient) -> None:
    nobody = {"Authorization": ""}
    assert (await client.get(_TEAM, headers=nobody)).status_code == 401
    refused = await client.put(_WRITER, json={"name": "Bia"}, headers=nobody)
    assert refused.status_code == 401
    assert await _rows() == 0


# Scenario: A renamed agent stays inside its company
@requires_postgres
async def test_the_last_of_two_saves_wins_on_postgres() -> None:
    async with (
        isolated_schema([StudioAgentModel.__tablename__]) as engine,
        async_sessionmaker(engine, class_=AsyncSession)() as session,
    ):
        for name in ("Bia", "Ana"):
            agent = StudioAgent(role=StudioRole.WRITING, name=name)
            await studio_team(session, NEW_COMPANY).change(agent)
        await session.commit()
        members = await studio_team(session, NEW_COMPANY).members()
        others = await studio_team(session, TEST_COMPANY).members()
        assert (members[2].name, others[2].name) == ("Ana", "Lia")
        assert await studio_team(session, TEST_COMPANY).notes() == NO_NOTES


async def _stamped(company: str | None) -> str:
    """A stored carousel made while working as ``company``."""
    mode = "educational" if company else "pov"
    project = CarouselProject(topic="t", audience="a", niche="n", content_mode=mode)
    with company_chosen(company):
        stamp_chosen_profile(project)
    async with get_session_maker()() as session:
        await PostgresCarouselRepository(session).create_project(project)
        await session.commit()
    return str(project.id)


# Scenario: How an agent works reaches its step
async def test_every_step_of_a_carousel_reads_its_companys_team(
    client: AsyncClient, companies: None
) -> None:
    added = signed_in(await company_user(NEW_COMPANY))
    ids = [await _stamped(key) for key in (None, NEW_COMPANY, TEST_COMPANY)]
    body = {"name": "Lia", "way_of_working": _SHORT}
    assert (await client.put(_WRITER, json=body, headers=added)).is_success
    async with get_session_maker()() as session:
        briefs = [await load_content_mode_brief(session, found) for found in ids]
    told = [prompts_of(brief).notes for brief in briefs]
    assert told == [NO_NOTES, TeamNotes(writing=_SHORT), NO_NOTES]
