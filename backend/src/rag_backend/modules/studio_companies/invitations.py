"""Invite one person to set up a studio of their own.

The link holds a random token that is shown once; only its hash is stored. There is no
sender of messages here: the owner copies the link and sends it.
"""

from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.modules.business_profile import new_studio_key
from rag_backend.modules.studio_companies.constants import INVITATION_LIFETIME
from rag_backend.modules.studio_companies.domain.answers import StudioAnswers
from rag_backend.modules.studio_companies.domain.errors import (
    CompanyEnteredError,
    CompanyUnknownError,
    InvitationNotValidError,
)
from rag_backend.modules.studio_companies.domain.limits import Limits
from rag_backend.modules.studio_companies.domain.profile import ensure_answer_fits
from rag_backend.modules.studio_companies.infrastructure.rows import store_limits

if TYPE_CHECKING:
    from rag_backend.infrastructure.database.models import CompanyInvitationModel

_TOKEN_BYTES = 32


@dataclass(frozen=True)
class Invited:
    """Who is invited, by whom, and to what."""

    name: str
    email: str
    invited_by: str
    limits: Limits


@dataclass(frozen=True)
class NewLink:
    """The link's token, shown this once."""

    company_key: str
    token: str
    expires_at: datetime


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _fresh(key: str) -> NewLink:
    token = secrets.token_urlsafe(_TOKEN_BYTES)
    return NewLink(key, token, datetime.now(UTC) + INVITATION_LIFETIME)


async def invite(session: AsyncSession, invited: Invited) -> NewLink:
    """Keep an invitation and the limits its studio starts with; the caller commits."""
    from rag_backend.infrastructure.database.models import CompanyInvitationModel

    link = _fresh(new_studio_key())
    session.add(
        CompanyInvitationModel(
            company_key=link.company_key,
            name=invited.name,
            email=invited.email,
            invited_by=invited.invited_by,
            token_hash=_hash(link.token),
            created_at=datetime.now(UTC),
            expires_at=link.expires_at,
        )
    )
    await store_limits(session, link.company_key, invited.limits)
    return link


async def _unused(session: AsyncSession, key: str) -> CompanyInvitationModel:
    from rag_backend.infrastructure.database.models import CompanyInvitationModel

    row = await session.get(CompanyInvitationModel, key, with_for_update=True)
    if row is None:
        raise CompanyUnknownError
    if row.used_at is not None:
        raise CompanyEnteredError
    return row


async def renew(session: AsyncSession, key: str) -> NewLink:
    """Another link for the same person; the one before stops working."""
    row, link = await _unused(session, key), _fresh(key)
    row.token_hash, row.expires_at = _hash(link.token), link.expires_at
    await session.flush()
    return link


async def withdraw(session: AsyncSession, key: str) -> None:
    """Drop an invitation nobody used, with its limits; the caller commits."""
    from rag_backend.infrastructure.database.models import CompanyLimitsModel

    await session.delete(await _unused(session, key))
    limits = await session.get(CompanyLimitsModel, key)
    if limits is not None:
        await session.delete(limits)
    await session.flush()


def _is_open(row: CompanyInvitationModel | None) -> bool:
    if row is None or row.used_at is not None:
        return False
    ends = row.expires_at
    if ends.tzinfo is None:
        ends = ends.replace(tzinfo=UTC)
    return ends > datetime.now(UTC)


async def read_invitation(session: AsyncSession, token: str) -> CompanyInvitationModel:
    """The invitation of a link; raises ``InvitationNotValidError``."""
    from rag_backend.infrastructure.database.models import CompanyInvitationModel as Row

    row: CompanyInvitationModel | None = await session.scalar(
        select(Row).where(Row.token_hash == _hash(token))
    )
    if row is None or not _is_open(row):
        raise InvitationNotValidError
    return row


async def set_up(session: AsyncSession, token: str, answers: StudioAnswers) -> str:
    """Use the link up and store the studio; its key. The caller commits.

    The link is marked in one statement, so of two people who open it at once only one
    gets the studio. An answer that has to be asked again leaves the link unused.
    """
    ensure_answer_fits(answers)
    from rag_backend.infrastructure.database.models import (
        CompanyInvitationModel as Row,
    )
    from rag_backend.infrastructure.database.models import StudioCompanyModel

    now = datetime.now(UTC)
    key: str | None = await session.scalar(
        update(Row)
        .where(
            Row.token_hash == _hash(token), Row.used_at.is_(None), Row.expires_at > now
        )
        .values(used_at=now)
        .returning(Row.company_key)
        .execution_options(synchronize_session=False)
    )
    if key is None:
        raise InvitationNotValidError
    session.add(
        StudioCompanyModel(company_key=key, answers=answers.model_dump(mode="json"))
    )
    await session.flush()
    return key


__all__ = [
    "Invited",
    "NewLink",
    "invite",
    "read_invitation",
    "renew",
    "set_up",
    "withdraw",
]
