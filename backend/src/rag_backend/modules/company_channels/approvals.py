"""Record that the insurer approved one exact content of a carousel, or take it back.

The studio cannot ask the insurer. It stores who of the company says so, whom of the
insurer they name, the day, and the file that shows it, tied to the content as it was.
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
    ProofUnknownError,
    TimeRefusedError,
)
from rag_backend.modules.company_channels.infrastructure.approval_rows import (
    ensure_room,
    readable_proof,
    standing_approval,
    withdraw_approvals,
)
from rag_backend.modules.company_channels.insured import (
    Insured,
    InsuredRefusedError,
    WorkflowStates,
)
from rag_backend.modules.company_channels.proofs import (
    Proof,
    SentProof,
    check_proof,
)
from rag_backend.modules.company_channels.readiness import (
    company_carousel,
    content_to_publish,
)


@dataclass(frozen=True)
class GivenApproval:
    """The content the page showed, the day of the approval, and what shows it."""

    content: str
    approved_on: date
    proof: SentProof | None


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
        proof = await check_proof(given.proof)
        insured = await self._look(project_id)
        if insured.refused:
            raise InsuredRefusedError(ERR_TEXTS_REFUSED, insured)
        if insured.content_hash != given.content:
            raise NotPublishableError(ERR_OTHER_CONTENT)
        await ensure_room(self.session, project_id)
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
                proof=proof.raw,
                proof_sha256=proof.sha256,
                proof_size=len(proof.raw),
                proof_kind=proof.kind,
                proof_name=proof.name,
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

    async def open_proof(self, project_id: str, approval_id: str) -> Proof:
        """The file of an approval of this carousel, also of one that counts no more."""
        from rag_backend.infrastructure.database.models import InsurerApprovalModel

        await company_carousel(self.session, self.company, project_id)
        row = await self.session.get(InsurerApprovalModel, approval_id)
        if row is None or (row.company_key, row.carousel_project_id) != (
            self.company,
            project_id,
        ):
            raise ProofUnknownError
        raw = await readable_proof(self.session, row)
        if raw is None:
            raise ProofUnknownError
        return Proof(raw, row.proof_sha256, row.proof_kind, row.proof_name)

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
