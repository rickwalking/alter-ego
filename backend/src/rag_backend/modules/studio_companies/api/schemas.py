"""Bodies and answers of the companies' endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Self

from pydantic import BaseModel, EmailStr, Field, StringConstraints

from rag_backend.domain.constants import MIN_PASSWORD_LENGTH
from rag_backend.modules.studio_companies.domain.answers import StudioAnswers
from rag_backend.modules.studio_companies.domain.limits import Limits, Used
from rag_backend.modules.studio_companies.invitations import NewLink
from rag_backend.modules.studio_companies.overview import (
    Overview,
    SeenCompany,
    WaitingCompany,
)

_NAME = StringConstraints(strip_whitespace=True, min_length=2, max_length=60)
_TOKEN = StringConstraints(min_length=20, max_length=100)
_MAX_PASSWORD = 128

Token = Annotated[str, _TOKEN]


class CompanyChoiceResponse(BaseModel):
    """One company an administrator can choose in the dashboard."""

    key: str
    display_name: str


class UsedResponse(BaseModel):
    """What a company used today, and of carousels also this month."""

    carousels: int
    carousels_in_month: int
    images: int
    requests: int


class SeenCompanyResponse(BaseModel):
    """One company with its limits, or all of them together."""

    key: str
    name: str
    limits: Limits
    used: UsedResponse
    people: int
    since: datetime | None
    palette: list[str]

    @classmethod
    def of(cls, seen: SeenCompany) -> Self:
        """What the owner sees of it."""
        return cls(
            key=seen.key,
            name=seen.name,
            limits=seen.limits,
            used=UsedResponse(
                carousels=seen.used[Used.CAROUSELS],
                carousels_in_month=seen.used[Used.CAROUSELS_IN_MONTH],
                images=seen.used[Used.IMAGES],
                requests=seen.used[Used.REQUESTS],
            ),
            people=seen.people,
            since=seen.since,
            palette=list(seen.palette),
        )


class WaitingCompanyResponse(BaseModel):
    """Somebody who was invited and did not come in yet."""

    key: str
    name: str
    email: str
    limits: Limits
    created_at: datetime
    expires_at: datetime

    @classmethod
    def of(cls, waiting: WaitingCompany) -> Self:
        """What the owner sees of it."""
        return cls(**vars(waiting))


class CompaniesResponse(BaseModel):
    """Every company, the ceiling of all, and who was invited."""

    companies: list[SeenCompanyResponse]
    together: SeenCompanyResponse
    waiting: list[WaitingCompanyResponse]

    @classmethod
    def of(cls, seen: Overview) -> Self:
        """The whole list."""
        return cls(
            companies=[SeenCompanyResponse.of(each) for each in seen.companies],
            together=SeenCompanyResponse.of(seen.together),
            waiting=[WaitingCompanyResponse.of(each) for each in seen.waiting],
        )


class InviteRequest(BaseModel):
    """Who is invited, and what the studio may use from the start."""

    name: Annotated[str, _NAME]
    email: EmailStr
    limits: Limits


class InvitationLinkResponse(BaseModel):
    """The token of a new link. It is shown now and never again."""

    key: str
    token: str
    expires_at: datetime

    @classmethod
    def of(cls, link: NewLink) -> Self:
        """The link as it is shown."""
        return cls(key=link.company_key, token=link.token, expires_at=link.expires_at)


class ReadInvitationRequest(BaseModel):
    """The token of the link somebody opened."""

    token: Token


class InvitationResponse(BaseModel):
    """What the invited person sees before they answer."""

    name: str
    email: str
    invited_by: str
    expires_at: datetime


class AcceptInvitationRequest(BaseModel):
    """The answers and the password of the invited person."""

    token: Token
    answers: StudioAnswers
    password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=_MAX_PASSWORD)


class AcceptedInvitationResponse(BaseModel):
    """The email to sign in with."""

    email: str


__all__ = [
    "AcceptInvitationRequest",
    "AcceptedInvitationResponse",
    "CompaniesResponse",
    "CompanyChoiceResponse",
    "InvitationLinkResponse",
    "InvitationResponse",
    "InviteRequest",
    "ReadInvitationRequest",
    "SeenCompanyResponse",
    "UsedResponse",
    "WaitingCompanyResponse",
]
