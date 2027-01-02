"""The quality rubrics a company makes for itself.

A carousel is scored by the rubric it was created with, for as long as it exists. So a
rubric that is in use is never changed: a change makes another row, and the old one is
only retired. One that nothing uses is changed or deleted as it is.

A rubric says how the texts are scored and nothing else. The rules about claims, sources
and the insurer do not read it.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.constants.carousel_rubric import RUBRIC_CONTENT_TYPE_CAROUSEL
from rag_backend.domain.models.rubric import (
    EvaluationMethod,
    RubricCriterion,
    ScoringScale,
)
from rag_backend.modules.business_profile import chosen_company_key
from rag_backend.modules.studio_companies.constants import MOST_RUBRICS
from rag_backend.modules.studio_companies.domain.errors import (
    NotACompanyError,
    RubricLimitError,
    RubricUnknownError,
)
from rag_backend.modules.studio_companies.infrastructure.rubric_rows import (
    MadeRubric,
    count_rubrics,
    is_used,
    locked_rubric,
)

if TYPE_CHECKING:
    from rag_backend.infrastructure.database.models import QualityRubricModel


@dataclass(frozen=True)
class WantedCriterion:
    """One thing to score, in the words of the company."""

    name: str
    description: str
    guidance: str
    weight: float
    min_threshold: float


@dataclass(frozen=True)
class WantedRubric:
    """What somebody of a company wrote."""

    name: str
    description: str | None
    criteria: tuple[WantedCriterion, ...]

    def fields(self) -> dict[str, object]:
        """What is stored. The server names the criteria, so no two share a name."""
        return {
            "name": self.name,
            "description": self.description,
            "criteria": [
                _stored(f"c{number}", each)
                for number, each in enumerate(self.criteria, start=1)
            ],
        }


def _stored(criterion_id: str, wanted: WantedCriterion) -> RubricCriterion:
    return RubricCriterion(
        id=criterion_id,
        name=wanted.name,
        description=wanted.description,
        weight=wanted.weight,
        evaluation_method=EvaluationMethod.AI_AUTO,
        min_threshold=wanted.min_threshold,
        scoring_scale=ScoringScale.SCORE_0_100,
        prompt_template=wanted.guidance,
    )


def company_at_work() -> str:
    """The company of the request; raises ``NotACompanyError`` in the owner's studio."""
    key = chosen_company_key()
    if key is None:
        raise NotACompanyError
    return key


async def _store(
    session: AsyncSession, key: str, fields: dict[str, object]
) -> QualityRubricModel:
    from rag_backend.infrastructure.database.models import (
        CompanyRubricModel,
        QualityRubricModel,
    )

    made = QualityRubricModel(
        applicable_content_types=[RUBRIC_CONTENT_TYPE_CAROUSEL],
        is_default=False,
        **fields,
    )
    session.add(made)
    await session.flush()
    session.add(CompanyRubricModel(rubric_id=str(made.id), company_key=key))
    await session.flush()
    return made


async def _offered(session: AsyncSession, key: str, rubric_id: UUID) -> MadeRubric:
    found = await locked_rubric(session, key, str(rubric_id))
    if found is None:
        raise RubricUnknownError
    return found


async def add_rubric(
    session: AsyncSession, key: str, wanted: WantedRubric
) -> QualityRubricModel:
    """Store a rubric of the company; the caller commits."""
    if await count_rubrics(session, key) >= MOST_RUBRICS:
        raise RubricLimitError
    return await _store(session, key, wanted.fields())


async def change_rubric(
    session: AsyncSession, key: str, change: tuple[UUID, WantedRubric]
) -> QualityRubricModel:
    """The changed rubric, a new one when carousels use it; the caller commits.

    It keeps its place in the list. Raises ``RubricUnknownError``.
    """
    rubric_id, wanted = change
    found = await _offered(session, key, rubric_id)
    fields = {**wanted.fields(), "version": int(found.rubric.version or 1) + 1}
    if await is_used(session, str(rubric_id)):
        found.owner.retired_at = datetime.now(UTC)
        return await _store(
            session, key, {**fields, "created_at": found.rubric.created_at}
        )
    for name, value in fields.items():
        setattr(found.rubric, name, value)
    await session.flush()
    return found.rubric


async def remove_rubric(session: AsyncSession, key: str, rubric_id: UUID) -> None:
    """Offer the rubric no more; the caller commits. Raises ``RubricUnknownError``."""
    found = await _offered(session, key, rubric_id)
    if await is_used(session, str(rubric_id)):
        found.owner.retired_at = datetime.now(UTC)
        await session.flush()
        return
    await session.delete(found.owner)
    await session.flush()
    await session.delete(found.rubric)
    await session.flush()


__all__ = [
    "WantedCriterion",
    "WantedRubric",
    "add_rubric",
    "change_rubric",
    "company_at_work",
    "remove_rubric",
]
