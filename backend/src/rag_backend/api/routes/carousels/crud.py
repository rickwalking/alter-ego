import shutil
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.constants import (
    ERR_CAROUSEL_NOT_FOUND,
    ERR_FORBIDDEN,
    ERR_NOT_AUTHENTICATED,
    ERR_NOT_FOUND,
)
from rag_backend.api.dependencies import (
    get_optional_user,
    require_authenticated_user,
    require_editor_or_admin,
)
from rag_backend.api.dependencies.carousel_access import (
    get_carousel_project_for_domain_user,
)
from rag_backend.api.dependencies.feature_flags import (
    require_image_provider_configured,
)
from rag_backend.api.dependencies.presentation import get_presentation_handlers
from rag_backend.api.dependencies.publishing import (
    PublishingComposition,
    build_publishing_module,
)
from rag_backend.api.dependencies.resource_access import assert_domain_owner_or_admin
from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.api.schemas import (
    CarouselProjectCreate,
    CarouselProjectListResponse,
    CarouselProjectResponse,
)
from rag_backend.application.services.carousel.company_theme import (
    freeze_company_theme,
)
from rag_backend.application.services.carousel.creator_asset_service import (
    CreatorAssetService,
)
from rag_backend.application.services.carousel.picture_files import (
    studio_picture_versions,
)
from rag_backend.application.services.carousel.project_policy import (
    create_time_policy_version,
)
from rag_backend.domain.constants.carousel_workflow import (
    ERR_CAROUSEL_NOT_COMPLETED,
    ERR_WORKFLOW_NOT_APPROVED_FOR_PUBLISH,
    WORKFLOW_STATUS_APPROVED_FOR_PUBLISH,
)
from rag_backend.domain.constants.optimistic_locking import ERR_VERSION_CONFLICT
from rag_backend.domain.constants.rate_limits import RATE_LIMIT_CAROUSEL_PUBLISH
from rag_backend.domain.models import CarouselProject, CarouselStatus, User
from rag_backend.domain.protocols import CarouselRepository
from rag_backend.domain.protocols.repositories import _ProjectQuery
from rag_backend.infrastructure.database.config import get_session
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.business_profile import (
    ensure_profile_can_publish,
    leave_documents_out,
    stamp_chosen_profile,
    works_as_member,
)
from rag_backend.modules.dashboard_autopilot import (
    follow_studio_default,
    start_pictures_by_itself,
)
from rag_backend.modules.presentation import PresentationHandlers
from rag_backend.modules.publishing import (
    CarouselReleaseCommand,
    PublishingModule,
)
from rag_backend.modules.studio_companies import take_carousel

from .company_cover import chosen_cover, copy_cover
from .content_mode_fields import content_mode_fields
from .create_hook_photo import bind_hook_photo, check_hook_photo, refuse_library_photo
from .create_persona import create_persona_id
from .create_rubric import create_rubric_id
from .create_saved_cover import saved_cover, with_saved_cover
from .creator_assets import get_creator_asset_service
from .deps import get_carousel_repo
from .helpers import assert_carousel_artifacts_healthy
from .public_feed import (
    is_public_feed_view,
    public_feed_item,
    public_feed_status,
    with_cover_versions,
)

router = APIRouter()


