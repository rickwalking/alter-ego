"""Read and write the rubrics a company made.

The ORM is imported lazily: the facade loads while the ORM registry is initialising.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.modules.business_profile import rubric_started_with, rubrics_made_by

if TYPE_CHECKING:
    from rag_backend.infrastructure.database.models import (
        CompanyRubricModel,
        QualityRubricModel,
    )


@dataclass(frozen=True)
class MadeRubric:
    """A rubric, and the row that says whose it is."""

    rubric: QualityRubricModel
    owner: CompanyRubricModel


async def rubrics_of(session: AsyncSession, key: str) -> list[QualityRubricModel]:
    """What the company made and still offers, the oldest first."""
    from rag_backend.infrastructure.database.models import QualityRubricModel as Row

    rows = await session.scalars(
        select(Row).where(rubrics_made_by(key)).order_by(Row.created_at, Row.id)
    )
    return list(rows)


async def count_rubrics(session: AsyncSession, key: str) -> int:
    """How many the company offers now."""
    from rag_backend.infrastructure.database.models import QualityRubricModel as Row

    found = await session.scalar(
        select(func.count()).select_from(Row).where(rubrics_made_by(key))
    )
    return found or 0


async def first_rubric(session: AsyncSession, name: str) -> QualityRubricModel | None:
    """The stored rubric a company starts with; none before its first carousel."""
    from rag_backend.infrastructure.database.models import QualityRubricModel as Row

    found: QualityRubricModel | None = await session.scalar(
        select(Row)
        .where(rubric_started_with(name))
        .order_by(Row.created_at, Row.id)
        .limit(1)
    )
    return found


async def locked_rubric(
    session: AsyncSession, key: str, rubric_id: str
) -> MadeRubric | None:
    """One rubric the company offers, which nobody else changes or chooses meanwhile."""
    from rag_backend.infrastructure.database.models import (
        CompanyRubricModel as Owner,
    )
    from rag_backend.infrastructure.database.models import (
        QualityRubricModel as Row,
    )

    found = await session.execute(
        select(Row, Owner)
        .join(Owner, Owner.rubric_id == Row.id)
        .where(
            Row.id == rubric_id, Owner.company_key == key, Owner.retired_at.is_(None)
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    row = found.one_or_none()
    return None if row is None else MadeRubric(row[0], row[1])


async def is_used(session: AsyncSession, rubric_id: str) -> bool:
    """Whether a carousel, or a score somebody was given, still needs the rubric."""
    from rag_backend.infrastructure.database.models import (
        CarouselProjectModel,
    )
    from rag_backend.infrastructure.database.models import (
        RubricEvaluationScoreModel as Score,
    )

    for needs in (
        select(CarouselProjectModel.id).where(
            CarouselProjectModel.rubric_id == rubric_id
        ),
        select(Score.id).where(Score.rubric_id == rubric_id),
    ):
        if await session.scalar(needs.limit(1)) is not None:
            return True
    return False


__all__ = [
    "MadeRubric",
    "count_rubrics",
    "first_rubric",
    "is_used",
    "locked_rubric",
    "rubrics_of",
]
