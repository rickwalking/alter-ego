"""Per-request agent construction helpers.

The DI container's `db_session` is an async `providers.Resource`, so calling
container providers that depend on it (`rag_agent`, `carousel_refinement`,
`conversation_service`) synchronously returns an `_asyncio.Future` instead of
the actual instance. These helpers build the agents directly against a request
scoped `AsyncSession` and pull only the session-free providers (settings,
retriever, external services) from the container.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.agents.alter_ego_agent import AlterEgoAgent
from rag_backend.agents.chat_knowledge import (
    ChatKnowledge,
    KnowledgeAudience,
    KnowledgeScope,
    knowledge_scope_for,
)
from rag_backend.agents.input_sanitizer import sanitize_llm_input
from rag_backend.agents.rag_agent import RAGAgent
from rag_backend.api.dependencies.company_persona import company_persona_id
from rag_backend.application.services.carousel.editorial_subagent import (
    build_editorial_carousel_subagent,
)
from rag_backend.application.services.carousel.editorial_workflow_service import (
    EditorialWorkflowConfig,
    EditorialWorkflowService,
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.refinement_service import (
    CarouselRefinementConfig,
    CarouselRefinementService,
)
from rag_backend.application.tools.carousel.access import (
    CarouselToolAccessContext,
    verify_carousel_tool_access,
    verify_carousel_workflow_start_access,
)
from rag_backend.application.tools.carousel.generate_carousel import (
    SubagentWorkflowStartRequest,
)
from rag_backend.domain.constants.access_control import ERR_CAROUSEL_TOOL_ACCESS_DENIED
from rag_backend.domain.constants.ai_agents import RAG_AGENT_USER_ID
from rag_backend.domain.constants.carousel_tools import (
    ERR_CAROUSEL_TOOL_INVALID_PROJECT_ID,
    ERR_CAROUSEL_TOOL_PROJECT_NOT_FOUND,
)
from rag_backend.domain.constants.carousel_workflow import SOURCE_TYPE_URL
from rag_backend.domain.constants.conversation import CONVERSATION_METADATA_PROJECT_ID
from rag_backend.domain.models import CarouselProject, Conversation
from rag_backend.infrastructure.container import Container, get_container
from rag_backend.infrastructure.database.carousel_repository import (
    PostgresCarouselRepository,
)
from rag_backend.infrastructure.database.conversation_repository import (
    PostgresMessageRepository,
)
from rag_backend.infrastructure.database.document_repository import (
    PostgresDocumentRepository,
)
from rag_backend.infrastructure.logging import get_logger
from rag_backend.modules.business_profile import is_tenant_carousel
from rag_backend.modules.editorial.public import CarouselRubricAcl
from rag_backend.modules.knowledge import (
    KnowledgeAdapters,
    KnowledgeService,
    bootstrap_module,
)
from rag_backend.platform.database import SqlAlchemyUnitOfWork

logger = get_logger()

ProjectAccessVerifier = Callable[
    [CarouselProject, CarouselToolAccessContext], str | None
]


@dataclass(frozen=True)
class RagAgentBuildContext:
    """Optional caller identity for scoped carousel tool access."""

    owner_user_id: str | None = None
    bound_project_id: str | None = None
    knowledge_audience: KnowledgeAudience = field(default_factory=KnowledgeAudience)


@dataclass(frozen=True)
class AccessContext:
    """Bundled parameters for carousel project access assertions."""

    tool_access: CarouselToolAccessContext | None
    verify_access: ProjectAccessVerifier


@dataclass(frozen=True)
class WorkflowContext:
    """Bundled runtime parameters for editorial workflow execution."""

    workflow_service: EditorialWorkflowService
    workflow_user_id: str
    db: AsyncSession


@dataclass(frozen=True)
class ChatAgentDeps:
    """The DI container and the calling user's id (``None`` when anonymous)."""

    container: Container
    caller_id: UUID | str | None = None


def build_agent_for_conversation(
    conversation: Conversation,
    db: AsyncSession,
    deps: ChatAgentDeps,
) -> AlterEgoAgent | RAGAgent:
    """Route to the appropriate agent based on conversation metadata.

    Conversations with ``project_id`` metadata get the full RAGAgent
    (carousel tools + subagent). All others get the AlterEgoAgent
    (knowledge base only). Both read personal knowledge only when the caller
    is the site owner in the site owner's conversation (see
    ``conversation_knowledge_scope``).
    """
    container = deps.container
    audience = KnowledgeAudience(
        owner_id=conversation.user_id, caller_id=deps.caller_id
    )
    scope = conversation_knowledge_scope(audience, container)
    if CONVERSATION_METADATA_PROJECT_ID not in conversation.metadata:
        return build_alter_ego_agent(db, container, scope)
    if conversation.user_id is None:
        return build_alter_ego_agent(db, container, scope)
    return build_rag_agent(
        db,
        container,
        RagAgentBuildContext(
            owner_user_id=str(conversation.user_id),
            bound_project_id=str(
                conversation.metadata[CONVERSATION_METADATA_PROJECT_ID]
            ),
            knowledge_audience=audience,
        ),
    )


