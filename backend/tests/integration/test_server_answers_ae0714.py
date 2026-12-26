"""Odd requests against the whole app.

Gherkin: tests/features/server_answers_ae0714.feature
"""

from __future__ import annotations

from collections.abc import Iterator
from uuid import uuid4

import pytest
from httpx import AsyncClient

from rag_backend.domain.models import UserRole
from rag_backend.infrastructure.config.settings import get_settings
from tests.integration.conftest import create_test_user
from tests.support.company_users import (
    admin_headers,
    company_user,
    signed_in,
    stored_carousel,
)
from tests.support.served_companies import TEST_COMPANY

pytestmark = pytest.mark.integration

_CAROUSELS = "/api/carousels"
_REVIEW = "/api/notifications/assign-review"


@pytest.fixture(autouse=True)
def companies(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """The personal deployment, which also serves the test company."""
    monkeypatch.setenv("BUSINESS_PROFILE_TENANTS", TEST_COMPANY)
    get_settings.cache_clear()
    yield
    monkeypatch.undo()
    get_settings.cache_clear()


# Scenario: Text that cannot be stored is refused
@pytest.mark.parametrize("odd", ["\\ud83d", "\\u0000"])
async def test_a_new_carousel_with_odd_text(client: AsyncClient, odd: str) -> None:
    client.headers.update(await admin_headers())
    body = f'{{"topic": "Um tema {odd}", "audience": "a", "niche": "n"}}'
    answer = await client.post(
        _CAROUSELS, content=body, headers={"Content-Type": "application/json"}
    )
    assert answer.status_code == 422, answer.text
    assert answer.json()["code"] == "text_not_storable"


# Scenario: Text that cannot be stored is refused
async def test_a_null_in_a_filter(client: AsyncClient) -> None:
    client.headers.update(await admin_headers())
    answer = await client.get("/api/blog-posts?status=%00")
    assert answer.status_code == 422, answer.text


# Scenario: Another company's carousel answers like an unknown id
@pytest.mark.parametrize("company", [None, "seguros-de-vida"])
async def test_another_companys_carousel_looks_unknown(
    client: AsyncClient, company: str | None
) -> None:
    member = await company_user()
    owner = await create_test_user("owner@integration.test", UserRole.ADMIN)
    other, unknown = await stored_carousel(company, owner), str(uuid4())
    client.headers.update(signed_in(member))
    for path in ("workflow/state", "autopilot", "editor"):
        answers = [
            await client.get(f"{_CAROUSELS}/{one}/{path}") for one in (other, unknown)
        ]
        assert {each.status_code for each in answers} == {404}, path
        assert answers[0].json() == answers[1].json(), path
    body = {"content_type": "carousel", "title": "t", "reviewer_id": str(member.id)}
    asked = [
        await client.post(_REVIEW, json={**body, "content_id": one})
        for one in (other, unknown)
    ]
    assert {each.status_code for each in asked} == {404}
    assert asked[0].json() == asked[1].json()
