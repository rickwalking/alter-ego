from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.constants import (
    ERR_CAROUSEL_NOT_FOUND,
    ERR_FORBIDDEN,
    ERR_INSTAGRAM_PUBLIC_BASE_URL_NOT_CONFIGURED,
    ERR_NOT_AUTHENTICATED,
    ERR_NOT_FOUND,
)
from rag_backend.api.dependencies import require_editor_or_admin
from rag_backend.api.dependencies.database import get_db
from rag_backend.api.dependencies.publishing import (
    PublishingComposition,
    build_publishing_module,
)
from rag_backend.api.dependencies.resource_access import assert_carousel_access
from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.api.schemas import (
    CarouselCaptionResponse,
    InstagramPublishRequest,
    InstagramPublishResponse,
    InstagramPublishStatusResponse,
)
from rag_backend.application.services.carousel.final_review_avatar import (
    ensure_avatar_to_publish,
)
from rag_backend.domain.constants.carousel_workflow import (
    ERR_CAROUSEL_NOT_COMPLETED,
    ERR_FINAL_REVIEW_APPROVE_REFUSED,
    ERR_WORKFLOW_NOT_APPROVED_FOR_PUBLISH,
    PHASE_FINAL_REVIEW,
    PHASE_STATUS_AWAITING_HUMAN,
    WORKFLOW_STATUS_APPROVED_FOR_PUBLISH,
)
from rag_backend.domain.constants.rate_limits import (
    RATE_LIMIT_AI_ENDPOINTS,
    RATE_LIMIT_CAROUSEL_PUBLISH,
)
from rag_backend.domain.models import CarouselStatus, User
from rag_backend.domain.protocols import (
    CarouselRepository,
    SocialPublisher,
)
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.autopilot import (
    AutopilotBootstrapDeps,
    ManualInstagramPublishRequest,
    ManualPublishRefusedError,
    approve_for_site_publish,
    bootstrap_module,
    drop_site_schedule,
    manual_instagram_publish,
    ready_approved_run,
    site_publish_scheduled_at,
)
from rag_backend.modules.business_profile import ensure_profile_can_publish
from rag_backend.modules.publishing import Publication, PublishingModule

from .deps import get_carousel_repo, get_instagram_publisher
from .helpers import (
    _build_public_image_urls,
    assert_carousel_artifacts_healthy,
    configured_public_base_url,
)
from .publish_checks import caption_to_publish

router = APIRouter()


@dataclass(frozen=True)
class InstagramPublishStatusDeps:
    """Caller, repository, and session for the Instagram status route."""

    user: User
    repo: CarouselRepository
    db: AsyncSession


