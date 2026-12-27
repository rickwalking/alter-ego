"""Carousel access control and artifact health assertions."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Annotated

from fastapi import Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.constants import ERR_CAROUSEL_NOT_FOUND, ERR_CAROUSEL_NOT_GENERATED
from rag_backend.api.dependencies.database import get_db
from rag_backend.api.dependencies.resource_access import assert_carousel_access
from rag_backend.application.services.carousel.artifact_health import (
    CarouselArtifactHealthRequest,
    evaluate_carousel_artifacts,
    format_artifact_health_errors,
)
from rag_backend.domain.models import CarouselProject, CarouselSlide, User
from rag_backend.domain.models.carousel import CarouselStatus
from rag_backend.modules.business_profile import company_opens, may_publish
from rag_backend.modules.publishing import is_off_the_site


def assert_carousel_public(project: CarouselProject) -> None:
    """Allow only published carousels on public media routes.

    The 404 detail is the unknown-id one, so a private carousel cannot be told
    apart from a missing one (ADR-0013).
    """
    if project.is_public and may_publish(project):
        return
    raise HTTPException(status_code=404, detail=ERR_CAROUSEL_NOT_FOUND)


class ReleasedPictures:
    """Whose finished pictures anybody may fetch by their address.

    Instagram fetches a scheduled post's pictures from here, so a carousel that was
    taken off the site keeps them; its page and its lists do not show it.
    """

    def __init__(self, db: Annotated[AsyncSession, Depends(get_db)]) -> None:
        self._db = db

    async def check(self, project: CarouselProject) -> None:
        """A 404 for a carousel that was never on the site, or has no pictures yet."""
        if project.is_public or not await self._was_released(project):
            assert_carousel_public(project)
        if project.output_dir is None:
            raise HTTPException(status_code=404, detail=ERR_CAROUSEL_NOT_GENERATED)

    async def _was_released(self, project: CarouselProject) -> bool:
        return may_publish(project) and await is_off_the_site(self._db, str(project.id))


def assert_carousel_public_completed(project: CarouselProject) -> None:
    """Allow only published, fully generated carousels on the public viewer.

    The gallery feed filters ``status=completed``; the viewer enforces the same
    rule at the edge so a public-but-in-progress project is a uniform 404
    (ADR-0013) instead of an empty or half-rendered deck.
    """
    assert_carousel_public(project)
    if project.status != CarouselStatus.COMPLETED:
        raise HTTPException(status_code=404, detail=ERR_CAROUSEL_NOT_FOUND)


def assert_carousel_project_access(
    project: CarouselProject,
    user: User,
    *,
    assigned_reviewer_id: str | None = None,
) -> None:
    """Allow project owners, admins, and assigned reviewers on preview routes.

    A company's user opens the company's carousels only, whoever reviews them.
    """
    reviews = bool(assigned_reviewer_id) and str(user.id) == assigned_reviewer_id
    if reviews and company_opens(project) is None:
        return
    assert_carousel_access(project, user)


def assert_carousel_public_or_editor(
    project: CarouselProject,
    user: User | None,
) -> None:
    """Deprecated: public routes must use assert_carousel_public only."""
    _ = user
    assert_carousel_public(project)


def assert_carousel_artifacts_healthy(
    project: CarouselProject,
    slides: Sequence[CarouselSlide],
) -> None:
    report = evaluate_carousel_artifacts(
        CarouselArtifactHealthRequest(project=project, slides=slides)
    )
    if report.ok:
        return
    raise HTTPException(
        status_code=409,
        detail=format_artifact_health_errors(report.errors),
    )
