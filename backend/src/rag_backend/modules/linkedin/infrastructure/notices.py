"""A notice inside the studio for the person who asked for a post."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.constants.notifications import (
    NOTIFICATION_BODY_LINKEDIN_NOT_POSTED,
    NOTIFICATION_STATUS_UNREAD,
    NOTIFICATION_TITLE_LINKEDIN_NOT_POSTED,
    NOTIFICATION_TYPE_LINKEDIN_NOT_POSTED,
)
from rag_backend.domain.constants.workflow_validation import CONTENT_TYPE_CAROUSEL
from rag_backend.infrastructure.database.models.notification import NotificationModel
from rag_backend.modules.linkedin.domain.models import Claimed


@dataclass(frozen=True)
class SqlNotices:
    """Adds a notice; the caller commits. The page says what went wrong."""

    session: AsyncSession

    async def not_posted(self, claimed: Claimed) -> None:
        """The post needs this person again."""
        if claimed.user_id is None:
            return
        self.session.add(
            NotificationModel(
                user_id=claimed.user_id,
                notification_type=NOTIFICATION_TYPE_LINKEDIN_NOT_POSTED,
                title=NOTIFICATION_TITLE_LINKEDIN_NOT_POSTED,
                body=NOTIFICATION_BODY_LINKEDIN_NOT_POSTED,
                status=NOTIFICATION_STATUS_UNREAD,
                content_id=claimed.key.project_id,
                content_type=CONTENT_TYPE_CAROUSEL,
            )
        )


__all__ = ["SqlNotices"]
