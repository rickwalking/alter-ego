"""Read and write what the companies publish.

A row is taken by a compare-and-set on its state, so of two workers one gets it, and
only the one that took it writes how it ended.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ColumnElement, CursorResult, and_, delete, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.constants.carousel import CAROUSEL_STATUS_COMPLETED
from rag_backend.domain.constants.carousel_workflow import (
    WORKFLOW_STATUS_APPROVED_FOR_PUBLISH,
)
from rag_backend.modules.company_channels.constants import (
    CLAIM_LIFETIME,
    ERR_NOT_CONNECTED,
    ORIGIN_AUTOMATIC,
    POSTS_PER_TICK,
    STATE_FAILED,
    STATE_LEFT_OUT,
    STATE_PUBLISHING,
    STATE_WAITING,
)
from rag_backend.modules.company_channels.infrastructure.channel_rows import aware
from rag_backend.modules.company_channels.infrastructure.vault import Slot

if TYPE_CHECKING:
    from rag_backend.infrastructure.database.models import (
        CarouselProjectModel,
        CompanyPublicationModel,
    )

MAY_BE_ASKED = (STATE_WAITING, STATE_FAILED, STATE_LEFT_OUT)
"""The states a person may still change."""


@dataclass(frozen=True)
class Claim:
    """One post a worker took, and when; it is over when another worker takes it."""

    project_id: str
    slot: Slot
    claimed_at: datetime


async def publication_of(
    session: AsyncSession, project_id: str, channel: str
) -> CompanyPublicationModel | None:
    """What is known about the carousel on the channel, as it is stored now."""
    from rag_backend.infrastructure.database.models import CompanyPublicationModel

    return await session.get(
        CompanyPublicationModel, (project_id, channel), populate_existing=True
    )


async def add_publication(session: AsyncSession, row: CompanyPublicationModel) -> bool:
    """Store the first row of the carousel; False when somebody was faster."""
    try:
        async with session.begin_nested():
            session.add(row)
    except IntegrityError:
        return False
    return True


async def change_publication(
    session: AsyncSession, where: ColumnElement[bool], values: dict[str, object]
) -> bool:
    """Write ``values`` to the one row that is still as ``where`` says."""
    from rag_backend.infrastructure.database.models import CompanyPublicationModel

    done = await session.execute(
        update(CompanyPublicationModel)
        .where(where)
        .values(**values)
        .execution_options(synchronize_session=False)
    )
    return isinstance(done, CursorResult) and done.rowcount == 1


def still_open(project_id: str, slot: Slot) -> ColumnElement[bool]:
    """The company's row, while a person may still change it."""
    from rag_backend.infrastructure.database.models import (
        CompanyPublicationModel as Row,
    )

    return and_(
        Row.carousel_project_id == project_id,
        Row.channel == slot.channel,
        Row.company_key == slot.company,
        Row.state.in_(MAY_BE_ASKED),
    )


def held_by(claim: Claim) -> ColumnElement[bool]:
    """The row, while the claim is the one that holds it."""
    from rag_backend.infrastructure.database.models import (
        CompanyPublicationModel as Row,
    )

    return and_(
        Row.carousel_project_id == claim.project_id,
        Row.channel == claim.slot.channel,
        Row.state == STATE_PUBLISHING,
        Row.claimed_at == claim.claimed_at,
    )


async def claim_due(session: AsyncSession, now: datetime) -> list[Claim]:
    """Take the posts whose time has come, and those a stopped worker left.

    The caller commits before it does anything with them.
    """
    from rag_backend.infrastructure.database.models import (
        CompanyPublicationModel as Row,
    )

    due = or_(
        and_(Row.state == STATE_WAITING, Row.due_at <= now),
        and_(Row.state == STATE_PUBLISHING, Row.claimed_at < now - CLAIM_LIFETIME),
    )
    found = await session.scalars(
        select(Row).where(due).order_by(Row.due_at).limit(POSTS_PER_TICK)
    )
    taken = []
    for row in found.all():
        slot = Slot(row.company_key, row.channel)
        seen = (
            Row.claimed_at.is_(None)
            if row.claimed_at is None
            else Row.claimed_at == row.claimed_at
        )
        same = and_(
            Row.carousel_project_id == row.carousel_project_id,
            Row.channel == row.channel,
            Row.state == row.state,
            seen,
            due,
        )
        values = {
            "state": STATE_PUBLISHING,
            "claimed_at": now,
            "attempts": row.attempts + 1,
        }
        if await change_publication(session, same, values):
            taken.append(Claim(row.carousel_project_id, slot, now))
    return taken


