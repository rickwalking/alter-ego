"""Scheduled publishing worker (SCHED-001)."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from rag_backend.application.services.blog.blog_publish_readiness import (
    DisclosureRequiredError,
    assert_ready_to_publish,
)
from rag_backend.application.services.notification_service import NotificationService
from rag_backend.application.services.workflow_event_service import WorkflowEventService
from rag_backend.domain.constants.blog_post import BlogPostStatus
from rag_backend.domain.constants.workflow_events import (
    AGGREGATE_TYPE_BLOG_POST,
    EVENT_SOURCE_SCHEDULER,
    EVENT_TYPE_BLOGPOST_PUBLISHED,
    EVENT_TYPE_BLOGPOST_SCHEDULED,
)
from rag_backend.domain.models.blog_document import InvalidBlogDocumentError
from rag_backend.infrastructure.database.models.blog_post import BlogPostModel
from rag_backend.infrastructure.logging import get_logger
from rag_backend.modules.business_profile import (
    PublicationRefusal,
    PublicationRefusedError,
    ensure_post_can_publish,
    record_publication_refusal,
)

logger = get_logger()

LOG_SCHEDULED_PUBLISH_BLOCKED = "blog_scheduled_publish_blocked"


async def _publishable(db: AsyncSession, post: BlogPostModel) -> bool:
    """Run the publish guard; a blocked post loses its schedule, stays approved.

    The sweep must not publish what "Publish" would refuse
    (empty document, missing AI disclosure, or a business profile that may not
    publish, which is also audited). Clearing the schedule stops the sweep
    retrying; the owner sees the post approved, unscheduled.
    """
    try:
        await ensure_post_can_publish(db, post)
        assert_ready_to_publish(post)
    except (
        InvalidBlogDocumentError,
        DisclosureRequiredError,
        PublicationRefusedError,
    ) as exc:
        if isinstance(exc, PublicationRefusedError):
            refusal = PublicationRefusal(subject_id=str(post.id), code=exc.code)
            record_publication_refusal(db, refusal)
        logger.warning(
            LOG_SCHEDULED_PUBLISH_BLOCKED, post_id=str(post.id), reason=str(exc)
        )
        post.scheduled_publish_at = None
        return False
    return True


class ScheduledPublishService:
    """Publishes blog posts when scheduled_publish_at is reached."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        event_service: WorkflowEventService,
        notification_service: NotificationService,
    ) -> None:
        self._session_factory = session_factory
        self._events = event_service
        self._notifications = notification_service

    async def process_due_posts(self) -> int:
        """Publish all posts whose scheduled time has passed."""
        now = datetime.now(UTC)
        published = 0
        blocked = 0
        async with self._session_factory() as db:
            result = await db.execute(
                select(BlogPostModel)
                .where(
                    BlogPostModel.status == BlogPostStatus.APPROVED.value,
                    BlogPostModel.scheduled_publish_at.isnot(None),
                    BlogPostModel.scheduled_publish_at <= now,
                )
                .with_for_update()
            )
            posts = list(result.scalars().all())
            for post in posts:
                if post.status != BlogPostStatus.APPROVED.value:
                    continue
                if not await _publishable(db, post):
                    blocked += 1
                    continue
                post.status = BlogPostStatus.PUBLISHED.value
                post.published_at = now
                post.scheduled_publish_at = None
                await self._events.emit(
                    db,
                    event_type=EVENT_TYPE_BLOGPOST_PUBLISHED,
                    aggregate_id=str(post.id),
                    aggregate_type=AGGREGATE_TYPE_BLOG_POST,
                    payload={"title": post.title, "scheduled": True},
                    metadata={"source": EVENT_SOURCE_SCHEDULER},
                )
                if post.author_id:
                    await self._notifications.notify_scheduled_published(
                        db,
                        user_id=post.author_id,
                        post_id=str(post.id),
                        title=post.title,
                    )
                published += 1
            if published or blocked:
                await db.commit()
            if published:
                logger.info("scheduled_posts_published", count=published)
        return published

    async def schedule_post(
        self,
        db: AsyncSession,
        post: BlogPostModel,
        scheduled_at: datetime,
    ) -> BlogPostModel:
        """Set scheduled publish time on an approved post."""
        post.scheduled_publish_at = scheduled_at
        await self._events.emit(
            db,
            event_type=EVENT_TYPE_BLOGPOST_SCHEDULED,
            aggregate_id=str(post.id),
            aggregate_type=AGGREGATE_TYPE_BLOG_POST,
            payload={
                "title": post.title,
                "scheduled_publish_at": scheduled_at.isoformat(),
            },
            metadata={"source": EVENT_SOURCE_SCHEDULER},
        )
        await db.flush()
        return post


__all__ = ["ScheduledPublishService"]
