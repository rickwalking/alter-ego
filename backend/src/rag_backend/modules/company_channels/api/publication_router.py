"""``/carousels/{id}/company-instagram``: one carousel on the company's Instagram."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Path, Request, status
from fastapi.responses import FileResponse

from rag_backend.api.constants import ERR_IMAGE_NOT_FOUND, MEDIA_TYPE_JPEG
from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.domain.constants.rate_limits import RATE_LIMIT_PICTURES
from rag_backend.modules.company_channels.api.dependencies import Session, Work
from rag_backend.modules.company_channels.api.schemas import (
    InsurerApprovalRequest,
    PublicationResponse,
    ScheduleRequest,
)
from rag_backend.modules.company_channels.approvals import GivenApproval
from rag_backend.modules.company_channels.constants import (
    COMPANY_CHANNELS_TAG,
    PATH_INSURER_APPROVAL,
    PATH_PICTURE,
    PATH_PUBLICATION,
    PICTURE_NAME,
    RATE_LIMIT_PUBLICATION,
)
from rag_backend.modules.company_channels.pictures import picture_for

router = APIRouter(tags=[COMPANY_CHANNELS_TAG])
_HEADERS = {"Cache-Control": "no-store", "X-Robots-Tag": "noindex"}


@dataclass(frozen=True)
class _AskedPicture:
    """The key of a post and the name of one of its slides."""

    key: str
    name: Annotated[str, Path(pattern=PICTURE_NAME)]


@router.get(PATH_PUBLICATION, summary="The carousel on the company's Instagram")
async def read_publication(project_id: UUID, work: Work) -> PublicationResponse:
    """Whether it is out, waits or failed, and what is in its way."""
    return PublicationResponse.of(await work.publications.view(str(project_id)))


@router.post(
    PATH_PUBLICATION,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Publish the carousel now",
    responses={409: {"description": "It cannot go out; the code says why"}},
)
@limiter.limit(RATE_LIMIT_PUBLICATION)
async def publish_carousel(
    request: Request, project_id: UUID, work: Work
) -> PublicationResponse:
    """It is posted by the worker within a minute, once however often this is sent."""
    del request
    await work.publications.publish_now(work.person, str(project_id))
    await work.session.commit()
    return PublicationResponse.of(await work.publications.view(str(project_id)))


@router.put(
    PATH_PUBLICATION,
    summary="Publish the carousel at a time",
    responses={
        409: {"description": "It cannot go out; the code says why"},
        422: {"description": "The time is past or too far ahead"},
    },
)
async def schedule_carousel(
    project_id: UUID, wanted: ScheduleRequest, work: Work
) -> PublicationResponse:
    """Also moves one that waits."""
    await work.publications.schedule(work.person, str(project_id), wanted.at)
    await work.session.commit()
    return PublicationResponse.of(await work.publications.view(str(project_id)))


@router.delete(PATH_PUBLICATION, summary="Take back what waits")
async def cancel_publication(project_id: UUID, work: Work) -> PublicationResponse:
    """It can be published later, and does not go out by itself."""
    await work.publications.cancel(str(project_id))
    await work.session.commit()
    return PublicationResponse.of(await work.publications.view(str(project_id)))


@router.post(
    PATH_INSURER_APPROVAL,
    status_code=status.HTTP_201_CREATED,
    summary="Record that the insurer approved the carousel as it is",
    responses={
        409: {"description": "The content is another one, or a text is refused"},
        422: {"description": "The day is in the future"},
    },
)
async def record_insurer_approval(
    project_id: UUID, given: InsurerApprovalRequest, work: Work
) -> PublicationResponse:
    """It counts for this exact content: another text or picture needs another."""
    approval = GivenApproval(given.content, given.approved_on)
    await work.approvals.record(work.person, str(project_id), approval)
    await work.session.commit()
    return PublicationResponse.of(await work.publications.view(str(project_id)))


@router.delete(PATH_INSURER_APPROVAL, summary="Take the insurer's approval back")
async def withdraw_insurer_approval(
    project_id: UUID, work: Work
) -> PublicationResponse:
    """What waits does not go out without another one."""
    await work.approvals.take_back(work.person, str(project_id))
    await work.session.commit()
    return PublicationResponse.of(await work.publications.view(str(project_id)))


@router.get(
    PATH_PICTURE,
    summary="A slide for Instagram, while its post is being made",
    responses={404: {"description": "No such picture, or not now"}},
)
@limiter.limit(RATE_LIMIT_PICTURES)
async def read_publication_picture(
    request: Request, asked: Annotated[_AskedPicture, Depends()], session: Session
) -> FileResponse:
    """Open to whoever has the address, which only Instagram is given."""
    del request
    found = await picture_for(session, asked.key, asked.name)
    if found is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, ERR_IMAGE_NOT_FOUND)
    return FileResponse(found, media_type=MEDIA_TYPE_JPEG, headers=_HEADERS)


__all__ = ["router"]
