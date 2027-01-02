"""Record that the insurer approved one exact content of a carousel, or take it back.

The studio cannot ask the insurer. It stores who of the company says so, whom of the
insurer they name, and the day, tied to the content as it was.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime
from uuid import uuid4
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.models import User
from rag_backend.modules.business_profile import InsurerApprover, chosen_profile
from rag_backend.modules.company_channels.constants import (
    APPROVAL_TIMEZONE,
    ERR_APPROVAL_DATE,
    ERR_INSURER_APPROVAL,
    ERR_NO_APPROVAL_NEEDED,
    ERR_OTHER_CONTENT,
    ERR_TEXTS_REFUSED,
)
from rag_backend.modules.company_channels.domain.errors import (
    ChannelError,
    NotPublishableError,
    TimeRefusedError,
)
from rag_backend.modules.company_channels.infrastructure.approval_rows import (
    standing_approval,
    withdraw_approvals,
)
from rag_backend.modules.company_channels.insured import (
    Insured,
    InsuredRefusedError,
    WorkflowStates,
)
from rag_backend.modules.company_channels.readiness import (
    company_carousel,
    content_to_publish,
)


@dataclass(frozen=True)
class GivenApproval:
    """The content the page showed, and the day the insurer approved it."""

    content: str
    approved_on: date


@dataclass(frozen=True)
class InsurerApprovals:
    """The approvals of the company at work."""

    session: AsyncSession
    company: str
    states: WorkflowStates | None

    async def record(self, person: User, project_id: str, given: GivenApproval) -> None:
        """Store it, for what is saved now and was shown; the caller commits."""
        from rag_backend.infrastructure.database.models import InsurerApprovalModel

        if given.approved_on > datetime.now(ZoneInfo(APPROVAL_TIMEZONE)).date():
            raise TimeRefusedError(ERR_APPROVAL_DATE)
        insured = await self._look(project_id)
        if insured.refused:
            raise InsuredRefusedError(ERR_TEXTS_REFUSED, insured)
        if insured.content_hash != given.content:
            raise NotPublishableError(ERR_OTHER_CONTENT)
        approver = chosen_profile().gates.approver or InsurerApprover()
        self.session.add(
            InsurerApprovalModel(
                id=str(uuid4()),
                carousel_project_id=project_id,
                company_key=self.company,
                content_hash=insured.content_hash,
                insurer=approver.insurer,
                approver_name=approver.name,
                approver_role=approver.role,
                approved_on=given.approved_on,
                recorded_by=str(person.id),
                recorded_by_name=person.full_name,
                recorded_at=datetime.now(UTC),
            )
        )
        await self.session.flush()

    async def take_back(self, person: User, project_id: str) -> None:
        """Mark it as taken back; the caller commits."""
        await company_carousel(self.session, self.company, project_id)
        row = await standing_approval(self.session, self.company, project_id)
        if row is None:
            raise ChannelError(ERR_INSURER_APPROVAL)
        await withdraw_approvals(self.session, row, str(person.id))

    async def _look(self, project_id: str) -> Insured:
        carousel = await company_carousel(self.session, self.company, project_id)
        try:
            content = await content_to_publish(self.session, carousel, self.states)
        except InsuredRefusedError as exc:
            return exc.insured
        if content.insured is None:
            raise NotPublishableError(ERR_NO_APPROVAL_NEEDED)
        return content.insured


__all__ = ["GivenApproval", "InsurerApprovals"]
