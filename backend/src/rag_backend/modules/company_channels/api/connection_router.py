"""``/business-profile/instagram``: the Instagram account of the company at work.

Every person of a company with the role that creates carousels may connect, replace and
disconnect it, and who did is shown. The token is taken and never given back.
"""

from __future__ import annotations

from fastapi import APIRouter, Request, status

from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.modules.business_profile import (
    InsuranceFactsMissingError,
    PublicationRefusedError,
    chosen_profile,
    ensure_company_may_publish,
)
from rag_backend.modules.company_channels.api.dependencies import Work
from rag_backend.modules.company_channels.api.schemas import (
    AccountResponse,
    AutomaticRequest,
    CompanyRefusal,
    ConnectionResponse,
    ConnectRequest,
    TokenRequest,
)
from rag_backend.modules.company_channels.connections import SentToken
from rag_backend.modules.company_channels.constants import (
    COMPANY_CHANNELS_TAG,
    PATH_CONNECTION,
    PATH_CONNECTION_AUTOMATIC,
    PATH_CONNECTION_CHECK,
    RATE_LIMIT_CHECK,
)
from rag_backend.modules.company_channels.infrastructure.channel_rows import channel_of

router = APIRouter(tags=[COMPANY_CHANNELS_TAG])


async def _shown(work: Work) -> ConnectionResponse:
    refused = CompanyRefusal()
    try:
        ensure_company_may_publish(chosen_profile())
    except InsuranceFactsMissingError as exc:
        refused = CompanyRefusal(exc.code, exc.missing)
    except PublicationRefusedError as exc:
        refused = CompanyRefusal(exc.code)
    row = await channel_of(work.session, work.instagram.slot)
    return ConnectionResponse.of(row, refused)


@router.get(PATH_CONNECTION, summary="The Instagram connection of the company")
async def read_connection(work: Work) -> ConnectionResponse:
    """The account, who connected it, and whether it still works."""
    return await _shown(work)


@router.post(
    PATH_CONNECTION_CHECK,
    summary="Ask Instagram which account a token is for",
    responses={
        422: {"description": "The token cannot be used; the code says why"},
        503: {"description": "Instagram does not answer, or channels are off here"},
    },
)
@limiter.limit(RATE_LIMIT_CHECK)
async def check_token(
    request: Request, sent: TokenRequest, work: Work
) -> AccountResponse:
    """Nothing is stored."""
    del request
    return AccountResponse.of(await work.instagram.check(sent.token))


@router.put(
    PATH_CONNECTION,
    summary="Connect the account, or replace the connection",
    responses={
        422: {"description": "The token cannot be used, or is for another account"},
        503: {"description": "Instagram does not answer, or channels are off here"},
    },
)
@limiter.limit(RATE_LIMIT_CHECK)
async def connect_account(
    request: Request, sent: ConnectRequest, work: Work
) -> ConnectionResponse:
    """The token is checked again and stored encrypted."""
    del request
    token = SentToken(sent.token, sent.account_id)
    await work.instagram.connect(work.person, token)
    await work.session.commit()
    return await _shown(work)


@router.put(PATH_CONNECTION_AUTOMATIC, summary="Publish by itself after the approval")
async def set_automatic(wanted: AutomaticRequest, work: Work) -> ConnectionResponse:
    """What is approved already does not go out by itself."""
    await work.instagram.publish_by_itself(on=wanted.automatic)
    await work.session.commit()
    return await _shown(work)


@router.delete(
    PATH_CONNECTION,
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Disconnect the account",
)
async def disconnect_account(work: Work) -> None:
    """The token is deleted and what waits for it does not go out."""
    await work.instagram.disconnect()
    await work.session.commit()


__all__ = ["router"]
