"""The draft and versions of one carousel, as rows.

The ORM is imported lazily: the facade loads while the ORM registry is initialising.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import Executable, delete, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.engine import CursorResult
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.modules.slide_editor.application.drafts import (
    DraftWrite,
    VersionWrite,
)
from rag_backend.modules.slide_editor.constants import VersionKind
from rag_backend.modules.slide_editor.domain.models import (
    DraftToken,
    DraftVersion,
    StoredDraft,
    slides_from_json,
)

_POSTGRESQL = "postgresql"


def _aware(moment: datetime) -> datetime:
    """SQLite gives back naive UTC times."""
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


@dataclass(frozen=True)
class SqlDraftRows:
    """Reads and writes the rows of ``project_id`` only; the caller commits."""

    session: AsyncSession
    project_id: str
    now: Callable[[], datetime]

    async def read(self) -> StoredDraft | None:
        """The draft, or None before the first save."""
        from rag_backend.infrastructure.database.models import SlideDraftModel

        row = await self.session.scalar(
            select(SlideDraftModel)
            .where(SlideDraftModel.project_id == self.project_id)
            .execution_options(populate_existing=True)
        )
        if row is None:
            return None
        return StoredDraft(
            token=DraftToken(row.revision, row.based_on),
            slides=None if row.slides is None else slides_from_json(row.slides),
            saved_at=_aware(row.saved_at),
            saved_by=row.saved_by,
        )

    async def write(self, expected: int, draft: DraftWrite) -> bool:
        """Compare-and-swap on the revision; the first save inserts the row."""
        from rag_backend.infrastructure.database.models import SlideDraftModel

        slides = draft.slides
        values = {
            "revision": expected + 1,
            "based_on": draft.based_on,
            "slides": None if slides is None else [each.as_json() for each in slides],
            "saved_by": draft.user_id,
            "saved_at": self.now(),
        }
        if expected == 0:
            postgres = self.session.get_bind().dialect.name == _POSTGRESQL
            insert = pg_insert if postgres else sqlite_insert
            return await self._wrote_one(
                insert(SlideDraftModel)
                .values(project_id=self.project_id, **values)
                .on_conflict_do_nothing()
            )
        return await self._wrote_one(
            update(SlideDraftModel)
            .where(
                SlideDraftModel.project_id == self.project_id,
                SlideDraftModel.revision == expected,
            )
            .values(**values)
            .execution_options(synchronize_session=False)
        )

    async def _wrote_one(self, statement: Executable) -> bool:
        result = await self.session.execute(statement)
        return isinstance(result, CursorResult) and result.rowcount == 1

    async def newest(self) -> DraftVersion | None:
        """The last kept version."""
        found = await self._versions(1)
        return found[0] if found else None

    async def versions(self) -> list[DraftVersion]:
        """Every kept version, newest first."""
        return await self._versions(None)

    async def _versions(self, limit: int | None) -> list[DraftVersion]:
        from rag_backend.infrastructure.database.models import (
            SlideDraftVersionModel,
            UserModel,
        )

        rows = await self.session.execute(
            select(SlideDraftVersionModel, UserModel.full_name)
            .outerjoin(UserModel, UserModel.id == SlideDraftVersionModel.saved_by)
            .where(SlideDraftVersionModel.project_id == self.project_id)
            .order_by(SlideDraftVersionModel.number.desc())
            .limit(limit)
        )
        return [
            DraftVersion(
                number=row.number,
                kind=VersionKind(row.kind),
                based_on=row.based_on,
                slides=slides_from_json(row.slides),
                started_at=_aware(row.started_at),
                saved_at=_aware(row.saved_at),
                saved_by=row.saved_by,
                saved_by_name=name,
            )
            for row, name in rows
        ]

    async def keep(self, version: VersionWrite) -> None:
        """Store the version, in place of the one with its number."""
        from rag_backend.infrastructure.database.models import SlideDraftVersionModel

        await self.session.merge(
            SlideDraftVersionModel(
                project_id=self.project_id,
                number=version.number,
                kind=version.kind.value,
                based_on=version.draft.based_on,
                slides=[slide.as_json() for slide in version.draft.slides or ()],
                saved_by=version.draft.user_id,
                started_at=version.started_at,
                saved_at=self.now(),
            )
        )
        await self.session.flush()

    async def drop_older_than(self, number: int) -> None:
        """Forget the versions before ``number``."""
        from rag_backend.infrastructure.database.models import SlideDraftVersionModel

        await self.session.execute(
            delete(SlideDraftVersionModel).where(
                SlideDraftVersionModel.project_id == self.project_id,
                SlideDraftVersionModel.number < number,
            )
        )


async def hold_carousel(session: AsyncSession, project_id: str) -> tuple[str, int]:
    """The phase status and lock version, fixed until the caller commits."""
    from rag_backend.infrastructure.database.models import CarouselProjectModel

    found = await session.execute(
        select(CarouselProjectModel.phase_status, CarouselProjectModel.lock_version)
        .where(CarouselProjectModel.id == project_id)
        .with_for_update()
    )
    phase_status, lock_version = found.one()
    return str(phase_status or ""), int(lock_version or 1)


__all__ = ["SqlDraftRows", "hold_carousel"]
