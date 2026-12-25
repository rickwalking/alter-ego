"""Schedule an Instagram publish from the publish page (picker, schedule, cancel).

The same rules as the Telegram "Agendar": scheduling approves the final review
now and the worker publishes at the time. A carousel with an autopilot run is
scheduled through the run, so Telegram and the site show one schedule.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.constants import (
    ERR_CAROUSEL_NOT_FOUND,
    ERR_FORBIDDEN,
    ERR_NOT_AUTHENTICATED,
    ERR_NOT_FOUND,
)
from rag_backend.api.dependencies import require_editor_or_admin
from rag_backend.api.dependencies.database import get_db
from rag_backend.api.dependencies.resource_access import assert_carousel_access
from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.api.schemas.publish_schedule import (
    InstagramScheduleRequest,
    InstagramScheduleResponse,
    InstagramSlotDayResponse,
    InstagramSlotResponse,
    InstagramSlotsResponse,
)
from rag_backend.application.services.carousel.final_review_avatar import (
    ensure_avatar_to_publish,
)
from rag_backend.domain.constants.carousel_workflow import (
    ERR_CAROUSEL_NOT_COMPLETED,
    ERR_WORKFLOW_NOT_APPROVED_FOR_PUBLISH,
)
from rag_backend.domain.constants.rate_limits import RATE_LIMIT_CAROUSEL_PUBLISH
from rag_backend.domain.models import CarouselProject, CarouselStatus, User
from rag_backend.domain.protocols import CarouselRepository
from rag_backend.modules.autopilot import (
    STATUS_APPROVE_REFUSED,
    STATUS_NOT_ALLOWED,
    STATUS_NOT_SCHEDULED,
    STATUS_TIME_PAST,
    STATUS_TIME_TOO_FAR,
    SiteScheduleRequest,
    SiteScheduleResult,
    SiteSlotDay,
    schedule_site_publish,
    site_publish_schedulable,
    site_publish_slots,
    unschedule_site_publish,
)
from rag_backend.modules.business_profile import ensure_profile_can_publish

from .deps import get_carousel_repo
from .helpers import assert_carousel_artifacts_healthy
from .publish_checks import caption_to_publish

router = APIRouter()

_SCHEDULE_PATH = "/{project_id}/publish/instagram/schedule"
_SLOTS_PATH = "/{project_id}/publish/instagram/slots"
_HTTP_STATUS_BY_REFUSAL: dict[str, int] = {
    STATUS_TIME_PAST: 422,
    STATUS_TIME_TOO_FAR: 422,
    STATUS_NOT_ALLOWED: 409,
    STATUS_APPROVE_REFUSED: 409,
    STATUS_NOT_SCHEDULED: 409,
}
_OWNER_RESPONSES: dict[int | str, dict[str, object]] = {
    401: {"description": ERR_NOT_AUTHENTICATED},
    403: {"description": ERR_FORBIDDEN},
    404: {"description": ERR_NOT_FOUND},
}


@dataclass(frozen=True)
class ScheduleRouteDeps:
    """Caller, carousel id, repository, session and app state of one request."""

    user: User
    project_id: UUID
    repo: CarouselRepository
    db: AsyncSession
    app_state: object

    def action(self, at: datetime | None = None) -> SiteScheduleRequest:
        """The facade request for this carousel."""
        return SiteScheduleRequest(
            session=self.db,
            app_state=self.app_state,
            project_id=str(self.project_id),
            at=at,
        )


@dataclass(frozen=True)
class _Caller:
    user: User
    repo: CarouselRepository
    db: AsyncSession


def get_schedule_caller(
    user: Annotated[User, Depends(require_editor_or_admin)],
    repo: Annotated[CarouselRepository, Depends(get_carousel_repo)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> _Caller:
    """The caller, the carousel repository and the request session."""
    return _Caller(user=user, repo=repo, db=db)


def get_schedule_route_deps(
    request: Request,
    project_id: UUID,
    caller: Annotated[_Caller, Depends(get_schedule_caller)],
) -> ScheduleRouteDeps:
    """Bundle the schedule routes' dependencies so each handler stays small."""
    return ScheduleRouteDeps(
        user=caller.user,
        project_id=project_id,
        repo=caller.repo,
        db=caller.db,
        app_state=request.app.state,
    )


