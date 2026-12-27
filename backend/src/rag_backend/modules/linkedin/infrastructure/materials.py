"""The carousels, as LinkedIn gets them."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.artifact_health import (
    CarouselArtifactHealthRequest,
    evaluate_carousel_artifacts,
)
from rag_backend.application.services.carousel.artifact_path_resolver import (
    resolve_pdf_path,
)
from rag_backend.domain.constants.carousel_workflow import (
    WORKFLOW_STATUS_APPROVED_FOR_PUBLISH,
)
from rag_backend.domain.models import CarouselProject, CarouselStatus
from rag_backend.infrastructure.database.carousel_repository import (
    PostgresCarouselRepository,
)
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.business_profile import may_publish
from rag_backend.modules.linkedin.constants import (
    PDF_MAX_BYTES,
    TITLE_MAX_CHARS,
    PostLanguage,
    Problem,
)
from rag_backend.modules.linkedin.domain.models import (
    LinkedInProblemError,
    Material,
    PostKey,
    checked_text,
)


@dataclass(frozen=True)
class SqlMaterials:
    """Reads the carousel and its files. The same checks when asked and when sent."""

    session: AsyncSession

    async def check(self, key: PostKey, shown: str | None) -> None:
        """Refuse what may not be posted now, or a text other than the shown one."""
        project = await self._project(key)
        saved = _text(project, key.language)
        checked_text(saved)
        if shown is not None and shown != saved:
            raise LinkedInProblemError(Problem.TEXT_NOT_SAVED)
        _document(project, key.language)

    async def load(self, key: PostKey) -> Material:
        """The saved text, the title and the document."""
        project = await self._project(key)
        text = checked_text(_text(project, key.language))
        document = _document(project, key.language)
        return Material(
            text=text,
            title=_title(project, key.language),
            pdf=await asyncio.to_thread(document.read_bytes),
        )

    async def _project(self, key: PostKey) -> CarouselProject:
        """The carousel while it is approved, finished and may be public."""
        row = await self.session.get(
            CarouselProjectModel, key.project_id, populate_existing=True
        )
        repo = PostgresCarouselRepository(self.session)
        project = await repo.get_project_by_id(UUID(key.project_id))
        if row is None or project is None or row.archived_at is not None:
            raise LinkedInProblemError(Problem.NOT_READY)
        if not may_publish(row):
            raise LinkedInProblemError(Problem.MAY_NOT_PUBLISH)
        if row.workflow_status != WORKFLOW_STATUS_APPROVED_FOR_PUBLISH:
            raise LinkedInProblemError(Problem.NOT_APPROVED)
        finished = project.status == CarouselStatus.COMPLETED
        if not finished or row.needs_republish_since is not None:
            raise LinkedInProblemError(Problem.NOT_READY)
        slides = await repo.get_slides_by_project(UUID(key.project_id))
        request = CarouselArtifactHealthRequest(project=project, slides=slides)
        if not evaluate_carousel_artifacts(request).ok:
            raise LinkedInProblemError(Problem.NOT_READY)
        return project


def _text(project: CarouselProject, language: PostLanguage) -> str | None:
    if language is PostLanguage.EN:
        return project.linkedin_post_en
    return project.linkedin_post_pt


def _title(project: CarouselProject, language: PostLanguage) -> str:
    own = project.title_en if language is PostLanguage.EN else project.title
    return (own or project.title or project.topic)[:TITLE_MAX_CHARS]


def _document(project: CarouselProject, language: PostLanguage) -> Path:
    """The file of this language, never the one of the other."""
    found = resolve_pdf_path(project, language.value)
    if found is None or found.stat().st_size > PDF_MAX_BYTES:
        raise LinkedInProblemError(Problem.PDF_MISSING)
    return found


__all__ = ["SqlMaterials"]
