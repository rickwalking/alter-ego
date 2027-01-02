"""Read and write the insurer's approvals of a company's carousels."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.modules.company_channels.constants import (
    ERR_TOO_MANY_APPROVALS,
    MOST_APPROVALS,
)
from rag_backend.modules.company_channels.domain.errors import ChannelError
from rag_backend.modules.company_channels.proofs import hash_of_proof

if TYPE_CHECKING:
    from rag_backend.infrastructure.database.models import InsurerApprovalModel


async def standing_approval(
    session: AsyncSession, company: str, project_id: str
) -> InsurerApprovalModel | None:
    """The last approval of the company's carousel that nobody took back."""
    from rag_backend.infrastructure.database.models import InsurerApprovalModel as Row

    found: InsurerApprovalModel | None = await session.scalar(
        select(Row)
        .where(
            Row.carousel_project_id == project_id,
            Row.company_key == company,
            Row.withdrawn_at.is_(None),
        )
        .order_by(Row.recorded_at.desc())
        .limit(1)
        .execution_options(populate_existing=True)
    )
    return found


async def readable_proof(
    session: AsyncSession, row: InsurerApprovalModel
) -> bytes | None:
    """The file of the approval; None when it is not the one that was sent."""
    from rag_backend.infrastructure.database.models import InsurerApprovalModel as Row

    raw: bytes | None = await session.scalar(select(Row.proof).where(Row.id == row.id))
    if not raw or hash_of_proof(raw) != row.proof_sha256:
        return None
    return raw


async def ensure_room(session: AsyncSession, project_id: str) -> None:
    """Raise when the carousel has all the approvals it may have.

    The carousel is locked until the caller commits, so two at once are counted.
    """
    from rag_backend.infrastructure.database.models import CarouselProjectModel
    from rag_backend.infrastructure.database.models import InsurerApprovalModel as Row

    await session.execute(
        select(CarouselProjectModel.id)
        .where(CarouselProjectModel.id == project_id)
        .with_for_update()
    )
    kept = await session.scalar(
        select(func.count()).where(Row.carousel_project_id == project_id)
    )
    if (kept or 0) >= MOST_APPROVALS:
        raise ChannelError(ERR_TOO_MANY_APPROVALS)


async def withdraw_approvals(
    session: AsyncSession, row: InsurerApprovalModel, person_id: str
) -> None:
    """Take back every standing approval of the carousel, so no older one counts."""
    from rag_backend.infrastructure.database.models import InsurerApprovalModel as Row

    await session.execute(
        update(Row)
        .where(
            Row.carousel_project_id == row.carousel_project_id,
            Row.company_key == row.company_key,
            Row.withdrawn_at.is_(None),
        )
        .values(withdrawn_at=datetime.now(UTC), withdrawn_by=person_id)
        .execution_options(synchronize_session=False)
    )


__all__ = ["ensure_room", "readable_proof", "standing_approval", "withdraw_approvals"]
