"""Export rendered slides and mark editorial carousels completed."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.artifact_build_service import (
    update_project_pdf_paths,
)
from rag_backend.application.services.carousel.artifact_health import (
    CarouselArtifactHealthReport,
    CarouselArtifactHealthRequest,
    evaluate_carousel_artifacts,
    format_artifact_health_errors,
)
from rag_backend.application.services.carousel.cover_render_guard import (
    unreviewed_cover_refusal,
)
from rag_backend.application.services.carousel.design_token_utils import (
    merge_design_tokens_with_disk,
)
from rag_backend.application.services.carousel.refinement_service import (
    CarouselRefinementService,
)
from rag_backend.domain.constants.artifact_build import ERR_ARTIFACT_BUILD_CONFLICT
from rag_backend.domain.models import CarouselProject, CarouselStatus
from rag_backend.infrastructure.database.carousel_repository import (
    PostgresCarouselRepository,
)
from rag_backend.infrastructure.logging import get_logger
from rag_backend.modules.business_profile import carousel_profile
from rag_backend.modules.presentation import (
    ArtifactActivation,
    CarouselArtifactBuildAdapter,
)

logger = get_logger()

_ERR_PROJECT_MISSING = "carousel project not found during finalize"
_ERR_OUTPUT_DIR_MISSING = "carousel output_dir missing during finalize"
_ERR_BUILD_RESULT_MISSING = "artifact build returned no activation despite no errors"


@dataclass(frozen=True)
class _RerenderTarget:
    project: CarouselProject
    project_id: str


@dataclass(frozen=True)
class _BuildTarget:
    project_id: str
    updated: CarouselProject


@dataclass(frozen=True)
class CarouselFinalizeResult:
    completed: bool
    errors: tuple[str, ...]
    artifact_report: CarouselArtifactHealthReport | None = None


async def _fail_finalize(
    repo: PostgresCarouselRepository,
    project: CarouselProject,
    error_message: str,
) -> None:
    """Persist a finalize failure UNLESS the project is already completed.

    a re-finalize/republish on a ``completed`` project must never
    ``mark_failed`` it — a false-negative health check or a transient build
    error would otherwise corrupt a healthy, already-served carousel. The
    project stays ``completed`` on its current artifact version and the error
    is returned to the caller instead. First-time finalize (project not yet
    completed) keeps its existing mark_failed behavior.
    """
    if project.status == CarouselStatus.COMPLETED:
        logger.warning(
            "editorial_finalize_failed_preserved_completed",
            project_id=str(project.id),
            error=error_message,
        )
        return
    project.mark_failed(error_message)
    await repo.update_project(project)


async def _guard_project_exists(
    repo: PostgresCarouselRepository,
    project_id: str,
) -> tuple[CarouselProject | None, CarouselFinalizeResult | None]:
    project = await repo.get_project_by_id(UUID(project_id))
    if project is None:
        logger.warning(
            "editorial_finalize_skipped",
            project_id=project_id,
            reason="missing_project",
        )
        return None, CarouselFinalizeResult(
            completed=False, errors=(_ERR_PROJECT_MISSING,)
        )
    carousel_profile(project)
    if not project.output_dir:
        logger.warning(
            "editorial_finalize_skipped",
            project_id=project_id,
            reason="missing_output_dir",
        )
        await _fail_finalize(repo, project, _ERR_OUTPUT_DIR_MISSING)
        return None, CarouselFinalizeResult(
            completed=False,
            errors=(_ERR_OUTPUT_DIR_MISSING,),
        )
    return project, None


async def _try_rerender_slides(
    repo: PostgresCarouselRepository,
    refinement: CarouselRefinementService,
    target: _RerenderTarget,
) -> tuple[CarouselProject, tuple[str, ...]]:
    try:
        updated = await refinement.re_render_slides(UUID(target.project_id))
    except ValueError as exc:
        logger.warning(
            "editorial_finalize_render_failed",
            project_id=target.project_id,
            error=str(exc),
        )
        await _fail_finalize(repo, target.project, str(exc))
        return target.project, (str(exc),)
    else:
        return updated, ()


async def _verify_artifacts(
    repo: PostgresCarouselRepository,
    project_id: str,
    updated: CarouselProject,
) -> tuple[tuple[str, ...], CarouselArtifactHealthReport | None]:
    slides = await repo.get_slides_by_project(UUID(project_id))
    report = evaluate_carousel_artifacts(
        CarouselArtifactHealthRequest(
            project=updated,
            slides=slides,
            validate_pre_promotion=True,
        )
    )
    if report.ok:
        return (), None
    error_message = format_artifact_health_errors(report.errors)
    logger.warning(
        "editorial_finalize_artifacts_failed",
        project_id=project_id,
        errors=list(report.errors),
    )
    await _fail_finalize(repo, updated, error_message)
    return report.errors, report


async def _try_build_artifacts(
    db: AsyncSession,
    repo: PostgresCarouselRepository,
    target: _BuildTarget,
) -> tuple[
    tuple[str, ...], CarouselArtifactHealthReport | None, ArtifactActivation | None
]:
    """Build and activate the carousel artifacts.

    The build is a presentation operation invoked through the presentation facade; the
    adapter delegates unchanged to CarouselArtifactBuildService.build_and_activate, so
    the artifact_version and lock_version CAS, the source lock-version read and the
    slide load match the direct call.
    """
    adapter = CarouselArtifactBuildAdapter(db, repo)
    activation = await adapter.build_and_activate(target.project_id)
    if activation.ok:
        return (), None, activation
    if ERR_ARTIFACT_BUILD_CONFLICT not in activation.errors:
        error_message = format_artifact_health_errors(activation.errors)
        await _fail_finalize(repo, target.updated, error_message)
    else:
        logger.warning(
            "editorial_finalize_artifact_conflict",
            project_id=target.project_id,
            artifact_version=activation.artifact_version,
        )
    return activation.errors, None, None


async def export_and_complete_carousel(
    db: AsyncSession,
    refinement: CarouselRefinementService,
    project_id: str,
) -> CarouselFinalizeResult:
    """Re-render bilingual slides and set project status to completed.

    An approved or public carousel whose slide-1 cover differs from the one the
    active artifact version recorded is refused before any render
    (``cover_render_guard``): its slides never change to an unreviewed cover.

    The terminal write persists the status fields atomically with the presentation
    columns (design_tokens, pdf_path, artifact_version) in one repo.update_project
    commit; moving status to CarouselProjectWriteOwner would split it into two commits,
    so this write stays on the legacy persistence path.
    """
    repo = PostgresCarouselRepository(session=db)
    project, result = await _guard_project_exists(repo, project_id)
    if result is not None:
        return result
    refusal = await unreviewed_cover_refusal(db, project)
    if refusal is not None:
        logger.warning(
            "editorial_finalize_cover_refused", project_id=project_id, error=refusal
        )
        return CarouselFinalizeResult(completed=False, errors=(refusal,))

    updated, errors = await _try_rerender_slides(
        repo, refinement, _RerenderTarget(project=project, project_id=project_id)
    )
    artifact_report: CarouselArtifactHealthReport | None = None

    if not errors:
        errors, artifact_report = await _verify_artifacts(repo, project_id, updated)

    build_result: ArtifactActivation | None = None
    if not errors:
        errors, artifact_report, build_result = await _try_build_artifacts(
            db,
            repo,
            _BuildTarget(project_id=project_id, updated=updated),
        )

    if errors:
        return CarouselFinalizeResult(
            completed=False,
            errors=errors,
            artifact_report=artifact_report,
        )

    if build_result is None:
        raise RuntimeError(_ERR_BUILD_RESULT_MISSING)
    updated.artifact_version = build_result.artifact_version
    update_project_pdf_paths(updated)
    updated.update_status(CarouselStatus.COMPLETED)
    if updated.output_dir:
        updated.design_tokens = merge_design_tokens_with_disk(updated)
    await repo.update_project(updated)
    return CarouselFinalizeResult(
        completed=True,
        errors=(),
        artifact_report=artifact_report,
    )


async def finalize_carousel_after_images_approval(
    db: AsyncSession,
    project_id: str,
) -> CarouselFinalizeResult:
    """Build refinement service from DI container and export slides after image gate."""
    from rag_backend.application.services.carousel.refinement_service import (
        CarouselRefinementConfig,
    )
    from rag_backend.application.services.carousel.refinement_service import (
        CarouselRefinementService as CarouselRefinementServiceImpl,
    )
    from rag_backend.infrastructure.container import get_container
    from rag_backend.infrastructure.database.carousel_repository import (
        PostgresCarouselRepository,
    )

    container = get_container()
    refinement = CarouselRefinementServiceImpl(
        CarouselRefinementConfig(
            repository=PostgresCarouselRepository(db),
            llm_service=container.llm_service(),
            image_registry=container.image_provider_registry(),
            export_service=container.export_service(),
            pdf_slide_builder=container.pdf_slide_builder(),
            strategy_registry=container.strategy_registry(),
        )
    )
    return await export_and_complete_carousel(db, refinement, project_id)


async def make_files_after_images(
    db: AsyncSession, project_id: str
) -> CarouselFinalizeResult:
    """Make the files at the image gate, with a sign while they are made.

    A carousel that was finished before keeps its earlier files when this fails. The
    sign then stays: the files are owed, and are made again later. One that never had
    files is failed instead, also when the drawing itself broke off.
    """
    from rag_backend.modules.editorial.public import CarouselProjectWriteOwner

    owner = CarouselProjectWriteOwner(db)
    await owner.begin_files(project_id)
    begun = datetime.now(UTC)
    result = CarouselFinalizeResult(completed=False, errors=())
    try:
        result = await finalize_carousel_after_images_approval(db, project_id)
    except (RuntimeError, OSError) as exc:
        logger.exception("carousel_files_broke_off", project_id=project_id)
        await db.rollback()
        result = CarouselFinalizeResult(completed=False, errors=(str(exc),))
    except Exception:
        await db.rollback()
        raise
    finally:
        await owner.end_files(project_id, begun, made=result.completed)
    return result


__all__ = [
    "CarouselFinalizeResult",
    "export_and_complete_carousel",
    "finalize_carousel_after_images_approval",
    "make_files_after_images",
]
