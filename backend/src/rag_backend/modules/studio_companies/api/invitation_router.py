"""``/invitations``: what the invited person does, before they have a user.

The token travels in the body, never in the address, so no log keeps it.
"""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request, status

from rag_backend.api.constants import ERR_CODE_USER_EMAIL_EXISTS
from rag_backend.api.middleware.coded_error_handler import CodedHTTPException
from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.domain.constants.auth import ROLE_EDITOR
from rag_backend.modules.identity import CreateUserInput, UserAlreadyExistsError
from rag_backend.modules.studio_companies.api.dependencies import Joining
from rag_backend.modules.studio_companies.api.schemas import (
    AcceptedInvitationResponse,
    AcceptInvitationRequest,
    InvitationResponse,
    ReadInvitationRequest,
)
from rag_backend.modules.studio_companies.constants import (
    PATH_INVITATION_ACCEPT,
    PATH_INVITATION_READ,
    RATE_LIMIT_INVITATION,
    STUDIO_COMPANIES_TAG,
)
from rag_backend.modules.studio_companies.invitations import read_invitation, set_up

router = APIRouter(tags=[STUDIO_COMPANIES_TAG])


@router.post(PATH_INVITATION_READ, summary="Open the link of an invitation")
@limiter.limit(RATE_LIMIT_INVITATION)
async def open_invitation(
    request: Request,
    body: ReadInvitationRequest,
    joining: Annotated[Joining, Depends()],
) -> InvitationResponse:
    """Who invites and what for; every link that does not work gets one answer."""
    del request
    invitation = await read_invitation(joining.session, body.token)
    owner = await joining.users.get_by_id(UUID(invitation.invited_by))
    return InvitationResponse(
        name=invitation.name,
        email=invitation.email,
        invited_by="" if owner is None else owner.full_name,
        expires_at=invitation.expires_at,
    )


@router.post(
    PATH_INVITATION_ACCEPT,
    status_code=status.HTTP_201_CREATED,
    summary="Set up the studio and its first user",
    responses={409: {"description": "The email has a user already"}},
)
@limiter.limit(RATE_LIMIT_INVITATION)
async def accept_invitation(
    request: Request,
    body: AcceptInvitationRequest,
    joining: Annotated[Joining, Depends()],
) -> AcceptedInvitationResponse:
    """The link, the studio and the user are stored together or not at all."""
    del request
    invitation = await read_invitation(joining.session, body.token)
    key = await set_up(joining.session, body.token, body.answers)
    try:
        created = await joining.identity.admin.create(
            CreateUserInput(
                email=invitation.email,
                full_name=body.answers.name,
                role=ROLE_EDITOR,
                password=body.password,
                company_key=key,
                chose_password=True,
            )
        )
    except UserAlreadyExistsError as exc:
        raise CodedHTTPException(
            status.HTTP_409_CONFLICT,
            ERR_CODE_USER_EMAIL_EXISTS,
            ERR_CODE_USER_EMAIL_EXISTS,
        ) from exc
    return AcceptedInvitationResponse(email=created.email)


__all__ = ["router"]
