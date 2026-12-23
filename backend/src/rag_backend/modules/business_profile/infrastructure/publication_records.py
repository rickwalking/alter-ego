"""What the database knows about publication: visible rows, posts and refusals.

The ORM is imported lazily: the facade loads while the ORM registry is initialising.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import ColumnElement, String, and_, cast, false, or_
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.logging import get_logger
from rag_backend.modules.business_profile.application.carousel_profile import (
    CarouselProfiles,
)
from rag_backend.modules.business_profile.constants import (
    AGGREGATE_PUBLICATION,
    DEFAULT_BUSINESS_PROFILE_KEY,
    EVENT_PUBLICATION_REFUSED,
    SNAPSHOT_PROFILE,
)

if TYPE_CHECKING:
    from rag_backend.infrastructure.database.models.blog_post import BlogPostModel
    from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel

logger = get_logger()

LOG_REFUSED = "publication_refused"
LOG_AUDIT_FAILED = "publication_refusal_audit_failed"
_PATH_ENABLED = (SNAPSHOT_PROFILE, "publication", "enabled")
_STORED_TRUE = ("true", "1")
"""A JSON ``true`` as text: Postgres and SQLite."""
_PAYLOAD_CODE = "code"
_PAYLOAD_PROFILE = "business_profile_key"


@dataclass(frozen=True, kw_only=True)
class PublicationRefusal:
    """What was not published, and the stable code that says why."""

    subject_id: str
    code: str


def cleared_carousels(profiles: CarouselProfiles) -> ColumnElement[bool]:
    """Carousel rows whose stored profile and current profile allow publication.

    The value is compared as text: casting it to boolean would fail the whole list on
    one damaged row.
    """
    from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel

    if not profiles.is_cleared(None):
        return false()
    served = profiles.resolver.choice.key
    row = CarouselProjectModel
    allowed = row.business_profile_snapshot[_PATH_ENABLED].as_string()
    stamped = and_(
        row.business_profile_key == served, cast(allowed, String).in_(_STORED_TRUE)
    )
    if served != DEFAULT_BUSINESS_PROFILE_KEY:
        return stamped
    return or_(row.business_profile_key.is_(None), stamped)


async def carousel_of(
    session: AsyncSession, post: BlogPostModel
) -> CarouselProjectModel | None:
    """The carousel a blog post comes from, when there is one."""
    from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel

    project_id: object = post.project_id
    if not isinstance(project_id, str):
        return None
    return await session.get(CarouselProjectModel, project_id)


def add_refusal(
    session: AsyncSession, profile_key: str, refusal: PublicationRefusal
) -> None:
    """Stage the audit row; the caller commits."""
    from rag_backend.infrastructure.database.models.workflow_audit_log import (
        WorkflowAuditLogModel,
    )

    logger.warning(LOG_REFUSED, subject_id=refusal.subject_id, code=refusal.code)
    session.add(
        WorkflowAuditLogModel(
            event_id=str(uuid4()),
            event_type=EVENT_PUBLICATION_REFUSED,
            aggregate_id=refusal.subject_id,
            aggregate_type=AGGREGATE_PUBLICATION,
            version=1,
            payload={_PAYLOAD_CODE: refusal.code, _PAYLOAD_PROFILE: profile_key},
            metadata_json={},
        )
    )


async def store_refusal(profile_key: str, refusal: PublicationRefusal) -> None:
    """Write the audit row in its own transaction, for a request that is rolled back.

    A failed write is logged and never turns the refusal into another answer.
    """
    try:
        async with get_session_maker()() as session:
            add_refusal(session, profile_key, refusal)
            await session.commit()
    except (SQLAlchemyError, RuntimeError, OSError):
        logger.exception(LOG_AUDIT_FAILED, subject_id=refusal.subject_id)


__all__ = [
    "PublicationRefusal",
    "add_refusal",
    "carousel_of",
    "cleared_carousels",
    "store_refusal",
]
