"""A carousel created from the chat gets the company's persona.

Gherkin: tests/features/profile_starter_kit.feature
"""

from __future__ import annotations

from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from rag_backend.application.tools.carousel.access import CarouselToolAccessContext
from rag_backend.application.tools.carousel.generate_carousel import (
    build_generate_carousel_tool,
)

_REQUEST = {"topic": "Topic", "audience": "Audience", "niche": "Niche"}


# Scenario: A company carousel without a chosen persona
@pytest.mark.parametrize("found", ["persona-company", None])
async def test_a_chat_carousel_gets_the_company_persona(found: str | None) -> None:
    repo = AsyncMock()
    repo.create_project = AsyncMock(side_effect=lambda project: project)
    access = CarouselToolAccessContext(
        owner_user_id=str(uuid4()), default_persona_id=AsyncMock(return_value=found)
    )
    await build_generate_carousel_tool(repo, access).ainvoke(_REQUEST)
    assert repo.create_project.call_args.args[0].persona_id == found