def is_approved(row: CarouselProjectModel) -> bool:
    """Whether its final approval stands."""
    return (
        row.workflow_status == WORKFLOW_STATUS_APPROVED_FOR_PUBLISH
        and row.archived_at is None
    )


def _approved() -> ColumnElement[bool]:
    from rag_backend.infrastructure.database.models import CarouselProjectModel as Made

    return and_(
        Made.workflow_status == WORKFLOW_STATUS_APPROVED_FOR_PUBLISH,
        Made.archived_at.is_(None),
    )


async def approved_without_row(
    session: AsyncSession, slot: Slot, *, finished: bool
) -> list[CarouselProjectModel]:
    """The company's approved carousels nothing is known about on the channel.

    With ``finished`` only those whose files are made and show the present texts.
    """
    from rag_backend.infrastructure.database.models import (
        CarouselProjectModel as Made,
    )
    from rag_backend.infrastructure.database.models import (
        CompanyPublicationModel as Row,
    )

    known = select(Row.carousel_project_id).where(Row.channel == slot.channel)
    wanted = select(Made).where(
        Made.business_profile_key == slot.company, _approved(), Made.id.not_in(known)
    )
    if finished:
        wanted = wanted.where(
            Made.status == CAROUSEL_STATUS_COMPLETED,
            Made.needs_republish_since.is_(None),
        )
    return list((await session.scalars(wanted)).all())


async def leave_out_approved(session: AsyncSession, slot: Slot) -> None:
    """Note on everything approved so far that it does not go out by itself."""
    for made in await approved_without_row(session, slot, finished=False):
        await add_publication(session, automatic_row(made, slot))


def automatic_row(
    made: CarouselProjectModel, slot: Slot, due_at: datetime | None = None
) -> CompanyPublicationModel:
    """The row of automatic publishing: due at a time, or left out without one."""
    from rag_backend.infrastructure.database.models import CompanyPublicationModel

    return CompanyPublicationModel(
        carousel_project_id=made.id,
        channel=slot.channel,
        company_key=slot.company,
        state=STATE_LEFT_OUT if due_at is None else STATE_WAITING,
        origin=ORIGIN_AUTOMATIC,
        due_at=due_at,
    )


async def forget_unapproved(session: AsyncSession, slot: Slot) -> None:
    """Delete what automatic publishing noted about carousels no longer approved.

    So the next approval counts as a new one. A row with a container stays: a post may
    have been made with it.
    """
    from rag_backend.infrastructure.database.models import (
        CarouselProjectModel as Made,
    )
    from rag_backend.infrastructure.database.models import (
        CompanyPublicationModel as Row,
    )

    approved = select(Made.id).where(
        Made.business_profile_key == slot.company, _approved()
    )
    await session.execute(
        delete(Row)
        .where(
            Row.company_key == slot.company,
            Row.channel == slot.channel,
            Row.origin == ORIGIN_AUTOMATIC,
            Row.state.in_(MAY_BE_ASKED),
            Row.container_id.is_(None),
            Row.carousel_project_id.not_in(approved),
        )
        .execution_options(synchronize_session=False)
    )


async def end_waiting(session: AsyncSession, slot: Slot) -> None:
    """End what waits for a connection that is gone; the caller commits."""
    from rag_backend.infrastructure.database.models import (
        CompanyPublicationModel as Row,
    )

    await session.execute(
        update(Row)
        .where(
            Row.company_key == slot.company,
            Row.channel == slot.channel,
            Row.state == STATE_WAITING,
        )
        .values(
            state=STATE_FAILED,
            problem=ERR_NOT_CONNECTED,
            pictures_key=None,
            pictures_until=None,
        )
        .execution_options(synchronize_session=False)
    )


def is_past(moment: datetime | None, now: datetime) -> bool:
    """Whether a stored time is over; a missing one is."""
    return moment is None or aware(moment) <= now


__all__ = [
    "MAY_BE_ASKED",
    "Claim",
    "add_publication",
    "approved_without_row",
    "automatic_row",
    "change_publication",
    "claim_due",
    "end_waiting",
    "forget_unapproved",
    "held_by",
    "is_approved",
    "is_past",
    "leave_out_approved",
    "publication_of",
    "still_open",
]
