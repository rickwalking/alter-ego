"""API routes for blog post workflow transitions (Phase 3 WF-003).

Path params are fields of the target dataclass (resolved with Depends()).
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.dependencies.blog_content_write import (
    bump_lock_version,
    check_optional_if_match,
)
from rag_backend.api.dependencies.blog_document import assert_ready_to_publish
from rag_backend.api.dependencies.database import get_db
from rag_backend.api.dependencies.publishing import (
    PublishingComposition,
    build_publishing_module,
)
from rag_backend.api.dependencies.resource_access import (
    assert_blog_post_reviewer_or_admin,
    assert_blog_post_status,
    get_blog_post_by_id,
    get_blog_post_for_user,
    lock_blog_post,
)
from rag_backend.api.dependencies.reviewers import validate_reviewer_user
from rag_backend.api.dependencies.roles import EditorUser
from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.api.routes.carousels.deps import get_carousel_repo
from rag_backend.api.schemas.blog_post import BlogPostResponse
from rag_backend.application.services.notification_service import (
    NotificationService,
    _WorkflowUpdateParams,
)
from rag_backend.application.services.optimistic_lock_service import (
    OptimisticLockService,
)
from rag_backend.application.services.scheduled_publish_service import (
    ScheduledPublishService,
)
from rag_backend.application.services.workflow_event_service import WorkflowEventService
from rag_backend.domain.constants.blog_post import (
    BlogPostStatus,
    EditorialCommentStatus,
)
from rag_backend.domain.constants.notifications import NOTIFICATION_TYPE_PHASE_REJECTED
from rag_backend.domain.constants.optimistic_locking import (
    ERR_VERSION_CONFLICT,
    HTTP_HEADER_IF_MATCH,
)
from rag_backend.domain.constants.rate_limits import RATE_LIMIT_WORKFLOW_ENDPOINTS
from rag_backend.domain.constants.workflow_events import (
    AGGREGATE_TYPE_BLOG_POST,
    EVENT_SOURCE_BLOG_WORKFLOW,
    EVENT_TYPE_BLOGPOST_STATUS_CHANGED,
)
from rag_backend.domain.constants.workflow_validation import (
    CONTENT_TYPE_BLOG_POST,
    ERR_VERSION_HEADER_REQUIRED,
    MAX_REJECT_REASON_LENGTH,
    NOTIFICATION_TITLE_CHANGES_REQUESTED,
    WORKFLOW_REJECT_COMMENT_PREFIX,
)
from rag_backend.domain.protocols import CarouselRepository
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.events.factory import get_event_publisher
from rag_backend.modules.publishing import PublishingModule

router = APIRouter(tags=["blog_post_workflow"])


def _event_service() -> WorkflowEventService:
    """The Redis-backed workflow event service of the blog routes."""
    settings = get_settings()
    return WorkflowEventService(get_event_publisher(settings.redis_url or None))


def _scheduler() -> ScheduledPublishService:
    """Build the scheduled-publish service exactly as the legacy route did.

    Byte-identical to the original ``_scheduler`` helper — the same session
    maker, the same Redis-backed workflow-event service, and the same notification
    service — so the schedule write + the due-post sweep are unchanged.
    """
    return ScheduledPublishService(
        get_session_maker(),
        _event_service(),
        NotificationService(),
    )


def get_publishing_module_for_blog(
    db: Annotated[AsyncSession, Depends(get_db)],
    repo: Annotated[CarouselRepository, Depends(get_carousel_repo)],
) -> PublishingModule:
    """Build the request-scoped publishing facade for the blog workflow edge.

    Binds the facade to the SAME ``get_db`` session the blog publish/unpublish/
    schedule routes already use, so the visibility/schedule writes flush into that
    transaction and the route owns the single commit (unchanged). The carousel
    repository is resolved through the existing ``get_carousel_repo`` dependency (an
    api→api edge, mirroring ``crud.py``; no service-locator), and the scheduler is
    built exactly as the legacy route did — keeping the shared
    ``api/dependencies/publishing`` edge free of any new ``api -> infrastructure``
    import (the grandfathered baseline only).
    """
    return build_publishing_module(
        PublishingComposition(
            session=db,
            carousel_repository=repo,
            scheduler=_scheduler(),
        ),
    )


async def _emit_status_change(
    db: AsyncSession,
    post_id: str,
    old_status: str,
    new_status: str,
    user_id: str,
) -> None:
    await _event_service().emit(
        db,
        event_type=EVENT_TYPE_BLOGPOST_STATUS_CHANGED,
        aggregate_id=post_id,
        aggregate_type=AGGREGATE_TYPE_BLOG_POST,
        payload={"old_status": old_status, "new_status": new_status},
        metadata={"user_id": user_id, "source": EVENT_SOURCE_BLOG_WORKFLOW},
    )


def resolve_blog_reviewer(
    requested: str | None, author_id: str | None, current_user_id: str
) -> str:
    """The reviewer to assign: the requested one, else the post's author.

    The author may review their own post (single-author deployment).
    """
    return requested or author_id or current_user_id


@router.post(
    "/blog-posts/{post_id}/submit-review",
    response_model=BlogPostResponse,
    summary="Submit blog post for review",
)
@limiter.limit(RATE_LIMIT_WORKFLOW_ENDPOINTS)
async def submit_blog_post_for_review(
    request: Request,
    post_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: EditorUser,
    reviewer_id: str | None = Query(default=None),
) -> BlogPostResponse:
    """Submit a blog post for review.

    The author may review their own post (single-author deployment):
    with no ``reviewer_id`` the author is the reviewer.

    The transition runs under the row lock: an overlapping slot write (review reset)
    either commits first and is seen here, or waits for this one. It applies the same
    readiness guard as publish, so an unpublishable post is never queued for review.
    """
    post = await get_blog_post_for_user(db, post_id, current_user)
    post = await lock_blog_post(db, post.id)
    assert_blog_post_status(post, BlogPostStatus.DRAFT)
    assert_ready_to_publish(post)
    old_status = post.status

    reviewer_id = resolve_blog_reviewer(reviewer_id, post.author_id, current_user.id)
    await validate_reviewer_user(db, reviewer_id)

    post.status = BlogPostStatus.UNDER_REVIEW.value
    post.submitted_for_review_at = datetime.now(UTC)
    post.reviewer_id = reviewer_id
    bump_lock_version(post)

    await _emit_status_change(
        db, str(post.id), old_status, post.status, current_user.id
    )
    if reviewer_id != current_user.id:
        await NotificationService().create_review_request(
            db,
            user_id=reviewer_id,
            content_id=str(post.id),
            content_type=CONTENT_TYPE_BLOG_POST,
            title=post.title,
        )

    await db.commit()
    await db.refresh(post)
    return post


@router.post(
    "/blog-posts/{post_id}/approve",
    response_model=BlogPostResponse,
    summary="Approve blog post",
)
@limiter.limit(RATE_LIMIT_WORKFLOW_ENDPOINTS)
async def approve_blog_post(
    request: Request,
    post_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: EditorUser,
) -> BlogPostResponse:
    """Approve a blog post (assigned reviewer or admin only).

    The transition runs under the row lock: an overlapping slot write (review reset)
    either commits first and is seen here, or waits for this one.
    """
    post = await get_blog_post_by_id(db, post_id)
    post = await lock_blog_post(db, post.id)
    assert_blog_post_status(post, BlogPostStatus.UNDER_REVIEW)
    assert_blog_post_reviewer_or_admin(post, current_user)
    old_status = post.status

    post.status = BlogPostStatus.APPROVED.value
    post.approved_at = datetime.now(UTC)
    bump_lock_version(post)

    await _emit_status_change(
        db, str(post.id), old_status, post.status, current_user.id
    )
    await db.commit()
    await db.refresh(post)
    return post


@router.post(
    "/blog-posts/{post_id}/reject",
    response_model=BlogPostResponse,
    summary="Reject blog post",
)
@limiter.limit(RATE_LIMIT_WORKFLOW_ENDPOINTS)
async def reject_blog_post(
    request: Request,
    post_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: EditorUser,
    reason: str = Query(..., max_length=MAX_REJECT_REASON_LENGTH),
) -> BlogPostResponse:
    """Reject a blog post (assigned reviewer or admin only).

    The transition runs under the row lock: an overlapping slot write (review reset)
    either commits first and is seen here, or waits for this one. editor_comments is
    reassigned, not appended to: SQLAlchemy does not track an in-place JSON list
    mutation, so the reason would never be stored.
    """
    post = await get_blog_post_by_id(db, post_id)
    post = await lock_blog_post(db, post.id)
    assert_blog_post_status(post, BlogPostStatus.UNDER_REVIEW)
    assert_blog_post_reviewer_or_admin(post, current_user)
    old_status = post.status

    post.status = BlogPostStatus.DRAFT.value
    post.submitted_for_review_at = None
    bump_lock_version(post)

    post.editor_comments = [
        *(post.editor_comments or []),
        {
            "text": WORKFLOW_REJECT_COMMENT_PREFIX.format(reason=reason),
            "author_id": current_user.id,
            "status": EditorialCommentStatus.OPEN.value,
        },
    ]

    await _emit_status_change(
        db, str(post.id), old_status, post.status, current_user.id
    )
    if post.author_id:
        await NotificationService().create_workflow_update(
            db,
            _WorkflowUpdateParams(
                user_id=post.author_id,
                notification_type=NOTIFICATION_TYPE_PHASE_REJECTED,
                title=NOTIFICATION_TITLE_CHANGES_REQUESTED.format(title=post.title),
                body=reason,
                content_id=str(post.id),
                content_type=CONTENT_TYPE_BLOG_POST,
            ),
        )

    await db.commit()
    await db.refresh(post)
    return post


PUBLISH_PATH = "/blog-posts/{post_id}/publish"
UNPUBLISH_PATH = "/blog-posts/{post_id}/unpublish"


@dataclass
class PublishTarget:
    """The post, session, caller, publishing facade and optional ``If-Match``.

    Shared by publish and unpublish (keeps each route at <= 3 arguments).
    """

    post_id: UUID
    db: Annotated[AsyncSession, Depends(get_db)]
    current_user: EditorUser
    publishing: Annotated[PublishingModule, Depends(get_publishing_module_for_blog)]
    if_match: Annotated[int | None, Header(alias=HTTP_HEADER_IF_MATCH)] = None


@router.post(
    PUBLISH_PATH,
    response_model=BlogPostResponse,
    summary="Publish blog post",
)
@limiter.limit(RATE_LIMIT_WORKFLOW_ENDPOINTS)
async def publish_blog_post(
    request: Request, target: Annotated[PublishTarget, Depends()]
) -> BlogPostResponse:
    """Publish an approved blog post (author or admin only).

    The ``blog.v2`` document needs >= 1 non-empty section; a null cover is
    allowed (cards/OG fall back to a neutral default). An ``If-Match``
    the editor sends is checked (409 when stale).

    The transition runs under the row lock: an overlapping slot write (review reset)
    either commits first and is seen here, or waits for this one.
    """
    db, current_user = target.db, target.current_user
    post = await get_blog_post_for_user(db, target.post_id, current_user)
    post = await lock_blog_post(db, post.id)
    assert_blog_post_status(post, BlogPostStatus.APPROVED)
    await check_optional_if_match(post.lock_version, target.if_match)
    assert_ready_to_publish(post)

    old_status = post.status

    await target.publishing.service.publish_blog(post)
    bump_lock_version(post)

    await _emit_status_change(
        db, str(post.id), old_status, post.status, current_user.id
    )
    await db.commit()
    await db.refresh(post)
    return post


@router.post(
    UNPUBLISH_PATH,
    response_model=BlogPostResponse,
    summary="Unpublish blog post",
)
@limiter.limit(RATE_LIMIT_WORKFLOW_ENDPOINTS)
async def unpublish_blog_post(
    request: Request, target: Annotated[PublishTarget, Depends()]
) -> BlogPostResponse:
    """Unpublish a blog post (optimistic-locked visibility flip).

    The transition runs under the row lock: an overlapping slot write (review reset)
    either commits first and is seen here, or waits for this one. A visibility flip is a
    versioned write like any other: the version is bumped so a concurrent editor's stale
    If-Match is rejected instead of clobbered.
    """
    db, current_user, if_match = target.db, target.current_user, target.if_match
    post = await get_blog_post_for_user(db, target.post_id, current_user)
    post = await lock_blog_post(db, post.id)
    if if_match is None:
        raise HTTPException(
            status_code=status.HTTP_428_PRECONDITION_REQUIRED,
            detail=ERR_VERSION_HEADER_REQUIRED,
        )
    assert_blog_post_status(post, BlogPostStatus.PUBLISHED)
    try:
        await OptimisticLockService.check_version(post.lock_version, if_match)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=ERR_VERSION_CONFLICT,
        ) from exc
    old_status = post.status

    await target.publishing.service.unpublish_blog(post)
    post.lock_version = if_match + 1

    await _emit_status_change(
        db, str(post.id), old_status, post.status, current_user.id
    )
    await db.commit()
    await db.refresh(post)
    return post
