from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.dependencies import require_editor_or_admin
from rag_backend.api.dependencies.database import get_db
from rag_backend.api.dependencies.editorial import get_editorial_workflow_handlers
from rag_backend.api.dependencies.roles import EditorUser, UserModel
from rag_backend.application.services.carousel.carousel_copy_edit_service import (
    CarouselCopyEditDeps,
    CarouselCopyEditService,
)
from rag_backend.application.services.carousel.carousel_repair_service import (
    CarouselRepairDeps,
    CarouselRepairService,
)
from rag_backend.application.services.carousel.carousel_slide_edit_service import (
    CarouselSlideEditDeps,
    CarouselSlideEditService,
)
from rag_backend.application.services.carousel.editorial_workflow_service import (
    EditorialWorkflowService,
)
from rag_backend.application.services.carousel.refinement_service import (
    CarouselRefinementConfig,
)
from rag_backend.application.services.carousel.refinement_service import (
    CarouselRefinementService as CarouselRefinementServiceImpl,
)
from rag_backend.application.services.carousel_template.strategies.registry import (
    SlideLayoutRegistry,
)
from rag_backend.bootstrap.carousel_copy_versions import build_copy_version_store
from rag_backend.domain.constants.optimistic_locking import HTTP_HEADER_IF_MATCH
from rag_backend.domain.models import User
from rag_backend.domain.protocols import (
    CarouselRefinementService,
    CarouselRepository,
    SocialPublisher,
)
from rag_backend.infrastructure.database.carousel_repository import (
    PostgresCarouselRepository,
)
from rag_backend.infrastructure.database.config import get_session
from rag_backend.modules.editorial import EditorialWorkflowHandlers


def get_carousel_repo(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> CarouselRepository:
    return PostgresCarouselRepository(session)


def get_instagram_publisher() -> SocialPublisher:
    from rag_backend.infrastructure.container import get_container

    container = get_container()
    if bool(container.instagram_publisher.overridden):
        return container.instagram_publisher()
    return container.instagram_publisher()


def get_carousel_refinement(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> CarouselRefinementService:
    from rag_backend.infrastructure.container import get_container

    container = get_container()
    if bool(container.carousel_refinement.overridden):
        return container.carousel_refinement()

    config = CarouselRefinementConfig(
        repository=PostgresCarouselRepository(session),
        llm_service=container.llm_service(),
        image_registry=container.image_provider_registry(),
        export_service=container.export_service(),
        pdf_slide_builder=container.pdf_slide_builder(),
        strategy_registry=container.strategy_registry(),
    )
    return CarouselRefinementServiceImpl(config=config)


def get_strategy_registry() -> SlideLayoutRegistry:
    from rag_backend.infrastructure.container import get_container

    container = get_container()
    return container.strategy_registry()


@dataclass(frozen=True)
class CarouselRepairRouteDeps:
    """Request-scoped bundle: one session shared by route and service."""

    db: AsyncSession
    service: CarouselRepairService
    workflow: EditorialWorkflowService
    handlers: EditorialWorkflowHandlers


def get_carousel_repair_route_deps(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db)],
    handlers: Annotated[
        EditorialWorkflowHandlers, Depends(get_editorial_workflow_handlers)
    ],
) -> CarouselRepairRouteDeps:
    """Bundle the shared session with what queues the model fix."""
    from rag_backend.api.routes.carousels.editorial_workflow_routes_support import (
        build_editorial_workflow_service,
    )

    return CarouselRepairRouteDeps(
        db=session,
        service=get_carousel_repair_service(request, session),
        workflow=build_editorial_workflow_service(request),
        handlers=handlers,
    )


def get_carousel_repair_service(
    request: Request,
    session: AsyncSession,
) -> CarouselRepairService:
    """Build the carousel repair service bound to one request session.

    Repo, CAS, and audit share the single ``get_db`` instance (cached by
    FastAPI for the request, and also injected into the route) so the
    projection-first transaction is atomic.
    """
    from rag_backend.api.routes.carousels.editorial_workflow_routes_support import (
        build_editorial_workflow_service,
    )
    from rag_backend.api.routes.carousels.text_review import edited_text_review

    workflow = build_editorial_workflow_service(request)
    return CarouselRepairService(
        CarouselRepairDeps(
            db=session,
            workflow_service=workflow,
            repo=PostgresCarouselRepository(session),
            text_review=edited_text_review(request, session),
            events=workflow.events,
        )
    )


@dataclass(frozen=True)
class CarouselSlideEditRouteDeps:
    """Request-scoped bundle: session, service, and caller (PLR0913 ≤3 args)."""

    db: AsyncSession
    service: CarouselSlideEditService
    current_user: UserModel


def get_carousel_slide_edit_route_deps(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db)],
    current_user: EditorUser,
) -> CarouselSlideEditRouteDeps:
    """Bundle the shared session, service, and editor caller."""
    return CarouselSlideEditRouteDeps(
        db=session,
        service=get_carousel_slide_edit_service(request, session),
        current_user=current_user,
    )


def get_carousel_slide_edit_service(
    request: Request,
    session: AsyncSession,
) -> CarouselSlideEditService:
    """Build the slide-edit service bound to one request session."""
    from rag_backend.api.routes.carousels.editorial_workflow_routes_support import (
        build_editorial_workflow_service,
    )
    from rag_backend.api.routes.carousels.text_review import edited_text_review

    workflow = build_editorial_workflow_service(request)
    return CarouselSlideEditService(
        CarouselSlideEditDeps(
            db=session,
            workflow_service=workflow,
            repo=PostgresCarouselRepository(session),
            text_review=edited_text_review(request, session),
            events=workflow.events,
        )
    )


@dataclass(frozen=True)
class CarouselCopyEditRouteDeps:
    """Caller, repository and copy-edit service sharing one request session."""

    db: AsyncSession
    user: User
    repo: CarouselRepository
    service: CarouselCopyEditService
    if_match: int | None


def get_carousel_copy_edit_route_deps(
    session: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[User, Depends(require_editor_or_admin)],
    if_match: Annotated[int | None, Header(alias=HTTP_HEADER_IF_MATCH)] = None,
) -> CarouselCopyEditRouteDeps:
    """Bundle the caller, ``If-Match``, a repository and the service on one session."""
    repo = PostgresCarouselRepository(session)
    return CarouselCopyEditRouteDeps(
        db=session,
        user=user,
        if_match=if_match,
        repo=repo,
        service=CarouselCopyEditService(
            CarouselCopyEditDeps(
                db=session,
                repo=repo,
                versions=build_copy_version_store(session),
            )
        ),
    )