def get_instagram_publish_status_deps(
    user: Annotated[User, Depends(require_editor_or_admin)],
    repo: Annotated[CarouselRepository, Depends(get_carousel_repo)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> InstagramPublishStatusDeps:
    """Bundle status-route dependencies so the handler stays at three arguments."""
    return InstagramPublishStatusDeps(user=user, repo=repo, db=db)


def get_publishing_module_for_distribution(
    repo: Annotated[CarouselRepository, Depends(get_carousel_repo)],
    publisher: Annotated[SocialPublisher, Depends(get_instagram_publisher)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PublishingModule:
    """Build the request-scoped publishing facade for the distribution edge.

    Resolves the carousel repository + the Meta Instagram vendor adapter (via the
    grandfathered ``get_instagram_publisher`` edge, so this route adds no new
    locator/infra coupling) and the request session here at the HTTP edge, then
    hands them to ``build_publishing_module`` (the shared edge composer). The
    distribution port is backed by the channel adapter wrapping that publisher, so
    ``publish-instagram`` + ``generate-caption`` route through the facade with the
    byte-identical channel payload + persisted-caption read.
    """
    return build_publishing_module(
        PublishingComposition(
            session=db,
            carousel_repository=repo,
            social_publisher=publisher,
        ),
    )


@router.post(
    "/{project_id}/caption",
    responses={
        401: {"description": ERR_NOT_AUTHENTICATED},
        403: {"description": ERR_FORBIDDEN},
        404: {"description": ERR_NOT_FOUND},
    },
)
@limiter.limit(RATE_LIMIT_CAROUSEL_PUBLISH)
async def generate_caption(
    request: Request,
    project_id: UUID,
    user: Annotated[User, Depends(require_editor_or_admin)],
    repo: Annotated[CarouselRepository, Depends(get_carousel_repo)],
    publishing: Annotated[
        PublishingModule, Depends(get_publishing_module_for_distribution)
    ],
) -> CarouselCaptionResponse:
    """Return caption from project state; does not run legacy pipeline."""
    project = await repo.get_project_by_id(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail=ERR_CAROUSEL_NOT_FOUND)
    assert_carousel_access(project, user)
    caption = await publishing.service.read_caption(Publication(project=project))
    return CarouselCaptionResponse(
        caption=caption,
        hashtags=[],
    )


@router.post(
    "/{project_id}/publish/instagram",
    responses={
        401: {"description": ERR_NOT_AUTHENTICATED},
        403: {"description": ERR_FORBIDDEN},
        404: {"description": ERR_NOT_FOUND},
        409: {
            "description": (
                "Carousel not completed, the caption is not saved or empty, "
                "or a publish is already running"
            )
        },
        503: {"description": "Public base URL not configured"},
    },
)
@limiter.limit(RATE_LIMIT_AI_ENDPOINTS)
async def publish_to_instagram(
    request: Request,
    project_id: UUID,
    body: InstagramPublishRequest,
    user: Annotated[User, Depends(require_editor_or_admin)],
    repo: Annotated[CarouselRepository, Depends(get_carousel_repo)],
    publisher: Annotated[SocialPublisher, Depends(get_instagram_publisher)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> InstagramPublishResponse:
    """Publish the carousel's slides to Instagram with the saved caption.

    A carousel still at final review is approved first, as the Telegram
    "Publicar agora" does, once every other check passed. One approved already takes
    its autopilot run along, wherever the approval left it. Returns 409 when that
    approve is refused, an autopilot run owns the carousel, a publish is running,
    the saved caption is empty, or the request carries a caption that differs
    from the saved one (``caption_not_saved``).
    """
    project = await repo.get_project_by_id(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail=ERR_CAROUSEL_NOT_FOUND)
    assert_carousel_access(project, user)
    model = await db.get(CarouselProjectModel, str(project_id))
    if model is None:
        raise HTTPException(status_code=404, detail=ERR_CAROUSEL_NOT_FOUND)
    ensure_profile_can_publish(model)
    approved = model.workflow_status == WORKFLOW_STATUS_APPROVED_FOR_PUBLISH
    if not approved and not _at_final_review(model):
        raise HTTPException(
            status_code=403,
            detail=ERR_WORKFLOW_NOT_APPROVED_FOR_PUBLISH,
        )
    if project.status != CarouselStatus.COMPLETED:
        raise HTTPException(
            status_code=409,
            detail=ERR_CAROUSEL_NOT_COMPLETED,
        )
    caption = caption_to_publish(project, body.caption)
    slides = await repo.get_slides_by_project(project_id)
    assert_carousel_artifacts_healthy(project, slides)
    slide_numbers = [slide.slide_number for slide in slides]

    try:
        image_urls = _build_public_image_urls(project_id, slide_numbers)
    except RuntimeError as exc:
        if str(exc) == ERR_INSTAGRAM_PUBLIC_BASE_URL_NOT_CONFIGURED:
            raise HTTPException(
                status_code=503,
                detail=ERR_INSTAGRAM_PUBLIC_BASE_URL_NOT_CONFIGURED,
            ) from None
        raise HTTPException(
            status_code=503,
            detail=ERR_INSTAGRAM_PUBLIC_BASE_URL_NOT_CONFIGURED,
        ) from None

    if approved:
        await ready_approved_run(db, str(project_id))
    else:
        await _approve_final_review(request, db, str(project_id))
    await drop_site_schedule(db, str(project_id))

    try:
        outcome = await manual_instagram_publish(
            ManualInstagramPublishRequest(
                session=db,
                publisher=publisher,
                project_id=str(project_id),
                caption=caption,
                image_urls=tuple(image_urls),
                public_base_url=configured_public_base_url(),
            )
        )
    except ManualPublishRefusedError as exc:
        raise HTTPException(status_code=409, detail=exc.code) from None
    return InstagramPublishResponse(
        status=outcome.status,
        ig_post_id=outcome.ig_post_id,
        error_message=outcome.error_message,
    )


async def _approve_final_review(
    request: Request, db: AsyncSession, project_id: str
) -> None:
    """Approve the final review for the publish that follows; 409 when refused."""
    await ensure_avatar_to_publish(db, project_id)
    if not await approve_for_site_publish(db, request.app.state, project_id):
        raise HTTPException(status_code=409, detail=ERR_FINAL_REVIEW_APPROVE_REFUSED)


def _at_final_review(model: CarouselProjectModel) -> bool:
    """The carousel waits for the owner's final review."""
    return (
        model.current_phase == PHASE_FINAL_REVIEW
        and model.phase_status == PHASE_STATUS_AWAITING_HUMAN
    )


@router.get(
    "/{project_id}/publish/instagram/status",
    responses={
        401: {"description": ERR_NOT_AUTHENTICATED},
        403: {"description": ERR_FORBIDDEN},
        404: {"description": ERR_NOT_FOUND},
    },
)
@limiter.limit(RATE_LIMIT_CAROUSEL_PUBLISH)
async def instagram_publish_status(
    request: Request,
    project_id: UUID,
    deps: Annotated[
        InstagramPublishStatusDeps,
        Depends(get_instagram_publish_status_deps),
    ],
) -> InstagramPublishStatusResponse:
    """Return the persisted Instagram publish state for this carousel."""
    project = await deps.repo.get_project_by_id(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail=ERR_CAROUSEL_NOT_FOUND)
    assert_carousel_access(project, deps.user)
    module = bootstrap_module(AutopilotBootstrapDeps(session=deps.db))
    view = await module.instagram_status(str(project_id))
    return InstagramPublishStatusResponse(
        state=view.state,
        ig_post_id=view.ig_post_id,
        permalink=view.permalink,
        error=view.error,
        scheduled_at=await site_publish_scheduled_at(deps.db, str(project_id)),
    )
