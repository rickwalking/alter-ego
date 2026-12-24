"""Store a starter kit's persona and rubric, once.

A row that exists is never written, so an edit made in the studio survives and a
persona with another name is not touched. The ORM is imported lazily (the facade loads
while the ORM registry is still initialising).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.constants.carousel_rubric import RUBRIC_CONTENT_TYPE_CAROUSEL
from rag_backend.domain.models.rubric import EvaluationMethod, ScoringScale
from rag_backend.modules.business_profile.application.starter_review import (
    StarterMaterial,
    check_topics,
)
from rag_backend.modules.business_profile.domain.models import StarterRubric


class SeedOutcome(StrEnum):
    """What happened to one row."""

    CREATED = "created"
    UNCHANGED = "unchanged"
    DIFFERENT = "kept, but it differs from this release"


@dataclass(frozen=True)
class SeedReport:
    """The outcome of the persona and of the rubric."""

    persona: SeedOutcome
    rubric: SeedOutcome
    rubric_is_default: bool


def _persona_fields(material: StarterMaterial) -> dict[str, object]:
    kit = material.kit
    fields: dict[str, object] = {
        "name": material.profile.identity.persona_name,
        "description": kit.persona_description,
        "writing_samples": list(kit.writing_samples),
    }
    persona = material.profile.persona
    return fields if persona is None else {**persona.model_dump(mode="json"), **fields}


def _rubric_fields(rubric: StarterRubric) -> dict[str, object]:
    return {
        "name": rubric.name,
        "description": rubric.description,
        "criteria": [
            {
                "id": each.id,
                "name": each.name,
                "description": each.description,
                "weight": each.weight,
                "evaluation_method": EvaluationMethod.AI_AUTO.value,
                "min_threshold": each.min_threshold,
                "scoring_scale": ScoringScale.SCORE_0_100.value,
                "prompt_template": each.guidance,
            }
            for each in rubric.criteria
        ],
        "applicable_content_types": [RUBRIC_CONTENT_TYPE_CAROUSEL],
    }


def _compared(row: object, fields: dict[str, object]) -> SeedOutcome:
    same = all(getattr(row, name) == value for name, value in fields.items())
    return SeedOutcome.UNCHANGED if same else SeedOutcome.DIFFERENT


class StarterKitSeeder:
    """Session-scoped seed; it only flushes, the caller commits.

    ``may_be_default``: the rubric becomes the carousel default when there is none.
    """

    def __init__(self, session: AsyncSession, *, may_be_default: bool = True) -> None:
        self._session = session
        self._may_be_default = may_be_default

    async def seed(self, material: StarterMaterial) -> SeedReport:
        """Create what is missing; raises when a topic has no stored source."""
        check_topics(material)
        persona = await self._persona(_persona_fields(material))
        rubric, is_default = await self._rubric(_rubric_fields(material.kit.rubric))
        return SeedReport(persona, rubric, is_default)

    async def _persona(self, fields: dict[str, object]) -> SeedOutcome:
        from rag_backend.infrastructure.database.models.persona_rubric import (
            PersonaProfileModel as Model,
        )

        name = str(fields["name"]).lower()
        row = await self._session.scalar(
            select(Model)
            .where(func.lower(Model.name) == name)
            .order_by(Model.updated_at.desc())
            .limit(1)
        )
        if row is not None:
            return _compared(row, fields)
        self._session.add(Model(**fields))
        await self._session.flush()
        return SeedOutcome.CREATED

    async def _rubric(self, fields: dict[str, object]) -> tuple[SeedOutcome, bool]:
        """The rubric's outcome, and whether new carousels use it by default.

        A carousel default somebody else chose stays the default.
        """
        from rag_backend.infrastructure.database.models.persona_rubric import (
            QualityRubricModel as Model,
        )

        row = await self._session.scalar(
            select(Model)
            .where(Model.name == fields["name"])
            .order_by(Model.created_at)
            .limit(1)
        )
        if row is not None:
            return _compared(row, fields), bool(row.is_default)
        defaults = await self._session.scalars(
            select(Model.applicable_content_types).where(Model.is_default.is_(True))
        )
        is_default = self._may_be_default and not any(
            RUBRIC_CONTENT_TYPE_CAROUSEL in (types or []) for types in defaults
        )
        self._session.add(Model(**fields, is_default=is_default))
        await self._session.flush()
        return SeedOutcome.CREATED, is_default


__all__ = ["SeedOutcome", "SeedReport", "StarterKitSeeder"]
