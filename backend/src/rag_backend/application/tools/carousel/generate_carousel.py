"""Generate carousel tool for the RAG agent."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from langchain_core.tools import BaseTool, tool

from rag_backend.agents.input_sanitizer import sanitize_llm_input
from rag_backend.application.services.carousel.project_policy import (
    create_time_policy_version,
    project_policy,
)
from rag_backend.domain.constants.presentation_policy import (
    CREATE_TIME_PRESENTATION_POLICY_VERSION,
)
from rag_backend.domain.constants.prompt_packs import PROMPT_PACK_LEGACY
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.carousel import validate_theme_reference
from rag_backend.domain.protocols import CarouselRepository
from rag_backend.modules.business_profile import (
    deployed_profile,
    stamp_deployed_profile,
)

from .access import CarouselToolAccessContext


@dataclass
class SubagentWorkflowStartRequest:
    """Inputs for starting an editorial workflow from the RAG subagent."""

    topic: str
    audience: str
    brief: str
    source_urls: list[str]


WorkflowStartResult = str
WorkflowStarter = Callable[..., Awaitable[WorkflowStartResult]]


def _choose_contract(project: CarouselProject) -> None:
    """Give a chat carousel the contract its deployment's profile can write.

    The personal pack keeps the fixed contract of its chat tool. Another pack has
    no prompts for it: the carousel takes the profile's default mode and contract.
    """
    editorial = deployed_profile().editorial
    if editorial.prompt_pack != PROMPT_PACK_LEGACY:
        project.content_mode = editorial.default_mode
        project.presentation_policy_version = create_time_policy_version(
            editorial.default_mode
        )
        project.slide_count = project_policy(project).slide_count


async def _default_rubric(access: CarouselToolAccessContext) -> str | None:
    """The default carousel rubric for a chat-created carousel, or none."""
    if access.default_rubric_id is None:
        return None
    return await access.default_rubric_id()


async def _default_persona(access: CarouselToolAccessContext) -> str | None:
    """The company persona for a chat-created carousel, or none."""
    if access.default_persona_id is None:
        return None
    return await access.default_persona_id()


def build_generate_carousel_tool(
    carousel_repository: CarouselRepository,
    access: CarouselToolAccessContext,
    *,
    start_editorial_workflow: WorkflowStarter | None = None,
) -> BaseTool:
    """Return the generate_carousel tool closure."""

    @tool
    async def generate_carousel(
        topic: str,
        audience: str,
        niche: str,
        theme: str = "auto",
        language: str = "pt-BR",
        sources: list[str] | None = None,
    ) -> str:
        """Create a carousel project and start the editorial workflow pipeline.

        Use when the user says "create a carousel", "create a social media post",
        "generate carousel slides", or "make an Instagram post".
        """
        validated_theme = validate_theme_reference(theme)
        safe_topic = sanitize_llm_input(topic)
        safe_audience = sanitize_llm_input(audience)
        safe_niche = sanitize_llm_input(niche)
        project = CarouselProject(
            topic=safe_topic,
            audience=safe_audience,
            niche=safe_niche,
            theme=validated_theme,
            language=language,
            owner_id=access.owner_user_id,
            presentation_policy_version=CREATE_TIME_PRESENTATION_POLICY_VERSION,
            rubric_id=await _default_rubric(access),
            persona_id=await _default_persona(access),
        )

        _choose_contract(project)
        stamp_deployed_profile(project)
        created = await carousel_repository.create_project(project)
        source_urls = sources or []
        if start_editorial_workflow is not None:
            workflow_summary = await start_editorial_workflow(
                str(created.id),
                SubagentWorkflowStartRequest(
                    topic=safe_topic,
                    audience=safe_audience,
                    brief=safe_topic,
                    source_urls=source_urls,
                ),
            )
            return (
                f"Carousel project created and editorial workflow started.\n"
                f"Project ID: {created.id}\n"
                f"{workflow_summary}"
            )
        return (
            f"Carousel project created.\n"
            f"Project ID: {created.id}\n"
            f"Start the editorial workflow via:\n"
            f"  POST /api/carousels/{created.id}/workflow/start"
        )

    return generate_carousel