def get_publishing_module_for_carousel(
    repo: Annotated[CarouselRepository, Depends(get_carousel_repo)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> PublishingModule:
    """Build the request-scoped publishing facade for the carousel publish edge.

    Binds the facade to the SAME ``get_session`` session + carousel repository the
    publish route already uses, so the release write + the single commit share one
    transaction (ADR-0009 §9). No scheduler is wired (the carousel release path
    never schedules). Resolving the infra collaborators here keeps the shared
    ``api/dependencies/publishing`` edge free of any new ``api -> infrastructure``
    import (the grandfathered baseline only).
    """
    return build_publishing_module(
        PublishingComposition(session=session, carousel_repository=repo),
    )


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_image_provider_configured)],
    responses={
        401: {"description": ERR_NOT_AUTHENTICATED},
        403: {"description": ERR_FORBIDDEN},
        429: {"description": "The company's users have no carousel left today"},
    },
)
async def create_carousel(
    request: CarouselProjectCreate,
    user: Annotated[User, Depends(require_editor_or_admin)],
    repo: Annotated[CarouselRepository, Depends(get_carousel_repo)],
    session: Annotated[AsyncSession, Depends(get_session)],
    assets: Annotated[CreatorAssetService, Depends(get_creator_asset_service)],
) -> CarouselProjectResponse:
    """Create a new carousel project.

    A preset whose image provider key is unconfigured is rejected before any workflow
    spend (422 in production-like environments). A POV project's slide-1 photo and
    saved cover are checked before insert. theme is a string reference (root key, "auto" or a
    custom-palette UUID) already validated by the schema; a custom palette is resolved
    and snapshotted at generation. New carousels are stamped with their mode's
    presentation policy version (legacy NULL-version rows stay v1), and the wizard's
    template, persona and quality rubric are stored, and a company's cover photo copied. The studio's autopilot default
    applies to it.
    """
    await check_hook_photo(assets, user, request)
    cover = await saved_cover(session, user, request.saved_cover_id)
    photo = chosen_cover(request.cover)
    project = CarouselProject(
        topic=request.topic,
        audience=request.audience,
        niche=request.niche,
        slides_config=request.slides_config,
        language=request.language,
        generate_images=request.generate_images,
        image_model=request.image_model,
        image_style=request.image_style,
        theme=request.theme,
        custom_visual_details=request.custom_visual_details,
        presentation_policy_version=create_time_policy_version(request.resolved_mode),
        slide_layout_strategy=request.strategy,
        visual_template=request.visual_template,
        persona_id=await create_persona_id(session, request),
        rubric_id=await create_rubric_id(session, request),
        **content_mode_fields(request),
    )
    stamp_chosen_profile(project, request.pictures, photo)
    if not request.company_documents:
        leave_documents_out(project)
    freeze_company_theme(project)
    refuse_library_photo(project)
    await take_carousel(session)
    copy_cover(project, photo)
    created = await repo.create_project(project)
    model = await session.get(CarouselProjectModel, str(created.id))
    if model is not None:
        model.owner_id = str(user.id)
        await follow_studio_default(session, created, str(user.id))
        await start_pictures_by_itself(session, str(created.id), str(user.id))
        await session.commit()
    created.owner_id = str(user.id)
    created = await bind_hook_photo(assets, created, user)
    created = await with_saved_cover(session, created, cover)
    return CarouselProjectResponse.model_validate(created)


def _list_item(project: CarouselProject, public_view: bool) -> CarouselProjectResponse:
    """The full project, or its public card projection on the public feed."""
    named = with_cover_versions(project)
    if public_view:
        return public_feed_item(named)
    return CarouselProjectResponse.model_validate(named)


