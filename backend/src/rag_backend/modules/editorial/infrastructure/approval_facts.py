"""What an approval looks at on the carousel's row before it is decided."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel


@dataclass(frozen=True)
class ApprovalFacts:
    """Where the carousel is, its version and what is known of its files."""

    status: str
    needs_republish_since: datetime | None
    current_phase: str | None
    phase_status: str | None
    lock_version: int


async def approval_facts(db: AsyncSession, project_id: str) -> ApprovalFacts | None:
    """The stored columns as they are now; None for a carousel that is not there."""
    found = await db.execute(
        select(
            CarouselProjectModel.status,
            CarouselProjectModel.needs_republish_since,
            CarouselProjectModel.current_phase,
            CarouselProjectModel.phase_status,
            CarouselProjectModel.lock_version,
        ).where(CarouselProjectModel.id == project_id)
    )
    row = found.one_or_none()
    return None if row is None else ApprovalFacts(*row)


__all__ = ["ApprovalFacts", "approval_facts"]
