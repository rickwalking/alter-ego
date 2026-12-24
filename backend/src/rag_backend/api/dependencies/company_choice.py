"""Bind the company an administrator chose in the dashboard to the request.

The choice comes in a cookie the browser writes, so nothing in it is trusted. Only an
administrator may use one, and only for a company this deployment serves. A caller
without a valid session gets the usual answer, because a cookie outlives a sign-out.

The choice reaches the company studio's paths only. The owner's own material is
refused in a company, and every other path ignores the choice.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

from fastapi.requests import HTTPConnection

from rag_backend.api.dependencies.auth import user_of_session
from rag_backend.domain.models.user import UserRole
from rag_backend.modules.business_profile import (
    COOKIE_CHOSEN_COMPANY,
    CompanyChoiceError,
    NotInCompanyError,
    checked_choice,
    company_chosen,
    serves_companies,
)

COMPANY_PATHS: tuple[str, ...] = (
    "/api/admin/carousels",
    "/api/business-profile",
    "/api/carousels",
    "/api/content",
    "/api/notifications",
    "/api/projects",
    "/api/workflow-audit",
    "/api/workflow-board",
)
"""What the company studio uses, each with the paths under it."""

OWNER_PATHS: tuple[str, ...] = (
    "/api/carousels/cover-prompt-ideas",
    "/api/carousels/creator-assets",
    "/api/content-calendar",
    "/api/documents",
    "/api/editorial-analytics",
    "/api/generation-runs",
    "/api/knowledge",
    "/api/palettes",
    "/api/personas",
    "/api/rubrics",
    "/api/search",
)
"""The owner's material and screens, which a company does not have."""

CHOICES_PATH = "/api/business-profile/choices"
"""Lists the companies, so it answers whatever the cookie says."""


def _under(path: str, prefixes: tuple[str, ...]) -> bool:
    return any(path == one or path.startswith(f"{one}/") for one in prefixes)


async def _company(connection: HTTPConnection, key: str) -> str | None:
    """The company to work as; None for the deployment's own profile."""
    user = await user_of_session(connection)
    if user is None:
        return None
    if user.role != UserRole.ADMIN:
        raise CompanyChoiceError
    company = checked_choice(key)
    if company is not None and _under(connection.url.path, OWNER_PATHS):
        raise NotInCompanyError
    return company


async def bind_chosen_company(connection: HTTPConnection) -> AsyncIterator[None]:
    """Work as the chosen company while the request is answered."""
    path = connection.url.path
    key = connection.cookies.get(COOKIE_CHOSEN_COMPANY)
    reached = path != CHOICES_PATH and _under(path, COMPANY_PATHS + OWNER_PATHS)
    if not key or not reached or not serves_companies():
        yield
        return
    with company_chosen(await _company(connection, key)):
        yield


__all__ = ["CHOICES_PATH", "COMPANY_PATHS", "OWNER_PATHS", "bind_chosen_company"]
