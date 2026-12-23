"""Build a publish snapshot from the publishing facade."""

from __future__ import annotations

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.constants import LANGUAGE_PT
from rag_backend.modules.autopilot.domain.ports import CarouselPublishSnapshot
from rag_backend.modules.autopilot.schedule_constants import (
    LOG_PUBLISH_PROFILE_REFUSED,
)
from rag_backend.modules.business_profile import (
    PublicationRefusal,
    PublicationRefusedError,
    record_publication_refusal,
)
from rag_backend.modules.publishing import (
    SlideImageUrlRequest,
    build_public_slide_image_urls,
    load_instagram_publish_target,
)

logger = structlog.get_logger()


class PublishingCarouselSource:
    """Reads workflow, visibility, and public slide URLs for one carousel."""

    def __init__(self, session: AsyncSession, public_base_url: str) -> None:
        self._session = session
        self._public_base_url = public_base_url

    async def load(self, project_id: str) -> CarouselPublishSnapshot | None:
        """Return the snapshot, or None when there is nothing to publish.

        A carousel whose business profile may not publish has only a ``refusal``, so a
        sweep ends that one and goes on with the next. The refusal is audited in the
        caller's transaction.
        """
        try:
            target = await load_instagram_publish_target(self._session, project_id)
        except PublicationRefusedError as exc:
            logger.warning(
                LOG_PUBLISH_PROFILE_REFUSED, project_id=project_id, code=exc.code
            )
            refusal = PublicationRefusal(subject_id=project_id, code=exc.code)
            record_publication_refusal(self._session, refusal)
            return _refused(exc.code)
        if target is None:
            return None
        return CarouselPublishSnapshot(
            workflow_status=target.workflow_status,
            status=target.status,
            is_public=target.is_public,
            caption=target.caption,
            image_urls=_urls(self._public_base_url, project_id, target.slide_numbers),
            base_url_configured=bool(self._public_base_url),
        )


def _refused(code: str) -> CarouselPublishSnapshot:
    return CarouselPublishSnapshot(
        workflow_status="",
        status="",
        is_public=False,
        caption="",
        image_urls=(),
        base_url_configured=False,
        refusal=code,
    )


def _urls(base_url: str, project_id: str, numbers: tuple[int, ...]) -> tuple[str, ...]:
    if not base_url:
        return ()
    built = build_public_slide_image_urls(
        SlideImageUrlRequest(
            base_url=base_url,
            project_id=project_id,
            slide_numbers=numbers,
            language=LANGUAGE_PT,
        )
    )
    return tuple(built)