@router.get(
    "",
    responses={
        401: {"description": ERR_NOT_AUTHENTICATED},
    },
)
async def list_carousels(
    user: Annotated[User | None, Depends(get_optional_user)],
    status_filter: Annotated[CarouselStatus | None, Query(alias="status")] = None,
    public_only: Annotated[bool | None, Query(alias="public")] = None,
    sort: Annotated[Literal["created_at", "updated_at"], Query()] = "updated_at",
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    repo: Annotated[CarouselRepository, Depends(get_carousel_repo)] = None,
) -> CarouselProjectListResponse:
    """List carousel projects; anonymous and non-admin public views get finished, redacted cards."""
    force_public = user is None or public_only is True
    owner_id: str | None = None
    shared = user is None or user.is_admin() or works_as_member()
    if user is not None and not shared and not force_public:
        owner_id = str(user.id)
    public_view = is_public_feed_view(user, public_only=public_only)
    status_filter = public_feed_status(status_filter, public_view=public_view)
    items = await repo.get_all_projects(
        query=_ProjectQuery(
            status=status_filter,
            public_only=force_public,
            owner_id=owner_id,
            order_by_created=sort == "created_at",
            limit=limit,
            offset=offset,
        ),
    )
    total = await repo.count(
        status=status_filter,
        public_only=force_public,
        owner_id=owner_id,
    )
    return CarouselProjectListResponse(
        items=[_list_item(i, public_view) for i in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{project_id}",
    responses={
        401: {"description": ERR_NOT_AUTHENTICATED},
        403: {"description": ERR_FORBIDDEN},
        404: {"description": ERR_NOT_FOUND},
    },
)
async def get_carousel(
    project_id: UUID,
    user: Annotated[User, Depends(require_authenticated_user)],
    repo: Annotated[CarouselRepository, Depends(get_carousel_repo)],
    session: Annotated[AsyncSession, Depends(get_session)],
    handlers: Annotated[PresentationHandlers, Depends(get_presentation_handlers)],
) -> CarouselProjectResponse:
    """Get a carousel project by ID."""
    await get_carousel_project_for_domain_user(session, project_id, user)
    project = await repo.get_project_by_id(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail=ERR_CAROUSEL_NOT_FOUND)
    if project.output_dir:
        project.design_tokens = handlers.merge_design_tokens(project)
    answer = CarouselProjectResponse.model_validate(project)
    answer.picture_versions = studio_picture_versions(project)
    return answer


@router.post(
    "/{project_id}/publish",
    responses={
        401: {"description": ERR_NOT_AUTHENTICATED},
        403: {"description": ERR_FORBIDDEN},
        404: {"description": ERR_NOT_FOUND},
        409: {"description": "Carousel artifacts incomplete"},
    },
)
@limiter.limit(RATE_LIMIT_CAROUSEL_PUBLISH)
async def publish_carousel(
    request: Request,
    project_id: UUID,
    user: Annotated[User, Depends(require_editor_or_admin)],
    repo: Annotated[CarouselRepository, Depends(get_carousel_repo)],
    session: Annotated[AsyncSession, Depends(get_session)],
    publishing: Annotated[
        PublishingModule, Depends(get_publishing_module_for_carousel)
    ],
) -> CarouselProjectResponse:
    """Mark a carousel as publicly visible on the homepage and blog."""
    await get_carousel_project_for_domain_user(session, project_id, user)
    model = await session.get(CarouselProjectModel, str(project_id))
    if model is None:
        raise HTTPException(status_code=404, detail=ERR_CAROUSEL_NOT_FOUND)
    if model.workflow_status != WORKFLOW_STATUS_APPROVED_FOR_PUBLISH:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=ERR_WORKFLOW_NOT_APPROVED_FOR_PUBLISH,
        )
    project = await repo.get_project_by_id(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail=ERR_CAROUSEL_NOT_FOUND)
    ensure_profile_can_publish(project)
    if project.status != CarouselStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=ERR_CAROUSEL_NOT_COMPLETED,
        )
    slides = await repo.get_slides_by_project(project_id)
    assert_carousel_artifacts_healthy(project, slides)
    if not project.blog_markdown:
        from rag_backend.application.services.carousel.editorial_distribution_blog import (
            BlogBuildContext,
            build_blog_markdown_en_from_translations,
            build_blog_markdown_from_drafts,
        )
        from rag_backend.application.services.carousel.editorial_distribution_constants import (
            BLOG_LANG_ENGLISH,
            BLOG_LANG_PORTUGUESE,
            LONG_FORM_NOTES_KEY,
            SLIDE_DRAFT_TEXT_KEY,
            SLIDE_INDEX_KEY,
        )
        from rag_backend.application.services.carousel.types import unpack_extras

        draft_payload: list[dict[str, object]] = []
        translations_en: dict[int, dict[str, object]] = {}
        for slide in slides:
            slide_data = unpack_extras(slide)
            draft_entry: dict[str, object] = {
                SLIDE_INDEX_KEY: slide.slide_number,
                "title": slide.heading,
                SLIDE_DRAFT_TEXT_KEY: slide.body,
            }
            if slide_data.long_form_notes:
                draft_entry[LONG_FORM_NOTES_KEY] = slide_data.long_form_notes
            draft_payload.append(draft_entry)
            if slide_data.translation_en:
                translations_en[slide.slide_number] = slide_data.translation_en
        if draft_payload:
            blog_pt = build_blog_markdown_from_drafts(
                BlogBuildContext(
                    slide_drafts=draft_payload,
                    title=project.title or project.topic,
                ),
            )
            blog_en = build_blog_markdown_en_from_translations(
                BlogBuildContext(
                    slide_drafts=draft_payload,
                    translations_en=translations_en,
                    title=project.title_en or project.title or project.topic,
                ),
            )
            project.blog_markdown = blog_pt
            project.blog_translations = {
                BLOG_LANG_PORTUGUESE: blog_pt,
                BLOG_LANG_ENGLISH: blog_en or blog_pt,
            }
            await repo.update_project(project)
    try:
        updated = await publishing.service.release_carousel(
            CarouselReleaseCommand(project=project, project_id=str(project_id)),
        )
    except ValueError as exc:
        if str(exc) != ERR_VERSION_CONFLICT:
            raise
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=ERR_VERSION_CONFLICT
        ) from exc
    return CarouselProjectResponse.model_validate(updated)


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        401: {"description": ERR_NOT_AUTHENTICATED},
        403: {"description": ERR_FORBIDDEN},
        404: {"description": ERR_NOT_FOUND},
    },
)
async def delete_carousel(
    project_id: UUID,
    user: Annotated[User, Depends(require_authenticated_user)],
    repo: Annotated[CarouselRepository, Depends(get_carousel_repo)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    """Delete a carousel project and its output files.

    Only who made it or an administrator: a colleague of the company archives it.
    """
    model = await get_carousel_project_for_domain_user(session, project_id, user)
    assert_domain_owner_or_admin(model.owner_id, user)
    project = await repo.get_project_by_id(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail=ERR_CAROUSEL_NOT_FOUND)
    if project.output_dir:
        output_path = Path(project.output_dir)
        if output_path.exists():
            shutil.rmtree(output_path)
    await repo.delete_project(project_id)
