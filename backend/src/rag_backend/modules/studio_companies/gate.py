"""Open the company of a request before the request has a session of its own.

A stream keeps its request open, so what is read here uses a session that ends at once.
"""

from __future__ import annotations

from rag_backend.modules.studio_companies.companies import (
    OpenCompany,
    chosen_by_admin,
    company_of_member,
)


async def open_for_admin(key: str) -> OpenCompany | None:
    """The company an administrator chose; None for the deployment's own profile."""
    from rag_backend.infrastructure.database.config import get_session_maker

    async with get_session_maker()() as session:
        return await chosen_by_admin(session, key)


async def open_for_member(key: str) -> OpenCompany:
    """The company of one of its own people, unless it is paused."""
    from rag_backend.infrastructure.database.config import get_session_maker

    async with get_session_maker()() as session:
        return await company_of_member(session, key)


__all__ = ["open_for_admin", "open_for_member"]
