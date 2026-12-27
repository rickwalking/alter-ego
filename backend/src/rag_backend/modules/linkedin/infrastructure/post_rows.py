"""The posts asked for, as rows. Each change names the states it may start from."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from uuid import uuid4

from sqlalchemy import ColumnElement, and_, delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.infrastructure.database.models.linkedin import LinkedInPostModel
from rag_backend.modules.linkedin.constants import (
    CLAIM_LIFETIME,
    PostLanguage,
    PostState,
    Problem,
)
from rag_backend.modules.linkedin.domain.models import Ask, Claimed, Post, PostKey
from rag_backend.modules.linkedin.domain.ports import Clock
from rag_backend.modules.linkedin.infrastructure.rows import NewRow, aware

_Row = LinkedInPostModel
_OPEN = (PostState.PUBLISHING, PostState.UNKNOWN)
"""A slow answer may still arrive after the post was closed as unknown."""


@dataclass(frozen=True)
class SqlPosts:
    """Reads and writes ``linkedin_posts``."""

    session: AsyncSession
    clock: Clock

    async def read(self, key: PostKey) -> Post:
        """What happened so far."""
        row = await self.session.scalar(
            select(_Row).where(_is(key)).execution_options(populate_existing=True)
        )
        return Post() if row is None else _post(row)

    async def ask(self, ask: Ask, at: datetime) -> bool:
        """Set it for ``at``; False while another state forbids it."""
        values = {
            "company_key": ask.company_key,
            "state": PostState.SCHEDULED.value,
            "scheduled_at": at,
            "claim_id": None,
            "claimed_at": None,
            "posting_at": None,
            "urn": None,
            "problem": None,
            "asked_by": ask.user_id,
            "changed_at": self.clock.now(),
        }
        key = {"project_id": ask.key.project_id, "language": ask.key.language.value}
        if await NewRow(_Row, key, values).insert_if_absent(self.session):
            return True
        return await self._change(and_(_is(ask.key), _in(ask.replaces)), values)

    async def cancel(self, key: PostKey) -> bool:
        """Drop a post that did not start yet."""
        gone = await self.session.execute(
            delete(_Row)
            .where(_is(key), _in([PostState.SCHEDULED]))
            .returning(_Row.project_id)
        )
        return gone.first() is not None

    async def due(self) -> Sequence[PostKey]:
        """The posts whose time has come."""
        rows = await self.session.execute(
            select(_Row.project_id, _Row.language)
            .where(_in([PostState.SCHEDULED]), _Row.scheduled_at <= self.clock.now())
            .order_by(_Row.scheduled_at)
        )
        return [PostKey(project, PostLanguage(lang)) for project, lang in rows]

    async def claim(self, key: PostKey) -> Claimed | None:
        """Take a due post, or None when someone else did."""
        now = self.clock.now()
        claim_id = str(uuid4())
        taken = await self._change(
            and_(_is(key), _in([PostState.SCHEDULED]), _Row.scheduled_at <= now),
            {
                "state": PostState.PUBLISHING.value,
                "claim_id": claim_id,
                "claimed_at": now,
                "changed_at": now,
            },
        )
        if not taken:
            return None
        row = await self.session.scalar(
            select(_Row).where(_is(key)).execution_options(populate_existing=True)
        )
        return None if row is None else _claimed(row)

    async def posting(self, claimed: Claimed) -> bool:
        """From here on LinkedIn may have posted; False when the claim was lost."""
        return await self._settle(claimed, {"posting_at": self.clock.now()})

    async def published(self, claimed: Claimed, urn: str) -> None:
        """It is on LinkedIn."""
        await self._settle(
            claimed,
            {"state": PostState.PUBLISHED.value, "urn": urn or None, "problem": None},
        )

    async def failed(self, claimed: Claimed, problem: Problem) -> None:
        """Nothing was posted."""
        await self._settle(
            claimed, {"state": PostState.FAILED.value, "problem": problem.value}
        )

    async def lost(self, claimed: Claimed) -> None:
        """Nobody knows whether it was posted."""
        await self._settle(claimed, {"state": PostState.UNKNOWN.value})

    async def close_stale(self) -> Sequence[Claimed]:
        """Close the posts whose sender went away.

        Before the mark nothing was posted. After it, a person has to look.
        """
        failed = {"state": PostState.FAILED.value, "problem": Problem.INTERRUPTED.value}
        unknown = {"state": PostState.UNKNOWN.value}
        return [
            *await self._close(_Row.posting_at.is_(None), failed),
            *await self._close(_Row.posting_at.is_not(None), unknown),
        ]

    async def commit(self) -> None:
        """Keep what changed, and hold nothing while LinkedIn works."""
        await self.session.commit()

    async def _close(
        self, marked: ColumnElement[bool], values: Mapping[str, object]
    ) -> list[Claimed]:
        now = self.clock.now()
        rows = await self.session.execute(
            update(_Row)
            .where(_in([PostState.PUBLISHING]), marked)
            .where(_Row.claimed_at < now - CLAIM_LIFETIME)
            .values(**values, changed_at=now)
            .returning(
                _Row.project_id,
                _Row.language,
                _Row.claim_id,
                _Row.company_key,
                _Row.asked_by,
            )
            .execution_options(synchronize_session=False)
        )
        return [
            Claimed(
                key=PostKey(project, PostLanguage(language)),
                claim_id=claim_id or "",
                company_key=company_key,
                user_id=user_id,
            )
            for project, language, claim_id, company_key, user_id in rows
        ]

    async def _settle(self, claimed: Claimed, values: Mapping[str, object]) -> bool:
        """Change the row while it still belongs to this sender."""
        states = [PostState.PUBLISHING] if "posting_at" in values else _OPEN
        mine = and_(_is(claimed.key), _Row.claim_id == claimed.claim_id, _in(states))
        return await self._change(mine, {**values, "changed_at": self.clock.now()})

    async def _change(
        self, where: ColumnElement[bool], values: Mapping[str, object]
    ) -> bool:
        changed = await self.session.execute(
            update(_Row)
            .where(where)
            .values(**values)
            .returning(_Row.project_id)
            .execution_options(synchronize_session=False)
        )
        return changed.first() is not None


def _is(key: PostKey) -> ColumnElement[bool]:
    return and_(_Row.project_id == key.project_id, _Row.language == key.language.value)


def _in(states: Collection[PostState]) -> ColumnElement[bool]:
    return _Row.state.in_([state.value for state in states])


def _claimed(row: LinkedInPostModel) -> Claimed:
    return Claimed(
        key=PostKey(row.project_id, PostLanguage(row.language)),
        claim_id=row.claim_id or "",
        company_key=row.company_key,
        user_id=row.asked_by,
    )


def _post(row: LinkedInPostModel) -> Post:
    return Post(
        state=PostState(row.state),
        scheduled_at=aware(row.scheduled_at),
        urn=row.urn or "",
        problem=None if row.problem is None else Problem(row.problem),
    )


__all__ = ["SqlPosts"]
