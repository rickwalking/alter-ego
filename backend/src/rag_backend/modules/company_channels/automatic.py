"""Ask for the posts of companies that publish by themselves after the approval."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from rag_backend.infrastructure.logging import get_logger
from rag_backend.modules.business_profile import (
    CompanyChoiceError,
    PublicationRefusedError,
    chosen_profile,
    company_chosen,
    ensure_carousel_may_go_out,
)
from rag_backend.modules.company_channels.constants import LOG_STEP_FAILED
from rag_backend.modules.company_channels.domain.errors import NotPublishableError
from rag_backend.modules.company_channels.infrastructure.approval_rows import (
    standing_approval,
)
from rag_backend.modules.company_channels.infrastructure.channel_rows import all_slots
from rag_backend.modules.company_channels.infrastructure.publication_rows import (
    add_publication,
    approved_without_row,
    automatic_row,
    forget_unapproved,
)
from rag_backend.modules.company_channels.infrastructure.vault import Slot
from rag_backend.modules.company_channels.insured import WorkflowStates
from rag_backend.modules.company_channels.readiness import content_to_publish
from rag_backend.modules.studio_companies import open_for_member

if TYPE_CHECKING:
    from rag_backend.infrastructure.database.models import CarouselProjectModel

logger = get_logger()


@dataclass(frozen=True)
class AutomaticPublishing:
    """The worker's step that turns an approval into a request."""

    sessions: async_sessionmaker[AsyncSession]
    states: WorkflowStates | None = None

    async def run(self) -> None:
        """Look at each company that turned it on; one failure never stops another."""
        async with self.sessions() as session:
            slots = await all_slots(session, automatic=True)
        for slot in slots:
            try:
                await self._look_at(slot)
            except CompanyChoiceError:
                continue
            except Exception as exc:
                logger.warning(
                    LOG_STEP_FAILED,
                    company=slot.company,
                    error_type=type(exc).__name__,
                )

    async def _look_at(self, slot: Slot) -> None:
        opened = await open_for_member(slot.company)
        with company_chosen(opened.key, opened.profile):
            async with self.sessions() as session:
                await forget_unapproved(session, slot)
                for made in await approved_without_row(session, slot, finished=True):
                    await self._ask_for(session, made, slot)
                await session.commit()

    async def _ask_for(
        self, session: AsyncSession, made: CarouselProjectModel, slot: Slot
    ) -> None:
        """Note that it is due, or that a person has to ask for it.

        One that waits for the insurer's approval is looked at again in the next round.
        """
        due_at: datetime | None = datetime.now(UTC)
        try:
            if ensure_carousel_may_go_out(made, chosen_profile()):
                if await standing_approval(session, slot.company, str(made.id)) is None:
                    return
                await content_to_publish(session, made, self.states)
        except PublicationRefusedError:
            due_at = None
        except NotPublishableError:
            return
        await add_publication(session, automatic_row(made, slot, due_at))


__all__ = ["AutomaticPublishing"]
