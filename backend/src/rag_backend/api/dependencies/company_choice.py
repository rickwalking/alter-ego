"""Bind the company a request works as.

A company's own user always works as that company, and reaches only the paths in
``MEMBER_PATHS``: a new path stays closed to them until it is added there. Every
carousel named in the path must be the company's, whatever the route checks itself.

An administrator's choice comes in a cookie the browser writes, so nothing in it is
trusted. Only an administrator may use one, and only for a company this deployment
serves. A caller without a valid session gets the usual answer, because a cookie
outlives a sign-out.

The choice reaches the company studio's paths only. The owner's own material is
refused in a company, and every other path ignores the choice.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from uuid import UUID

from fastapi import HTTPException, status
from fastapi.requests import HTTPConnection

from rag_backend.api.constants import ERR_CAROUSEL_NOT_FOUND
from rag_backend.api.dependencies.auth import user_of_session
from rag_backend.api.middleware.auth import session_payload
from rag_backend.domain.constants import JWT_CLAIM_COMPANY
from rag_backend.domain.models.user import UserRole
from rag_backend.modules.business_profile import (
    COOKIE_CHOSEN_COMPANY,
    CompanyChoiceError,
    NotInCompanyError,
    company_chosen,
    company_member,
    names_hidden_carousel,
    serves_companies,
)
from rag_backend.modules.studio_companies import (
    OpenCompany,
    open_for_admin,
    open_for_member,
)

COMPANY_PATHS: tuple[str, ...] = (
    "/api/admin/carousels",
    "/api/business-profile",
    "/api/carousels",
    "/api/content",
    "/api/notifications",
    "/api/projects",
    "/api/studio-team",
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

ACCOUNT_PATH = "/api/auth"
"""Sign-in and the caller's own account, which every user has."""

MEMBER_PATHS: tuple[str, ...] = tuple(
    path for path in COMPANY_PATHS if not path.startswith("/api/admin/")
)
"""All that a company's own user reaches besides the account."""

CHOICES_PATH = "/api/business-profile/choices"
"""Lists the companies, so it answers whatever the cookie says."""


def _under(path: str, prefixes: tuple[str, ...]) -> bool:
    return any(path == one or path.startswith(f"{one}/") for one in prefixes)


async def _company(connection: HTTPConnection, key: str) -> OpenCompany | None:
    """The company to work as; None for the deployment's own profile."""
    user = await user_of_session(connection)
    if user is None:
        return None
    if user.role != UserRole.ADMIN:
        raise CompanyChoiceError
    company = await open_for_admin(key)
    if company is not None and _under(connection.url.path, OWNER_PATHS):
        raise NotInCompanyError
    return company


def _member_reaches(path: str) -> bool:
    """Whether a company's own user has the path at all."""
    closed = path == CHOICES_PATH or _under(path, OWNER_PATHS)
    return not closed and _under(path, MEMBER_PATHS)


def _ids_in(path: str) -> list[str]:
    """Every id the path names, in the form it is stored."""
    found = []
    for part in path.split("/"):
        try:
            found.append(str(UUID(part)))
        except ValueError:
            continue
    return found


async def _refuse_other_carousels(path: str) -> None:
    """404, like an unknown id, for a carousel that is not the bound company's."""
    ids = _ids_in(path)
    if ids and await names_hidden_carousel(ids):
        raise HTTPException(status.HTTP_404_NOT_FOUND, ERR_CAROUSEL_NOT_FOUND)


async def _member_company(connection: HTTPConnection) -> str | None:
    """The company of the caller, when the caller is a company's own user."""
    payload = session_payload(connection)
    if payload is None or JWT_CLAIM_COMPANY not in payload:
        return None
    user = await user_of_session(connection)
    return None if user is None else user.company_key


async def bind_company(connection: HTTPConnection) -> AsyncIterator[None]:
    """Work as the caller's company, or the chosen one, for the request."""
    path = connection.url.path
    member = await _member_company(connection)
    if member is not None and not _under(path, (ACCOUNT_PATH,)):
        company = await open_for_member(member)
        with company_member(company.key, company.profile):
            if not _member_reaches(path):
                raise NotInCompanyError
            await _refuse_other_carousels(path)
            yield
        return
    key = connection.cookies.get(COOKIE_CHOSEN_COMPANY)
    reached = path != CHOICES_PATH and _under(path, COMPANY_PATHS + OWNER_PATHS)
    if not key or not reached or not serves_companies():
        yield
        return
    chosen = await _company(connection, key)
    if chosen is None:
        yield
        return
    with company_chosen(chosen.key, chosen.profile):
        yield


__all__ = [
    "CHOICES_PATH",
    "COMPANY_PATHS",
    "MEMBER_PATHS",
    "OWNER_PATHS",
    "bind_company",
]
