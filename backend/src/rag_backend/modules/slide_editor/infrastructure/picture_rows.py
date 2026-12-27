"""The pictures people asked for on the slides of a carousel, as rows.

The ORM is imported lazily: the facade loads while the ORM registry is initialising.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING, cast
from uuid import UUID

from sqlalchemy import CursorResult, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from rag_backend.modules.slide_editor.constants import (
    OPEN_REQUESTS,
    PictureMode,
    RequestState,
)
from rag_backend.modules.slide_editor.domain.picture_request import (
    PictureRequest,
    PictureStep,
)

if TYPE_CHECKING:
    from rag_backend.infrastructure.database.models import SlidePictureRequestModel

_OPEN = tuple(state.value for state in OPEN_REQUESTS)


def _aware(moment: datetime) -> datetime:
    """SQLite gives back naive UTC times."""
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def _request(row: SlidePictureRequestModel) -> PictureRequest:
    return PictureRequest(
        id=UUID(row.id),
        project_id=row.project_id,
        slide_index=row.slide_index,
        user_id=row.user_id,
        state=RequestState(row.state),
        wish=row.wish,
        style=row.style,
        source=row.source,
        mode=PictureMode(row.mode) if row.mode else None,
        scene=row.scene,
        said=row.said,
        picture=row.picture,
        problem=row.problem,
        created_at=_aware(row.created_at),
        beat_at=_aware(row.beat_at),
    )


@dataclass(frozen=True)
class SqlPictureRows:
    """The requests of ``project_id`` on one session; the caller commits."""

    session: AsyncSession
    project_id: str
    now: Callable[[], datetime]

    async def all(self) -> list[PictureRequest]:
        """The newest first."""
        from rag_backend.infrastructure.database.models import (
            SlidePictureRequestModel as Row,
        )

        rows = await self.session.scalars(
            select(Row)
            .where(Row.project_id == self.project_id)
            .order_by(Row.created_at.desc(), Row.id)
            .execution_options(populate_existing=True)
        )
        return [_request(row) for row in rows]

    async def add(self, request: PictureRequest) -> None:
        """Store a new request."""
        from rag_backend.infrastructure.database.models import SlidePictureRequestModel

        self.session.add(SlidePictureRequestModel(**_values(request)))
        await self.session.flush()

    async def step(self, request_id: UUID, step: PictureStep) -> bool:
        """Go on with an open request; False when it already ended."""
        return await _step(self.session, request_id, _changes(step, self.now()))

    async def lose_silent(self, before: datetime, lost: PictureStep) -> None:
        """End the open requests without a sign of life since ``before``."""
        from rag_backend.infrastructure.database.models import (
            SlidePictureRequestModel as Row,
        )

        await self.session.execute(
            update(Row)
            .where(
                Row.project_id == self.project_id,
                Row.state.in_(_OPEN),
                Row.beat_at < before,
            )
            .values(**_changes(lost, self.now()))
        )


def _values(request: PictureRequest) -> dict[str, object]:
    return {**asdict(request), "id": str(request.id), "state": request.state.value}


def _changes(step: PictureStep, at: datetime) -> dict[str, object]:
    given = {name: value for name, value in asdict(step).items() if value is not None}
    return {"beat_at": at, **given}


async def _step(
    session: AsyncSession, request_id: UUID, changes: dict[str, object]
) -> bool:
    from rag_backend.infrastructure.database.models import (
        SlidePictureRequestModel as Row,
    )

    done = await session.execute(
        update(Row)
        .where(Row.id == str(request_id), Row.state.in_(_OPEN))
        .values(**changes)
    )
    return cast(CursorResult[object], done).rowcount == 1


@dataclass(frozen=True)
class SqlPictureLog:
    """``PictureLog`` on short sessions of its own: drawing holds no connection."""

    sessions: async_sessionmaker[AsyncSession]
    now: Callable[[], datetime]

    async def step(self, request_id: UUID, step: PictureStep) -> bool:
        """Go on with an open request; False when it already ended."""
        async with self.sessions() as session:
            went_on = await _step(session, request_id, _changes(step, self.now()))
            await session.commit()
        return went_on

    async def beat(self, request_id: UUID) -> None:
        """Say that the picture is still being made."""
        from rag_backend.infrastructure.database.models import (
            SlidePictureRequestModel as Row,
        )

        async with self.sessions() as session:
            await session.execute(
                update(Row)
                .where(Row.id == str(request_id), Row.state.in_(_OPEN))
                .values(beat_at=self.now())
            )
            await session.commit()


async def picture_being_changed(
    session: AsyncSession, request_id: UUID
) -> tuple[str, str] | None:
    """The carousel and the picture an open request changes; None for any other."""
    from rag_backend.infrastructure.database.models import (
        SlidePictureRequestModel as Row,
    )

    row = await session.get(Row, str(request_id))
    changing = row is not None and row.state == RequestState.DRAWING.value
    if row is None or not changing or row.mode != PictureMode.EDIT.value:
        return None
    return (row.project_id, row.source) if row.source else None


__all__ = ["SqlPictureLog", "SqlPictureRows", "picture_being_changed"]
