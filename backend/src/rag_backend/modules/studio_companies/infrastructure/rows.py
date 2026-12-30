"""Read and write the companies, their limits and their people.

The ORM is imported lazily: the facade loads while the ORM registry is initialising.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.modules.business_profile import BusinessProfile
from rag_backend.modules.studio_companies.domain.answers import StudioAnswers
from rag_backend.modules.studio_companies.domain.limits import Limits
from rag_backend.modules.studio_companies.domain.profile import studio_profile

if TYPE_CHECKING:
    from rag_backend.infrastructure.database.models import (
        CompanyInvitationModel,
        CompanyLimitsModel,
        StudioCompanyModel,
    )


async def stored_company(session: AsyncSession, key: str) -> StudioCompanyModel | None:
    """The row of a company created in the studio."""
    from rag_backend.infrastructure.database.models import StudioCompanyModel

    return await session.get(StudioCompanyModel, key)


def answers_of(row: StudioCompanyModel) -> StudioAnswers:
    """The stored answers, checked again."""
    return StudioAnswers.model_validate(row.answers)


async def stored_profiles(session: AsyncSession) -> list[BusinessProfile]:
    """The profile of every company created in the studio, the oldest first."""
    from rag_backend.infrastructure.database.models import StudioCompanyModel as Row

    rows = await session.scalars(select(Row).order_by(Row.created_at, Row.company_key))
    return [studio_profile(row.company_key, answers_of(row)) for row in rows]


async def created_on(session: AsyncSession) -> dict[str, datetime]:
    """When each company created in the studio was set up."""
    from rag_backend.infrastructure.database.models import StudioCompanyModel as Row

    rows = await session.execute(select(Row.company_key, Row.created_at))
    return dict(rows.tuples().all())


def limits_of(row: CompanyLimitsModel) -> Limits:
    """The stored limits."""
    return Limits(**{name: getattr(row, name) for name in Limits.model_fields})


async def stored_limits(
    session: AsyncSession, keys: Sequence[str]
) -> dict[str, Limits]:
    """The limits somebody set, by company."""
    from rag_backend.infrastructure.database.models import CompanyLimitsModel as Row

    rows = await session.scalars(select(Row).where(Row.company_key.in_(keys)))
    return {row.company_key: limits_of(row) for row in rows}


async def store_limits(session: AsyncSession, key: str, limits: Limits) -> None:
    """Set the limits of a company; the caller commits."""
    from rag_backend.infrastructure.database.models import CompanyLimitsModel as Row

    await session.merge(Row(company_key=key, **limits.model_dump()))
    await session.flush()


async def people_of(session: AsyncSession) -> dict[str, int]:
    """How many people each company has."""
    from rag_backend.infrastructure.database.models import UserCompanyModel as Row

    rows = await session.execute(
        select(Row.company_key, func.count()).group_by(Row.company_key)
    )
    return dict(rows.tuples().all())


async def invitations(session: AsyncSession) -> list[CompanyInvitationModel]:
    """The invitations nobody used yet, the oldest first."""
    from rag_backend.infrastructure.database.models import CompanyInvitationModel as Row

    rows = await session.scalars(
        select(Row).where(Row.used_at.is_(None)).order_by(Row.created_at)
    )
    return list(rows)


__all__ = [
    "answers_of",
    "created_on",
    "invitations",
    "limits_of",
    "people_of",
    "store_limits",
    "stored_company",
    "stored_limits",
    "stored_profiles",
]
