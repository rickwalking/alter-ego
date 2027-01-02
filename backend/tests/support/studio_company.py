"""A company created in the studio, the way a person does it: over HTTP."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import uuid4

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import select

from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import UserModel
from tests.support.company_users import admin_headers, signed_in

COMPANIES = "/api/admin/companies"
READ = "/api/invitations/read"
ACCEPT = "/api/invitations/accept"
PASSWORD = "uma-senha-de-teste"

LIMITS: dict[str, object] = {
    "carousels_per_day": 3,
    "carousels_per_month": 40,
    "images_per_day": 10,
    "requests_per_day": 50,
    "people": 3,
    "autopilot": False,
    "paused": False,
}
ANSWERS: dict[str, object] = {
    "name": "Padaria do Zé",
    "handle": "@padaria.do.ze",
    "about": "Pão de fermentação natural feito em casa",
    "audience": "Quem quer começar a fazer pão",
    "speaker": "company",
    "colors": {"main": "#7a2e1d", "accent": "#f0a58a"},
    "insurance": {
        "sells": False,
        "asked_again": False,
        "registration": None,
        "insurer": None,
        "approver_name": None,
        "approver_role": None,
    },
}


@dataclass(frozen=True)
class Made:
    """A company that was set up, with the headers of its first person."""

    key: str
    email: str
    headers: dict[str, str]

    def limits(self) -> str:
        """Where the owner sets its limits."""
        return f"{COMPANIES}/{self.key}/limits"


def new_email() -> str:
    return f"guest-{uuid4().hex[:8]}@example.com"


def no_request_limiter(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test comes from one address, so they would use up each other's calls."""
    monkeypatch.setattr(limiter, "enabled", False)


async def invited(client: AsyncClient, email: str, **limits: object) -> dict[str, str]:
    """The key and the token of a new invitation."""
    body = {"name": "Padaria", "email": email, "limits": {**LIMITS, **limits}}
    answer = await client.post(COMPANIES, json=body, headers=await admin_headers())
    assert answer.status_code == 201, answer.text
    return dict(answer.json())


async def accepted(client: AsyncClient, token: str, **answers: object) -> Response:
    """The answer to the five questions and the password."""
    body = {
        "token": token,
        "answers": {**ANSWERS, **answers},
        "password": PASSWORD,
    }
    return await client.post(ACCEPT, json=body)


async def headers_of(email: str) -> dict[str, str]:
    async with get_session_maker()() as session:
        row = await session.scalar(select(UserModel).where(UserModel.email == email))
        assert row is not None
        return signed_in(row.to_entity())


async def studio_company(client: AsyncClient, **limits: object) -> Made:
    """Invite somebody, with these limits, and set the studio up."""
    email = new_email()
    link = await invited(client, email, **limits)
    answer = await accepted(client, link["token"])
    assert answer.status_code == 201, answer.text
    return Made(link["key"], email, await headers_of(email))


__all__ = [
    "ACCEPT",
    "ANSWERS",
    "COMPANIES",
    "LIMITS",
    "PASSWORD",
    "READ",
    "Made",
    "accepted",
    "headers_of",
    "invited",
    "new_email",
    "no_request_limiter",
    "studio_company",
]