def _build_knowledge_search(db: AsyncSession, container: Container) -> KnowledgeService:
    """Build the request-scoped knowledge facade for agent retrieval.

    Agents resolve hybrid search through the module's public facade,
    matching ``get_knowledge_service`` so the agent search tool and
    ``/api/search`` share the same search path. The facade is search-only here
    (no write use case runs), so its repository/pipeline/UoW are constructed but
    only the ``search`` operation is exercised.
    """
    repository = container.document_repository(session=db)
    pipeline = container.document_pipeline(document_repository=repository)
    adapters = KnowledgeAdapters(
        repository=repository,
        pipeline=pipeline,
        retriever=container.retriever(),
        unit_of_work=SqlAlchemyUnitOfWork(db),
    )
    return bootstrap_module(platform=container, adapters=adapters)


def conversation_knowledge_scope(
    audience: KnowledgeAudience, container: Container
) -> KnowledgeScope:
    """What a chat of ``audience`` may read: personal and public only when the
    caller and the conversation owner are both the configured site owner
    (``AUTOPILOT_OWNER_USER_ID``), public otherwise, and public for everyone
    while the setting is unset.
    """
    return knowledge_scope_for(audience, container.settings().autopilot_owner_user_id)


def user_knowledge_scope(user_id: UUID | str) -> KnowledgeScope:
    """What a knowledge search of ``user_id`` may read, using the app container."""
    audience = KnowledgeAudience(owner_id=user_id, caller_id=user_id)
    return conversation_knowledge_scope(audience, get_container())


def build_alter_ego_agent(
    db: AsyncSession, container: Container, scope: KnowledgeScope
) -> AlterEgoAgent:
    """Build an AlterEgoAgent bound to the given per-request session.

    This agent searches and lists the knowledge base within ``scope`` ONLY.
    It has ZERO carousel tools and cannot create or edit content. In the live
    chat of a visitor it can also show open call times.
    """
    return AlterEgoAgent(
        settings=container.settings(),
        retriever=container.retriever(),
        message_repository=PostgresMessageRepository(db),
        document_repository=PostgresDocumentRepository(db),
        knowledge=ChatKnowledge(
            search=_build_knowledge_search(db, container),
            scope=scope,
            call_times=container.call_times() if scope.shows_call_times else None,
        ),
    )


async def _assert_carousel_project_access(
    project_id: str,
    carousel_repo: PostgresCarouselRepository,
    *,
    access: AccessContext,
) -> None:
    if access.tool_access is None:
        raise ValueError(ERR_CAROUSEL_TOOL_ACCESS_DENIED)
    try:
        project_uuid = UUID(project_id)
    except ValueError as exc:
        raise ValueError(ERR_CAROUSEL_TOOL_INVALID_PROJECT_ID) from exc
    project = await carousel_repo.get_project_by_id(project_uuid)
    if project is None:
        raise ValueError(ERR_CAROUSEL_TOOL_PROJECT_NOT_FOUND)
    if is_tenant_carousel(project):
        raise ValueError(ERR_CAROUSEL_TOOL_ACCESS_DENIED)
    access_error = access.verify_access(project, access.tool_access)
    if access_error is not None:
        raise ValueError(access_error)


def _sanitize_url_sources(source_urls: list[str]) -> list[dict[str, str]]:
    return [
        {
            "title": sanitize_llm_input(url),
            "content": sanitize_llm_input(url),
            "source_type": SOURCE_TYPE_URL,
        }
        for url in source_urls
    ]


async def _start_editorial_workflow_for_rag(
    project_id: str,
    request: SubagentWorkflowStartRequest,
    *,
    ctx: WorkflowContext,
) -> str:
    """Start the editorial workflow for a RAG chat request.

    URL scraping happens inside the workflow service's research enrichment (a single
    guarded choke point), never at the route edge.
    """
    sources = _sanitize_url_sources(request.source_urls)
    state = await ctx.workflow_service.start_workflow(
        project_id=project_id,
        workflow_input=EditorialWorkflowStartInput(
            topic=sanitize_llm_input(request.topic),
            audience=sanitize_llm_input(request.audience),
            brief=sanitize_llm_input(request.brief),
            sources=sources,
            user_id=ctx.workflow_user_id,
        ),
        db=ctx.db,
    )
    await ctx.db.commit()
    return (
        f"Phase: {state.get('current_phase', '')}; "
        f"Status: {state.get('phase_status', '')}"
    )