_Deps = Annotated[ScheduleRouteDeps, Depends(get_schedule_route_deps)]


@router.get(_SLOTS_PATH, responses=_OWNER_RESPONSES)
@limiter.limit(RATE_LIMIT_CAROUSEL_PUBLISH)
async def instagram_schedule_slots(
    request: Request, deps: _Deps
) -> InstagramSlotsResponse:
    """The picker's seven days (best ones starred) with their recommended times."""
    ensure_profile_can_publish(await _owned_project(deps))
    days = await site_publish_slots(deps.db, str(deps.project_id))
    return InstagramSlotsResponse(days=[_day_response(day) for day in days])


@router.put(
    _SCHEDULE_PATH,
    responses={
        **_OWNER_RESPONSES,
        409: {"description": "Caption, render, run state or approve refused"},
        422: {"description": "The time is past or more than 30 days ahead"},
    },
)
@limiter.limit(RATE_LIMIT_CAROUSEL_PUBLISH)
async def schedule_instagram_publish(
    request: Request, body: InstagramScheduleRequest, deps: _Deps
) -> InstagramScheduleResponse:
    """Schedule or move the carousel's Instagram publish to ``scheduled_at``.

    The same checks as "Publicar agora": approved or at final review (403), the
    render completed and healthy, the saved caption not empty (409).
    """
    project = await _owned_project(deps)
    ensure_profile_can_publish(project)
    if not await site_publish_schedulable(deps.db, str(deps.project_id)):
        raise HTTPException(
            status_code=403, detail=ERR_WORKFLOW_NOT_APPROVED_FOR_PUBLISH
        )
    if project.status != CarouselStatus.COMPLETED:
        raise HTTPException(status_code=409, detail=ERR_CAROUSEL_NOT_COMPLETED)
    caption_to_publish(project, None)
    slides = await deps.repo.get_slides_by_project(deps.project_id)
    assert_carousel_artifacts_healthy(project, slides)
    await ensure_avatar_to_publish(deps.db, str(deps.project_id))
    result = await schedule_site_publish(deps.action(body.scheduled_at))
    await deps.db.commit()
    _raise_refused(result)
    return InstagramScheduleResponse(
        scheduled_at=result.scheduled_at or body.scheduled_at
    )


@router.delete(
    _SCHEDULE_PATH,
    status_code=204,
    responses={**_OWNER_RESPONSES, 409: {"description": STATUS_NOT_SCHEDULED}},
)
@limiter.limit(RATE_LIMIT_CAROUSEL_PUBLISH)
async def unschedule_instagram_publish(request: Request, deps: _Deps) -> Response:
    """Cancel the scheduled publish; the carousel stays approved."""
    await _owned_project(deps)
    result = await unschedule_site_publish(deps.action())
    await deps.db.commit()
    _raise_refused(result)
    return Response(status_code=204)


async def _owned_project(deps: ScheduleRouteDeps) -> CarouselProject:
    project = await deps.repo.get_project_by_id(deps.project_id)
    if project is None:
        raise HTTPException(status_code=404, detail=ERR_CAROUSEL_NOT_FOUND)
    assert_carousel_access(project, deps.user)
    return project


def _raise_refused(result: SiteScheduleResult) -> None:
    status_code = _HTTP_STATUS_BY_REFUSAL.get(result.status)
    if status_code is not None:
        raise HTTPException(status_code=status_code, detail=result.status)


def _day_response(day: SiteSlotDay) -> InstagramSlotDayResponse:
    return InstagramSlotDayResponse(
        day=day.day,
        label=day.label,
        starred=day.starred,
        times=[
            InstagramSlotResponse(at=slot.at, time=slot.time, reason=slot.reason)
            for slot in day.times
        ],
    )
