"""``/admin/companies``: the owner invites people and says what each company may use.

``GET /business-profile/choices`` lists the companies the dashboard can switch to, and
``/business-profile/answers`` is how a company's own people change their studio.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status

from rag_backend.api.constants import ERR_CODE_USER_EMAIL_EXISTS
from rag_backend.api.dependencies.auth import (
    require_admin,
    require_editor_or_admin,
)
from rag_backend.api.middleware.coded_error_handler import CodedHTTPException
from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.modules.business_profile import chosen_profile
from rag_backend.modules.studio_companies.api.dependencies import Inviting, Session
from rag_backend.modules.studio_companies.api.document_router import (
    router as document_router,
)
from rag_backend.modules.studio_companies.api.rubric_router import (
    router as rubric_router,
)
from rag_backend.modules.studio_companies.api.schemas import (
    CompaniesResponse,
    CompanyChoiceResponse,
    InvitationLinkResponse,
    InviteRequest,
)
from rag_backend.modules.studio_companies.companies import (
    answers_for,
    change_answers,
    studio_choices,
)
from rag_backend.modules.studio_companies.constants import (
    PATH_COMPANIES,
    PATH_COMPANY_CHOICES,
    PATH_COMPANY_INVITATION,
    PATH_COMPANY_LIMITS,
    PATH_STUDIO_ANSWERS,
    RATE_LIMIT_COMPANIES,
    STUDIO_COMPANIES_TAG,
)
from rag_backend.modules.studio_companies.domain.answers import StudioAnswers
from rag_backend.modules.studio_companies.domain.limits import Limits
from rag_backend.modules.studio_companies.invitations import (
    Invited,
    invite,
    renew,
    withdraw,
)
from rag_backend.modules.studio_companies.overview import overview, set_limits

router = APIRouter(tags=[STUDIO_COMPANIES_TAG])
router.include_router(rubric_router)
router.include_router(document_router)


@router.get(
    PATH_COMPANY_CHOICES,
    dependencies=[Depends(require_admin)],
    summary="List the companies an administrator can choose",
)
async def list_company_choices(session: Session) -> list[CompanyChoiceResponse]:
    """The deployment's own profile first, then the companies that work here."""
    return [
        CompanyChoiceResponse(key=company.key, display_name=company.display_name)
        for company in await studio_choices(session)
    ]


@router.get(
    PATH_COMPANIES,
    dependencies=[Depends(require_admin)],
    summary="Every company, what it used and what it may use",
)
async def list_companies(session: Session) -> CompaniesResponse:
    """The companies, who was invited, and the ceiling of all together."""
    return CompaniesResponse.of(await overview(session))


@router.put(
    PATH_COMPANY_LIMITS,
    dependencies=[Depends(require_admin)],
    summary="Set what a company may use, or pause it",
)
async def change_company_limits(key: str, body: Limits, session: Session) -> Limits:
    """It counts from the next request on; what runs already ends normally."""
    await set_limits(session, key, body)
    await session.commit()
    return body


@router.post(
    PATH_COMPANIES,
    status_code=status.HTTP_201_CREATED,
    summary="Invite a person to set up a studio",
    responses={409: {"description": "The email has a user already"}},
)
@limiter.limit(RATE_LIMIT_COMPANIES)
async def invite_company(
    request: Request,
    body: InviteRequest,
    inviting: Annotated[Inviting, Depends()],
) -> InvitationLinkResponse:
    """The link is in this answer only; nobody can read it again."""
    del request
    if await inviting.users.get_by_email(body.email) is not None:
        raise CodedHTTPException(
            status.HTTP_409_CONFLICT,
            ERR_CODE_USER_EMAIL_EXISTS,
            ERR_CODE_USER_EMAIL_EXISTS,
        )
    link = await invite(
        inviting.session,
        Invited(body.name, body.email, str(inviting.owner.id), body.limits),
    )
    await inviting.session.commit()
    return InvitationLinkResponse.of(link)


@router.post(
    PATH_COMPANY_INVITATION,
    dependencies=[Depends(require_admin)],
    summary="Make another link for an invited person",
)
async def renew_invitation(key: str, session: Session) -> InvitationLinkResponse:
    """The link before stops working."""
    link = await renew(session, key)
    await session.commit()
    return InvitationLinkResponse.of(link)


@router.delete(
    PATH_COMPANY_INVITATION,
    dependencies=[Depends(require_admin)],
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Take an unused invitation back",
)
async def withdraw_invitation(key: str, session: Session) -> None:
    """The link stops working and the invitation leaves the list."""
    await withdraw(session, key)
    await session.commit()


@router.get(
    PATH_STUDIO_ANSWERS,
    dependencies=[Depends(require_editor_or_admin)],
    summary="What the studio was set up with",
)
async def read_studio_answers(session: Session) -> StudioAnswers:
    """The answers of the company the request works as."""
    return await answers_for(session, chosen_profile().key)


@router.put(
    PATH_STUDIO_ANSWERS,
    dependencies=[Depends(require_editor_or_admin)],
    summary="Set the studio up again",
)
async def change_studio_answers(body: StudioAnswers, session: Session) -> StudioAnswers:
    """It counts for new carousels; those made before stay as they are."""
    await change_answers(session, chosen_profile().key, body)
    await session.commit()
    return body


__all__ = ["router"]
