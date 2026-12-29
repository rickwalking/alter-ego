"""What the owner sees of every company: who is in, what they used and what is left."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.modules.studio_companies.companies import studio_choices
from rag_backend.modules.studio_companies.constants import ALL_COMPANIES
from rag_backend.modules.studio_companies.domain.errors import CompanyUnknownError
from rag_backend.modules.studio_companies.domain.limits import Limits, Period, Used
from rag_backend.modules.studio_companies.infrastructure.rows import (
    created_on,
    invitations,
    people_of,
    store_limits,
    stored_limits,
)
from rag_backend.modules.studio_companies.infrastructure.usage import used_in
from rag_backend.modules.studio_companies.limits import limits_unless_set


@dataclass(frozen=True)
class SeenCompany:
    """One company; ``palette`` is the colors its slides have."""

    key: str
    name: str
    limits: Limits
    used: Mapping[Used, int]
    people: int = 0
    since: datetime | None = None
    palette: tuple[str, ...] = ()


@dataclass(frozen=True)
class WaitingCompany:
    """An invitation nobody used; ``limits`` is what its studio starts with."""

    key: str
    name: str
    email: str
    limits: Limits
    created_at: datetime
    expires_at: datetime


@dataclass(frozen=True)
class Overview:
    """Every company, those that are invited and the ceiling of all."""

    companies: list[SeenCompany]
    together: SeenCompany
    waiting: list[WaitingCompany] = field(default_factory=list)


_SHOWN_COLORS = ("goiaba", "mata", "ceu", "louca")


async def overview(session: AsyncSession) -> Overview:
    """The whole list, in the order the companies came."""
    profiles = (await studio_choices(session))[1:]
    invited = await invitations(session)
    keys = [
        ALL_COMPANIES,
        *(p.key for p in profiles),
        *(i.company_key for i in invited),
    ]
    limits = {
        **{key: limits_unless_set(key) for key in keys},
        **await stored_limits(session, keys),
    }
    used = await used_in(session, Period.at(datetime.now(UTC)), keys)
    people, since = await people_of(session), await created_on(session)

    def _used(key: str) -> dict[Used, int]:
        return {what: used.get((key, what), 0) for what in Used}

    return Overview(
        companies=[
            SeenCompany(
                key=each.key,
                name=each.display_name,
                limits=limits[each.key],
                used=_used(each.key),
                people=people.get(each.key, 0),
                since=since.get(each.key),
                palette=tuple(
                    each.visual.palette[name]
                    for name in _SHOWN_COLORS
                    if name in each.visual.palette
                ),
            )
            for each in profiles
        ],
        together=SeenCompany(
            key=ALL_COMPANIES,
            name="",
            limits=limits[ALL_COMPANIES],
            used=_used(ALL_COMPANIES),
        ),
        waiting=[
            WaitingCompany(
                key=each.company_key,
                name=each.name,
                email=each.email,
                limits=limits[each.company_key],
                created_at=each.created_at,
                expires_at=each.expires_at,
            )
            for each in invited
        ],
    )


async def set_limits(session: AsyncSession, key: str, limits: Limits) -> None:
    """Change what a company may use, from the next request on; the caller commits.

    Raises ``CompanyUnknownError`` for a key that is neither a company, an invited one
    nor all of them together.
    """
    known = {ALL_COMPANIES}
    known |= {profile.key for profile in (await studio_choices(session))[1:]}
    known |= {each.company_key for each in await invitations(session)}
    if key not in known:
        raise CompanyUnknownError
    await store_limits(session, key, limits)


__all__ = ["Overview", "SeenCompany", "WaitingCompany", "overview", "set_limits"]