def build_rag_agent(
    db: AsyncSession,
    container: Container,
    context: RagAgentBuildContext | None = None,
) -> RAGAgent:
    """Build a RAGAgent bound to the given per-request session.

    Carousel-related conversations get the full agent with carousel
    tools and the carousel pipeline subagent.
    """
    build_context = context or RagAgentBuildContext()
    settings = container.settings()
    carousel_repo = PostgresCarouselRepository(db)
    carousel_refinement = CarouselRefinementService(
        CarouselRefinementConfig(
            repository=carousel_repo,
            llm_service=container.fast_llm_service(),
            image_registry=container.image_provider_registry(),
            export_service=container.export_service(),
            pdf_slide_builder=container.pdf_slide_builder(),
            strategy_registry=container.strategy_registry(),
        )
    )
    research_tool = container.research_tool()
    llm = container.llm_service().role_models
    workflow_service = EditorialWorkflowService(
        EditorialWorkflowConfig(
            llm=llm,
            image_registry=container.image_provider_registry(),
            research_tool=(
                research_tool if settings.research_enrichment_enabled else None
            ),
        ),
    )
    workflow_user_id = build_context.owner_user_id or RAG_AGENT_USER_ID
    tool_access = (
        CarouselToolAccessContext(
            owner_user_id=workflow_user_id,
            bound_project_id=build_context.bound_project_id,
            default_rubric_id=lambda: CarouselRubricAcl(db).rubric_for_create(None),
            default_persona_id=lambda: company_persona_id(db),
        )
        if build_context.owner_user_id is not None
        else None
    )

    async def _assert_subagent_project_access(project_id: str) -> None:
        await _assert_carousel_project_access(
            project_id,
            carousel_repo,
            access=AccessContext(
                tool_access=tool_access,
                verify_access=verify_carousel_tool_access,
            ),
        )

    async def _assert_workflow_start_access(project_id: str) -> None:
        await _assert_carousel_project_access(
            project_id,
            carousel_repo,
            access=AccessContext(
                tool_access=tool_access,
                verify_access=verify_carousel_workflow_start_access,
            ),
        )

    async def start_editorial_workflow(
        project_id: str,
        request: SubagentWorkflowStartRequest,
    ) -> str:
        await _assert_workflow_start_access(project_id)
        return await _start_editorial_workflow_for_rag(
            project_id,
            request,
            ctx=WorkflowContext(
                workflow_service=workflow_service,
                workflow_user_id=workflow_user_id,
                db=db,
            ),
        )

    async def start_from_subagent(
        project_id: str,
        payload: dict[str, object],
    ) -> dict[str, object]:
        await _assert_subagent_project_access(project_id)
        raw_sources = payload.get("sources", [])
        sources = raw_sources if isinstance(raw_sources, list) else []
        normalized = [
            item
            if isinstance(item, dict)
            else {"title": str(item), "content": str(item)}
            for item in sources
        ]
        sanitized_sources = [
            {
                **item,
                "title": sanitize_llm_input(str(item.get("title", ""))),
                "content": sanitize_llm_input(str(item.get("content", ""))),
            }
            for item in normalized
        ]
        state = await workflow_service.start_workflow(
            project_id=project_id,
            workflow_input=EditorialWorkflowStartInput(
                topic=sanitize_llm_input(str(payload.get("topic", ""))),
                audience=sanitize_llm_input(str(payload.get("audience", ""))),
                brief=sanitize_llm_input(
                    str(payload.get("brief", payload.get("topic", "")))
                ),
                sources=sanitized_sources,
                user_id=workflow_user_id,
            ),
            db=db,
        )
        await db.commit()
        return dict(state)

    editorial_subagent = (
        build_editorial_carousel_subagent(start_from_subagent)
        if tool_access is not None
        else None
    )

    async def start_editorial_workflow_compat(
        project_id: str,
        request: SubagentWorkflowStartRequest,
    ) -> str:
        return await start_editorial_workflow(project_id, request)

    return RAGAgent(
        settings=settings,
        retriever=container.retriever(),
        message_repository=PostgresMessageRepository(db),
        document_repository=PostgresDocumentRepository(db),
        knowledge=ChatKnowledge(
            search=_build_knowledge_search(db, container),
            scope=conversation_knowledge_scope(
                build_context.knowledge_audience, container
            ),
        ),
        carousel_refinement=carousel_refinement,
        carousel_repository=carousel_repo,
        editorial_subagent=editorial_subagent,
        start_editorial_workflow=start_editorial_workflow_compat,
        carousel_tool_access=tool_access,
        research_tool=research_tool,
    )
