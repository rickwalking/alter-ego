"""Read and write the insurer's approvals of a company's carousels."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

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


__all__ = ["standing_approval", "withdraw_approvals"]
