"""``FoundCoverStore`` in SQL, on sessions of its own.

A search takes a minute and may be followed by a tick that changes nothing, so what it
found is kept at once and never searched again.
"""

from __future__ import annotations

from collections.abc import Callable
from itertools import chain
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.models.slide_cover import slide_cover_from_row, slide_cover_row
from rag_backend.modules.autopilot.domain.found_cover import KeywordSet, PhotoFound
from rag_backend.modules.autopilot.domain.found_cover_state import (
    CoverChoice,
    FoundCover,
)
from rag_backend.modules.autopilot.found_cover_constants import COVERS_REMEMBERED
from rag_backend.modules.autopilot.infrastructure.found_cover_models import (
    AutopilotFoundCoverModel,
)

_PT, _EN = "pt", "en"
_SOURCE, _TITLE = "source", "title"


class SqlFoundCovers:
    """One row for each topic."""

    def __init__(self, sessions: Callable[[], AsyncSession]) -> None:
        self._sessions = sessions

    async def get(self, topic_id: UUID) -> FoundCover:
        """What is known, or an empty state."""
        async with self._sessions() as session:
            row = await session.get(AutopilotFoundCoverModel, topic_id)
            return FoundCover(topic_id=topic_id) if row is None else _state(row)

    async def shown_lately(self) -> frozenset[PhotoFound]:
        """The photos of the last covers."""
        model = AutopilotFoundCoverModel
        latest = (
            select(model)
            .where(model.searched)
            .order_by(model.created_at.desc())
            .limit(COVERS_REMEMBERED)
        )
        async with self._sessions() as session:
            found = [_state(row) for row in await session.scalars(latest)]
        return frozenset(chain.from_iterable(f.photos[: f.shown + 1] for f in found))

    async def save(self, found: FoundCover) -> None:
        """Keep the state (committed)."""
        async with self._sessions() as session:
            await session.merge(_row(found))
            await session.commit()


def wish_row(
    topic_id: UUID, keywords: tuple[KeywordSet, ...]
) -> AutopilotFoundCoverModel:
    """The row of a topic that was just stored with its searches."""
    return _row(FoundCover(topic_id=topic_id, keywords=keywords))


def keywords_of(row: AutopilotFoundCoverModel | None) -> tuple[KeywordSet, ...]:
    """The searches of a topic; none without a row."""
    if row is None:
        return ()
    return tuple(KeywordSet(pt=each[_PT], en=each[_EN]) for each in row.keywords)


def _row(found: FoundCover) -> AutopilotFoundCoverModel:
    return AutopilotFoundCoverModel(
        topic_candidate_id=found.topic_id,
        keywords=[{_PT: each.pt, _EN: each.en} for each in found.keywords],
        searched=found.searched,
        photos=[{_SOURCE: p.source, _TITLE: p.title} for p in found.photos],
        shown=found.shown,
        switches=found.switches,
        choice=found.choice,
        photo=slide_cover_row(found.photo),
        designed=slide_cover_row(found.designed),
    )


def _state(row: AutopilotFoundCoverModel) -> FoundCover:
    return FoundCover(
        topic_id=row.topic_candidate_id,
        keywords=keywords_of(row),
        searched=row.searched,
        photos=tuple(
            PhotoFound(source=each[_SOURCE], title=each[_TITLE]) for each in row.photos
        ),
        shown=row.shown,
        switches=row.switches,
        choice=CoverChoice(row.choice) if row.choice else None,
        photo=slide_cover_from_row(row.photo),
        designed=slide_cover_from_row(row.designed),
    )


__all__ = ["SqlFoundCovers", "keywords_of", "wish_row"]
