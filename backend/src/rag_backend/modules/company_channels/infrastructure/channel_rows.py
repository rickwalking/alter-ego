"""Read and write the connections of the companies.

Every statement names the company, so the connection of another is never there.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import CursorResult, delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.modules.company_channels.infrastructure.vault import Slot

if TYPE_CHECKING:
    from rag_backend.infrastructure.database.models import CompanyChannelModel


def aware(moment: datetime) -> datetime:
    """A stored time with its zone, which SQLite forgets."""
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def aware_or_none(moment: datetime | None) -> datetime | None:
    """The same for a time that may be missing."""
    return None if moment is None else aware(moment)


async def channel_of(session: AsyncSession, slot: Slot) -> CompanyChannelModel | None:
    """The company's connection as it is stored now."""
    from rag_backend.infrastructure.database.models import CompanyChannelModel

    return await session.get(
        CompanyChannelModel, (slot.company, slot.channel), populate_existing=True
    )


async def all_slots(session: AsyncSession, *, automatic: bool = False) -> list[Slot]:
    """Every working connection; ``automatic`` for those that publish by themselves."""
    from rag_backend.infrastructure.database.models import CompanyChannelModel as Row

    wanted = select(Row.company_key, Row.channel).where(Row.problem.is_(None))
    if automatic:
        wanted = wanted.where(Row.automatic.is_(True))
    rows = await session.execute(wanted.order_by(Row.company_key, Row.channel))
    return [Slot(*row) for row in rows]


async def remove_channel(session: AsyncSession, slot: Slot) -> bool:
    """Delete the connection with its token; the caller commits."""
    from rag_backend.infrastructure.database.models import CompanyChannelModel as Row

    gone = await session.scalar(
        delete(Row)
        .where(Row.company_key == slot.company, Row.channel == slot.channel)
        .returning(Row.company_key)
    )
    return gone is not None


async def change_while_sealed(
    session: AsyncSession, row: CompanyChannelModel, values: dict[str, object]
) -> bool:
    """Write ``values`` unless the company connected another token meanwhile."""
    from rag_backend.infrastructure.database.models import CompanyChannelModel as Row

    done = await session.execute(
        update(Row)
        .where(
            Row.company_key == row.company_key,
            Row.channel == row.channel,
            Row.sealed_token == row.sealed_token,
        )
        .values(**values)
        .execution_options(synchronize_session=False)
    )
    return isinstance(done, CursorResult) and done.rowcount == 1


__all__ = [
    "all_slots",
    "aware",
    "aware_or_none",
    "change_while_sealed",
    "channel_of",
    "remove_channel",
]
