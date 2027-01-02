"""What the endpoints of a company's channels take and answer. No answer has a token."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from typing import TYPE_CHECKING, Self

from pydantic import AwareDatetime, SecretStr

from rag_backend.application.services.carousel.claims_gate import refused_words
from rag_backend.domain.models.carousel_presentation import SlideValidationViolation
from rag_backend.modules.company_channels.constants import ERR_ACCESS_ENDED
from rag_backend.modules.company_channels.infrastructure.channel_rows import (
    aware,
    aware_or_none,
)
from rag_backend.modules.company_channels.infrastructure.instagram_account import (
    InstagramAccount,
)
from rag_backend.modules.company_channels.insured import Insured
from rag_backend.modules.company_channels.publications import CarouselOnChannel

if TYPE_CHECKING:
    from rag_backend.infrastructure.database.models import CompanyChannelModel


@dataclass(frozen=True)
class CompanyRefusal:
    """Why the company may not publish at all, and which facts it has to state."""

    code: str | None = None
    missing: tuple[str, ...] = ()


_NOTHING = SecretStr("")


@dataclass(frozen=True)
class TokenRequest:
    """A token to check.

    A wrong one is refused later, with a code: the answer of a failed validation
    repeats what was sent.
    """

    token: SecretStr = _NOTHING


@dataclass(frozen=True)
class ConnectRequest(TokenRequest):
    """The token again, and the id of the account the check showed."""

    account_id: str = ""


@dataclass(frozen=True)
class AutomaticRequest:
    """Whether approved carousels go out by themselves."""

    automatic: bool


@dataclass(frozen=True)
class ScheduleRequest:
    """When a carousel goes out, with its time zone."""

    at: AwareDatetime


@dataclass(frozen=True)
class AccountResponse:
    """The account a token is for."""

    account_id: str
    account_name: str

    @classmethod
    def of(cls, account: InstagramAccount) -> Self:
        """From what Instagram said."""
        return cls(account_id=account.account_id, account_name=account.name)


@dataclass(frozen=True)
class ConnectionResponse:
    """The connection of the company at work; without one only ``connected``.

    ``refusal`` says why the company may not publish at all, connected or not.
    """

    connected: bool
    account_name: str | None = None
    connected_by: str | None = None
    connected_at: datetime | None = None
    expires_at: datetime | None = None
    automatic: bool = False
    problem: str | None = None
    renewal_problem: str | None = None
    refusal: str | None = None
    missing: tuple[str, ...] = ()

    @classmethod
    def of(cls, row: CompanyChannelModel | None, refused: CompanyRefusal) -> Self:
        """From the stored connection, whose token is not read."""
        if row is None:
            return cls(connected=False, refusal=refused.code, missing=refused.missing)
        over = aware(row.expires_at) <= datetime.now(UTC)
        return cls(
            connected=True,
            account_name=row.account_name,
            connected_by=row.connected_by_name,
            connected_at=aware(row.connected_at),
            expires_at=aware(row.expires_at),
            automatic=row.automatic,
            problem=row.problem or (ERR_ACCESS_ENDED if over else None),
            renewal_problem=row.renewal_problem,
            refusal=refused.code,
            missing=refused.missing,
        )


@dataclass(frozen=True)
class RefusedTextResponse:
    """A text the rules refuse: the rule, where it stands and its words.

    Without a ``slide`` it is the caption or a post, which ``field`` names.
    """

    code: str
    slide: int | None
    language: str | None
    field: str | None
    words: str

    @classmethod
    def of(cls, found: SlideValidationViolation) -> Self:
        """From what the rules said."""
        return cls(
            code=found.code,
            slide=found.slide_index,
            language=found.locale,
            field=found.field,
            words=refused_words(found),
        )


@dataclass(frozen=True)
class ProofResponse:
    """The file of an approval; nobody here read it."""

    name: str
    size: int


@dataclass(frozen=True)
class GivenApprovalResponse:
    """An approval somebody recorded.

    ``current`` unless the content changed since or its ``proof`` cannot be read.
    """

    id: str
    proof: ProofResponse | None
    insurer: str
    approver_name: str
    approver_role: str
    approved_on: date
    recorded_by: str
    recorded_at: datetime
    current: bool


@dataclass(frozen=True)
class InsuredResponse:
    """What was checked of a carousel with claim rules, and who has to approve it."""

    content: str
    insurer: str | None
    approver_name: str | None
    approver_role: str | None
    refused: list[RefusedTextResponse]
    approval: GivenApprovalResponse | None

    @classmethod
    def of(cls, found: Insured | None) -> Self | None:
        """From the last look; None for a carousel whose claims nobody checks."""
        if found is None:
            return None
        row = found.approval
        return cls(
            content=found.content_hash,
            insurer=found.approver.insurer,
            approver_name=found.approver.name,
            approver_role=found.approver.role,
            refused=[RefusedTextResponse.of(each) for each in found.refused],
            approval=None
            if row is None
            else GivenApprovalResponse(
                id=row.id,
                proof=ProofResponse(row.proof_name, row.proof_size)
                if found.has_proof
                else None,
                insurer=row.insurer,
                approver_name=row.approver_name,
                approver_role=row.approver_role,
                approved_on=row.approved_on,
                recorded_by=row.recorded_by_name,
                recorded_at=aware(row.recorded_at),
                current=found.has_proof and row.content_hash == found.content_hash,
            ),
        )


@dataclass(frozen=True)
class PublicationResponse:
    """Where a carousel is on the company's Instagram, and why it cannot go out."""

    account_name: str | None = None
    automatic: bool = False
    refusal: str | None = None
    missing: tuple[str, ...] = ()
    insured: InsuredResponse | None = None
    state: str | None = None
    scheduled: bool = False
    due_at: datetime | None = None
    problem: str | None = None
    permalink: str | None = None
    published_at: datetime | None = None

    @classmethod
    def of(cls, seen: CarouselOnChannel) -> Self:
        """From what is stored about the carousel and the connection."""
        channel = seen.channel
        answer = cls(
            account_name=None if channel is None else channel.account_name,
            automatic=channel is not None and channel.automatic,
            refusal=seen.refusal,
            missing=seen.missing,
            insured=InsuredResponse.of(seen.insured),
        )
        row = seen.publication
        if row is None:
            return answer
        return replace(
            answer,
            state=row.state,
            scheduled=row.scheduled,
            due_at=aware_or_none(row.due_at),
            problem=row.problem,
            permalink=row.permalink,
            published_at=aware_or_none(row.published_at),
        )


__all__ = [
    "AccountResponse",
    "AutomaticRequest",
    "CompanyRefusal",
    "ConnectRequest",
    "ConnectionResponse",
    "PublicationResponse",
    "ScheduleRequest",
    "TokenRequest",
]
