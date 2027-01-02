"""Bodies and answers of the companies' endpoints."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Annotated, Literal, Self
from uuid import NAMESPACE_URL, uuid5

from pydantic import (
    AfterValidator,
    BaseModel,
    EmailStr,
    Field,
    StringConstraints,
)

from rag_backend.api.schemas.persona_rubric import QualityRubricResponse
from rag_backend.domain.constants import MIN_PASSWORD_LENGTH
from rag_backend.domain.constants.carousel_rubric import (
    RUBRIC_CRITERION_NAME_MAX_CHARS,
    RUBRIC_CRITERION_TEXT_MAX_CHARS,
    RUBRIC_MAX_CRITERIA,
    RUBRIC_NAME_MAX_CHARS,
)
from rag_backend.modules.business_profile import (
    BusinessProfile,
    rubric_fields,
    starting_rubric,
)
from rag_backend.modules.studio_companies.constants import (
    BYTES_IN_MEGABYTE,
    MOST_DOCUMENT_BYTES,
    MOST_DOCUMENT_PAGES,
    MOST_DOCUMENTS_KEPT,
)
from rag_backend.modules.studio_companies.domain.answers import StudioAnswers
from rag_backend.modules.studio_companies.domain.limits import Limits, Used
from rag_backend.modules.studio_companies.infrastructure.document_rows import (
    ListedDocument,
)
from rag_backend.modules.studio_companies.invitations import NewLink
from rag_backend.modules.studio_companies.overview import (
    Overview,
    SeenCompany,
    WaitingCompany,
)
from rag_backend.modules.studio_companies.rubrics import WantedCriterion, WantedRubric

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


def _one_line(text: str) -> str:
    """A prompt prints each text on a line of its own, so none may start another."""
    return " ".join(text.split())


_Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1),
    AfterValidator(_one_line),
]
_Text = Annotated[
    str,
    Field(max_length=RUBRIC_CRITERION_TEXT_MAX_CHARS),
    AfterValidator(_one_line),
]
_Share = Annotated[float, Field(ge=0.0, le=1.0, allow_inf_nan=False)]


class CompanyCriterionInput(BaseModel):
    """One thing to score from 0 to 100; ``prompt_template`` tells the judge how."""

    name: Annotated[_Name, Field(max_length=RUBRIC_CRITERION_NAME_MAX_CHARS)]
    description: _Text = ""
    weight: _Share
    min_threshold: _Share
    prompt_template: _Text = ""


class CompanyRubricInput(BaseModel):
    """A rubric of a company. It is for carousels and is never the usual one."""

    name: Annotated[_Name, Field(max_length=RUBRIC_NAME_MAX_CHARS)]
    description: _Text | None = None
    criteria: list[CompanyCriterionInput] = Field(
        ..., min_length=1, max_length=RUBRIC_MAX_CRITERIA
    )

    def wanted(self) -> WantedRubric:
        """The same, for the module."""
        return WantedRubric(
            name=self.name,
            description=self.description,
            criteria=tuple(
                WantedCriterion(
                    name=each.name,
                    description=each.description,
                    guidance=each.prompt_template,
                    weight=each.weight,
                    min_threshold=each.min_threshold,
                )
                for each in self.criteria
            ),
        )


class CompanyRubricsResponse(BaseModel):
    """The rubric of the studio first, as the default one, then the company's own."""

    items: list[QualityRubricResponse]
    total: int

    @classmethod
    def of(cls, items: list[QualityRubricResponse]) -> Self:
        """The list and how many there are."""
        return cls(items=items, total=len(items))


def not_stored_yet(profile: BusinessProfile) -> list[QualityRubricResponse]:
    """The rubric the company starts with, before its first carousel stores it."""
    first = starting_rubric(profile)
    if first is None:
        return []
    now = datetime.now(UTC)
    return [
        QualityRubricResponse.model_validate({
            **rubric_fields(first),
            "id": uuid5(NAMESPACE_URL, first.name),
            "is_default": True,
            "created_at": now,
            "updated_at": now,
            "version": 1,
        })
    ]


class CompanyDocumentResponse(BaseModel):
    """One document, without its text. It is stored only when it can be used."""

    id: str
    title: str
    kind: str
    pages: int | None
    characters: int
    state: Literal["ready"] = "ready"
    created_at: datetime

    @classmethod
    def of(cls, document: ListedDocument) -> Self:
        """What the company's people see of it."""
        return cls(**vars(document))


class DocumentLimitsResponse(BaseModel):
    """How many documents a company may have, and how large each may be."""

    documents: int = MOST_DOCUMENTS_KEPT
    megabytes: int = MOST_DOCUMENT_BYTES // BYTES_IN_MEGABYTE
    pages: int = MOST_DOCUMENT_PAGES


class CompanyDocumentsResponse(BaseModel):
    """The documents of the company and its limits."""

    items: list[CompanyDocumentResponse]
    total: int
    limits: DocumentLimitsResponse

    @classmethod
    def of(cls, documents: Sequence[ListedDocument]) -> Self:
        """The whole list."""
        items = [CompanyDocumentResponse.of(each) for each in documents]
        return cls(items=items, total=len(items), limits=DocumentLimitsResponse())


__all__ = [
    "AcceptInvitationRequest",
    "AcceptedInvitationResponse",
    "CompaniesResponse",
    "CompanyChoiceResponse",
    "CompanyCriterionInput",
    "CompanyDocumentResponse",
    "CompanyDocumentsResponse",
    "CompanyRubricInput",
    "CompanyRubricsResponse",
    "InvitationLinkResponse",
    "InvitationResponse",
    "InviteRequest",
    "ReadInvitationRequest",
    "SeenCompanyResponse",
    "UsedResponse",
    "WaitingCompanyResponse",
    "not_stored_yet",
]
