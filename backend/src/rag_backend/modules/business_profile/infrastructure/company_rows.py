"""SQL conditions that keep each company's rows apart.

Carousels store their profile. Personas and rubrics do not, so those of a served
company are told apart by the names its profile and starter kit give them. The ORM is
imported lazily: the facade loads while the ORM registry is initialising.
"""

from __future__ import annotations

from collections.abc import Collection

from sqlalchemy import ColumnElement, Select, and_, func, not_, or_, select, true

from rag_backend.modules.business_profile.constants import (
    DEFAULT_BUSINESS_PROFILE_KEY,
)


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


def personas_without(names: Collection[str]) -> ColumnElement[bool]:
    """The personas that carry none of ``names``."""
    from rag_backend.infrastructure.database.models.persona_rubric import (
        PersonaProfileModel,
    )

    if not names:
        return true()
    return func.lower(PersonaProfileModel.name).not_in(sorted(names))


def rubrics_without(names: Collection[str]) -> ColumnElement[bool]:
    """The rubrics that carry none of ``names``."""
    from rag_backend.infrastructure.database.models.persona_rubric import (
        QualityRubricModel,
    )

    if not names:
        return true()
    return func.lower(QualityRubricModel.name).not_in(sorted(names))


__all__ = [
    "any_outside",
    "carousels_of",
    "ids_outside",
    "personas_without",
    "rubrics_without",
]
