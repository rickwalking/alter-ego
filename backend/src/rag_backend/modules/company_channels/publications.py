"""Publish a carousel now, at a time, or not after all: what a person asks for.

Nothing is posted here. A request is a row whose time has come or will come, and the
worker posts it, so a click, a retry and a restart end in the same one post.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.models import User
from rag_backend.modules.company_channels.constants import (
    CHANNEL_INSTAGRAM,
    ERR_ALREADY_PUBLISHED,
    ERR_BEING_PUBLISHED,
    ERR_NOTHING_WAITS,
    ERR_TIME_PAST,
    ERR_TIME_TOO_FAR,
    FURTHEST_SCHEDULE,
    ORIGIN_AUTOMATIC,
    ORIGIN_PERSON,
    STATE_LEFT_OUT,
    STATE_PUBLISHED,
    STATE_PUBLISHING,
    STATE_WAITING,
)
from rag_backend.modules.company_channels.domain.errors import (
    ChannelError,
    FactsMissingError,
    NotConnectedError,
    NotPublishableError,
    TimeRefusedError,
)
from rag_backend.modules.company_channels.infrastructure.channel_rows import channel_of
from rag_backend.modules.company_channels.infrastructure.publication_rows import (
    add_publication,
    change_publication,
    publication_of,
    still_open,
)
from rag_backend.modules.company_channels.infrastructure.vault import Slot
from rag_backend.modules.company_channels.insured import (
    Insured,
    InsuredRefusedError,
    WorkflowStates,
)
from rag_backend.modules.company_channels.readiness import (
    company_carousel,
    content_to_publish,
)

if TYPE_CHECKING:
    from rag_backend.infrastructure.database.models import (
        CompanyChannelModel,
        CompanyPublicationModel,
    )


@dataclass(frozen=True)
class CarouselOnChannel:
    """What the page of a carousel shows; ``refusal`` says why it cannot go out."""

    channel: CompanyChannelModel | None
    publication: CompanyPublicationModel | None
    refusal: str | None
    missing: tuple[str, ...] = ()
    insured: Insured | None = None


@dataclass(frozen=True)
class CompanyPublications:
    """The carousels of the company at work on one channel."""

    session: AsyncSession
    company: str
    states: WorkflowStates | None = None
    channel: str = CHANNEL_INSTAGRAM

    @property
    def slot(self) -> Slot:
        """Whose channel it is."""
        return Slot(self.company, self.channel)

    async def view(self, project_id: str) -> CarouselOnChannel:
        """Where the carousel is, and what is in its way."""
        refusal: str | None = None
        insured: Insured | None = None
        missing: tuple[str, ...] = ()
        try:
            insured = await self._ensure_content(project_id)
            await self._ensure_connected()
        except InsuredRefusedError as exc:
            refusal, insured = exc.code, exc.insured
        except FactsMissingError as exc:
            refusal, missing = exc.code, exc.missing
        except NotPublishableError as exc:
            refusal = exc.code
        except NotConnectedError as exc:
            refusal = exc.code
        return CarouselOnChannel(
            channel=await channel_of(self.session, self.slot),
            publication=await publication_of(self.session, project_id, self.channel),
            refusal=refusal,
            missing=missing,
            insured=insured,
        )

    async def publish_now(self, person: User, project_id: str) -> None:
        """Ask for the post at once; the caller commits."""
        await self._ask(person, project_id, None)

    async def schedule(self, person: User, project_id: str, at: datetime) -> None:
        """Ask for the post at a time, or move it there; the caller commits."""
        now = datetime.now(UTC)
        if at <= now:
            raise TimeRefusedError(ERR_TIME_PAST)
        if at > now + FURTHEST_SCHEDULE:
            raise TimeRefusedError(ERR_TIME_TOO_FAR)
        await self._ask(person, project_id, at.astimezone(UTC))

    async def cancel(self, project_id: str) -> None:
        """Take back what waits. It does not go out by itself either."""
        await company_carousel(self.session, self.company, project_id)
        row = await publication_of(self.session, project_id, self.channel)
        if row is None or row.state != STATE_WAITING:
            raise ChannelError(_why_closed(row) or ERR_NOTHING_WAITS)
        values: dict[str, object] = {
            "state": STATE_LEFT_OUT,
            "origin": ORIGIN_AUTOMATIC,
            "scheduled": False,
            "due_at": None,
            "problem": None,
            "pictures_key": None,
            "pictures_until": None,
        }
        await self._change(project_id, values)

    async def _ensure_content(self, project_id: str) -> Insured | None:
        carousel = await company_carousel(self.session, self.company, project_id)
        content = await content_to_publish(self.session, carousel, self.states)
        return content.insured

    async def _ensure_connected(self) -> None:
        row = await channel_of(self.session, self.slot)
        if row is None:
            raise NotConnectedError
        if row.problem is not None:
            raise NotPublishableError(row.problem)

    async def _ask(self, person: User, project_id: str, at: datetime | None) -> None:
        await self._ensure_content(project_id)
        await self._ensure_connected()
        values: dict[str, object] = {
            "state": STATE_WAITING,
            "origin": ORIGIN_PERSON,
            "asked_by": str(person.id),
            "scheduled": at is not None,
            "due_at": at or datetime.now(UTC),
            "attempts": 0,
            "problem": None,
            "claimed_at": None,
        }
        if await self._first(project_id, values):
            return
        await self._change(project_id, values)

    async def _first(self, project_id: str, values: dict[str, object]) -> bool:
        """Store the first request for the carousel; False when there was one."""
        from rag_backend.infrastructure.database.models import CompanyPublicationModel

        if await publication_of(self.session, project_id, self.channel) is not None:
            return False
        row = CompanyPublicationModel(
            carousel_project_id=project_id,
            channel=self.channel,
            company_key=self.company,
            **values,
        )
        return await add_publication(self.session, row)

    async def _change(self, project_id: str, values: dict[str, object]) -> None:
        where = still_open(project_id, self.slot)
        if await change_publication(self.session, where, values):
            return
        row = await publication_of(self.session, project_id, self.channel)
        raise ChannelError(_why_closed(row) or ERR_BEING_PUBLISHED)


def _why_closed(row: CompanyPublicationModel | None) -> str | None:
    """Why a person cannot change the row any more."""
    if row is None:
        return None
    closed = {
        STATE_PUBLISHED: ERR_ALREADY_PUBLISHED,
        STATE_PUBLISHING: ERR_BEING_PUBLISHED,
    }
    return closed.get(row.state)


__all__ = ["CarouselOnChannel", "CompanyPublications"]
