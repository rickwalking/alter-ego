"""SQL conditions that keep each company's rows apart.

Carousels store their profile. Personas do not, and neither does the rubric a company
starts with, so they are told apart by the names its profile and starter kit give them.
A rubric somebody of a company made has a row that says whose it is, and its name counts
for nothing. The ORM is imported lazily: the facade loads while the ORM registry is
initialising.
"""

from __future__ import annotations

from collections.abc import Collection

from sqlalchemy import ColumnElement, Select, and_, func, not_, or_, select

from rag_backend.modules.business_profile.constants import (
    DEFAULT_BUSINESS_PROFILE_KEY,
)
from rag_backend.modules.business_profile.domain.studio_keys import STUDIO_ROW_PREFIX


def carousels_of(key: str) -> ColumnElement[bool]:
    """The carousels of one profile; a row without a key is a personal one.

    The condition is never NULL, so its negation finds the rows without a key too.
    """
    from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel

    stored = CarouselProjectModel.business_profile_key
    if key != DEFAULT_BUSINESS_PROFILE_KEY:
        return and_(stored.is_not(None), stored == key)
    return or_(stored.is_(None), stored == key)


def ids_outside(key: str) -> Select[tuple[str]]:
    """The ids of the carousels that are not of the profile ``key``."""
    from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel

    return select(CarouselProjectModel.id).where(not_(carousels_of(key)))


async def any_outside(ids: Collection[str], key: str) -> bool:
    """Whether one of ``ids`` is a carousel that is not of the profile ``key``.

    It reads in a session of its own, so nothing stays checked out during a stream.
    """
    from rag_backend.infrastructure.database.config import get_session_maker
    from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel

    named = ids_outside(key).where(CarouselProjectModel.id.in_(sorted(ids))).limit(1)
    async with get_session_maker()() as session:
        return await session.scalar(named) is not None


def _without(name: ColumnElement[str], names: Collection[str]) -> ColumnElement[bool]:
    """Neither one of ``names`` nor a row of a company created in the studio."""
    outside = not_(name.startswith(STUDIO_ROW_PREFIX, autoescape=True))
    return and_(outside, name.not_in(sorted(names))) if names else outside


def personas_without(names: Collection[str]) -> ColumnElement[bool]:
    """The personas that carry none of ``names`` and are no studio company's."""
    from rag_backend.infrastructure.database.models.persona_rubric import (
        PersonaProfileModel,
    )

    return _without(func.lower(PersonaProfileModel.name), names)


def _made_by_nobody() -> ColumnElement[bool]:
    """The rubrics that no company made."""
    from rag_backend.infrastructure.database.models.persona_rubric import (
        QualityRubricModel,
    )
    from rag_backend.infrastructure.database.models.studio_companies import (
        CompanyRubricModel,
    )

    return QualityRubricModel.id.not_in(select(CompanyRubricModel.rubric_id))


def rubrics_without(names: Collection[str]) -> ColumnElement[bool]:
    """The rubrics that carry none of ``names`` and are no company's."""
    from rag_backend.infrastructure.database.models.persona_rubric import (
        QualityRubricModel,
    )

    return and_(_without(func.lower(QualityRubricModel.name), names), _made_by_nobody())


def rubric_started_with(name: str) -> ColumnElement[bool]:
    """The rubric called ``name`` that a company starts with."""
    from rag_backend.infrastructure.database.models.persona_rubric import (
        QualityRubricModel,
    )

    return and_(func.lower(QualityRubricModel.name) == name.lower(), _made_by_nobody())


def rubrics_made_by(key: str) -> ColumnElement[bool]:
    """The rubrics the company made and still offers."""
    from rag_backend.infrastructure.database.models.persona_rubric import (
        QualityRubricModel,
    )
    from rag_backend.infrastructure.database.models.studio_companies import (
        CompanyRubricModel as Made,
    )

    return QualityRubricModel.id.in_(
        select(Made.rubric_id).where(Made.company_key == key, Made.retired_at.is_(None))
    )


__all__ = [
    "any_outside",
    "carousels_of",
    "ids_outside",
    "personas_without",
    "rubric_started_with",
    "rubrics_made_by",
    "rubrics_without",
]
